# R01 source checkpoint — WIP

Initial source checkpoint: 5dc168064b13c81e76e36139e9d58587528968d7.
That snapshot deliberately contained no render request.

The subsequent proof_v01 submission is explicitly authorized and is defined by production/run_config.json: 18 jobs, 658 frames, 30 fps, 540x960, 24 samples, final renderer quality. It requests three motion proofs, not a completed narrated film or a visual pass. The workflow permits 12 simultaneous jobs and preserves completed output.

This commit records the frozen scene/bake/graphics snapshot associated with that request. The local worktree was not reset or overwritten during publication. Source footage, audio, review media and Python caches are excluded from this render checkpoint. Original author code and V10 retain their recorded pins.
