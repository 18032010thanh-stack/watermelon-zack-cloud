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

Audit commit 938b4e905ada13974a30c153780aecdb707ccc5e. Check the actual workflow result before marking V8 PASS.
