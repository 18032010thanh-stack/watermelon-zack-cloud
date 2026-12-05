# COFFEE — A–Z production plan / round 1
## Goal
50–55 s (estimate until TTS), English, 9:16, 1080×1920/30 fps final. Hook: How small can a drop of coffee get? Use original verified kit; new coffee project branch, not a new repository. No human, no knife, no fluid simulation claim. Keep optical/lens/grade/caption settings except explicitly authorized background palette.
## Sources / asset selection
- Reopened original zack-d-films-style.zip: kit/props.js exports makeMug, makePlate, makeTable, contactShadow; kit/tex/glaze_col.jpg and glaze_nrm.jpg, oak maps, studio reflection environment in engine.js. These are available in verified repo ZIPs.
- Reopened zackd-skill.zip: zackd/engine/src/core/coffee_props.js and demo/coffee/src/core/coffee_props.js contain richer ceramic/crema/steam. Not in the verified repo kit; prefer existing makeMug rather than reimplement whole asset or switch engines. Improve original mug material only, with actual kit maps. Use new procedural visual effects for liquid drop/steam, not a replacement mug.
- External chemistry coordinates: PubChem CID 2519 caffeine, https://pubchem.ncbi.nlm.nih.gov/compound/2519 ; PUG REST record with 3D atom IDs, elements, bonds. Cache file + validate formula C8H10N4O2; no invented molecular graph.
- Reference Planck length NIST CODATA https://physics.nist.gov/cuu/Constants/index.html ; 1.616255e-35 m.
## Visual look
Cream center #E4D2BE, warm taupe edge #A78972; cloud tone warm, fog and reflection dome adapted coherently; don't change key intensity, focal length, shutter or captions. Mug glazed ivory, original ceramic surface normal, moderate clearcoat, dark coffee reflective wet surface, visible thin meniscus. Keep highlights localized, avoid plastic sheen. Saucer, one dark wood tabletop, no clutter.
## Shot-by-shot (estimated times; exact TTS timeline authoritative)
| # | seconds | narration / meaning | action, subject, camera |
|---|---|---|---|
|0|0–3|How small can a drop of coffee get?|Mug fills central frame; orbit reveals glossy coffee.|
|1|3–7|Lift a tiny two millimeter drop...|Droplet rises from surface using schematic isolation, subtle steam and liquid ripple; push in.|
|2|7–11|Imagine halving its diameter...|Enlarged droplet divides into two illustrative spheres at half diameter; remaining liquid not accounted for; clearly label conceptual isolation, not volume-conserving split.|
|3|11–15|Coffee is mostly water...|Transition into mixture of water molecules, dark caffeine model among them.|
|4|15–19|One dissolved substance is caffeine...|Focus on exact caffeine molecular graph.|
|5|19–23|Eight carbon, ten hydrogen, four nitrogen, two oxygen...|Orbit molecule with conventional element colors, clear bonds.|
|6|23–27|Zoom into one carbon atom...|Electron probability cloud and central nucleus, schematic.|
|7|27–31|Carbon twelve has six protons and six neutrons...|12 distinguishable nucleons, rotate.|
|8|31–35|A proton contains quarks and gluons...|Two up and one down valence quarks, stylized gluon field.|
|9|35–39|No physical tool could keep dividing it...|Switch to geometric illustration, avoid implying particles have known size.|
|10|39–45|After 107 halvings from 2 mm...|Show shrinking mathematical ruler/cubes and 107 count through captions.|
|11|45–51|Below Planck length, not a proven minimum size...|Resolve abstract scale, hold for readability.|
## Audio and post
Original en-US-AndrewNeural; short captions, no unnecessary new sound library; use available original SFX only if meaningful. Original voice.py supplies timeline; preview can be lower-res, final uses original settings. No local render.
## Implementation
coffee-v1/PRODUCTION_PLAN.md, story.json, film.js, prepare.py, fetch_molecule.py; .github/workflows/coffee-v1.yml. Reuse micro code from bread-v3 where scientifically applicable; no duplicated engine. Modify only transient production engine palette, verify source SHA first. Workflow modes stills/preview/final; independent concurrency group. Stills + QA + bench artifact before preview. Upload diagnostics even on failure.
## QA / exit
Round 2 challenge assumptions and revise before implementation. After code, static imports/syntax/schema/formula math check; render lookdev, inspect at least mug opening, surface/droplet, mixture, molecule and particle stations; no approval claim without image. Preview must pass original checks and sync; final after actual visual pass. Record runtime and source evidence.