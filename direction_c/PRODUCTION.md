# DIRECTION C — ELON MUSK: THE FOURTH ATTEMPT

**Status: specification only; no rendering launched.** Independent branch from the Done Is Better Than Perfect final commit. Keep A+B and the old final untouched.

## Creative direction
A new 60-second story about four Falcon 1 flights, 2006–2008. The tension is repeated failure, repair and perseverance by Musk and the SpaceX team; the fourth launch reaches orbit. No childhood, Tesla, PayPal, Falcon 9, Starship or Mars. Not an official SpaceX film or documentary footage. Dates and failure categories are historical; character poses and night industrial backdrop are stylized.

Reference inspected: DONE_BLENDER_QA_10_FRAME.jpg and done_exact/PRODUCTION.md, production.py, blender_adapter.py, dependent shredder/render/render_mesh.py at the pinned final commit. Reference's effective look is near-front planar composition: dark blue/purple sky, pale moon, dense distant low skyline, metallic lattice in fine lines, yellow safety stripes, small white stickmen, simple rocket with highly legible cylindrical shading, reflective black surface, white smoke and warm exhaust. The original QMS2 workflow reproduces existing frame colors, not arbitrary independent 3D scenes.

## Method C — code-defined planar geometry
- Author original vector primitives on a 1440×2560 logical canvas. Each semantic object has deterministic IDs and local transforms (translation, rotation, scale, 2D joints); camera maps world 2D coordinates to viewport via pan/zoom and optional small depth-dependent parallax. No perspective 3D camera, volume simulation, raytracing or 3D asset hunt.
- Primary backend: directly tessellate primitives into ordered Blender XY meshes with per-vertex display RGB; fixed orthographic camera, Workbench Flat / Raw / no shadow/cavity/specular. Use existing renderer's verified color attribute and receipt approach; isolate old collection names and frame counts.
- Soft shadow, plume, glow and fading reflection: analytic masks and ordered alpha/color interpolation over the original scene; if Workbench layer alpha is inadequate, precompose analytic canvas tile colors then encode to QMS2 geometry. The intermediate comes only from this project's code-defined shapes, never old frames or downloaded images. Blender remains the final frame renderer. Compare edge fidelity and performance with direct mesh path before choosing; do not claim exact pixel reconstruction of new scenes.
- Layer order: night gradient -> moon/haze -> parallax skyline -> far shore and pad -> attenuated mirrored primitives -> ground props -> tower/rocket/people -> smoke/exhaust/highlights -> vector HUD. For reflection, mirror about ground line in world coordinates, transform by the same camera, reduce contrast with vertical falloff, suppress sky/overlay reflection where inappropriate. Do not duplicate reflection in the UI.
- Shape language: subtle gradient across white slender Falcon 1 body, dark interstage/bands, small engine end, separate upper-stage silhouette; same model family across all attempts. No giant fantasy fins or unrelated fictional redesigns. Thin white articulated stick figures with round heads, small joints, local 2D foot targets and hand contacts. Distinctive name banner, no facial detail or robotic thick limbs. 2–4 engineers where composition allows. Rocket scale increases on screen only through camera, not by inventing bigger models.
- Detail: modular truss lines with diagonal braces and platforms, repeated safety stripe, varied skyline windows at restrained brightness, cable shapes, trolley/console, ramp shadows. Do not overstuff; preserve silhouette readability and negative space.
- Color starting points (not measured exact palette): sky #080B1B -> #34243E, ground #10131C, skyline #161827, lattice #666A79, white #F2F2F4, amber #F0B24B, failure red #DF5252, success mint #58D996. Flame white-yellow core, orange outer edge; glow must be localized. Soft gray-white smoke with continuous path and expanding density, seeded per event and position. Avoid stock explosion clips, smoke beads and hard cutoffs; no explosions fabricated for flight 2 or flight 3.
- Edge treatment: adaptive tessellation for curves and gradients; measure at target pixel scale. Compare native Workbench edge AA or 2x sampling only if measured necessary; do not blanket double resolution. All final output via Blender on GitHub.

## Professional identity (proposed project mark, not a confirmed channel name)
Original mark: **4TH / ATTEMPT**, compact white geometric type with one amber horizontal line and four small attempt indicators. Opening header: ELON MUSK / SPACEX • 2006–2008. Persistent small label only while helpful; no copied reference watermark, no SpaceX endorsement. Title banner uses thin dark translucent backing or preblended fill, 4–6 px accent border, bold condensed sans; separate year, flight index, status. Red X / white number / green check must be readable without color alone. Central hook: THREE FAILURES. ONE BREAKTHROUGH. Final: ORBIT ACHIEVED then THREE FAILURES. ONE SUCCESS. Tagline ONE MORE TRY CHANGED EVERYTHING is original editorial text, not a Musk quotation. No long title card, no bouncing text, no fake dollar count.
Safe areas provisional: 8% left, 15% right, 12% top, 20% bottom; verify actual Shorts UI. Keep all critical copy inside them, reserve lower screen for reflection; make brand secondary to action. Use system/bundled font only after license check; no font redistribution without rights.

