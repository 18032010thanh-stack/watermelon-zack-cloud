# Fire reference — targets for visual comparison

Status: source observations and comparison suggestions, not a claim that production output passes. Date: 2026-12-11. This file does not add production rules. The authorized goal is the supplied fire reference; the excluded Roblox project contributes nothing here.

## Source and scope

Reference: `YTSave.to_Shorts_Media_pA3OAR7Aee8_4-Mindsets-Who-Escapes-From-The-Fire-shorts_001_1080p.mp4`, 1080×1920, 60 fps, 2910 frames. Source frame index is zero based; Blender frame is source index + 1. Frame 2909 is the last visible frame, at 48.483333 seconds. Four lanes play simultaneously.

This review reuses the already measured layout, beats and exact transitions. It inspects `exact_0000.png`, `exact_2909.png`, `discipline_carry_28.3.png`, `discipline_detail_12.jpg`, `lane4_detail.jpg` and `madness_detail_00.jpg`. Their images are source crops, not generated results. Audio has not been auditioned.

## First image: composition and style

| Element | Observed source target at full resolution | What a visible mismatch means |
|---|---|---|
| Layout | Header y0–249; lanes begin y250,628,1006,1384 and are 378px high; footer begins y1762 | Shared full-frame camera or unequal lane crops will change the central visual format |
| Ground | Initial y521,899,1277,1655, or local y271 | The initial actors must stand on this visible line; later camera zoom can legitimately move it |
| Hero position | Initial head centers: Madness(460,369), Obsession(459,747), Discipline(495,1109), Motivation(464,1487) | A centered actor at x540 loses the source's look-ahead space on the right |
| Figure | Circular head about34–38px; rounded limbs8–11px; standing/running height roughly165–190px depending pose | Thick cylinders, sphere joints or broad torsos read as a different character style |
| Near/far limbs | Both are solid rounded strokes; farther limbs are appreciably darker | One uniform color tangles both arms and legs; black outlines on every tube can make the figure too heavy |
| Initial palette | Lime#BCEE09; red#FD3F49; blue#3481FA; yellow#FDC325; NPC#A59DA2 | Values are compressed source measurements, useful for initial matching, not recovered design swatches |
| Background | Brown#432F24 wall, brown#503C31 floor, muted purple windows; low-contrast furniture | Bright neutral lighting or highly reflective furniture competes with the figures |
| Fire | Sharp tapered yellow/orange/red tongues in stacked irregular shapes, bright yellow-white core, small embers | Opaque smoke, round particle balls or a smooth cone will miss the source silhouette |
| Floor divider | Thin light top edge, visible thickness and gradient falling towards black | A fixed opaque70px mask can clip lower poses and zooms later |

The source is a side-on 2D/2.5D presentation. Recreating it with an orthographic camera is a production choice. It does not prove the source's engine or lens.

## Typography

Header: `WHO ESCAPES` white and `THE FIRE?` orange, both bold uppercase, centered in a combined approximate box x256–822,y66–217. Black outline/drop shadow is prominent. The lower line is larger. Lane names are uppercase, left aligned around x16 and localy10; colored bullet then text with dark outline. Result text extends the same baseline with a separator dot, rather than moving into a new panel.

Dialogue belongs near the speaking character and is smaller, mixed case, with outline/shadow. Do not use the prose descriptions in the beat CSV as the final English caption transcript. Some were intentionally expanded for analysis. Font family is still unknown; chosen font must be labeled an approximation until visually compared.

The source includes the `VARKYN` wordmark and a separate white outline mascot. At frame0 and the final frame it overlaps the header/lane1 boundary. It also moves around13–15s. It is not one of the gray rescue NPCs and does not count as saved. An omitted or static mascot is an explicit remaining difference, not a completed match.

## Useful small proof set

These are recommended samples for quick diagnosis, not an extra user-approval checklist. Frames should be shown as soon as the GitHub artifacts are retrieved and decoded, even if defects are present.

| Source frame/time | Main reason to view | Visible source requirement |
|---|---|---|
| F0 /0.000s | Layout and style | Four simultaneous lanes; thin actor silhouettes; correct palette/ground/text; actual imported furniture |
| F945 /15.750s | Madness contact | Both palms approach/plant on ground; a slab pins the rear foot; body falls forward without foot teleport |
| F1380 /23.000s | Discipline lever | Hero left, fulcrum center-left, slab center, victim right; lever hand-end low and slab-end high; victim now has escape clearance |
| F1698 /28.300s | Shoulder carry | Victim lies across the shoulders: head down behind/left, legs dangling front/right; red injured lower-leg persists |
| F2388 /39.800s | Purpose beam | Two hands meet an inclined overhead beam, one knee lowered, path under beam readable, gray NPC passes without interpenetration |
| F2909 /48.483s | End state | Madness seated injured outside; Obsession still blocked; Discipline lowering rescued victim; Purpose still holds beam with6SAVED |

