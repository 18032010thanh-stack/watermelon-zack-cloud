# EP01 r07 — full preview delivered; perceptual gates pending

## Completed deliverable
The entire EP01 story is encoded as two 540 × 960, 30 fps, 36.9-second MP4s with exactly 1107 frames. The image sequence was rendered with Blender 5.0.1 CPU Cycles at 16 samples on standard public GitHub runners. No AI images or reference-video pixels were substituted for rendered frames. Native 1080 × 1920 / 32-sample images were used for the still gate; a full native-final MP4 has not been rendered.

Render repository: 18032010thanh-stack/watermelon-zack-cloud. Branch: stair-forward-ep01-20261211. R07 render head: 2a3314c4194764aa2a525f131732130ff22ae27e. Run 48838407278 completed successfully. Only the failed runtime installation for 35-frame shard00 was retried; the other five successful artifact sets were retained.

## Source and frame integrity
All ten r07 production dependencies remain frozen in qa/R07_SOURCE_FREEZE.json. Motion SHA256: 7c5d6c9234abdb49145db2829743355c862b4bdff3b295ac0f6a6ef1aa76c2db. Renderer SHA256: ac6cdb8d27acb0b7f37b7f579eef38c9b9cd5f86c0ee60f8049cced7483af5c8. Master V3 remains untouched.

The full proof identified 208 changed frames, [64,163) and [251,360), in both beauty/noFX modes. All 208 current paired frames were V10 archive-verified and strictly collected. The final beauty sequence contains 899 independently revalidated historical frames plus 208 current frames, with original lineage 534 r04 + 102 r05 + 263 r06 + 208 r07. No frame was fabricated, duplicated or filled from an incompatible revision.

Accepted r06 base receipt SHA256: 359579463ee21b148b1d2fd2c2f8488fe22d1768e3db2388fd12b7a1ec385ddf. R07 merged receipt SHA256: d0977c8417c600228b8f79f2e7c0c60c1cd39939dec579619effc2c99ade0ef6. The repaired merge recomputed every reused input in bounded, isolated batches and preserved source/profile/font/archive bindings.

## Visual inspection
The current G1 selection has 12 primary native pairs plus 11 valid repair pairs. Subsequent actual-frame inspection covered 79 trophy PNG/mode samples, 222 projectile/boundary PNGs and a 12-frame full-story overview. Known major trophy/head, projectile/body and premature object-disappearance issues are resolved within inspected frame scopes. Prior mirror, hand-release, shadow-retraction, chain-exit and clock-fall evidence remains bound through the reuse proofs.

Documented MINOR issues remain: wood originates beside an upper NPC boot at 264–268; labels lift discretely at 350/355; the trophy reach briefly crowds the hand and head/neck at 125/130–131; the departing Distraction label is slightly crowded. These are accepted for this preview only and still need actual 1× judgment. Do not claim that every visual defect is resolved or that the whole label return is smooth.

## Encoded media verification
Independent report: qa/G3_R07_FULL_TECHNICAL_REVIEW.json, SHA256 8e48cb82a2da57070d1498298e98bdc0365463066d6af471bdfcdaf4a41fff04. Both MP4s fully decode, have exact 1107-frame presentation grids at frame/30 from zero, 36.9s duration, H264/yuv420p, BT709 limited range, SAR1:1 and 48 kHz stereo AAC. Their H264 picture bitstreams are identical. Every decoded frame was compared sequentially with its source; numerical audio lag is zero in all five tested windows. These are technical checks, not perceptual approval.

The original 162-cue / 86-footstep SFX waveforms remain unchanged and revalidated for r07. The second MP4 uses the private reference composite plus those SFX; that composite is not a verified clean music stem and may retain prior-story effects. Publication rights remain separate from visual/technical gates. Private music/audio bytes are not in this public repository.

Deliverable names, byte sizes and SHA256 values are in qa/PREVIEW_DELIVERY_MANIFEST.json. The noFX review bundle includes trophy [90,155) and projectiles [263,360), each at 1× with the exact SFX crop and silent 0.5× with duplicated frame holds, plus the actual static story overview. The SFX bundle retains its R06 packing name because its WAVs did not change in r07.

## Required next action
Full-production authorization already exists. G1 still review passed; G2/G3 real motion, hearing and uninterrupted audiovisual/muted-story review remain NOT_TESTED because this session cannot actually hear audio or perceive continuous playback. Master MOTION_QA explicitly forbids inferring those reviews from codec checks or contact sheets. G4/G5 remain closed, and no final-native approval is asserted.

The user has been given both complete MP4s and asked for actual 1× audiovisual/muted-story review results and an audio choice: supply the same clean music, explicitly choose SFX-only final, or explicitly accept the reference composite. No reply had been received when this checkpoint was written. Preserve the render guard; do not invent approval. On a real response, address any reported defects, update only the evidenced gates/audio direction, then proceed with native rendering and its required final review when the current gates permit.
