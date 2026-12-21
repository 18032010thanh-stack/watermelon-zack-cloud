"""Build four editable Kay scenes and render selected Blender outputs."""

import argparse
from dataclasses import dataclass
from math import atan2, cos, pi, sin, sqrt
import json
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from motion import FEET, FPS, FRAMES, Motion
from jump import JUMP_FRAMES, RUN_FRAMES, Jump, RunJump

JUMPS = {"jump": Jump, "run_jump": RunJump}

PROFILES = json.loads((HERE / "profiles.json").read_text())
LANE_HEIGHTS = (379, 377, 375, 378)
VO = "#101115"


def rgba(color):
    return tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,)


def link(scene, name, data):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def polygon(scene, name, points, color, z):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, y, z) for x, y in points], [], [tuple(range(len(points)))])
    mesh.update()
    obj = link(scene, name, mesh)
    obj.color = rgba(color)
    return obj


def rectangle(scene, name, x, y, w, h, color, z):
    return polygon(scene, name, ((x, y), (x+w, y), (x+w, y+h), (x, y+h)), color, z)


def disk(scene, name, x, y, diameter, color, z):
    r = diameter / 2
    points = [(x + r*cos(i*pi/32), y + r*sin(i*pi/32)) for i in range(64)]
    return polygon(scene, name, points, color, z)


def capsule(scene, name, start, end, width, color, z):
    angle = atan2(end[1] - start[1], end[0] - start[0])
    r = width / 2
    points = []
    for center, start_angle in ((end, angle - pi/2), (start, angle + pi/2)):
        points.extend(
            (center[0] + r*cos(start_angle+i*pi/16), center[1] + r*sin(start_angle+i*pi/16))
            for i in range(17)
        )
    return polygon(scene, name, points, color, z)


def bind(obj, rig, bone):
    weight = obj.vertex_groups.new(name=bone)
    weight.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    modifier = obj.modifiers.new("Kay armature", "ARMATURE")
    modifier.object = rig
    obj.parent = rig


def configure(scene, width, height, scale):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = scale
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.frame_end = FRAMES
    scene.world = bpy.data.worlds.new(scene.name + " Background")
    scene.world.color = rgba(VO)[:3]
    scene.view_settings.view_transform = "Raw"
    shading = scene.display.shading
    shading.light = "FLAT"
    shading.color_type = "OBJECT"
    shading.background_type = "WORLD"
    shading.show_cavity = False
    shading.show_object_outline = False
    shading.show_shadows = False
    shading.show_specular_highlight = False
    scene.display.render_aa = "8"
    lens = bpy.data.cameras.new(scene.name + " Orthographic")
    lens.type = "ORTHO"
    lens.ortho_scale = 10.8
    camera = link(scene, lens.name, lens)
    camera.location = (0.7, height / 200 - 0.20, 20)
    scene.camera = camera
    return camera


def set_dressing(scene):
    rectangle(scene, "Wall", -14, 0, 28, 3.8, "#11161D", -3)
    rectangle(scene, "Lower rail", -14, 0.59, 28, 0.024, "#252B33", -2.95)
    for index in range(-4, 5):
        x = index*3.24 + 0.28
        rectangle(scene, "Recess", x, 0.62, 2.88, 2.3, "#191E29", -2.9)
        rectangle(scene, "Panel bevel", x, 0.62, 2.88, 0.018, "#242A33", -2.87)
        rectangle(scene, "Steel upright", x-0.37, 0, 0.35, 3.06, "#0C1016", -2.8)
        rectangle(scene, "Steel edge", x-0.395, 0, 0.028, 3.06, "#242A32", -2.7)
        rectangle(scene, "Ceiling bracket", x-0.44, 2.89, 0.51, 0.17, "#0C0E15", -2.6)
    rectangle(scene, "Upper lintel", -14, 2.62, 28, 0.12, "#10141F", -2.91)
    rectangle(scene, "Ceiling shadow", -14, 3.03, 28, 0.8, "#090C13", -2.5)
    rectangle(scene, "Floor surface", -14, -0.28, 28, 0.28, "#0D1118", -1.0)
    rectangle(scene, "Floor edge", -14, -0.02, 28, 0.02, "#44494F", -0.98)
    rectangle(scene, "Floor lip", -14, -0.049, 28, 0.023, "#1C2229", -0.98)


