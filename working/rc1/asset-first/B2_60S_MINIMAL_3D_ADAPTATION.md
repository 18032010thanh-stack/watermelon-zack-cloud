# B2 — minimal 3D adaptation: Why onions make us cry
DRAFT FOR APPROVAL; no new assets, official voice, or render executed. This proposal preserves 60s / 1800f / 30fps and source character acting while adding distinct scientific visual information instead of repeated actions. It is a scope expansion relative to strict source-only reuse.

## Narrator draft (153 words, unmeasured)
Why can an onion make someone cry without touching their eyes? This boy hears his mother in the kitchen. She isn't sad. The answer is on the cutting board. As the knife damages the onion's tissue, the tiny compartments inside its cells break open. Substances that were previously separated can now react with each other. Two enzymes help turn a sulfur-containing compound into a volatile irritant. That irritant escapes from the damaged tissue into the surrounding air. You don't need to rub your eyes or even touch the onion. It can reach you through the air. When it irritates the sensitive surface of the eye, sensory nerves detect the irritation. A reflex signals the tear glands to release more fluid. The extra tears help dilute and wash away the irritant. That's why her eyes start watering, even though there's nothing to be upset about. It's a protective reflex. Not sadness. A natural defense.

## Editorial plan
| Shot | Target frames | Class | Visual | Narration cue |
|---|---|---|---|---|
| 1 | 1–45 | existing | FLOOD f732–776 | Why can an onion make someone cry without touching their eyes? |
| 2 | 46–172 | existing | COUCH/LAUGH/HEAR f1–50,85–161 | This boy hears his mother in the kitchen. |
| 3 | 173–251 | existing | MOMBACK/OHNO f162–240 | She isn't sad. The answer is on the cutting board. |
| 4 | 252–332 | existing | CUT f520–600 | As the knife damages the onion's tissue, |
| 5 | 333–450 | new | Onion macro cross section; static geometry and moving source camera | the tiny compartments inside its cells break open. |
| 6 | 451–600 | new | Cellular diagram in 3D: distinct enzyme/substrate markers come together | Substances that were previously separated can now react with each other. |
| 7 | 601–750 | new | Same cell set, transition to product markers; clearly schematic | Two enzymes help turn a sulfur-containing compound into a volatile irritant. |
| 8 | 751–900 | new | Existing onion model/board; reuse illustrative particle appearance on a dedicated macro camera | That irritant escapes from the damaged tissue into the surrounding air. |
| 9 | 901–1050 | new | Simplified spatial view of source and eye, with illustrative particles, no real fluid simulation | You don't need to rub your eyes or even touch the onion. |
| 10 | 1051–1095 | existing | GAS f601–645 | It can reach you through the air. |
| 11 | 1096–1260 | new | Eye cross section / corneal surface model; particles approach surface, nerve highlight schematic | When it irritates the sensitive surface of the eye, sensory nerves detect the irritation. |
| 12 | 1261–1410 | new | Same eye asset, separate nerve/gland pathway diagram; highlight in sequence | A reflex signals the tear glands to release more fluid. |
| 13 | 1411–1545 | new | Same eye asset, surface tear film illustration; simplified displacement of irritant markers | The extra tears help dilute and wash away the irritant. |
| 14 | 1546–1631 | existing | FLOOD f646–731 | That's why her eyes start watering, |
| 15 | 1632–1737 | new | Eye surface / face comparison, no repeated native interval, camera reveals tear film | even though there's nothing to be upset about. It's a protective reflex. |
| 16 | 1738–1800 | existing | TWOSHOT f777–839 | Not sadness. A natural defense. |

526 existing candidate frames and 1274 proposed adaptation frames. Neither class is approved for final production. Narration slots are editorial placeholders; align measured approved voice and permit cues to cross cuts, never force per-shot voice speed.

## Minimal asset whitelist (proposed; no claim these exist in source)
A: onion tissue/cell macro cross section, one reusable schematic mesh set; simple geometry with distinct compartments, no new character rig or blade contact. B: simplified eye surface, sensory pathway and tear gland model, one reusable explanatory anatomical set. C: reuse existing particle style as schematic marker appearance; transformations/material highlights and existing camera functions, not new character animation or physical simulation. Verify any external asset license and anatomy before use; no downloads or purchases authorized by this proposal. Existing onion, board, knife, Mom/Kid, room, facial reactions and source post pipeline remain. No 2D insert shots; labels may clarify schematic visualizations. No new walk, grip, onion-lift repair, or repeated chopping.

Scientific references (external, not evidence of source assets): Library of Congress https://www.loc.gov/everyday-mysteries/browse-all-questions/item/why-does-chopping-an-onion-make-you-cry/ ; ACS https://pubs.acs.org/doi/10.1021/jf202446q ; RSC https://edu.rsc.org/download?ac=14640 . Cutting damages tissue; enzymatic reactions form a volatile lachrymatory factor; eye irritation triggers reflex tearing. Schematic depiction, not actual visible vapor or scale-accurate molecular dynamics.

