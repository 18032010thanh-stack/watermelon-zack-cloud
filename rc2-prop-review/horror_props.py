"""Furniture and dramatic props using Town Story Engine's MIT Kit geometry."""
import math

import bpy
import proplib
import rc1_small_props

STOCK = ("rocking_chair", "shelf_photo", "medical_cabinet", "exam_bed", "map_stack", "puddle")
RC1 = ("bo_flashlight", "bo_headlamp")
WOOD, DARKWOOD = "#78533f", "#4c3d38"
METAL, LEATHER, LINEN = "#35414a", "#355c67", "#e1d9ce"
SAGE, WARMWHITE, SCREEN = "#637f74", "#d9ded7", "#244555"


def anchor(k, name, pos):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = k.root
    obj.location = pos
    obj.empty_display_size = 0.18
    return obj


def bed(k, blanket="#365d75", width=4.8):
    k.box((width,7.9,0.75),(0,0,0.68),WOOD)
    k.box((width-0.16,7.65,0.65),(0,0,1.34),LINEN)
    k.box((width-0.11,5.50,0.20),(0,0.92,1.73),blanket)
    k.box((width+0.04,0.26,3.26),(0,-3.99,1.63),DARKWOOD)
    for x in (-0.23*width,0.23*width):
        k.box((0.41*width,1.18,0.39),(x,-2.89,1.83),WARMWHITE)
        for y in (-3.46,3.45):
            k.box((0.3,0.3,0.33),(x*1.75,y,0.16),DARKWOOD)
    anchor(k,"BedContact",(0,0,1.83))


def nightstand(k):
    k.box((1.65,1.55,1.88),(0,0,1.07),WOOD)
    k.box((1.73,1.63,0.15),(0,0,2.09),DARKWOOD)
    for z in (0.82,1.62):
        k.box((1.45,0.11,0.64),(0,0.81,z),WOOD)
        k.box((0.39,0.16,0.08),(0,0.92,z),METAL)
    anchor(k,"Top",(0,0,2.165))


def wardrobe(k):
    k.box((3.7,1.83,5.85),(0,0,2.925),WOOD)
    for x in (-0.91,0.91):
        k.box((1.72,0.13,5.32),(x,0.97,2.93),DARKWOOD)
        k.box((0.11,0.20,0.49),(x*0.24,1.08,2.96),METAL)
    k.box((3.80,1.94,0.20),(0,0,5.83),DARKWOOD)


def dresser(k):
    k.box((3.3,1.60,2.25),(0,0,1.12),WOOD)
    for z in (0.40,1.06,1.72):
        k.box((3.1,0.1,0.57),(0,0.85,z),DARKWOOD)
        k.box((0.56,0.15,0.08),(0,0.94,z),METAL)
    k.box((3.46,1.75,0.17),(0,0,2.28),WOOD)
    anchor(k,"Top",(0,0,2.365))


def table(k, width=4.45, depth=2.05, height=3.02):
    k.box((width,depth,0.25),(0,0,height-0.125),WOOD)
    for x in (-width/2+0.25,width/2-0.25):
        for y in (-depth/2+0.25,depth/2-0.25):
            k.box((0.31,0.31,height-0.25),(x,y,(height-0.25)/2),DARKWOOD)
    anchor(k,"Top",(0,0,height))


def study_desk(k):
    table(k)
    k.box((1.1,1.50,0.60),(1.40,-0.04,2.36),WOOD)
    k.box((0.32,0.14,0.08),(1.40,0.77,2.36),METAL)


def dining_table(k):
    table(k,width=6.8,depth=3.20)


def dining_chair(k):
    k.box((1.94,1.83,0.24),(0,0,1.55),SAGE)
    for x in (-0.77,0.77):
        for y in (-0.68,0.68):
            k.box((0.23,0.23,1.43),(x,y,0.715),DARKWOOD)
    k.box((1.91,0.23,2.10),(0,-0.79,2.56),WOOD)
    anchor(k,"SeatContact",(0,0.06,1.67))


def sofa(k):
    k.box((6.48,2.75,1.20),(0,0,0.65),LEATHER)
    k.box((6.48,0.38,2.65),(0,-1.16,1.61),LEATHER)
    for x in (-2.96,2.96):
        k.box((0.53,2.75,1.09),(x,0,1.49),LEATHER)
    for x in (-1.80,0,1.80):
        k.box((1.72,2.22,0.28),(x,0.09,1.38),"#466e77")
    anchor(k,"SeatContact",(0,0.2,1.52))


def coffee_table(k):
    table(k,width=3.8,depth=1.8,height=1.43)


def bookshelf(k):
    for x in (-1.38,1.38):
        k.box((0.19,1.04,4.68),(x,0,2.34),DARKWOOD)
    k.box((2.77,0.16,4.52),(0,-0.46,2.3),WOOD)
    for z in (0.18,1.49,2.90,4.56):
        k.box((2.65,1.02,0.18),(0,0,z),WOOD)


