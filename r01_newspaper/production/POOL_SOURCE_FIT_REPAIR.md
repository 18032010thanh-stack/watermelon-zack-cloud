# Pool — source-shape repair before native replacement

Status: ready for native F1855 frames 1/16/33; user approval remains false.

The older native frame33 has a known action blocker and must not be delivered as the repaired endpoint. This patch keeps the approved camera, actor-on-grass blocking and scene timing.

- Reuse the Wooden Tub asset: undo its taper, omit carrying-handle faces and cap only the two small resulting rim loops; retain the basin/water topology. Give outer walls and old hoops the same pale horizontal timber grain, with a separate cedar top lip.
- Reuse the CC0 hat_my_guy pool-toy ring component:192 original torus triangles, without the pink flamingo neck/head/eyes. Weld coincident GLTF seam vertices and subdivide once; recolor the acquired mesh yellow.
- Reuse the complete CreativeTrio duck mesh and native sunglasses. Put the original lower body below water/inside the tube so the head/mouth/neck read as part of a swim ring, with no exposed neck cut.
- Add custom white water-spray VFX around the feet on the existing pool_splash beat. No burst at frame1; burst and reaction at frame33. VFX are not a replacement furniture/prop asset.
- Place the existing houses closer to the street in a staggered row; retain garden, forested hills, and the foreground trees.

Canary source: audit_20261211/repair_work/exterior/pool_sourcefit_v4/{0001,0033}.png. Both were opened. Blender4.3.2,540x960,8samples is an iteration check; native Blender5.0.1 remains required before delivery. Source comparisons are reference_frames/source_1870.jpg and source_1887.jpg in native_review_v2.

The two carry-handle cut loops have10 edges each, world bounds about0.96x2.92x0.048stud at z1.74-1.79. Boundary filling is limited to components with spanX<1.2,spanY<3.2,spanZ<0.12,minZ>1.65. It cannot cap the basin-sized opening.

Original acquired GLBs remain unchanged; adapter edits and the added pool_ring_hatmyguy.glb are recorded in EXTERIOR_ASSET_CREDITS.json. No author-core,full_story,production bake/config/manifest changes are part of this patch.
