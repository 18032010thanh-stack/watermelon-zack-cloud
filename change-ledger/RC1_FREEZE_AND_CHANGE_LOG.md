# RC change ledger — freeze policy
Effective 2026-12-06; user-directed. This file is outside the frozen package and is not an active production instruction in RC1.

## Baseline
- Freeze exact ZACK_BLENDER_OPTIMIZED_V1.0-rc1.zip, not the moving branch.
- Source packaging commit d14d1c8068e2f6a70c0d1aa98be28e488b777086; run 47613298456; artifact 15971484061. Archive length 28,995,024 bytes. Keep user-downloaded ZIP and matching SHA256 together. Actions artifact retention is finite; do not rely on it as a permanent backup.
- Later packaging run 47613829222 is NOT a replacement baseline. Do not publish another file under the same RC1 name.
- Working code: optimized/continuation/ and episode-specific scripts/artifacts. Working changes do not authorize changes to frozen RC1. Before any edits ensure a recoverable commit; keep old evidence and compare like-for-like.
- No changes to main. No routine repack/release for every discovered defect. Packaging trigger may still fire on optimized/**; treat any such output as working-only, never replace the pinned RC1. For new working commits prefer a separate work directory/branch; do not modify frozen package files.
- If actual RC1 is unavailable or hash differs, stop using that copy and recover verified baseline; never silently rebuild and call it the exact original.

## Intake and decision
Record every consequential defect here or in a linked issue with: ID, episode/shot/frame, environment and input hashes, run/commit and evidence, expected vs observed, category (AI misuse / package defect / project-specific / infrastructure / unknown), causal hypothesis and confidence, proposed working patch, pre/post evidence, regression results, cost/quality impact, rollback commit, and release decision.
States: OBSERVED -> INVESTIGATING -> WORKING_FIX -> VERIFIED / REJECTED -> RELEASE_CANDIDATE -> RELEASED.
A working fix may be used to unblock production if validated for its local scope. It is not automatically a shared rule or code change. Numeric thresholds are diagnostics, not proof of visual success. If a hypothesis is false or a fix worsens output, reject and revert the working patch, keep the record.
Review in batches at completion of episodes or another explicit review checkpoint. No arbitrary time-based automatic release. Retest relevant prior good behavior, compare quality/cost on same inputs; test a distinct scenario for general changes when feasible. Admit only reproducible, causally supported, beneficial fixes. Preserve compatibility; document rejected or deferred items. Release RC2 as separate version with changelog, manifest/SHA256, provenance, and known limitations after approval. Retain RC1 and rollback commits. Never rewrite the history or conflate working output with a stable release.

## Initial pending records
| ID | Observation / evidence | Category | State / required evidence |
|---|---|---|---|
| C001 | Episode 01/02 V1-V3 previews: incorrect/occluded framing and premature reveal despite numerical camera gates; runs 47609212977, 47608955652, 47610348181, 47610348191, 47610737077, 47610845699. RC1 AUDIT.md records details. | Mixed; camera implementation and shot design | INVESTIGATING; verify actual images and motion. No automatic engine rule change. |
| C002 | Episode 02 V3 reduced wrist proxy error but awkward stance/fingers/feet/reveal remain unapproved; 47610845699. | Project-specific or reusable contact gap, unresolved | INVESTIGATING; measure dynamic contacts and watch same-action comparison. |
| C003 | Episode 01 crawl/seat/knuckle action still unapproved; V3 47610737077. | Project-specific / possible capability gap | INVESTIGATING; actual swept clearance, support, and contact render required. |
| C004 | RC1 pilot run 47613829291 (working commit c181f2a42a5ddb9bf2dfeb1631571031f430d862) uses extracted RC1 for S09 spoon and rug critical actions. | Working experiment | WORKING_FIX; results not yet established. No claim of resolved physical or visual quality. |
| C005 | New general production workflow has static/integrity tests but independent complete production not yet proven, RC1 AUDIT.md. | Release validation gap | OBSERVED; test before recommending RC2. |
| C006 | Current packaging workflow watches optimized/**, including continuation work; run 47613829222 was triggered by working commit. | Workflow isolation | OBSERVED; freeze exact original artifact; future working experiments outside packaging path; review trigger adjustment separately, no overwriting baseline. |

## 2026-12-06 — RC1 critical-action pilot attempt 1
- C004 update: run 47613829291 / job 145969317117 succeeded for episode 01 S09; artifact 15973120520. Frames 397–415 (19 frames, ~0.633 s), impacts 399/405/411, evaluated spoon lowest point approximately 0 m from table at impacts, wrist error 0.044–0.395 mm. Actual contact sheet shows right hand posed across left wrist with spoon hanging down; grip is visually wrong and table tap barely readable. Camera crops face (acceptable only for intentional detail shot) and hand/prop framing needs improvement. REJECT visual approval. This is a working implementation defect, not yet an RC1 defect. Hypothesis: wrist-target offset does not constrain palm/finger pose or orient spoon along grip; inspect original hand/prop helpers and fix in working branch. Preserve this artifact for comparison.
- C007: episode 02 job 145969317365 failed in Blender installation with three HTTP 403 responses, no bake executed. Infrastructure, not animation failure. Requested rerun of failed job only. Record actual retry outcome before considering a reusable download fix.

## Parallel working checkpoint
- C004 episode02 retry completed, artifact 15972907634: S09 frames 528–557, 30 consecutive frames; chair/rug slip negligible (~1e-8 m), max wrist proxy residual 47.169 mm, child partly cropped, crouch/grip not approved. Hypothesis: fit at midpoint inadequate for full travel. Working-only experiment uses furthest reach at start and includes actual evaluated child bounds in framing. Compare with this pilot; don't generalize before testing.
- C007 episode01 working grip V2 (47614471181) failed at Blender download with HTTP 403; rerun requested. No evidence of grip code failure/success. 
- C008 experiment S12 seat: original measured chair surface, fixed foot targets and animated pelvis lowering; still need actual seat contact/collision and visual approval. Run independent of spoon V2. No change to RC1.

- C007 continued: seat pilot 47615191959 job 145973611847 stopped at download HTTP 403. Working-only installer tries official Blender mirror list (https://projects.blender.org/infrastructure/mirror/wiki) and accepts only archive SHA256 84098912789dc450e95697c4184fb8a90acbe5111c2ba4aede3fecb57806a168 from baseline 47607823543; cache keyed by exact hash. Mirror archive availability/cache behavior untested. Seat retry only, no duplicate pull run, no RC1 edits. The pending grip and pull jobs already passed Blender install and bake; leave them running.

## User review — production priority and grip orientation
- C004 episode01 grip V2 run 47614471181 attempt 2 succeeded, artifact 15973007502. Visual review rejected; reported grip proxy error up to 30.3 mm. User specifically observed that the hand is twisted in the wrong direction by about 90 degrees. Treat this as visual feedback, not a measured rotation angle. Suspect incorrect wrist local/world axis or roll in working grasp(), not necessarily an RC1/engine defect. Inspect actual bone axes, palm orientation and forearm alignment before changing roll. Do not blindly rotate 90 degrees or optimize position alone. No RC1 modification.
- Primary goal is complete episodes 01 and 02, not exhaustive isolated ZIP validation. Use targeted tests only when they unblock a story-critical action; integrate validated work into episode-specific continuous animation and render complete low-resolution story previews. RC1 validation is a secondary benefit; defer shared improvements to batch review. Keep parallel work on independent episode tasks and preserve frozen RC1.

## Complete-story production checkpoint
- C008 seat retry 47615490081 succeeded; artifact 15973695596, 30 continuous frames, seat ray 0.4516386m and final hip 0.078m above seat; camera proxy false, rear angle, actual chair/body clearance unapproved. Installer cache/mirror experiment succeeded for that job only.
- C004 pull V2 47615191959 artifact 15973047602: 30 consecutive frames, initial max wrist residual 7.63 mm at start, prop slip near zero, camera proxy true, actual child very small/over-crouched and background furniture distracts. No general adoption.
- Transition to full story draft working only: all approved voice-locked shot ranges, sampled poses every three frames plus boundaries, 10fps 180x320 renders across four shards per episode. This is an unreviewed diagnostic whole-story draft, not final production: actual crawl/seat/knuckle/spoon and hand/foot physics remain provisional. Reuse exact RC1 and existing audio/staging. Do not alter RC1, do not overinterpret numeric gates.