## Production gate
Existing native diagnostic run 47688698868 is retained, no rerender. B2_60S_3D_ONLY_PLAN.md Step 12 rejected 645f repetitive extension. This new plan requires approval of the two proposed 3D explanatory asset sets and script before B3 official voice or asset implementation. If strict source-only policy is maintained, this plan is blocked; no further generic benchmarks. Existing native motion and contact quality gates remain open. Review added visuals within actual story preview, no separate benchmark loop. RC1.4 not frozen. No source changes.


## B2 script revision and B3/B4 readiness — supersedes narration cues above
The preceding 16-shot visual plan is retained. Earlier cue-per-shot approach overloaded the 1.5s hook and underused later shots. Group narration across adjacent cuts instead. The prior header "1 words" was a counting error: original draft 153 words; revised draft 125 words. All cue times below are provisional allocations, not synthesized or measured voice.

| Output frame group | Slot seconds | Words | Nominal WPM | Revised English narrator |
|---|---:|---:|---:|---|
| 1–45 | 1.50 | 4 | 160 | Why is she crying? |
| 46–251 | 6.87 | 16 | 140 | This boy hears his mother in the kitchen. She isn't sad. The answer is an onion. |
| 252–450 | 6.63 | 13 | 118 | Cutting the onion damages its cells, allowing substances normally kept apart to mix. |
| 451–750 | 10.00 | 15 | 90 | Two enzymes help convert a sulfur-containing compound into a volatile irritant called a lachrymatory factor. |
| 751–1095 | 11.50 | 24 | 125 | It escapes from the damaged tissue into the air. You don't need to touch the onion. The irritant can travel right to your eyes. |
| 1096–1260 | 5.50 | 11 | 120 | Sensitive nerves on the surface of your eyes detect the irritation. |
| 1261–1545 | 9.50 | 18 | 114 | A reflex then signals your tear glands to produce extra fluid, helping dilute and wash the irritant away. |
| 1546–1800 | 8.50 | 24 | 169 | So these tears aren't caused by sadness. They are part of your body's automatic defense, protecting your eyes from something you cannot even see. |

Continuous narrator draft:
Why is she crying? This boy hears his mother in the kitchen. She isn't sad. The answer is an onion. Cutting the onion damages its cells, allowing substances normally kept apart to mix. Two enzymes help convert a sulfur-containing compound into a volatile irritant called a lachrymatory factor. It escapes from the damaged tissue into the air. You don't need to touch the onion. The irritant can travel right to your eyes. Sensitive nerves on the surface of your eyes detect the irritation. A reflex then signals your tear glands to produce extra fluid, helping dilute and wash the irritant away. So these tears aren't caused by sadness. They are part of your body's automatic defense, protecting your eyes from something you cannot even see.

