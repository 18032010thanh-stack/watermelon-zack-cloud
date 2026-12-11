# Shredder — reference-driven Blender surface geometry

## Method and its limits

The supplied reference is a four-lane flat 2D animation. This pipeline converts
measured frames into coloured rectangular mesh regions, for a native-resolution
orthographic Blender reconstruction. Each region becomes real geometry with a
constant face colour; no input image/video texture is used in the final renderer.
The temporal cache preserves the observed source motion at its original 60fps.
The method is a **reference-driven 2.5D surface reconstruction / rotoscope**.

This is not an independently designed three-dimensional character rig, physics
simulation, or scene that can be freely viewed from a new camera. It does not
recover occluded geometry. Its animation is sampled geometry rather than reusable
skeletal motion. Geometry, header, lettering and colours remain source-derived;
retain the original creator attribution and do not describe them as original
artwork. The original reference/its audio should not be copied to a public
repository merely to simplify transport.

The reference may be used as a temporary computational sample cache on an
approved runner. Decode RGB pixels, bake actual surfaces, then render those
surfaces. The film is not used as a Blender movie texture or direct video copy.
Music can be muxed after verified rendered frames are assembled; audio is not
part of the geometry file.

## Production files

- `region_bake.cpp`: C++17 baker for the QMS2 constant-colour region format.
- `geometry_cache.py`: NumPy reader, software raster verification and measurements.
- `mesh_bake.cpp`: optional QMS1 adaptive interpolated-corner prototype, with the
  same coordinate convention. Production selects QMS2 with tolerance 1 after the gradient-band correction.

`rect_bake.cpp` is an obsolete quantized-colour experiment and is not needed.

Build on Linux:

```bash
g++ -O3 -std=c++17 region_bake.cpp -lz -o region_bake
```

The executable reads tightly packed RGB24 frames from standard input:

```bash
./region_bake 1080 1920 1 cache 0 2508 < decoded_frames.rgb
```

The arguments are width, height, maximum RGB approximation tolerance, output
directory, first frame identity, and optional frame count. Frame IDs are zero
based and output files are named `frame_000000.qmsz`. Pixel coordinates are also
zero based. Output directories are created. A truncated input frame and output
write failure return nonzero exit status. No frame is resized.

For video streaming, use an ffmpeg RGB24 rawvideo pipe to the executable. Use
exact source frame ranges, not timestamp guesses; record both source and render
frame IDs. QMS2 files for one shard can be written to temporary disk, rendered,
then deleted after the rendered artifact has been verified.

## QMS2 binary contract

Each `.qmsz` file is a standard zlib stream (compression level 6). Decompressed
bytes comprise:

1. A 16-byte little-endian header using Python `struct '<4sHHII'`: magic `QMS2`,
   width (`u16`), height (`u16`), rectangle count N (`u32`), tolerance (`u32`).
2. Four coordinate fields, each containing N little-endian unsigned 16-bit
   integers: `x[N]`, `y[N]`, `width[N]`, `height[N]`.
3. Three colour fields, each containing N unsigned 8-bit integers:
   `red[N]`, `green[N]`, `blue[N]`.

The exact decompressed length is `16 + 11*N` bytes. Rectangles partition the
entire image exactly once, with no gaps or overlaps. Coordinate origin is the
upper-left image edge. A rectangle covers `[x,x+w) × [y,y+h)`; its vertex
positions therefore lie on pixel boundaries. Reconstruct four vertices per
rectangle, triangulate consistently, and assign its one colour to all corners.

Example decoder:

```python
raw = zlib.decompress(path.read_bytes())
magic, width, height, count, tolerance = struct.unpack_from('<4sHHII', raw)
xywh = np.frombuffer(raw, '<u2', 4 * count, 16).reshape(4, count).T
rgb = np.frombuffer(raw, np.uint8, 3 * count, 16 + 8 * count).reshape(3, count).T
```

RGB values are encoded display/sRGB samples. To reproduce them, use Raw display
and an emission surface with numerical RGB values, or decode sRGB to linear and
use a verified sRGB output transform. Do not mix those two options. A shader
pipeline must be checked on actual Blender output before the full sequence.

