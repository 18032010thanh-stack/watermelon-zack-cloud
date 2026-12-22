"""Add episode models and original screen graphics to the pinned Bounce renderer."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
AUTHOR = Path(os.environ["SHORTS_AUTHOR"]).resolve()
NATIVE = AUTHOR / "bounce/render/blender_render.py"
sys.path[:0] = [str(NATIVE.parent), str(AUTHOR / "blender")]
import sets

args = sys.argv[sys.argv.index("--") + 1:]
with open(args[0], encoding="utf-8") as stream:
    DATA = json.load(stream)
FPS = DATA["fps"]


def model(asset, label, span):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(HERE / "assets" / (asset + ".glb")))
    objects = set(bpy.context.scene.objects) - before
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(v) for obj in objects if obj.type == "MESH" for v in obj.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    anchor = Vector(((lo.x+hi.x)*.5, (lo.y+hi.y)*.5, lo.z))
    carrier = bpy.data.objects.new(label, None)
    bpy.context.scene.collection.objects.link(carrier)
    scale = span / max(hi - lo)
    for obj in sorted(objects, key=lambda x: x.name):
        if obj.type == "MESH" and asset.startswith("furniture"):
            for mat in obj.data.materials:
                mat.use_backface_culling = False
                shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                shader.inputs["Emission Color"].default_value = shader.inputs["Base Color"].default_value
                shader.inputs["Emission Strength"].default_value = .13
        if obj.parent not in objects:
            world = obj.matrix_world.copy()
            world.translation -= anchor
            obj.parent = carrier
            obj.matrix_world = world
    carrier.scale = (scale,) * 3
    return carrier


def interpolate(table, t):
    if t <= table[0][0]:
        return table[0][1]
    for (a, left), (b, right) in zip(table, table[1:]):
        if t <= b:
            u = (t-a)/(b-a)
            return [x+(y-x)*u for x,y in zip(left,right)]
    return table[-1][1]


def robot_pose(name, spec, time):
    x,y,action = spec
    beat = math.sin(time * 2*math.pi/.455)
    ripple = (beat if action == "dance" else .43*beat if action == "stutter" else .1*beat)
    if action == "dance":
        x += .14*math.sin(time*math.pi/.455)
    offsets = {"body": (0,0,1.04), "head": (0,0,2.5), "arm_left": (-1.02,0,1.5),
               "arm_right": (1.02,0,1.5), "foot_left": (-.46,0,.03), "foot_right": (.46,0,.03)}
    dx,dy,z = offsets[name]
    if action == "drop" and name == "arm_left" and time >= .95:
        u = min((time-.95)/.54,1)
        return ((x+dx-u*.48,y+dy+.29*u,z*(1-u*u)+.03), (0,-79*u,-21*u))
    if action == "repair" and name == "arm_left":
        u = min(1,max(0,(time-.72)/1.06))
        return ((x+dx-.48*(1-u),y+dy+.29*(1-u),.03+(z-.03)*u), (0,-79*(1-u),-21*(1-u)))
    side = -1 if name.endswith("left") else 1
    degrees = ripple * (26*side if name.startswith("arm") else 6)
    if name.startswith("arm") and action == "stutter":
        degrees = 0 if side == -1 else 17*beat
    if action == "dance":
        z += max(0,.22*beat) if not name.startswith("foot") else max(0,.17*beat*side)
    return ((x+dx,y+dy,z), (degrees, -degrees*.65, degrees*.33))


def add_eyes(head):
    eye = sets.mat("ink eyes", "#181420", .7)
    lid = sets.mat("peach face strip", "#e8aa73", .6)
    for name, pos, size, mat in [
        ("Face strip",(0,.496,.53),(.82,.03,.43),lid),
        ("Eye L",(-.185,.525,.58),(.10,.022,.16),eye),
        ("Eye R",(.185,.525,.58),(.10,.022,.16),eye),
        ("Smile",(0,.526,.43),(.20,.023,.048),eye),
    ]:
        unit = head.scale.x
        obj = sets.box(name, (0,0,0), tuple(v/unit for v in size), mat, bevel=.012/unit)
        obj.parent = head
        obj.location = tuple(v/unit for v in pos)


def objects_for_scene():
    props = []
    named = {}
    for spec in DATA.get("short_props", []):
        obj = model(spec["asset"], spec["name"], spec["span"])
        named[spec["name"]] = obj
        if "hue" in spec:
            for child in obj.children_recursive:
                if child.type != "MESH" or child.name.lower().startswith("wheel"):
                    continue
                for slot in child.material_slots:
                    slot.material = slot.material.copy()
                    tree = slot.material.node_tree
                    base = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED").inputs["Base Color"]
                    if base.is_linked:
                        color = tree.nodes.new("ShaderNodeHueSaturation")
                        color.inputs["Hue"].default_value = spec["hue"]
                        tree.links.new(base.links[0].from_socket, color.inputs["Color"])
                        tree.links.new(color.outputs["Color"], base)
        wheels = [(child,child.rotation_euler.x) for child in obj.children_recursive
                  if child.type == "MESH" and child.name.lower().startswith("wheel")]
        for wheel,_ in wheels:
            if wheel.name.lower().startswith(spec.get("hide_wheel","__none__")):
                wheel.hide_render = True
        props.append((obj,spec,wheels))
        if spec.get("robot") and spec["name"] == "head":
            add_eyes(obj)
    for obj,spec,wheels in props:
        if spec.get("parent"):
            obj.parent = named[spec["parent"]]
    return props


def emissive(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    light = nodes.new("ShaderNodeEmission")
    light.inputs[0].default_value = (*color,1)
    mat.node_tree.links.new(light.outputs[0],output.inputs[0])
    return mat


def overlay(scene):
    cam = scene.camera
    rows = []
    half_height = 2.6*math.tan(math.radians(DATA["frames"][0]["cam"]["fov"])/2)
    half_width = half_height*(9/16)
    ink = emissive("indigo ink", (.018,.028,.055))
    white = emissive("paper", (.94,.96,1))
    aqua = emissive("mint", (.22,.94,.65))
    red = emissive("subscribe coral", (.95,.038,.055))
    screen = emissive("phone screen", (.96,.87,.75))
    track = emissive("progress track", (.60,.49,.41))

    def panel(name,x,y,w,h,material,depth=0):
        body = bpy.data.meshes.new(name)
        body.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)])
        body.materials.append(material)
        obj = bpy.data.objects.new(name,body)
        scene.collection.objects.link(obj)
        obj.parent = cam
        obj.location = (x*half_width,y*half_height,-2.6+depth)
        return obj

    def text(body,x,y,size,material,depth=.02):
        curve = bpy.data.curves.new("Screen text",type="FONT")
        curve.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",check_existing=True)
        curve.body,curve.align_x,curve.align_y = body,"CENTER","CENTER"
        curve.size = size*half_height
        curve.materials.append(material)
        obj = bpy.data.objects.new(body or "Counter",curve)
        scene.collection.objects.link(obj)
        obj.parent = cam
        obj.location = (x*half_width,y*half_height,-2.6+depth)
        return obj

    def ring(x, y, size, depth):
        segments = 60
        vertices = []
        for index in range(segments):
            angle = math.pi / 2 - index * math.tau / segments
            for radius in (size, size - .014):
                vertices.append((radius*math.cos(angle)*half_height, radius*math.sin(angle)*half_height, 0))
        faces = [(2*i, (2*i+2)%(2*segments), (2*i+3)%(2*segments), 2*i+1)
                 for i in range(segments)]
        mesh = bpy.data.meshes.new("Subscriber progress")
        mesh.from_pydata(vertices, [], faces)
        mesh.materials.append(track)
        mesh.materials.append(red)
        obj = bpy.data.objects.new("Subscriber progress", mesh)
        scene.collection.objects.link(obj)
        obj.parent = cam
        obj.location = (x*half_width,y*half_height,-2.6+depth)
        return obj

    def pointer():
        points = [(-.025,.010),(-.025,.086),(-.006,.101),(.014,.085),(.014,.024),
                  (.035,.030),(.055,.014),(.061,-.025),(.039,-.070),
                  (-.019,-.070),(-.058,-.018),(-.055,.001),(-.039,.012)]
        result = []
        for label, scale, material, depth in (
            ("Pointer outline",1.16,ink,.076),("Pointer",1,white,.078)
        ):
            mesh = bpy.data.meshes.new(label)
            mesh.from_pydata([(x*scale*half_height,y*scale*half_height,0) for x,y in points], [],
                             [tuple(range(len(points)-1,-1,-1))])
            mesh.materials.append(material)
            obj = bpy.data.objects.new(label, mesh)
            scene.collection.objects.link(obj)
            obj.parent = cam
            obj.location = (.35*half_width,-.665*half_height,-2.6+depth)
            result.append(obj)
        return result

    for spec in DATA.get("graphics",[]):
        kind = spec["kind"]
        value = spec["text"]
        dynamic = None
        if kind == "title":
            items = [panel("Title band",0,.79,1.82*half_width,.13*half_height,ink),
                     text(value,0,.79,.070,white)]
        elif kind == "duel":
            items = [panel("GAX counter",-.47,-.61,.86*half_width,.29*half_height,ink),
                     panel("Rival counter",.47,-.61,.86*half_width,.29*half_height,ink),
                     text("GAX",-.47,-.55,.078,aqua),text("RIVAL",.47,-.55,.078,white),
                     text(value,-.47,-.67,.112,white),text(spec["detail"],.47,-.67,.112,white)]
        elif kind == "count":
            items = [panel("Subscriber card",0,.67,1.76*half_width,.35*half_height,ink),
                     text("GAX  /  SUBSCRIBERS",0,.77,.067,aqua),
                     text(value,0,.62,.155,white)]
        elif kind == "load":
            number = text("0%",.55,.13,.070,ink,.037)
            progress = ring(.55,.13,.104,.032)
            items = [panel("Phone bezel",.55,.24,.75*half_width,.72*half_height,ink),
                     panel("Phone screen",.55,.24,.67*half_width,.66*half_height,screen,.015),
                     panel("Camera notch",.55,.53,.24*half_width,.018*half_height,ink,.025),
                     text("GAX",.55,.398,.075,ink,.035),
                     text("SUBSCRIBERS",.55,.33,.042,ink,.035), number, progress]
            dynamic = (number, progress)
        elif kind == "cta":
            bar = panel("Subscribe timer fill",0,-.738,.86*half_width,.016*half_height,aqua,.050)
            click = pointer()
            items = [panel("Subscribe border",0,-.60,1.45*half_width,.187*half_height,white,.033),
                     panel("Subscribe",0,-.60,1.42*half_width,.167*half_height,red,.035),
                     text("▶  SUBSCRIBE",0,-.60,.096,white,.055),
                     panel("Subscribe timer",0,-.738,.86*half_width,.016*half_height,ink,.035),
                     text("↓",0,-.805,.097,white,.055), bar, *click]
            dynamic = (bar, click, half_width, half_height)
        else:
            raise ValueError(f"Unknown graphic: {kind}")
        rows.append((spec,items,dynamic))
    return rows


original_build = sets.build


def build(name, scene, look):
    result = original_build(name, scene, look)
    props = objects_for_scene()
    if DATA.get("stage_dressing"):
        curtain = sets.mat("Evening blue stage backing", "#172343", .77)
        trim = sets.mat("Stage frame accents", "#5467aa", .53)
        sets.box("Portable stage back wall", (0,-2.18,2.65), (10.6,.14,5.3), curtain)
        for x in (-4.9,-2.45,0,2.45,4.9):
            sets.box("Backdrop folds", (x,-2.08,2.65), (.06,.04,5.28), trim)
        for x, yaw in ((-4.8,-22),(4.8,22)):
            light = model("stage/spotlight", "Stage spotlight", 1.1)
            light.location = (x,-1.75,.05)
            light.rotation_euler.z = math.radians(yaw)
    cards = overlay(scene)

    def update(current_scene, *_):
        t = (current_scene.frame_current-1)/FPS
        for obj,spec,wheels in props:
            if "robot" in spec:
                pos,angles = robot_pose(spec["name"],spec["robot"],t)
            else:
                pos = interpolate(spec["poses"],t)
                angles = interpolate(spec["angles"],t) if spec.get("angles") else (0,0,0)
            obj.location = pos
            obj.rotation_euler = tuple(math.radians(degree) for degree in angles)
            rolling = spec.get("rolling")
            if rolling:
                a,b,speed = rolling
                turn = max(0,min(t,b)-a)*speed
                for wheel,original in wheels:
                    wheel.rotation_euler.x = original + turn
        for spec,objects,dynamic in cards:
            visible = spec["start"] <= t < spec["end"]
            for obj in objects:
                obj.hide_render = not visible
            if spec["kind"] == "load":
                number, progress = dynamic
                percent = min(99, max(0, round(t*121)))
                number.data.body = f"{percent}%"
                filled = round(len(progress.data.polygons)*percent/100)
                for polygon in progress.data.polygons:
                    polygon.material_index = int(polygon.index < filled)
            elif spec["kind"] == "cta":
                bar, click, half_width, half_height = dynamic
                elapsed = max(0, t-spec["start"])
                fraction = min(1, elapsed/(spec["end"]-spec["start"]))
                bar.scale.x = max(.01, fraction)
                bar.location.x = .43*half_width*(fraction-1)
                for obj in click:
                    obj.hide_render = not visible or elapsed < .36
                    obj.location.y = (-.665+.035*max(0, 1-abs(elapsed-.70)/.22))*half_height

    bpy.app.handlers.frame_change_pre.append(update)
    update(scene)
    return result


sets.build = build
source = NATIVE.read_text()
# Lightweight local smoke tests use the same mesh and keyframes without the 5.x node API.
if bpy.app.version < (5,0,0):
    source = source.replace("build_compositor(LOOK)", "None")
    source = source.replace('scene.render.engine = "BLENDER_EEVEE"', 'scene.render.engine = "BLENDER_EEVEE_NEXT"')
exec(compile(source,str(NATIVE),"exec"),{"__file__":str(NATIVE),"__name__":"__shorts_native__"})
