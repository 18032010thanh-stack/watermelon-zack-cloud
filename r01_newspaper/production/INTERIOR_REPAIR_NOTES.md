# R01 — interior repair notes and preview handoff

Date: 2026-12-11. Scope: preview repairs for source frames 03, 10, 11, 13 and 14, plus the shared interior builders. This is a preview implementation, not a final-video approval or a completed motion/audio QA claim.

## Ownership and unchanged source

Implementation is in `scene/full_interior_sets.py`. Original author renderer/rig/importer files are unchanged. Each local render ran the author-source hash gate in `render_r01.py` and completed without frame errors. Parent agent owns `full_story.py` and bake regeneration; exterior agent owns `full_sets.py` lighting/cast styling and the animated-cup mapping.

## What changed

- Home: actual wood dining chairs replace the black armchairs in breakfast scenes. Table material now has long wood grain that remains visible on a scaled imported mesh. Three breakfast settings now use an acquired complete model containing dishes, egg/bacon, toast, mug, drink and cutlery. Primitive substitute food/plates were removed. Traffic-reader dressing moves the closest setting out of the held page instead of hiding all useful breakfast context. The rear window is narrower and sits on the left, so the close mother angle sees the source-like plaster wall. Plank floors sit above the existing proof ground plane; chairs/tables were re-grounded while keeping the 3.1 table-top contract.
- Classroom: original native school-desk geometry is retained. Wood panels and parquet were darkened and given restrained long grain. Full-height timber divisions and framed wall boards give the back wall structure. Local area fills were reduced; global indoor sun was removed by the exterior adapter. A bowed hero and a tighter trio of young pupils are parent-owned pose changes.
- Corridor: reused the complete native hall. The transform was corrected from world Y+44 to Y-44, because the old placement put the long portion behind the camera and left only 20 units behind the teacher. The visible corridor now recedes toward Y-108. All cutaway planes follow this transform. Added the missing second direction of ceiling rails; reduced native light energy and window emission; kept lockers, doors and light panels. A lower diagonal camera now sees the ceiling and repeated lamps.
- Newsroom/editor: acquired an actual wooden rocking chair, light ceramic tea cup and actual plate used as saucer. Added only the tea liquid surface inside the cup. Moved the small tea table to (1.05, 1.8), so it no longer blocks the entire rocker. Brick floor became wood planks. Press columns were narrowed from depth 3.3 to 1.3, with feet/caps/rivets adjusted, because the old side face read as a large flat wall hiding the mechanism. Reduced room fills. The editor camera and cup grip are parent-owned.
- Press output: blank feed web now follows the feed roll and roller fronts, with width matching the outgoing page. The finished stack is at (-5, 6.7, .123), 3.0 wide by 3.8 deep, with upright headlines. The spare stack is also upright and portrait. The tested outgoing page stays above the tray until it clears it, then descends; this fixes the actual headline occlusion/intersection in the old mid-cut frame.

## Acquired models

Five files are in `r01_newspaper/assets/`:

| File | Creator | License | Purpose |
|---|---|---|---|
| `rocking_chair_creativetrio.glb` | CreativeTrio | CC0 1.0 | Editor rocker |
| `wooden_chair_voxeldev.glb` | Voxel_dev | CC0 1.0 | Breakfast chairs |
| `teacup_google.glb` | Poly by Google | CC BY 3.0 | Light ceramic cup |
| `plate_isalousberg.glb` | Isa Lousberg | CC BY 3.0 | Saucer |
| `breakfast_jarlanperez.glb` | Jarlan Perez | CC BY 3.0 | Complete served breakfast |

The download UI and license notices were inspected. Each model was checked in front/back Blender stills before placement. Exact URLs, hashes, file sizes and attribution are in `assets/INTERIOR_REPAIR_ASSETS.json` and `assets/INTERIOR_REPAIR_ASSET_CREDITS.md`. The tea cup was published lying on its side; `acquired_asset()` corrects its child transform by -90 degrees X before normalization. Animated root rotations therefore remain meaningful.

## Shared APIs

`home_room(scene, data, origin=(0,0,0))` returns the same handles dictionary as before. A non-zero origin translates the new set root and only the cutaway planes created by that call. Proof builder can call it at origin (100,0,0) without translating anything again.

