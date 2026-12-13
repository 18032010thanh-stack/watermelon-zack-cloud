# KAY V5 successor: THE HAMMER (native production)
Status: R01 under production, not approved. Reference: Kay EP01 V5 commit 6d008807fc4de4b1bc48672c05f0726e315e67a4, run 48963333215, artifact 16611834728. Use no previous EP02 files or ideas. The original EP01 renderer was baked frame geometry; it is not a recoverable semantic character rig. This episode builds a new independently controllable scene, retaining approved header/mascot source and runtime. No reference-image textures, AI imagery, third-party models or copied music.

## Reference observations
1080x1920 at 60fps, 2508 frames. Header 205px, footer 200px; four lanes 379/377/375/378px and 2px gaps. Room side margins near 54px. Dark recessed wall panels, floor highlights, beveled mechanical housings, amber exit lighting, hard-edged silhouettes with near/far limb colors. Observed head diameters about 36/28/36/35px. Keep these proportions, no stylized faces or generic thick limbs. Source identity header geometry uses selected mascot pose 05; replace title only.

## Art and staging
A steel hydraulic press at x413..656 in each lane, upper beam, paired guide columns, ram shaft, chamfered head, riveted/bolted face and vents; floor anvil with hazard stripe, small control box, maintenance ladder, amber exit x894..998. Scene is planar native Blender geometry with explicit depth layers, shaded color facets, local sparks and dust; no external imagery. Orthographic side view, a single stable portrait camera, lane-specific action timing. Fixed framing is deliberate R01 choice; assess whether dramatic reframing is needed after visual comparison.
Character segment lengths: torso 70px, thighs/shins 46px, upper arm 43px, forearm 42px; thin 8.5px capsules, near/far colors; circular head. IK at ankle/wrist, displacement-driven gait stance, swing lift, velocity-conditioned lean. Separate story paths, contact targets and state curves. Tools attached to actual hand target. Motion is code-driven (not original skeletal rig or baked frame replay). Editable .blend gate is a scene snapshot, script is source of animation.

## Timeline
0-3.3: first common press strike; immediate hazard, characters approach.
3.3-8.5: Madness tests edge; Obsession rushes then recoils; Discipline observes; Motivation confident.
8.5-16: Madness attempts wedge, metal bends and is abandoned; Discipline rolls probe into press then reads indicator; Obsession retries; Motivation falls and pauses.
16-23: Discipline crosses and takes first place; Obsession accelerates through next opening and takes second; Madness finds ladder and override.
23-30.4: Motivation hesitates, then crosses and takes third; Madness climbs and moves lever, flash marks Insanity state; machine reverses upward.
30.4-41.8: Madness descends, crosses under locked press; concluding difference: uses machine control, does not destroy it. Exit and outcome hold.
All times are design decisions, not measured reproduction of EP01 motion.

## Audio
Approved V5 downloadable artifact is silent. Use newly authored industrial rhythm, low mechanical motor, heavy slam/downstroke, metallic clank, sparks, footsteps, switch click, ending sting. No source music or voice assumed. Audio follows actual PRESS/PATH timing. Final mix must be listened to before approval.

## Production and QA
Gate R01: 17 full-size risk frames and 60-frame 60fps gate during Obsession crossing, plus geometry audit over 2508 frames. Inspect actual V5 vs new render for silhouette, typography, lighting, panel density, contact, occlusion, readability. Fix verified issues, do not rerun unchanged failed code. Round 2: verify corrected frames/continuous motion, check joints, feet, props, timing, near/far layering and character vs press clearance; expand to every crossing. Round 3: full film technical verification (2508 unique frames, ordered chunks, audio duration, decode), watch assembled film against V5 for artistic quality/pacing, fix only failing portions. Render full only when visual gates are acceptable. No final label until all three quality rounds pass. Use separate branch and pinned actions; free public runner, no external paid services. Preserve EP01 commit and artifacts.
