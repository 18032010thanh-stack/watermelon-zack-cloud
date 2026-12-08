# Production decisions — author-first, selective A/B
Date: 2026-12-08. Scope: EP02 native Modern City; not approval of a complete video.

## Source precedence
A: Town Story Engine pinned at 709befbdfc002d8065014fffa1e86fe174f5b930, original STYLE, ENGINE, STORY_PIPELINE, camera and animation code. B: user-supplied roblox-in-this-town-main.zip, independent Roblox Studio workflow; advice only until compatible with Blender. Ignore the superseded references.zip. Never confuse source B with executable author engine A.

## Evidence and decisions
- Lighting: run 48043958247, A artifact 16160950688, B 16159612493. Same two poses, A night preset vs B adapted no sun + fill. A preferred for environment readability. Not a proof that B Studio lighting is inferior. Keep A for current night sequence.
- Camera: run 48045915638, A artifact 16160543376, B 16162220300. Seven paired stills. A better for faces and threat scale but crops bodies; B better group context. Use original A cinematic camera when needed and B player-camera framing for group/context shots, with motion QA before acceptance. B09 selected path SHA256 351618c991ee59fc2b0bef213cc681a9145ad5b584a4f3160a4ae92479c12ba4; path is a candidate, not approved production.
- Face: run 48047822351, B artifact 16160748271, baseline A 16160950688. Bake equal after normalizing Red face. A shock texture more expressive in sampled frames; keep original library, do not rebuild.
- Animation: use A springs and action helpers, keep approved bench jump; no retesting accepted actions.
- Asset: one shared library, frozen Modern City, reuse existing; acquire only missing essentials once, with provenance.
- Directing/story: adopt compatible B staging ideas, make the rule visible, preserve approved story, do not add unrelated events; no duplication of full scripts or pipelines.
- Runtime: pinned Blender/author renderer via GitHub Actions only. No new camera engine or exhaustive parameter/formation searches.

## Execution rule
Only test a real unresolved problem, one changed factor, at most two candidates for that factor. Reuse baseline evidence. Do not cross product. Stop experiments once a decision is supported. Render actual contiguous story segments with full identical bake and disjoint frame shards; verify frame receipts, review motion and fix only material defects. Preserve frozen assets and author code. This is an operating decision record, not a user approval of any unreviewed final video.