`teacup_asset(name='editor_teacup', loc=(0,0,0), height=.65, saucer=True)` returns a root whose base is the saucer underside. The production cup mapping imports it from `full_interior_sets`. Total height is approximately .73; cup+handle width about 1.5. This helper does not author arm animation.

## Tested camera/pose/prop handoff to parent

These coordinates are reconstructed estimates validated in local stills, not recovered camera metadata from the source film. Keep a small push within this framing if desired, and verify the native render after bake integration.

| Action | Camera target | Camera position | FOV |
|---|---|---|---|
| `traffic_reader` | (-3.5, 1.1, 3.7) | (-6.6, 5.4, 6.3) | 45 |
| `classroom_high` | (0, -1.3, 3.4) | (0, 14.5, 11.8) | 50 |
| `teacher_orders` | (-3.5, 1.5, 4.2) | (-8.3, 10.5, 3.4) | 50 |
| `editor_sips` | (2.8, -.3, 2.9) | (10, 7, 5.4) | 50 |
| `press_output` | (-5, 5.4, 1.2) | (-4, 12.1, 13.3) | 48 |

- `traffic_reader`: paper size [2.3, 2.8], held by hands, offset (0, .25, .1), rotation (55, 0, 0). Preserve the carry pose; the old post-loop overwrite was removed by parent. Mother head turns toward the camera (positive head yaw around 20 degrees in the tested rig), not away behind the forelock. The author's `neutral` expression is used for the source-like oval eyes and closed mouth.
- `classroom_high`: bully marks (-2.9,-2.5), (0,-3.6), (2.9,-2.5). At the target frame the tested hero uses torso pitch 20, head nod 25 and arm swing 90 degrees; baked Euler X values are -20, -25 and +90 degrees respectively. Preserve the throw timing and recompute the released boats from the new actors.
- `teacher_orders`: teacher yaw 20 degrees; left arm swing 55/twist 20 and right arm swing 65/twist 20. Source is a stern instruction; do not use an open-mouth talking expression in every sampled frame merely because the action is speech.
- `editor_sips`: after parent visual review, the target frame uses head Euler Z -75 degrees (looks screen-left in this +X/+Y camera) and the author's `neutral` expression. A +25 degree test showed the back of the head and was rejected. Cup scale is (.75,.75,.9); its offset relative to the sampled right-hand point is (0,.55,-.12), with rotation (0,0,0) at the lowered/chest phase. Preserve the existing right-arm pose: an outward-raise test made the hand intersect the bowl and was rejected. Tilt only at the sip phase, while preserving contact. Do not infer a full sip motion pass from the still.
- `press_output`: page size [3.0,3.8], rotation (-90,0,180). For normalized cut progress t in [0,1], y=3.2+3.5t; u=clamp((t-.55)/.45); z=2.60-1.08*smooth(u), where smooth(u)=u*u*(3-2*u). Page location is (-5,y,z). Final page height 1.52 clears the stack top by about .026. This avoids dropping through the tray halfway through the cut.

## Local visual evidence

Under `R01_PRODUCTION/interior_repair_canary/`:

- `scene_v6/F0219/0014.png`: 540×960, 16 preview samples, final mother camera/paper framing before the small head-turn correction.
- `scene_v11/F0219/0014.png`: 360×640, 8 samples, same framing with head turned toward the camera and the source-like neutral expression. Supersedes v7's default smiling face.
- `scene_v2/F1546/0037.png`: bowed hero and tightened pupil trio; later tabletop grain update is code-complete.
- `scene_v3/F1758/0015.png`: long hall, full ceiling grid, visible repeated lights and revised teacher pose.
- `scene_v10/F2125/0012.png`: complete rocker, smaller light cup/saucer, unobstructed furniture, thinner press column and screen-left neutral editor face. Supersedes the too-large cup/front-face v5 and rejected v8/v9 pose tests.
- `scene_v4/F2419/0015.png`: portrait paper and upright headlines, no tray penetration at the matched frame.

These are iteration stills, not the user's final review set. Native 1080×1920 preview renders, shot-to-shot continuity and the full motion/voice/soundtrack have not been signed off by this subtask. Avatar hair/face shape remains an approximation from the actual reusable cast; frame 13's angle differs from the source even though the requested rocker/tea/wood/press context is restored. Final-video production still requires the user's approval of the delivered preview set.
