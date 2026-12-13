# BUILT DIFFERENT — V2 production and QA
Status: R02 candidate, not final. Old FROM CODE TO MARS R05 source and artifacts remain untouched.
## Intent
60.000 s / 1800 frames / 30 fps / 1440 x 2560. Original Blender geometry, expressive stickman, deep navy-violet night, low city skyline, warm practical lights, cool moon, dark wet reflection. Preserve reference DNA; new story, not a pixel recreation. The approved 14-scene concept is authoritative.
## Shot design
| ID | frames (inclusive) | story and motion | camera and visual QA |
|---|---|---|---|
| BD01 | 0–89 | Immediate hero reveal, Musk gesturing with Roadster and full stack behind | Perspective dolly, full-body foreground and recognizable stack, no logo-only intro |
| BD02 | 90–209 | 12-year-old at CRT, fingers move, native pixel spacecraft crosses green screen | Side 3/4, warm desk light, chair/foot/keyboard contact |
| BD03 | 210–359 | Founder moves from Zip2 toward X.com and PayPal, coworkers type | Moving camera, signs readable, $1.5B refers to acquisition not personal income |
| BD04 | 360–479 | Factory doors open; Falcon 1 and Roadster reveal; Musk gestures | Hero foreground, paired bays; avoid cut edges and false door reveal |
| BD05 | 480–629 | Red Roadster drives into frame, wheels rotate and front/rear details read | Low tracking 3/4 camera; full vehicle silhouette and ground contact |
| BD06 | 630–809 | Three 2-second symbolic attempts; distinct trajectories, failure flash or loss, reaction | No claim of literal recreation of technical failures; avoid title overlap |
| BD07 | 810–881 | One more try, Musk with team in foreground, fourth vehicle ready | Dramatic low viewpoint, hands/feet visible, launch tower and vehicle recognizable |
| BD08 | 882–1049 | Engine ignition on measured bass entry; ascending vehicle, continuous exhaust, orbital stage and Earth | Frame 882 locked; no hovering/camera clipping; procedural Earth |
| BD09 | 1050–1259 | Falcon booster lands; three-core Heavy liftoff and twin landing | Grid fins, four legs, contact, no wrong fairing silhouette |
| BD10 | 1260–1349 | Roadster era evolves into Model S, Model 3, Cybertruck; assembly arms move | Automotive profiles, Tesla sign, no crowd of generic cars |
| BD11 | 1350–1529 | Door reveal, Optimus walks out, hand/visor insert, paired Musk/Optimus | Black visor, white shells, exposed joints, individual fingers; no floating feet |
| BD12 | 1530–1589 | 2023 X installation, network pulses, founder hero | Distinct outlined X identifier; not the earlier X.com |
| BD13 | 1590–1709 | Foreground hero to giant stainless stack, then lift | Distinct Super Heavy / Starship, heat shield and flap silhouettes, tower, plume |
| BD14 | 1710–1799 | Hero / Optimus / Tesla / X / Starship and Mars visual converge | Symbolic future aspiration; all objects in frame, Mars not a completed mission |
## Assets, animation and environment
models.py contains original mesh constructions, separate editable assemblies, skeletal segment poses, jointed Optimus and hands, lofted car exteriors, wheel booleans, wheel rotation, tapered rocket shells, grid fins, legs, stylized marks, factory and pad modules. render_scene.py creates only selected scene and drives exact per-frame deterministic state, no stateful simulations or source-video textures. Reuse native_scene_core.py for original materials and environment; reuse verified Blender 5.0.1 runtime. Native camera-space captions have portrait-safe margins. Preview QA motion at 5 fps is sparse and not a substitute for final 30 fps playback.
Rights: editorial identifiers and original mesh work only; external reference photos not embedded. Brand ownership retained by rights holders. This is an independent creator biography, not an official company advertisement. NCS source file remains private; song may be used in own independent creator videos subject to current NCS terms; Shorts tag @nocopyrightsounds #ncs and credit track. No song redistribution or alteration beyond cutting. Music file SHA256: 4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa. Reference rendered master SHA256: 809eaf7c7f5e14376fa28c84d254a8a6417c78972ad20fddc112609b2f9da80b. Both independently rehashed in this session.
## R01 review (run 49135304509)
14/14 scenes have actual style frames; R01 not approved. Key findings: stickman too thick at joints; large white area-light discs in wet reflections; vehicle body too slab-like/no wheel arches; X resembles plain X; some crop and overlay-title collisions; robot door behind robot; launch failures disappear abruptly. R02 corrects geometry, light visibility, camera and staging, and adds distinct failure motion. Compare actual output before scoring.
## Production controls
R02 run 49135894623: 14 full-resolution benchmark jobs and 6 motion checks, no duplicate full render. Verify receipts, PNG dimensions/hash and inspect actual renders. Measure conservative seconds per frame from production-resolution images (not 720p scaled guesses); use plan_release.py to generate a 20-runner matrix with contiguous scene-local shards, exact coverage, longest-first order and no matching verified completed range rerendered. The full workflow refuses missing/false visual or motion approval and source mismatch. Do not create full_release.json until evidence passes.
Three gates: (1) actual scene image review against reference and brand shape; (2) temporal review, contact, camera, visible failure/landing and audio cue; (3) actual full 1800-frame stream/PTS/decode/audio/continuous playback and independent final QA. A technical PASS is not visual approval. If a job has setup failure, recover only affected jobs; never restart same deterministic failure blindly. Final name reserved until all gates pass.