Disable unwanted scene shadows, colour grading, lens distortion, depth of
field and motion blur. The source already contains its stylized shading and
motion traces; applying those effects again changes it. Align the orthographic
viewport exactly to the source frame. Render antialiasing must not blur the
adjacent surface colours. Native-resolution verification should detect any
pixel shifts, colour transforms, cracks, edge filtering, or missing surfaces.

QMS1 (prototype only) uses magic `QMS1`, tolerance multiplied by 1000 in the final
header field, the same four coordinate fields, then twelve N-byte fields:
TL.R, TL.G, TL.B, TR.R, TR.G, TR.B, BR.R, BR.G, BR.B, BL.R, BL.G, BL.B. Corners are
upper-left, upper-right, lower-right, lower-left and the diagonal is TL-to-BR.

## Measured native-resolution bake gate

These figures compare the software rasterization of QMS2 geometry against the
extracted reference PNG. They are **not yet Blender render or encoded-video
measurements**. All frames have been checked for exact one-time spatial coverage.

| Source frame | Time | Rectangles | Compressed bytes | Bake seconds | PSNR RGB | Luminance SSIM | Maximum channel error |
|---|---:|---:|---:|---:|---:|---:|---:|
| 240 | 4.0s | 137,198 | 593,166 | 0.51 | 41.8335dB | 0.9810 | 4/255 |
| 1500 | 25.0s | 79,739 | 357,605 | 0.20 | 41.3059dB | 0.9769 | 4/255 |
| 1800 | 30.0s | 115,188 | 501,824 | 0.31 | 41.8678dB | 0.9086 | 4/255 |

SSIM is computed on Rec.709 luminance with Gaussian sigma 1.5 and 11-pixel
neighbourhood, omitting the five-pixel border. The contrast structure of dark
regions makes this metric sensitive to small intensity changes.

**Visual finding:** tolerance 4 preserves all visible thin lines, limbs, title
letters, blade teeth and obstacles. It introduces visible rectangular terracing
in the smooth exit-door glow and very dark backgrounds, particularly frame1800.
Thus this gate is not pixel perfect, and successful cache baking is not visual
approval. Final quality should use a tighter tolerance or smooth-corner geometry
if that visible banding remains after Blender rendering. Parent renderer owns
that quality decision; do not silently claim the limitation is resolved.

The three tested cache sizes imply approximately 0.36–0.59MB per frame for those
specific poses, not a measured complete-film size. Running a 628-frame shard may
require roughly 225–373MB temporary mesh storage. Bake time excludes decode,
Blender mesh construction/rendering, and artifact transfer. Do not report these
estimates as observed whole-film performance.


## Corrected production gate: tolerance 1

After the actual Blender round-one output confirmed the same gradient banding,
the production setting was tightened to **tolerance 1** without resizing,
quantizing the input, or dropping any source frames. This uses the same QMS2
format and guarantees each native pixel differs by at most 1 in each 8-bit
channel before Blender rendering. The QMS2 header's final field is literal `1`
(not 1000); QMS1 alone uses the multiplied tolerance representation.

| Source frame | Rectangles | Compressed bytes | Bake seconds | PSNR RGB | Luminance SSIM | Maximum channel error |
|---|---:|---:|---:|---:|---:|---:|
| 240 | 241,045 | 932,165 | 0.286 | 50.9370dB | 0.99719 | 1/255 |
| 1500 | 147,406 | 593,933 | 0.170 | 50.9205dB | 0.99685 | 1/255 |
| 1800 | 220,049 | 846,026 | 0.180 | 50.9998dB | 0.98451 | 1/255 |

Exact spatial coverage again passed for all three software rasterizations.
Visual review of frame1800 shows the coarse rectangular glow terracing has been
removed to the native image's near-smooth appearance. Remaining differences are
bounded 1/255 sample-level shifts; Blender and final encoding must still receive
their own render and decode quality checks. These are measured software mesh
reconstructions, not claims about an as-yet unrendered final video.
