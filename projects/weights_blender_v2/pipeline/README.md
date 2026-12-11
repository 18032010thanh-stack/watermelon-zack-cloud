# Blender production request runner

This is a task-specific adapter for the current no-AI-image reconstruction. It
renders actual Blender geometry with Cycles CPU, verifies frame files, and
encodes a silent review clip separately. It does not replace Render Control V10,
dispatch jobs, approve artwork, or send messages.

## Author renderer contract

`main.py` is owned by the shot author. Its command-line interface must accept:

```text
blender --background --factory-startup --python-exit-code 1 -t 4
  --python main.py --
  --shot walk
  --frame-list 903,975,1019
  --output output/walk/frames
  --resolution 1920x1080
  --samples 16 --engine CYCLES
  --receipt output/walk/blender_receipt.json
  --save-blend output/walk/scene.blend
```

`--frames 903:1020` is the mutually exclusive continuous-range alternative.
These are source frame IDs, zero-based; range ends are exclusive. The author
renderer must save `F000903.png` etc. and preserve its actual `.blend` scene.
PNG must be RGB or RGBA, 8-bit, non-interlaced, at the requested dimensions.

The renderer receipt must contain at least:

```json
{
  "blender_version": "5.0.1",
  "engine": "CYCLES",
  "fps": 30,
  "resolution": [1920,1080],
  "rendered_frames": [903,975,1019],
  "external_image_files": [],
  "ai_images_used": false
}
```

Record actual scene values, not just copies of CLI arguments. The current
request is entirely geometry based and must have no external image textures.
The original video is a separate reference/audio source, never a background
movie plane or replacement for reconstructed rendering.

## Explicit workload

Copy `production_request_stills.example.json` to the project root as
`production_request.json` once the actual scene is ready. The example selects
three stills. To render the conformed walk, replace `frames` by
`"range": [903,1020]` in the same task and use a new request ID. Frames 900–902
belong to the preceding source shot and must not be relabelled as this walk.

Every job consumes the exact committed request and scene code. No relocking or
asset substitution occurs in CI. Independent tasks must have disjoint source
frame identities. The initial `max_parallel: 1` makes no claim about the
account's unmeasured available concurrency. Increase only after actual runner
capacity and workload duration are observed.

The workflow source lives at `workflows/weights1000lb-blender.yml`; root must
publish it at repository `.github/workflows/weights1000lb-blender.yml` and the
project at `projects/weights_blender_v2/`. Its push trigger is restricted to
`video/weights-1000lb-reference-v1` and these paths. Root remains the only remote
writer. It does not modify the earlier `video/weights-1000lb-blender-v1` branch.

## Runtime and verification

The exact 12-file V10 package is vendored under `vendor/render_control_v10/`.
Its `VERIFY_SOURCE.py` passed the five embedded source-blob checks locally.
The workflow uses the original `runtime/setup-blender.sh`, caches the verified
Blender 5.0.1 archive and leaves the historical artifact fallback disabled.
The expected archive SHA-256 is
`8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09`.

All directly used Actions are pinned to verified commits:

| Action | Commit |
| --- | --- |
| actions/checkout | `11d5960a326750d5838078e36cf38b85af677262` |
| actions/cache | `0057852bfaa89a56745cba8c7296529d2fc39830` |
| actions/upload-artifact | `ea165f8d65b6e75b540449e92b4886f43607fa02` |

No pip-installed image renderer is required. The adapter uses Python standard
library and FFmpeg. The actual Blender version, CPU count, input file hashes,
render wall time, output frame hashes, PNG CRC/inflate checks and encoded-video
decode result are recorded. Renderer source/scene, frame rendering and video
encoding have separate identities. FFmpeg's installed version should be read
from the job log/environment when comparing compressed byte identities.

## Three review rounds

1. Compare actual reference-aligned rendered images: proportions, camera,
   clothing, props, set, light, outline and palette.
2. Inspect moving output: gait/weight, feet, fingers/props, event timing,
   perspective, collisions and impact. A still-only request cannot pass this.
3. Review the assembled timeline with English audio: exact frame coverage,
   continuity, cuts, synchronization, decode and ending tail.

`QA_RECORD.template.json` is deliberately PENDING. Run success and frame
decoding do not approve any of these creative checks. Root records observed
findings and repeats the affected round after a meaningful correction. The
final full-film claim requires actual complete timeline evidence; this pilot
does not supply that evidence.

## Artifact retrieval and recovery

