# R06 production review

This request is a further production checkpoint. The source contains26754frames. There is no completed full-film final and no visually approved shot yet.

## Requested GitHub output

Opening0–307:308 continuous frames in three source-aligned shards. Cuff continuation387–583:197 continuous frames in two shards. Train entry and counter montage:24 stills at confirmed edits or risky interactions. All outputs are960×540,30fps,CyclesCPU16samples with the pinned official Blender5.0.1 runtime.

The prior R05 cuff308–386 joins the new opening and cuff continuation without a gap, provided every requested task passes its technical checks. This will create a19.4667-second opening review excerpt; it is not the full film.

## Source authoring changes

The opening now includes the plate close-up, windup, low angle swing, hero push-in, three impact frames, the broken-bar reaction and the hero close-up. The cream impact frame194 keeps the giant dark and the hero light. The hero close-up uses a lavender face material and a native neck scuff; low-angle foreground defocus was reduced.

The cuff continuation includes the wide hand/cuff shot, chalk figure demonstration, release and stadium impact. The exact next cut is584; the training module will own that frame.

The train module now implements source17712–18472, including arrival, wagon tracking, spectators, harness fitting, chalk force diagram, pull, reactions, counts and results. Native dot-matrix lamps, foreground spectator rigs, articulated wheels, confetti and the tablet official replace missing placeholders. Source edits are recorded in train_entry_edl.json and train_montage_edl.json. Interior motion timing still requires source comparison.

## Animation storage and replay

The new helper caches coordinates, reuses identical mesh poses, and writes transform keys at changes and preceding hold endpoints. Visibility is captured immediately so scene-specific hidden intervals remain valid. The saved .blend plays independently of the generator.

Actual C00 local proof sampled35 frames including cuts/holds/motion. Nine direct/native/fresh images matched exactly. Additional checks identified stale values on twelve permanently hidden mouth-variant keys; visible graphics matched and forcing those hidden keys to the manual values did not change the five affected images. Those values are reported separately, not called an all-object match. The older full308-frame native baseline is retained separately.

Actual train local proof used nine rigs and2195 objects. Fresh replay at17866 and18405 matched decoded RGB exactly, covering the red-cap harness interaction and green-cap tablet shot. The subsequent static eyebrow and first-shot crowd-side corrections are included in this request and still require the GitHub/source review. GitHub runs fresh native endpoint checks for every task and fails a task if the committed technical tolerance is exceeded.

## Open visual issues

Actor anatomy, face contours, cloth folds, hand contacts and drawing style still differ from the source. Clouds and crowd detail remain simplified. Opening pose silhouettes and impact rays, cuff metal/palm detail, train staging and counter timing require further work. Technical success does not mark these visual issues approved.

No AI images, source-video playback planes, external image textures or padded full-film assembly are used.

## Courtyard cut review added before publish

The courtyard module implements source3330–4529 in23 shots.111 sampled native states passed local checks. This request adds12 stills to inspect props, hand contacts, reverse views and the final shot; it does not request the full1200-frame motion. Sparse canopy, facial/hand anatomy, the cuff-row threshold and the high final camera remain open visual failures.
