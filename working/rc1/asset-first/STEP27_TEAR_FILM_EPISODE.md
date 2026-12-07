# Step 27 — new episode: Why does crying make your vision blurry?
Status: STORY + VISUAL FEASIBILITY CANDIDATE; not voice locked, not rendered, not approved. Separate episode, not B2 Onion delta. Target 60s, 1800 native frames, 1080x1920, 30fps; integrated 240x426 preview before final. RC1 frozen. GitHub only.
Decision: reuse clean living-room and Mom/Kid source acting, existing BodyParts3D eye and illustrative tear objects. No new rigs, character hand contact, knife, onion, or external asset acquisition. New footage requires only source geometry, camera/framing, existing tear marker transforms and a minimal schematic light-path overlay using existing marker style. POV blur is editorial illustration, not optical simulation. Do not claim the character's exact cause of crying or infer a scientifically validated ray trace.
Sources for new factual premise: https://pubmed.ncbi.nlm.nih.gov/29907632/ (tear quantity/quality and optical changes, includes epiphora); https://pubmed.ncbi.nlm.nih.gov/20964981/ (tear film and optical quality); https://pmc.ncbi.nlm.nih.gov/articles/PMC5756679/ (tear film smoothing and changes with blinking). Keep statements qualitative. No medical diagnosis. Preserve BodyParts3D CC BY 4.0 attribution and adaptation notice from original artifact.

## 1. Native visual budget (candidate, not verified motion)
Output inclusive | source/method | visual information
1–60 | ONION_KIDCRY 886–945 | crying hook, crop to face without onion or knife; avoid assuming cause
61–110 | ONION_COUCH 1–50 | flashback, clear television context
111–144 | ONION_TVSCREEN 51–84 | source screen, sharp establishing shot
145–294 | living-room source TV geometry + camera/blur delta | subjective point of view changes from clear to blurred; label illustration
295–444 | StoryEyeAnatomy, eye overview camera | eye anatomy, identify front surface
445–594 | cornea FJ1340 camera close reveal | air–tear interface, normal optical surface
595–744 | existing tear markers + smooth thin surface schematic | normal tear film coats eye; no physical fluid simulation
745–894 | same asset, uneven film schematic | excess tears form irregular surface; distinct shape change, no gas markers
895–1044 | schematic light-path comparison using existing marker/line appearance | aligned vs scattered/deviated light; not ray tracing
1045–1194 | clear versus blurred source TV image as schematic comparison | effect on image detail, different framing from hook POV; no pretend retinal anatomy
1195–1344 | gland FJ1350 / cornea, existing tear marker transforms | tears increase, pooling on front surface
1345–1494 | smooth film schematic after blink | redistribution, no new eyelid rig or invented character blink
1495–1644 | tear marker movement below eye | overflow and recovery, distinguish surface from cheek
1645–1737 | living-room POV returning to focus | visual payoff; do not repeat prior frames
1738–1800 | ONION_TWOSHOT 777–839 | relief, crop/remove any story-specific onion/knife if visible without altering motion; replace if not suitable

Budget: 207 candidate original frames (60+50+34+63); 1593 proposed new native frames; total 1800. Original source ranges unique, no repeated or sampled holds. New visual beats need measurable state changes. If the original face/TV source has incompatible props or gaze, replace by another story-relevant visual, not repeated frames. 1593 is a planning quantity, not a measured render or proof of native motion. Visual feasibility gate requires confirming inputs, source geometry and schematic methods, then actual integrated preview. No full HD until preview fixes and voice lock. If animation budget is not genuinely viable, change premise rather than pad.

## Narration candidate (not synthesized)
Why does everything go blurry when you cry? Imagine trying to watch your favorite show with tears filling your eyes. The screen hasn't changed at all, but suddenly, its picture looks fuzzy. The explanation starts at the very front of your eye. Even when you're not crying, a thin layer of tears covers that surface. This tear film helps keep the surface smooth, so incoming light can form a clearer image. But when your eyes fill with extra tears, the surface can become uneven. Instead of entering the eye through a smooth layer, some light can be scattered or bent differently. The result can look like a blurry camera, even though your eyes haven't suddenly changed shape. As extra tears collect, some spill over the edge of your eyelids and run down your face. Blinking helps redistribute the tear film, and as the excess tears clear, your view can become sharper again. So the next time you cry and the world looks blurry, remember that even a tiny layer of liquid can change the way you see.

## Inputs verified live by artifact listing (not downloaded or hash checked in this turn)
RC1 run 47613298456 / artifact 15971484061; prebake run 47673464722 / artifact 15997771817; anatomy run 47699553171 / artifact 16008935560. All expired=false at initial check. Expected input SHA per handoff: RC1 a4d19eb3c84326e248d1d2cbbcac8feee635d2f30e4c423b3c4108d855730eb9; prebake 59a01e6b7fb1d88d1a9b64c2eb24f767a3d793b21433d73c2793a29725755bfb; anatomy 49ea2006829df48f1cdfc3c0f9e2e58fa296240b09273d83a87c74272018110f. Verify on runner before use. Reuse original post and lights; no automatic B2 look changes.
## A–Z measurement checkpoint
Initial handoff listing timestamp 2026-12-07T08:22:14.295114Z (observed start proxy, not active-work stopwatch). Head checked before this write: e898cee91baaa3f4ed0df3eb89f9dd488e42495b. Other-process B2 run 47778514178 still had active jobs during check; not counted as new episode. New episode workflow count: 0, rendered frames 0, exact reused output frames 0, runner minutes 0, recovery 0. Token and active time N/A. Planned reuse of assets does not count as rendered-frame reuse. Step 1 in progress. Step end, new run IDs, measured voice, per-resolution frame counts and timings to be recorded only when observed. Baseline B2 technical 60s 1800f 30fps, no comparable A–Z timing. No claimed percentage savings.
