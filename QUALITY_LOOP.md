# Watermelon — iterative quality contract

A successful render is not acceptance. Reference MP4 supplies the concept, not the style or the quality ceiling. The bundled author engine, LOOK, camera, materials and original gates are authoritative. Never alter them to make a test pass.

## Revision loop
1. Inspect original baseline; lock factual narration and plan with user approval, as required by SKILL.md.
2. Render every shot and cut phase as stills. Inspect each image; identify defects by timestamp and root cause.
3. Fix story-specific code only. Re-render affected frames for diagnosis, then repeat original gates for the new commit.
4. Inspect 12-frame sheet, run original pencheck and benchmark, report measured estimate.
5. Render preview, run original check, watch the entire video (including sound). Evaluate the criteria below. Reject if any mandatory criterion fails. Even with a pass, fix material improvements that are feasible without degrading another criterion; compare actual before/after evidence. Do not chase a numeric score.
6. Only after preview approval by the user and closure of material defects, render final at original settings and run original check. Review final footage again. Reopen the loop if necessary.
7. Acceptance is a separate recorded decision, not a workflow success or MP4 existence.

## Mandatory review criteria
- science: facts, units, scale and arithmetic checked against reliable sources; distinguish hypothetical scale from established physics. 342 is a model of 114 halvings per each of three axes, not literal atomic cutting. For pilot, verify actual narration and shown action; full film requires separate review.
- logic: visible cause/effect, cut planes and topology, retained/discarded pieces, continuity, no unsupported levitation or teleportation, camera follows meaningful action.
- clarity: subject recognizable, readable composition, caption legible, low visual clutter, cuts understandable at normal playback speed.
- aesthetics: appealing composition, convincing rind/flesh/metal, restrained highlights, original blue background, natural depth and contact shadows; no plastic look, distracting supports or arbitrary restyling.
- style: original author camera, lighting, materials, captions and all applicable original gates; no bypass.
- motion_audio: purposeful object movement, clear transitions, narration/caption alignment, no flash, no dead air, no arbitrary decorative sound.
- technical: actual original gate results, correct dimensions/FPS/audio, no shader errors.
- improvements: document remaining opportunities; resolve material ones before acceptance. If further improvement is not justified, explain why with evidence, not a comparison to a competitor.

Review JSON for dispatch: {"reviewer":"name","verdict":"pass","evidence":"artifact and timestamps inspected","checks":{"science":"PASS: ...","logic":"PASS: ...","clarity":"PASS: ...","aesthetics":"PASS: ...","style":"PASS: ...","motion_audio":"PASS: ...","technical":"PASS: ..."},"open_material_issues":[],"improvement_decision":"what improved / why no further material improvement","user_approved":true}
Use FAIL or UNKNOWN when evidence is missing; no invented inspections. For baseline/stills/sheet/bench reviews only applicable keys are required; see quality script. For final authorization and acceptance all seven checks are required. Evidence must refer to the actual preceding run. A reject report records defects and stops progression. A new source commit invalidates the same-commit stage chain.

## Repo operation
Root workflow extracts the two uploaded ZIPs, validates original SHA256, copies kit to production, and optionally overlays only story-specific files from revisions/ (film.js, story.json, watermelon.js). Original package remains intact. Fixes are commits to revisions/; never edit original archives. Start a new stills chain after source change. Use the same narration/audio through a revision. Baseline can be reused if original archive hashes match. No autonomous AI visual evaluator is installed; reviews must be real human/AI inspection of artifacts. The current scope is the opening pilot, not the full 50–55s film. Before full production, approve factual full narration and extend scene implementation.

This repository contains third-party material. Keep it private unless distribution rights have been confirmed. GitHub Actions usage is subject to account limits.
