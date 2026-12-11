# R01 stage assets

Downloaded and verified on 2026-12-11. These files are real acquired meshes;
the scene adapter does not construct substitute chairs or light housings.

## Motorised Spotlight — iPoly3D

- Model: [Motorised Spotlight](https://poly.pizza/m/BLq0yBWHce)
- Creator: iPoly3D
- License: [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)
- Direct source GLB: <https://static.poly.pizza/3d6d2ede-ee86-4ae9-94f3-f0da76bb875b.glb>
- Local file: `stage_spotlight_ipoly3d.glb`
- Original download: 42,448 bytes; SHA-256 `dde4dfedfd0f296ed8e979dd7e759cce4f158ae3b42009661bb630c2c619cd0a`.
- Source page explicitly declares CC0 1.0. Attribution is included as provenance.
- Changes in R01: uniform scaling, placement and animation of the imported root.
  Original GLB bytes, geometry and materials are unchanged.

## Folding Chair — vinish.dev

- Model: [Folding Chair](https://vinish.dev/free-3d-models/chairs#folding-chair)
- Creator: [vinish.dev](https://vinish.dev/free-3d-models/)
- License: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
- Direct source GLB: <https://vinish-models.pages.dev/chairs/folding-chair.glb>
- Local file: `folding_chair_vinish.glb`
- Original download: 271,072 bytes; SHA-256 `397b0d70ad08a01ce09d72740f9fba59cc7ddb65a4c13c76c8090fd149774cbf`.
- Both the author page and the embedded GLB copyright/extras state CC BY 4.0.
- Changes in R01: scaled, positioned, recolored at the seat and back-panel
  material slots, and animated as an entire object. The acquired mesh topology
  and the original downloaded GLB bytes remain unchanged.

Required display credit for the final video / accompanying credits:

> “Folding Chair” by vinish.dev (https://vinish.dev/free-3d-models/), CC BY 4.0
> (https://creativecommons.org/licenses/by/4.0/). Scaled and recolored for R01.

## Geometry and orientation

Values below are measured from actual default Blender glTF imports, with Z up.

| Asset | Imported dimensions X × Y × Z | Mesh vertices / triangles | Orientation |
|---|---|---|---|
| Motorised Spotlight | 0.395953 × 0.395953 × 0.635242 | 989 / 1,070 | White lens faces −Y; lowest feet at Z = 0 |
| Folding Chair | 0.490000 × 0.507000 × 0.873750 | 6,288 / 11,344 | Chair front faces −Y; four feet at Z = 0 |

`scene/stage_assets_v7.py` uses the existing acquired-asset importer, normalizes
the floor anchor and applies uniform scale by the requested height. Each
instance has its own root so the flood animation can move or tip it without
moving the stage or other instances. No scene integration is performed by the
helper itself.

The chair has a square padded seat and a curved back panel. The source film's
chairs have a rounder grey seat silhouette; that remaining shape difference is
recorded, rather than claiming an exact model match. The spotlight's motor base
is rounder than the source fixture, but its lens, cylinder and yoke identify the
same type of stage light.
