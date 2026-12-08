# Fast workflow — lessons from the simple pair
Scope: future short simple-story episodes, not a change to the immutable source engine or existing final video. User creative approval remains separate from technical pass.

## Observations
- Run 47870556378 delivered A (553 frames) and B (606 frames), 56 shards, 1080x1920 at 30 fps; final artifacts 16104833275 and 16104741423.
- Prior QA reported median 76.2 and 81.6 s/frame and 29.5 cumulative runner-hours; these are prior reported measurements, not wall-clock time or a fresh benchmark.
- No new rig or scene needed; author rigs and helpers reused. Body acting remains stiff. Two rounds of two-shot alternatives failed. Higher resolution does not solve acting.
- Caption files separate; audio sync by listening not certified.

## Execution gates (each turn completes an entire available gate)
1. Asset-first: select source scene, poses and expressions; write both simple stories around them. No complex hand contact or new assets unless needed and explicitly scoped. Hook and payoff must read clearly. PASS when every beat maps to supported action. Otherwise simplify script, not engine.
2. Voice + blocking: produce both voices concurrently; map actual durations, poses, gaze, reaction beats and caption phrases. PASS when timeline covers all audio and actor movement is intentional. Otherwise fix relevant beats.
3. Motion QA: render short representative moving samples on GitHub, including hook, payoff, hardest acting and camera transitions. Batch useful variants together. Check body motion, facial reactions, occlusion, framing and continuity. PASS only on evidence; sparse stills alone are insufficient. If failed, correct the affected segment, then review delta. Do not promote repeated failed camera variants.
4. Low-resolution whole-clip preview: inspect both episodes, including voice and captions. Record manifest hash, unresolved limitations and approval. Audio technical checks are not listening. Do not release final if material creative failures are unresolved.
5. Final: use validated native fps, frozen manifest and GitHub-only render. Parallelize independent episodes and shards within runner capacity; schedule both fairly where possible. Estimate cost from measured representative frames; avoid unvalidated quality reductions. Cache completed matching frames, retry failed shard only. Assemble once all required frames exist.
6. Delivery: verify frame count, fps, dimensions, duration, audio stream, hashes, caption timing, and representative frames. Provide MP4 and evidence. Record elapsed wall-clock separately from summed runner-hours, retries and new assets/actions; unknown metrics stay unknown. Distinguish technical PASS, creative review, and user acceptance.

No benchmark claim for alternative sample counts or resolution until measured. No new render of the current pair without a specific defect or user request.
