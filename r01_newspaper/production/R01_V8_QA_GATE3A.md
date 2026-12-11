# R01 V8 — native gate3a review and next correction scope

Status: REVIEWED_WITH_CORRECTIONS_REQUIRED. This is not a final visual pass and does not assert an exact match to the reference.

## Native evidence

GitHub run48817949811, commitf1a5bdb48a681f2b20f92df39a3907acb8ebd9f3. The collector verified21 artifacts,35 PNGs with successful outer receipts, and one additional diagnostic PNG after a shutdown crash. F4125 did not render because Ubuntu runtime installation exceeded8minutes. Its setup timeout is now20minutes in the dedicated V8 workflow only; the original V10 files remain unchanged.

The root reviewer actually inspected native opening103, lotteryF0282/20, classroomF1546/37 andF1620/20, busF2779/30, townhallF3025/16,F3135/26,F3273/18, falling torchF3927/33 and44, both wet-profile images, and both pool-profile frame16 images. This list does not imply that every native frame or continuous movement was viewed.

## Findings and scoped corrections

- Lottery: acquired rectangular planks, machine cap, ball rows and comic font now follow the observed subject much more closely. The straight-on camera and flat masonry still differ. A seven-parameter landmark fit, with the camera constrained above the actual pavement, gives a wider60.116degree lens and oblique viewpoint. Its weighted landmark RMS is1.94pixels for six selected landmarks, not a whole-image similarity score. Native no-render projection confirms board and machine remain in frame. Next gate also checks rough clay relief, more opaque matte balls, clear enclosure and frontal fill.
- Breakfast: native face lighting remains too dark. The existing ceiling blocks the overhead fill. A real1900W soft key is now inside this room only. Hand/carton, reading paper and window/curtain framing remain under correction with native rig transforms and acquired props.
- Townhall: major character/podium/banner framing is now close to measured landmarks. Native lectern had a pale panel and pale wood, and banner used the wrong font style. Next gate uses the same acquired mesh with a brown wood shader, original microphone appearance, acquired Bangers font and silver combed hair. Building material and hair remain reconstructions, not recovered source assets.
- Editor: separate stable acquired-hair/facial-hair/cloth/camera corrections await native gate3b.
- Pool: source shape fitting and glass-lens highlights await gate3b. No new invented prop is substituted for the acquired duck or glasses.
- Festival: failed Blender5 shader calls are repaired; the native falling torch and subsequent curtain ignition render successfully. Continuous timing and hand/contact behavior remain a motion-review item.
- Dam: wet-lookup camera/crest/wheel/foreground fitting and full-width proof-flood corrections await gate3b. This is a major remaining visual correction, not a minor difference that can be waived.

## Shadow-profile comparison

Only shadow rays3→1 and steps12→6 changed. Native1080×1920,30fps,24samples and ray tracing remain. The same-worker pool pair completed cleanly: five following-frame mean69.460seconds versus46.932seconds,32.43percent less native rendering time. The wet first-frame comparison was281.657 versus195.299seconds,30.66percent lower, but the candidate process crashed during shutdown with exit139. That diagnostic output is excluded from final reuse.

Root viewed both pool frame16 and both wet frame20 images. No material loss was observed in character edges, contact shadows, rim/duck highlights, rock relief or the visible water reflections. This supports shadow_budget_1_6 for the next broad still gate; it is not a full-scene or motion approval. Classroom and bus stills in the next gate also check the changed profile.

## Remaining sequence

Finish the scoped source edits, freeze and render native gate3b, review actual results, then render contiguous motion ranges using the exact final job identities. Preserve valid reviewed native shards for final assembly through explicit run/commit/hash locks. Render all4646 source-aligned frames, then validate and mux the separately hash-locked narration/captions. The final complete-cut review remains required; native technical verification alone is not visual or audio approval.
