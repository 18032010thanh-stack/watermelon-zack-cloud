# Newsroom rocking chair: V7 restoration and V6 history

The newsroom uses **Rocking Chair** by **CreativeTrio**, published under
**CC0-1.0** through Poly Pizza: <https://poly.pizza/m/Gnst85J3vK>.
The acquisition and original license record are in
`INTERIOR_REPAIR_ASSET_CREDITS.md`.

Original file: `rocking_chair_creativetrio.glb`.

Original SHA-256:
`8f1c9c5e9072644aab9f12c35709d381d3d7fcbaec4b8a6df19d585d7f859703`.

## Current V7

The original GLB and original rail/post geometry are retained. Every newsroom shot calls the adapter with `drop=0`. The editor pose is adjusted to the original arm rails; the sipping shot imports a separate real saucer and keeps it on the rail while only the cup is lifted. No replacement rail or furniture primitive is added.

Geometry ray checks at world X=-1.5 found original rail top Z=3.4086 at Y=0.6, Z=3.4665 at Y=1.0, and Z=3.5264 at Y=1.4. The saucer is placed on that sloping support. The resulting images and moving hand/cup contact must still be reviewed in the native V7 render.

The editor root Z=0.92 remains consistent across newsroom cuts, keeping the rotated thighs at the seat surface.

## Historical V6 derivative, superseded in V7

The following records the earlier repair for audit history; its one-stud lowering is no longer applied.

The original GLB was not edited. After importing and fitting the original to a
3.5-wide, 4.7-deep, 4.977-high footprint, the scene adapter
`full_interior_sets.newsroom_rocker_low_arms` copies the imported mesh data and
changes only four existing connected components. It reconnects coincident
positions for component identification across the original UV splits; it does
not weld or replace the rendered mesh.

| Existing component | Vertex records | Operation in scene world coordinates |
|---|---:|---|
| Left arm rail | 54 | Translate Z down by 1.0 |
| Right arm rail | 54 | Translate Z down by 1.0 |
| Left front post | 20 | Shorten Z by 1.0 at the top, scaling linearly from its fixed lower end |
| Right front post | 20 | Shorten Z by 1.0 at the top, scaling linearly from its fixed lower end |

The four components contain 148 vertex records; 142 change position, while the
six vertex records at the two posts' fixed lower ends retain their position.

At the newsroom placement `(-3, -0.35, 0.123)`, yaw 180 degrees:

| Measurement | Original | Derivative |
|---|---:|---:|
| Arm rail minimum Z | 3.0573 | 2.0573 |
| Arm rail maximum Z | 3.5605 | 2.5605 |
| Front post lower Z | 0.6525 | 0.6525 |
| Front post upper Z | 3.4306 | 2.4306 |
| Chair footprint width | 3.5 | 3.5 |
| Chair footprint depth | 4.7 | 4.7 |
| Chair height | 4.977 | 4.977 |

The seat, back, back posts, rockers, other supports, materials, UV coordinates,
mesh topology, location and yaw are retained. No replacement furniture or
primitive parts are added. The adapter checks that exactly two rails and two
front posts were identified. A root-instance marker prevents applying the
deformation twice to the same imported chair.

Every newsroom shot in V6 used this same derivative. The rail change is not tied to
one camera or acting action. It lowers the existing armrests beneath the R6
character's cup-holding arm and preserves the chair's width between cuts.
Separately, `full_story.make_newsroom` places the seated editor at root Z 0.92
instead of 0.2. The former root placed the rotated R6 thighs inside the seat;
the corrected placement brings their underside to the seat's upper surface.
This placement is applied to the editor consistently across newsroom cuts and
does not change other characters or the shared `seated` helper.

This remains an adaptation of an acquired asset; it does not recover the exact
chair or architecture from the source film. Image review, animation contact
checks and native rendering are recorded separately in the R01 audit reports.
