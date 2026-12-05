# APPLE — A–Z production plan / round 1
## Editorial goal
How far can you cut an apple in half? English, 9:16, target 50–55s pending TTS, 1080x1920 30fps final. Use author kit; no new repo. Start with an illustrative 8cm apple diameter. 
## Asset and provenance
Use Poly Haven Food Apple 01 by Oliver Harries, https://polyhaven.com/a/food_apple_01, CC0. Official API https://api.polyhaven.com/files/food_apple_01, glTF 2K and referenced textures, verified hashes where supplied. Reuse author table, knife, texture maps and lighting. Clip the downloaded geometry into two halves; cut interior is a new illustrative model, not part of scan. Never replace hero exterior with procedural geometry. Fail closed on absent scan.
## Scientific evidence
Apple parenchyma cell walls contain cellulose, hemicellulose and pectin: https://pubmed.ncbi.nlm.nih.gov/26733465/ and https://pubmed.ncbi.nlm.nih.gov/31952582/. Malic acid contributes to apple tartness; PubChem CID 525, formula C4H6O5: https://pubchem.ncbi.nlm.nih.gov/compound/525. Use real molecular coordinates from PubChem; stereochemistry not asserted (generic malic acid). Carbon-12 six protons and six neutrons; proton two up and one down valence quarks plus gluons; schematic. NIST CODATA Planck length 1.616255e-35m. Ceil(log2(.08/1.616255e-35))=112. Mathematical diameter, not literal cuts at atomic scale or a proven minimum.
## Look
Lavender center #E5DDF0 to muted violet #A79DC8; original lighting/grade/camera, except background palette. Preserve scanned surface color, normal and roughness. Localized wax-like highlight (clearcoat .24, roughness .30), no plastic appearance. Muted board and knife, no clutter. Hero apple fills central frame, knife absent initially. Interior ivory, moist, subtle grain and core/seed pockets.
## 12 shots (estimated, TTS controls exact time)
0 0–3s: whole apple, macro push with moving glint.
1 3–7s: knife cuts through midline; reveal halves and moist flesh.
2 7–11s: macro flesh, irregular parenchyma cells and cell walls.
3 11–15s: zoom through cell wall network; distinguish pectin/cellulose from dissolved contents.
4 15–19s: a molecule of malic acid in cell sap, actual PubChem graph.
5 19–23s: 4 carbon, 6 hydrogen, 5 oxygen; rotate and focus.
6 23–27s: carbon electron cloud around nucleus.
7 27–31s: carbon-12 6+6 nucleons.
8 31–35s: proton quarks and schematic gluons.
9 35–39s: mathematical halving, no physical tool.
10 39–44s: 112 halvings from 8cm, shrinking geometric outline.
11 44–51s: Planck length and uncertainty, readable conclusion.
## Pipeline
apple-v1/PRODUCTION_PLAN.md, REVIEW_ROUND_2.md, story.json, fetch_assets.py, prepare.py; .github/workflows/apple-v1.yml. Isolated production kit SHA verified, reuse existing croissant scan clipper and coffee molecule/particle logic, change only palette. CI fetch and validate source; static syntax and math; original voice, stills, diagnostic cut frames, sheet, pencheck, bench. Artifacts carry model provenance, timeline, source, QA. Visual gate before preview, preview gate before final. No local rendering.
## Release
Title: How Far Can You Cut an Apple? #Apple #Science #3DAnimation #Shorts. Exact duration/benchmark after CI. 