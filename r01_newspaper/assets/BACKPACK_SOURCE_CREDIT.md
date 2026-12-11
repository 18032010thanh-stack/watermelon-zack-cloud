# Backpack — acquired model for R01

- **Title:** Backpack
- **Creator:** J-Toastie
- **Source:** https://poly.pizza/m/uRRsiIZKHG
- **License:** Creative Commons Attribution3.0 Unported (CC BY3.0)
- **License text/deed:** https://creativecommons.org/licenses/by/3.0/
- **Downloaded file:** `backpack_jtoastie.glb`
- **Download URL:** https://static.poly.pizza/babbf624-fdea-49ed-9f35-1d2b721393bc.glb
- **Acquired:**2026-12-11
- **Bytes:**54,280
- **SHA256:** `99cb012fb69c54cd88d9c967d1cc994462201c21fd40dec80ae0ccc9c0384c51`

The public model page identifies J-Toastie and links directly to CC BY3.0. Its embedded model metadata specifies `Licence:"CC-BY 3.0"`. The license permits sharing and adaptation with attribution and a link to the license; adaptations must be identified. Keep this credit with the project and include the asset in the final credit manifest. Do not imply that the creator endorses R01.

The original downloaded GLB is stored unchanged. At acquisition, no production scene was changed. R01 integration is expected to fit and recolor the imported mesh yellow to match the supplied reference; record those adapter changes in the final manifest. Do not replace the acquired mesh with newly built primitive geometry.

Suggested final attribution after integration: **“Backpack” by J-Toastie, https://poly.pizza/m/uRRsiIZKHG, CC BY3.0, https://creativecommons.org/licenses/by/3.0/. R01 changes: material colors, orientation, scale and attachment to the existing character rig; original GLB retained.**

## Verified import and fit information

Imported successfully in Blender4.3.2 with the standard glTF importer. One mesh,1,414 vertices,746 triangle polygons; three materials: `Backpack`, `Brown2`, `Silver`. The GLB has no external image dependency. Actual imported views were rendered and opened from the front, strap side and side profile.

| Blender import measurement | Value |
|---|---|
|World bounds minimumXYZ |−0.354193,−0.680989,−0.022515 |
|World bounds maximumXYZ |0.571729,0.682905,1.438331 |
|DimensionsXYZ |0.925922,1.363894,1.460846 |
|Bounds centerXYZ |0.108768,0.000958,0.707908 |
|Up |+Z |
|Front pocket faces |−X |
|Shoulder straps face |+X |
|Actual width/depth axes |WidthY, depthX |

For the current R01 torso convention (character back toward−Y), a rotation of **+90° aroundZ** makes the bag's front pocket point−Y and its shoulder straps point+Y. Recenter before fitting; the source origin is not the exact center or bottom. After that rotation, the unscaled bounding dimensions are1.363894 wideX ×0.925922 deepY ×1.460846 highZ. Dimensions include the handle, side pockets and curved shoulder straps, so use the actual mesh for torso/arm support checks.

`Backpack` and `Brown2` are the fabric/leather surfaces; they may be recolored yellow. `Silver` is the buckle hardware. The source model has one front pocket and two side pockets; it is a closer schoolbag silhouette than the rolled camping packs inspected, but is not an exact copy of the source video's zipper details.

Acquisition and render evidence: `audit_20261211/final_v7/assets/BACKPACK_ACQUISITION.json`, `backpack_dimensions.json`, `front_minus_x.png`, `side_plus_x.png`, `front_minus_y.png`. The latter filenames record camera directions, not author naming. Native R01 integration/contact QA is still required after attachment.
