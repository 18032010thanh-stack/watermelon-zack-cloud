"""Bind the locked Modern City scene to the pinned Bounce renderer."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import lamp_reference, shadow_candidate_adapter
import repair_r3


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("beat")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("resolution")
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    require(os.environ.get("GITHUB_ACTIONS") == "true", "Use GitHub Actions")
    episode = Path(__file__).resolve().parent
    root = episode.parent
    data = json.loads((episode / "bakes" / (args.beat + ".json")).read_text())
    frames = data["frames"]
    n = len(frames)
    # Use the authored return poses at the scripted light cues.
    for track in data.get("rc1_conditional_shadow_tracks", {}).values():
        restored = track["branches"]["restore_if_verified"]
        for frame, pose in zip(frames, restored, strict=True):
            frame["actors"][track["actor"]] = pose["actor"]
        track["branches"]["fallback"] = restored
    camera_file = episode / (args.beat.lower() + "-camera.json")
    if camera_file.is_file():
        cameras = json.loads(camera_file.read_text())
        for number, camera in cameras.items():
            frames[int(number) - 1]["cam"] = camera
    frames = repair_r3.repair_timing(data, args.beat)
    lane_shift = 7.5
    if args.beat in {"B01", "B10"}:
        # The locked building footprint reaches x=572.07. Stage on the road side of it.
        # B10 returns to the same resident and street lamp in its first montage half.
        for frame in frames:
            resident = frame["actors"]["resident"]
            if not resident["vis"]:
                continue
            actor_x = resident["loc"][0]
            for actor in ("resident", "resident_shadow"):
                frame["actors"][actor]["loc"][0] += lane_shift
            camera = frame["cam"]
            camera["pos"][0] = actor_x + lane_shift + abs(camera["pos"][0] - actor_x) + 2
            camera["pos"][2] += 1.2
            camera["target"][0] += lane_shift
    repair_r3.repair_staging(data, args.beat)
    require(1 <= args.first <= args.last <= n, "Invalid render range")
    profiles = json.loads((episode / "runtime/LAMP_REFERENCE_PROFILES.json").read_text())
    if args.beat in {"B01", "B10"}:
        profiles["lantern_glass.024"]["aim"][0] += lane_shift
    native = set(bpy.context.scene.objects)
    require(bool(native), "Native scene failed to load")
    author = root / "engine/bounce/render/blender_render.py"
    sys.path[:0] = [str(root / "engine/bounce" / p) for p in ("core", "moves", "camera", "render")]
    sys.path.insert(0, str(root / "engine/blender"))
    import sets as bsets

    bsets.SET_LOOK["modern_city_native"] = "night"
    aimed_props = []
    # Native lens positions from the locked Master, with the existing spot profiles.
    headlights = {
        "light_white": (
            ((281.6654358, -343.7611084, 4.1063046), (281.6758728, -338.7420959, 4.0716419)),
            (296.6706848, -346.2516174, 4.2500076), 38, 10000, (1, .88, .70), .25,
        ),
        "light_white.001": (
            ((372.9338074, -256.4179077, 4.1063046), (367.9147949, -256.4075012, 4.0716419)),
            repair_r3.B09_HEADLIGHT_TARGET if args.beat == "B09" else None,
            repair_r3.B09_HEADLIGHT_CONE if args.beat == "B09" else 64,
            repair_r3.B09_HEADLIGHT_POWER if args.beat == "B09" else 3500, (1, .92, .80), .32,
        ),
    }

    def build(name, scene, look):
        require(name == "modern_city_native", "Unexpected set: " + name)
        bsets.sky(scene, "night", look)
        sun = look["sun"]
        bsets.sun(sun["energy"], sun["elev"], sun["az"], sun["color"], sun["angle"], sun.get("shadow", True))
        lamp_reference.bind_reference_lamps(scene, data, profiles, bsets)
        lens_names = {lens for frame in frames for lens in frame["rc1_effect_cues"].get("headlights", {})}
        for lens in sorted(lens_names):
            require(lens in headlights and scene.objects.get(lens) is not None, "Unknown headlight: " + lens)
            origins, target, cone, power, color, blend = headlights[lens]
            for side, origin in enumerate(origins):
                light = bpy.data.lights.new(f"EP02_{lens}_{side}", "SPOT")
                fixture = bpy.data.objects.new(light.name, light)
                scene.collection.objects.link(fixture)
                fixture.location = origin
                direction = Vector(target) - fixture.location if target else Vector((0, 1, 0))
                fixture.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
                light.spot_size = math.radians(cone)
                light.spot_blend = blend
                light.color = color
                for i, frame in enumerate(frames, 1):
                    on = frame["rc1_effect_cues"].get("headlights", {}).get(lens, {}).get("on", False)
                    light.energy = power if on else 0
                    light.keyframe_insert("energy", frame=i)
        return dict(night=True, look=look)

    bsets.build = build

    def bind(rigs, bake):
        shadow_candidate_adapter.bind(rigs, bake, bsets, diagnostic_only=True)

    def bind_props(rigs, bake, held):
        sys.path.insert(0, str(root / "bo-scene-props"))
        import proplib
        import small_props

        small_props.register()
        cues = [frame["rc1_effect_cues"].get("props", {}) for frame in frames]
        prop_names = {name for row in cues for name in row}
        for name in sorted(prop_names):
            spec = next(row[name] for row in cues if name in row)
            owner = spec["parent_actor"]
            rig = rigs[owner]
            if spec.get("remove_only_original_beanie"):
                small_props.remove_bo_beanie(rig, owner)
            prop = proplib.build(spec["kind"], parent=rig["parts"][spec["parent_part"]])
            prop.location = spec.get("grip", spec.get("local_position"))
            prop.rotation_euler = tuple(math.radians(angle) for angle in spec["rotation_degrees"])
            prop.scale = (spec["scale"],) * 3
            for i, (frame, row) in enumerate(zip(frames, cues), 1):
                lights = small_props.set_lamps(prop, row[name]["on"] and frame["actors"][owner]["vis"], frame=i)
                require(bool(lights), "Missing prop lamps: " + name)
            if spec.get("target_actor"):
                aimed_props.append((name, prop, lights, spec["target_actor"]))
            held.setdefault(owner, []).append(([prop, *prop.children_recursive], 0, (n - 1) / 24 + .0001))

    def render_range(scene, cam, rigs, bake, samples, resolution):
        for name, prop, lights, target in aimed_props:
            for i in range(args.first, args.last + 1):
                scene.frame_set(i)
                bpy.context.view_layer.update()
                centers = []
                for part in ("Head", "Torso"):
                    mesh = rigs[target]["parts"][part]
                    corners = [mesh.matrix_world @ Vector(point) for point in mesh.bound_box]
                    centers.append(sum(corners, Vector()) / len(corners))
                # Refine the direction using the real lens after the first rotation.
                for origin_object in (prop, lights[0]):
                    origin = origin_object.matrix_world.translation
                    ray = sum(((center - origin).normalized() for center in centers), Vector())
                    require(ray.length > .1, "Flashlight target overlaps the lens")
                    local = prop.parent.matrix_world.to_quaternion().inverted() @ ray.normalized()
                    prop.rotation_mode = "QUATERNION"
                    prop.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(local)
                    bpy.context.view_layer.update()
                prop.keyframe_insert("rotation_quaternion", frame=i)
                on = frames[i - 1]["rc1_effect_cues"]["props"][name]["on"]
                for light in lights:
                    light.data.energy = 300 if on else 0
                    light.data.keyframe_insert("energy", frame=i)
        bpy.ops.render.render(animation=True)

    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bake = out.parent / "full-bake.json"
    bake.write_text(json.dumps(data))
    replacements = {
        "bpy.ops.wm.read_factory_settings(use_empty=True)": "# Retain the loaded native scene",
        "# hand props (phone / camera)": "EP02_BIND(rigs,data)\n# hand props (phone / camera)",
        "HELD = {}": "HELD = {}\nEP02_PROPS(rigs,data,HELD)",
        "for ob in list(bpy.data.objects) + [cam.data]:": "for ob in [o for o in bpy.data.objects if o not in EP02_NATIVE] + [cam.data]:",
        "bpy.ops.render.render(animation=True)": "EP02_RENDER(scene,cam,rigs,data,SAMPLES,RES)",
    }
    source = author.read_text()
    for original, replacement in replacements.items():
        require(source.count(original) == 1, "Pinned author renderer changed: " + original)
        source = source.replace(original, replacement, 1)
    scene = bpy.context.scene
    scene.render.fps_base = 1
    scene.frame_step = 1
    sys.argv = [
        "blender", "--", str(bake), str(out), "--frames", f"{args.first}-{args.last}",
        "--res", args.resolution, "--samples", "16", "--quality", "preview", "--blur", "0", "--dof", "-1",
    ]
    exec(compile(source, str(author), "exec"), {
        "__file__": str(author), "__name__": "__main__", "EP02_NATIVE": native,
        "EP02_BIND": bind, "EP02_PROPS": bind_props, "EP02_RENDER": render_range,
    })


if __name__ == "__main__":
    main()