A still cannot prove foot planting, inertia, punch contact order or a clean state transition. Short existing-range clips around the lever/carry/beam or run phase diagnose those specific remaining risks; additional broad tests are unnecessary once those risks are resolved.

## Camera and motion comparison by lane

| Lane | Camera behavior to preserve | Most important failure to catch |
|---|---|---|
| Madness | Tracking through15.25s, then closer fall/pinned-foot framing; close struggle; wider crawl tracking; exterior stop after40s | Camera pan must not disguise foot sliding; pin remains until jerk free; injury remains during crawl and exterior sit |
| Obsession | Track then frame hero and pile together after2.5s; close punches; Mania punch-in; rapid track; exterior/re-entry framing includes both sides of the second pile | The first and second pile cannot share one destruction state. The second victim is still trapped at the end |
| Discipline | Steady track; widen/stop to include hand-end, fulcrum, slab and victim; follow paired carry; exterior stop/lowering | Cropping off the lever end hides the mechanism. Generic piggyback is a different action |
| Motivation/Purpose | Run slows to a stationary sit; approaches victim; closer sustained lifting; transform punch-in; wider beam/rescue framing | Failed lifts must not release the leg. Successful slab lift starts before PURPOSE label; slab and overhead beam are separate objects |

Camera positions are source-relative framing targets. No reliable physical lens millimeter values are available. Apparent figure scale grows in close-ups, so initial head size/ground coordinates are not locks for the complete video.

## Contact readability

- Lever sequence: fixed fulcrum → lever rotation → load-end/slab contact → grip targets → hand/arm solution. When hero presses left end down, the right end and slab rise; the victim's leg withdraws only after the opening exists.
- Carry: source28.3s has the carrier upright and victim bent across the shoulders. Victim head hangs near carrier hip level on the left, arms hang down, bent legs hang on the right. A far-side carrier hand helps support the load.
- Purpose slab: hands remain on the left edge while the long slab tilts. Victim is on the left with leg extending underneath to the right. Victim pulls back out of the gap; hero lowers slab before letting go.
- Purpose beam: the near-vertical arms end at two distinct points along the same inclined beam. Keep the head below its underside and both hands above the head. Slight load tremor must preserve hand-to-beam attachment.
- Punches: arm anticipation precedes contact, then dust/rubble impulse, then recoil. Endless wrist vibration against an unmoving wall does not reproduce the changing effort.

The existing spec suggests a sustained contact gap larger than roughly a quarter of limb thickness is worth investigating. At9px limb width that is approximately2px. This is a diagnostic aid, not a new arbitrary pass/fail rule. Silhouette, causal sequence and visible action take precedence over whole-image similarity scores.

## Frame exact overlay events already measured

| Change | Zero-based source frame |
|---|---:|
| MANIA label and first white flash |685|
| First faint1ST result |1483|
| PURPOSE label/white flash |2034|
| First faint2ND result |2413|
| Return to OBSESSION |2452|
| First faint3RD·1SAVED result |2692|

The result fade starts are distinct from physical threshold crossings. Purpose saved-count timings currently have0.25s observation intervals, not exact source frames. The final count must be6 and the victim paths must explain that count.

## Production image review R1

Actual GitHub run: `48738398150`. Inspected output: `output/r1_f0/FIRE_F000000.png`, source frameF0. This confirms that an actual four-lane frame was produced; it does not establish a motion or complete visual match.

Layout, ground placement, principal headX positions and hero palette are already close enough to preserve while correcting more visible differences. Required fixes for the matching goal, in priority order:

1. Stride and torso phases differ from source. Obsession/Discipline currently look closer to walking or crouching, whereas source uses elongated running steps. Madness and Motivation also have different elbow/knee directions atF0. Change pose endpoints/phase, not a global scale.
2. Furniture occludes gray NPCs, while source actors are in front of that furniture. The repeated cabinet approximation reads as stacked nightstands. Root has already identified both issues.
3. Obsession's first pile is visible on the right atF0; source has not yet introduced it. Huge floor flames at the far right are also absent at this time in source.
4. Flat unmodulated wall colors lack the source's broad soft shadows and gradients. Flames are narrower and more regular/needle-like than the source's wider irregular tongues.
5. Text weight, character head edge and mascot line treatment need later polish. Current mascot has repeated thin parallel strokes instead of the source's more compact outlined stick figure.

