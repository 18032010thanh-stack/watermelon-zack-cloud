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

PROFILES = json.loads((HERE / "profiles.json").read_text())
LANE_HEIGHTS = (379, 377, 375, 378)
LATO = Path("/usr/share/fonts/truetype/lato/Lato-Heavy.ttf")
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


def text(scene, camera, name, value, x, y, size, color):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = value
    curve.size = size
    if LATO.is_file():
        curve.font = bpy.data.fonts.get("Lato Heavy") or bpy.data.fonts.load(str(LATO))
    obj = link(scene, name, curve)
    obj.parent = camera
    obj.location = (x, y, -19.0)
    obj.color = rgba(color)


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
    rectangle(scene, "Room · dark background", -20, -0.24, 40, 4.1, "#141922", -3)
    rectangle(scene, "Room · ceiling band", -20, 2.92, 40, 1.0, "#0E1117", -2.7)
    for index in range(-7, 8):
        x = 2.68 * index + 0.48
        rectangle(scene, f"Wall panel {index}", x, 0.045, 2.47, 2.70, "#181E29", -2.8)
        rectangle(scene, f"Wall panel inset {index}", x+0.065, 0.39, 2.33, 2.24, "#1B222D", -2.75)
        rectangle(scene, f"Wall seam {index}", x-0.025, 0.00, 0.032, 2.75, "#27313D", -2.65)
    rectangle(scene, "Floor surface", -20, -0.24, 40, 0.24, "#11151D", -1.0)
    rectangle(scene, "Floor contact edge", -20, -0.020, 40, 0.021, "#58616E", -0.98)
    rectangle(scene, "Floor lower edge", -20, -0.046, 40, 0.016, "#232B37", -0.98)


def camera_overlay(scene, camera, height, name, color):
    def attached(obj):
        obj.parent = camera
        return obj
    edge = height / 200
    attached(rectangle(scene, "Left mask", -5.41, -edge, 0.55, 2*edge, "#0D0F13", -18.98))
    attached(rectangle(scene, "Right mask", 4.86, -edge, 0.55, 2*edge, "#0D0F13", -18.98))
    attached(rectangle(scene, "Lane label band", -4.86, edge-0.42, 9.72, 0.42, "#0D1016", -19.05))
    attached(disk(scene, "Lane dot", -4.60, edge-0.25, 0.125, color, -18.95))
    text(scene, camera, "Lane label", name.upper(), -4.43, edge-0.36, 0.47, color)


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
    motion = Motion(profile, speed=speed, stride=stride, amplitude=amplitude, mode=mode)
    rig = character.rig
    action = bpy.data.actions.new(f"{rig['profile']} · {mode.title()}")
    action.use_fake_user = True
    action.asset_mark()
    action.asset_data.description = "Pose controls in metres, 60 fps. Contact uses planar IK."
    rig.animation_data_create().action = action
    body = rig.pose.bones
    duration = character.scene.frame_end if mode == "demo" else {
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
        for side in FEET:
            x, lift, _ = pose["feet"][side]
            key_position(body[f"CTRL_leg_target.{side}"], (x, lift+profile["stroke"]/2), frame)
            key_position(body[f"CTRL_leg_pole.{side}"], (pose["root"]+1.10, 0.41), frame)
            x, y = pose["hands"][side]
            key_position(body[f"CTRL_arm_target.{side}"], (x, y), frame)
            key_position(body[f"CTRL_arm_pole.{side}"], (pose["root"]-0.96, y+0.17), frame)
        if mode == "demo":
            tracking, anchor = profile["camera"]
            camera = character.camera
            camera.location.x = anchor + tracking * pose["root"]
            camera.keyframe_insert("location", index=0, frame=frame)
            if character.prop:
                character.prop.location.x = pose["prop"]
                character.prop.keyframe_insert("location", index=0, frame=frame)
    linear(action)
    return action


def build_character(name, height, scale, speed, stride, amplitude):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    camera = configure(scene, 1080, height, scale)
    scene.frame_end = round(FRAMES/speed)
    profile = PROFILES[name]
    set_dressing(scene)
    camera_overlay(scene, camera, height, name, profile["color"])
    rig = build_rig(scene, name, profile)
    character = Character(scene, rig, camera, create_slider(scene, profile, stride), profile)
    for mode in ("idle", "advance", "retreat", "demo"):
        write_action(character, mode, speed, stride, amplitude)
    for obj in (camera, character.prop):
        if obj is not None:
            linear(obj.animation_data.action)
    scene.timeline_markers.new("Forward", frame=1+round(profile["advance"]["start"]*FPS/speed))
    scene.timeline_markers.new("Brake / Hold", frame=1+round(profile["advance"]["end"]*FPS/speed))
    scene.timeline_markers.new("Backward", frame=1+round(profile["retreat"]["start"]*FPS/speed))
    scene.frame_set(1)
    return character


def build_bars(scale):
    header = bpy.data.scenes.new("Header")
    camera = configure(header, 1080, 205, scale)
    camera.location.y = 0
    for index in range(41):
        c = round(12+7*(40-index)/40)
        rectangle(header, "Header gradient", -5.4, -1.025+index*0.05, 10.8, 0.05, f"#{c:02x}{c+1:02x}{c+3:02x}", -0.2)
    rectangle(header, "Accent", -5.10, -0.75, 0.06, 1.50, "#FF9147", 0)
    rectangle(header, "Header bottom edge", -5.4, -1.025, 10.8, 0.022, "#2A2D35", 0)
    text(header, camera, "Series title", "KAY SERIES", -4.90, 0.06, 0.90, "#FF9147")
    text(header, camera, "Study subtitle", "RIG & MOTION STUDY", -4.88, -0.52, 0.32, "#EDEDF0")
    footer = bpy.data.scenes.new("Footer")
    configure(footer, 1080, 200, scale)
    return header, footer


def render(scene, path, frame):
    scene.render.filepath = str(path)
    scene.frame_set(frame)
    bpy.ops.render.render(write_still=True, scene=scene.name)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--render", choices=("none", "stills", "clip"), default="stills")
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--lane", choices=tuple(PROFILES))
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--stride", type=float, default=1.0)
    parser.add_argument("--amplitude", type=float, default=1.0)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def main():
    from verify import verify_blender

    args = arguments()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    original = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    views = {
        name: build_character(name, height, args.scale, args.speed, args.stride, args.amplitude)
        for name, height in zip(PROFILES, LANE_HEIGHTS)
    }
    header, footer = build_bars(args.scale)
    bpy.context.window.scene = views["Madness"].scene
    bpy.data.scenes.remove(original)
    settings = (args.speed, args.stride, args.amplitude)
    report = verify_blender(views, settings)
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
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "Kay_V5_P1.blend"), compress=True)
    if args.render == "none":
        return
    if args.lane is None:
        render(header, out / "header.png", 1)
        render(footer, out / "footer.png", 1)
    for name, character in views.items():
        if args.lane is not None and args.lane != name:
            continue
        lane_dir = out / name.lower()
        lane_dir.mkdir(exist_ok=True)
        for frame in (1, 46, 87, 143, 181, 224):
            render(character.scene, lane_dir / f"still-{frame:03d}.png", frame)
        if args.render == "clip":
            character.scene.render.filepath = str(lane_dir / "frame-")
            bpy.ops.render.render(animation=True, scene=character.scene.name)


if __name__ == "__main__":
    main()
