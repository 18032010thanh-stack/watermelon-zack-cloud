# Roblox Production Master V2 — executable upgrade (diagnostic)
**Purpose:** accumulate reliable production techniques across dozens of original films. Do not rebuild R01. Existing master_v2 remains intact; this package is a runtime layer, not a replacement for approved assets or whole-film approval.
- Engine: CocajolaOffical/town-story-engine @ 709befbdfc002d8065014fffa1e86fe174f5b930. All 55 Python files in R01 lock checked.
- Source set, character, pose, prop and lighting implementation: 18032010thanh-stack/watermelon-zack-cloud @ 3384988bff211f40483c8842c21b7991a4257aaa, r01_newspaper.
- Do not redistribute third-party meshes, face textures or audio separately. Fetch pinned sources with their credits; validate asset rights before public distribution. 
- New scenes use a small author-facing API, with no R01 story factory called. No AI imagery. No procedural replacement for imported prop assets. Recorded footstep audio reused when matching native gait. 
## Run
Checkout both source pins separately, then run (Python 3.11+, Blender, FFmpeg):
```sh
python -m unittest discover -s roblox_master_runtime/tests -v
python roblox_master_runtime/run_benchmarks.py --project /path/to/r01_source/r01_newspaper --author /path/to/author --shot MOTION --motion --res 270x480 --samples 4 --out evidence/motion
python roblox_master_runtime/run_benchmarks.py --project /path/to/r01_source/r01_newspaper --author /path/to/author --shot ATTACH --out evidence/attach
```
Other fixtures: RAIN, STEAM. Fresh output paths required. 30fps native bakes; sampled 15fps diagnostic video is not the production preset. The GitHub workflow runs four bounded jobs with pinned Blender 5.0.1 runtime setup; local Blender renders are explicitly diagnostic.
## Author new shots
See build_benchmarks.py: configure(), Shot(), person(), pose(), face(), walk(), prop(), held(), carry_world(), track_camera(), effect(), bitmap_fx(), footsteps(), bake().
Input validation refuses unknown assets/cast, duplicate props, nonfinite state, incorrect frame counts, wrong engine bytes. Actual render callback records Blender-observed transforms, camera head center projection, FX visibility and policy, and repeated absolute frame state. Render completion demands process status, receipt and every PNG SHA. Nominal anchor error does not prove surface contact, absence of mesh intersections, or feet planted. 
## Acceptance and learning
One consolidated QA round per Roblox video: story intent, staging, expression, motion/contact, shot continuity, lighting, VFX, sound, render receipts. Repair P0/P1 in the affected scope only. Never treat tests as visual approval. No new full film or native 1080p quality claim. Keep passes and failures in TECHNIQUE_STATUS.json by lesson; expand coverage through new fixtures before promoting technique to reusable production-approved status.
Test sheet shows carry, arm socket, rain and prop-relative steam. Book/arm overlap and steam scale/shape require refinement. Seat support, pool/flood/fire, dialogue/lip-sync, run/turn, handoff, release and full cut continuity are not verified here.
