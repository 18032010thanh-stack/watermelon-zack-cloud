# Candy — A–Z production plan, round 1
## Goal
How far can you cut a jelly bean? English 9:16, target 45–55 s pending TTS, final 1080×1920 30fps. Single red or blue bean, 19 mm length. No new repo. Original camera, voice, captions and lighting. No literal division at subatomic scale.
## Verified asset
Reopened actual /mnt/data/zackd-skill.zip: zackd/engine/src/core/candy_props.js (also demo/sugar/src/core/candy_props.js). candyBag() creates beanGeo = SphereGeometry(1,20,14), scales (.0095,.006,.006), 34 instanced beans with palette #E8202A,#FFC400,#2DBE5A,#1F7BFF,#FF7A0F,#9B3BFF,#FF4FA8,#FFFFFF and MeshPhysicalMaterial roughness .18, clearcoat 1, clearcoatRoughness .05, sheen .3. Reuse that exact hero bean geometry and material setup in the verified Three.js kit, rather than copying the whole bag system or switching engine. This is author's procedural asset, not photogrammetry. Use existing original board, table and blade; new schematic cross-section. No claim of scan.
## Science
Typical sugar-containing jelly bean: sugar-rich shell and soft interior, recipe varies. Example sucrose C12H22O11, PubChem CID 5988 https://pubchem.ncbi.nlm.nih.gov/compound/5988. Validate 45 atoms with actual 3D coordinates and bonds. 19 mm / 2^110 is below 1.616255e-35 m; 109 remains above. Use original NIST CODATA value. Carbon-12 six protons and six neutrons; proton two up and one down valence quarks plus gluons. Illustrations, not scale photographs.
## Look
Dusty pink center #F2D5DF, rose edge #BD819D. Hero blue jelly bean for contrast, real glossy sugar-shell highlight using original clearcoat. Shell cut face thin blue ring, translucent off-white interior. Keep soft shadows; neutral small board. Other original-colored beans only at edges as context, not clutter.
## Shots (times estimated)
0 0–3s: shiny blue bean centered, moving highlight.
1 3–7s: knife crosses bean midpoint, two halves open.
2 7–11s: cross-section thin shell vs soft center.
3 11–15s: close-up sugar-rich coating, schematic sugar grains.
4 15–19s: sucrose molecule.
5 19–23s: orbit, formula 12 C, 22 H, 11 O.
6 23–27s: carbon electron cloud.
7 27–31s: nucleus.
8 31–35s: quarks and gluons.
9 35–39s: mathematical shrink rather than knife.
10 39–44s: 110 halvings of 19 mm.
11 44–51s: Planck length caveat.
## Implementation and QA
candy-v1/PRODUCTION_PLAN.md, REVIEW_ROUND_2.md, story.json, fetch_molecule.py, prepare.py; isolated GitHub workflow. Reuse actual original bean geometry/material constants and verified original kit. Slice ellipsoid at x=0, use two half meshes and schematic cut cap. Original camera subjects and stations. Check 12 lines, math, 45 atoms, palette replacements. Render opening and split diagnostics, molecular shots, original pencheck and bench. Inspect actual stills; preview/final gated. Title How Far Can You Cut a Jelly Bean? #Candy #Science #3DAnimation #Shorts.