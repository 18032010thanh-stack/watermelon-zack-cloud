"""Story-neutral apartment furniture and reversible room install, in author studs.

Furniture follows the MIT Town Story Engine bed/dining set proportions and uses
its Kit, material and stock prop builders. Native map walls remain separate.
"""
import math

import bpy
import proplib
import sets as S
import sets_school as K

ROOMS = ("bedroom", "study", "kitchen", "dining", "living")
WOOD, METAL, LIGHT, SAGE, TEAL = "#684d38", "#45474e", "#e5e1d4", "#698879", "#355d6b"
PROP_IDS = ("controller", "mug", "lamp", "lamp_broken", "night_light",
            "console", "remote", "homework", "door_leaf", "plate_stack")
CREATURES = ("gatekeeper", "cootie")


def anchor(parent, name, location):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = location
    obj.empty_display_type = "ARROWS"
    obj.empty_display_size = 0.27
    return obj


def stock(parent, prop, loc, yaw=0):
    obj = proplib.build(prop, parent=parent)
    obj.location = loc
    obj.rotation_euler.z = math.radians(yaw)
    return obj


def table(k, x, y, w, d):
    k.box((w, d, 0.28), (x, y, 3.05), WOOD)
    for xoff in (-w/2 + 0.32, w/2 - 0.32):
        for yoff in (-d/2 + 0.30, d/2 - 0.30):
            k.box((0.42, 0.42, 2.91), (x+xoff, y+yoff, 1.45), WOOD)


def chair(k, x, y):
    k.box((2.05, 2.1, 0.28), (x, y, 1.49), SAGE)
    k.box((2.0, 0.25, 2.35), (x, y+0.95, 2.37), WOOD)
    for xoff in (-0.83, 0.83):
        for yoff in (-0.82, 0.82):
            k.box((0.28, 0.28, 1.36), (x+xoff, y+yoff, 0.68), WOOD)
    mark = anchor(k.root, "SeatContact", (x, y - 0.11, 1.63))
    mark.rotation_euler.z = math.pi


def bedroom(k):
    # Adapted from sets_school.py bedroom.left(): compact frame, mattress, blanket, pillow.
    k.box((5.65, 8.7, 1.5), (-3.85, -2.2, 0.75), WOOD)
    k.box((5.45, 8.5, 0.67), (-3.85, -2.2, 1.84), LIGHT)
    k.box((5.52, 6.05, 0.18), (-3.85, -1.25, 2.27), TEAL)
    k.box((3.9, 1.2, 0.48), (-3.85, -5.15, 2.42), "#f9efdb")
    k.box((5.82, 0.32, 3.75), (-3.85, -6.62, 1.875), WOOD)
    k.box((1.9, 1.8, 2.58), (0.32, -5.8, 1.29), WOOD)
    stock(k.root, "night_light", (0.32, -5.8, 2.58))
    anchor(k.root, "BedContact", (-3.85, -2.05, 2.36))


def study(k):
    table(k, -3.55, -4.5, 5.8, 2.6)
    chair(k, -3.55, -1.8)
    stock(k.root, "homework", (-4.62, -4.55, 3.20))
    stock(k.root, "lamp", (-1.45, -5.05, 3.20))
    k.box((4.25, 0.22, 2.28), (2.5, -6.8, 4.3), "#384d45")
    k.box((4.43, 0.44, 0.22), (2.5, -6.65, 3.03), WOOD)
    anchor(k.root, "DeskTop", (-3.55, -4.50, 3.19))