def refrigerator(k):
    k.box((2.52,2.43,4.92),(0,0,2.46),"#b2bab9")
    for z,h in ((1.53,2.80),(3.99,1.59)):
        k.box((2.38,0.17,h),(0,1.27,z),WARMWHITE)
        k.box((0.12,0.18,0.50),(-0.90,1.40,z+0.15),METAL)


def kitchen_sink(k):
    k.box((3.80,2.14,3.12),(0,0,1.56),SAGE)
    for x in (-0.92,0.92):
        k.box((1.64,0.12,2.8),(x,1.1,1.54),SAGE)
        k.box((0.46,0.18,0.08),(x,1.20,2.55),METAL)
    for x in (-1.50,1.50):
        k.box((0.84,2.26,0.21),(x,0,3.225),LINEN)
    for y in (-0.91,0.91):
        k.box((2.16,0.44,0.21),(0,y,3.225),LINEN)
    k.box((2.13,1.37,0.12),(0,0,3.0),"#798c93")
    for x in (-1.02,1.02):
        k.box((0.08,1.36,0.19),(x,0,3.10),"#9aa9ad")
    for y in (-0.66,0.66):
        k.box((2.00,0.08,0.19),(0,y,3.10),"#9aa9ad")
    k.cyl(0.07,0.48,(0,-0.88,3.57),"#9aa9ad")
    k.cyl(0.07,0.35,(0,-0.72,3.77),"#9aa9ad",rot=(-90,0,0))


def stove(k):
    k.box((2.5,2.1,3.05),(0,0,1.525),METAL)
    k.box((2.25,0.09,1.60),(0,1.07,1.13),"#1d2732")
    k.box((1.75,0.15,0.08),(0,1.15,2.05),"#8b989a")
    for x in (-0.69,0.69):
        k.cyl(0.10,0.12,(x,1.09,2.67),"#a3ada9",rot=(90,0,0))
        for y in (-0.56,0.56):
            k.cyl(0.33,0.09,(x,y,3.08),"#202935")
            k.torus(0.24,0.024,(x,y,3.126),"#69767c",seg=16,ring=6)


def rug(k):
    k.box((4.84,3.28,0.07),(0,0,0.035),"#756b72",bevel=0.10)
    for y in (-1.27,1.27):
        k.box((4.53,0.085,0.018),(0,y,0.064),"#b0a187",bevel=0.01)


def smartphone(k):
    k.box((0.61,1.20,0.10),(0,0,0.06),"#24323d",bevel=0.04)
    k.box((0.53,1.03,0.02),(0,-0.016,0.115),SCREEN,emit=0.30,bevel=0.025)
    for y,w in ((0.30,0.30),(0.15,0.25),(0,0.35)):
        k.box((w,0.032,0.014),(-0.02,y,0.13),"#75a6a1",emit=0.23)
    k.cyl(0.025,0.014,(0,0.54,0.114),"#7e908f")
    anchor(k,"Grip",(0,-0.19,0.02))


def laptop(k):
    k.box((2.10,1.55,0.12),(0,0.25,0.065),METAL)
    k.box((2.10,0.14,1.21),(0,-0.53,0.70),"#26343d",rot=(10,0,0))
    k.box((1.90,0.02,1.01),(0,-0.446,0.70),SCREEN,rot=(10,0,0),emit=0.26)
    for i in range(5):
        k.box((1.66,0.105,0.028),(0,-0.18+0.145*i,0.141),"#687c83")
    k.box((0.58,0.36,0.025),(0,0.78,0.14),"#566771")
    anchor(k,"ScreenView",(0,0.25,0.72))


def cctv_camera(k):
    k.box((0.80,0.85,0.16),(0,-0.65,0.09),METAL)
    k.box((0.18,0.26,0.71),(0,-0.52,0.46),METAL)
    k.box((0.76,1.23,0.60),(0,0.08,0.82),"#b8bbb1")
    k.box((0.62,0.086,0.49),(0,0.72,0.82),"#4a5254")
    k.cyl(0.18,0.10,(0,0.79,0.82),"#1b293a",rot=(-90,0,0))
    k.cyl(0.11,0.046,(0,0.85,0.82),"#4a7c92",rot=(-90,0,0))
    anchor(k,"Lens",(0,0.88,0.82))


def walkie_talkie(k):
    k.box((0.56,0.31,1.00),(0,0,0.51),METAL,bevel=0.07)
    k.cyl(0.035,0.64,(-0.16,-0.03,1.26),"#1f2828")
    k.cyl(0.074,0.14,(0.13,-0.03,1.04),"#8b9c91")
    k.box((0.39,0.04,0.17),(0,0.175,0.83),"#6d997f",emit=0.15)
    for z in (0.35,0.41,0.47,0.53):
        k.box((0.35,0.055,0.027),(0,0.17,z),"#111d26")
    anchor(k,"Grip",(0,0,0.43))


