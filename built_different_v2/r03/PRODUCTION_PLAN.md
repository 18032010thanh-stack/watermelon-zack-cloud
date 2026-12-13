# BUILT DIFFERENT R03 — production plan and release contract
Scope: the approved fourteen-scene V2 storyboard, exactly 1800 frames at 30 fps, 1440x2560 portrait. Keep R02 source and all previous runs immutable. User request: clean continuous stickman, smooth meaningful actions, high-quality recognizable Tesla vehicles and richer cinematic staging. Do not label a gate/preview as final.
Reference: Done Is Better Than Perfect frame board from recovered source master; R02 audit BD01/07/05/10/14. Use the original visual grammar, not copied pixels. Blender-only image creation and GitHub-only render.
## A. Character foundation
- r03/stickman.py: replace visible cylinders and ball joints with five continuous rounded strokes and sphere head. Hidden analytical two-link IK, fixed limb lengths, hip/shoulder coordination, planted-foot walk. Human appearance deliberately minimal; keep Optimus mechanical and distinct.
- Gate A1: five 720x1280 poses (neutral, pointing, typing, failure, celebration).
- Gate A2: actual 60 consecutive frames / 2 seconds of walk at 30fps, 360x640 preview. Track planted ankle world-position drift <0.006 stage units per frame and IK target error <0.005. Inspect heel/toe contact, silhouette, natural weight transfer; these numeric gates alone do not approve animation.
- Gate A3: actual 45 consecutive frames / 1.5 seconds of reaction at 30fps. Inspect anticipation, failure posture, transition, celebration.
- Run 49138204333. If failure is deterministic, fix only the offending code/pose and rerun affected job. No full timeline render until reviewed.
## B. Vehicle assets
- Prioritize Roadster 2008, then Model S, Model 3, Cybertruck; exact candidates are in asset_candidates.json. Request download only through legitimate authenticated API. Public metadata declaration must be rechecked on download, source provenance and trademarks independently reviewed. CC BY/CC0 accepted after verification, no NC/ND/unclear or suspected ripped models.
- GitHub Actions secret SKETCHFAB_API_TOKEN; never store token in source or artifacts. User-supplied token file is private. Local network connection to api.sketchfab.com failed, so GitHub preflight was added. Run 49138335300 confirmed missing secret; all 4 car runners skipped without wasting Blender time.
- sketchfab_client.py: private token or secret, only auth to api.sketchfab.com, no signed URLs logged, size and safe extraction limits. inspect_vehicle.py: import glTF/GLB in Blender, normalize longest horizontal axis and ground plane, verify materials/texture, record mesh counts and wheel candidates, render four camera views. Public outputs are preview + attribution/receipt, not raw asset.
- After genuine visual/provenance clearance, prepare normalized collection (front -X, up Z, four local-Y axle pivot empties and reviewed radii), pack allowed textures, hash .blend; store in approved asset bundle only when public redistribution rights are cleared. Asset manifest requires ASSET_READY and independent visual/provenance/rights/wheel/import PASS. approved_vehicle.py refuses missing or invalid manifest; no procedural R02 fallback.
- Download each model once per preparation, reuse reviewed bundle across scene runners, not per render shard. If source cannot be verified, choose another legitimate exact asset and re-run only that candidate.
## C. Cinematic integration
r03/render_scene.py preserves the fourteen-story timeline, uses continuous character master, restrained gestures, foot-locked founder walk, more subdued reflective floor, less nameplate clutter. Actual integrated risk frames: BD02 150 (typing), BD03 300 (walk), BD07 850 (hero/Falcon), BD11 1515 (Optimus interaction), run 49138438410. Keep camera/lighting, scene geometry and rocket VFX unless evidence says otherwise; correct silhouette, contextual props and contact based on real renders.
| scene | frames [start,end) | required work / gate |
|---|---|---|
| BD01 | 0–90 | Roadster asset + full stack hero; clear foreground Musk, no clipped product |
| BD02 | 90–210 | typing and chair/keyboard/foot contact |
| BD03 | 210–360 | walking founder, era signs, stable grounded steps |
| BD04 | 360–480 | Roadster + Falcon factory reveal, no blocked door or cropped vehicle |
| BD05 | 480–630 | verified Roadster hero tracking, realistic rolling wheel phase and direction |
| BD06 | 630–810 | 3 symbolic failed flights, different visual trajectories and body reaction |
| BD07 | 810–882 | restraint and hero composition; prelaunch anticipation |
| BD08 | 882–1050 | ignition at 29.4s, smoke and orbit transition |
| BD09 | 1050–1260 | Falcon 9 / Heavy, landing legs and ground contact, separate profiles |
| BD10 | 1260–1350 | 3 exact Tesla assets, assembly movement and grounded founder walk |
| BD11 | 1350–1530 | distinct articulated Optimus, paired clean Musk, no excessive gestures |
| BD12 | 1530–1590 | recognizable X editorial mark, simple composition |
| BD13 | 1590–1710 | Starship / tower, hero to launch, physical plume |
| BD14 | 1710–1800 | approved Roadster, Optimus, X, Starship, Mars future vision |
## D. Release / timing / parallel runners
After A+B+C genuine gates pass, check all 14 scene risk frames at 1440x2560/24 nominal samples or higher if needed; motion review at 30fps (not 5fps alone). Review contact and silhouettes, lighting, branding, safe titles, continuity. Record per-scene measured runtime from current source and assets, source and bundle hashes. Use scene-local contiguous shards sized by measured conservative time, 20 runner concurrency cap (actual hosting capacity may be lower), longest jobs first, preserve matching verified completed ranges, recovery only for failed ranges. Keep full production workflow gated until real approvals, never fake visual PASS. New R03 release must point to r03/render_scene.py and hash approved bundle. Do not launch old R02 full workflow.
## E. Final three QA rounds
1. Geometry/style and reference comparison, including brand fidelity and restrained silhouette; all approved assets and frames.
2. Continuous motion + audio sync QA: feet, typing, wheel rotation/contact, rocket acceleration, robot gait, cuts and camera; actual 30fps. Music Fearless Funk private source, excerpt 0–60s, ignition frame 882.
3. Full master: exactly 1800 ordered frames, 30fps, 1440x2560, 60s, no duplicate/missing frames or discontinuous PTS, full decode; audio alignment and continuous playback. Assemble verified shards, stream-copy video, mux private music, optional foley only if improves final. Rights/credits included. Final naming only after actual visual/audio approval.
Status at creation: new character master, vehicle import gate and R03 integration implemented; real GitHub jobs launched. No asset has ASSET_READY, no R03 full master or final. Hard blocker: missing secure Sketchfab credential in runner and local network access. No new purchase, no credential disclosure.
