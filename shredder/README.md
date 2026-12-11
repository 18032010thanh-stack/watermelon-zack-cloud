# The Shredder — Blender 2.5D reconstruction

Current authorized task: reconstruct the supplied 41.8-second,1080×1920,60fps video in Blender, render through GitHub and compare actual pictures at least three times. This branch is isolated from all older films. Render-control V10 is retained unchanged, with exact source verification.

## What this project does

The reference is flat, four-lane stick-figure animation. To prioritize visual similarity, this project uses **frame-derived geometric rotoscoping**. Every visible part of each frame is fitted by non-overlapping colored quadrilateral surfaces, separated into header and four named lane collections. Blender renders the actual surfaces with an orthographic camera and flat color attributes. It does not display the input as a movie texture, image plane, compositor image, or VSE video. Motion, camera changes, deformations, sparks, lettering, light gradients and machine breakup are baked from the reference at each of the 2,508 frame times.

This is an appearance reconstruction of the supplied animation, not an independently designed film or a freely reposable 3D character rig. Changing the perspective or inventing new actions requires further modeling/rigging work. The source attribution **VARKYN** stays visible. Reference-derived data must not be labeled as original independently authored artwork; this project does not assert a new license over the source animation or soundtrack.

## Relevant files

- `docs/DAC_TA_THAM_CHIEU.md`: detailed visual specification and all four simultaneous story lines.
- `docs/KE_HOACH_VA_KY_THUAT.md`: implementation choices, production stages and acceptance criteria.
- `tools/region_bake.cpp`: deterministic geometric fitting with maximum RGB error bound.
- `tools/geometry_cache.py`: QMS2 cache inspection and comparison utilities.
- `render/render_mesh.py`: Blender scene creation and geometric frame renderer.
- `render/runner.py`: verified source preparation, frame bake, render and encode.
- `render_control/`: exact user-supplied GitHub Render Control V10 code.
- `requests/render.json`: only current workload activation file.

## Quality decision

Round1 at maximum color error4/255 preserved action but produced visible gradient terraces in dark walls and the exit glow. It was rejected. Production uses error1/255 at native1080×1920. Blender Raw display transformation, flat colors, no temporal antialiasing, no extra shadows, and pixel-aligned orthographic camera keep surface colors and contour placement accurate. Final video compression is tested separately from this geometric bound.

## Render identity

Blender5.0.1 Linux x64, official archive SHA256:
`8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09`.

The pinned original author engine was inspected and is a Roblox R6 renderer; its humanoid geometry and motion are incompatible with this flat reference. The current user permits technical-method changes to maximize similarity, so this task uses the new renderer in this branch, identified by immutable commit SHA. It does not masquerade as the original author engine, and no locked EP02 profile is executed.

The reference's audio is retained locally and muxed into the final after verified rendered frames are retrieved. No soundtrack is placed in this repository. Output receipts record exact frame identity, geometry tolerance, rendered PNG hashes and actual time. A successful job by itself is not visual acceptance.

## Private input transport

Only encrypted reference samples are committed. Each current GitHub job generates its own temporary RSA key and publishes the public key. The local source is encrypted once using AES256-GCM, with the key wrapped to those job-specific public keys. Only the matching live jobs can decrypt it. Private keys are never put in artifacts, logs, caches or the repository, and plaintext input is deleted when the job ends. No new account secret or login is required.


## Completed deliverables and verification

The complete production run is [48823917685](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48823917685), rendered from commit `6df3c353c2d5517db0642f2de7d1e82e516aacc5`. All four jobs completed on attempt 1. Coverage is exactly frames 0–2507; no older project's artifact is used.

- `render/assemble_final.py`: verify current-run receipts and join the four lossless RGB shards; produce the final portable MP4 with the full original AAC track.
- `qa/verify_final.py`: complete frame/decode/cadence/audio checks and native-resolution RGB PSNR/SSIM comparison.
- `qa/final_visual_review_COMPLETE.md`: direct source/master inspection of 40 exact frames, all three join boundaries and the complete ending's key actions.
- `qa/final_worst_frame_review.md`: additional inspection of the frames selected by the lowest measured PSNR/SSIM.
- `docs/BAO_CAO_FINAL.md`: detailed final specification, measured results, codec decisions and delivery limitations.

Final packaging preserves the full original AAC tail. Video has 2,508 frames at 60 fps (41.800 seconds), while the original audio/container ends at 41.865578 seconds. A lower delivery size for the RGB master may be obtained only with a lossless recompression verified by all-frame decoded RGB hashes. Frame imagery remains identical to the verified render.

Source media is still needed for a fresh production run. Encrypted input envelopes are specific to the completed jobs' ephemeral keys; rerunning requires new job public keys and a new encrypted payload produced with `tools/encrypt_payload.py`. The repository does not contain a reusable plaintext copy of the reference or soundtrack.
