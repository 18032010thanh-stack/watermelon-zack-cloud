# R01 proof and story runner

The current workload renders three visual/motion proofs. It does not call the old EP01 builder or resume EP01. It does not label a silent proof as the completed film.

## Run config supplied by the scene owner

`production/run_config.json` is the sole push trigger for `.github/workflows/r01-newspaper.yml` on branch `r01-newspaper-rebuild`. This interface file does not create that config or trigger a run.

```json
{
  "task_id": "r01_newspaper_rebuild",
  "fps": 30,
  "resolution": "540x960",
  "samples": 16,
  "quality": "preview",
  "dof": 0,
  "blur": 0,
  "assemble": true,
  "keep_frames": false,
  "jobs": [
    {
      "id": "opening_01",
      "proof": "opening",
      "bake": "bakes/opening.json",
      "bake_sha256": "REPLACE_WITH_ACTUAL_SHA256",
      "start": 1,
      "end": 192,
      "proof_frames": [1, 90, 192]
    }
  ]
}
```

Frame endpoints above are examples: use the actual bake length. Jobs may cover separate contiguous ranges of the same proof. With `assemble:true`, the ranges must cover the requested proof's bake once without gaps/overlap. A still gate uses `frame_list:[...]`, omits `start/end`, and sets `assemble:false`. Paths are relative to `r01_newspaper`. `bake_sha256` is required so the submitted scope binds actual animation/camera data.

Local validation, with no dispatch:

```text
python r01_newspaper/production/plan_run.py
```

One job:

```text
python r01_newspaper/production/render_job.py --job opening_01 --author-root AUTHOR_ROOT --out OUTPUT_DIR
```

The renderer can also be invoked directly for a single frame before run_config exists:

```text
blender -b --factory-startup --python r01_newspaper/scene/render_r01.py -- --author-root AUTHOR_ROOT --proof opening --bake r01_newspaper/bakes/opening.json --outdir OUTPUT_DIR --res 360x640 --samples 8 --quality preview --frame-list 1
```

## Scene callback contract

`r01_sets.py` supplies:

```python
build(name, scene, look, data)
style_actor(rig, actor_name, data)
setup_props(rigs, data)
update(scene, rigs, data)
```

`data['_r01_runtime']` provides `author_root`, `project_root`, `bake_path`, `proof`, `resolution`, and `output_root`. `project_root` is the `r01_newspaper` directory. `update` is evaluated after the native actor frame updates and must set state from absolute `scene.frame_current`, including random-access still rendering; it must not accumulate motion each call. Handler exceptions are raised back into the render job rather than silently accepting incomplete props.

The native renderer remains byte-identical on disk. The wrapper uses in-memory hooks for the set/callbacks, EEVEE enum compatibility, Blender 4.x legacy compositor API, optional sink-effect gating, and render selection/receipts. On Blender 5.0.1, the original compositor is used. The local 4.x bloom API differs slightly, so the final lighting look is reviewed in the pinned remote runtime.

## Source and receipts

`author_source_lock.json` records hashes of the 55 author Python files restored from the source ZIP; it permits honest local ZIP recovery without fabricating a Git checkout SHA. A real author checkout must additionally match commit `709befbdfc002d8065014fffa1e86fe174f5b930`.

Outputs include the MP4 shard or selected PNGs, `receipt.json`, the native integration receipt, per-frame camera/actor/custom-channel evidence in `frame_receipts.jsonl`, proof PNGs, ffprobe, progress, and logs. Render/ZIP/decode success is separate from visual review. Assembly selects the latest matching attempt deterministically, rejects conflicting input identities, and emits individual proof clips plus a silent `R01_proof_reel.mp4` with `is_final_film:false`.

V10/runtime files are reused from the verified `ep01_gravity/render_v10` folder. The R01 workflow uses read-only repository permissions, immutable Action pins, the original Blender archive cache key/checksum and an explicit R01 branch/path trigger. No repository mutation or dispatch was performed while creating these files.

## Independent story shots and benchmark variants

`--proof story` selects `full_sets.py`; the three original proof modes still select `r01_sets.py`. Both modules implement the same four callbacks. A story bake supplies `r01.shot_id`, `r01.set_variant`, `r01.source_in_frame`, `r01.source_out_frame_exclusive`, `r01.prop_frames`, and `r01.action_frames`. The wrapper records the selected shot/module hash and absolute custom track samples in its receipts. Actor/camera motion still comes through the native renderer.

Each story job uses `proof:"story"` and its own `bake:"bakes/story/Fxxxx.json"`. Optional `shot_id` in the job must match the bake. Frame coverage and assembly are grouped by shot ID, so separate source shots never share a single animation file by accident. Existing proof bakes can remain separate scopes within the same render config.

For a settings canary, give same-frame jobs different explicit `render_variant` labels (for example `preview16_1080` and `final24_540`), per-job `resolution`/`samples`/`quality`, and `assemble:false`. The identity records actual settings and original resolution; the runner does not upscale. These are measurement jobs, not a full-film submission.

To assemble a full silent cut after the scene owner freezes the scope, set `assembly_kind:"story"`, `assemble:true`, and the explicit `expected_total_frames` (currently 4646 for the reference edit). Source intervals must then cover the timeline once from zero to that total. Assembly orders scopes by each bake's `source_in_frame`, writes per-shot files and `R01_story_silent.mp4`, and keeps `is_final_film:false` until sound and visual review are separately completed. The default `assembly_kind:"proofs"` preserves the three-proof reel behavior. Neither this documentation nor local adapter edits publish a run config.
