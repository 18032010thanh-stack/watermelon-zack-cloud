EP01 — AUDIO PACKAGE, r07 delivery; waveform generation r05

Real procedural SFX: FOLEY, IMPACT, MAGIC, COMEDY_SFX and AMBIENCE.
Every full stem/mix is 48 kHz stereo PCM16, 36.9 s / 1,771,200 samples / 1107 frames at 30 fps.
SFX_ONLY.wav has no music and contains 162 cues including 86 motion-derived footsteps.

r05 adds exactly two quiet Distraction recovery steps at F967/F971 from real supporting-foot transitions after the corrected stair fall. Backward root progress is intentional during recovery. Full-body landing F960 uses the existing body_hit at shared contact clock_distraction_fall; there is no duplicate footstep at F960. All 160 earlier cues retain their timing, gain, pan and asset. BONG stays at clock_hit F946, sample 1,513,600, with its complete 1.62 s tail and unchanged asset hash.

SFX_ONLY and PRIVATE_SOURCE_REFERENCE_PLUS_SFX were genuinely rebuilt for r05. PCM comparisons show changes only in the two new footstep asset windows. The processed PRIVATE_MUSIC_REFERENCE_NOT_CLEAN.wav hash is unchanged: same supplied source mix, excerpt, gain, duck and tempo. PRIVATE_ files are internal cue references only, may include old story SFX, and must never be uploaded to public GitHub. They are not clean music stems.

The source YouTube Music card identifies X-COOL (Super Slowed Instrumental), tienanh109, album X-COOL! (Instrumental). The catalogue candidate is X-COOL! (Instrumental - Super Slowed), tienanh109 / HDN / hailong140, TAZ8 Records. Clean-file acquisition, exact waveform/master comparison, clean-recording edit offset and video-reuse rights remain unverified. Source-mix edit_start_s=0 does not establish the clean recording offset. See MUSIC_PROVENANCE.json.

Actual r05 WAV measurement: SFX_ONLY peak -5.974 dBTP; private composite peak -5.482 dBTP (4x reconstruction), no clipped PCM samples, exact timeline and complete FFmpeg decode. Actual listening and continuous audiovisual playback remain NOT_TESTED. AUDIO_RELEASE_BLOCKED remains separate from technical checks; these measurements do not pass G2/G3/G5 or approve a final/public mix.

r07 is a metadata-only audio revalidation: recomputing the current frozen event/contact-derived schedule yields the same 162 cues and 86 footsteps, with identical IDs, frame times, assets, gain, pan, offsets and foot identities. The picture contains intentional trophy/projectile geometry repairs; actor poses are not claimed identical. Every WAV and audio cue file remains unchanged. Measured r05 peaks and format remain applicable by exact SHA256 equality; no resynthesis or additional listening occurred.

Current evidence: qa/AUDIO_R07_DELIVERY_STATUS.json, audio/AUDIO_QA.json, audio/AUDIO_TECHNICAL_VERIFICATION.json and audio/AUDIO_CUES.json.
Historical qa/AUDIO_R05_DELIVERY_STATUS.json records the unchanged waveform build/measurement; qa/AUDIO_R04_DELIVERY_STATUS.json refers to the earlier waveforms.
Rebuild: python build_audio.py --sync-motion --revision <revision>
Optional private reference: add --reference <MASTER_SOURCE_MIX.m4a>
