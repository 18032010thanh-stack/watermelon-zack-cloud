# LESSONS_PENDING — staging register (not production instructions)

Baseline: immutable WATERMELON_TO_QUARK_V2_RC1.zip, package run 47613480764, artifact 15972082662, source commit 04bdd0c38038b56e7c4a5b396f24bc9cb1a8df4a. Retain baseline and SHA256 manifest. Never overwrite it. Current working overlay: rc1-delta/; it is experimental and reversible via Git history, not a released Skill update.

## Change-control policy (user decision)
- Record material defects and proposed generalizable lessons here, not immediately in RC1, SKILL.md, or the original engine.
- Separate observation, root-cause hypothesis, evidence, proposed fix, actual test result, regression risk, rollback, and promotion status. A defect can be AI misuse, project implementation, asset, infrastructure, documentation, engine, or unresolved. Do not label an instruction missing without verifying it against the frozen skill and code.
- Apply necessary production fixes only in the working overlay; keep deltas minimal. Retain the baseline, commit IDs and before/after evidence. A failed hypothesis is rejected or reverted; preserve the record, not the bad change.
- Record recurring or consequential issues; combine duplicates. Do not add one-off incidental mistakes to the future Skill.
- Review in batches at completion of the watermelon video or at an explicit milestone when there is sufficient evidence; do not automatically promote by elapsed time alone. User approval is required before publishing RC2 as a replacement baseline.
- Promotion requires confirmed root cause, proof the proposed remedy solves it, evidence that relevant regression tests and visual quality checks pass, and proof the lesson is reusable or necessary for this project. Distinguish project-specific code from general rules. Build a NEW ZIP, never replace RC1 in place. Preserve both versions and independent SHA256 manifests; provide rollback instructions and change summary.
- No promotion from unreviewed stills, successful CI alone, speculation, or an unapproved video. No new validation infrastructure unless existing checks cannot cover a material risk.

## Pending observations
| ID | Observation / evidence | Classification / proposed action | State |
|---|---|---|---|
| P001 | V6 run 47611353297 generated 1602 frames; informational SwiftShader line matched shader regex and renderer exited 2 | Tooling false-positive documented; narrow classifier fix already included in frozen RC1. Verify runtime using RC1, do not re-edit baseline. | Runtime V7 diagnostic PASS (47613963052); final production not tested |
| P002 | V6 review: molecular diagram too small, HUD obscures details, sparse electron-field schematic | Project visual implementation or camera/HUD use, not established engine/skill defect. V7 overlay adjusts diagram, field, HUD and fill. Compare actual V6/V7 images and motion; revert any regressions. | Trial, unverified |
| P003 | V6 final quark-scale region visually empty | Design tradeoff: preserve scientific uncertainty; V7 uses a labeled probe reticle, not an invented particle. Check marker legibility and interpretation. Do not generalize as a mandatory rule. | Trial, unverified |
| P004 | Narration-to-ledger mapping incomplete | Known implementation task, not evidence of engine or documentation defect. Implement after wording approval; test milestone synchronization. | Open |

Current V7 run: 47613963052 complete. V8 working overlay is a targeted trial. No RC2 authorized. This register is separate from the build inputs and is not a trigger for rerender.

| P005 | V7 artifact 15972188450: 13 stills and 60 sampled consecutive frames (10 groups); count is too close to top, valence sphere visibly clipped at 42.60 s, end reticle weak. | Project-specific visual regression. V8 lowers count, uses intact schematic symbols instead of cut sphere, improves target marker and hides discarded region after final split. Compare targeted evidence; revert if misleading. | Trial; no RC1 changes |

Episode 02 run 47614750688 failed at JavaScript unary minus before exponentiation in new coffee geometry. AI coding mistake, not RC1 documentation defect. Corrected in c58dc481f5ab375562db9bdc203d6a6f5b748ac3. Existing node --check caught it; no new Skill rule proposed.

P006 — User visual preference: retain recognizable metallic knife through magnified atomic/quark region division; do not use a visible sheet as cutter. V9 working trial hides the sheet, keeps region bounds and ledger unchanged, uses same knife geometry/material, and labels symbolic division. Need review of actual atom/quark motion, cutter occlusion, and scientific interpretation before reuse or RC2 promotion. This is not evidence of a fault in RC1. Rollback working overlay to commit 3773a2a34acbca7ac98b0d99faf8100f918fbb19. RC1 stays frozen.

P007 — User-approved asset-first working policy: before procedurally modeling a realism-critical object, search for existing 3D scans, models, PBR textures and scientific data with commercial/derivative-use rights. Compare appearance, total acquisition/import/repair cost, topology, scale, UV/materials and compatibility with animation and clipping. Prefer a licensed asset when verified better; retain original asset, attribution, license, URL, checksum and reversible project overlay. Do not treat a free-download label as a license. Do not buy assets without authorization. Avoid NC/ND licenses for monetized modified video. Search may run alongside procedural fallback; an inaccessible model must not block unrelated production. For cutting, a surface scan alone cannot establish the internal cross-section: derive or model interior separately, label scientific schematics. Validate parent/child mesh and cut surfaces before replacing a working procedural asset. Rule applies to ongoing project work; no RC1 edit or RC2 promotion yet.
