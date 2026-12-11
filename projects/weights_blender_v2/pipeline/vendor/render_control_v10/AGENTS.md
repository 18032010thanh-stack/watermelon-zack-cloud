# AGENTS.md - Render operations contract

## 1. Scope and source of truth

Use the latest user-approved creative task and current project files. This package controls render execution only; it does not expand creative scope. Canonical infrastructure: `18032010thanh-stack/watermelon-zack-cloud`, commit `b5d3ff6b1523d6359217b9a5a182f50ab5b4d3aa` (Render Control V10). Author engine: `CocajolaOffical/town-story-engine`, commit `709befbdfc002d8065014fffa1e86fe174f5b930`, unless the current project explicitly pins another verified revision.

Reuse the existing author renderer, motion, camera, lighting and assets. Prefer existing source over generated replacements. Do not create V11+, repeat old benchmarks or read historical research. Do not modify main or resume a stopped film. Use a task-specific branch/workflow with an explicit current request. Respect asset redistribution permissions, repository access and the approved cost scope. Do not include credentials or restricted asset bytes in a public repository.

## 2. Normal production path (default)

1. **Check actual inputs:** verify current scene, bake, engine revision, rig, asset availability/rights, output settings, destination repository and branch. Record a stable task/shot identity and source/config hashes. Do not substitute an old map or old bake. Check any dependency artifact ID, digest and expiration; use a durable authorized source if the old artifact is unavailable.
2. **Runtime:** run `python VERIFY_SOURCE.py`; integrate `runtime/STEPS.yml` in the current job. Cache the original Blender 5.0.1 Linux x64 archive, check SHA-256 `8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09` before extraction, verify actual Blender version. The wrapper uses the pinned package/runtime section only. On cache miss it uses a bounded fallback to the official sources; do not assume a cache hit or speedup. Set `RC1_BLENDER_ARTIFACT_ID` only to a currently available, authorized backup containing that exact archive, otherwise `0`.
3. **Small visual gate:** render representative risky frames or a short representative clip before a large batch. Inspect the actual output for framing, character/prop interactions, motion, visibility, lighting and scene continuity. Fix genuine failures before scaling; do not polish harmless details indefinitely. If the current inputs and visual gate are unchanged and already verified, reuse the evidence instead of repeating it.
4. **Plan and dispatch:** use a simple, explicit matrix of contiguous frame ranges or independent shots, `fail-fast: false`, and concurrency within real runner slots and authorized limits. Choose shard size using the current workload; avoid excess runner startup/cache transfers. Record expected frame identities, resolution, FPS, engine/scene/bake/render-settings hashes, attempt and artifact name. Prevent overlap, gaps and stale output; keep deterministic shot ordering. Use pinned Actions and least required permissions. Authorize only the new workload; avoid copying any old dispatch/request/approval marker.
5. **Run:** use the original author renderer with the approved quality settings. Keep frame render, encoding and final assembly/audio separable. Stop failed setup after bounded attempts; preserve independent successful shards. Do not automatically rerender to fix a notification or receipt failure.
6. **Observe and retrieve:** check jobs and artifacts together; collect new outputs as soon as verified, not only after unrelated jobs finish. Avoid busy polling. In GitHub runners or Codex CLI use approved credentials via environment / existing `gh` authentication, never in logs or source. Verify immutable artifact ID, size, SHA-256 where provided, archive CRC and actual media. Keep receipts for reuse.
7. **Reconcile and hand off:** exact frame coverage (no gaps, duplicates or order errors), successful video decode, expected frame count, FPS/resolution and appropriate audio sync. Review actual images/video. Assemble from verified matching outputs; retry only the missing/failed scope. Return media, run link, identity/receipt manifest, concrete issues and remaining work. Distinguish technical PASS from user approval.

## 3. Tools - use these, do not rewrite them

All commands below run from the package root. Replace `RUN_ID`, `ARTIFACT_ID`, `JOB_ID` and path placeholders with real values; never run placeholder commands. Set `REPO=18032010thanh-stack/watermelon-zack-cloud` or the explicitly approved repo. `GH_TOKEN`/`GITHUB_TOKEN` may be used by the original scripts. Artifact download requires `gh` with valid access; connector-supplied ZIPs may be ingested instead.

### Status and artifacts (embedded, default)

