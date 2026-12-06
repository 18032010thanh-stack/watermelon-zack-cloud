# B2 — minimal 3D adaptation: Why onions make us cry
DRAFT FOR APPROVAL; no new assets, official voice, or render executed. This proposal preserves 60s / 1800f / 30fps and source character acting while adding distinct scientific visual information instead of repeated actions. It is a scope expansion relative to strict source-only reuse.

## Narrator draft (1 words, unmeasured)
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
