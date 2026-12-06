# B2 — 3D-only production direction, source-checked
Status: scope proposal, NOT production-approved. Preserve 60s/1800f target. Supersedes the proposed 2D-insert direction for planning only; do not infer official voice or adaptation approval from a continuation message.

## Verified source
GitHub runtime run 47613298456, artifact 15971484061, downloaded and opened. Inner ZACK_BLENDER_OPTIMIZED_V1.0-rc1.zip SHA256 a4d19eb3c84326e248d1d2cbbcac8feee635d2f30e4c423b3c4108d855730eb9 matches frozen runtime. Inspected exact engine/zack-3d-short/scripts/kitchen_shots.py, SHA256 d1ee8c2b16e6b83a030de2b57d825917415599facf84017b13d88ba122086818. No source changed.
- Lines 20,266–274: fixed original duration 31.5s, 15 source shot branches, normalized progress u and local elapsed ts.
- Lines 80–106,295–325: timed blink, seated laugh, head turn and hand targeting.
- Lines 338–354,398–405: coupled knife/right hand motion, abs(sin(pi*ts*1.3)), period 0.76923s. No onion geometry separation in this branch.
- Lines 376–382,406–423: gas and flood expression/tear progression; separate board-plume and face-approach paths. Gas lifecycle 1/0.35=2.857s. Flood hides half the puff set; source uses reduced radius for visibility. Not continuous board-to-eye simulation.
- Lines 297–307,453–456: Kid relocates from sofa to standing position and Mom changes orientation by shot; no intervening walk/turn. Twoshot remains 0.9 tears, not tear disappearance.
- Lines 276–280,426–459: existing set_cam function and camera targets/optics. Alternate cameras alone do not supply additional acting.

## Replace the four proposed 2D insert slots with 3D candidates
| Original slot | Existing geometry / source phase | Candidate camera information | Constraint |
|---|---|---|---|
| 6 (145f) | CUT, board/onion/knife | Separate board-level detail of preparation, focus on existing onion | No microscopic cells or actual slice separation shown |
| 11 (135f) | GAS→FLOOD, eye and cheek | Face profile then eye surface detail | No internal anatomy; do not portray imaginary nerve signal |
| 14 (120f) | FLOOD, Mom tear/face | Wider face expression distinguishing irritation from sadness | No fabricated new facial action; avoid repeated macro view |
| 16 (94f) | TWOSHOT / existing kitchen | Contextual closing angle before original 2.1s payoff | No prolonged stationary wide shot; no implication tears vanish |

All 494 replacement frames remain unverified, as do previous six U slots (780f). They are not newly available footage. Preserve 526 exact native-frame candidates and separate their review from new coverage.

## Hard feasibility result
Replacing editorial inserts with camera-only coverage would still leave 1274f/42.467s of unverified material. The existing target allocates 616f/20.533s to board/preparation/plume (shots 4–8); running the existing CUT cycle for that whole interval would cause about 26.7 repeated chopping cycles, not 20.5s of distinct story information. The source provides only 2.7s CUT, 1.5s GAS, 4.367s FLOOD and 2.1s TWOSHOT baked durations. Prior extended HEAR and TWOSHOT pilots already failed pacing. Do not implement the above slots as long loops, static holds or duplicate camera coverage.

## Production decision
B2 still BLOCKED for 60s under strict reuse-only policy; 3D-only direction retained, no 2D inserts or new generic benchmarks. For a genuine 60s episode, require either a broader source-supported premise/action library with enough distinct beats or permission for targeted new action/visual adaptation. Keep frozen source unchanged; adaptation, if approved, must use clean pre-bake working copy, preserve coupled motion and phase continuity, use source set_cam and approved real voice alignment, with QA inside the story preview rather than separate generic experiments. Existing 17.533s native diagnostic remains evidence only. No official voice, RC1.4 freeze, or production render initiated.


## Step 12 — bounded source feasibility and next production strategy
Opened the runtime nested in the supplied 01_ZACK_SOURCE_RUNTIME_POLICY.zip. Exact kitchen director SHA256 matched d1ee8c2b16e6b83a030de2b57d825917415599facf84017b13d88ba122086818. An isolated 645f candidate using CUT 13s, GAS 4s and FLOOD 4.5s, five camera ranges, existing set_cam, density multiplier 85 and emission 1.25 passed Python AST/compile and preserved the original motion expressions. Candidate source SHA256 2fc06d0cf009f99671d90fbfc71a635bcc29c2ab041b2bfa985be1f5a8164704. **Reject for full-duration production planning:** 13s CUT alone implies 16.9 repetitions of the original chop cycle; adding all 645f as distinct coverage is not justified and would repeat already used physical phases. No bake, no render, zero additional verified footage. Original ZIP unchanged. Do not run a large workflow for this candidate.

The frozen runtime includes exactly two original Doc example MP4s, independently probed: doc_walk_3s.mp4 3.000s, doc_room_sit_720_v2.mp4 7.900s, both 720x1280/30fps. Different rig and narrative, not transferable or approved for this episode. Even the hypothetical sum of ALL 31.5s family timeline plus both Doc examples is only 42.4s, before rejecting incompatible shots. Do not count Doc footage toward the onion story.

### Minimal next production direction (proposal, not an approved scope change)
1. Keep the existing 526f native diagnostic as timing/technical evidence. Do not rerender it at final resolution while the story is unresolved.
2. Preserve 60s and 3D-only style. Replace redundant chopping/standing coverage with new informational beats only: existing onion exterior/cutting board/knife context; scientifically accurate cellular damage and irritant formation visualization; separate air-to-eye explanatory view; tear reflex visualization and emotional contrast. The latter explanatory views need targeted 3D visual adaptation or assets not demonstrated in the frozen runtime. No invented claim of existing cell, gland or nerve geometry.
3. Prefer a small set of purpose-built or licensed reusable educational assets over modifying character rigs, writing hand-contact animation, or extending chop cycles. Reuse original render/camera/lighting/post pipeline. First resolve an exact script and asset whitelist, then create only episode-specific visual additions and review them within the story preview. No generic asset or animation benchmark.
4. If strict source-only reuse is non-negotiable, choose a different premise and inventory with sufficient demonstrated coverage before starting the 60s render. A shorter diagnostic is not the accepted production output.
B2 scope remains unresolved; do not report 645f as available footage or RC1.4 frozen. No official voice or new Blender render initiated by this checkpoint.