```bash
python vendor/tools/render-control/status.py --repo "$REPO" --run RUN_ID --json snapshot.json
python vendor/tools/render-control/artifact_manager.py --snapshot snapshot.json --root artifact-cache
python vendor/tools/render-control/artifact_manager.py --snapshot snapshot.json --root artifact-cache --sync ARTIFACT_ID
# Alternative when ZIP bytes have already been downloaded by a connector:
python vendor/tools/render-control/artifact_manager.py --snapshot snapshot.json --root artifact-cache --ingest ARTIFACT_ID downloaded.zip
```

Plan is read-only. `REUSE` means an existing receipt and matching local bytes; `DOWNLOAD` means fetch only that missing ID; `UNAVAILABLE` means expired/unverified. Ingest requires the API digest. A local ZIP with matching bytes can be reused even when its remote artifact expired. Validate media separately; ZIP integrity is not visual approval. Use a single writer for the artifact cache.

### Notification (embedded, optional)

Use `notify.py` only inside the configured repository's GitHub Actions job, with current run/attempt and issue-write permission. It targets issue #2 in the canonical repo, and does not prove the job or output is successful. Use one writer per shard/event; sequential deduplication is not protection against concurrent races.

```bash
python vendor/tools/render-control/notify.py --shard SHARD_NAME --event artifact --artifact-id ARTIFACT_ID
python vendor/tools/render-control/notify.py --shard SHARD_NAME --event failure --stage FAILED_STEP
```

Read notification markers as data; verify run/job/artifact through the API. No automatic background wake-up of an inactive ChatGPT conversation is assumed. A notification failure alone must not cause a rerender.

### Targeted recovery (embedded, default on failure)

```bash
python vendor/tools/render-control/recovery_plan.py --snapshot snapshot.json --output recovery.json
# After inspecting the exact failed job log:
python vendor/tools/render-control/recovery_plan.py --snapshot snapshot.json --evidence failure-evidence.json --output recovery.json
```

`failure-evidence.json` is a map keyed by string job ID, each entry containing exact integer `job_id`, integer `run_attempt`, `classification`, and nonempty `source` pointing to the inspected log evidence. Only verified transient classes (`confirmed_network_timeout`, `confirmed_runner_startup`, `confirmed_service_unavailable`) can become retry candidates. Deterministic input/code/permission/checksum/OOM/quality failures require fixing first. Refresh status and confirm scope before a native targeted retry (e.g. `gh run rerun RUN_ID --job JOB_ID --repo "$REPO"` when allowed). Preserve successful independent results; maximum two attempts in the existing planner, including the initial attempt. Dependent jobs may rerun; inspect their effects. No auto retry from a guessed cause.

### Optional scheduling / profiling / telemetry

Default to the simple production path. Retrieve only the needed source group, with exact blob verification:

```bash
python VERIFY_SOURCE.py --group profiling --fetch
# If network access is restricted, use the exact pinned repo archive or a local git checkout:
python VERIFY_SOURCE.py --group profiling --archive github-pinned.zip
python VERIFY_SOURCE.py --group profiling --checkout /path/to/local/repo
```

`profiler.py` reads actual run logs/evidence. `scheduler.py` and `multiwave.py` estimate schedules; use only comparable current-scene measurements, real slot limits and a justified runner-time tradeoff. A predicted speedup is not measured speedup. Avoid pilot/held stages and separate telemetry uploads if their overhead exceeds their value.

For a workload that genuinely needs adaptive stages, matrix verification, reusable executor receipts or reconciliation, retrieve `--group advanced` instead. This adds `matrix_plan.py`, `adaptive.py`, `adaptive_monitor.py`, `pilot_receipt.py`, `renderer_profiles.py`, `telemetry.py`, `telemetry_verify.py`, `reconcile.py`, `retry_audit.py` and the reusable executor. Inspect their real interfaces and compatibility guards. **The original rc1 renderer profile is deliberately tied to EP02 and approved branch/request/scene paths. It must not be executed on a new story, or bypassed by faking EP02 approval.** Reuse compatible helpers and create only a minimal task-specific adapter if needed. No production deployment of the advanced executor is assumed. No synthetic audit/demo request is included or needed. If original source cannot be recovered, report the missing tool and use the simple verified path where sufficient; do not invent an equivalent implementation and label it original.

## 4. Output and checkpoint

For the current task retain: repo, branch, head SHA, run ID, attempt, job ID, expected shot/frame range, input/render identity, artifact ID/digest, locally verified bytes, frame count/decode status, visual findings, and next action. Record actual wall and runner time only when observed. Do not claim completion from an issue comment, upload success or a successful render process alone. `.` / `tiep` continues the agreed current scope and checkpoint, not a new workload.

Only required deliverables and operational receipts should be returned. No infrastructure history, repeated research, synthetic benchmarks, or unnecessary scene assets.
