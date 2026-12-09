# Render Control V8 — reusable executor and automatic telemetry

Scope: infrastructure only. EP02 production remains stopped. V8 does not alter the V6 production workflow or dispatch an EP02 render. All new code is on render-control-v8.

## Shared workflow contract

`.github/workflows/render-control-execute.yml` is a local reusable GitHub Actions workflow. A trusted caller supplies validated matrix JSON, max_parallel (1–20), renderer profile, stage (pilot/held/regular), resolution and plan digest. It validates the matrix before expanding jobs. Each shard uses the same execution and telemetry contract. The current profiles are audit (no media, only small .tick markers) and rc1 (future explicitly authorized production only). RC1 is forbidden on the V8 audit branch; allow_render must explicitly be true and the branch and frame request must pass the production guards. The pinned engine, setup, renderer and encoding parameters are preserved in renderer_profiles.py. Other projects should add a trusted renderer profile rather than accept arbitrary shell text in inputs.

## What is measured automatically

- Setup, rendering, encoding and upload-boundary elapsed seconds using the runner's monotonic clock.
- Fresh output frame inventory and strictly increasing filesystem modification times after successful render. A frame's mtime is a file-completion proxy, not an internal renderer timer. Reject stale, missing, empty, nonregular, out-of-order or clock-inconsistent samples.
- Encode output validation (RC1 checks the existing ffprobe frame count). Upload duration includes the Actions step boundary, not just network transfer.
- Receipt binds run, attempt, commit, plan, range, stage, artifact ID and digest. Performance receipts have a separate artifact prefix and never enter the shot assembly glob.
- telemetry_verify.py checks receipt identity, phases, exact range coverage and matching output artifact metadata via the V1 paginated status snapshot. Incomplete/invalid receipts prevent V7 adaptation. Receipt timing failure is distinguished from render or upload failure. A collector or runner crash can still prevent a receipt; native failure/recovery policy applies. No automatic retry or cancellation.

## Existing tools reused

- V1 status.py: live run/artifact snapshot for verification.
- V2 notify.py: existing optional issue inbox notices; not invoked by this audit and not granted write permissions by the reusable executor. A trusted caller may opt in separately.
- V3 recovery_plan.py, retry_audit.py, artifact_manager.py: unchanged explicit retry and verified retrieval tools; do not automatically retry a workload merely because telemetry is missing.
- V4 profiler.py: historical logs and comparable frame timings.
- V5 scheduler.py, V6 multiwave.py and matrix_plan.py: weighted model and validated matrix.
- V7 adaptive.py: pilot/held planner, bounded per-beat speed factors and budgeted replan. V8 verifies live receipts before invoking this same planner.

The audit workflow calls the same reusable executor twice (pilot and held) and checks exact coverage, unchanged completed work, measured synthetic slowdown and matching live artifact digests. It does not render media. Historical replay tests also exercise the saved R3 evidence; this is not a live Blender benchmark.

## Deployment limits

This is a shared executor plus an audited staged caller, not a full drop-in workflow for every project. Actual RC1 integration remains gated and untested on a real render. Assembly, asset compatibility, approval markers and scene-specific validation are still the caller's responsibility. Setup measurements begin after checkout/cache restore, so do not count full runner start/queue time. No claim of actual render acceleration, billing savings or ChatGPT tokens. No external service, continuous poller or ability to wake an inactive chat. Keep production stopped until an explicit new production request.

Audit commit 938b4e905ada13974a30c153780aecdb707ccc5e. See the verified audit below.


## Verified audit result

Run 48271763823, commit 938b4e905ada13974a30c153780aecdb707ccc5e: 11/11 jobs successful, 13/13 unit and historical replay tests passed. The same workflow_call executor was invoked for two pilot shards and four held shards. Both stages passed exact coverage, scope, phase and output artifact digest checks against live GitHub metadata. Pilot 8 units, held 20 units, total 28 distinct synthetic units; no media rendered. V7 measured a slowdown factor of 2.0016415 and selected four remaining jobs instead of five. Modeled held-stage time 3.401312 versus 3.501312 seconds; not measured end-to-end savings. Final verification 2026-12-09T09:34:00.0572100Z (16:34:00 ICT), job 148192041866. Summed observed phase seconds over all six jobs: setup 0.301253192, synthetic render 8.813362909, encode 0.003346786, upload-boundary 9.257574965, observed work 19.935706314. Setup timing excludes checkout/cache; observed work excludes initial runner startup. Result artifact 16266409388, digest sha256:9f100211e9b8a1bedc893f6a775baae372c6b3ed2ff969ac9773fde6c356d228. Six output artifacts and six separate telemetry artifacts, plus initial/adapted/result, total 15. No additional render or production request. The two extra validate jobs and artifact transfers introduce overhead; prefer a single stage when adaptation is not worthwhile. Telemetry verification checks live metadata, not independently downloaded output bytes or visual approval. Timing-only sample failures can preserve workload output; a failure of the collector itself during the execution step can still fail the job. Production renderer path remains unexercised.