## Timing and narrative
Authoritative exact frame ranges and cue actions: production_spec.json. Half-open range [start,end), 0..1799. Original Fearless Funk supplied by user, continuous source 0:00–1:00; measured onset grid approx 0.224 + n×60/130 seconds, main bass onset approx 29.4, release approx 59.1. The drop starts frame 882; final lockup frame 1773. This is measured signal analysis, not direct listening verification. Align short SFX events to animation: ignition, low whoosh, muted failure stinger, repair clicks, flight 4 ignition impact, stage separation cue, orbit confirmation. Keep them quieter than the music. No voiceover by default. Do not upload MP3 to public GitHub. Assemble audio privately after visual rendering. Include NCS attribution. Source copyright/monetization conditions still apply.

| Block | Beat/story intent | Camera and choreography |
|---|---|---|
| 0–118 | Hook, project identity, four attempt slots | Open at pad at frame 0, visual title by 0.25s; Elon gestures toward rocket, engineer works console; camera slowly pushes in |
| 118–339 | First failure (2006) | Start low climb on pulse, arc veers out toward stylized sea, symbolic small distant impact flash, reset on red X; return to same anchored pad |
| 339–561 | Second failure (2007) | Longer ascent; dolly/zoom out shows higher altitude, stage exhaust fades; cut to failed indicator and calm team rather than repeated explosion |
| 561–782 | Third failure (2008) | Climb and show upper/lower sections contact again in simple profile; fading plume, third X. Return to pad with lowered head posture and team reviewing |
| 782–882 | Fourth preparation | Banner ONE MORE TRY, engineer movements and rocket ready. Pull focus using scale/contrast, hold final pre-drop pose, momentary visual restraint |
| 882–1115 | Fourth ignition and climb | Wide white-amber pulse, widening floor vapor, coherent white smoke trail, strong reflection fades as rocket leaves frame; pan up and zoom out on phrase |
| 1115–1336 | Fourth staging | Upper-stage silhouette continues cleanly, lower stage falls away; camera tracks upper stage, not a 3D orbit |
| 1336–1558 | Orbit success | Stylized Earth limb appears with atmospheric rim and curved path, attached demonstration payload indicated; clear ORBIT ACHIEVED and fourth check |
| 1558–1773 | Payoff | Match-cut to pad with team celebration; 3 red X + green check, then enduring hero composition and original tagline |
| 1773–1800 | End | Brief title lockup at bass release; no logo intro or prolonged black tail |

## Source structure
direction_c/
  production_spec.json (exact timeline)
  PRODUCTION.md (this document)
  beat_map.json (future frame-aligned musical markers)
  canvas.py (vector shapes, triangulation, masks, layer composition)
  style.py (palette, line weight, type)
  world.py (sky, city, pad, tower, ground reflection)
  actors.py (2D pose and contacts)
  falcon1.py (common vehicle silhouettes, split stages)
  effects.py (seeded trajectories, glow, smoke, reflection attenuation)
  story.py (shot/beat events)
  renderer.py (Blender Workbench + optional QMS2 geometry cache)
  qa.py (range, output, receipts and style gates)
  assets_manifest.json (provenance and rights, no third-party bulk)
.github/workflows/elon-falcon1-direction-c.yml (future independent render workflow)
No production code or workflow is created by this specification commit. A+B is separate.

## Render and QA policy
First compare 12–16 risk frames at a useful preview resolution, including pad/character, each failure's distinct visual, pre-drop and ignition, separation, orbit, and title. Check style on actual images against the supplied reference's corresponding motifs, not on identical source frame PSNR. If graphic style diverges, fix layer geometry/color/pose instead of switching to 3D. Then build a complete time-correct motion preview, check every cut, camera tracking, reflections and foot/hand contact. Only after that measure several full-res frames across light/heavy scenes, shard by measured p90 costs with overhead, use up to 20 parallel hosted runners (subject to GitHub limits), preserve matching-revision receipts, recover failed job/ranges independently. Avoid duplicate runs and no needless runtime checks. Validate all 1800 frames, PTS, duration, no duplicate gaps, decode, checksum and audio mux at final. Three QA rounds: style / motion and beat / full playback technical and rights. No fake score or final label before real validation. No unbounded retry loop: after repeat failure analyze root cause or change method. Send actual preview as soon as available.

Historical sources (for narrative facts, not reusable media):
- https://spaceflightnow.com/falcon/f1/060324failure.html
- https://www.spaceflightnow.com/falcon/f2/index.html
- https://spaceflightnow.com/falcon/003/update.html
- https://spaceflightnow.com/falcon/004/
