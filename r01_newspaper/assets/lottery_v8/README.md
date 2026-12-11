# Lottery scene mesh provenance

All four downloaded Grab3D source assets are included unchanged with their
original CC0-1.0 license and publisher manifest. SHA-256 values and source URLs
are recorded in `PROVENANCE.json`. No reference-video pixels, video audio,
image-generation output, or generated-image texture was used in these assets.

| Scene element | Actual acquired source | Adaptation |
| --- | --- | --- |
| Green ball machine | Grab3D Gumball Machine | Original stand, casing, cap, glass and all 77 ball meshes retained. Casing surfaces reshaped from round to rectangular proportions; original balls uniformly scaled and arranged; materials recolored. |
| Crossed chains | Grab3D Metal Chain | All 14 original interlocking link meshes retained, centered and uniformly scaled. Two copies are crossed in the scene. |
| Wooden prohibition sign | Grab3D Western Signpost | Original wood post and one original arrow board retained. The existing board vertices are squared and the board is copied into three planks. Vietnamese typography is a separate scene text object. |
| Background fire escape | Grab3D Fire Escape | Original stair treads, platform and railing meshes retained. Pieces are repositioned to fit the observed facade; unused ground support posts are omitted. |
| Long yellow padlock | Existing `../padlock_quaternius.glb` | Previously acquired Quaternius CC0 padlock retained, stretched vertically and recolored yellow. |
| Bench and flowers | Frozen author model inventory | Existing converted Roblox models `14874085291` and `1353190583`, respectively. |

Grab3D's manifests disclose that the source assets were made with procedural
Blender scripts whose author used an AI coding assistant. Their manifests state
that no generative AI model produced geometry or textures. These are acquired
third-party models, not newly generated substitute prop meshes in this project.

The original video project and exact lottery model are unavailable. These
derivatives are a documented reconstruction and must not be described as the
exact reference assets. The red/yellow brick facade and luminous windows are
the project-authorized architectural reconstruction exception.

To deterministically regenerate the three derivative GLBs from the preserved
source downloads, run:

```bash
blender --background --python r01_newspaper/production/prepare_lottery_assets_v8.py
```

The scene module is `r01_newspaper/scene/lottery_repair_v8.py`. It imports the
derivatives without changing their stud-space anchors. Native camera geometry
was checked against measured reference landmarks before the first image gate;
lighting, material response and complete moving silhouettes require rendered
review and are not established by the geometry check alone.
