# Original bridge world — preview integration

`world.py` builds an authored 1080 × 1920 illustration world using the existing
Canvas geometry API. Coordinates are screen pixels, with Y increasing down.
All city, water, bridge, lamp, cable, fracture and weather details are geometric.
No bitmap from the reference video or concept art is embedded.

```python
from original_preview.world import build_world
anchors = build_world(canvas, scene_id)
```

The parent scene module owns the hero, follower, tools and typography. World
does not draw text. The returned pose hints are useful starting positions, not
a substitute for the actor rig's joint and contact checks.

## Story order and contact coordinates

Scene identifiers remain stable even though the hologram is now the opening.

| Preview order | Frame at 30 fps | Scene ID | Meaning | Primary physical contact |
| --- | ---: | ---: | --- | --- |
| 1 | 24 | 1 / B | Holographic shortcut breaks | Foot at (640, 1134) |
| 2 | 90 | 0 / A | Hero catches the broken steel edge | Hand at (600, 1145) |
| 3 | 840 | 2 / C | Hero attaches a real triangular brace | Hand/tool at (650, 1195) |
| 4 | 1170 | 3 / D | Hero helps the next traveler | Shared hands at (575, 1090) |

### A — hanging on the broken bridge

- Head hint: (640, 1250).
- Hip hint: (600, 1380).
- Feet hints: (570, 1510), (705, 1465).
- Hand contact: (600, 1145), at the broken front edge near (605, 1150).
- Hero scale hint: 1.05.

The body hangs below the deck. The structural pieces behind the actor end
before the hip, leaving a clean silhouette against the city/water.

### B — the false shortcut breaks

- Head hint: (610, 850).
- Hip hint: (600, 1000).
- Feet hints: (640, 1134), (528, 1068).
- Load-bearing foot contact: (640, 1134), inside the translucent pink surface.
- Optional label anchor: (657, 769).
- Hero scale hint: 0.98.

The pink surface is thin and translucent, with a grid, cracks and separate
shards. Its shape and material should remain distinct from the riveted steel
used in the final two scenes.

### C — physical construction during the storm

- Head hint: (470, 1040).
- Hip hint: (470, 1160).
- Feet hints: (420, 1280), (550, 1280).
- Repair contact: (650, 1195).
- Tool/material base: (290, 1355).
- Hero scale hint: 0.96.

The repair is a readable triangle, with a warm diagonal member and visible
bolts. Small sparks leave the contact point visible. Actor hands or a tool
should meet the bolt at (650, 1195).

### D — completed bridge and shared progress

- Hero head hint: (690, 900).
- Hero hip hint: (702, 1055).
- Hero feet hints: (690, 1170), (750, 1148).
- Shared hand contact: (575, 1090).
- Hero scale hint: 0.97.
- Follower head hint: (420, 1080).
- Follower hip hint: (420, 1198).
- Follower feet hints: (395, 1288), (448, 1266).

Both characters stand on the same continuous sloping deck. The warm light and
complete cable visually resolve the storm and discontinuity in earlier scenes.

## Shared composition

The safe headline zone returned by the API is `(80, 180, 950, 510)`. The
destination landing anchor is `(970, 780)`. Typography in the center or upper
center should preserve the tall left pylon and the small upper-right beacon.
The horizon hint is `1270`; the city begins above it and its flooded bases
blend into water below.

| Layer range | Content |
| --- | --- |
| 0–26 | Sky gradients, atmosphere, dawn sun, cloud fields, distant lightning |
| 56–139 | Three city strata and haze |
| 150–158 | Water gradients, broken reflections and rain ripples |
| 185–245 | Destination glow, pylons, landing and caged navigation beacon |
| 287–293 | Rear suspension cables and hangers |
| 335–548 | Decks, triangulated steel, hologram or repair details |
| 750–900 | Reserved for parent-owned actors and props |
| 1000 | Sparse foreground rain |

## Material and color decisions

- Indigo/teal atmosphere: night sky starts near `#071725`, storm near
  `#071A2B`; distance grows lighter and less contrasty.
- Physical steel: dark outlines, `#365D6A` beam faces and fine `#8CB5BB`
  edges, bolted joints, shallow facets, sparse worn paint.
- Real progress: amber `#E7B770` bolts and warm lamps. Repair and spare plates
  have `#587782` steel faces, dark inset thickness and worn `#CBA05C` paint
  patches, with three slotted fasteners per plate.
- False shortcut: translucent `#B12D76`, bright pink edges, visible cracks.
- Dawn: warmer sky, pale amber sun, gently warmer steel and water reflections.

Float colors and narrow gradient steps reduce large visible bands. Analytic
glow fields are intended to be evaluated by Blender's production adapter.
The deterministic random seeds are fixed so previews reproduce across local
and CI runs.

## Verification boundary

`world.py` compiles. Local PIL diagnostics in `analysis/bridge_world/` were
reviewed for layout and contact locations. They contain debug markers that
are not part of the world function. Geometry counts before the final plate
material polish were 1,156 / 1,153 / 1,223 / 1,193 for scene IDs 0 / 1 / 2 / 3
respectively. The final plate polish replaces two plain quadrilaterals with
steel-face details while preserving their outlines and every actor anchor.

These diagnostics are not the final Blender preview or a full animation test.
The production adapter's glow and transparency should be checked in the four
real rendered frames, along with actor contacts. The world currently defines
four authored keyframe states; time interpolation, motion, parallax and camera
behavior belong to the later animation implementation.

The separate concept-art bitmap provides a direction for palette and detail.
This actual renderer uses clean outlined 2.5D geometry and does not promise
the concept image's painterly texture, volumetric detail or photoreal shading.