def machine(scene, name, profile, speed, stride, amplitude):
    """Editable EP01 mechanism. Each rotor turns about a separate hub."""
    anchor = profile["camera"][1]
    body = link(scene, name + " · Shredder", None)
    body.empty_display_size = 0.15
    pursuit = RunJump(profile, speed, stride, amplitude) if scene["performance"] == "run_jump" else None
    for f in range(1, scene.frame_end + 1):
        progress = (f-1) / (scene.frame_end-1)
        body.location.x = anchor - 4.16 + 0.92*progress*(1.52 - 0.52*progress)
        if pursuit:
            body.location.x += profile["camera"][0] * pursuit.travel((f-1)*speed/FPS)
        body.keyframe_insert("location", index=0, frame=f)
    linear(body.animation_data.action)
    for x, y, w, h, color, z in (
        (-1.9, 0.02, 2.35, 3.01, "#05070D", -0.86),
        (-1.9, 0.05, 2.31, 2.94, "#373E49", -0.83),
        (-1.9, 0.22, 2.28, 2.55, "#121520", -0.81),
        (-1.9, 0.26, 2.22, 2.48, "#333B47", -0.79),
        (0.26, 0.27, 0.035, 2.43, "#68717F", -0.77),
    ):
        rectangle(scene, "Casing", x, y, w, h, color, z).parent = body
    for y in (0.13, 2.88):
        for x in (-0.42, 0.24):
            disk(scene, "Bolt rim", x, y, 0.117, "#0B101C", -0.71).parent = body
            disk(scene, "Bolt", x, y, 0.076, "#858A9B", -0.69).parent = body
    for row, y in enumerate((0.785, 2.195)):
        for tilt in (-1, 1):
            pivot = (-0.12, y + tilt*0.08)
            mount = (-1.22, y + tilt*0.45)
            for width, color, z in ((0.189, "#06080F", -0.445), (0.148, "#393F4B", -0.441),
                                    (0.062, "#171A23", -0.437)):
                capsule(scene, "Axle brace", pivot, mount, width, color, z).parent = body
        for side, color, z in ((0.49, "#07090E", -0.43), (0.446, "#272B36", -0.425)):
            rectangle(scene, "Bearing plate", -side/2, y-side/2, side, side, color, z).parent = body
        axle = link(scene, f"Axle {row+1}", None)
        axle.parent = body
        axle.empty_display_size = 0.08
        axle.location = (0, y, 0)
        for frame in range(1, scene.frame_end + 1):
            t = (frame - 1)*speed / FPS
            axle.rotation_euler.z = (1-2*row) * (3.5*t + 0.85*t*t)
            axle.keyframe_insert("rotation_euler", index=2, frame=frame)
        linear(axle.animation_data.action)
        for index in range(9):
            angle = index * 2*pi/9
            for delta, color, z in ((0.015, "#050812", -0.65), (0, "#A2A8B7", -0.63)):
                points = []
                for radius, offset in ((0.42, -0.31), (0.51, -0.27), (0.585, -0.16),
                                       (0.635, -0.04), (0.675, 0.17), (0.61, 0.066),
                                       (0.557, 0.035), (0.47, 0.065), (0.40, 0.18)):
                    a = angle + (1-2*row)*offset
                    points.append(((radius+delta)*cos(a), (radius+delta)*sin(a)))
                polygon(scene, "Cutter", points, color, z).parent = axle
        for i, (diameter, color) in enumerate(((1.03, "#05070C"), (0.98, "#292F3B"),
                (0.89, "#131822"), (0.55, "#070B14"), (0.49, "#353D4D"),
                (0.36, "#05080E"), (0.31, "#A6ADBA"), (0.285, "#555D6A"))):
            depth = -0.59+0.012*i if i < 5 else -0.41+0.01*(i-5)
            disk(scene, "Hub", 0, 0, diameter, color, depth).parent = axle
        for bolt in range(4):
            a = (bolt+0.5)*pi/2
            disk(scene, "Hub screw", 0.254*cos(a), y+0.254*sin(a), 0.044, "#979FAC", -0.385).parent = body
        rectangle(scene, "Spindle mark", 0, -0.021, 0.14, 0.042, "#CAD0DC", -0.38).parent = axle


def bone_data(arm, name, head, tail, collection, parent=None, deform=False):
    bone = arm.edit_bones.new(name)
    bone.head = (*head, 0)
    bone.tail = (*tail, 0)
    bone.parent = parent
    bone.use_connect = parent is not None and (parent.tail - bone.head).length < 0.0001
    bone.use_deform = deform
    collection.assign(bone)
    return bone


def chain_names(kind, side):
    return f"FK_{kind}_upper.{side}", f"FK_{kind}_lower.{side}"


def aim_point(start, end, lengths, flip):
    a, b = lengths
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = sqrt(dx*dx + dy*dy)
    along = (length*length + a*a - b*b) / (2*length)
    off = flip * sqrt(a*a - along*along)
    return (start[0] + (along*dx - off*dy)/length, start[1] + (along*dy + off*dx)/length)


