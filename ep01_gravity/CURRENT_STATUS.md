# EP01 — production in progress

Latest user instruction, 11 December 2026 (Asia/Bangkok):
- Produce this complete episode using TTS narration.
- Resolve actual quality failures before packaging the reusable production workflow.
- Only then start the next story, following the original story form; reuse existing resources when appropriate.
- Add subtitles after the video is assembled. No per-frame face-occlusion checks; face overlap is acceptable.
- House and prop asset rules, original author code, GitHub V10, and Chat execution remain in force.

Additional user authorization: “tiếp”, “.” or equivalent approves beneficial production decisions and actions within this project. Continue routine implementation and fixes without asking again.

Current stage: all required source models are imported. Opening cup, chair seating, rope grips and post/table contacts passed corrected still review. The kite is face-on and fully framed in the actual1080p proof337. Original EEVEE final lighting is selected at1920x1080/24fps/16samples after comparing actual images; dropping to the author preview lighting weakened grounding, and Cycles gave no speed benefit.

The actual3-second motion clip revealed a one-frame rope extension at Dad contact60.7s. The task scene now keeps the tail present and moves it continuously into both Bo's and Dad's hands. Contacttimes44.8/60.7 and pull61.96 are unchanged. All scene frame states1489–1492 match the accepted final-lighting proof exactly. Both 16-frame corrective clips passed actual MP4/frame-sequence review in run48618876984. The full95-second production scope is now selected for dispatch.

Audio:14 TTS segments with action sounds and ambience, exact95-second WAV, and31-cue UTF-8 subtitles are committed on the task branch. Decode, duration, loudness/peaks, source-text completeness and Vietnamese font coverage checked. No claim of listening-based pronunciation review. Subtitles are burned only after picture assembly.

Current repo:18032010thanh-stack/watermelon-zack-cloud, branch ep01-gravity-chat. Completed motion run48613555942; completed final-lighting run48614894944. Render receipts and actual findings are in quality_findings.json and the corresponding GitHub artifacts.

Full scope:2280 frames in40 contiguous57-frame jobs, at most20 parallel standard public runners. The verified bake is pinned by SHA-25685269eaa32002ef17dc52fb952e9bc5614f05c39dda03ff367e982b2ed229102 and checked before each expensive render. Final video quality review remains pending after assembly. No EP02 initiated; no reusable workflow declared complete.
