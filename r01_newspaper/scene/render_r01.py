"""Render an R01 bake through the original Bounce Blender renderer.

Only integration hooks and Blender 4/5 API compatibility are adapted in memory.
The author source on disk remains unchanged. Scene construction, actor styling,
and custom animated props belong to r01_sets.py, not this renderer.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import sys
import time
import traceback

import bpy


SCENE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCENE_DIR.parent
AUTHOR_PIN = "709befbdfc002d8065014fffa1e86fe174f5b930"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-root", type=Path, required=True)
    parser.add_argument("--proof", choices=("opening", "baker", "climax", "story"), required=True)
    parser.add_argument("--bake", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--res", default="540x960")
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--quality", choices=("auto", "preview", "final"), default="preview")
    parser.add_argument("--render-profile", choices=("author_final", "screen_trace_off", "shadow_budget_1_6"), default="author_final")
    parser.add_argument("--engine", choices=("author",), default="author")
    parser.add_argument("--dof", type=float, default=0)
    parser.add_argument("--blur", type=float, default=0)
    parser.add_argument("--save-blend", type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--frames", help="Inclusive, one-based range, e.g. 1-192")
    selection.add_argument("--frame-list", help="Comma-separated one-based frames")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


ARGS = parse_args()
AUTHOR = ARGS.author_root.resolve()
BAKE_PATH = ARGS.bake.resolve()
OUT = ARGS.outdir.resolve()
DATA = json.loads(BAKE_PATH.read_text(encoding="utf-8"))
FRAMES = DATA["frames"]
RESOLUTION = tuple(int(value) for value in ARGS.res.split("x"))
if len(RESOLUTION) != 2 or min(RESOLUTION) < 1 or not FRAMES:
    raise ValueError("A non-empty bake and positive width x height are required")
if int(DATA["fps"]) != 30:
    raise ValueError(f"R01 proof bake must be 30 fps, got {DATA['fps']}")
if ARGS.samples < 1:
    raise ValueError("samples must be positive")
if ARGS.frame_list:
    SELECTED = [int(value.strip()) for value in ARGS.frame_list.split(",") if value.strip()]
elif ARGS.frames:
    start, end = (int(value) for value in ARGS.frames.split("-"))
    SELECTED = list(range(start, end + 1))
else:
    SELECTED = list(range(1, len(FRAMES) + 1))
if not SELECTED or len(set(SELECTED)) != len(SELECTED) or min(SELECTED) < 1 or max(SELECTED) > len(FRAMES):
    raise ValueError(f"Invalid frame selection for {len(FRAMES)} baked frames: {SELECTED}")

SOURCE_RENDERER = AUTHOR / "bounce/render/blender_render.py"
SOURCE_LOCK = PROJECT_ROOT / "production/author_source_lock.json"
lock = json.loads(SOURCE_LOCK.read_text(encoding="utf-8"))
if lock["author_pin"] != AUTHOR_PIN:
    raise RuntimeError("Unexpected author source lock")
for relative, expected in lock["files"].items():
    if sha256(AUTHOR / relative) != expected:
        raise RuntimeError(f"Author source mismatch: {relative}")

DATA["_r01_runtime"] = {
    "author_root": str(AUTHOR),
    "project_root": str(PROJECT_ROOT),
    "bake_path": str(BAKE_PATH),
    "proof": ARGS.proof,
    "shot_id": DATA.get("r01", {}).get("shot_id", DATA.get("shot_id")),
    "set_variant": DATA.get("r01", {}).get("set_variant"),
    "resolution": list(RESOLUTION),
    "output_root": str(OUT),
}
for path in (AUTHOR / "blender", AUTHOR / "bounce/render", AUTHOR / "bounce/core", SCENE_DIR):
    sys.path.insert(0, str(path))

import sets as bsets  # noqa: E402
import rbx_import  # noqa: E402
SET_MODULE_NAME = "full_sets" if ARGS.proof == "story" else "r01_sets"
r01_sets = importlib.import_module(SET_MODULE_NAME)


for callback in ("build", "style_actor", "setup_props", "update"):
    if not callable(getattr(r01_sets, callback, None)):
        raise RuntimeError(f"{SET_MODULE_NAME}.{callback} callback is missing")

original_import_avatar = rbx_import.import_avatar


def build_set(name, scene, look=None):
    return r01_sets.build(name, scene, look, DATA)


def import_actor(avatar_dir, name=None):
    rig = original_import_avatar(avatar_dir, name)
    r01_sets.style_actor(rig, name or Path(avatar_dir).name, DATA)
    return rig


bsets.build = build_set
rbx_import.import_avatar = import_actor
CONTEXT = {"__name__": "__r01_author_renderer__", "__file__": str(SOURCE_RENDERER), "_r01_bake_data": DATA}
FRAME_ERRORS = []
COMPATIBILITY = []


def compositor_4x(look):
    """Use equivalent legacy compositor sockets; Blender 5 uses author code."""
    scene = bpy.context.scene
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    nodes, link = tree.nodes, tree.links.new
    layers = nodes.new("CompositorNodeRLayers")
    current = layers.outputs["Image"]
    if look.get("exposure"):
        exposure = nodes.new("CompositorNodeExposure")
        exposure.inputs["Exposure"].default_value = look["exposure"]
        link(current, exposure.inputs["Image"])
        current = exposure.outputs["Image"]
    if look.get("bloom"):
        glare = nodes.new("CompositorNodeGlare")
        glare.glare_type = "BLOOM"
        glare.quality = "HIGH" if ARGS.quality == "final" else "MEDIUM"
        glare.threshold = look.get("bloom_threshold", 0.9)
        glare.size = max(6, min(9, round(6 + 3 * look.get("bloom_size", 0.55))))
        glare.mix = 1.0
        link(current, glare.inputs["Image"])
        add = nodes.new("CompositorNodeMixRGB")
        add.blend_type = "ADD"
        add.inputs[0].default_value = look["bloom"]
        link(current, add.inputs[1])
        link(glare.outputs["Image"], add.inputs[2])
        current = add.outputs["Image"]
    to_display = nodes.new("CompositorNodeConvertColorSpace")
    to_display.from_color_space, to_display.to_color_space = "Linear Rec.709", "sRGB"
    link(current, to_display.inputs["Image"])
    current = to_display.outputs["Image"]
    if abs(look.get("sat", 1.0) - 1.0) > 1e-3:
        hue = nodes.new("CompositorNodeHueSat")
        hue.inputs["Saturation"].default_value = look["sat"]
        link(current, hue.inputs["Image"])
        current = hue.outputs["Image"]
    if abs(look.get("contrast", 0.0)) > 1e-3:
        contrast = nodes.new("CompositorNodeBrightContrast")
        contrast.inputs["Contrast"].default_value = 100 * look["contrast"]
        link(current, contrast.inputs["Image"])
        current = contrast.outputs["Image"]
    lift = look.get("lift") or (0, 0, 0)
    if any(abs(value) > 1e-4 for value in lift):
        add = nodes.new("CompositorNodeMixRGB")
        add.blend_type = "ADD"
        add.inputs[0].default_value = 1
        link(current, add.inputs[1])
        add.inputs[2].default_value = (*lift, 1)
        current = add.outputs["Image"]
    to_linear = nodes.new("CompositorNodeConvertColorSpace")
    to_linear.from_color_space, to_linear.to_color_space = "sRGB", "Linear Rec.709"
    link(current, to_linear.inputs["Image"])
    composite = nodes.new("CompositorNodeComposite")
    link(to_linear.outputs["Image"], composite.inputs["Image"])
    scene.render.use_compositing = True
    COMPATIBILITY.append("Blender 4.x compositor: author grade with legacy bloom API; confirm final look in pinned Blender 5.0.1")


def compositor_callback(look):
    if hasattr(bpy.context.scene, "compositing_node_group"):
        CONTEXT["build_compositor"](look)
    else:
        compositor_4x(look)


def update_after_actor(scene, *_):
    try:
        r01_sets.update(scene, CONTEXT["rigs"], DATA)
    except Exception:
        # Blender handlers print and otherwise swallow exceptions. Retain them
        # so an incomplete prop/FX update cannot be reported as a successful frame.
        FRAME_ERRORS.append(traceback.format_exc())


def frame_evidence(scene, frame):
    actor_rows = {}
    for name, rig in CONTEXT["rigs"].items():
        actor_rows[name] = {
            "root_world": list(rig["root"].matrix_world.translation),
            "visible": bool(FRAMES[frame - 1]["actors"].get(name, {}).get("vis", True)),
            "parts_world": {
                part: list(rig["parts"][part].matrix_world.translation)
                for part in ("Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")
                if part in rig["parts"]
            },
        }
    camera = scene.camera
    row = {
        "frame": frame, "time_seconds": (frame - 1) / DATA["fps"],
        "camera": {"position": list(camera.matrix_world.translation),
                   "rotation_quaternion": list(camera.rotation_quaternion),
                   "lens_mm": camera.data.lens,
                   "baked": FRAMES[frame - 1]["cam"]},
        "actors": actor_rows,
        "custom_channels": {key: value for key, value in FRAMES[frame - 1].items() if key not in ("cam", "actors")},
    }
    # Story custom tracks live alongside frames in the immutable bake. Record
    # their selected absolute sample separately from observed world matrices.
    for track in ("prop_frames", "action_frames"):
        if DATA.get("r01", {}).get(track):
            row["custom_channels"]["baked_" + track] = DATA["r01"][track][frame - 1]
    return row


def render_callback():
    callback_started = time.perf_counter()
    author_build_seconds = callback_started - AUTHOR_EXEC_STARTED
    OUT.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    rigs = CONTEXT["rigs"]
    # Key insertion leaves object properties at the last keyed pose. Establish
    # the requested first pose before setup computes any grip/attachment offset.
    scene.frame_set(SELECTED[0])
    CONTEXT["_apply_frame"](scene)
    bpy.context.view_layer.update()
    r01_sets.setup_props(rigs, DATA)
    bpy.app.handlers.frame_change_post.append(update_after_actor)
    scene.render.use_lock_interface = True
    # The original author has finished configuring EEVEE and the compositor.
    # A candidate changes only its named EEVEE budget properties. It never
    # changes source files on disk, sample count, bloom, or image size.
    profile_receipt = apply_render_profile(scene)
    started = time.perf_counter()
    callback_setup_seconds = started - callback_started
    completed = []
    try:
        with (OUT / "frame_receipts.jsonl").open("w", encoding="utf-8") as evidence:
            for index, frame in enumerate(SELECTED):
                frame_setup_started = time.perf_counter()
                FRAME_ERRORS.clear()
                scene.frame_set(frame)
                if FRAME_ERRORS:
                    raise RuntimeError("R01 frame handler failed:\n" + "\n".join(FRAME_ERRORS))
                # Explicit calls also surface native handler errors and establish
                # final evaluated matrices for two-hand prop attachments.
                CONTEXT["_apply_frame"](scene)
                bpy.context.view_layer.update()
                r01_sets.update(scene, rigs, DATA)
                bpy.context.view_layer.update()
                if ARGS.save_blend and index == 0:
                    ARGS.save_blend.parent.mkdir(parents=True, exist_ok=True)
                    bpy.ops.wm.save_as_mainfile(filepath=str(ARGS.save_blend.resolve()))
                scene.render.filepath = str(OUT / f"{frame:04d}.png")
                frame_started = time.perf_counter()
                frame_setup_seconds = frame_started - frame_setup_started
                bpy.ops.render.render(write_still=True)
                native_render_seconds = time.perf_counter() - frame_started
                if FRAME_ERRORS:
                    raise RuntimeError("R01 frame handler failed during render:\n" + "\n".join(FRAME_ERRORS))
                row = frame_evidence(scene, frame)
                row["render_seconds"] = round(time.perf_counter() - frame_started, 6)
                row["phase_seconds"] = {"frame_setup": round(frame_setup_seconds, 6),
                                        "native_render_call": round(native_render_seconds, 6)}
                hash_started = time.perf_counter()
                row["png_sha256"] = sha256(OUT / f"{frame:04d}.png")
                row["phase_seconds"]["png_hash"] = round(time.perf_counter() - hash_started, 6)
                evidence.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                evidence.flush()
                completed.append(frame)
                print(f"R01_FRAME_COMPLETE proof={ARGS.proof} frame={frame} ({len(completed)}/{len(SELECTED)})", flush=True)
    finally:
        if update_after_actor in bpy.app.handlers.frame_change_post:
            bpy.app.handlers.frame_change_post.remove(update_after_actor)
        partial = {"proof": ARGS.proof, "expected_frames": SELECTED, "completed_frames": completed,
                   "handler_errors": FRAME_ERRORS, "render_seconds": round(time.perf_counter() - started, 6)}
        (OUT / "render_progress.json").write_text(json.dumps(partial, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if completed != SELECTED:
        raise RuntimeError("Frame render ended before the requested scope completed")
    receipt = {
        "proof": ARGS.proof, "source_pin": AUTHOR_PIN,
        "source_renderer_sha256": sha256(SOURCE_RENDERER),
        "source_lock_sha256": sha256(SOURCE_LOCK),
        "wrapper_sha256": sha256(__file__), "sets_sha256": sha256(SCENE_DIR / f"{SET_MODULE_NAME}.py"),
        "set_module": SET_MODULE_NAME,
        "shot_id": DATA["_r01_runtime"]["shot_id"],
        "set_variant": DATA["_r01_runtime"]["set_variant"],
        "bake_sha256": sha256(BAKE_PATH), "fps": DATA["fps"], "resolution": list(RESOLUTION),
        "frames_rendered": completed, "frame_count": len(completed),
        "render_engine": scene.render.engine, "blender_version": bpy.app.version_string,
        "samples": ARGS.samples, "quality": ARGS.quality,
        "render_profile": ARGS.render_profile,
        "render_profile_settings": profile_receipt,
        "lighting_profile": scene.get("r01_v8_light_profile"),
        "lighting_adapter_sha256": sha256(SCENE_DIR / "lighting_v8.py") if (SCENE_DIR / "lighting_v8.py").exists() else None,
        "source_files_unchanged": True, "compatibility_adapters": COMPATIBILITY,
        "render_seconds": round(time.perf_counter() - started, 6),
        "phase_seconds": {"author_scene_build": round(author_build_seconds, 6),
                          "callback_prop_setup": round(callback_setup_seconds, 6)},
        "visual_status": "NOT_REVIEWED", "captions_rendered": False,
        "callback_order": ["build", "style_actor", "setup_props", "native_frame", "custom_frame_post", "render"],
    }
    (OUT / "r01_render_receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("R01_RENDER_COMPLETE", ARGS.proof, len(completed), "frames", flush=True)


def render_profile_state(scene):
    ee = scene.eevee
    values = {name: getattr(ee, name, None) for name in (
        "taa_render_samples", "use_raytracing", "use_shadows", "shadow_ray_count",
        "shadow_step_count", "shadow_resolution_scale", "use_fast_gi", "fast_gi_distance")}
    ray = getattr(ee, "ray_tracing_options", None)
    values["ray_tracing_resolution_scale"] = getattr(ray, "resolution_scale", None)
    values["resolution"] = [scene.render.resolution_x, scene.render.resolution_y,
                            scene.render.resolution_percentage]
    values["motion_blur_enabled"] = scene.render.use_motion_blur
    values["dof_enabled"] = scene.camera.data.dof.use_dof
    values["glare_quality"] = []
    tree = getattr(scene, "compositing_node_group", None)
    if tree:
        for node in tree.nodes:
            if node.bl_idname == "CompositorNodeGlare" and node.inputs.get("Quality"):
                values["glare_quality"].append(node.inputs["Quality"].default_value)
    return values


def apply_render_profile(scene):
    before = render_profile_state(scene)
    if ARGS.render_profile == "screen_trace_off":
        if ARGS.quality != "final" or before["use_raytracing"] is not True:
            raise RuntimeError("screen_trace_off requires the unchanged author final raytracing baseline")
        scene.eevee.use_raytracing = False
    elif ARGS.render_profile == "shadow_budget_1_6":
        if (ARGS.quality != "final" or before["use_raytracing"] is not True
                or before["shadow_ray_count"] != 3 or before["shadow_step_count"] != 12
                or before["shadow_resolution_scale"] != 1.0):
            raise RuntimeError("shadow_budget_1_6 requires the unchanged author final shadow baseline")
        scene.eevee.shadow_ray_count = 1
        scene.eevee.shadow_step_count = 6
    after = render_profile_state(scene)
    changed = [key for key in before if before[key] != after[key]]
    expected = {"author_final": [], "screen_trace_off": ["use_raytracing"],
                "shadow_budget_1_6": ["shadow_ray_count", "shadow_step_count"]}[ARGS.render_profile]
    if changed != expected:
        raise RuntimeError(f"Unexpected render-profile changes: {changed}")
    receipt = {"profile": ARGS.render_profile, "before": before, "effective": after,
               "changed_properties": changed}
    print("R01_RENDER_PROFILE", json.dumps(receipt, sort_keys=True), flush=True)
    return receipt


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError(f"Pinned renderer integration anchor changed: {old[:70]}")
    return source.replace(old, new, 1)


source = SOURCE_RENDERER.read_text(encoding="utf-8")
source = replace_once(source, 'data = json.load(open(bake_path))', 'data = _r01_bake_data')
source = replace_once(source, 'scene.render.engine = "BLENDER_EEVEE"',
                      'try:\n    scene.render.engine = "BLENDER_EEVEE"\nexcept (TypeError, ValueError):\n    scene.render.engine = "BLENDER_EEVEE_NEXT"')
source = replace_once(source, 'scene.view_settings.look = "None"',
                      'try:\n    scene.view_settings.look = "None"\nexcept (TypeError, ValueError):\n    scene.view_settings.look = "NONE"')
source = replace_once(source, '\nbuild_compositor(LOOK)\n', '\n_r01_compositor_callback(LOOK)\n')
source = replace_once(source,
                      'if any(fr["actors"].get(aname, {}).get("loc", (0, 0, 0))[2] < -0.08 for fr in frames):',
                      'if data.get("r01", {}).get("sink_effects", False) and any(fr["actors"].get(aname, {}).get("loc", (0, 0, 0))[2] < -0.08 for fr in frames):')
source = replace_once(source, 'bpy.ops.render.render(animation=True)', '_r01_render_callback()')
CONTEXT.update({"_r01_render_callback": render_callback, "_r01_compositor_callback": compositor_callback})
sys.argv = ["blender", "--", str(BAKE_PATH), str(OUT), "--res", ARGS.res,
            "--samples", str(ARGS.samples), "--quality", ARGS.quality,
            "--dof", str(ARGS.dof), "--blur", str(ARGS.blur)]
if ARGS.frames:
    sys.argv += ["--frames", ARGS.frames]
AUTHOR_EXEC_STARTED = time.perf_counter()
exec(compile(source, str(SOURCE_RENDERER), "exec"), CONTEXT)
