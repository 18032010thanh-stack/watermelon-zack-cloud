#!/usr/bin/env python3
"""Bounded two-stage adaptive planning; never changes an issued matrix.

A completed pilot shard must provide comparable first/last frame-save timings.
Setup delays are separate from frame speed. Unissued ranges alone may change.
The synthetic CLI mode is infrastructure testing only, never render evidence.
"""
import argparse
import hashlib
import json
import math
import os
import statistics
from pathlib import Path

from scheduler import coverage, load_model, read_evidence, seconds, us
from multiwave import search
from matrix_plan import decode_matrix, verify_compatibility

VERSION = 1
MIN_SAMPLES = 2
RATIO_LIMIT = (0.5, 2.5)
SAMPLE_SPREAD = 1.5
SOURCE_KINDS = {"historical_render", "synthetic_audit"}


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return hashlib.sha256(encode(obj).encode("utf-8")).hexdigest()


def matrix(parts):
    return {"include": [{"beat": b, "first": a, "last": z, "name": f"{b}-{a:04d}"}
                        for b, a, z in parts]}


def identity(model):
    return digest({"source_run": model["source_run"], "source_sha": model["source_sha"],
                   "resolution": model["resolution"], "kind": model["kind"],
                   "setup_us": model["setup_us"], "fixed": model["fixed"],
                   "weights": [(b, f, w) for (b, f), w in sorted(model["weights"].items())],
                   "baseline": sorted(model["baseline"])})


def check_scope(scope):
    if set(scope) != {"repository", "run_id", "attempt", "head_sha"}:
        raise ValueError("Incomplete execution scope")
    if (not isinstance(scope["repository"], str) or not scope["repository"]
            or not isinstance(scope["head_sha"], str) or not scope["head_sha"]
            or type(scope["run_id"]) is not int or scope["run_id"] <= 0
            or type(scope["attempt"]) is not int or scope["attempt"] <= 0):
        raise ValueError("Invalid execution scope")


