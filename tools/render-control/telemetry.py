#!/usr/bin/env python3
"""Record actual runner phase durations and fresh frame-file completion times.

No historical log download, no media transformation beyond the existing profile.
Telemetry failure alone does not invalidate an otherwise successful output.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import time
from pathlib import Path

from adaptive import scope_from_env
from matrix_plan import ROOT, decode_matrix
from renderer_profiles import execute, output_path, suffix, artifact_name

NS = 1_000_000_000
PHASES = ("setup", "render", "encode")


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    os.replace(tmp, path)


def read(path):
    return json.loads(path.read_text())


def context():
    profile = os.environ["RC_PROFILE"]
    stage = os.environ["RC_STAGE"]
    plan_id = os.environ["RC_PLAN_ID"]
    resolution = os.environ["RC_RESOLUTION"]
    shard = json.loads(os.environ["SHARD_JSON"])
    decode_matrix({"include": [shard]})
    branch = os.environ.get("GITHUB_REF_NAME", "")
    if profile == "audit":
        if branch not in ("render-control-v8", "render-control-v9") or resolution != "none":
            raise ValueError("Audit profile restricted to V8/V9")
    elif profile == "rc1":
        if (os.environ.get("RC_ALLOW_RENDER") != "true" or resolution not in ("540x960", "1080x1920")
                or not (branch == "rc1-ep02-production" or branch.startswith("rc1-ep02-recovery-"))):
            raise ValueError("RC1 execution not authorized")
    else:
        raise ValueError("Unknown profile")
    if stage not in ("pilot", "held", "regular") or not re.fullmatch(r"[a-f0-9]{64}", plan_id):
        raise ValueError("Invalid stage or plan ID")
    if Path.cwd().resolve() != ROOT:
        raise ValueError("Run from trusted repository root")
    return {**shard, "profile": profile, "stage": stage,
            "kind": "synthetic_audit" if profile == "audit" else "historical_render",
            "resolution": resolution, "scope": scope_from_env(), "plan_id": plan_id}


def inventory(folder, first, last, extension):
    expected = [f"{f:04d}{extension}" for f in range(first, last + 1)]
    paths = sorted(folder.iterdir(), key=lambda p: p.name)
    actual = [p.name for p in paths if p.suffix == extension]
    if actual != expected:
        raise ValueError("Frame output sequence missing, duplicated or unexpected")
    result = []
    for name in expected:
        p = folder / name
        if p.is_symlink() or not p.is_file() or p.stat().st_size <= 0:
            raise ValueError("Missing, empty or nonregular frame output")
        result.append(p.stat().st_mtime_ns)
    return result


def timing(stamps, wall_start, wall_end, mono_duration):
    if not stamps or not all(type(x) is int for x in stamps):
        raise ValueError("Missing completion timestamps")
    # Monotonic time measures phases; wall time is needed for file metadata.
    # Reject stale timestamps, backwards order and significant clock movement.
    if wall_end < wall_start or abs((wall_end - wall_start) - mono_duration) > 250_000_000:
        raise ValueError("Wall/monotonic clock disagreement")
    if stamps[0] < wall_start - 5_000_000 or stamps[-1] > wall_end + 5_000_000:
        raise ValueError("Frame timestamp outside render phase")
    if any(b <= a for a, b in zip(stamps, stamps[1:])):
        raise ValueError("Frame completion times not strictly increasing")
    warm = (stamps[-1] - stamps[0]) / NS
    if warm > mono_duration / NS + 0.01:
        raise ValueError("Frame interval exceeds observed render phase")
    return {"source": "filesystem_mtime", "saved_frames": len(stamps),
            "warm_intervals": len(stamps) - 1, "warm_seconds": warm,
            "first_completion_ns": stamps[0], "last_completion_ns": stamps[-1],
            "completion_offsets_ns": [x - stamps[0] for x in stamps]}


def run_phase(path, phase):
    ident = context()
    if phase == "setup":
        if path.exists() or Path("shard").exists():
            raise ValueError("Refuse stale workload or timing state")
        state = {"identity": ident, "started_ns": time.monotonic_ns(),
                 "observed_start_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                 "phases": {}}
    else:
        state = read(path)
        if state["identity"] != ident or set(state["phases"]) != set(PHASES[:PHASES.index(phase)]):
            raise ValueError("Incorrect phase order or execution identity")
        if any(p.get("exit_code") != 0 for p in state["phases"].values()):
            raise ValueError("Cannot continue after failed phase")
    wall_start, start = time.time_ns(), time.monotonic_ns()
    state["phases"][phase] = {"started_ns": start, "wall_started_ns": wall_start}
    atomic_json(path, state)
    rc = 1
    try:
        rc = execute(ident["profile"], phase, ident, ident["resolution"])
        if rc < 0:
            rc = 128 - rc
        end, wall_end = time.monotonic_ns(), time.time_ns()
        if rc == 0 and phase == "render":
            # Inventory correctness is a workload check. Timing-only errors
            # preserve a valid render and prevent adaptive use of bad samples.
            stamps = inventory(Path("shard/frames"), ident["first"], ident["last"], suffix(ident["profile"]))
            try:
                state["frame_timing"] = timing(stamps, wall_start, wall_end, end - start)
            except ValueError as exc:
                state["timing_error"] = str(exc)
                print("::warning::Render output exists; frame telemetry unavailable")
        if rc == 0 and phase == "encode":
            output = output_path(ident["profile"], ident)
            if output.is_symlink() or not output.is_file() or output.stat().st_size <= 0:
                raise ValueError("Expected encoded output missing")
    except Exception as exc:
        rc = 1
        state["workload_error_type"] = type(exc).__name__
        print(f"::error::Workload phase {phase} failed ({type(exc).__name__})")
    finally:
        end = time.monotonic_ns()
        state["phases"][phase].update({"ended_ns": end, "seconds": (end - start) / NS, "exit_code": rc})
        atomic_json(path, state)
    print(f"RC_PHASE={phase} seconds={state['phases'][phase]['seconds']:.6f} exit={rc}")
    return rc


def begin_upload(path):
    state = read(path)
    if state["identity"] != context() or set(state["phases"]) != set(PHASES):
        raise ValueError("Upload preparation state mismatch")
    if any(state["phases"][k].get("exit_code") != 0 for k in PHASES):
        raise ValueError("Upload requires successful workload")
    state["upload_started_ns"] = time.monotonic_ns()
    atomic_json(path, state)


def make_receipt(state, upload_outcome, aid, sha, end_ns):
    ident = state["identity"]
    phases = state["phases"]
    receipt = {**ident, "schema": 1, "status": "incomplete",
               "observed_start_utc": state["observed_start_utc"],
               "observed_end_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
               "work_seconds": (end_ns - state["started_ns"]) / NS,
               "phase_seconds": {k: v.get("seconds") for k, v in phases.items()},
               "phase_exit_codes": {k: v.get("exit_code") for k, v in phases.items()},
               "upload_outcome": upload_outcome,
               "upload_seconds": (end_ns - state["upload_started_ns"]) / NS if "upload_started_ns" in state else None,
               "artifact_name": artifact_name(ident["profile"], ident["stage"], ident["name"], ident["scope"]["attempt"])}
    for key in PHASES:
        receipt[key + "_seconds"] = phases.get(key, {}).get("seconds")
    if set(phases) != set(PHASES) or any(phases[k].get("exit_code") != 0 for k in PHASES):
        receipt["status"] = "workload_failed"
        return receipt
    if upload_outcome != "success" or not re.fullmatch(r"[1-9][0-9]*", aid or ""):
        receipt["status"] = "upload_failed"
        return receipt
    sha = (sha or "").removeprefix("sha256:").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        receipt["status"] = "invalid_artifact_digest"
        return receipt
    receipt["artifact_id"] = int(aid)
    receipt["artifact_digest"] = "sha256:" + sha
    if "frame_timing" not in state or receipt["upload_seconds"] is None:
        receipt["status"] = "invalid_telemetry"
        receipt["timing_error"] = state.get("timing_error", "Missing phase timing")
        return receipt
    receipt.update(state["frame_timing"])
    required = [receipt[k + "_seconds"] for k in PHASES] + [receipt["upload_seconds"], receipt["work_seconds"]]
    if (any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in required)
            or receipt["work_seconds"] + 0.01 < sum(required[:-1])
            or receipt["warm_seconds"] > receipt["render_seconds"] + 0.01):
        receipt["status"] = "invalid_telemetry"
        return receipt
    receipt["status"] = "success"
    return receipt


def finish(path, output):
    state = read(path)
    if state["identity"] != context():
        raise ValueError("Receipt scope mismatch")
    r = make_receipt(state, os.environ.get("RC_UPLOAD_OUTCOME", ""),
                     os.environ.get("RC_ARTIFACT_ID", ""), os.environ.get("RC_ARTIFACT_DIGEST", ""),
                     time.monotonic_ns())
    atomic_json(output / (r["name"] + ".json"), r)
    print("RC_TELEMETRY=" + json.dumps({k: r.get(k) for k in (
          "name", "stage", "status", "setup_seconds", "render_seconds",
          "encode_seconds", "upload_seconds", "warm_seconds", "saved_frames", "artifact_id")}))
    if r["status"] != "success":
        print("::warning::Telemetry is incomplete; do not use this receipt for adaptation")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=(*PHASES, "begin-upload", "finish"))
    p.add_argument("--state", type=Path, default=Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "rc-v8-state.json")
    p.add_argument("--output", type=Path, default=Path("rc-telemetry"))
    a = p.parse_args()
    if a.operation in PHASES:
        raise SystemExit(run_phase(a.state, a.operation))
    if a.operation == "begin-upload":
        begin_upload(a.state)
    else:
        finish(a.state, a.output)


if __name__ == "__main__":
    main()
