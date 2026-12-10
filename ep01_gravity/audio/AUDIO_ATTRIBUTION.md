# EP01 — Audio sources and processing

## Narration

The exact Vietnamese EP01 script was generated with `vi-VN-NamMinhNeural` through the original Town Story Engine `audio_tools/make_voice.py::edge` function, after the user authorized TTS. All 14 raw MP3 files are retained. Speech stays at rate 1.0. Only leading/trailing silence and internal pauses longer than 0.60 seconds were shortened; no spoken material was time-stretched.

The 95-second PCM narration track and individual clip durations were measured with local media tools. No auditory review is claimed.

## Bell recording

- Title: **Bell 1 O’clock**; BigSoundBank sound number 3446.
- Creators: **Joseph SARDIN & Axeline T.**
- Primary page: https://bigsoundbank.com/bell-1-o-clock-s3446.html
- Original WAV: https://bigsoundbank.com/UPLOAD/bwf-en/3446.wav
- License on the primary page: **CC0 (public domain)**, free commercial use, edits and redistribution.
- Recording described by the creators: the church bell tower at La Loupe, France, striking one o’clock.
- Original received media: 48 kHz, mono, 24-bit PCM, 7.372563 seconds. SHA-256 and technical details are in `sfx/bell_source_metadata.json`.
- The mix reuses a cropped original strike and decay for the story cues; it does not synthesize a replacement bell.

## Existing author SFX

The following files were read from the supplied archive `SOURCE/town-story-engine_SOURCE_NO_FONTS.zip`, under `town-story-engine-main/assets/sfx/`. The original notice is retained as `sfx/LICENSES.md`.

| Files | Attribution/license recorded in the supplied source | Use |
|---|---|---|
| `step_grass_*.wav`, `cloth_*.wav`, `wood_knock_0.wav`, `hit_soft_0.wav` | Kenney Impact Sounds / RPG Audio / Interface Sounds; CC0 1.0 | Foot and contact effects at scene event times |
| `amb_park.wav`, `whoosh_*.wav` | BigSoundBank / Joseph Sardin; supplied source describes royalty-free commercial use and prohibits resale of raw sounds | Quiet ambience and sparse levitation accents |

## Mix and captions

`audio_mix_cues.json` records exact cue placement, gain, measured peak/loudness and the scene-event source used. Ambience is crossfaded and gently reduced under the narration. Speech is kept prominent; final sample peaks are bounded without speeding up the voice.

`EP01_captions_vi_phrases.srt` has short phrases with at most two lines. It preserves every script word. Phrase cue times are proportionally estimated inside measured TTS segment windows; they are not forced word alignment. No face-occlusion or per-frame subtitle checks were performed, as instructed by the user.
