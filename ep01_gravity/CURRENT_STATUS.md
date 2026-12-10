# EP01 — confirmed seating correction in progress

User scope: complete this95-second EP01 with TTS, verify its actual picture/audio, then package the proven workflow. Do not start another story first. Existing house/prop assets, original author source, ten production principles, GitHub Render Control V10 and Chat execution remain in force. Subtitles are ordinary postproduction; no per-frame face-occlusion checks. “tiếp”, “.” and equivalents authorize beneficial continuation within this scope.

## Latest concrete finding

Full production run48620448896 at32fca328d5010bcdbb49b3253d013a13177bb7a0 produced real1080p24 final-quality clips. Part05 passed its scoped review. Part17 revealed Gary’s legs crossing the chair cushion; root independently confirmed frame941. Original author act.pose() applies standing leg compensation when torso.pitch is supplied without explicit leg channels. The two Gary gestures at16.4/19.7 seconds omitted seated legs.swing95.

The scene adapter now passes legs.swing95 explicitly in those two calls. Native author files, all other actor channels, props, camera, audio and timing are unchanged. The corrected full bake SHA256 is2c27286f0920931c7ada940b5bb7f4db2a99b2473c6d14f526af6a36615afc58. Exact bake comparison changes only Gary’s two leg values at frames395–1640 and1642. Whole parts01–06 and30–40 are unchanged; parts07–29 need corrected picture. Details are in scene/gary_seat_fix/impact.json.

A small actual-image/motion gate is selected: five1080p final-lighting stills and a16-frame seated-leg motion clip. Its dispatch intentionally supersedes the known-invalid production workload through the same workflow concurrency group, preserving uploaded artifacts. Verify the cancellation/new run from GitHub before claiming it occurred. Reuse only completed outputs whose exact frame data and render inputs match the corrected target.

## Runtime failure

Part21/job149417062902 failed before Blender: apt could not locate libegl1/ffmpeg. Part05 successfully installed both on the same Ubuntu26 image; the specific network cause is unconfirmed. The next gate pins Ubuntu24.04 and makes apt index update report errors strictly. Blender5.0.1 and its official archive checksum remain unchanged. Native rerun was attempted but GitHub rejected it because the parent workflow is still running; this was not an approval rejection.

## Preserved work

TTS/action/ambience mix:95seconds,14 narration sections,31 subtitle cues. Source WAV/MP3 decoding, levels and text/font coverage checked. One local ASR pass found all14 sections; one S10 recognition difference remains unconfirmed. No listening-based pronunciation claim. No audio regeneration is required for this leg correction.

Voice source cache commit4aee9985e730e4f10727fb5805420afc7b4d4c9d, file ep01_gravity/audio/EP01_VOICE_SOURCE.zip, SHA25664de1b311a9dc0fbee3cdcf4efa924a09280e77a0186bb3e4ecf86a8fd368134. It retains14 original MP3 segments,14 clean WAV segments, isolated narration WAV, script, parameters and measured timing.

The earlier rope-entry correction and kite correction remain in the scene. Previous detailed evidence and completed run/artifact IDs are in quality_findings.json. No reusable workflow has been declared complete. Final video remains pending.

## Next action

Inspect corrected gate outputs, then render only missing/affected parts. Reconcile exact frame coverage1–2280 across explicitly identified source artifacts; permit different source revisions only when retained frame data is proven unchanged. Add audio and subtitles after picture assembly, review the actual final file, then publish the reusable workflow. Keep V10 core files unchanged and use the task adapter for this work.