@dataclass
class Character:
    scene: object
    rig: object
    camera: object
    prop: object
    profile: dict


def build_rig(scene, name, profile):
    arm = bpy.data.armatures.new(name + " Skeleton")
    rig = link(scene, name + " Rig", arm)
    rig.show_in_front = True
    arm.display_type = "STICK"
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    main = arm.collections.new("Body")
    handles = arm.collections.new("IK Targets")
    fk = arm.collections.new("FK Chains")
    pole_collection = arm.collections.new("IK Poles")
    root = bone_data(arm, "CTRL_Root", (0, 0), (0, 0.20), main)
    hip = (0, profile["hip"])
    pelvis = bone_data(arm, "CTRL_Pelvis", hip, (0, hip[1]+0.13), main, root)
    shoulder = (0, hip[1] + profile["torso"])
    torso = bone_data(arm, "CTRL_Torso", hip, shoulder, main, pelvis, deform=True)
    head = (0, shoulder[1] + profile["neck"])
    bone_data(arm, "CTRL_Head", shoulder, head, main, torso, deform=True)
    positions = {}
    for side in FEET:
        sign = 1 if side == "near" else -1
        for kind, anchor, goal, parent, bend in (
            ("leg", hip, (sign*0.11, profile["stroke"]/2), pelvis, 1),
            ("arm", shoulder, (0.13, shoulder[1]-0.40), torso, -1),
        ):
            upper_name, lower_name = chain_names(kind, side)
            joint = aim_point(anchor, goal, profile[kind], bend)
            upper = bone_data(arm, upper_name, anchor, joint, fk, parent, deform=True)
            bone_data(arm, lower_name, joint, goal, fk, upper, deform=True)
            pole_x = (0.93 if kind == "leg" else -0.88)
            pole = (pole_x, (anchor[1] + goal[1]) / 2)
            bone_data(arm, f"CTRL_{kind}_target.{side}", goal, (goal[0], goal[1]+0.16), handles)
            bone_data(arm, f"CTRL_{kind}_pole.{side}", pole, (pole[0], pole[1]+0.14), pole_collection)
            positions[kind, side] = (anchor, joint, goal)
    bpy.ops.object.mode_set(mode="OBJECT")
    fk.is_visible = False
    pole_collection.is_visible = False
    for bone in rig.pose.bones:
        bone.rotation_mode = "XYZ"
        bone.lock_location = (False, False, True)
        bone.lock_rotation = (True, True, False)
        bone.lock_scale = (True, True, True)
    for side in FEET:
        for kind in ("leg", "arm"):
            upper, lower = (rig.pose.bones[n] for n in chain_names(kind, side))
            for part in (upper, lower):
                part.lock_ik_x = True
                part.lock_ik_y = True
                part.ik_stretch = 0.0
            ik = lower.constraints.new("IK")
            ik.name = "Two-bone contact IK"
            ik.target = rig
            ik.subtarget = f"CTRL_{kind}_target.{side}"
            ik.pole_target = rig
            ik.pole_subtarget = f"CTRL_{kind}_pole.{side}"
            ik.pole_angle = pi if kind == "leg" else 0
            ik.chain_count = 2
            ik.use_stretch = False
            ik.iterations = 80
            setting = f"IK_{kind}_{side}"
            rig[setting] = 1.0
            rig.id_properties_ui(setting).update(min=0.0, max=1.0, description="1 uses IK target. 0 uses FK bone rotations.")
            driver = ik.driver_add("influence").driver
            driver.type = "AVERAGE"
            variable = driver.variables.new()
            variable.type = "SINGLE_PROP"
            variable.targets[0].id = rig
            variable.targets[0].data_path = f'["{setting}"]'
    thickness = profile["stroke"]
    for side in FEET:
        layer = -0.33 if side == "far" else 0.08
        color = profile["far"] if side == "far" else profile["color"]
        for kind, dz in (("leg", 0), ("arm", 0.045)):
            start, joint, end = positions[kind, side]
            for index, (a, b, bone) in enumerate(zip((start, joint), (joint, end), chain_names(kind, side))):
                obj = capsule(scene, bone, a, b, thickness, color, layer + dz + index*0.004)
                bind(obj, rig, bone)
    obj = capsule(scene, "Torso", hip, shoulder, thickness, profile["color"], 0.0)
    bind(obj, rig, "CTRL_Torso")
    # The circular head floats just clear of the neck cap, as in the V5 reference.
    obj = disk(scene, "Head", *head, 2*profile["head"], profile["color"], 0.21)
    bind(obj, rig, "CTRL_Head")
    rig["profile"] = name
    rig["facing"] = "+X in the authored motion"
    return rig