def padlock(k):
    k.box((0.68,0.32,0.55),(0,0,0.29),"#ae8655",bevel=0.07)
    k.torus(0.23,0.055,(0,0,0.65),"#83949b",rot=(90,0,0),seg=24,ring=8)
    k.box((0.066,0.032,0.14),(0,0.172,0.272),"#343434")


def key_ring(k):
    k.torus(0.16,0.027,(0,0,0.054),"#9ea7a5",seg=20,ring=7)
    for i, angle in enumerate((-18,6,23)):
        x=(i-1)*0.17
        k.cyl(0.10,0.045,(x,0.17,0.052),"#b9a776",sides=10)
        k.box((0.082,0.33,0.047),(x,0.375,0.052),"#b9a776",rot=(0,0,angle))
        k.box((0.129,0.084,0.045),(x,0.515,0.052),"#b9a776",rot=(0,0,angle))


def breaker_box(k):
    k.box((1.58,0.63,1.90),(0,0,0.96),METAL)
    k.box((1.39,0.09,1.69),(0,0.35,0.96),"#748381")
    for x in (-0.38,0,0.38):
        k.box((0.21,0.06,0.53),(x,0.405,0.97),"#253334")
        k.box((0.13,0.08,0.20),(x,0.459,1.02),"#c9a95a",rot=(9,0,0))
    k.cyl(0.046,0.06,(0.39,0.435,1.55),"#d17061",rot=(-90,0,0),emit=0.46)
    anchor(k,"SwitchBank",(0,0.51,1.02))


def storage_crate(k):
    k.box((1.95,1.45,1.24),(0,0,0.62),WOOD)
    for x in (-0.70,0.70):
        k.box((0.22,1.53,1.31),(x,0,0.655),DARKWOOD)
    k.box((1.99,0.14,0.20),(0,0.77,0.97),DARKWOOD)
    k.box((0.61,0.028,0.42),(0,0.86,0.58),"#c6b68e")


FURNITURE = {
    "bed": bed, "nightstand": nightstand, "wardrobe": wardrobe, "dresser": dresser,
    "study_desk": study_desk, "dining_table": dining_table, "dining_chair": dining_chair,
    "sofa": sofa, "coffee_table": coffee_table, "bookshelf": bookshelf,
    "refrigerator": refrigerator, "kitchen_sink": kitchen_sink, "stove": stove, "rug": rug,
}
GEAR = {
    "smartphone": smartphone, "laptop": laptop, "cctv_camera": cctv_camera,
    "walkie_talkie": walkie_talkie, "padlock": padlock, "key_ring": key_ring,
    "breaker_box": breaker_box, "storage_crate": storage_crate,
}
NEW = (*STOCK, *RC1, *FURNITURE, *GEAR)
BEDROOMS = {
    "bedroom_main": ("#365d75", 5.6),
    "bedroom_young": ("#6a7e76", 3.8),
    "bedroom_guest": ("#8e7a86", 4.4),
    "bedroom_study": ("#857051", 4.3),
}


def build(name):
    if name in proplib.BUILDERS:
        return proplib.build(name)
    k = proplib.Kit(name)
    (FURNITURE | GEAR | rc1_small_props.BUILDERS)[name](k)
    return k.root


def bedroom(name):
    cloth, width = BEDROOMS[name]
    parent = proplib.Kit(name)
    sleep = proplib.Kit("bed_" + name)
    bed(sleep, cloth, width)
    sleep.root.parent = parent.root
    sleep.root.location = (-2.7,-2.58,0)
    furnishings = [
        ("nightstand",(1.10,-5.38,0),0),
        ("wardrobe",(-5.3,5.68,0),180),
        ("dresser",(5.62,-4.03,0),90),
        ("lamp",(1.10,-5.38,2.165),0),
        ("rug",(1.74,0.83,0),0),
    ]
    if name in ("bedroom_young", "bedroom_study"):
        furnishings += [("study_desk",(4.6,-5.82,0),0),("dining_chair",(4.6,-3.68,0),180)]
        furnishings = [v for v in furnishings if v[0] != "dresser"]
    if name == "bedroom_guest":
        furnishings.append(("rocking_chair",(5.05,4.7,0),-32))
    if name == "bedroom_main":
        furnishings.append(("shelf_photo",(5.62,-4.03,2.36),90))
    for item, location, angle in furnishings:
        obj = build(item)
        obj.parent = parent.root
        obj.location = location
        obj.rotation_euler.z = math.radians(angle)
    anchor(parent,"WalkMark",(1.7,3.1,0))
    anchor(parent,"CameraMark",(5.5,5.8,4.6))
    return parent.root
