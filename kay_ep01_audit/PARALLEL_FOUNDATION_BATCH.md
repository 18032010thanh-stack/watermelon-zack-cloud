# Kay EP01 — parallel completion batch and production foundation index
Date 2026-12-14. Scope strictly EP01 THE SHREDDER / Kay V5. Do not consult later episodes. Native structured 2D only; no reference-pixel meshes/QMS, no volumetric character, no AI-generated art. Preserve approved source and V5 checkpoint. All production rendering on GitHub.
User direction: group independent work and run concurrently, not incremental approval stops. Do not duplicate prior successful renders.

## Verified results before the completion batch
T02c run 49223340497, artifact 16722156465: 120 frames at 1080x1920 / 60 fps. Blend SHA256 9a0d15e94bcc84e1ecb296a3eb48243ebdb1f3e100222694e442d09f1fd8417c. CRC, blend SHA and full MP4 decode checked. Max world foot lock error 0.00025165 px, max segment length error 0.00006386 px, camera pan error 0.00002804 px. Native mascot pose05 restored in header. Direct V5/B/C comparison; approximate full-sequence head-center RMSE against color-centroid measurement:
| character | T02b px | T02c px |
|---|---:|---:|
| Madness | 40.93 | 14.68 |
| Obsession | 12.68 | 6.99 |
| Discipline | 27.77 | 5.89 |
| Motivation | 33.12 | 9.87 |
Measurements are approximate semantic landmarks, not exact joint trajectories; visual comparison shows still-different limb silhouette/stride, red light and industrial detailing. T02c is a validated structure and layout candidate, not approved art master.
T05c run 49223404605, artifact 16721783197: 180 frames at 1080x540 / 60 fps. Blend SHA256 1e98aafdb323a752eef3a77292e6626d99b8293d1546f4ffc788c2b13276a02d. Full decode checked. Release frame48; contact98. Minimum floor margin -0.00003433 px, after-clearance frame gap 38.413 px, conservative lower rotor gap 9.272 px, right margin 49.131 px, fixed frame/lower wheel drift zero. Immediate ballistic path and damped rolling eliminate T05b's artificial hover. Rotor shape/style still needs artistic fidelity. Not full rigid-body physics.

## New independent jobs
| study | source | run / job | output |
|---|---|---|---|
| T04b explicit recovery supports | kay_batch/recovery_support.py (24c3945ddcc090445e25e043db5ee4ebfd4dbe8c) | 49225276152 / 151436060300 | 240 frames, saved blend and 4s clip |
| T06 integrated EP01 lever/rotor/recoil | kay_batch/integrated_shredder.py (da67e274bc55b03387320eebdbc7a6b029500f01) | 49225276152 / 151436059757 | 360 frames, saved blend and 6s clip |
| T07 coherent run/jump/land/brake | kay_actions/action_vocabulary.py (25d0986cfd71a9a353e41741b8fbe80585fa8592) | 49225640637 | 240 frames, saved blend and 4s clip |
T04b/T06 are independent matrix jobs (fail-fast false, two runners). T07 has its own workflow and runner. No T04b dependency for T06: it uses verified T02/T03b/T05c methods.
- T04b keeps verified T04 fall through frame130 and replaces recovery with independently targeted wrist support (144–154), far ankle fixed throughout recovery, both ankles fixed from150, and controlled transfer over feet. Preflight from numeric pose equations; actual reopened Blender support metrics required.
- T06 uses EP01 31.3–39.7s INSANITY scene as semantic inspiration only. Native outlined character, bearing/socket, independent upper/lower rotor, attached two-hand bar, three strain pulses, native fracture/sparks, ballistic rotor release, steps/recoil and camera. The bar remains in its socket and rebounds rather than being thrown, a deliberate diagnostic simplification. Reopen QA verifies wrist/grip error, fixed limb length, planted foot lock, head/torso lever clearance, conservative rotor/body separation, floor bounds and stationary lower rotor. No exact recreation claim; no new episode.
- T07 uses the EP01 obstacle-running vocabulary, not exact reference timing. Independently authored crate; calibrated rig; explicit contact anchors, acceleration, jump with ballistic hip, obstacle clearance, soft landing and braking. Preflight numeric envelope clearance ~13.7 local px. Actual scene audited on all frames. No turn/punch/cable/crawl mastery claim.
All three submitted to GitHub; status queued at checkpoint; no technical or artistic pass claimed yet.

## Reusable source index (not final artistic approval)
- kay_structured/structured_rig.py: 2D hierarchy, per-joint editable action, planar IK helper and semantic IDs. Keep this interface.
- kay_calibration/calibrated_run.py: parameterized solid-stroke proportions, near/far limb paint order, calibrated lane directions, header mascot. Keep semantic landmarks separate from the art.
- kay_interaction/interaction_study.py: tested two-hand grip, anchored prop, full-frame clearance audit.
- kay_recovery/fall_recovery.py: ballistic fall and floor support.
- kay_machine/machine_study.py: planar frame, bearings, blade geometry and separate rotor groups.
- kay_release/rotor_release.py: validated release/ballistic roll and exact vertex-bound ground contact.
- kay_mascot/render.py: approved EP01 pose05 geometry. No later episode source.
- kay_batch and kay_actions: new combined tests. Source path-specific workflows avoid rerendering unrelated successful studies.

## Gates before declaring production-ready
1. Technical: independently download completed artifact, CRC, exact saved blend SHA, full decode, frame count/fps, validate native planar structure and contact metrics. No automatic artistic approval.
2. Visual: inspect corresponding EP01 frames, silhouettes, proportions, depth order, machine sharpness, lighting, props, camera and every risk pose. Reject visible intersections even when numeric contact metrics pass.
3. Motion and synthesis: review actual continuous decoded clips at normal speed and slowed sampling; check weight transfer, acceleration, landing, recoil, direction, transitions and causality. Evaluate integration, not individual screenshots only. Silent diagnostics are intentional; full AAC source still missing. No new episode without user storyline.
If one job fails, isolate just that job and fix cause; preserve successful artifacts. No large batch rendering until necessary artistic gates pass. Avoid repeated idle polling. Do not claim Production Master or complete action library until actual evidence supports that claim.
