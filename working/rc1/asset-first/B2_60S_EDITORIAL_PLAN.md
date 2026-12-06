# B2 — 60-second editorial proposal (not a locked render plan)

Status: DRAFT; feasibility unresolved. Target 1800f/30fps, 1080x1920. No official voice, new Blender assets/actions, or additional diagnostic render authorized. Existing gates remain.

## English narration
Why is she crying? A boy is watching TV when he hears his mother in the kitchen. She has tears in her eyes, but she isn't sad. The answer is right there on the cutting board. When a knife damages an onion's cells, chemicals inside the onion react. That reaction produces an irritant that can escape into the air. You don't even need to touch the onion. It can reach your eyes. The vapor itself is invisible. The colored trail is only an illustration. When the irritant reaches the sensitive surface of the eye, your nervous system triggers a reflex. Your tear glands release more tears to help wash the irritant away. The tears are not a sign of sadness. They're a response to something you cannot even see. Your body is protecting your eyes. A natural defense.

## Shot budget
N = native source candidate, still conditional pending playback; U = unverified additional distinct source coverage; E = proposed editorial insert using existing source images and typography, not yet authorized.
| Shot | Target output frames | Seconds | Class | Visual plan | Narration cue |
|---:|---|---:|---|---|---|
| 1 | 1–45 | 1.50 | N | FLOOD f732–776 | Why is she crying? |
| 2 | 46–172 | 4.23 | N | COUCH f1–50; LAUGH/HEAR f85–161 | A boy is watching TV when he hears his mother in the kitchen. |
| 3 | 173–251 | 2.63 | N | MOMBACK/OHNO f162–240 | She has tears in her eyes, but she isn't sad. |
| 4 | 252–371 | 4.00 | U | Board and intact onion; distinct existing board framing; no hand lift. | The answer is right there on the cutting board. |
| 5 | 372–452 | 2.70 | N | CUT f520–600 | When a knife damages an onion's cells, |
| 6 | 453–597 | 4.83 | E | Existing onion close-up and editorial text cue; no cell cross-section or slicing simulation. | chemicals inside the onion react. |
| 7 | 598–747 | 5.00 | U | Board plume, original CUT particle path; preserve native motion formulas. | That reaction produces an irritant that can escape into the air. |
| 8 | 748–867 | 4.00 | U | Existing kitchen context, distinct wide view with source effect; no fabricated trajectory. | You don't even need to touch the onion. |
| 9 | 868–912 | 1.50 | N | GAS f601–645 | It can reach your eyes. |
| 10 | 913–1032 | 4.00 | U | Source face/profile with Illustration label; distinguish emission and arrival. | The vapor itself is invisible. The colored trail is only an illustration. |
| 11 | 1033–1167 | 4.50 | E | Eye surface close-up and editorial cue; no anatomy cutaway. | When the irritant reaches the sensitive surface of the eye, |
| 12 | 1168–1253 | 2.87 | N | FLOOD f646–731 | your nervous system triggers a reflex. |
| 13 | 1254–1388 | 4.50 | U | Source tear detail; preserve actual progression, check focus and gas. | Your tear glands release more tears to help wash the irritant away. |
| 14 | 1389–1508 | 4.00 | E | Existing face detail with editorial labels; no claim tears disappear. | The tears are not a sign of sadness. |
| 15 | 1509–1643 | 4.50 | U | Distinct Mom/Kid contextual framing, no invented walk or grip. | They're a response to something you cannot even see. |
| 16 | 1644–1737 | 3.13 | E | Editorial recap with existing shot detail and text, not prolonged stand. | Your body is protecting your eyes. |
| 17 | 1738–1800 | 2.10 | N | TWOSHOT f777–839 | A natural defense. |

Totals: N=526f (17.533s), U=780f (26s), E=494f (16.467s); 1800 target frames. The additional 1274f are NOT footage or validated duration. Existing narration/fact-check basis: B2_ONION_INVISIBLE_IRRITANT_DRAFT.md. Slots provisional; actual approved voice alignment may redistribute them. Do not force narration into slots.

## Decision and constraints
- Concurrent native diagnostic run 47688698868 (commit 7b4aa57) queued at writing: 376 missing native frames, 98 reused exact source stills, 52 corrected seam frames. No duplicate render.
- Lift rejected. No sliced onion, cell interior, gland/nerve mesh, new grip or invented walking. Gas is illustrative, not continuous physical trajectory. Tears remain in TWOSHOT.
- U must convey genuinely new visual information via existing geometry and source-defined functions/cameras, not repeat a source interval, arbitrary loop, slow motion or long hold. If not realizable, fail rather than pad.
- E changes presentation mix from purely 3D to explanatory editorial inserts; not approved under source-only policy. No implementation until approved. If excluded, still need genuinely sufficient source-supported coverage for 60s. This is a feasibility proposal, not proof of quality.
- Original 60s target unchanged, diagnostic 17.533s is not the accepted deliverable. RC1.4 not frozen. Mandatory script approval, native motion review, official voice and preview gates remain. Stop generic library benchmarks.


## Final feasibility checkpoint after native diagnostic
Run 47688698868 completed 30/30 jobs; artifact 16004779777. See A4_RENDER_CONTRACT.md native diagnostic review (commit 978d2d4). Native-frame coverage confirmed at 526 output frames, not a 60s production approval. Remove the stale queued status above from operational interpretation.
- N: 526f / 17.533s; conditional source candidates only. Native timing evidence complete; actual playback approval and contact/eye clarity remain open.
- U: 780f / 26s; six shots (4,7,8,10,13,15) are unverified proposals, not approved animation. Existing 3D-only approach cannot count these frames without distinct source-supported content.
- E: 494f / 16.467s; four shots (6,11,14,16) require explicit authorization for explanatory editorial inserts. Without these, the total proposed 3D coverage is only 1306f/43.533s, including unverified U. No padding permitted.
Decision: B2 status BLOCKED_SCOPE_AND_APPROVAL. The 60s target remains fixed. Stop all diagnostic-only workflows for this story. Do not invent 1274 missing frames or turn the 17.533s test into the deliverable. Recommend permitting the four bounded editorial inserts while retaining the author's 3D assets and animation for all other shots. This is not a guarantee that the remaining 26s is realizable. Alternative if user requires purely 3D: authorize additional distinct source-derived action/camera adaptation, or choose a different premise with enough validated source coverage; neither is approved by this checkpoint. No official voice, production render, or RC1.4 freeze until scope/script gates are satisfied. No source ZIP changes.
