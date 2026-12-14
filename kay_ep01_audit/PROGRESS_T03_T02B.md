# Native 2D foundation — T03 results and targeted next tests
Scope: EP01 Kay V5 only. No reference-frame geometry, QMS rebuild, volumetric character or AI images.

## T03 — actual result
Run 49218892339 succeeded; artifact 16720272329. 180 frames, 1080x720, 60 fps, 3 seconds. Reopened .blend SHA256 f181ac62aab0472347a32e90fb1fdb2cd89e1a9b12c25f082daf9d858ee7ef1c.
- Max wrist-to-grip error 0.000091553 px; max planted ankle drift 0.000038147 px; pivot drift 0; segment length error 0.000022143 px.
- Positive load frame 84; authored fixture response frame 88. This is kinematic response, not a dynamics solver.
- Visual gate FAIL: image at frame 45 shows the rod intersecting the head silhouette; positional IK/contact metrics alone are inadequate. Preserve the good rig and contact solver, change only lever dimensions and clearance.
- T03b source fb191b37d4a0270304b613e9530b948c5547276b; run 49220134837 queued as of this checkpoint. Shorten lever 170 to 140 local units, lower pivot 132 to 104, move far hand from -102 to -112, reduce positive tilt and resize support. Offline geometric preflight estimates head/torso clearance with fixed arm reach. New Blender reopen audit requires minimum 5px head-to-bar and conservative torso-to-bar clearance on all 180 frames. No result claimed until rendered artifact is checked.

## T02b — targeted direction and motion integration
Source 9a8a5b8c3f5cf5c95e42459cfd2e83ed0186f0a7; workflow 5eace57acca4c93f54fec162b1221995a003d149; run 49220445755 queued as of checkpoint.
- Retain T02 editable hierarchy and T05a rotor component art. No new character rig.
- Independent character phase/timing/stance/stride, contact and swing phases, authored acceleration, separate startup foot anchors, upper-body lean and arm effort, crouch for Madness, brief pre-run gesture for Motivation. Preflight checked ankle horizontal reach continuously across authored phase range; largest local horizontal separation below 59 units for 96-unit leg. Pelvis bounded by reachable circles; verify actual persisted scene and review for abrupt vertical changes.
- Separate named lane pan parents transform world art and characters together, while world-space contacts are evaluated with pan removed. Coarse pan curves derived from previous EP01-only wall measurement, not exact camera recovery.
- Integrates four authored lane backgrounds, title/labels, independent rotor animation, planar gradient red glow and clipping masks. Header mascot not yet integrated. Native two-second candidate only, not final style approval.
- Verify each clip after artifact retrieval, compare EP01 V5 at corresponding frames, quantify camera/head progression and inspect motion and compositing. Do not scale to full episode based only on technical checks.
