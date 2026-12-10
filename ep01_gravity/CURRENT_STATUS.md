# EP01 — production in progress

Latest user instruction, 11 December 2026 (Asia/Bangkok):
- Produce this complete episode using TTS narration.
- Resolve actual quality failures before packaging the reusable production workflow.
- Only then start the next story, following the original story form; reuse existing resources when appropriate.
- Add subtitles after the video is assembled. No per-frame face-occlusion checks; face overlap is acceptable.
- House and prop asset rules, original author code, GitHub V10, and Chat execution remain in force.

Additional user authorization: “tiếp”, “.” or equivalent approves beneficial production decisions and actions within this project. Continue routine implementation and fixes without asking again.

Current stage: all required source models are imported. Opening cup, chair seating, rope grips and post/table contacts passed corrected still review. The kite is face-on and fully framed in the actual1080p proof337. Original EEVEE final lighting is selected at1920x1080/24fps/16samples after comparing actual images; dropping to the author preview lighting weakened grounding, and Cycles gave no speed benefit.

The actual 3-second motion clip revealed a one-frame rope extension at Dad contact 60.7s. The task scene now keeps the tail present and moves it continuously into both Bo's and Dad's hands. Contact times 44.8/60.7 and pull 61.96 are unchanged. All scene frame states 1489–1492 match the accepted final-lighting proof exactly. Both 16-frame corrective clips passed actual MP4/frame-sequence review in run 48618876984. The full 95-second production run was dispatched at 2026-12-10 18:47:51 UTC (11 December 2026 01:47:51 Asia/Bangkok).

Audio: 14 TTS segments with action sounds and ambience, exact 95-second WAV, and 31-cue UTF-8 subtitles are committed on the task branch. Decode, duration, loudness/peaks, source-text completeness and Vietnamese font coverage checked. One bounded local ASR pass found corresponding content for all 14 sections and no missing sentence/section. S10 has one unconfirmed recognition difference ("ghế đã nghiêng" / "ghế đẳng yên"); this is not a confirmed TTS defect. No claim of listening-based pronunciation review. Subtitles are burned only after picture assembly.

Current repo: 18032010thanh-stack/watermelon-zack-cloud, branch ep01-gravity-chat. Active full run: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48620448896 at render commit 32fca328d5010bcdbb49b3253d013a13177bb7a0. At the latest checked job state, 20 rendering jobs are running and 20 remain queued; no production part is yet delivered. Completed motion run 48613555942; completed final-lighting run 48614894944. Render receipts and actual findings are in quality_findings.json and the corresponding GitHub artifacts.

Full scope: 2280 frames in 40 contiguous 57-frame jobs, at most 20 parallel standard public runners. The verified bake is pinned by SHA-256 85269eaa32002ef17dc52fb952e9bc5614f05c39dda03ff367e982b2ed229102 and checked before each expensive render. Final video quality review remains pending after assembly. No EP02 initiated; no reusable workflow declared complete.

Continuation: retrieve completed production artifacts from the active run as they become available; verify their receipts and decode and inspect actual representative motion. After all parts succeed, the existing assembly job concatenates picture, adds the TTS/action/ambience mix, then adds subtitles. Review the final output before publishing a reusable production workflow. Check the raw jobs/artifacts API with per_page=100; convenience wrappers may return only 30 items.

Only changes to ep01_gravity/production/run_config.json trigger this task workflow. Source-cache and checkpoint-only commits do not restart the costly render. Preserve the active render commit in receipts even if later documentation/source-cache commits advance the branch.
