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
    lane_shift = 13.5  # R4: move beyond the shelter roof onto the road-side lane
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
    # R4: correct physical illumination at the two failed sites, not global grade.
    # One road-side placement from the locked city, no alternate render variants.
    if args.beat in {"B01", "B10"}:
        selected = [f for f in frames if f["actors"]["resident"]["vis"]]
        anchor = selected[0]["actors"]["resident"]["loc"]
        bpy.context.view_layer.update()
        hit, ground, _, _, ob, _ = bpy.context.scene.ray_cast(
            bpy.context.evaluated_depsgraph_get(), Vector((anchor[0], anchor[1], 3.4)),
            Vector((0, 0, -1)), distance=4.0)
        # Match root support to the real road, keeping baked vertical motion.
        # Do not move any native geometry and do not make ray counts a visual gate.
        dz = ground.z - 1.750008106 if hit and 0.0 <= ground.z <= 2.3 else 0.0
        print("R4 road-side support:", ob.name if hit and ob else "unresolved", "dz=", dz, flush=True)
        for i, f in enumerate(frames, 1):
            if not f["actors"]["resident"]["vis"]:
                continue
            for key in ("resident", "resident_shadow"):
                f["actors"][key]["loc"][2] += dz
            if args.beat == "B01" and i <= 36:
                push = repair_r3.ease((i-1)/35)
                repair_r3.camera(f, ["resident"], [18.-2.*push, 12., 5.5], 64., 7.)
            elif args.beat == "B01" and i <= 204:
                repair_r3.camera(f, ["resident", "resident_shadow"], [11., 10., 3.2], 58., 3.2)
            else:
                repair_r3.camera(f, ["resident", "resident_shadow"], [12., 11., 4.0], 60., 3.6)
        # Dust spheres obscured the action in R3; retain action/foley, not the oversized visual dust.
        data["effects"] = [e for e in data.get("effects", []) if e.get("kind") != "dust"]
    elif args.beat == "B09":
        for i, f in enumerate(frames, 1):
            if i <= 46:
                repair_r3.camera(f, ["red", "resident", "helper", "jax"], [-21., -12., 7.0], 66., 3.4)
                # Include the source car at the near end of the rescue lane.
                f["cam"]["target"][1] -= 4.
            elif i <= 84:
                repair_r3.camera(f, ["red", "red_shadow", "jax"], [-15., -10., 4.8], 62., 3.3)
            elif i <= 154:
                repair_r3.camera(f, ["red", "red_shadow"], [-10., -12., 3.8], 60., 3.1)
            elif i <= 218:
                repair_r3.camera(f, ["resident", "resident_shadow"], [-12., -11., 4.0], 62., 3.3)
            elif i <= 254:
                repair_r3.camera(f, ["helper", "helper_shadow"], [-12., -11., 4.0], 62., 3.3)
            else:
                repair_r3.camera(f, ["red", "resident", "helper", "jax", "dad"], [-21., -12., 7.0], 66., 3.2)
                f["cam"]["target"][1] -= 3.
        data["effects"] = [e for e in data.get("effects", []) if e.get("kind") != "dust"]
    # Keep the authored adapter's chosen branch consistent with staged actor roots.
    if args.beat in {"B01", "B09", "B10"}:
        from copy import deepcopy
        for track in data.get("rc1_conditional_shadow_tracks", {}).values():
            rows = track["branches"]["restore_if_verified"]
            for f, row in zip(frames, rows, strict=True):
                row["actor"] = deepcopy(f["actors"][track["actor"]])
            track["branches"]["fallback"] = deepcopy(rows)
    require(1 <= args.first <= args.last <= n, "Invalid render range")
    profiles = json.loads((episode / "runtime/LAMP_REFERENCE_PROFILES.json").read_text())
    if args.beat in {"B01", "B10"}:
        profiles["lantern_glass.024"]["aim"][0] += lane_shift
        profiles["lantern_glass.024"]["aim"][2] += dz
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
            (370.4243164, -245.4127045, 3.7) if args.beat == "B09" else None,
            34 if args.beat == "B09" else 64,
            10000 if args.beat == "B09" else 3500, (1, .92, .80), .25,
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
            if args.beat == "B09" and lens == "light_white.001":
                # Visible paired native lens surfaces, not an invented light source.
                lens_object = scene.objects[lens]
                if lens_object.material_slots:
                    mat = bsets.emit_mat("R4_headlight_lens", "#fff0cb", 2.5)
                    for slot in lens_object.material_slots:
                        slot.link = "OBJECT"
                        slot.material = mat
            for side, origin in enumerate(origins):
                light = bpy.data.lights.new(f"EP02_{lens}_{side}", "SPOT")
                fixture = bpy.data.objects.new(light.name, light)
                scene.collection.objects.link(fixture)
                fixture.location = origin
                if args.beat == "B09" and lens == "light_white.001":
                    # Exit the native lens housing; preserve the two real lamp origins.
                    fixture.location.y += .7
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
