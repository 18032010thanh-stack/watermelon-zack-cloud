# F1855 pool asset derivatives — final V7

These are adapter transformations of the acquired assets. The original files
and author engine are unchanged. The source reference is used for comparison,
never as a texture or renderable scene content.

| Original asset | SHA-256 | Instance adaptation |
| --- | --- | --- |
| `wooden_tub_assetquest.glb` | `15415868077fc5aa89e43ac4859a3281436cf9443285ec821508705fc80dfff3` | Existing V5 rectilinear fitting retained; horizontal width fitted to the new float route. Original water mesh remains the surface. Clearer teal material; no new basin primitive. |
| `pool_ring_hatmyguy.glb` | `9af20e56423e7f78e7ffc450dbab67ddd26009b3b99b9794801f3fbf03daafba` | Existing torus component extraction retained from acquired CC0 flamingo float. Flatter tube, lime material with partial transmission; absolute XY and yaw drift across33frames. |
| `rubber_duck_creativetrio.glb` | `edc81066f6ecfdbad45f32311228a2e3e00780360ff406bf12c49ca778126440` | Copy mesh instance; compress original lower body into a narrow neck and reduce head. Original faces/UVs classify yellow body, upper bill, lower bill and eyes. No replacement primitive head or beak. |
| `town_house_quaternius.glb` | `98f546b93ac2c62234746b615fa74420dfc2327918086941a861a9121cf30c1e` | Three copies narrowed and original roof vertices compressed above the eave, with pastel walls and fitted window/roof materials. Original openings, facade details and full meshes retained. |

Author assets reused under the project's existing asset provenance:

- `avatars_classic/skye` glasses accessory13395037201, fitted to the duck head.
- Model2620742046 pine: repositioned left tree and small street trees. The right tree uses its original brown trunk component, selected by imported vertex colours; exactly60 original trunk triangles remain.
- Model5003870763 bush: real imported foliage placed on geographical hills and around the right trunk.
- Model115166383514065 picket fence: existing mesh rotated and recoloured brown.
- Model1353190583 flower bush and14355085874 hedge: existing mesh instances fitted along the lawn.

Implementation is confined to `scene/repair_exterior_sets.py::pool` and
`scene/pool_repair_v7.py`. The full-story factory delegates its pool branch to
the latter. All imported meshes that receive deformation/material changes are
copied on the instance; no importer mesh cache or source GLB is modified.

The final splash timing is unchanged: first visible intensity above0.02 at
zero-based local index24/source1879, with the source shot ending at1888
exclusive,62.933333s. The float drift is an absolute per-frame animation, so a
render shard may start at any of the33frames without previous-frame state.

Remaining differences require native image review: the acquired sunglasses
retain their aviator contour, building windows/facade details are inherited,
and the real acquired foliage is a stylized approximation of the reference.
Geometry checks establish containment and finite transforms, not visual quality
or user approval. No local render was made for this V7 repair.

## Correction after native head 9bbc854

The actual GitHub frames1/16/33 exposed two placement errors. The right trunk
was a broad brown column with its canopy above the image, and the first frame
cropped the duck's beak and glasses completely. The pool-only adapter now:

- Scales the extracted original trunk in X and Y by0.32 and moves its root from
  `(-7.5,-16,0)` to `(-8.2,-16,0)`. Original trunk triangles and height remain.
- Lowers the five acquired Bush foliage instances into the upper-right frame,
  spreads their placement inward and flattens their vertical scale by0.68.
- Moves the complete float route by+0.60 worldX (left in this camera), from
  X`-3.45` to`-1.95`, retaining the same33-frame drift, bob and yaw.

Camera, hero poses, splash timing, basin, duck deformation, glasses, houses,
and all shared exterior helpers remain as in the 9bbc render. The private bake
is expected to be byte-identical because these are scene-adapter placements.
Only geometry/projection checks run locally; replacement images run on GitHub.
