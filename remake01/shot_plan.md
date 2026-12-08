# REMAKE01 — Source-grounded shot plan

REAL source: 22.755556 s, 1080x1920, 30fps, H.264 + AAC.
Roblox reference: 17.5078 s, 1080x1920, 60fps. It is the adaptation/camera/staging reference, not the story source.
Production: 22.75 s, 546 frames, 24fps, portrait 1080x1920 final; first preview 540x960.

## Story beats observed in the REAL clip
- Opening is already at the front door: over Grandpa's shoulder toward a hooded Reaper holding a scythe. Do not invent a long arrival walk before the hook.
- Cut between Reaper's skull and Grandpa's face. Grandpa indicates himself, then gestures deeper into the house.
- Wide reveal: a warm, lived-in living room; Grandma is seated farther back and a large golden dog lies prominently on the rug in the foreground.
- Reaper reacts. Grandpa stays composed and smiles. The dog wakes, growls/barks, and moves toward the doorway. Grandpa's expression and the Reaper's fear are the comedy.
- Return to Grandpa/dog reaction close-ups, then a cool teal night exterior of the single house. Reaper retreats from the porch; a bright flash punctuates the exit; end on the lit house/door.
- The REAL video overlays WAIT FOR THE END... with skull/lightning marks. Recreate the simple top text; do not upload source video or source audio to the public repository.
- No verified transcript is available. Temporary dialogue is an original adaptation of the visible actions, not a claimed transcription.

## Shot list
| ID | Time | Picture / acting | Camera intent |
|---|---:|---|---|
| S01 | 0.00–1.55 | OTS from Grandpa's shoulder; Reaper waits in the open doorway with scythe | Immediate hook, close foreground shoulder, Reaper readable |
| S02 | 1.55–2.70 | Reaper skull and hood close-up | Cool rim light, scythe shaft stays in frame |
| S03 | 2.70–4.15 | Grandpa face medium-close, calm then surprised | Warm room behind him, fast reaction cut |
| S04 | 4.15–5.30 | Reaper skull reaction | Tight reverse close-up |
| S05 | 5.30–6.75 | Grandpa points to himself, then gestures inside | Hand gesture readable, do not change the story |
| S06 | 6.75–8.65 | Living-room reveal: Grandma seated behind, golden dog lying on rug foreground | Wide/deep composition, dog is first thing the eye lands on |
| S07 | 8.65–9.75 | Reaper processes the reveal | Skull close-up, short hold |
| S08 | 9.75–11.60 | Grandpa smiles and redirects attention to the dog | Face close-up; warm practicals and picture frames behind |
| S09 | 11.60–13.45 | Dog lifts head, barks and gets up | Low dog close-up, quick punch on bark |
| S10 | 13.45–15.25 | Grandpa's smile becomes a confident/stern look | Face close-up; keep him calm, not a fight scene |
| S11 | 15.25–17.00 | Reaper sees the dog move toward the threshold | Reverse medium, readable retreat anticipation |
| S12 | 17.00–19.60 | Exterior porch wide; Reaper backs away/runs from the house | House facade is hero, teal night, warm windows/lanterns |
| S13 | 19.60–21.15 | Reaper vanishes in a stylized bright flash | White/warm flash and short camera hit, no gore |
| S14 | 21.15–22.75 | Door closes; quiet lit house resolves | Stable final exterior hold |

## Custom set / character plan
- Build one custom family house, not Modern City: sage/blue siding, cream trim, slate roof, openable front door, warm windows and porch lanterns.
- Interior is the quality focus: honey-oak floor, cream sofa/armchair, clean rug, coffee table, fireplace/lamp, framed pictures and warm ceiling practicals.
- Exterior stays deliberately simple: small path, clipped hedges, 2–4 trees and distant neighbour silhouettes only where the wide shot needs them. Camera avoids empty world edges.
- Grandpa uses the author's `gary` R6 avatar with silver side hair; Grandma uses `grandma`; Reaper uses `fogg` with a custom dark hood/skull face and scythe attached to the right arm; dog uses the author's golden `creatures.build('dog')` asset, lying at first then rising/lunging.
- Preserve the REAL composition: dog foreground / Grandma background in the living-room reveal. The dog, not a slap, is the punchline.

## Production method
- Use the pinned Town Story Engine/Bounce author code: `anim.Scene`, `moves.act`, `moves.sit`, `camera.shots`, `sets.Batch`, `cutaway`, `sets_school.area_light`, native Blender renderer and native post.
- Shared 546-frame bake; 12 parallel GitHub Actions shards, frame ranges 1–46 through 507–546; independent voice/Foley job; assemble by frame range.
- Public repository contains only authored code and permitted engine checkout references. Source media/audio stays private and is not copied to the repo/artifact.
- Preview 540x960 first. A green workflow is technical success only; visual PASS requires opening and reviewing the actual assembled MP4.

## Temporary dialogue
- Reaper: “I've come for you.”
- Grandpa: “Me? No. Her.”
- Grandma: “Hello!”
- Reaper: “Not her.”
- Grandpa: “Then him.”
- Reaper: “Oh, no!”
- Grandpa: “Go on, then.”
- Dog barks as a separate temporary vocal/Foley cue.

Dialogue above is an editable temporary adaptation; it is not verified source audio transcription.