Measured dominant-color head core centroids, in full1080×1920 pixels:

| Lane | Source center | R1 center | Vertical offset of R1 |
|---|---|---|---:|
| Madness |460.2,369.3|459.5,359.9|9.4px too high|
| Obsession |458.8,747.9|458.5,731.4|16.5px too high|
| Discipline |493.5,1109.6|494.5,1110.0|0.4px too low|
| Motivation |463.5,1486.6|463.5,1493.9|7.3px too low|

These were measured by dominant-color connected components in a small head crop, not by an opaque whole-image similarity score. R1 core diameter is approximately34px; source solid core approximately32px plus its thin outer edge. The geometry scale is broadly appropriate.

SourceF0 main-joint coordinates were separately sent to the motion author, with about2px visual reading uncertainty. No contact, temporal or overall visual pass is claimed from one opening still. Subsequent findings should carry actual run/artifact/frame identifiers, and already-good output should be retained when only one dependency changes.

## Real-photo architecture reference inspected

Photo: **Informatics General corridor at night**, Jonathan Schilling, October1983, own work, CC BY-SA4.0. Primary description: <https://commons.wikimedia.org/wiki/File:Informatics_General_corridor_at_night.jpg>. License: <https://creativecommons.org/licenses/by-sa/4.0/>. Inspected preview: <https://thumb.wikimedia.org/wikipedia/commons/thumb/7/72/Informatics_General_corridor_at_night.jpg/960px-Informatics_General_corridor_at_night.jpg>.

Concrete observed cues: repeated tall dark partition/doorjamb rhythm, continuous clear walking strip, darker foreground and brighter distant area, subdued furniture silhouettes separated from the walking path, and low contrast between wall and floor. These are applicable structural/lighting references for the next scene revision. The source video's side view, brown palette and crossbar windows remain video-derived; they are not attributed to this photo. No photo pixels are used as a render texture, and the first frame was not retrospectively described as built from this photo.

## Production image review R2 — opening and F945

Inspected delivered images `FIRE_R02_F000000.png` and `FIRE_R02_F000945.png`. F0 hero pose endpoints and actor/furniture depth are substantially closer to source than R1. This is an opening-still improvement, not evidence of a complete gait or full-video match.

F945 is15.75s. Exact source frame945 was decoded for this comparison. Material staging/contact differences:

- **Madness:** source is already down on a forearm/palm. Approximate full-frame landmarks: head(703,471), shoulder(663,497), hip(537,531), near elbow(640,558), near hand(694,575), near knee(549,580), near ankle(468,574), pinned other foot near(418,573). Source floor is aroundy582–584; slab bounds approximatelyx305–483,y514–576. Far arm is overlapped/dim and was not assigned invented precise joints. R2 still has the hands raised above the floor and the upper body high. Source head diameter≈65px versus R2≈44px, so source also uses a stronger close-up. Correct both pose/contact and camera framing.
- **Motivation:** source hero is low and far left, head≈(240,1557), hip≈(232,1683); floor≈1708. Victim head≈(600,1674), well separated to the right. R2 hero/victim overlap, which changes the action before the hero has approached to help. The actual bench is behind source hero; bench top≈1644 is above his slumped hip. Describe/match the low seated pose in front of the bench rather than inventing precise bench-seat contact or a high invisible chair.
- **Motivation color:** head remains desaturated warm gray/beige through roughly15.65s. Measured median headRGB: F939/15.65s≈137,127,116; F942/15.70s≈141,128,114; F945/15.75s≈147,132,109; F951/15.85s≈176,148,97; F960/16.00s≈217,168,72. Thus recoloring is gradual after≈15.65s. A bright yellow hero atF945 is premature. Source is visibly bright yellow by the inspected16.2s crop, still seated, then begins to rise around16.6–17.1s.
- **Discipline:** source no longer has the initial gray running crowd surrounding the hero at15.75s. R2 retains several adjacent NPC runners. Opening extras need independent progression out of this later shot.
- **Mania:** source at15.75s runs/jumps past a prone gray person and broken rubble. An unchanged clean repeating office misses that staging.

Carry pose caution sent to the motion author for the next review: sourceF1698/28.3s does contain a blue limb protruding left behind the shoulder, tip around(555,1127), but it is below the head center(590,1115), not raised above the head. The other visible blue arm forms a bent support shape around shoulder(590,1138), elbow(598,1170), hand(608,1140). Do not remove both arms downwards merely to avoid the protrusion; match the observed support silhouette.

## R5 targeted review — newly rendered actions

