# BUILD WHAT HOLDS - original bridge short

This isolated project develops a new 42-second illustrated short for the user.
It replaces the Discipline staircase story with a flooded city, a false
holographic shortcut, the repair of a real steel bridge, and a final helping
hand. All scene imagery is authored in code; no source-video pixels or audio
are included in these previews.

## Current delivery: four stills for visual approval

Narrative order: scene 1 (planned F24), scene 0 (F90), scene 2 (F840), scene 3
(F1170). These are static authored poses. The 1,260-frame animation, its camera
transitions, and its sound track have not been authored or rendered here.

The user explicitly requires preview approval before full video rendering.
`preview_request.json` therefore permits exactly four PNG images at native
1080 x 1920, 32 samples, Blender 5.0.1/Cycles, seed 20261211, and no full-range
or video job. Technical receipts never imply artistic approval.

The workflow uses the existing, verified `ops/render-control-v10` core and
pinned runtime. It runs only on the `bridge-original-preview-20261211` branch
for changes to this project, its workflow, or the V10 runtime. No full render
can be selected through the current request schema or CLI.

## Modules

- `world.py`: original flooded-city layers, steel decks, cables, beacon,
  hologram, rain, and the three bridge states.
- `scene.py`: original character styling, four contact poses and shot framing.
- `canvas.py`: deterministic illustrated geometry command buffer.
- `renderer.py`: orthographic layered geometry in Blender/Cycles. The visual
  approach is 2.5D illustration, not a physically simulated 3D city.
- `render.py`: one static scene per invocation, PNG plus manifest.
- `ci_contract.py`, `ci_plan.py`, `ci_run.py`: bounded request validation,
  GitHub execution identity, rendering, decoding and evidence.

Local `--debug-raster` output is an authoring diagnostic only. It is not a
production preview and is never accepted by CI as a Cycles result.

## Run a single production still

```sh
blender --background --python-exit-code 1 --python bridge-original-preview/render.py -- --scene 2 --output output/scene-02 --samples 32 --seed 20261211
```

Full-video production is a later stage after the user reviews the actual
rendered images. Reusing an image-generation concept as rendered evidence is
not part of this project.
