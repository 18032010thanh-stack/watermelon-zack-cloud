# WEIGHTS 1000 LB — Blender production plan V2

## User requirements

Reconstruct the supplied English reference in Blender. Do not generate or use
AI images. Render production media on GitHub using the supplied Render Control
V10. Continue through repairs and the complete film; do not treat a plan or a
short pilot as the final deliverable. Perform three distinct QA rounds and repeat
affected checks after fixes. Never label technical success as visual equivalence.

## Locked source

- SHA256: 5aeb18fa0e67f064bcbac5d7203fad4098ffc1d41a2ff15351cb1aa77a33eb04
- 1920×1080, 30/1 fps, 26,754 video frames, 891.8 seconds.
- The original English track is the audio master for source-timed assembly.
- Narrative ends at frame 26,565; retain the 189-frame black video tail.
- Source images are measurement/comparison inputs, never production image planes.

## Recovered work and concrete findings

The earlier branch `video/weights-1000lb-blender-v1` at
`7c67fc8457712b26e033eb2979f08d636766c628` contains an actual Blender 5.0.1
Cycles CPU C02 render (GitHub run 48788275569). The artifact was retrieved and
its API SHA256/ZIP CRC verified. It is procedural 2D mesh artwork, with no AI
images. Inspection shows large reference differences: passer size/cropping,
robotic limb joins, simplified train/school, angular water reflections and facial
expression. It is not accepted as final art. Preserve it as evidence; reuse the
verified V10 setup and useful source palette/landmarks, not its quality status.

## Implementation

1. Build editable Blender character geometry, face controls, cuff hinges, hand
   sockets and IK/contact helpers. Preserve reference proportions and design.
2. Build actual 3D academy/track, train, school, water, courtyard/cottage and
   corridor sets. Match camera projection before adding secondary decoration.
3. Use authored toon materials, geometric/curve linework and controlled colors.
   No generated image assets. Use CPU Cycles until a different backend has been
   proven with this scene and the available runner; no GPU availability assumed.
   For fixed camera drawings, use editable shallow-depth meshes and filled
   Bezier curves when they preserve the illustrated source silhouette better
   than round volumes. The train reaction torso, cloud and stadium background
   now use this method. They contain no source image planes or baked source
   video. Free-camera shots retain the volume rigs and spatial environments.
4. Drive poses by absolute source frame. Bake transforms/visibility into the
   delivered .blend. Keep per-shot camera and independent prop ownership.
5. Render hash-identified frames through GitHub. Store PNG sequences and scene
   receipts; encode and English audio assembly are separate operations.

## First internal repair gate

The frontal walk begins at source frame 903, not 900. Frames 900–902 belong to
the preceding side view. First stills: 903, 975, 1019. First contiguous shot:
`[903,1020)`, 117 frames / 3.9 s. This checks proportions, camera, independent
approach of hero/passer, foot contact, cuffs, water and set density. It is an
internal check and does not replace the full-video objective.

## Three review rounds

**Round 1 — image/reference.** Compare the same source frames at full resolution.
Check silhouettes, face, cuffs and lettering, body proportions, all major
screen-space landmarks, color, line thickness, visibility and scene density.
Record each failed feature; do not invent a percentage similarity score.

**Round 2 — motion/contact.** Inspect normal speed and slow playback around
contacts/cuts. Check stance foot drift in world/projected ground coordinates,
heel/toe motion, wrist/prop lock, weight transfer, release frame, camera parallax,
occlusion and clothing/mesh intersections. Re-render changed ranges, not unrelated
successful shots. Source contact/cut timing target is the exact source frame.

**Round 3 — assembled film.** Confirm source timeline coverage without gaps,
duplicate frames or stale revisions; 30 fps/1920×1080/full decode; English audio
sync and retained tail; continuity of cuff ownership, damage, lighting and poses.
View the complete assembled movie. A pilot cannot satisfy this round for the film.

## Expansion sequence

After the initial gate is repaired, finish the cuff opening, cottage/fire,
train pull, barbell contact and spin/throw windows. Establish the 12 risky stills
and six motion windows in the prior reference data, then author all remaining
shots in the 24 editorial blocks. Those blocks are chapter ranges, not a final
shot EDL; all cut boundaries must be conformed before final assembly.

The complete source timing map and specification remain available in the source
package. The technology section is superseded by this Blender/no-AI-image plan.

## Render operations

- Repository: 18032010thanh-stack/watermelon-zack-cloud.
- Working branch: video/weights-1000lb-reference-v1; do not modify main or the
  recovered Blender-v1 branch.
- Project: projects/weights_blender_v2.
- Runtime: verified official Blender 5.0.1 archive using the original V10 wrapper.
- Request file: production_request.json, exact task/shot/frame scope and hashes.
- First job: single standard CPU runner; concurrency grows only from observed
  runtime/disk/runner availability and validated frames.
- Original V10 status/artifact/recovery tools are retained. No issue notifications.

## Completion evidence

Final delivery requires actual media, GitHub run/commit/artifact identities,
verified downloads, source-frame coverage and all three review results.
Unfinished geometry, an output hash or a successful workflow is not a completed
reference-matched film. Open visual failures must remain explicit.

## Actual checkpoint after R03

- R01 run 48809711071: three 1080p walk stills; technically successful, visual FAIL.
- R02 run 48812753610: all117 frames of `[903,1020)` rendered on GitHub at1080p.
  All six media/receipt ZIPs were verified and ingested with the original V10
  tool. The English clip is3.9s/117 frames and fully decodes. Source comparison
  still fails hand/cup poses, artwork detail, water shapes and gait appearance.
- R03 run 48817614472: sixteen1080p stills across walk, cuff, fire, train and
  opening. All ten artifacts verified and ingested. No scene has visual approval.
- Local repairs after R03 include hand/arm phase and cuff-facing direction in
  the walk, cuff hinge/palm geometry, fire hip roof and actor timing, opening
  giant translation and plate trajectories, train camera direction and a
  source-contour reaction drawing. These changes are not present in R03 media.
- EEVEE feasibility run48821693833 uses actual frozen R03 geometry and the
  same pinned Blender runtime. This is a bounded renderer check, not a production
  engine switch. The walk output runs on Mesa llvmpipe; reflection softness
  differs from Cycles, so production remains Cycles pending evidence.
- Next R04: complete authored motion windows at960x540, then selected1080p
  image gates. A fresh-process native replay of the last requested frame checks
  whether the saved `.blend` reproduces the procedural output without importing
  the generator. Numerical tolerance and any nonidentical pixels are recorded.
- The remaining chapters of the891.8s source are not authored. No full-film
  assembly or full-film third QA round has been completed.