def initialize(model, scope, slots, min_jobs=None, max_jobs=None, extra_seconds=0,
               max_job_seconds=9000, preserve_boundaries=False):
    check_scope(scope)
    if model["kind"] not in SOURCE_KINDS:
        raise ValueError("Unknown timing evidence kind")
    if type(slots) is not int or not 2 <= slots <= 20:
        raise ValueError("Adaptation needs at least two pilot slots; use V6 otherwise")
    coverage(model["baseline"], model["weights"])
    groups = {}
    for part in sorted(model["baseline"]):
        groups.setdefault(part[0], []).append(part)
    eligible = []
    for beat, parts in groups.items():
        sampled = [p for p in parts if p[2] > p[1]]
        if len(parts) >= 3 and len(sampled) >= 2:
            total = sum(w for (b, _), w in model["weights"].items() if b == beat)
            eligible.append((total, beat, sampled))
    eligible.sort(key=lambda x: (-x[0], x[1]))
    pilots = []
    # Reuse originally requested work; sample separated ranges, not extra renders.
    for _, _, parts in eligible[:slots // 2]:
        pilots.extend([parts[0], parts[-1]])
    if not pilots:
        raise ValueError("No comparable pilot pair with held work; use V6")
    pilot_set = set(pilots)
    held = [p for p in model["baseline"] if p not in pilot_set]
    if not held:
        raise ValueError("No unissued work remains")
    lo = len(held) if min_jobs is None else min_jobs
    hi = len(held) if max_jobs is None else max_jobs
    if not math.isfinite(extra_seconds) or extra_seconds < 0:
        raise ValueError("Invalid added runner-time budget")
    if not math.isfinite(max_job_seconds) or not 0 < max_job_seconds <= 9000:
        raise ValueError("Invalid job duration budget")
    held_keys = {(b, f) for b, a, z in held for f in range(a, z + 1)}
    pilot_keys = {(b, f) for b, a, z in pilots for f in range(a, z + 1)}
    if pilot_keys & held_keys or pilot_keys | held_keys != set(model["weights"]):
        raise AssertionError("Pilot and held coverage changed")
    # Preflight the original remaining plan and budget before starting pilots.
    held_model = {**model, "weights": {k: model["weights"][k] for k in held_keys},
                  "baseline": held}
    search(held_model, slots, lo, hi, extra_seconds, max_job_seconds, preserve_boundaries)
    result = {"schema": VERSION, "model_digest": identity(model), "scope": scope,
              "kind": model["kind"], "source_run": model["source_run"],
              "resolution": model["resolution"], "slots": slots,
              "pilot": matrix(pilots), "held": matrix(held),
              "pilot_frames": len(pilot_keys), "held_frames": len(held_keys),
              "options": {"min_jobs": lo, "max_jobs": hi,
                          "max_extra_runner_seconds": extra_seconds,
                          "max_job_seconds": max_job_seconds,
                          "preserve_boundaries": preserve_boundaries}}
    result["plan_id"] = digest(result)
    return result


def check_initial(model, initial):
    payload = dict(initial)
    expected_id = payload.pop("plan_id", None)
    if expected_id != digest(payload) or initial["model_digest"] != identity(model):
        raise ValueError("Initial plan or model identity changed")
    check_scope(initial["scope"])
    if initial["kind"] != model["kind"] or initial["resolution"] != model["resolution"]:
        raise ValueError("Plan evidence kind/resolution mismatch")
    p, pkeys = decode_matrix(initial["pilot"])
    h, hkeys = decode_matrix(initial["held"])
    if pkeys & hkeys or pkeys | hkeys != set(model["weights"]):
        raise ValueError("Initial coverage mismatch")
    if sorted(p + h) != sorted(model["baseline"]):
        raise ValueError("Initial plan changed original shard identities")
    if len(p) > initial["slots"] or not h:
        raise ValueError("Invalid pilot stage size")
    return p, h, hkeys


def valid_number(value, positive=False):
    return type(value) in (int, float) and math.isfinite(value) and (value > 0 if positive else value >= 0)


def receipt_ratios(model, initial, receipts):
    pilots, _, _ = check_initial(model, initial)
    expected = {f"{b}-{a:04d}": (b, a, z) for b, a, z in pilots}
    seen, by_beat, alerts, detail = set(), {}, [], []
    for r in receipts:
        name = r.get("name")
        if name not in expected or name in seen:
            raise ValueError("Unexpected or duplicate pilot receipt")
        seen.add(name)
        b, a, z = expected[name]
        if (r.get("scope") != initial["scope"] or r.get("plan_id") != initial["plan_id"]
                or r.get("kind") != model["kind"] or r.get("stage") != "pilot"
                or (r.get("beat"), r.get("first"), r.get("last")) != (b, a, z)):
            raise ValueError("Stale or mismatching pilot receipt")
        if r.get("status") != "success":
            raise ValueError(f"Pilot {name} is not successful; reconcile separately")
        if r.get("saved_frames") != z - a + 1 or r.get("warm_intervals") != z - a:
            raise ValueError("Pilot receipt has incorrect frame coverage")
        setup, warm, total = (r.get(k) for k in ("setup_seconds", "warm_seconds", "work_seconds"))
        if not valid_number(setup) or not valid_number(warm, True) or not valid_number(total, True):
            raise ValueError("Missing/invalid pilot timing")
        if total + 0.000001 < setup + warm:
            raise ValueError("Pilot timing phases contradict total duration")
        predicted = seconds(sum(model["weights"][(b, f)] for f in range(a + 1, z + 1)))
        if predicted <= 0:
            raise ValueError("Nonpositive predicted warm duration")
        ratio = warm / predicted
        if not math.isfinite(ratio) or ratio <= 0:
            raise ValueError("Invalid warm ratio")
        setup_threshold = max(120, 3 * seconds(model["setup_us"]))
        if setup > setup_threshold:
            alerts.append({"name": name, "type": "slow_setup", "observed_seconds": setup,
                           "threshold_seconds": setup_threshold})
        if ratio >= 1.5:
            alerts.append({"name": name, "type": "slow_warm_frames", "ratio": round(ratio, 6)})
        elif ratio <= 2 / 3:
            alerts.append({"name": name, "type": "fast_warm_frames", "ratio": round(ratio, 6)})
        by_beat.setdefault(b, []).append(ratio)
        detail.append({"name": name, "beat": b, "predicted_warm_seconds": predicted,
                       "measured_warm_seconds": warm, "setup_seconds": setup,
                       "work_seconds": total, "ratio": round(ratio, 6)})
    if seen != set(expected):
        raise ValueError("Missing pilot receipts; held work not released")
    factors = {}
    for b, ratios in sorted(by_beat.items()):
        factor, reason = 1.0, "insufficient_or_inconsistent_samples"
        if len(ratios) >= MIN_SAMPLES and max(ratios) / min(ratios) <= SAMPLE_SPREAD:
            factor = min(RATIO_LIMIT[1], max(RATIO_LIMIT[0], statistics.median(ratios)))
            reason = "bounded_median_of_consistent_samples"
        factors[b] = {"factor": factor, "samples": len(ratios),
                      "min_ratio": min(ratios), "max_ratio": max(ratios), "reason": reason}
    return factors, alerts, detail


def adapt(model, initial, receipts):
    _, held, keys = check_initial(model, initial)
    factors, alerts, details = receipt_ratios(model, initial, receipts)
    new_weights = {k: max(1, round(model["weights"][k] * factors.get(k[0], {}).get("factor", 1.0)))
                   for k in keys}
    updated = {**model, "weights": new_weights, "baseline": held}
    result = search(updated, initial["slots"], **initial["options"])
    _, chosen = decode_matrix(result["best"]["matrix"])
    if chosen != keys:
        raise AssertionError("Adaptation altered unissued frame coverage")
    return {"schema": VERSION, "plan_id": initial["plan_id"], "scope": initial["scope"],
            "kind": model["kind"], "factors": factors, "alerts": alerts,
            "pilot_receipts": details, "held_frames": len(keys), "held_schedule": result,
            "matrix": result["best"]["matrix"], "max_parallel": initial["slots"],
            "limitations": [
                "Only held work is replanned; already created/queued jobs are immutable.",
                "Requires all successful pilot receipts. Missing/failed samples stop release.",
                "Ratios are bounded per-beat estimates, not proof of future performance.",
                "Setup outliers do not scale frame weights. The added runner budget compares revised remaining plans.",
                "Stage boundary and extra planner startup introduce latency; use only when uncertainty justifies it."
            ]}


def synthetic_model():
    baseline = [("B01", i, i + 3) for i in range(1, 17, 4)]
    baseline += [("B02", i, i + 3) for i in range(1, 13, 4)]
    return {"kind": "synthetic_audit", "source_run": None, "source_sha": "synthetic-v1",
            "resolution": "none", "weights": {(b, f): 200000 for b, a, z in baseline for f in range(a, z + 1)},
            "baseline": baseline, "setup_us": 50000, "fixed": {"B01": 100000, "B02": 100000}}


def model_for(args):
    if args.demo:
        return synthetic_model()
    model = load_model(read_evidence(args.evidence))
    model["kind"] = "historical_render"
    if not args.matrix or not args.resolution:
        raise ValueError("Production evidence requires validated matrix and resolution")
    verify_compatibility(model, args.resolution)
    parts, keys = decode_matrix(json.loads(args.matrix.read_text()))
    if keys - model["weights"].keys():
        raise ValueError("Missing comparable frame weights; use V6 legacy plan")
    return {**model, "weights": {k: model["weights"][k] for k in keys}, "baseline": parts}


def scope_from_env():
    return {"repository": os.environ["GITHUB_REPOSITORY"], "run_id": int(os.environ["GITHUB_RUN_ID"]),
            "attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]), "head_sha": os.environ["GITHUB_SHA"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("init", "adapt"))
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--evidence", type=Path)
    parser.add_argument("--matrix", type=Path)
    parser.add_argument("--resolution")
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--min-jobs", type=int)
    parser.add_argument("--max-jobs", type=int)
    parser.add_argument("--extra-seconds", type=float, default=0)
    parser.add_argument("--preserve-boundaries", action="store_true")
    parser.add_argument("--initial", type=Path)
    parser.add_argument("--receipts", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    model = model_for(args)
    scope = scope_from_env()
    if args.phase == "init":
        report = initialize(model, scope, args.slots, args.min_jobs, args.max_jobs,
                            args.extra_seconds, preserve_boundaries=args.preserve_boundaries)
        selected = report["pilot"]
        cap = report["slots"]
    else:
        if args.initial is None or args.receipts is None:
            parser.error("adapt needs initial plan and receipt directory")
        initial = json.loads(args.initial.read_text())
        if initial["scope"] != scope:
            raise ValueError("Initial plan is from a different run/attempt/commit")
        receipts = [json.loads(p.read_text()) for p in sorted(args.receipts.glob("*.json"))]
        report = adapt(model, initial, receipts)
        selected = report["matrix"]
        cap = report["max_parallel"]
        print("ADAPTIVE_SUMMARY=" + encode({"factors": report["factors"], "alerts": report["alerts"],
                    "old_jobs": report["held_schedule"]["original"]["jobs"],
                    "new_jobs": report["held_schedule"]["best"]["jobs"],
                    "old_seconds": report["held_schedule"]["original"]["predicted_parallel_seconds"],
                    "new_seconds": report["held_schedule"]["best"]["predicted_parallel_seconds"],
                    "held_frames": report["held_frames"],
                    "extra_runner_seconds": report["held_schedule"]["predicted_extra_runner_seconds"]}))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    if args.github_output:
        with args.github_output.open("a") as f:
            f.write("matrix=" + encode(selected) + "\n")
            f.write("max_parallel=" + str(cap) + "\n")
            f.write("plan_id=" + report["plan_id"] + "\n")


if __name__ == "__main__":
    main()
