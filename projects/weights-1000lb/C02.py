"""C02 animation. All frame evaluation is indexed by the reference timeline."""
import argparse
import math
import os
import sys
from pathlib import Path

import bpy

W, H, FPS = 1920, 1080, 30
INK = "#181b2c"
SKIN = "#f8f5fc"
SHADE = "#c5bbd9"
NAVY = "#1e325a"
BLUE = "#374875"
GOLD = "#edad23"
GOLD_LIGHT = "#fac941"
GOLD_SHADE = "#b97d18"
METAL = "#424b59"
EDGE = "#758093"
_materials = {}


def srgb(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def material(color):
    if color not in _materials:
        rgb = [srgb(int(color[i:i+2], 16) / 255) for i in (1, 3, 5)]
        mat = bpy.data.materials.new(color)
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        emission = nodes.new("ShaderNodeEmission")
        emission.inputs["Color"].default_value = (*rgb, 1)
        mat.node_tree.links.new(emission.outputs[0], out.inputs["Surface"])
        _materials[color] = mat
    return _materials[color]


def link(data, name, parent, z):
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location.z = z
    return obj


def group(name, parent=None, z=0):
    return link(None, name, parent, z)


def line(parent, points, color=INK, width=2.2, z=0.2, closed=False):
    vertices, faces = [], []
    segments = list(zip(points, points[1:]))
    if closed:
        segments.append((points[-1], points[0]))
    radius = width / 2
    for (x0, y0), (x1, y1) in segments:
        distance = math.hypot(x1-x0, y1-y0)
        if distance == 0:
            continue
        nx, ny = radius*(y1-y0)/distance, radius*(x0-x1)/distance
        i = len(vertices)
        vertices.extend(((x0+nx,-y0-ny,0), (x1+nx,-y1-ny,0),
                         (x1-nx,-y1+ny,0), (x0-nx,-y0+ny,0)))
        faces.append((i,i+1,i+2,i+3))
    for x,y in points:
        i = len(vertices)
        for j in range(9):
            a = j*math.tau/9
            vertices.append((x+radius*math.cos(a),-y-radius*math.sin(a),0))
        faces.append(tuple(range(i,i+9)))
    mesh = bpy.data.meshes.new("Ink stroke")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = link(mesh, "Outline", parent, z)
    mesh.materials.append(material(color))
    return obj


def shape(parent, points, color, z, outline=0):
    mesh = bpy.data.meshes.new("Artwork")
    mesh.from_pydata([(x, -y, 0) for x, y in points], [], [list(range(len(points)))])
    mesh.update()
    obj = link(mesh, "Fill", parent, z)
    mesh.materials.append(material(color))
    if outline:
        line(parent, points, width=outline, z=z+.07, closed=True)
    return obj


def oval(parent, x, y, rx, ry, color, z, outline=0):
    points = [(x + rx*math.cos(i*math.tau/48), y + ry*math.sin(i*math.tau/48))
              for i in range(48)]
    return shape(parent, points, color, z, outline)


def stage():
    """Painted perspective plates for the wet academy track."""
    import random

    rng = random.Random(5190)
    sky = group("Overcast sky", z=-100)
    for y in range(0,530,10):
        u = min(1, y/480)
        rgb = [round(blend(a,b,u)) for a,b in zip((138,149,164),(220,220,209))]
        color = "#"+"".join(f"{v:02x}" for v in rgb)
        shape(sky,[(-970,y-540),(970,y-540),(970,y-529),(-970,y-529)],color, 0)
    def plate(name, z):
        obj = group(name, z=z)
        anchor(obj,-960,-540)
        return obj

    clouds = plate("Layered cloud bands", -97)
    for i in range(48):
        x = rng.uniform(-185,1970)
        y = rng.uniform(8,273)
        width = rng.uniform(70,380)
        height = rng.uniform(8,48)
        points = [(x-width,y),(x-width*.67,y-height*.45),(x-width*.19,y-height*.78),
                  (x+width*.37,y-height*.57),(x+width,y-.06*height),
                  (x+width*.7,y+height*.2),(x+width*.01,y+height*.36),(x-width*.78,y+height*.12)]
        level = round(153+y*.19)+rng.randrange(-11,13)
        shade = "#"+"".join(f"{c:02x}" for c in (level,level+4,level+11))
        shape(clouds, points, shade, i*.018)
    field = plate("Grass and far path", -92)
    shape(field,[(0,490),(660,453),(1106,477),(1920,496),(1920,575),(0,626)],
          "#688357",0)
    shape(field,[(710,465),(1091,466),(1160,502),(850,515)],"#afb6ad",1)
    trees = plate("Campus trees", -88)
    for x,y,rx,ry in [(696,348,66,49),(735,363,57,44),(796,347,78,56),
                      (856,360,72,47),(923,325,82,57),(987,342,73,49),
                      (1034,370,60,40),(1892,389,88,44)]:
        shape(trees,[(x-6,y+8),(x+5,y+8),(x+1,y+120),(x-10,y+119)],
              "#7f775e",0)
        line(trees,[(x-2,y+51),(x-32,y+32),(x-54,y+9)], "#817a63",6,.1)
        oval(trees,x,y,rx,ry,"#81976a",.18)
        for j in range(13):
            xx = x+rng.uniform(-.73,.73)*rx
            yy = y+rng.uniform(-.66,.77)*ry
            oval(trees,xx,yy,rng.uniform(.15,.34)*rx,rng.uniform(.12,.34)*ry,
                 rng.choice(("#92a97b","#9bb083","#8da275","#879d71","#80976c")),
                 .2+j*.025)
    school = plate("Red brick academy", -77)
    shape(school,[(1086,163),(1128,172),(1128,494),(1086,485)],"#b1a091",0)
    shape(school,[(1116,173),(1919,166),(1919,498),(1116,491)],"#a36f66",.1)
    shape(school,[(1090,173),(1133,129),(1574,130),(1648,162),(1920,165),
                  (1920,181),(1102,186)],"#827e78",.3)
    shape(school,[(1115,176),(1409,141),(1551,137),(1614,176)],"#999993",.35)
    shape(school,[(1550,173),(1719,96),(1875,170),(1920,173),(1920,188),(1550,188)],
          "#dfceba",.6)
    shape(school,[(1574,174),(1720,108),(1880,175)],"#a47869",.72)
    shape(school,[(1690,94),(1690,44),(1723,27),(1753,44),(1753,96)],
          "#d6cbb9",.4)
    shape(school,[(1675,44),(1686,27),(1710,12),(1732,14),(1756,31),(1765,43)],
          "#7d9893",.55)
    for x in (1700,1720,1740):
        shape(school,[(x,57),(x+9,57),(x+9,93),(x,93)],"#768594",.63)
    oval(school,1721,151,20,18,"#d6c5b2",.88)
    oval(school,1721,151,13,13,"#e3d4c0",.92)
    for y in (192,276,369,488):
        shape(school,[(1110,y),(1920,y),(1920,y+5),(1110,y+5)],"#d4beaa",1.05)
    for row,y in enumerate((213,301,395)):
        for n,x in enumerate((1155,1225,1294,1368,1438,1511,1584,1657,1732,1808,1877)):
            width = 36 if row == 0 else 41
            height = 45 if row == 0 else 56
            shape(school,[(x-5,y-6),(x+width+5,y-6),(x+width+5,y+height+5),(x-5,y+height+5)],
                  "#d5c5b8", 1.4)
            shape(school,[(x,y),(x+width,y),(x+width,y+height),(x,y+height)],
                  "#73889b" if (row+n)%3 else "#8593a1",1.6)
            shape(school,[(x+1,y+1),(x+8,y+1),(x+8,y+height),(x+1,y+height)],
                  "#9baab5",1.78)
            line(school,[(x+width/2,y),(x+width/2,y+height)],"#aeb3b7",1.4,1.85)
            line(school,[(x,y+height*.55),(x+width,y+height*.55)],"#aeb3b7",1.4,1.85)
    for x in (1140,1535,1573,1913):
        shape(school,[(x,168),(x+10,168),(x+10,494),(x,494)],"#c7adaa",1.9)
    shape(school,[(1550,279),(1873,282),(1873,405),(1550,400)],"#817051",2.2)
    shape(school,[(1563,286),(1865,289),(1865,394),(1563,391)],"#b7a071",2.4)
    for y in range(300,388,15):
        line(school,[(1573,y),(1850,y+3)],"#8d7958",1.1,2.6)
        for i in range(15):
            x = 1580 + i*17 + rng.uniform(-1,3)
            line(school,[(x,y+5),(x+rng.uniform(3,11),y+5)],"#78674f",1.2,2.65)
    for x in (1573,1624,1690,1754,1821):
        line(school,[(x,413),(x+2,536)],"#485057",3,3.0)
        line(school,[(x-15,428),(x+30,429)],"#7994a3",4,3.1)
    fence = plate("Stadium rail and barriers", -70)
    for i in range(20):
        v = i/20
        x = 780 * (v**1.28)
        yy = 188 + 239*(v**1.1)
        yb = 506 + 4*v
        next_v = (i+1)/20
        x1 = 780*(next_v**1.28)
        yy1 = 188+239*(next_v**1.1)
        shape(fence,[(x,yy),(x1,yy1),(x1,502),(x,506)],
              ("#41444f","#373b49","#494a51")[i%3],0)
        line(fence,[(x+2,yy),(x+2,506)],"#575456",max(1,4-v*4),.4)
        line(fence,[(x,506),(x,522)],"#323642",max(2,6-5*v),.4)
        if i%2 == 1:
            line(fence,[(x+5,yy),(x+5,yy-86*(1-v))],"#75746c",max(1,3.6-3*v),.42)
    line(fence,[(0,183),(780,428)],"#6e6662",4,.55)
    line(fence,[(0,497),(780,503)],"#3e414b",5,.55)
    shape(fence,[(387,353),(422,365),(423,446),(388,437)],"#b1adaf",.65)
    oval(fence,405,402,11,22,"#82838a",.77)
    line(fence,[(405,385),(397,406),(406,416),(413,392)],"#55576c",2.1,.83)
    track = plate("Red rubber track toward fixed vanishing point", -59)
    shape(track,[(0,547),(800,491),(1100,491),(1920,565),(1920,1080),(0,1080)],
          "#7e342f",0)
    shape(track,[(0,604),(801,515),(1144,534),(1920,643),(1920,1080),(0,1080)],
          "#8f3a31",.2)
    for lane,(x0,x1) in enumerate(((55,874),(257,916),(1353,960),(1919,999),(2310,1039))):
        shape(track,[(x1-2,509),(x1,509),(x0+12,1080),(x0-12,1080)],"#e2d6c5",.55)
    for pts in [[(0,681),(839,506)],[(0,626),(820,496)],[(0,588),(784,495)],
                [(1920,675),(1091,518)],[(1920,601),(1087,510)],[(1920,741),(1070,522)]]:
        line(track,pts,"#c4b2a7",3,.6)
    for i in range(100):
        y = rng.uniform(518,1094)
        x = rng.uniform(0,1920)
        span=(y-494)/600
        shape(track,[(x,y),(x+48*span,y-2),(x+96*span,y+2),(x+25*span,y+5)],
              rng.choice(("#8b3b35","#903c35","#8f3a33","#933d37")), .29+i*.0009)
    wet = plate("Standing water and reflections", -55)
    left = [(0,731),(117,691),(246,642),(474,592),(609,600),(652,632),
            (584,670),(553,722),(468,768),(384,815),(330,886),
            (260,959),(155,1080),(0,1080)]
    right = [(1066,547),(1129,532),(1270,532),(1430,554),(1668,549),
             (1920,567),(1920,633),(1760,636),(1692,674),(1758,688),(1719,732),
             (1604,760),(1438,785),(1310,753),(1227,706),(1208,661),
             (1117,636),(1105,614),(1057,599),(1036,568)]
    shape(wet,left,"#9ca0b6",0)
    shape(wet,right,"#9f8e97",0)
    shape(wet,[(0,724),(117,686),(247,641),(462,598),(561,595),(440,661),
               (262,722),(127,775),(0,861)],"#494b60",.12)
    for i in range(12):
        x = i*33
        y = 746-x*.28
        line(wet,[(x,y),(x+5,y+119-x*.235)],"#666377",max(1.3,4.8-x*.01),.26)
    reflected = [(1170,549,1540,576),(1258,583,1920,611),(1621,620,1920,630),
                 (1279,687,1640,714),(1349,743,1703,759)]
    for l, y, r, bottom in reflected:
        shape(wet,[(l,y),(r,y+2),(r-12,bottom),(l+18,bottom-2)],"#b2a3a7",.12)
        for i in range(10):
            x = blend(l,r,(i+.6)/10.8)
            width = (r-l)*.042
            shape(wet,[(x,y+4),(x+width,y+5),(x+width-5,bottom-4),(x-3,bottom-6)],
                  "#8594ab",.21)
            line(wet,[(x-2,y+3),(x-5,bottom-4)],"#cbbab1",2,.3)
    for points in (left,right):
        line(wet,points,"#c0b9b5",2.2,.34,True)
    for i in range(27):
        x=rng.uniform(13,519)
        y=rng.uniform(686,862)
        if x < (1100-y)*1.34 and y > 745-x*.30:
            length=rng.uniform(8,76)
            line(wet,[(x,y),(x+length,y-4)],"#bdb8c2",.8,.44)
    for a,b in (((257,1080),(916,509)),((1919,1080),(999,509))):
        line(wet,[a,b],"#e5dac6",6,.8)


def pose(obj, frame, x, y, angle=0.0, sx=1.0, sy=None):
    obj.location.x = x
    obj.location.y = -y
    obj.rotation_euler.z = angle
    obj.scale = (sx, sx if sy is None else sy, 1)
    for name in ("location", "rotation_euler", "scale"):
        obj.keyframe_insert(name, frame=frame)


def anchor(obj, x, y, angle=0):
    obj.location.x = x
    obj.location.y = -y
    obj.rotation_euler.z = angle


def sleeve(parent, s, runner=False):
    arm = group("Upper arm", parent, 2.3)
    fore = group("Forearm", arm, .7)
    cuff = group("Wrist weight and fist", fore, .8)
    arm_color = NAVY if runner else SKIN
    arm_shade = BLUE if runner else SHADE
    shape(arm, [(s*-5,-3),(s*6,-3),(s*11,5),(s*12,15),(s*8,31),
                (s*-4,31),(s*-8,19),(s*-8,6)], arm_color, 0, 2.2)
    shape(arm, [(s*3,4),(s*10,5),(s*11,15),(s*8,28),(s*4,28),
                (s*6,15)], arm_shade, .22)
    shape(fore, [(-5,-4),(6,-2),(7,8),(6,23),(3,28),(-5,28),(-8,12)], arm_color, 0, 2.1)
    shape(fore, [(2,0),(6,2),(6,12),(5,23),(1,24),(2,11)], arm_shade, .25)
    fist_color = "#ece1cf" if runner else SKIN
    shape(cuff, [(-6,0),(5,0),(8,8),(6,14),(1,16),(-6,14),(-9,10),(-8,4)],
          fist_color, 0, 2.1)
    line(cuff, [(-5,6),(-4,11),(-1,12)], SHADE if not runner else "#aa8f86", 1, .3)
    if not runner:
        shape(cuff, [(-10,-6),(-7,-10),(8,-10),(11,-7),(11,1),(7,5),
                    (-8,5),(-11,1)], METAL, .6, 2)
        shape(cuff, [(-9,-5),(9,-5),(8,-1),(-8,0)], EDGE, .82)
        shape(cuff, [(1,-2),(7,-2),(7,2),(1,2)], "#aeb7c0", 1, .8)
        line(cuff, [(-7,2),(-2,2)], "#242934", 1.1, 1.1)
    return arm, fore, cuff


def make_leg(parent, side, runner=False):
    thigh = group("Thigh", parent, .4 - side*.05)
    shin = group("Shin", parent, .7 - side*.05)
    shoe = group("Shoe and ankle weight", parent, 1.0 - side*.05)
    wide = 8 if runner else 11
    for obj, lower in ((thigh, False), (shin, True)):
        footwide = wide - (2 if lower else 0)
        shape(obj, [(-wide,-3),(wide,-3),(footwide,13),(footwide-1,31),
                    (-footwide+1,34),(-footwide-1,16)], NAVY, 0)
        line(obj, [(-wide,-3),(-footwide-1,16),(-footwide+1,34)], INK, 2, .12)
        line(obj, [(wide,-3),(footwide,13),(footwide-1,31)], INK, 2, .12)
        shape(obj, [(-wide+2,-2),(-wide+6,0),(-footwide+4,17),(-footwide+4,31),
                    (-footwide+2,31),(-footwide,15)], BLUE, .18)
        line(obj, [(wide-2,2),(footwide-2,13),(footwide-3,27)], "#172640", 1.05,.27)
        if runner:
            line(obj, [(side*(wide-2),0),(side*(footwide-1),28)], "#a7b1c7", 1.6,.31)
    if not runner:
        shape(shoe, [(-10,-12),(-8,-16),(8,-16),(11,-12),(11,-5),(8,-2),(-10,-2)],
              METAL, .06, 2.1)
        shape(shoe, [(-10,-11),(-3,-10),(10,-11),(9,-7),(-8,-7)], EDGE, .27)
        shape(shoe, [(3,-10),(7,-10),(7,-6),(3,-6)], "#d0dae6", .35)
    shape(shoe, [(-9,-6),(7,-6),(11,-1),(12,3),(9,6),(-10,6),(-12,3),(-11,-2)],
          "#333745", .41, 2)
    shape(shoe, [(-10,1),(-5,3),(9,3),(11,2),(10,5),(-9,5)],
          "#dee0e4", .62)
    shape(shoe, [(-6,-5),(6,-5),(8,-2),(-8,-1)], "#9aa7b9", .62)
    return thigh, shin, shoe


def make_hero():
    root = group("Hero root")
    torso = group("Torso", root, 3.8)
    face = group("Face", torso, 3)
    shape(torso, [(-17,-145),(-10,-152),(-10,-162),(10,-162),(11,-151),
                  (18,-145),(15,-133),(-15,-135)], SKIN, 0, 2)
    shape(torso, [(-8,-151),(11,-150),(17,-144),(14,-140),(1,-141)],
          SHADE, .16)
    shape(torso, [(-25,-148),(-19,-150),(-13,-143),(0,-137),(12,-141),
                  (21,-148),(25,-146),(22,-131),(20,-116),(21,-99),(22,-88),
                  (20,-82),(10,-79),(-11,-79),(-21,-83),(-22,-94),(-21,-110),
                  (-23,-129)], GOLD, .4, 2.4)
    shape(torso, [(-19,-147),(-14,-142),(0,-137),(11,-140),(21,-145),(18,-137),
                  (11,-127),(3,-124),(-7,-128),(-13,-134)], GOLD_SHADE, .55)
    shape(torso, [(-15,-131),(-8,-121),(-12,-107),(-10,-91),(12,-89),
                  (19,-93),(18,-83),(9,-82),(-10,-82),(-17,-86),(-17,-111)],
          GOLD_LIGHT, .56)
    line(torso, [(10,-121),(15,-126),(19,-136)], "#d38f1c", 1.4, .72)
    line(torso, [(-11,-91),(-5,-87),(8,-86)], "#c48921", 1.25, .75)
    oval(face, 0, -196, 36, 38, SKIN, 0, 2.7)
    shape(face, [(-34,-189),(-29,-179),(-19,-171),(-7,-166),(9,-167),
                 (22,-174),(30,-186),(33,-200),(33,-209),(35,-200),
                 (34,-185),(28,-174),(18,-164),(5,-159),(-9,-160),(-23,-167),
                 (-30,-175)], "#d4c8e6", .15)
    line(face, [(-3,-233),(-4,-239),(-1,-243),(5,-243),(9,-240),(8,-236),
                (5,-236),(1,-239),(0,-236),(4,-229)], INK, 2.55, .45)
    oval(face, -17, -186, 7, 3.3, "#edb5c5", .27)
    oval(face, 17, -186, 7, 3.3, "#edb5c5", .27)
    for x, s in ((-12,-1),(12,1)):
        line(face, [(x-6,-209+s),(x,-211),(x+6,-210-s)], INK, 1.65, .4)
    eyes = group("Eyes", face, .72)
    for x in (-12, 12):
        shape(eyes, [(x-6,-201),(x+6,-201),(x+3,-194),(x,-193),(x-3,-195)], INK, 0)
    mouth = group("Breath", face, 1)
    oval(mouth, 0, 0, 5.6, 5.1, "#402638", 0, 1.3)
    oval(mouth, 0, 2, 3.2, 1.7, "#d8879b", .2)
    for x, y, height in ((-22,-215,6),(22,-214,7),(26,-204,5),(-12,-225,4)):
        shape(face, [(x,y-height),(x+2.1,y-1),(x+1.5,y+2),(x-1,y+2),
                     (x-2,y-1)], "#f5fbff", .41)
        line(face, [(x,y-height),(x+2.1,y-1),(x+1.5,y+2),(x-1,y+2)],
             "#9898b2", .65,.55)
    arms = [sleeve(root, side) for side in (-1,1)]
    legs = [make_leg(root, side) for side in (-1,1)]
    return root, torso, face, eyes, mouth, arms, legs


def make_runner():
    root = group("Runner on left lane", z=-12)
    body = group("Tracksuit", root, 4)
    shape(body, [(-17,-170),(-11,-180),(-8,-194),(8,-193),(12,-178),(21,-172),
                 (15,-161),(-14,-161)], "#e5c7a8", 0, 1.6)
    shape(body, [(-22,-176),(-9,-180),(-3,-170),(6,-170),(11,-179),(22,-175),
                 (25,-156),(21,-131),(16,-112),(4,-113),(0,-119),(-4,-112),
                 (-17,-112),(-22,-134)], "#263f6d", .5, 2.2)
    shape(body, [(-13,-171),(11,-171),(9,-131),(3,-116),(-5,-117),(-10,-133)],
          "#d9d5bd", .75)
    shape(body, [(-19,-173),(-11,-177),(-9,-159),(-10,-135),(-5,-117),
                 (-17,-119),(-22,-140)], "#3c5487", .9)
    shape(body, [(12,-176),(20,-173),(24,-156),(19,-130),(15,-116),
                 (7,-116),(13,-137)], "#3c5487", .9)
    line(body, [(10,-169),(8,-146),(6,-129),(4,-120)], "#b1bbc9", 1.2,1.2)
    oval(body, 14, -159, 3.2, 3.6, "#a46355", 1.2,.8)
    shape(body, [(-15,-211),(-12,-221),(-5,-226),(5,-226),(13,-221),
                 (15,-212),(12,-200),(5,-192),(-4,-191),(-10,-196),(-14,-203)],
          "#ebd1b9", 1, 1.9)
    shape(body, [(-15,-210),(-17,-218),(-13,-225),(-7,-229),(2,-230),
                 (9,-227),(16,-222),(16,-211),(13,-206),(11,-218),(-8,-218),
                 (-11,-211),(-12,-207)], "#665040", 1.29, 1.35)
    line(body,[(-10,-222),(-5,-224),(3,-224),(10,-220)], "#9a7865", 1.2,1.46)
    for side in (-1,1):
        line(body,[(side*4,-210),(side*7,-211),(side*9,-210)], INK, .95, 1.5)
        oval(body, side*6.4, -208, .95,1.2,INK, 1.62)
    line(body,[(-4,-200),(0,-199),(3,-200)], "#9a5d54",.85, 1.5)
    arms = [sleeve(root, side, True) for side in (-1,1)]
    legs = [make_leg(root, side, True) for side in (-1,1)]
    cup = group("Runner prop", root, 7.0)
    shape(cup, [(-5,0),(7,0),(6,13),(-4,13)], "#e4d8bb", 0, 1.1)
    shape(cup, [(-5,4),(6,4),(6,7),(-5,7)], "#6b7e9d", .17)
    return root, arms, legs, cup


def blend(a, b, u):
    return a + (b - a) * u


def ramp(u):
    u = max(0.0, min(1.0, u))
    return u*u*(3-2*u)


def hero_track(t):
    return (877-10*t-1.8*t*t, 539+9*t+5.8*t*t, .98+.064*t+.075*t*t)


def runner_track(t):
    u = max(0, t-1.03)
    return (820-34*u-78*u*u, 531+4*u+15*u*u, .77+.35*u+.34*u*u)


def foot_target(track, t, side, speed, phase, stance, runner):
    cycle = (t + phase) / speed
    index = math.floor(cycle)
    u = cycle - index
    touchdown = index*speed - phase

    def planted(when):
        x, y, scale = track(when)
        return x + side*(12 if runner else 11)*scale, y + (13 if runner else 6)*scale

    last_x, last_y = planted(touchdown)
    if u < stance:
        return last_x, last_y, 0.0, u
    next_x, next_y = planted(touchdown + speed)
    swing = (u - stance)/(1-stance)
    smooth = ramp(swing)
    lift = (20 if runner else 12) * track(t)[2] * math.sin(math.pi*swing)
    return blend(last_x, next_x, smooth), blend(last_y, next_y, smooth)-lift, lift, u


def segment(obj, frame, start, end, art_length, stretch=True):
    dx = end[0]-start[0]
    dy = end[1]-start[1]
    length = math.hypot(dx, dy)
    pose(obj, frame, *start, math.atan2(dx, dy), 1, length/art_length if stretch else 1)


def legs_at(legs, frame, t, track, x, y, scale, bob, runner=False):
    speed = .61 if runner else .87
    stance = .52 if runner else .63
    hip_height = 113 if runner else 82
    feet = []
    for side, (thigh, shin, shoe) in zip((-1,1), legs):
        px, py, lift, u = foot_target(track, t, side, speed,
                                      0 if side == -1 else speed*.5, stance, runner)
        ax, ay = (px - x)/scale, (py - y)/scale - 5
        hip = (side*(9 if runner else 10), -hip_height+bob)
        middle_x = blend(hip[0],ax,.47)+side*(.9 + lift/scale*.20)
        middle_y = blend(hip[1],ay,.52)-lift/scale*.23
        knee = middle_x, middle_y
        segment(thigh, frame, hip, knee, 31)
        segment(shin, frame, knee, (ax,ay-1), 30)
        shoe_pitch = .20*math.sin(math.pi*(u-stance)/(1-stance)) if u >= stance else 0
        pose(shoe, frame, ax, ay, side*shoe_pitch)
        feet.append((px,py,u))
    return feet


def arms_at(arms, frame, t, bob, runner=False):
    hand = None
    for side,(upper,fore,cuff) in zip((-1,1),arms):
        swing = math.sin(math.tau*t/(.61 if runner else .87)+side*.5*math.pi)
        if runner:
            base = (side*20, -171+bob)
            elbow = (side*(31+2*swing), -145+bob+2*swing)
            hand = (side*(8.0+2*swing), -156+bob+7*side)
        else:
            base = (side*23, -145+bob)
            elbow = (side*(32+2.5*swing), -117+bob-3*swing)
            hand = (side*(35+4*swing), -93+bob-11.4*swing)
        dx, dy = elbow[0]-base[0], elbow[1]-base[1]
        angle = math.atan2(dx,dy)
        fore_dx, fore_dy = hand[0]-elbow[0], hand[1]-elbow[1]
        angle2 = math.atan2(fore_dx,fore_dy)-angle
        pose(upper, frame, *base, angle)
        pose(fore, frame, 0, math.hypot(dx,dy), angle2)
        pose(cuff, frame, 0, math.hypot(fore_dx,fore_dy)-2)
    return hand


def water():
    pools = []
    for i in range(14):
        obj = group("Track footprint", z=-14)
        s = -1 if i%2 else 1
        points = [(-21,0),(-17,-3),(-7,-5),(2,-6),(15,-4),(22,-1),(22,2),
                  (12,4),(8,3),(-7,5),(-16,3)]
        shape(obj, [(s*x,y) for x,y in points], "#2c2b39", 0)
        shape(obj, [(s*x*.82,y*.67-.5) for x,y in points], "#a7a8bb", .17)
        shape(obj, [(-13,-.4),(-9,-2),(-2,-2.7),(8,-2.5),(13,-1.4),(4,-1.2),
                    (-8,.5)], "#d6d4d7", .3)
        pools.append(obj)
    drops = []
    for i in range(12):
        obj = group("Water on impact", z=9)
        oval(obj, 0, 0, 2.7 if i%3 else 4.3, 1.5 if i%3 else 2.1,
             "#d0d7e1", 0, .8)
        drops.append(obj)
    return pools, drops


def animate(scene):
    hero, torso, face, eyes, mouth, arms, legs = make_hero()
    runner, runner_arms, runner_legs, cup = make_runner()
    pools, drops = water()
    for frame in range(1, 121):
        t = (frame-1)/FPS
        x,y,scale = hero_track(t)
        bob = 1.55*math.cos(math.tau*t/.435) + 1.1*math.cos(math.tau*t/.87)
        pose(hero, frame, x-W/2, y-H/2, sx=scale)
        pose(torso, frame, .8*math.sin(math.tau*t/.87), bob, .021*math.sin(math.tau*t/.87))
        pose(face, frame, 0, 0, -.025*math.sin(math.tau*t/.87-.3))
        blink = max((1-ramp(abs(t-at)/.07) for at in (1.03, 2.08, 2.97)), default=0)
        pose(eyes, frame, 0, -199*blink*.91, sx=1, sy=1-blink*.91)
        pose(mouth, frame, -.8, -187, sx=.83+.12*math.sin(math.tau*t/.435+.4),
             sy=.63+.27*math.sin(math.tau*t/.435+.9))
        feet = legs_at(legs, frame, t, hero_track, x,y,scale,bob)
        arms_at(arms, frame, t, bob)
        rx,ry,rs = runner_track(t)
        rb = 2.35*math.sin(math.tau*t/.305)
        pose(runner,frame,rx-W/2,ry-H/2,-.012,sx=rs)
        if t < 1.11 or t > 3.42:
            runner.location.x = -1550
            runner.keyframe_insert("location", frame=frame)
        legs_at(runner_legs, frame,t,runner_track,rx,ry,rs,rb,True)
        grip = arms_at(runner_arms,frame,t,rb,True)
        pose(cup,frame,-10+1.7*math.sin(math.tau*t/.61),grip[1]-22,-.1)
        for i, pool in enumerate(pools):
            u = i/(len(pools)-1)
            px = 977+303*u+57*u*u + (-1)**i*(18 + 17*u)
            py = 562+98*u+401*u*u
            size = (.23+u*.9)*ramp((t - i*.23+.12)/.15)
            pose(pool,frame,px-W/2,py-H/2,.05+u*.26,max(.0001,size))
        foot = min(feet,key=lambda v:v[2])
        age = foot[2]*.87
        for i, drop in enumerate(drops):
            dt = age - (i%3)*.027
            fly = max(0, min(1, dt/.25))
            dx = (i//2+1)*4.4*(-1 if i%2 else 1)*fly
            dy = -math.sin(math.pi*fly)*(7+(i%4)*4)
            size = scale*(1-ramp(fly))*ramp(dt/.025)
            pose(drop,frame,foot[0]+dx*scale-W/2,foot[1]+dy*scale-H/2,
                 .45*(-1 if i%2 else 1),max(.0001,size))
    scene.frame_set(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=120)
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--threads", type=int, default=min(8, os.cpu_count() or 4))
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 1 <= args.first <= args.last <= 120:
        parser.error("C02 frame range must be within 1–120")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Black world")
    scene.world.color = (0,0,0)
    camera_data = bpy.data.cameras.new("C02 locked framing")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = W
    camera_data.clip_end = 4000
    camera = link(camera_data, "C02 camera", None, 1500)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 6
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 1
    scene.render.threads_mode = "FIXED"
    scene.render.threads = args.threads
    scene.render.use_persistent_data = True
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = args.scale
    scene.render.fps = FPS
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.frame_start, scene.frame_end = args.first, args.last
    args.out.mkdir(parents=True,exist_ok=True)
    scene.render.filepath = str(args.out.resolve() / "C02-")
    stage()
    scene.render.film_transparent = False
    animate(scene)
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve() / "C02.blend"))
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
