"""GAX reads the sway of three tiers and clears the canteen aisle."""
from __future__ import annotations

import math

import anim
from scenes import (FPS, avatar, camera, cue, emotion, graphic, keys, mesh, shot,
                    stride, subscriber_ending)

MUSIC = dict(track="Fearless Funk", source_drop=103.23, video_drop=21.72,
             quiet=[[1.1,3.8],[8.1,10.2],[14.1,17.3],[26.0,28.4]])
TRAY = "food-kit/plate-rectangle"
CAKE = "food-kit/cake"
TOP = "food-kit/cake-birthday"
TABLE = "furniture-kit/table"
STACK = [
    ("Tray",TRAY,3.55,0.00),
    ("Bottom tier",CAKE,2.50,.34),
    ("Middle tier",CAKE,1.85,1.12),
    ("Birthday tier",TOP,1.28,1.70),
]


def hands(actor, t):
    world = actor.world(t)
    torso = anim.euler_matrix(world["eul"]["Torso"])
    root = anim.euler_matrix((0,0,world["yaw"]))
    endpoints = []
    for side in ("Left Arm","Right Arm"):
        pivot,_,center = anim.PARTS[side]
        arm = anim.mat_vec(anim.joint_matrix(side,world["eul"][side]),
                           (center[0],center[1],center[2]-1))
        vector = anim.mat_vec(torso,tuple(a+b for a,b in zip(pivot,arm)))
        endpoint = anim.mat_vec(root,(vector[0],vector[1],vector[2]+3))
        endpoints.append(tuple(a+b for a,b in zip(world["loc"],endpoint)))
    return tuple(sum(axis)/2 for axis in zip(*endpoints))


def cake_stack(scene, actor=None, stationary=(1.2,3.14,2.76), sway=None, settle=None, pickup=None):
    """Per-frame grip anchors and a common tilt pivot keep all tiers on the tray."""
    if actor is not None:
        scene.prepare()
    positions = {label:[] for label,_,_,_ in STACK}
    rotations = []
    for index in range(round(scene.duration*FPS)):
        t = index/FPS
        grip = list(hands(actor,t)) if actor is not None else list(stationary)
        if actor is not None:
            grip[2] += .12
        tilt = sway(t) if sway else 0.0
        if pickup:
            begin,end = pickup
            blend = min(1.0,max(0.0,(t-begin)/(end-begin)))
            blend = blend*blend*(3-2*blend)
            grip = [x+(y-x)*blend for x,y in zip(stationary,grip)]
            tilt *= blend
        if settle:
            begin,end = settle
            blend = min(1.0,max(0.0,(t-begin)/(end-begin)))
            blend = blend*blend*(3-2*blend)
            grip = [x+(y-x)*blend for x,y in zip(grip,stationary)]
            tilt *= 1-blend
        angle = math.radians(tilt)
        for label,_,_,height in STACK:
            positions[label].append((t,(grip[0]+height*math.sin(angle),grip[1],
                                         grip[2]+height*math.cos(angle))))
        rotations.append((t,(0,tilt,0)))
    for label,asset,size,_ in STACK:
        mesh(scene,label,asset,size,positions[label],rotations)


def table(scene, x, y):
    mesh(scene,"Solid support table",TABLE,7.1,[(0,(x,y,0))])


def carry_pose(actor):
    keys(actor,[(0,{"arms.swing":84,"arms.raise":5,"head.nod":4})])
    actor.nospring("arms",0,100)


