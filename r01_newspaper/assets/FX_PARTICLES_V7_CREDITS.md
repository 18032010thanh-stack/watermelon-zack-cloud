# R01 festival particle images

The six PNG files in `fx_particles_v7` are unmodified original images by Kenney
Vleugels, downloaded from the official Kenney asset pages on 2026-12-11.

| Images | Official source | License |
| --- | --- | --- |
| flame_05.png, flame_06.png | https://kenney.nl/assets/particle-pack | CC0 1.0 |
| blackSmoke00.png, blackSmoke03.png, whitePuff00.png, whitePuff03.png | https://kenney.nl/assets/smoke-particles | CC0 1.0 |

Original license text is retained in `KENNEY_PARTICLE_LICENSE.txt` and
`KENNEY_SMOKE_LICENSE.txt`. The manifest records the archive hashes, original
image hashes, image dimensions, and derived support geometry. The full original
archives and acquisition evidence are kept in the R01 production audit.

Scene adaptation: the flame masks are colored orange in Blender. The cloud
images retain their original colors. Convex support meshes enclose every
nonzero alpha pixel; their UVs sample the original PNG bytes. Flame tips bend
slightly from deterministic bake time while the existing scene controls their
size and extinction. Fire and steam do not cast dark shadows; smoke does.

These are bitmap particles, not a volumetric smoke simulation. Native rendered
appearance and runtime require the GitHub review gate. No AI-generated imagery
or replacement renderer is involved.
