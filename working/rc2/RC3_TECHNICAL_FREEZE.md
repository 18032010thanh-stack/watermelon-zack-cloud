# RC3 experimental technical freeze record
2026-12-08. Scope: technical preview orchestration only. Production branch and original RC2/author engine unchanged.

## Evidence
- Microbenchmark run 48058226776: A RC2 700.153 s, B RC3 691.161 s, C alternate sampled grouping 627.288 s total measured worker seconds; 96 sampled frames each. Not an end-to-end controlled speedup claim. Alternate grouping not a full contiguous timeline. Batch post probe ~41.96% faster with exact pixels in sampled batch.
- Quality integration run 48059884406: minimum PSNR 58.73 dB for sampled RC2/RC3 differences; D checkpoint assembly 576 frames reused.
- Normal smoke 48060611993: 60 native frames, 2 s, technical pass.
- Recovery regression 48062273943: 33 valid frames, 27 missing, recovery skipped due to implicit success guard; corrected 47f7e07, 60602ad, 69da38f.
- Real soft deadline recovery 48063859876: 47 reused, 13 rendered, both retry jobs and assembly successful. Initial failures intentional; workflow-level conclusion may be failure. Abrupt runner loss not empirically verified.
- Author bake gate 48067240922: C and D bake and plan jobs successful; artifacts 16171860866 and 16170968760.
- Full D preview via generic batch queue 48069078026: 4/4 render jobs, reconcile and assembly successful; recovery skipped correctly. Artifact 16173151356. 576 frames, 360x640, 30 FPS, 19.2 s audio and video. Verified decoded frame count and SHA256 91d6ab5ca4645d44fb1af457dadf0233df20633b0cb0852ed812d81b3e66693f. Manifest TECHNICAL_PASS_VISUAL_AUDIO_QA_PENDING. Audio -16.3 LUFS, -1.5 dBTP. Worker setup 113.73 s, render 3029.72 s, post 84.48 s, assembly encode 5.2 s; total measured worker phases 3227.93 s; slowest worker 1082.58 s. Not GitHub billing or complete end-to-end wall time. One runner rendered substantially slower (1035.90 s vs 657.45–669.70 s).
- D contact sheet: repetitive close-up dialogue composition and limited full-body blocking; no creative approval inferred. Motion/audio narrative QA not complete.

## Decision
Freeze experimental technical orchestration at validated batch code, no further speculative optimization. Continue creative production on isolated branch using existing source action/asset catalog and queue. No 1080p final without visual/audio approval. Do not merge automatically into production.
## Backlog (not passed)
Abrupt runner loss before artifact upload; real user cancellation; auto-learning cost profiles; full-resolution performance and parity; cache E experiment; billing/time/token comparative benchmark; word-aligned captions and creative acceptance. Do not claim these verified. Manual measured cost inputs permitted for previews.
