# Render Control V7 — bounded adaptive scheduling

Scope: infrastructure only. V6 production workflow remains unchanged. V7 is a tested staged planning interface; the live Blender workload is not wired into V7 and no video is rendered.

## Architecture

1. V6 validates the requested ranges, source revision, resolution and historical timing evidence. V7 splits an existing valid matrix into pilot and held ranges. It samples two separated already-requested shards per eligible beat (at least three shards in that beat), prioritizing the largest total frame work. There are no additional pilot frames and at most one pilot wave within the configured slot cap. If there are fewer than two slots or no suitable pilot pair, use V6 instead.
2. Execute the pilot matrix only. Each successful pilot yields a scope-bound receipt: repository, run ID, attempt, commit, initial plan digest, shard identity, actual saved-frame coverage, setup time, first-to-last-save time and observed work duration.
3. After pilots finish, validate every receipt. Missing, stale, duplicate, failed, wrong-scope or mismatched evidence stops release of held work. Failed pilots go to the existing recovery policy; never silently rerender a success.
4. Compare measured warm-save intervals with the historical weights for the same intervals. A median factor is applied only after two consistent samples of the same beat (max/min <=1.5), and is clamped to 0.5–2.5. Report slow warm work at >=1.5x, fast warm work at <=2/3x, and setup over max(120s, 3x baseline setup) separately. Inconsistent samples retain the original factor; an isolated setup delay never scales frame weights.
5. Use V6 multiwave search on held frames only. Preserve exact coverage and any recovery/smoke artifact boundaries when the caller sets preserve-boundaries. Candidate job-count bounds and added runner time budget apply to the revised remaining baseline, not to an asserted actual bill or total-run cap. GitHub remains in control of runner dispatch.
6. Release a new dependent matrix only after its planner validates data and produces outputs. Existing issued or queued jobs are never rewritten or canceled. This is not continuous online rebatching inside an already-issued matrix.

## Interfaces

- adaptive.py init/adapt: deterministic model identity, pilot/held partition, receipts, bounded factors and V6 schedule selection. Historical mode accepts a validated matrix and verified source evidence/resolution, uses the V6 compatibility guard, and requires GitHub execution scope.
- pilot_receipt.py: read-only adapter for V4 timestamped render logs, successful job state, matching run/attempt/head, exact frame sequence, resolution and available matching artifact. This has a retrospective replay test against saved R3 timing events. A future trusted render workflow must arrange capture/export of its own real pilot log evidence; current code does not automatically fetch such logs inside a runner.
- adaptive_monitor.py: read-only late-phase detector for current verified GitHub job records and step timestamps. Separates queue/setup/render-encode. If identity or timestamps cannot be verified, it reports unknown. No fake frame percentage or inferred failure cause, no automatic cancellation/retry.
- adaptive_demo.py: synthetic fixture restricted to render-control-v7 audit branch. Times harmless short work in actual runners, with an intentional 2x B01 slowdown, no Blender and no media.
- test_adaptive.py: eight unit/replay tests.
- .github/workflows/render-control-v7-audit.yml: actual GitHub prepare -> pilot -> adapt -> held -> verify dependencies. Creates receipts for 28 synthetic units, with two runner slots, two pilot jobs, 4–5 held jobs; no extra modeled runner-time allowance. Test run 48270209972.

## Important limits and deployment decisions

This is a stage-boundary adaptive scheduler, not a live mutable matrix. It can update estimates from completed samples and diagnose active step age on demand; no permanent listener, automatic idle-chat wake-up or hidden polling service was added. Two pilot samples are a conservative diagnostic threshold, not a statistical guarantee. A change in scene, settings or runtime needs matching evidence. The factor cap can understate severe slowdowns. Job duration forecasts and savings are model outputs, not measured render acceleration; extra barrier, planner startup and queue delays may outweigh gains when the workload is small or predictable. Prefer V6 for known stable workloads. Real pilot log export, complete production integration, scene/seam checks and an authorized end-to-end render benchmark are still outstanding. Never resume the stopped EP02 video as an infrastructure test.

## Verified audit result

Run 48270209972, commit 5755b2f402db9c1fe0f04aaa4bd6a39478f872f2: 9/9 Actions jobs succeeded; 8/8 adaptive unit/replay tests passed at 2026-12-09T09:23:27.7358825Z. Both pilot jobs completed before adapt. The adapt log measured warm ratios 2.000665 and 2.000460, giving median factor 2.0005624208333384. It released four held jobs instead of five and kept the full remaining coverage of 20 synthetic units. Under the updated model, predicted held-stage time was 3.400448 vs 3.500448 seconds; modeled cumulative work decreased by 0.1 seconds. This does not establish actual wall-time savings including the extra stage barrier and queueing. Verification at 2026-12-09T09:24:20.4208512Z: PASS, 2 pilot jobs + 4 held jobs, 28/28 synthetic units, no media output. Artifacts: initial 16266968165, adapted 16267526109, result 16267201400 (SHA256 98ccafb47fe461fdfa392b5da8f1f21b12bfe06c42a1516c76b5e0d22f990778). All were verified by GitHub API. No new production request or render. 
