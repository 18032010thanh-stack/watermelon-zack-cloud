# Torch and padlock assets — R01 final V7

Both assets are by **Quaternius**, released in the named source packs under **CC0-1.0**. The original pack pages were checked directly and their official preview images actually opened. Downloaded GLB bytes are unchanged.

The source websites were used to verify authorship, appearance and license. Poly Pizza’s GLB UI could not complete because the browser URL policy rejected its download protocol; the official Drive download returned a quota page. The assets were instead acquired from the declared public Quaternius mirror `trebeljahr/quaternius-showcase`, through two immutable GitHub blobs. No blocked browser action or Drive quota workaround was used.

The mirror’s MIT license covers its website code, **not these models**. Its `LICENSES.md` explicitly lists Survival Pack and Ultimate RPG Pack as CC0 and points to the same primary sources verified here.

## Wooden Torch

- Original author/source: Quaternius, <https://quaternius.com/packs/survival.html>.
- Catalogue confirmation: <https://poly.pizza/m/pNsfJzhXiD>.
- File: `torch_wooden_quaternius.glb` —27,932bytes,448triangles,1mesh,3materials,no textures or animations.
- SHA-256: `70e30cc0576c263a2107ab7f2528dea98ed06e45761fb1a0e931efdd745ad281`.
- Mirror path: `public/glb/survival_pack/WoodenTorch.glb`; Git blob `e027a81584cc3cbc38900c688e235e1e7984ed04`.
- Blender import stands along+Z. `full_sets.asset(...,1.85)` gives dimensions0.314384×0.287977×1.85 and Z0…1.85. The original cloth occupies Z1.287751…1.85.
- Suitable to replace the existing shaft/head primitives while retaining the project fire effect near Z2.12. The file is the unlit torch; no flame geometry is fabricated.

## Padlock

- Original author/source: Quaternius, <https://quaternius.com/packs/ultimaterpg.html>.
- Catalogue confirmation: <https://poly.pizza/m/2ZSHgKVr3F>.
- File: `padlock_quaternius.glb` —33,852bytes,584triangles,1mesh,2materials,no textures or animations.
- SHA-256: `06dc72d51e8d1dc637ffdd5eac5ee626624bba6ab1dfcfb0b1f6a5f08af0fccf`.
- Mirror path: `public/glb/rpg_items_pack/Padlock.glb`; Git blob `442fb46b0b755a4dbe793861d684153b935950a0`.
- Blender import: shackle rises+Z; broad side is in the XZ plane, thickness alongY. Target height1.0 gives dimensions0.635285×0.321832×1.0.
- Original grey body occupies Z0…0.636694. A local Z offset of−0.325 places it around the existing centered prop anchor; the shackle then ends at Z0.675.

## Acquisition and validation

- Mirror tree: `e47a86cdc6a7c57ea8c8e515602953da2e24c50e`.
- License manifest: <https://github.com/trebeljahr/quaternius-showcase/blob/main/LICENSES.md>, immutable blob `bed8b3f67c7446e4d48aaa0d24ea19943c23065b`.
- CC0 deed: <https://creativecommons.org/publicdomain/zero/1.0/>.
- File magic, byte count, Git blob SHA-1 and SHA-256 verified. Actual mesh imported with Blender4.3.2 for geometry only; all measured coordinates finite. No local render, image generation, primitive reconstruction, scene edit or bake edit was performed.
- Full download receipts, source HTML, official thumbnails and orientation/bounds report are retained in `audit_20261211/final_v7/assets/torch_padlock`.
- Adapter placement and the final flame/material appearance still need native scene review after integration.