def episode():
    cafe = "cafeteria"
    reject = shot("01_table_taken",4.6,cafe,camera(tx=.4,ty=1.1,tz=3.0,dist=15.1,az=-27),
                  camera(tx=.24,ty=1.0,tz=2.85,dist=13.8,az=-20))
    table(reject,1.2,3.75)
    cake_stack(reject,stationary=(1.25,3.22,2.76))
    lead=avatar(reject,"GAX",-2.65,1.05,"happy")
    rival=avatar(reject,"Rival",3.6,1.12,"smug",31)
    keys(lead,[(0,{"rarm.swing":33}),(1.1,{"head.turn":-34,"rarm.swing":64}),
               (1.8,{"root.x":-3.3,"torso.pitch":-8,"arms.swing":32}),
               (3.8,{"head.nod":21,"arms.swing":9})])
    keys(rival,[(0,{"head.turn":23}),(1.35,{"root.x":2.65,"rarm.swing":80,"rarm.twist":-35}),
                (3.6,{"torso.roll":-8,"rarm.swing":28,"head.nod":-7})])
    emotion(lead,1.53,"shock");emotion(lead,2.55,"worried")
    graphic(reject,.1,2.3,"title","HỌ GẠT GAX KHỎI BÀN")
    graphic(reject,.25,4.35,"duel","0","860.000")
    cue(reject,1.71,"step_tile_2",.43);cue(reject,3.1,"ui_drop_2",.44)

    lift=shot("02_take_the_tray",4.4,cafe,camera(tx=-1.04,ty=.6,tz=3.3,dist=12,az=40,el=12),
              camera(tx=-.6,ty=.8,tz=3.25,dist=11.3,az=32,el=10))
    table(lift,-1.2,3.15)
    friend=avatar(lift,"Friend",-4.3,.9,"worried",-35)
    lead=avatar(lift,"GAX",-1.7,.45,"worried")
    keys(lead,[(0,{"torso.pitch":23,"rarm.swing":45,"larm.swing":45,"head.nod":15,"legs.swing":-17}),
               (1.38,{"arms.swing":82,"arms.raise":5,"torso.pitch":15,"head.nod":7}),
               (2.6,{"arms.swing":84,"arms.raise":5,"torso.pitch":0,"legs.swing":0,"head.nod":4}),
               (4.18,{"head.turn":8,"head.nod":11})])
    keys(friend,[(0,{"head.turn":-26}),(1.31,{"rarm.swing":65,"head.nod":-7}),
                 (3.65,{"rarm.swing":31,"head.turn":-35})])
    emotion(lead,2.64,"grin");emotion(friend,2.6,"happy")
    cake_stack(lift,lead,stationary=(-1.35,2.09,2.76),sway=lambda t:1.4*math.sin(t*7),
               pickup=(.99,1.58))
    cue(lift,.6,"cloth_2",.35);cue(lift,1.42,"plate_0",.66)
    cue(lift,2.6,"cloth_4",.42)

    wobble=shot("03_first_wobble",4.8,cafe,camera(tx=-2.1,ty=.1,tz=3.4,dist=13.4,az=55,el=12),
                camera(tx=-.15,ty=.5,tz=3.27,dist=12.1,az=45,el=10))
    lead=avatar(wobble,"GAX",-3.5,0,"grin",90)
    carry_pose(lead)
    stride(lead,.25,1.5,0,wobble,"carry")
    keys(lead,[(0,{"head.nod":2}),(1.46,{"head.nod":15,"head.tilt":11}),
               (2.42,{"head.nod":-8,"head.tilt":-14}),(3.26,{"head.nod":10}),
               (4.55,{"head.nod":17,"head.tilt":7})])
    emotion(lead,1.6,"shock");emotion(lead,3.4,"worried")
    cake_stack(wobble,lead,sway=lambda t:16*math.exp(-((t-2.0)/.65)**2)*math.sin(5*t))
    for t,n in ((.69,0),(1.37,2),(2.05,1),(2.73,3)):
        cue(wobble,t,f"step_tile_{n}",.52)
    cue(wobble,1.93,"plate_2",.48)

    retry=shot("04_grip_and_balance",5.65,cafe,camera(tx=-1.15,ty=.8,tz=3.25,dist=11.0,az=-38,el=12),
               camera(tx=.15,ty=1.05,tz=3.3,dist=12.8,az=-24,el=11))
    lead=avatar(retry,"GAX",-2.4,.16,"worried",45)
    carry_pose(lead)
    stride(lead,.48,1.05,1.35,retry,"carry")
    keys(lead,[(0,{"head.nod":18,"head.tilt":7}),(1.15,{"head.nod":-3,"head.tilt":-12}),
               (2.23,{"head.nod":8}),(3.1,{"head.nod":-8,"head.tilt":8}),
               (4.75,{"head.nod":6,"head.tilt":0})])
    emotion(lead,1.02,"shock");emotion(lead,3.32,"grin")
    cake_stack(retry,lead,sway=lambda t:9*math.sin(t*5)*max(0,1-t/5.4))
    for t,n in ((.95,1),(1.64,3),(2.33,2),(3.03,0)):
        cue(retry,t,f"step_tile_{n}",.43)
    cue(retry,2.12,"plate_1",.42)

    place=shot("05_cake_lands",6.1,cafe,camera(tx=1.1,ty=2.15,tz=3.52,dist=13.2,az=34,el=10),
               camera(tx=1.1,ty=2.53,tz=3.48,dist=12.5,az=14,el=10))
    lead=avatar(place,"GAX",1.15,1.24,"worried")
    rival=avatar(place,"Rival",4.4,2.16,"shock",24)
    friend=avatar(place,"Friend",-2.9,2.8,"happy",-40)
    table(place,1.2,4.4)
    carry_pose(lead)
    keys(lead,[(0,{"torso.pitch":3,"head.nod":5}),(1.45,{"torso.pitch":12,"root.y":1.56,"head.nod":15}),
               (2.16,{"torso.pitch":20,"larm.swing":80,"rarm.swing":80}),
               (2.73,{"arms.swing":58,"head.nod":19}),(3.36,{"arms.swing":16,"torso.pitch":3,"head.nod":-8}),
               (4.4,{"root.y":.89,"torso.pitch":-6,"head.turn":-27,"arms.swing":82}),
               (5.87,{"root.z":.12,"arms.swing":99,"head.turn":21})])
    keys(rival,[(0,{"head.turn":33,"rarm.swing":28}),(2.55,{"head.nod":7,"arms.swing":45}),
                (5.4,{"larm.swing":70,"head.turn":23})])
    keys(friend,[(0,{"head.turn":-28}),(3.26,{"rarm.swing":81}),(5.64,{"arms.swing":32,"head.nod":-11})])
    cake_stack(place,lead,stationary=(1.18,3.38,2.756),
               sway=lambda t:7.1*math.sin(t*5.2)*math.exp(-t*.7),settle=(1.32,2.25))
    emotion(lead,2.26,"joy");emotion(rival,3.66,"happy")
    graphic(place,2.75,5.9,"count","240.000","GAX")
    cue(place,.8,"cloth_3",.29);cue(place,2.25,"plate_0",.77)
    cue(place,3.5,"step_tile_1",.44);cue(place,4.07,"ui_confirm_1",.43)
    return [reject,lift,wobble,retry,place,*subscriber_ending(cafe,"1.000.000","yield")]
