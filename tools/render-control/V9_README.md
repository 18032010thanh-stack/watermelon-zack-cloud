# Render Control V9 — lean execution and partial-result reconciliation

Scope: infrastructure only, ChatGPT chat + GitHub. The EP02 video remains stopped. No production render request, real media render, external service or automatic retry. V9 is on an isolated control branch.

## Lean execution

The reusable executor retains the trusted profile and full issued-matrix guards. The guard now runs inside each shard before engine checkout, cache or workload, instead of a separate validation runner per stage. The caller must already validate the matrix before publishing it (as the existing V7 planner does). The executor rejects invalid input before running the workload, but GitHub may instantiate a matrix job before the per-shard check; this is not a substitute for caller preflight. The configured cap remains 1–20.

The new telemetry_mode input defaults to full (V8 behavior). Pilot jobs must use full receipts; held and regular jobs may explicitly use compact. Compact retains phase measurement and the RC_TELEMETRY log summary but does not upload a separate receipt artifact. Do not use compact logs as equivalent to verified timing receipts. Full telemetry remains necessary when the next scheduling stage needs measured frame intervals. A failed telemetry operation alone does not justify rerendering a successful output.

For the same six-shard, two-stage workload as V8, the intended success-path graph changes from 11 to 9 runner jobs and from 15 to 11 artifacts (four held receipt uploads omitted). These are structural counts, not a measured wall-time speedup. The audit intentionally fails one held job before output and another after upload; consequently its artifact count and duration cannot be compared as a successful media benchmark.

## Read-only reconciliation

tools/render-control/reconcile.py reads the original scoped plan, the adapted held matrix if available, and a live paginated GitHub jobs/artifacts snapshot. It verifies plan digest, run/attempt/commit scope and exact planned coverage. It reports independently for every expected shard:

- KEEP_OUTPUT_METADATA: successful job and a unique available output artifact with ID/digest metadata; no media acceptance implied.
- PRESERVE_OUTPUT_REVIEW_JOB: unsuccessful terminal job, but available output; preserve it and inspect the failure/bytes before deciding whether it can be used.
- REVIEW_FAILED_NO_OUTPUT: unsuccessful job without available output; inspect actual logs and apply V3's bounded transient-failure policy.
- REVIEW_SUCCESS_MISSING_OUTPUT: success alone is not evidence of an available artifact.
- NOT_RELEASED: held work for which no adapted plan exists. Unexpected records, duplicate candidates, active or unobserved jobs are flagged separately.
- Receipt status is independent from output status. Compact receipt omission is intentional; missing required receipts are not invented. Pilot verification still gates adaptation.
- If the original plan is unavailable, report inventory without inferring coverage or retry targets.

The script does not dispatch, cancel, rerender, download media or automatically retry. It checks GitHub metadata rather than independent ZIP bytes, decode or visual quality. Same-attempt scope is intentionally strict: the implementation accepts attempt 1 only; V3 cross-attempt provenance is required before reuse across reruns. Legacy RC1 shot names are not an attempt-proof identity. A dependent report with always() can survive individual job failures; whole-run cancellation or reporter failure can prevent its execution. In that case, run the read-only reconciliation with the saved plan after the run, using connector evidence or a trusted authorized environment. No idle-chat wake-up claim.

## Audit

V9 audit workflow reuses V7 scheduling and V8 pilot telemetry, then compact held execution. Test fixtures cover missing receipt, missing job, expired/ambiguous artifact, cancellation, failed-with-output, failed-without-output, unissued held stage and bad scope. The workflow injects two harmless failures only on the V9 audit branch, so the overall run is expected to conclude failure if both injections work; the reconciliation job itself must succeed. No Blender or media is executed. Final evidence must be recorded from the actual audit.

Audit commit 56ab7f280f03b08803b8fa93534254fff03c3d83. 

## Verified result

Audit run 48273000964, commit 56ab7f280f03b08803b8fa93534254fff03c3d83, all nine jobs terminal: seven successes (including reconcile), two deliberately injected workload failures. 20/20 unit and historical replay tests passed. The actual pilot artifact identities were verified and V7 selected four remaining jobs from five, slowdown factor 2.001719291666667. The final reconciliation job 148196035969 verified PASS at 2026-12-09T09:40:47.0902019Z (16:40:47 ICT). Exact 28 synthetic units: 16 associated with successful output metadata, four preserved for review after an intentional post-upload failure, eight unresolved after an intentional pre-output failure. Preserved artifact 16269205407; no automatic retry, no unexpected job/artifact IDs. Two pilot receipts, zero held receipts, five output artifacts, two plan artifacts, one report: 10 actual artifacts. A successful six-shard path would have 11; do not claim the missing failed output as an optimization. Overall run failure is expected. Report artifact 16267454101, digest sha256:3b4fa19ead01c5a6a752583f8986434d797d2d91113b08b613e58239c24302dc. No media render. Whole-run cancellation, real runner loss and cross-attempt reconciliation remain untested live. Do not run another smoke test merely to reproduce already verified results.
