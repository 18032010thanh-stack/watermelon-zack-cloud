# Opening breakfast acquired components

The milk carton comes from [Grab3D](https://grab3d.com/models/food/milk-carton/),
CC0-1.0. The unchanged download, publisher manifest, license and SHA-256 are
preserved in this folder. The derivative retains the actual carton, gable,
seal, cap and water-drop meshes. It changes proportions and material colors;
the extra tumbler and cow pictogram are omitted. Grab3D's origin statement says
the source was built with Blender scripts, with no generative-AI geometry or
textures. Its coding assistant use is disclosed by the original manifest.

The breakfast food comes from **Breakfast**, by **Jarlan Perez**, under
[CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/), from
https://poly.pizza/m/2N4SPXmrqmm. Its unchanged source is the existing
`../breakfast_jarlanperez.glb`. The derivative retains one plate, one egg with
yolk, two bacon strips, butter, and a toast component whose perimeter has been
reshaped circular as a pancake. The acquired components are resized and moved
onto one plate; no primitive food mesh is substituted. This is a changed work
and does not imply endorsement by its creator.

Exact source-video assets remain unidentified. These are documented acquired
mesh adaptations, not a claim of exact model identity. No source-video pixels
or generated image textures are used.

Rebuild with:

```bash
blender --background --python r01_newspaper/production/prepare_breakfast_assets_v8.py
```
