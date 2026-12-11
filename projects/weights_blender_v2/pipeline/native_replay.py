"""Render one authored frame from a saved .blend in a fresh Blender process.

This checker never imports the scene generator or calls a shot's evaluate().
The saved animation, constraints, material keys and camera must stand alone.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-frame", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene = bpy.context.scene
    frame = args.source_frame + 1
    if not scene.frame_start <= frame <= scene.frame_end:
        raise ValueError("Replay frame is outside the saved Blender timeline")
    if scene.render.engine != "CYCLES" or scene.render.fps != 30:
        raise ValueError("Saved scene must preserve Cycles and source 30 fps")
    if not scene.camera:
        raise ValueError("Saved scene has no active camera")
    external_images = [i.filepath for i in bpy.data.images
                       if i.source == "FILE" and i.filepath]
    if external_images:
        raise ValueError("Geometry-only replay contains external image inputs")
    # No scene configuration, posing, key creation or repair is permitted here.
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.output.resolve())
    bpy.ops.render.render(write_still=True)
    result = {
        "schema_version": 1,
        "blender": bpy.app.version_string,
        "opened_blend": bpy.data.filepath,
        "source_frame": args.source_frame,
        "blender_frame": frame,
        "generator_imported": False,
        "procedural_evaluate_called": False,
        "render_engine": scene.render.engine,
        "samples": scene.cycles.samples,
        "seed": scene.cycles.seed,
        "fps": scene.render.fps,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "resolution_percentage": scene.render.resolution_percentage,
        "external_image_files": external_images,
        "rendered_file": args.output.name,
        "visual_approved": False,
    }
    args.receipt.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print("NATIVE_REPLAY_RENDER_COMPLETE", json.dumps(result))


if __name__ == "__main__":
    main()
