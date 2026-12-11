# Discipline staircase production

User authorized implementation and video production on 2026-12-11 after reviewing the specification. Target: 1107 picture frames, 1080x1920, 30 fps, 36.9 seconds. Reference SHA256: 60daf1dc799d2a551fc5537a9dcc15e79a811c395009470425843bf305fa5605.

## Implementation

Blender 5.0.1 CPU renders authored illustrated meshes: projected staircase polygons, rigged flat figures, separated prop parts, deterministic effects, and screen-space labels. The stair projection is encoded directly from source landmarks to keep the flat illustrative appearance. This is an implementation refinement of the hybrid plan, not a claim about the original author's tools. No reference image pixels are used in rendered scenes.

## Gates

1. Build and inspect stills at source frames 0,86,150,300,576,736,1021,1080.
2. Correct real visual failures. Inspect native-resolution crops.
3. Render movement probes: gait, pulling, fear/doubt and ending interaction; verify foot locks, attachment transitions, layering and trails.
4. Render the full 1107-frame sequence after visual inspection. Derive shard sizes from measured current-scene frame time and artifact size.
5. Fetch completed artifacts early, validate immutable identity/digest/CRC and exact frame coverage; retry only failed scope after diagnosing logs.
6. Encode picture and mux supplied reference audio in the private delivery workspace. Deliver the generated video, preview frames, source commit/run identity, and an honest visual QA report.

## Operational limits

Isolated branch discipline-stair-20261211 on 18032010thanh-stack/watermelon-zack-cloud. Main and existing project assets/workflows are not modified. V10 core is copied byte-for-byte at ops/render-control-v10 and verified. Do not run its legacy EP02 setup or post notifications to old issue threads. Action dependencies are full-SHA pinned. No paid GPU is assumed.

## Current status

Implementation and visual gates in progress. No final approval or fidelity score is implied by successful code execution. Remaining differences must be reported and corrected where feasible before delivery.
