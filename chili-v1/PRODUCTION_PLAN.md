# CHILI — production plan A–Z (round 1)
## A. Goal and editorial
How far can you divide a chili pepper? English 9:16, target 50–55 seconds, original camera/voice/caption engine, final 1080×1920/30 fps. One 12 cm illustrative pepper, cut open once to reveal anatomy, then follow diminishing length mathematically. Hook: red chili with localized sheen, no knife until action. 
## B. Source and asset inventory
Reuse verified repository ZIP kit: table, board/knife construction from croissant workflow, original reflection rig and camera. Earlier conversation identified chili_props.js in separate zackd-skill ZIP, but that ZIP cannot currently be reopened; do not assert its exact API. Use already published external single-pepper GLB: https://mint.gg/free-3d-models/red-chili-pepper (CC0, 19,930 tris, 1 material, 3 embedded textures, generated asset not photogrammetry). Direct published source https://cdn.mint.gg/owned-artifacts/d4e8d42a826dce293d6db23885aa0b869f71e2f5de07911e77a4347066951076 ; validate GLB magic and SHA256 on CI. Keep exterior texture and normal map. Do not make replacement pepper from primitives. Schematic cross-section, seeds and placenta are new visual elements, not scanned anatomy.
## C. Science
Capsaicin CID 1548943, C18H27NO3 (https://pubchem.ncbi.nlm.nih.gov/compound/1548943), actual 3D coordinates and bonds via PubChem PUG REST; validate 49 atoms. Capsaicinoids mainly produced in placental tissue, not seeds themselves (https://pmc.ncbi.nlm.nih.gov/articles/PMC13190488/). Carbon-12 nucleus six protons and six neutrons; proton valence content two up, one down; gluons and electron cloud schematic. Planck length 1.616255e-35 m (NIST CODATA); 0.12 m starting length gives ceil(log2(.12/1.616255e-35)) = 113. No claim of physical cutting down to quarks or minimum length. 
## D. Visual and look
Soft mint center #D3E7D5 to sage #79A895, contrasting red skin. Use original lighting, warm key, environment reflections; preserve normal maps, moderate clearcoat .25–.35, nonmetallic skin, stem less glossy where texture permits. Board muted wood, one knife, no additional clutter. Cut reveals hollow cavity, pale wall, placenta, cream seeds; avoid solid cap. 
## E. Shot plan (seconds approximate; voice timeline authoritative)
0 (0–3) Whole chili, three-quarter push-in, moving specular highlight.
1 (3–7) Knife descends across midpoint, split halves move apart; camera elevated.
2 (7–11) Macro cross-section: hollow chamber, pale wall and seeds; orbit.
3 (11–15) Focus placental tissue; bright inner detail.
4 (15–19) Capsaicin molecule enters, actual coordinates; transition.
5 (19–23) Element colors, C18H27NO3; orbit.
6 (23–27) Carbon electron cloud.
7 (27–31) Carbon-12 nucleus, 6+6 nucleons.
8 (31–35) Proton, 2 up + 1 down valence quarks and schematic gluons.
9 (35–39) Mathematical shrink, no physical division.
10 (39–45) 113 halvings from 12 cm, abstract diameter/length boxes.
11 (45–51) Planck length, not proven smallest size; hold caption.
## F. Files and workflow
chili-v1/PRODUCTION_PLAN.md, REVIEW_ROUND_2.md, story.json, fetch_assets.py, pepper.js, prepare.py; .github/workflows/chili-v1.yml. Use original verified bundle and isolated production directory, independent branch concurrency. Pull asset and molecule only from documented sources. Use original render CLI, TTS, checks and benchmark; upload stills and source hashes. No local rendering.
## G. QA and release
Round 2 before code. Validate source, formula, math, schema, imports, deterministic cuts, wall orientation, no off-screen objects. First render all stills and 4 cut phases; inspect actual artifact; preview/final only after visual quality accepted. Title: How Far Can You Cut a Chili Pepper? #Science #Chili #3DAnimation #Shorts.