def create_slider(scene, profile, stride):
    push = profile.get("push")
    if not push:
        return None
    height = push["wrist_y"]
    start = stride * profile["advance"]["distance"]
    rectangle(scene, "Slider rail", start+0.26, height-0.14, 1.39, 0.035, "#566170", -0.53)
    rectangle(scene, "Slider mount left", start+0.43, 0, 0.048, height-0.14, "#333E4C", -0.56)
    rectangle(scene, "Slider mount right", start+1.47, 0, 0.048, height-0.14, "#333E4C", -0.56)
    slider = link(scene, "Slider · contact face at local X=0", None)
    slider.empty_display_size = 0.12
    body = rectangle(scene, "Slider body", 0, height-0.113, 0.28, 0.226, "#748191", 0.24)
    body.parent = slider
    inset = rectangle(scene, "Slider recess", 0.034, height-0.078, 0.216, 0.156, "#3F4A59", 0.247)
    inset.parent = slider
    return slider


def key_position(pose_bone, point, frame):
    delta = Vector((*point, 0)) - pose_bone.bone.head_local
    pose_bone.location = pose_bone.bone.matrix_local.to_3x3().inverted() @ delta
    pose_bone.keyframe_insert("location", frame=frame, group=pose_bone.name)


def key_y(pose_bone, dy, frame):
    pose_bone.location = (0, dy, 0)
    pose_bone.keyframe_insert("location", frame=frame, group=pose_bone.name)


def key_rotate(pose_bone, angle, frame):
    pose_bone.rotation_euler.z = angle * pi / 180
    pose_bone.keyframe_insert("rotation_euler", index=2, frame=frame, group=pose_bone.name)


def linear(action):
    for curve in action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def write_action(character, mode, speed, stride, amplitude):
    profile = character.profile
    if mode in JUMPS:
        motion = JUMPS[mode](profile, speed, stride, amplitude)
    else:
        motion = Motion(profile, speed=speed, stride=stride, amplitude=amplitude, mode=mode)
    rig = character.rig
    action = bpy.data.actions.new(f"{rig['profile']} · {mode.title()}")
    action.use_fake_user = True
    action.asset_mark()
    action.asset_data.description = "Pose controls in metres, 60 fps. Contact uses planar IK."
    rig.animation_data_create().action = action
    body = rig.pose.bones
    duration = {
        "demo": round(FRAMES/speed),
        "jump": round(JUMP_FRAMES/speed),
        "run_jump": round(RUN_FRAMES/speed),
        "advance": round((profile["advance"]["end"] + 0.35)*FPS/speed),
        "retreat": round((profile["retreat"]["end"] - profile["retreat"]["start"] + 0.64)*FPS/speed),
        "idle": FPS,
    }[mode]
    for frame in range(1, duration+1):
        pose = motion.sample((frame - 1) / FPS)
        key_position(body["CTRL_Root"], (pose["root"], 0.0), frame)
        key_y(body["CTRL_Pelvis"], pose["hip"] - profile["hip"], frame)
        key_rotate(body["CTRL_Torso"], -pose["lean"], frame)
        key_rotate(body["CTRL_Head"], pose["lean"] - pose["head_tilt"], frame)
        angle = pose["lean"] * pi / 180
        sx = pose["root"] + profile["torso"] * sin(angle)
        sy = pose["hip"] + profile["torso"] * cos(angle)
        # Place each pole on a consistent side of its own moving chain.
        # A fixed world-space pole can cross the chain when an arm goes overhead.
        for side in FEET:
            x, lift, _ = pose["feet"][side]
            key_position(body[f"CTRL_leg_target.{side}"], (x, lift+profile["stroke"]/2), frame)
            dy = lift + profile["stroke"]/2 - pose["hip"]
            leg_pole = (pose["root"] - 2*dy, pose["hip"] + 2*(x-pose["root"]))
            key_position(body[f"CTRL_leg_pole.{side}"], leg_pole, frame)
            x, y = pose["hands"][side]
            key_position(body[f"CTRL_arm_target.{side}"], (x, y), frame)
            arm_pole = (sx + 2*(y-sy), sy - 2*(x-sx))
            key_position(body[f"CTRL_arm_pole.{side}"], arm_pole, frame)
        if mode == character.scene["performance"]:
            tracking, anchor = profile["camera"]
            camera = character.camera
            camera.location.x = anchor + tracking * pose["root"]
            camera.keyframe_insert("location", index=0, frame=frame)
            if character.prop:
                character.prop.location.x = pose["prop"]
                character.prop.keyframe_insert("location", index=0, frame=frame)
    linear(action)
    return action


