#!/usr/bin/env python3
"""Dry-run, contiguous, weighted render scheduler for one historical trace.

Optimizes the largest predicted shard cost with a fixed job count, when all
jobs fit in one parallel wave. Never dispatches/render/retries or edits inputs.
The first frame of each historical shard is estimated; warm save intervals
are measured. Model predictions are not independent performance benchmarks.
"""
import argparse
import json
import statistics
from pathlib import Path
from profiler import read_evidence, profile_evidence, events, FRAME, SHARD, elapsed, timestamp

UNIT = 1_000_000


def us(seconds):
    if seconds is None or seconds < 0:
        raise ValueError("Missing or invalid phase timing")
    return round(seconds * UNIT)


def seconds(microseconds):
    return round(microseconds / UNIT, 6)


def load_model(evidence, threshold=120, setup_override=None):
    p = profile_evidence(evidence, threshold)
    if not p["log_coverage_complete"] or not p["render_phase_coverage_complete"]:
        raise ValueError("Incomplete historical log/phase coverage")
    rows = [r for r in p["jobs"] if r["beat"]]
    if not rows or any(r["conclusion"] != "success" or not r["frame_sequence_matches"] for r in rows):
        raise ValueError("Require complete successful source shards")
    resolutions = {r["resolution"] for r in rows}
    if len(resolutions) != 1 or None in resolutions:
        raise ValueError("Require one verified resolution, not mixed or unknown")
    weights, fixed_samples, baseline = {}, {}, []
    estimated_first = 0
    for row in rows:
        beat, first, last, _ = SHARD.fullmatch(row["name"]).groups()
        first, last = int(first), int(last)
        start, stop = timestamp(row["render_started_at"]), timestamp(row["upload_started_at"])
        saved = []
        for t, message in events(evidence["selected_log_events"][str(row["job_id"])]):
            match = FRAME.search(message)
            if match and start <= timestamp(t) < stop:
                saved.append((int(match.group(1)), t))
        if [f for f, _ in saved] != list(range(first, last + 1)) or len(saved) < 2:
            raise ValueError("Missing frame timings, or a single-frame shard without warm samples")
        intervals = [us(elapsed(a[1], b[1])) for a, b in zip(saved, saved[1:])]
        if any(x <= 0 for x in intervals):
            raise ValueError("Nonpositive warm frame interval")
        # The first save also includes scene startup. Estimate its frame component
        # from the same shard; assign the residual to per-job overhead.
        first_proxy = round(statistics.median(intervals))
        frame_weights = [first_proxy] + intervals
        estimated_first += 1
        for frame, cost in zip(range(first, last + 1), frame_weights):
            if (beat, frame) in weights:
                raise ValueError("Overlapping source frame ranges")
            weights[(beat, frame)] = cost
        residual = us(row["observed_log_seconds"]) - us(row["setup_seconds"]) - sum(frame_weights)
        if residual < 0:
            raise ValueError("Negative inferred non-setup overhead")
        fixed_samples.setdefault(beat, []).append(residual)
        baseline.append((beat, first, last))
    healthy = [us(r["setup_seconds"]) for r in rows if r["setup_seconds"] <= threshold]
    if setup_override is None:
        if not healthy:
            raise ValueError("No healthy setup observation; supply an explicit setup scenario")
        setup = round(statistics.median(healthy))
        setup_source = "median of source setups <= threshold"
    else:
        setup = us(setup_override)
        setup_source = "explicit scenario assumption"
    nonsetup = {beat: round(statistics.median(samples)) for beat, samples in fixed_samples.items()}
    fixed = {beat: setup + cost for beat, cost in nonsetup.items()}
    return {
        "source_run": p["run_id"], "source_sha": p["head_sha"],
        "resolution": next(iter(resolutions)),
        "weights": weights, "fixed": fixed,
        "baseline": sorted(baseline), "setup_us": setup,
        "setup_source": setup_source, "nonsetup": nonsetup,
        "estimated_first_frames": estimated_first,
        "observed_log_window_seconds": p["summary"]["observed_log_window_seconds"],
        "observed_sum_job_log_seconds": p["summary"]["sum_job_log_seconds"],
        "healthy_setup_observations": len(healthy)
    }


def regions(weights):
    """Do not bridge an unrequested gap or combine different beats."""
    result = []
    for beat, frame in sorted(weights):
        if not result or result[-1][0] != beat or frame != result[-1][2] + 1:
            result.append((beat, frame, frame))
        else:
            b, first, _ = result[-1]
            result[-1] = (b, first, frame)
    return result


def frame_cost(shard, weights):
    b, first, last = shard
    return sum(weights[(b, f)] for f in range(first, last + 1))


def job_cost(shard, weights, fixed):
    return fixed[shard[0]] + frame_cost(shard, weights)


def coverage(parts, weights):
    seen = set()
    for beat, first, last in parts:
        if first > last:
            raise ValueError("Invalid shard range")
        for frame in range(first, last + 1):
            key = (beat, frame)
            if key not in weights or key in seen:
                raise ValueError("Unexpected or duplicate frame")
            seen.add(key)
    if seen != set(weights):
        raise ValueError("Missing frame")


def greedy_partition(weights, fixed, limit):
    """Minimum shard count at a fixed maximum cost for positive frame weights."""
    result = []
    for beat, first, last in regions(weights):
        capacity = limit - fixed[beat]
        start, used = first, 0
        for frame in range(first, last + 1):
            cost = weights[(beat, frame)]
            if cost > capacity:
                return None
            if used + cost > capacity:
                result.append((beat, start, frame - 1))
                start, used = frame, 0
            used += cost
        result.append((beat, start, last))
    return result


