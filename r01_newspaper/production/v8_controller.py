"""Small V8 execution adapter around the existing R01 renderer and collectors.

Freezing a request is local only. Only an explicit push of v8_request.json on
r01-newspaper-final-v8 starts the workflow. Stages never advance automatically.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from common import ROOT, canonical_digest, collect_render_inputs, digest, load_config, render_identity, verify_author
from build_final_config import validate_snapshot, verify_workspace_inputs, write_json
from preview_batch import batch_groups

REPO = ROOT.parent.resolve()
REPOSITORY = "18032010thanh-stack/watermelon-zack-cloud"
BRANCH = "r01-newspaper-final-v8"
SCHEMA = "r01-v8-request/v1"
EXECUTION_FILES = [
    ".github/workflows/r01-v8-production.yml",
    "r01_newspaper/production/v8_controller.py",
    "r01_newspaper/production/common.py",
    "r01_newspaper/production/render_job.py",
    "r01_newspaper/production/preview_batch.py",
    "r01_newspaper/production/build_final_config.py",
    "r01_newspaper/production/collect_final_artifacts.py",
    "r01_newspaper/production/assemble_final.py",
    "r01_newspaper/production/author_source_lock.json",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def repo_path(value):
    path = (REPO / value).resolve()
    require(path.is_relative_to(REPO), "Input leaves the current project repository")
    return path


def lock(path):
    path = Path(path).resolve()
    require(path.is_relative_to(REPO), "Only repository inputs can be frozen")
    return {"repo_path": path.relative_to(REPO).as_posix(),
            "sha256": digest(path), "bytes": path.stat().st_size}


def verify_lock(entry):
    path = repo_path(entry["repo_path"])
    require(path.is_file() and path.stat().st_size == entry["bytes"]
            and digest(path) == entry["sha256"],
            "Frozen input changed: " + entry["repo_path"])
    return path


def check_gates(stage, gates, source_hash):
    needed = [] if stage in ("still", "motion_diagnostic") else ["still"] if stage == "motion" else ["still", "motion"]
    for name in needed:
        require(name in gates, "Missing actual visual-review evidence: " + name)
        path = verify_lock(gates[name])
        value = json.loads(path.read_text())
        require(value.get("status") in ("VISUAL_PASS", "PASS_WITH_MINOR"),
                "Visual review did not pass: " + name)
        require(value.get("render_inputs_sha256") == source_hash,
                "Visual review belongs to different scene/assets: " + name)
        require(bool(value.get("evidence")), "Visual review needs real image/clip evidence")
        for relative, expected in value.get("bake_hashes", {}).items():
            require(digest(repo_path(relative)) == expected,
                    "Reviewed animation changed: " + relative)


def load_request(path):
    path = Path(path).resolve()
    request = json.loads(path.read_text())
    require(request.get("schema") == SCHEMA, "Unsupported V8 request")
    require(request.get("repository") == REPOSITORY and request.get("branch") == BRANCH,
            "V8 request must target the dedicated R01 branch")
    require(request.get("execution_authorized") is True and bool(request.get("authorization_basis")),
            "Current user authorization must be recorded")
    require(request.get("stage") in ("still", "motion_diagnostic", "motion", "final"), "An explicit stage is required")
    require(1 <= request["max_parallel"] <= 20, "Concurrency must be between 1 and 20")
    require(10 <= request["timeout_minutes"] <= 60, "Unexpected job timeout")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        require(os.environ.get("GITHUB_REPOSITORY") == REPOSITORY, "Wrong runtime repository")
        require(os.environ.get("GITHUB_REF_NAME") == BRANCH, "Wrong runtime branch")
    config_path = verify_lock(request["config"])
    for entry in request["inputs"]:
        verify_lock(entry)
    config, bakes = load_config(config_path)
    # Recompute the source allowlist as well as checking listed files. This
    # catches added scene/assets/graphics files before opening the matrix.
    _, current_inputs, _ = render_identity(config, config["jobs"][0], request["author_source"])
    require(canonical_digest(current_inputs["render_inputs"]) == request["render_inputs_sha256"],
            "Scene input allowlist changed after the request was frozen")
    ids = {job["id"] for job in config["jobs"]}
    chosen = request["dispatch_job_ids"]
    require(chosen and len(chosen) == len(set(chosen)) and set(chosen).issubset(ids),
            "Dispatch must name unique jobs in the frozen config")
    grouped = [job_id for batch in request["batches"] for job_id in batch["jobs"]]
    require(sorted(grouped) == sorted(chosen), "Batches must cover every dispatched job once")
    require(1 <= len(request["batches"]) <= 256, "One GitHub matrix permits 1 to 256 batches")
    require(len({b["id"] for b in request["batches"]}) == len(request["batches"]), "Duplicate batch IDs")
    require(all(all(c.isalnum() or c in "_-" for c in b["id"]) for b in request["batches"]),
            "Unsafe batch ID")
    if request["stage"] == "still":
        require(all(j.get("frame_list") is not None for j in config["jobs"]), "Still stage needs explicit frames")
        require(not config.get("assemble"), "Still stage cannot assemble a video")
    else:
        require(all(j.get("frame_list") is None for j in config["jobs"]), "Motion needs contiguous native frames")
    if request["stage"] == "motion_diagnostic":
        require(config.get("phase") == "native_motion_diagnostic", "Explicit diagnostic phase required")
        require(not config.get("assemble") and not request.get("assemble"), "Diagnostic may never assemble a final film")
        require(config.get("resolution") == "1080x1920" and config.get("quality") == "final", "Keep native delivery settings")
        require(len(config["jobs"]) <= 12 and sum(int(j["end"])-int(j["start"])+1 for j in config["jobs"]) <= 180, "Bound diagnostic to 12 jobs and 180 frames")
        require(request.get("visual_status") == "NOT_REVIEWED" and not request.get("user_approved"), "Diagnostic cannot declare visual approval")
    if request["stage"] == "final":
        validate_snapshot(config)
        verify_workspace_inputs(config)
        require(config["phase"] == "final" and config["resolution"] == "1080x1920", "Wrong final scope/settings")
    check_gates(request["stage"], request["gates"], request["render_inputs_sha256"])
    return request, config, bakes, config_path


def freeze(args):
    config_path = args.config.resolve()
    config, bakes = load_config(config_path)
    author = verify_author(args.author_root)
    identities = {}
    profiles = {}
    source_hash = None
    inputs = {}
    input_snapshot = collect_render_inputs()
    for relative, expected in input_snapshot.items():
        entry = lock(ROOT / relative)
        require(entry["sha256"] == expected, "Source changed during freeze")
        inputs[entry["repo_path"]] = entry
    for job in config["jobs"]:
        identity, values, settings = render_identity(config, job, author, input_snapshot=input_snapshot)
        profiles[job["id"]] = settings["render_profile"]
        if config.get("schema") == "r01-final-config/v1":
            require(job.get("expected_render_identity") == identity,
                    "Final config identity is stale: " + job["id"])
        identities[job["id"]] = identity
        got_hash = canonical_digest(values["render_inputs"])
        require(source_hash in (None, got_hash), "Source changed during freeze")
        source_hash = got_hash
        entry = lock(ROOT / job["bake"])
        inputs[entry["repo_path"]] = entry
    require(collect_render_inputs() == input_snapshot, "Source changed during freeze")
    for relative in EXECUTION_FILES:
        inputs[relative] = lock(repo_path(relative))
    gates = {}
    for value in args.gate:
        name, sep, relative = value.partition("=")
        require(sep and name in ("still", "motion"), "Gate syntax: still=PATH or motion=PATH")
        gates[name] = lock(Path(relative))
    check_gates(args.stage, gates, source_hash)
    all_ids = [job["id"] for job in config["jobs"]]
    selected = args.only_job or config.get("dispatch_job_ids", all_ids)
    selected_set = set(selected)
    if config.get("batches"):
        groups = [{"id": b["id"], "jobs": [j for j in b["jobs"] if j in selected_set]}
                  for b in config["batches"]]
        groups = [b for b in groups if b["jobs"]]
    elif args.stage == "still":
        groups = [{"id": b["id"], "jobs": [j for j in b["jobs"] if j in selected_set]}
                  for b in batch_groups(config)]
        groups = [b for b in groups if b["jobs"]]
    else:
        groups = [{"id": f"batch_{i + 1:03d}", "jobs": [job_id]}
                  for i, job_id in enumerate(selected)]
    request = {"schema": SCHEMA, "stage": args.stage, "repository": REPOSITORY, "branch": BRANCH,
               "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "execution_authorized": True, "authorization_basis": args.authorization,
               "config": lock(config_path), "render_inputs_sha256": source_hash,
               "author_source": author, "expected_render_identities": identities,
               "render_profiles": profiles,
               "inputs": [inputs[k] for k in sorted(inputs)], "gates": gates,
               "dispatch_job_ids": selected, "batches": groups,
               "max_parallel": args.max_parallel, "timeout_minutes": args.timeout_minutes,
               "assemble": args.stage == "final" and bool(config.get("assemble")) and set(selected) == set(all_ids),
               "visual_status": "NOT_REVIEWED", "user_approved": False}
    write_json(args.request, request)
    load_request(args.request)
    print(json.dumps({"request": str(args.request.resolve()), "stage": args.stage,
                      "config_sha256": request["config"]["sha256"], "render_inputs_sha256": source_hash,
                      "jobs": len(selected), "batches": len(groups), "assemble": request["assemble"],
                      "dispatch_performed": False}))


def plan(args):
    request, config, _, _ = load_request(args.request)
    outputs = {"matrix": json.dumps({"include": [{"id": b["id"]} for b in request["batches"]]}, separators=(",", ":")),
               "stage": request["stage"], "assemble": str(request["assemble"]).lower(),
               "max_parallel": str(request["max_parallel"]), "timeout_minutes": str(request["timeout_minutes"])}
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            for name, value in outputs.items():
                out.write(f"{name}={value}\n")
    print(json.dumps({"stage": request["stage"], "jobs": request["dispatch_job_ids"],
                      "batches": len(request["batches"]), "resolution": config["resolution"],
                      "quality": config["quality"], "assemble": request["assemble"]}))


def run_batch(args):
    request, config, _, config_path = load_request(args.request)
    author = verify_author(args.author_root)
    batch = next(b for b in request["batches"] if b["id"] == args.batch)
    jobs = {j["id"]: j for j in config["jobs"]}
    input_snapshot = collect_render_inputs()
    for job_id in batch["jobs"]:
        require(render_identity(config, jobs[job_id], author, input_snapshot=input_snapshot)[0] == request["expected_render_identities"][job_id],
                "Render identity changed: " + job_id)
    args.out.mkdir(parents=True, exist_ok=True)
    receipt = {"schema": "r01-v8-batch/v1", "stage": request["stage"], "batch": args.batch,
               "request_sha256": digest(args.request), "config_sha256": digest(config_path),
               "repo_head": os.environ.get("GITHUB_SHA"), "run_id": os.environ.get("GITHUB_RUN_ID"),
               "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"), "jobs": [], "visual_status": "NOT_REVIEWED"}
    cpu_info = Path("/proc/cpuinfo")
    cpu_model = next((line.split(":", 1)[1].strip() for line in cpu_info.read_text().splitlines()
                      if line.startswith("model name")), None) if cpu_info.exists() else None
    receipt["worker"] = {"runner_name": os.environ.get("RUNNER_NAME"),
                         "runner_os": os.environ.get("RUNNER_OS"),
                         "runner_arch": os.environ.get("RUNNER_ARCH"),
                         "logical_cpus": os.cpu_count(), "cpu_model": cpu_model,
                         "job_execution": "Sequential subprocesses on this one matrix worker"}
    write_json(args.out / "request_snapshot.json", request)
    for job_id in batch["jobs"]:
        started = time.monotonic()
        code = subprocess.call([sys.executable, str(ROOT / "production/render_job.py"),
                                "--config", str(config_path), "--job", job_id,
                                "--author-root", str(args.author_root.resolve()),
                                "--out", str((args.out / job_id).resolve()), "--blender", args.blender])
        receipt["jobs"].append({"job": job_id, "returncode": code,
                                "wall_seconds": round(time.monotonic() - started, 3)})
        write_json(args.out / "batch_receipt.json", receipt)
    failures = [j["job"] for j in receipt["jobs"] if j["returncode"]]
    receipt.update(failed_jobs=failures, status="FAILED" if failures else "COMPLETED_TECHNICAL_ONLY")
    write_json(args.out / "batch_receipt.json", receipt)
    if failures:
        raise SystemExit(1)


def assemble(args):
    request, _, _, config_path = load_request(args.request)
    require(request["stage"] == "final" and request["assemble"], "This request does not authorize full aggregation")
    args.out.mkdir(parents=True, exist_ok=True)
    selection = args.out / "selection.json"
    subprocess.run([sys.executable, str(ROOT / "production/collect_final_artifacts.py"), "select",
                    "--config", str(config_path), "--inputs", str(args.inputs.resolve()),
                    "--expected-head", args.expected_head, "--expected-run", args.expected_run,
                    "--out", str(selection.resolve()), "--decode"], check=True)
    subprocess.run([sys.executable, str(ROOT / "production/assemble_final.py"), "silent",
                    "--config", str(config_path), "--selection", str(selection.resolve()),
                    "--out", str(args.out.resolve())], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("freeze", help="Freeze an explicit config locally; never push or render")
    f.add_argument("--config", type=Path, required=True)
    f.add_argument("--request", type=Path, required=True)
    f.add_argument("--stage", choices=["still", "motion_diagnostic", "motion", "final"], required=True)
    f.add_argument("--author-root", type=Path, required=True)
    f.add_argument("--max-parallel", type=int, default=8)
    f.add_argument("--timeout-minutes", type=int, default=45)
    f.add_argument("--only-job", action="append")
    f.add_argument("--gate", action="append", default=[])
    f.add_argument("--authorization", default="Current user request on 2026-12-11 explicitly authorizes Blender reconstruction, GitHub rendering through the final video, and three visual/motion/full-cut review passes.")
    f.set_defaults(func=freeze)
    p = sub.add_parser("plan")
    p.add_argument("--request", type=Path, required=True)
    p.set_defaults(func=plan)
    r = sub.add_parser("run-batch")
    r.add_argument("--request", type=Path, required=True)
    r.add_argument("--batch", required=True)
    r.add_argument("--author-root", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--blender", default="blender")
    r.set_defaults(func=run_batch)
    a = sub.add_parser("assemble")
    a.add_argument("--request", type=Path, required=True)
    a.add_argument("--inputs", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--expected-head", required=True)
    a.add_argument("--expected-run", required=True)
    a.set_defaults(func=assemble)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