Read jobs and artifacts together for the exact run/head/attempt. The main
artifact contains the scene, PNGs, optional silent MP4, input environment,
author receipt and adapter receipt. A second tiny artifact records the first
artifact's immutable ID/digest after upload. Receipt upload trouble alone must
not rerender valid frames.

Use original V10 tools from its package root:

```text
python vendor/tools/render-control/status.py --repo OWNER/REPO --run RUN_ID --json snapshot.json
python vendor/tools/render-control/artifact_manager.py --snapshot snapshot.json --root artifact-cache
python vendor/tools/render-control/artifact_manager.py --snapshot snapshot.json --root artifact-cache --ingest ARTIFACT_ID downloaded.zip
```

Replace identifiers with observed values. `download_workflow_artifact` is an
available connector operation returning a reusable ZIP file reference; root
must materialize that authorized reference through the supported transfer
route. Verify its API digest and CRC via the original artifact manager, then
inspect actual media. The connector can provide the status/API records when
local `gh` lacks authentication; any such snapshot must preserve original API
fields rather than inventing success.

For failures, inspect the actual job log first. Use original
`recovery_plan.py` with matching job ID/attempt evidence; only verified
transient failures qualify for retry. Code, assets, quality, permissions,
checksum and out-of-memory failures need a concrete fix before another run.

## Native scene replay gate

Every motion range reopens `scene.blend` in two fresh Blender processes and
renders its first and last source frame. A still task replays only its last
requested frame. `native_replay.py` only selects the saved timeline frame and
renders; it never imports `main.py`, calls a shot's `evaluate()`, or repairs the
scene. This catches animation that existed only in the generator's memory.

The output includes the native PNGs, process logs, frame receipts and
`native_replay/comparison.json`. RGB8 comparison reports maximum and mean
absolute channel errors, changed pixel count, and the fraction of pixels with
any channel error greater than 8. A frame passes only when mean error is at
most 0.02/255 and that affected fraction is at most 0.10%. Any failing boundary
frame fails the task. The failed-task artifact preserves the entire output,
including the scene, preview and native comparison, for diagnosis.

Maximum error alone is not a gate: a measured opening F225 native replay with
exact object transforms and bar control positions had mean 0.008706959,
maximum 90, and 0.05067274% of pixels above 8 at sparse edges. Its receipt
therefore says `TOLERATED_SPARSE_DIFFERENCE`, with `pixel_identical: false`.
An actual different opening pose used as a negative control fails this gate.
Exact decoded matches are labelled `EXACT_MATCH`. These checks cover two
boundary frames, not all intermediate poses, physical contact or source
visual fidelity; those remain separate QA obligations.

## Setup recovery after the observed R04 mirror timeout

R04 walk job `150120918113` timed out during dependency downloads from
`azure.archive.ubuntu.com`, before Blender rendering started. The project
wrapper `setup_runtime.sh` now selects Ubuntu's primary archive on the
ephemeral runner and then invokes the original V10 setup unchanged. The
workflow allows 20 minutes for setup and 75 minutes for the full job; rendering
still has its separate 45-minute limit.

`configure_apt_mirror.py` changes the runner's mirror list, or only the exact
Azure URI on images using a direct source entry. It preserves repository
pockets, signing keys and APT verification. V10 source-lock verification and
the pinned official Blender archive SHA256 still run. Setup logs and the
mirror-change receipt are written into the task output before dependency
installation, so a subsequent setup failure also leaves downloadable evidence.

This is a recovery for the measured failure, not a claim that every mirror is
always fast. The next actual GitHub run must establish setup success. Do not
rerun active R04 jobs or completed media; only the failed walk task, with its
117-frame source range `[903,1020)`, is included in the recovery request.

Primary references: [GitHub runner APT configuration](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/configure-apt.sh),
[Ubuntu package configuration](https://ubuntu.com/server/docs/how-to/software/package-management/),
and [Ubuntu archive verification](https://documentation.ubuntu.com/security/software-integrity/archive-verification/).

## Recovered prior work

Read-only snapshot `existing_source/C02.py` comes from commit
`7c67fc8457712b26e033eb2979f08d636766c628`, branch
`video/weights-1000lb-blender-v1`, path `projects/weights-1000lb/C02.py`.
It is a Blender vector-geometry cutout scene, not a 3D character/set library.
Run `48788275569` succeeded; artifact `16523623756` had API digest
`sha256:ac7aee05ec007b3329c795361fd9beda81091cf4158cdeb2b693d41d22b8f115`.
Root recovered that existing output rather than rerendering it, judged its
visual mismatch, and chose actual 3D geometry for the new production attempt.
Do not label that old technical success as visual approval of this project.
