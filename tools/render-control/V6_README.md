# Render Control V6 — multiwave production integration

Scope: infrastructure only. No new video render. The actual production workflow file is integrated on the isolated V6 branch; its original production/recovery branch triggers are unchanged. Do not resume the stopped EP02 video project or deploy this branch to a production branch merely to test it.

## What changed

- `multiwave.py`: list scheduling on 1–20 configured production runner slots (the standalone scheduler supports up to 256 virtual slots). Jobs may outnumber slots. Compare original FIFO, longest-first, and contiguous weighted partitions. Search an explicit job-count range within runner-time and predicted job-duration budgets. Select the best modeled feasible candidate, retaining exact coverage.
- `matrix_plan.py`: wraps the validated output of the existing `rc1-ep02/shards.py` and supplies `matrix` and `max_parallel` to GitHub Actions.
- `.github/workflows/rc1-ep02-production.yml`: prepare invokes the adapter; the render matrix uses its max_parallel output. Rendering, assets, encoder, upload and assembly steps remain unchanged. The absent scheduler configuration retains the existing matrix and cap of 20. Opt-in weighted scheduling is not automatically activated.
- `test_multiwave.py`: deterministic overlap, multiwave replay, budget, recovery identity, input and revision tests.
- `.github/workflows/render-control-v6-audit.yml`: harmless five-shard matrix audit, max_parallel=2, exact 204-frame identity coverage. Writes receipt JSON only; does not run Blender.

## Future authorized production request

A scheduler configuration in an otherwise valid render-request.json may select legacy or weighted_multiwave. Do NOT write such a request now: the existing production triggers would dispatch a real render on their matching branches.

```json
{
  "scheduler": {
    "kind": "weighted_multiwave",
    "evidence_run": 48241882363,
    "max_parallel": 2,
    "max_extra_runner_seconds": 0
  }
}
```

This example requires the compatible R4 scene revision and 540x960 frame coverage; it is not a request to render. min_jobs and max_jobs optionally bound candidate partitions; by default they equal the original job count. max_job_seconds defaults to 9000 predicted seconds. Recovery or smoke mode must preserve existing boundaries, not renumber artifacts. max_parallel is strictly 1–20. Unknown, mismatching, mixed-resolution, incomplete or overlapping evidence is rejected rather than estimated. Use explicit legacy mode for frames without compatible evidence. Scene inputs and render contract are checked against the immutable source commit; the one allowed setup-script transition is the previously verified pinned Blender-download fix.

## Verified replay

R3: 772 frames, 17 original jobs, healthy setup scenario from V5, max_extra_runner_seconds=300. Original vs selected predicted completion seconds:

| Slots | Original FIFO | Selected | Savings | Extra cumulative runner seconds |
|---:|---:|---:|---:|---:|
| 2 | 10368.295 | 10368.295 | 0 | 0 |
| 4 | 5442.278 | 5383.760 | 58.518 | 214.030 |
| 8 | 2818.130 | 2818.130 | 0 | 0 |
| 12 | 2235.105 | 1938.305 | 296.800 | 0 |
| 20 | 1764.193 | 1291.945 | 472.249 | 214.030 |

Four-slot adaptive search over 10–20 jobs, no extra modeled runner seconds: selects 13 jobs, 5425.519 vs 5442.278 seconds; saves 16.758 elapsed seconds and 325.408 cumulative runner seconds. R4: 204 frames in five disconnected regions; same-count comparisons preserve coverage and no false gain is claimed.

The first audit run 48268679095 passed the ten V5+V6 unit tests but failed in the integration step because a literal Actions expression in the static assertion was evaluated before matrix outputs existed. First repair 48268771664 malformed the test YAML (no jobs). The audit was restored and the assertion no longer contains the literal interpolation sequence. Corrected audit: 48268849004, all seven jobs succeeded. Verified result from job 148181530306 at 2026-12-09T09:16:06.3698611Z: five shard jobs, configured parallelism 2, measured peak receipt work 2, exact 204-frame coverage, PASS, rendered_video=false. Plan artifact 16266571006; result artifact 16266660892. These are receipt-work measurements, not media render timings.

## Limitations

This is multiwave support, not unlimited runners. Virtual lanes model list scheduling; GitHub controls job dispatch and may not respect matrix order. The 20-slot production cap remains. Multiwave search is heuristic, not a proof of global optimum. The replay is not an independent render benchmark. Queue time, shared prepare/assembly and billing are excluded. More aggressive partitions can change startup counts; enforce the modeled budget and keep a conservative real timeout. No video quality/seam validation was run. Production integration is present in code on V6, not deployed or exercised on the stopped production project. Keep these distinctions in any handoff.