def optimize(weights, fixed, count):
    if not weights or any(v <= 0 for v in weights.values()):
        raise ValueError("Positive frame weights required")
    if any(v < 0 for v in fixed.values()):
        raise ValueError("Nonnegative overhead required")
    groups = regions(weights)
    if not len(groups) <= count <= len(weights):
        raise ValueError("Job count cannot cover contiguous requested regions")
    lo = max(fixed[b] + cost for (b, _), cost in weights.items())
    hi = max(job_cost(g, weights, fixed) for g in groups)
    while lo < hi:
        mid = (lo + hi) // 2
        candidate = greedy_partition(weights, fixed, mid)
        if candidate is None or len(candidate) > count:
            lo = mid + 1
        else:
            hi = mid
    result = greedy_partition(weights, fixed, lo)
    # Splitting a nonempty positive-weight shard never increases max job cost.
    while len(result) < count:
        largest = max((g for g in result if g[1] < g[2]),
                      key=lambda g: (frame_cost(g, weights), g))
        beat, first, last = largest
        total = frame_cost(largest, weights)
        prefix, best = 0, None
        for cut in range(first, last):
            prefix += weights[(beat, cut)]
            distance = abs(2 * prefix - total)
            if best is None or distance < best[0]:
                best = distance, cut
        result.remove(largest)
        result.extend([(beat, first, best[1]), (beat, best[1] + 1, last)])
    result.sort()
    coverage(result, weights)
    if max(job_cost(g, weights, fixed) for g in result) > lo:
        raise AssertionError("Partition exceeds optimum threshold")
    return result


def metrics(parts, weights, fixed):
    coverage(parts, weights)
    costs = [job_cost(g, weights, fixed) for g in parts]
    return {
        "jobs": len(parts),
        "frames": len(weights),
        "predicted_parallel_seconds": seconds(max(costs)),
        "predicted_sum_job_seconds": seconds(sum(costs)),
        "predicted_shortest_job_seconds": seconds(min(costs)),
        "shards": [{"beat": b, "first": first, "last": last,
                    "name": f"{b}-{first:04d}", "frames": last - first + 1,
                    "predicted_seconds": seconds(cost)}
                   for (b, first, last), cost in zip(parts, costs)]
    }


def simulate(model, slots, extra_jobs=0):
    weights, fixed, baseline = model["weights"], model["fixed"], model["baseline"]
    count = len(baseline)
    if slots < count:
        raise ValueError("Single-wave model requires slots >= original shard count")
    if extra_jobs < 0 or count + extra_jobs > slots:
        raise ValueError("Extra jobs exceed the explicit parallel limit")
    old = metrics(baseline, weights, fixed)
    same = metrics(optimize(weights, fixed, count), weights, fixed)
    choices = {"original_normalized": old, "weighted_same_count": same}
    if extra_jobs:
        choices["weighted_extra_slots"] = metrics(optimize(weights, fixed, count + extra_jobs), weights, fixed)
    for value in choices.values():
        value["predicted_saved_seconds"] = round(old["predicted_parallel_seconds"] - value["predicted_parallel_seconds"], 6)
        value["predicted_saved_percent"] = round(100 * value["predicted_saved_seconds"] / old["predicted_parallel_seconds"], 4)
        value["predicted_extra_runner_seconds"] = round(value["predicted_sum_job_seconds"] - old["predicted_sum_job_seconds"], 6)
    return {
        "schema": 1, "kind": "historical_trace_simulation_not_benchmark",
        "source_run": model["source_run"], "source_sha": model["source_sha"],
        "resolution": model["resolution"], "parallel_slots": slots,
        "requested_regions": [{"beat": b, "first": f, "last": l} for b, f, l in regions(weights)],
        "source_frames": len(weights), "first_frame_estimates": model["estimated_first_frames"],
        "warm_frame_measurements": len(weights) - model["estimated_first_frames"],
        "normalized_setup_seconds": seconds(model["setup_us"]), "setup_source": model["setup_source"],
        "healthy_setup_observations": model["healthy_setup_observations"],
        "nonsetup_overhead_seconds_by_beat": {b: seconds(v) for b, v in model["nonsetup"].items()},
        "observed_historical_log_window_seconds": model["observed_log_window_seconds"],
        "observed_historical_sum_job_log_seconds": model["observed_sum_job_log_seconds"],
        "scenarios": choices,
        "limitations": [
            "Single-wave model: every shard can start together; actual runner availability/queue not modeled.",
            "Same historical scene, settings and trace; no independent benchmark, no extrapolation to changed assets or resolution.",
            "First frame of each old shard is estimated from its warm median; startup residual and other overhead use per-beat medians.",
            "Common setup scenario is applied equally; the original slow-download incidents are not counted as scheduler savings.",
            "Predicted max shard time excludes common prepare/assembly and handoff; aggregate job seconds are not billing.",
            "No automatic dispatch, no production modifications; same-count option is preferred before spending extra runner time."
        ]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--slots", type=int, required=True)
    parser.add_argument("--extra-jobs", type=int, default=0)
    parser.add_argument("--setup-seconds", type=float)
    parser.add_argument("--slow-setup", type=float, default=120)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.slots < 1 or args.slow_setup <= 0:
        parser.error("Positive parallel slots and setup threshold required")
    model = load_model(read_evidence(args.evidence), args.slow_setup, args.setup_seconds)
    result = simulate(model, args.slots, args.extra_jobs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("SCHEDULE_SUMMARY=" + json.dumps({
        k: v for k, v in result.items() if k != "scenarios"
    } | {"scenarios": {k: {a: b for a, b in v.items() if a != "shards"} for k, v in result["scenarios"].items()}}, separators=(",", ":")))


if __name__ == "__main__":
    main()
