# Kay EP01 V5 — independent foundation audit (2026-12-14)
## Mandatory production method — user clarification, 2026-12-14
This section overrides any previous suggestion to regenerate QMS from rendered reference pixels, or to use volumetric character modeling.
- Build every semantic object as editable structured **2D** Blender geometry (planar polygon meshes, Bezier curves, or Grease Pencil as appropriate): character head/torso/limbs, machine components, props, environment, lettering, and effects. Objects have semantic IDs, separate layers, local pivots, materials/colors and controllable transforms.
- Characters remain flat 2D; no 3D character meshes, extrusion, volumetric bodies, perspective reconstruction, or 3D character rigs. A small Z offset is allowed solely for drawing order (near/far limbs and foreground/background), never for giving the character 3D anatomy.
- Animate semantic 2D objects through independently authored keyframes, planar IK/FK, constraints and state controls. Store editable actions and contact/prop attachments. Demonstrate independently changing poses, timing and direction without reconstructing the canvas per frame.
- **Prohibited:** converting any original/reference/video-rendered pixels to QMS1/QMS2 geometry or similar screen-space pixel rectangles, mosaics, traced per-frame surfaces or video textures as the production method. Retain existing EP01 caches and rendered source only as historical/visual comparison. Reference measurements of contours, joints, palette, timing and proportions are allowed; a measured motion track may guide an editable native rig.
- No AI-generated image/video assets. All production graphics must be authored and rendered in Blender on GitHub. Use orthographic camera and planar layer transforms. Preserve the Kay V5 visual identity while independently authoring new scenes.
- Acceptance: inspect named component geometry and verify flat character topology, editable poses/actions and persistent object identity across frames; visually review native continuous microclips and interaction/contact before any full production. No QMS-based source renderer in native production workflow. No episode after EP01 is to be accessed.
- Current native_motion_probe.py uses planar local vertices at z=0, rotation around Z, named capsules/disks and planar IK, and no QMS code. It is consistent in method but is an unapproved test, not a complete animation master; its saved blend currently represents a pose snapshot, so editable animation persistence remains a required next improvement.

## Scope lock
- Base: 6d008807fc4de4b1bc48672c05f0726e315e67a4. Technical source: 6df3c353c2d5517db0642f2de7d1e82e516aacc5. Mascot run 48957247690 / b22fe5f3955892768ce8a48d8b98b21faafc6b73.
- No later Kay episodes accessed or used. No new episode commissioned or created. No source images/video textures or generated imagery for native test.
- Preserve both original branches and all pinned inputs. This audit does not assert rights to publicly redistribute reference-derived media or audio.

## Verified recovery
- Original run 48823917685: four ZIPs 16544487506 (0–627), 16545141445 (628–1255), 16543734592 (1256–1883), 16544753571 (1884–2507). All downloaded; ZIP SHA-256 matched API digest, CRC passed. Contain RGB lossless shard video, selected QA PNG, bake/render logs and receipts; **not** full individual QMS2 caches. Receipts show Blender 5.0.1, Workbench, tolerance 1 and no image textures. Expire 2026-12-18 UTC.
- V5 run 48963333215, artifact 16611834728 downloaded and extracted. Actual FFprobe: H.264 video only, 1080x1920, 60 fps, 2508 frames, 41.800000 s. File SHA256 0d0722b65018e576857e01dd89df17b828f9693128956ed72c9f1725fc007096 matches receipt. Expiry 2026-12-26 UTC. Four V5 intermediate shards remain available until 2026-12-19 UTC.
- Mascot artifact 16609214035 downloaded/extracted, 5 header PNG, 5 mascot PNG, 5 .blend poses, comparison images and receipt. Header 05 SHA256 a664c3f384f9c1bb6277066a06fc12b40adf5f7ccdb42a75665e44c83e30cb05 matches V5 header lock.
- Exact V5 checkpoint contains shredder/data/gate_cache/frame_000240.qmsz, frame_001500.qmsz, frame_001800.qmsz only. These are gate cache inventory, not a confirmed full sequence. Encrypted input parts 000–018 and secure manifest exist; no attempt to bypass encryption. Full lossless video is retained only for comparison and measurement; new pixel-derived QMS geometry is prohibited.
- V5 source is post-render re-layout/recolor, not new animation. Header 205 px, footer 200 px, lane heights 379/377/375/378, gap 2 px. Labels #FFFFFF / #DA1452 / #3F7FE9 / #F6C93A, Lato Black, Lato Heavy rank, selected mascot pose 05. Episode-specific rank timing/INSANITY not global constraints.
- Audio: V5 intentionally silent; source original AAC payload SHA256 b1972a37c5d2412dc61dc8e4cdf3aa295c2d91edc1bb9c7b218b4a85a3b21591, 1803 packets, 44100 Hz stereo, duration 41.865578s. Verified by historical EP01 final_audio_tail_fix.json at V5 checkpoint. Actual original final MP4 or AAC not recovered in current Library search. Do not publish audio without rights; mux privately only after file hash/packet validation. Do not claim complete V5 audio until done.

