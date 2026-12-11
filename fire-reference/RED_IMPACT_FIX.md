# Red impact correction — revision7

User request: compare and fix weak/mismatched Red actions near00:09 and the return-to-barrier scene near00:27. Work is performed directly in ChatGPT Chat.

## Diagnosis from actual source and R6 frames

- Source action is a folded-arm, upper-body/shoulder-led ram, not a straight forearm jab. Exact first-contact anatomy is partly occluded.
- R6 kept hip/feet nearly fixed and moved the shoulder by only0.11m. The power parameter changed cadence without changing whole-body travel.
- At the first ram, the actual source holdsF534..537, then recoils; head moves about184px left byF542. The old R6 image remained in a small guard pose.
- The first barrier lacks the diagonal architectural beam struck in the source.
- Debris in R6 travels inward and is behind the rubble in depth, obscuring the reaction.
- The later scene is preparation/dialogue at27s. Its first observed impulse isF1777=29.6167s; R6 starts jabbing around28.5s. The next body-driven impulse isF1873=31.2167s and uses a different crouched windup.
- Source zooms to an approximately30..31px head radius and letterboxes the lower action picture. R6 stays wide.

## Implemented

Visible joint tracks for eight first-ram poses, eight overhead-ram poses, and six crouched-ram poses are stored in reference/RED_RAM_KEYPOSES.json. Held keys preserve the first4-frame hold. Upper-body/hip travel, recoil, source-timed impulses, brief semi-transparent red afterimages, outlined impact styling, and the later zoom replace the generic jab.

First barrier adds only the relevant architectural beam; existing furniture and prop assets are unchanged. Chips now travel outward in front of the wall, with an absolute-time ballistic path. Small barrier recoil begins with the impulse. First wall breakup begins with the later source charge, around11.5s.

Only the measured visible joints are source observations. Occluded arm centerlines and offscreen feet are marked as reconstruction. Other first-barrier episodes and the later alternating attack cadence are reconstructed from the observed pattern, not claimed to be individually traced. No original author project/code is available. No reference-video pixels are used in rendered media.

## Review and provenance

GitHub mode:red_review. Intervals:[498,570),[1692,1908),60fps. Render only Red, then paste it into decoded frames of the exact R6 visual master. The review runner verifies every pixel outsidey628..1006 is identical before video encoding. Raw corrected Red strips are retained.

Base R6 run48749720515,commitcf1764453e5cb12c94ad446f119b2c1df5e4cc31. VisualSHA256:ae3f8d0c53308c578b9488037a59b3bd8106d6df12dcb8fdd10226f7a607d325. Current bake must match current commit/run. V10 runtime and pinned action dependencies remain unchanged.

## Validation before dispatch

AST parse passes. All2910Red pose states have finite joints and unique actor IDs. All8730states from the other three lanes match the R6 motion code exactly. Projected measured head/shoulder/hip points match stored source keys atF524/F534/F537/F542/F1758/F1778/F1872/F1878. Actual rendered appearance, depth and movement are pending GitHub preview review; technical success is not user quality approval.
