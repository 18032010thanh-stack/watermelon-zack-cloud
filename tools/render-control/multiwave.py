#!/usr/bin/env python3
"""Multiwave scheduling over V5's measured frame weights.

List scheduling is a forecast, not a guaranteed GitHub matrix dispatch order.
No dispatch, retries, network access or renderer changes.
"""
import heapq
import math
from scheduler import optimize, coverage, regions, job_cost, seconds, us


def schedule(parts, weights, fixed, slots, longest_first=False):
    if type(slots) is not int or not 1 <= slots <= 256:
        raise ValueError("Invalid parallel capacity")
    coverage(parts, weights)
    if not parts or any(job_cost(p, weights, fixed) <= 0 for p in parts):
        raise ValueError("Positive job durations required")
    tasks = [(p, job_cost(p, weights, fixed)) for p in parts]
    if longest_first:
        tasks.sort(key=lambda x: (-x[1], x[0]))
    free = [(0, i) for i in range(slots)]
    heapq.heapify(free)
    rows = []
    total = 0
    for (beat, first, last), cost in tasks:
        start, lane = heapq.heappop(free)
        end = start + cost
        heapq.heappush(free, (end, lane))
        total += cost
        rows.append({"beat": beat, "first": first, "last": last,
                     "name": f"{beat}-{first:04d}", "lane": lane + 1,
                     "start_seconds": seconds(start), "end_seconds": seconds(end),
                     "predicted_seconds": seconds(cost)})
    makespan = max(t for t, _ in free)
    lower = max(max(c for _, c in tasks), (total + slots - 1) // slots)
    return {"jobs": len(parts), "slots": slots,
            "predicted_parallel_seconds": seconds(makespan),
            "predicted_sum_job_seconds": seconds(total),
            "fixed_partition_lower_bound_seconds": seconds(lower),
            "idle_slot_seconds": seconds(slots * makespan - total),
            "shards": rows,
            "matrix": {"include": [{k: r[k] for k in ("beat", "first", "last", "name")} for r in rows]}}


def search(model, slots, min_jobs=None, max_jobs=None, max_extra_runner_seconds=0,
           max_job_seconds=9000, preserve_boundaries=False):
    weights, fixed, baseline = model["weights"], model["fixed"], model["baseline"]
    count = len(baseline)
    lo = count if min_jobs is None else min_jobs
    hi = count if max_jobs is None else max_jobs
    if type(lo) is not int or type(hi) is not int or not len(regions(weights)) <= lo <= hi <= min(256, len(weights)):
        raise ValueError("Invalid job budget for exact contiguous coverage")
    if hi - lo > 64:
        raise ValueError("Limit candidate job-count range to 65 values")
    if not math.isfinite(max_extra_runner_seconds) or max_extra_runner_seconds < 0:
        raise ValueError("Invalid runner-time budget")
    if not math.isfinite(max_job_seconds) or max_job_seconds <= 0:
        raise ValueError("Invalid per-job runtime budget")
    if preserve_boundaries and (lo != count or hi != count):
        raise ValueError("Preserve-boundaries mode cannot change job count")
    old = schedule(baseline, weights, fixed, slots)
    budget = old["predicted_sum_job_seconds"] + max_extra_runner_seconds
    candidates = []
    def consider(label, parts, lpt):
        if not lo <= len(parts) <= hi:
            return
        if any(job_cost(p, weights, fixed) > us(max_job_seconds) for p in parts):
            return
        result = schedule(parts, weights, fixed, slots, longest_first=lpt)
        if result["predicted_sum_job_seconds"] <= budget + 0.000001:
            candidates.append((label, result))
    consider("original_fifo", baseline, False)
    consider("original_longest_first", baseline, True)
    if not preserve_boundaries:
        for n in range(lo, hi + 1):
            parts = optimize(weights, fixed, n)
            consider(f"weighted_{n}_longest_first", parts, True)
            consider(f"weighted_{n}_fifo", parts, False)
    if not candidates:
        raise ValueError("No feasible candidate within job-count, runtime and aggregate runner budgets")
    label, best = min(candidates, key=lambda entry: (
        entry[1]["predicted_parallel_seconds"], entry[1]["predicted_sum_job_seconds"],
        entry[1]["jobs"], entry[0]))
    def summary(r):
        return {k: v for k, v in r.items() if k not in ("shards", "matrix")}
    return {"schema": 2, "kind": "multiwave_prediction_not_benchmark",
            "source_run": model.get("source_run"), "source_sha": model.get("source_sha"),
            "resolution": model.get("resolution"), "frames": len(weights), "slots": slots,
            "selected": label, "original": old, "best": best,
            "candidate_count": len(candidates),
            "candidate_summaries": [{"label": name, **summary(r)} for name, r in candidates],
            "predicted_saved_seconds": round(old["predicted_parallel_seconds"] - best["predicted_parallel_seconds"], 6),
            "predicted_extra_runner_seconds": round(best["predicted_sum_job_seconds"] - old["predicted_sum_job_seconds"], 6),
            "constraints": {"min_jobs": lo, "max_jobs": hi,
                            "max_extra_runner_seconds": max_extra_runner_seconds,
                            "max_job_seconds": max_job_seconds,
                            "preserve_boundaries": preserve_boundaries},
            "limitations": [
                "Lanes are virtual runner slots; GitHub controls actual dispatch order and availability.",
                "Matrix is ordered as a dispatch hint, with no guarantee that GitHub follows that order.",
                "Multiwave list scheduling and candidate partition search are heuristic, not a global optimum.",
                "Same evidence/phase assumptions as V5; queue time, shared prepare/assembly, and billing excluded.",
                "Runtime and aggregate time budgets are modeled estimates, not enforced wall-clock guarantees."
            ]}