def build_character(name, height, scale, speed, stride, amplitude, performance):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    camera = configure(scene, 1080, height, scale)
    scene["performance"] = performance
    scene.frame_end = round({"jump": JUMP_FRAMES, "demo": FRAMES, "run_jump": RUN_FRAMES}[performance]/speed)
    profile = PROFILES[name]
    set_dressing(scene)
    machine(scene, name, profile, speed, stride, amplitude)
    rig = build_rig(scene, name, profile)
    slider = create_slider(scene, profile, stride) if performance == "demo" else None
    character = Character(scene, rig, camera, slider, profile)
    modes = ["idle", "advance", "retreat", "demo", *JUMPS]
    modes.remove(performance)
    for mode in [*modes, performance]:
        write_action(character, mode, speed, stride, amplitude)
    for obj in (camera, character.prop):
        if obj is not None:
            linear(obj.animation_data.action)
    if performance in JUMPS:
        jump = JUMPS[performance](profile, speed, stride, amplitude)
        markers = {"Takeoff": jump.takeoff, "Land": jump.touch, "Recover": jump.touch + profile["jump"]["settle"]}
    else:
        markers = {"Forward": profile["advance"]["start"], "Brake": profile["advance"]["end"],
                   "Backward": profile["retreat"]["start"]}
    for label, time in markers.items():
        scene.timeline_markers.new(label, frame=1+round(time*FPS/speed))
    scene.frame_set(1)
    return character


def render(scene, path, frame):
    scene.render.filepath = str(path)
    scene.frame_set(frame)
    bpy.ops.render.render(write_still=True, scene=scene.name)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--render", choices=("none", "stills", "clip"), default="stills")
    parser.add_argument("--performance", choices=("demo", *JUMPS), default="demo")
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--lane", choices=tuple(PROFILES))
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--stride", type=float, default=1.0)
    parser.add_argument("--amplitude", type=float, default=1.0)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def main():
    from verify import verify_blender, verify_jump

    args = arguments()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    original = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    views = {
        name: build_character(name, height, args.scale, args.speed, args.stride, args.amplitude, args.performance)
        for name, height in zip(PROFILES, LANE_HEIGHTS)
    }
    bpy.context.window.scene = views["Madness"].scene
    bpy.data.scenes.remove(original)
    settings = (args.speed, args.stride, args.amplitude)
    report = verify_jump(views, settings) if args.performance in JUMPS else verify_blender(views, settings)
    # Keep the reflected light registered to the machine as each camera moves.
    report["axle_px"] = {}
    for name, character in views.items():
        scene = character.scene
        machine_body = scene.objects[name + " · Shredder"]
        positions = []
        for frame in range(1, scene.frame_end+1):
            scene.frame_set(frame)
            x = 540 + (machine_body.location.x - scene.camera.location.x)*1080/scene.camera.data.ortho_scale
            positions.append(round(x))
        report["axle_px"][name] = positions
        scene.frame_set(42)
    report["performance"] = args.performance
    samples = {"jump": (1, 18, 42, 59, 81, 112, 144), "demo": (1, 46, 87, 143, 181, 224),
               "run_jump": (15, 60, 89, 110, 128, 154, 185)}
    report["stills"] = sorted({min(views["Madness"].scene.frame_end, round(f / args.speed))
                               for f in samples[args.performance]})
    report.update({
        "blender": bpy.app.version_string, "commit": os.environ.get("GITHUB_SHA"),
        "run": os.environ.get("GITHUB_RUN_ID"), "scale": args.scale,
        "speed": args.speed, "stride": args.stride, "amplitude": args.amplitude,
    })
    (out / "rig-qa.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.lane is None:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    space = area.spaces.active
                    space.region_3d.view_perspective = "CAMERA"
                    space.shading.light = "FLAT"
                    space.shading.color_type = "OBJECT"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f"Kay_V5_{args.performance}.blend"), compress=True)
    if args.render == "none":
        return
    for name, character in views.items():
        if args.lane is not None and args.lane != name:
            continue
        lane_dir = out / name.lower()
        lane_dir.mkdir(exist_ok=True)
        if args.render == "stills":
            for frame in report["stills"]:
                render(character.scene, lane_dir / f"frame-{frame:04d}.png", frame)
        if args.render == "clip":
            character.scene.render.filepath = str(lane_dir / "frame-")
            bpy.ops.render.render(animation=True, scene=character.scene.name)


if __name__ == "__main__":
    main()
