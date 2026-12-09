# Step 4 — Interior decisions (native-first)
Evidence: run 47665088999 artifact 15994755094 SHA256 b0cefb98920b31baa7344f3f1a8a60a859f71c0cf584ac1700004e00b3dfba4a, all 14 isolated renders reviewed. Previous 34 native representatives remain valid. Entire inventory (20,401 object hierarchy strings) queried for aliases sofa/couch/settee/loveseat/armchair/lounge/ottoman/recliner; bedroom/bedframe/mattress/pillow/bunk; desk/classroom; clock/timepiece; curtain/drape/blind; workbench; no matching names. This is a named-inventory gap, not proof that every unnamed mesh was visually identified. Existing Interior hierarchy has 163 direct named roots including duplicate assemblies and modules; do not count them as 163 complete furniture models. Both episode location files specify outdoor school and outdoor workshop; sofa/bed/curtains/desk/clock are reusable-room candidates, not mandatory for those episodes. No scene changes.
| ID | Native visual finding | Decision |
|---|---|---|
| MC-I-001 | wood upper bar shelf structure; incomplete cabinet alone | NATIVE_MODULE |
| MC-I-002 | sink and taps visible; not standalone lower cabinet | NATIVE_MODULE |
| MC-I-003 | low fridge white, handle visible; closed, 116 tris | NATIVE_STATIC_CANDIDATE |
| MC-I-004 | three drawers, wood, open top needs worktop | NATIVE_MODULE |
| MC-I-005 | single island panel | NATIVE_MODULE |
| MC-I-006 | complete round pedestal cafe table | NATIVE_STATIC_CANDIDATE |
| MC-I-007 | detailed stained glass table lamp | NATIVE_STATIC_CANDIDATE |
| MC-I-008 | bankers lamp | NATIVE_STATIC_CANDIDATE |
| MC-I-009 | plate, cutlery, placemat | NATIVE_STATIC_CANDIDATE |
| MC-I-010 | radio back shown; front not verified | NATIVE_STATIC_CANDIDATE |
| MC-I-011 | door, frame and handle; static only | NATIVE_STATIC_CANDIDATE |
| MC-I-012 | pendant lamp; emitter not verified | NATIVE_STATIC_CANDIDATE |
| MC-I-013 | counter slabs only, no support | NATIVE_MODULE |
| MC-I-014 | metal shelving, 70 tris; thin textured detail | NATIVE_STATIC_CANDIDATE |
Native materials and geometry are not automatically PASS. Role scale/contact/pivot, rights and in-scene cost remain HOLD.
## Missing-function shortlist
- Sofa: no named native match; old research SRC-I02 Poly Haven sofa_02 (not rendered previously; use source ID, not old rendered I02 which is a wrench). User requested sofa as example of reusable interior. Download only selected source and render isolated. CC0 source to verify; no import into town until QA.
- Bed: no named native match; existing author sets_school.py bedroom() recipe contains bed/mattress, desk/shelf and curtain. Reuse only if actual look/scale passes. No full bedroom import or extra search yet.
- Curtains: same existing recipe, test only if room/window shot needs it.
- School desk/chair: existing candidate 26 (13060448511, 2840 triangles), HOLD rights; classroom not required in current episodes.
- Wall clock: existing candidate 31 (116789605263815, 276 tris), HOLD rights and unreadable dark face; do not approve.
- Workshop storage: native metal shelf exists; no external replacement for that role. Only if specific mechanical tools needed, old CC0 I01 metal tool chest, I02 ratchet wrench, I03 tire pump (all HOLD scale/contact/function), SF19 workbench REWORK. Garage architecture remains Modern City.
- Other missing electrical/hero functions remain separate from interior and depend on adapted story. No exterior, building or foliage downloads.
G2 HOLD; no official approved model count. Native sources with identical function take precedence; old candidates only for actual gaps. Source rights still not cleared.

## Sofa result and frozen selection scope
Run 47665609946 / artifact 15994955313 / SHA256 980010896ce8c5039757265645119b75e57f0ae4cc841439e7efdf16d9f826a0 verified against downloaded ZIP. SRC-I02 sofa_02, Kirill Sannikov, https://polyhaven.com/a/sofa_02, CC0 verified at source and https://polyhaven.com/license. Exact source: https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/sofa_02/sofa_02_1k.gltf. Both 900x900 actual Blender views inspected. 2728 triangles; dimensions 1.807167 x 0.817751 x 0.709489 m. Complete upholstered sofa with wood support; side shows some minor shading/edge irregularity, not established as blocking at interior medium distance. Candidate selected for reusable living room; HOLD avatar unit conversion, seat height/contact, style in scene and performance. No replacement search now. Raw mesh not retained by workflow; retrieve same source/version when needed and hash before production. No actual interior placement. 
Selection scope locked at candidate level: use existing native dining chairs/table, kitchen and shelf modules, fridge, lamps, radio, dinnerware, piano, doors as needed; SRC-I02 for missing sofa only; bed/curtain from existing engine recipe when needed; desk 26 and clock 31 remain HOLD; old workshop tools only when required, not default. No new unrelated assets; no exterior substitutions. Final approved library remains HOLD due native rights, role and scale checks; optional unused rooms do not block outdoor preparation.