Receipt: `receipts/received_r5_batch1.json`. Actual media reviewed are the 60 fps GitHub shards covering F1092–1273, F1274–1455, F1820–2001 and F2002–2183. Decode/hash/fps checks were already completed by the root agent and were not repeated. This review did not repeat source research.

### Material finding: Madness foot release at F1278

The splice F1273→F1274 preserves character, camera and slab placement. A separate visible occlusion discontinuity occurs at **F1277→F1278 (21.30 seconds)**: the injured shin changes from behind the slab to in front of its visible face in one frame while the foot is still inside the slab's horizontal span. Approximately 35 px of red shin, plus part of the foot/leg silhouette, becomes visible abruptly. The slab's right edge is around x483 in this close-up. This is a depth-order pop during foot release, not a shard-splice defect.

Analysis frame evidence: `../analysis/r5_new_action_review/foot_adj_02.png` is F1277; `foot_adj_03.png` is F1278; `foot_adj_04.png` is F1279. The frame extraction list was n2,n3,n4,n5 relative to the F1274 shard, so the first crop is F1276. The affected render branch stops assigning `pinned_leg` at t=21.3. Root and motion author were notified; this note does not imply an approved implementation change or a corrected render.

### Discipline lever: lowering observed; final hand release pending

The available shard ends at **F1455 = 24.25 seconds**. Through that frame, the lever/slab lower in sequence and the victim has withdrawn before the slab reaches the floor. The hand release/run branch begins at **24.30 seconds, F1458**, so the present shard cannot establish continuity across that boundary. Review F1456–1470 from the next shard before declaring the release passed.

### Motivation to Purpose: outcome passes; contrast limitation

The label and character treatment change at F2034 = 33.90 seconds, matching the previously measured event time. The hero continues lifting the slab; the victim withdraws and the slab is lowered afterward. No reversal of the rescue outcome or character teleport was observed in the sampled action frames through F2183.

The bright panel-wide effect visibly lowers contrast between hands, slab and background during the transformation, and the large central PURPOSE title temporarily covers part of the actor. These are readability/fidelity limitations to report honestly, not evidence of an incorrect story outcome. Without reopening source analysis, this review does not assert that the effect duration or opacity is an exact source match.

R5 batch-one review is therefore **not an unconditional visual pass**: the Madness depth pop is confirmed, and the Discipline release boundary remains pending the next actual render segment.

### R5 follow-up: actual Discipline F1456–1470

The next actual clip, `R05_FIRE_001456_001638_60fps.mp4`, resolves the release-boundary uncertainty above. F1456–1470 was decoded and inspected, including seven representative images and head-position measurements for all 15 frames.

F1457–1459 retain the crouched pose. The hero then rises and begins the jump/run transition through successive intermediate poses; the hands leave the lever, the lever stays on the floor, and the victim remains outside the lowered slab. There is no visible pose teleport at F1458 or at the shard splice. Approximate lane-local head center moves from (358,176) at F1458–1459 to (409,92) at F1470; the largest adjacent displacement is 6 px horizontally and 10 px vertically, with a progressive acceleration/deceleration sequence rather than an isolated jump.

The rise/jump is brisk, about 0.2 seconds, which gives it a light physical feel. This is a smaller movement-quality limitation, not an incorrect rescue outcome or a new material continuity defect. **Discipline release passes this targeted check; no additional correction is requested for this segment.** The separately confirmed Madness foot-depth pop is still a distinct finding until a corrected actual render is received. This targeted pass is not a declaration that the full video is user-approved or an exact source match.

### R6 actual patch: Madness depth correction passes the targeted check

Actual GitHub render: run `48749720515`, attempt `1`, commit `cf1764453e5cb12c94ad446f119b2c1df5e4cc31`. Source PNGs inspected directly from `output/fire-r6-sequence-1274-1298-1/raw_patch_frames/`: F1277, F1278, F1290 and F1291. The manifest identifies the 24-frame interval [1274,1298); its hashes and the accompanying 60 fps preview decode were verified separately by the GitHub pipeline/root receiver.

- **F1277→F1278:** the injured shin remains occluded by the concrete. The previously observed sudden appearance on the slab's front face is gone.
- **F1290→F1291:** head, torso and hands remain continuous. The red injury segment becomes visible to the right of the slab, roughly 25–30 px beyond its right edge, rather than through the concrete face.
- There is a small change in visibility of the red segment where the two legs overlap as their depth ordering changes. This is a residual occlusion detail, not a pose jump or a new material story/contact defect. No further render is requested for this point.

**The specific R5 Madness depth-pop finding is closed by actual R6 images.** This is a narrowly scoped correction pass, not user quality approval of the full video. Production code was not changed during this review.