def kitchen(k):
    # The base, surface and wall units follow the author's dining_room right-wall kit.
    k.box((9.1, 2.15, 3.28), (-2.1, -5.65, 1.64), SAGE)
    k.box((9.24, 2.31, 0.24), (-2.1, -5.65, 3.4), LIGHT)
    for x in (-5.55, -3.36, -1.18, 1.0):
        k.box((2.02, 0.14, 2.96), (x, -4.52, 1.69), "#7b9989")
        k.box((0.56, 0.18, 0.12), (x, -4.40, 2.68), METAL)
    k.box((4.8, 1.15, 1.68), (-4.05, -6.15, 5.4), SAGE)
    k.box((2.9, 2.76, 5.35), (4.6, -5.35, 2.675), "#b9bfba")
    k.box((2.66, 0.16, 3.2), (4.6, -3.91, 1.74), "#d3d7d1")
    k.box((2.66, 0.16, 1.64), (4.6, -3.91, 4.23), "#d3d7d1")
    for z in (2.93, 3.66):
        k.box((0.12, 0.24, 0.42), (3.62, -3.77, z), METAL)
    k.box((2.38, 1.61, 0.13), (-2.0, -5.58, 3.57), METAL)
    for x in (-2.55, -1.46):
        for y in (-5.96, -5.23):
            k.cyl(0.26, 0.06, (x, y, 3.66), "#84878a")
    stock(k.root, "mug", (0.75, -5.31, 3.53))
    anchor(k.root, "CounterTop", (0.0, -5.35, 3.52))


def dining(k):
    table(k, -2.45, -3.6, 7.9, 3.54)
    for x in (-4.6, -0.4):
        chair(k, x, -0.8)
    stock(k.root, "plate_stack", (-3.8, -3.5, 3.19))
    anchor(k.root, "DiningTop", (-2.45, -3.6, 3.19))


def living(k):
    k.box((7.2, 2.85, 1.18), (-2.05, -4.5, 0.65), TEAL)
    k.box((7.2, 0.47, 2.52), (-2.05, -5.7, 1.8), TEAL)
    for x in (-5.4, 1.3):
        k.box((0.51, 2.8, 1.05), (x, -4.47, 1.63), TEAL)
    for x in (-4.16, -2.05, 0.06):
        k.box((2.01, 2.19, 0.35), (x, -4.29, 1.38), "#447482")
    k.box((4.3, 1.7, 0.25), (-3.95, -0.35, 1.38), WOOD)
    k.box((3.45, 1.1, 1.27), (-3.95, -0.35, 0.63), WOOD)
    stock(k.root, "remote", (-3.72, -0.25, 1.51), 25)
    anchor(k.root, "SeatContact", (-2.05, -4.1, 1.56))


def furniture(room):
    k = proplib.Kit("RC2_" + room)
    {"bedroom": bedroom, "study": study, "kitchen": kitchen,
     "dining": dining, "living": living}[room](k)
    anchor(k.root, "WalkMark", (3.4, 2.35, 0))
    anchor(k.root, "CameraMark", (5.5, 5.9, 4.2))
    return k.root


def envelope():
    # Preview only. Fits all five furniture collections. Entry from +Y.
    k = proplib.Kit("RC2_demo_room_shell")
    k.box((15.0, 15.0, 0.2), (0, 0, -0.10), "#9c806b")
    k.box((15.0, 0.26, 8.15), (0, -7.42, 4.07), "#b4b0a1")
    k.box((0.24, 15.0, 8.15), (-7.42, 0, 4.07), "#909994")
    k.box((0.24, 15.0, 8.15), (7.42, 0, 4.07), "#9da59c")
    k.box((8.8, 0.24, 8.15), (-3.0, 7.42, 4.07), "#c7c0ac")
    k.box((1.35, 0.24, 8.15), (6.82, 7.42, 4.07), "#c7c0ac")
    k.box((4.85, 0.24, 1.30), (3.78, 7.42, 7.50), "#c7c0ac")
    k.box((4.7, 0.48, 0.04), (3.75, 7.42, 0.02), WOOD)
    anchor(k.root, "DoorHinge", (1.47, 7.34, 0))
    return k.root


def demo(rng, look, room):
    envelope()
    furniture(room)
    # Fixtures face the open access lane and furniture. Keep shadowing enabled.
    K.area_light((3.8, 1.65, 7.3), (4.5, 3.0), 630, "#ffe9d1", shadow=True)
    K.area_light((-3.5, -3.25, 7.55), (3.0, 4.0), 360, "#c9d8ff", shadow=True)
