# DONE IS BETTER THAN PERFECT — Reference fit / R01
Input: supplied vertical MP4, 1440x2560, 30fps, 1104 picture frames, 36.8s.
Original EP01 baseline ec43a851996c767e95bfb10e3df790c719d95275; independent branch only.
No source video pixels in scene, no AI images. Original audio stays off the public repository; private reference assembly only if permitted. Do not reproduce the original creator watermark.
## Reference-derived shots (approximate, from 0.5s image sampling and detail frames)
0–3.4: two white outlined stick figures, small first red/silver vehicle, ignition and short unstable arc, crash at left launchpad.
3.4–6.5: next larger trial, rebuild, lift, curve and impact; flash, pieces and reflected smoke.
6.5–12: taller green third vehicle, changing launch trajectory and camera tracking; returns and fails.
12–18: orange/blue fourth vehicle, moving crane, action taker climbs/rides, unstable flight and falling actor.
18–24: taller red/white fifth vehicle, rider/ejection, striped parachute, crash and return to pad.
24–28.5: white sixth vehicle, ascent, attitude change, return/landing and preparation for next stage.
28.5–36.8: taller seven/six assembly, ignition, massive exhaust, progressive pullback, long plume, flight toward moon, fade.
## Art and motion locks
Native Blender illustrated geometry using original EP01 Canvas, BlenderCanvas, _draw_actor. New stage and pose keys are required; both figures are white, different behaviors, no staircase. Deep navy-to-violet sky, moon shading/craters, varied layered skyline, window texture, tall truss structure, crane hook, yellow-black stripes, crates, cylinders, trolley, reflective pad. Main rocket remains present and largely stationary; painted curved nose, silver body gradient, red fins, black band, porthole and nozzle. Seven separately sized experimental vehicles. Engine flame and time-aged smoke in world space, component debris with individual rotation. Match camera change and character action rather than force a uniform pace. Labels in black bars; reference pixels must not enter renderer.
## QA / delivery
G0: verify EP01 renderer untouched, code parses, evaluator finite on all 1104 frames. G1: risk-frame Blender previews across all seven vehicles, explosions, parachute, wide composition. Compare reference frame at same index; diagnose scale, color, silhouette, contact, camera, reflections and plume. G2: continuous motion clips at 30fps, verify trajectory, actor continuity, impact ordering and source-relative rhythm. G3: full native Blender frames, hash and frame coverage, assemble 1440x2560 30fps, decode, inspect against reference. Only deliver as accepted final after actual video and visual review. First revision is not an accepted replica.
