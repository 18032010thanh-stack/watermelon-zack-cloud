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