Fact review: successive alliinase and lachrymatory-factor synthase reactions produce the volatile lachrymatory factor, (Z)-propanethial S-oxide (https://pubmed.ncbi.nlm.nih.gov/27048847/ ; https://pubmed.ncbi.nlm.nih.gov/28708375/). Reflex tearing follows stimulation of ocular sensory nerves and helps flush irritants (https://www.ncbi.nlm.nih.gov/books/NBK572136/ ; https://pmc.ncbi.nlm.nih.gov/articles/PMC3652637/). Do not depict enzymes themselves as airborne, a direct single nerve from cornea to gland, or tears as stored drops released by the brain. Use schematic labels; not scale-accurate molecule or fluid dynamics.

### B3 readiness (not official voice)
One English narration track, no actor dialogue or new lip-sync. Target approximately 60s, 30fps, exact word alignment after real approved recording. No per-cue TTS speed changes. Let narration span cuts; adapt shot boundaries to measured duration. The first cue has 4 words/1.5s and should start promptly. No official voice provider or voice ID selected or assumed. Final audio normalization is a post step, not a reason to rerender Blender. No API call or audio creation in this step.

### B4 readiness (two reusable asset sets, still proposed)
| Asset set | Proposed objects and motion | Reuse and review |
|---|---|---|
| A: onion tissue | Cross-section, cell walls, separated compartment markers, enzyme/substrate/product markers, local exit direction | Static base mesh; reveal/visibility and simple marker transforms. No simulated tissue fracture or knife contact. Shots 5–8 use one set and existing onion/board as appropriate. |
| B: ocular reflex | Eye exterior/cornea, upper-outer lacrimal gland, tear film, simplified pathway through central relay, schematic irritant markers | Same set for shots 9,11–13,15; use camera reveal, color/highlight and marker motion. Do not imply a direct cornea-to-gland nerve or exact molecular structure. |
Use author camera/light/material/post conventions wherever relevant; existing source animation remains untouched. Asset models and schematic highlights are scope additions and have not been approved or built. No additional rig, physics solver or animation system. Review within actual story preview, not independent benchmark renders. If assets are externally sourced, license and geometry suitability must be checked before import.

### Gate
B2 revised draft ready for explicit scope/script decision; B3/B4 preparation complete, execution blocked. Preserve 60s, 526 existing native candidate frames and 1274 proposed new visual frames. No new render, official voice, asset creation, or RC1.4 freeze. If scope approved, execute B3–B4 together where dependencies permit; review the first actual 20s production preview before full render. If strict reuse-only remains mandatory, stop this premise rather than repeating diagnostics.


## B4 candidate asset checkpoint — run 47694334482
A concurrent branch commit 1f37bdb introduced the educational candidate builder; run SUCCESS, artifact 16006213799. Downloaded ZIP independently: SHA256 2500aab55cda42a6ac2abae70200b5e11cb76c1dbd52202ea552727f54acc2a0 matches, CRC clean; educational_assets.blend SHA256 5e172d0f81758a93e9fb73ae33c64956cb3076faf91e91ea989388eb24a4921e matches manifest. EDU_Onion_Tissue has 42 objects; EDU_PubChem_441491 has 23 objects (11 atoms and 10 bonds per manifest, with multiple bond representations). Both rendered stills at 360x640 inspected via sheet.jpg. Source color management retained; macro stages use separate lighting. No character-rig modification in workflow. 
- Tissue: readable six-compartment schematic, but regular rectilinear box appearance and vacuoles dominate; nucleus/compartment distinctions not clearly legible, edges of tissue at frame borders. Conditional schematic candidate only. Prefer minimal geometry refinements and camera fit during integrated shot build; do not claim histological realism.
- Molecule: framing FAIL: right sulfur/oxygen end outside portrait frame; fit all evaluated mesh bounds using projected camera coordinates and margin, preserve source atom positions/bond orders. PubChem CID 441491; workflow explicitly makes no stereoisomer-specific claim. Label generic illustrative model unless stereochemistry separately verified. No new molecular dynamics.
- Ocular reflex asset not present in this artifact. No actual animation or official voice evidenced. Existing two stills are not the requested two complete educational asset families; this is only partial B4 progress. No isolated re-render launched; apply framing correction in eventual integrated preview if scope approved. Source frozen, B2 approval gate still open; concurrent candidate build is not evidence of user approval.


## B4 asset V2 review — run 47694787574
Concurrent commit 15cf909 completed successfully. Artifact 16006381956 downloaded, archive SHA256 7ed0c03627eac5b70a201a5c373c22dc5f78bdb6ce01ce1d20ef8f9bb6106a5e matched, CRC clean; inner blend SHA256 b5628075c4b083a726fda5f6f589ebb678eb411fdf414783635b6bc2f990c923 matched manifest. Reviewed all three 360x640 stills in sheet.jpg. Total 78 objects: 42 tissue, 23 molecule, 13 eye. All three projected bounding ranges approximately 0.10–0.90 horizontal, within portrait frame. Molecule clipping corrected; atoms/bonds retained. Tissue nuclei visible but box-like compartments remain stylized and should be labelled schematic. Eye exterior and gland visible, but no cornea section, nerve relay, tear duct or animated tear film; blue spheres are illustrative markers, not validated tear dynamics. Do not portray gland as a detached floating object in explanatory shot without contextual framing and labelling. No enzyme-reaction or ocular-reflex motion evidenced. Static framing PASS for three candidate views only, not scientific, animation or episode approval. Do not start another standalone still benchmark. Use this asset package for integrated shot construction only after the scope/script gate; B3 official voice remains uncreated. No further render initiated by this review.


## Integrated first 20s diagnostic — run 47695311221
9/9 jobs success; artifact 16006609234, downloaded ZIP CRC clean and SHA256 c50a1c556b52d881f05ecd262ec769c0fd6a996d3060284168542abdd08a02e0 independently matched. FFmpeg decode clean, independently decoded 600 video frames, 240x426, 30fps, 20s video/audio. 332 reused source frames (55.33%), 268 new macro frames. Contact sheet inspected at frames 1,46,96,128,173,221,252,333,451,541. Source character shots communicate broad emotional context; eye remains blurry and hand obscures blade contact. Macro tissue resembles a regular plastic compartment tray; particles and subsequent molecule cut do not clearly communicate transformation. All 599 decoded adjacent RGB differences median 0.992/255; within 268 macro frames (267 adjacent pairs), median 0.125/255 and 146 pairs <0.15/255, indicating low visual change by this metric, not proving frozen animation or playback. Full real-time viewing/listening not performed. Diagnostic audio measured -17.4 LUFS integrated, -1.2 dBTP, LRA 5.0 LU. Manifest eSpeak cue ends 1.263,6.279,13.403,17.671s; corresponding slot gaps 0.237,2.088,1.597,2.329s, total 6.251s including tail. Last cue shortened relative to B2 approved-pending draft; not actual approved voice alignment. This concurrent workflow is lower-resolution diagnostic (not required 540x960 production preview) and does not close B2/B3 approvals.
Decision: NOT ACCEPTED for production; no additional standalone asset benchmark. Prioritize one integrated revision: visibly distinct cell compartments with a localized damaged boundary and marker release/mixing, cut to product only after readable process; maintain illustrative labeling, avoid unverified exact chemistry geometry. Use source shot continuity, keep contact limitations explicit rather than imply slicing. Re-time to continuous measured approved narration before production. Preserve 332 reusable character frames unless a specific defect necessitates replacement. Do not render remaining 40s or freeze RC1.4 until scope, script, voice and actual preview acceptance. No new render initiated by this review.
