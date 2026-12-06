# Production contract — episodes 01 and 02
Only the supplied Zack Blender ZIP is authoritative. GitHub is a transport/compute adaptation, not a replacement engine. Sources: original SKILL.md, WALKTHROUGH_ONION_SHORT.md steps 1–8, TROUBLESHOOTING.md, blender-walk-example/SKILL.md and blender-render-farm/SKILL.md.

| Stage | Gate / evidence | Failure action |
|---|---|---|
| 0 INPUT | Original hash and inner CRC, private source access, approved script, plan reviewed twice | Stop costly work; prepare the other episode; no substitute assets or fabricated timing |
| 1 BASELINE | Pinned Blender 5.2.2, original kitchen_set.py, original pack.py MISSING [], measured geometry, original 360px/16-sample still, visual comparison to reference | Fix only the cause, rerun affected stage |
| 2 VOICE | Approved exact narration; actual voice; remove spoken style prefix; 16k mono; faster-whisper word times, verify text, duration and three-word captions | No guessed time or borrowed sample narration; correct ASR or request voice |
| 3 PLAN + BAKE | Two reviews (story and implementation); actual word-cut timing; original rig helpers; stage-specific .blend files; verify object/bone/face-key names and frame coverage | Fix, recheck twice; keep last good evidence |
| 4 PREVIEW | 1 still per shot at 360–540px/12–20 samples; walk sheet every 5th frame; inspect faces, hair, teeth, clothes, hands, feet, props, texts, window, lighting, camera ray, physics and continuity | Patch, re-bake affected shots, regenerate sheet; do not claim visual PASS from unit tests |
| 5 FULL | Only after visual preview approval and measured render benchmark; original pack.py MISSING []; frame ranges isolated by episode/revision; restart only missing valid frames; verify every frame and hash | Repair missing/corrupt frames; do not reuse frames from a changed bake |
| 6 DELIVERY | Original post.py, ffmpeg 30fps 9:16, actual voice, 3-word uppercase captions, final sheet every 15th frame, check sync on 3 words and watch full MP4 | Reject flicker, missing audio, silent/duplicate frames and timing defects; loop to causal stage |

## Known risks specific to the current episodes
- 01: cue schedule is not a baked character animation. Measure table underside and actual crawl sweep; seated pelvis/feet and spoon-hand contact; align knock sound with impact; do not infer seat clearance from bounding box or grid alone.
- 02: current local bake schedules both routes in S08 although plan starts the approach earlier; S08 may be too short. Fix after real timestamps; allocate approach across S05–08 and retreat in S11. Confirm feet planted, realistic turns, grip and chair/rug contact, no intersection with furniture; central camera ray alone is insufficient.
- Local 63 tests cover timing/math only. Code packages for both episodes are not yet fully deployed. Voice and original ZIP delivery remain blocked; tts_gemini.py and captions.py are absent from ZIP. No final render until implemented and tested; any replacement requires explicit decision.
- Original pack not committed to public repo; do not upload original ZIP or packed .blend as public artifacts. Do not put access tokens in commits/logs. Source secret must be configured before downloading. Generated evidence may be visible in the public repository; only publish outputs authorized for it.
- Existing Blender download failed once with HTTP 403; wget succeeded in infrastructure smoke. Keep version pinned, test archive, record build archive hash. Do not treat smoke as story output.
- CI status and artifact presence are not acceptance. Record commit/run/hash and stage scope; distinguish BLOCKED, FAILED, MACHINE_PASS, VISUAL_PASS and FINAL_ACCEPTED.
- No automatic full render trigger exists yet. Current executable gates are 0 (source), 1 (baseline machine evidence). Stages 2–6 are required acceptance criteria, not implemented CI gates.
- No Lemon code or documentation may be used; branch isolation; never write main. Work on next approved episode while render is running. Avoid re-running a known missing-input failure. Only report Cần chờ render GitHub: CÓ when actual queued/in-progress run exists.
