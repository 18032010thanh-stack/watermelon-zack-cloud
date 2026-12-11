# Rock and rust texture assets — V7

Six original 1024 × 1024 JPEG texture maps acquired from the official Poly Haven CDN. No map bytes have been modified.

## License and authors

- **Mossy Rock**, Rob Tuytel — <https://polyhaven.com/a/mossy_rock> — published physical width 3 m.
- **Rusty Metal 04**, Amal Kumar — <https://polyhaven.com/a/rusty_metal_04> — published physical width 2 m.
- Actual asset maps are released under **CC0 1.0 Universal**: <https://polyhaven.com/license> and <https://creativecommons.org/publicdomain/zero/1.0/>.
- This credit applies to the downloaded asset maps; it does not license or include Poly Haven example preview renders or website content.

## Files and integrity

| File | Channel | Bytes | SHA-256 |
|---|---|---:|---|
| `mossy_rock_diff_1k.jpg` | Diffuse | 1124438 | `4dbf37f1b0465c9c8914213163923be159716f5b97fb6946437b6c5e143ef540` |
| `mossy_rock_nor_gl_1k.jpg` | nor_gl | 995727 | `232cdd6a9fdfd01bb8bb1f8f604c53dbca79fa0d3d7995edf85c9945757aa8df` |
| `mossy_rock_rough_1k.jpg` | Rough | 780918 | `0a18bdeb08444b730170b0477f13940ce6cd4d82d06137df661f96d1e2a6a66e` |
| `rusty_metal_04_diff_1k.jpg` | Diffuse | 938338 | `37c6757c5b6b2229f61423c7e5013f970e4dafb48070d35f53ed6d08958ed288` |
| `rusty_metal_04_nor_gl_1k.jpg` | nor_gl | 896980 | `9c432bee334e65e73ff0b20676dd3f0efbed3f91d261a13dc03b9c8c1a4f4eec` |
| `rusty_metal_04_rough_1k.jpg` | Rough | 686008 | `02c2fe5dfd5f4f7a692659261b8c99e103f33fb1a4c363c3e763542fae32d4fe` |

Total: **5,422,409 bytes (5.171 MiB)**, below the 20 MB budget.

Each download matches the official API size and MD5, decodes as JPEG, and is 1024 × 1024. Full original URLs, SHA-256 and receipt metadata are in `ROCK_RUST_V7_ASSETS.json`.

## Placement notes

- Use diffuse as sRGB and roughness/normal maps as Non-Color. Normal maps use the OpenGL convention and need valid UV/tangent orientation.
- Avoid dense tiling that turns the pattern into small grain. The source has distinct broad rock/moss and steel/rust patches.
- Mossy Rock was chosen for moss patches and cracks; Rusty Metal 04 for separate gray steel and rust patches. Rusty Metal Sheet was inspected but not included because its rust was too sparse/fine.
- The selected textures are an approximation. Source rock geometry, moss placement and orange/gray metal balance still require the scene adapter and native visual review.
- This acquisition does not change a scene, build geometry or render locally.