## Technical distinction and reuse
1. Preserve original QMS reader/region baker and renderer for comparison/forensic reference. Screen-space colored rectangles cannot be interpreted as articulated anatomy, semantic prop meshes, editable cameras or physically simulated contact.
2. Reuse mascot geometry construction and two-bone IK as a verified static pose technique, not as an existing animated rig. Seed dimensions from EP01 documentation (head dia 40, torso 79, legs 48+48, arm 44+43 in mascot code, line 8–9; approximate original pixel units). Fit character-specific variations before declaring an animation master.
3. Reuse frame contract, source/hash/coverage verification, Blender 5.0.1 setup, parallel independent shard rendering, precise concat, receipts. Do not rerender approved original frames or publish large reference files.
4. Replace V5 hard-coded old-lane cleanup and rank timestamps with true native layout and independent lane camera transforms for new original content. Retain V5 identity.
5. Build the scene vocabulary as semantic reusable planar 2D assets: steel wall panels, floor strip, curved blade rotor, hub, bearing, bolt details, bracing, glow and sparks, cable, rails, hinged lockers, crates, doors. Do not treat the flattened QMS geometry as true machine mechanics. Use layered planar geometry, controlled color gradients and orthographic camera; use planar visual layers, gradients and authored highlights for apparent depth; no volumetric characters.

## Direct visual observations
- Reviewed 20 V5 QA frames spanning whole 41.8s, decoded frames 0–119 in sequence and inspected boards sampled every 8 frames, each lane separately.
- Madness starts near upright, hesitates until about .4s, then shifts weight/accelerates; lowers pelvis and torso noticeably ~1.3–1.75s near the machine. Not a constant gait.
- Obsession begins mid-stride at frame 0; clear forward lean, extended alternating legs, then crouch/jump transitions. Different image scale must not be mistaken for shorter anatomy.
- Discipline starts slowly and turns into a run ~.8–1.0s; a relatively upright torso and deliberate arm/leg posture. Later cable recoil, brace, recover, reinforce, escape require causal contact states.
- Motivation has a brief initial hand/arm gesture (~.27–.4s) and slower initiation, then running; later injury, reduced saturation and limp/crawl require asymmetric load-bearing and contact.
- These observations are screen-space and approximate; full gait frequency, foot lock and limb fitting are not yet quantified. Derive camera pan/zoom from stable wall and floor features before estimating world motion. Label occluded joints and do not infer them as measured truth.
- The original timeline.json and BAO_CAO_FINAL.md document event ranges for the full episode. Preserve event identities for technical study; do not copy rankings or story to future episodes by default.

## First native implementation
- kay_foundation/native_motion_probe.py: distinct provisional gait profiles; actual Blender geometry capsules/disk, fixed segment lengths, leg IK, world-space stance lock, near/far depth, independent phase profiles. Native neutral calibration stage is intentionally not a production Shredder background.
- Run 49170249866 at commit 804c3da95bc32b0aa9052b10bb953e110902825e. Eight risk frame samples precede a 120-frame native clip with same-run exact checksum reuse. Run was queued at observation; **no render or artistic PASS claimed**. The code currently has constant periodic gait rather than fitted start/stop/reaction actions; the .blend export is a pose snapshot, not a baked editable animation. Next step is fit and evaluate against continuous reference poses, not approve a pretty test frame.

## Capability development order and acceptance gates
A. Recover pose tracks from EP01 lossless video (head/shoulder/hip/elbow/wrist/knee/ankle/toe, near/far masks, floor/contact anchors, camera transform and confidence); only key action windows first. Preserve manual correction for occlusion. Fit four separate motion profiles and state transitions. Test 2s locomotion, then stop/turn/jump/landing and injury recovery. Foot contact, lengths, speed changes and silhouettes must match evidence; numeric constraints supplement visual review.
B. Build hand-target and two-hand rigid prop constraints; cable slack/taut/break states, lever-style force transfer with contact pivot, collision and sequential reaction. Test isolated 2–4s shots with visible points of contact. Avoid any prop floating or effects hiding incorrect motion.
C. Build detailed reusable native machine and corridor pieces; separate visual layers and mechanical transforms. Test render still at reference camera scale plus 2–3s component articulation/destruction, matching Kay contrast, edge structure and detail. Keep source and attribution/redistribution evidence separate from rendered original work.
D. Build true four-lane stage/header/camera controller with exact V5 style contract; render multi-lane integration only after motion and assets pass. Captions and rank states are authored events, not frame-mask cleanup. Audio event map and legitimate original/cleared audio only.
E. Three QA rounds: (1) style & geometry at full size, (2) continuous motion/contact/camera/causality, (3) integration & audio consistency. For failed candidate, isolate root cause and change method; do not loop blindly or rerun good shards. All results remain explicitly UNAPPROVED until evidence reviewed.

## Outstanding blockers
- Actual AAC/reference or approved audio-bearing EP01 master not recovered yet.
- Original full QMS cache and independent rig not present in verified artifacts; no semantic machine asset recovered.
- Current native run queued; no visual, continuous, or audio QA pass.
- No new episode production authorized.
