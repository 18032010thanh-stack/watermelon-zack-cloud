"""Isolated BO Town opening previews, native Town Story Engine.
The two clips are visual WIP, not complete narrated episodes.
Run this installer against a fresh copy of the pinned public engine.
"""
from pathlib import Path
import json, sys, shutil
shutil.copyfile(Path(__file__).with_name('town_dressing.py'), Path(sys.argv[1])/'bounce/render/bo_town_dressing.py')

root=Path(sys.argv[1]).resolve()
lib=root/"bounce/render/setlib"
lib.mkdir(parents=True, exist_ok=True)
# Reuse checkpoint 04's connected town coordinates, roads and building footprints.
world={
"nodes":{"residential":[-72,0],"square":[-36,0],"main_street":[0,0],"alley":[36,0],"parking":[72,0],"intersection":[72,36],"outskirts":[108,36],"vacant_lot":[144,36],"market":[-36,36],"school":[-72,36],"bus_stop":[-36,-36],"lamp_street":[0,36],"park":[36,36],"garage":[108,0],"basketball":[144,0]},
"edges":[["residential","square"],["square","main_street"],["main_street","alley"],["alley","parking"],["parking","intersection"],["intersection","outskirts"],["outskirts","vacant_lot"],["square","market"],["market","school"],["residential","school"],["square","bus_stop"],["market","lamp_street"],["main_street","lamp_street"],["outskirts","garage"],["vacant_lot","basketball"],["lamp_street","park"],["park","intersection"],["park","alley"],["parking","garage"],["garage","basketball"]],
"buildings":[[-72,-25,22,12,13,2],[-100,0,16,22,13,2],[-72,61,29,12,15,2],[0,-22,28,17,24,3],[19,17,12,12,16,2],[36,-17,24,12,14,2],[108,-26,28,12,10,1]]}
(lib/"bo_town_world.json.data").write_text(json.dumps(world))
(lib/"bo_town.json").write_text(json.dumps(dict(use="Shared Bo town",look="night",surface="concrete",ambience=None,stage=[-120,-60,185,115],lanes=[],spots=[],regions=[])))
(lib/"bo_town.py").write_text('''
import json, os, math
from pathlib import Path
import bpy
from sets import Batch, mat, grass_mat, concrete_mat, asphalt_mat, plane
from sets_school import _round_tree
from mathutils import Vector
from bo_town_dressing import dress
W=json.loads((Path(__file__).parent/"bo_town_world.json.data").read_text())
def light(name,pos,energy,target=None,angle=70):
    d=bpy.data.lights.new(name,"SPOT" if target else "POINT")
    o=bpy.data.objects.new(name,d); bpy.context.scene.collection.objects.link(o)
    o.location=pos; d.energy=energy; d.color=(1,.88,.7)
    if target:
        o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
        d.spot_size=math.radians(angle); d.spot_blend=.35
    return d
def build(rng,lk):
    B=Batch("bo_town_static")
    grass=grass_mat("bo_grass"); road=asphalt_mat("bo_road"); paving=concrete_mat("bo_paving")
    glass=mat("bo_glass","#7593ad",.3); dark=mat("bo_metal","#354252",.55)
    white=mat("bo_paint","#e6dfca",.8); green=mat("bo_leaf","#4f8c45",.8); wood=mat("bo_wood","#805c43",.8)
    plane("bo_ground",-145,-85,195,135,-.05,grass)
    rects=[]
    for a,b in W["edges"]:
        x,y=W["nodes"][a]; u,v=W["nodes"][b]
        rects.append((min(x,u)-9,min(y,v)-9,max(x,u)+9,max(y,v)+9))
    xs=sorted({r[i] for r in rects for i in (0,2)}); ys=sorted({r[i] for r in rects for i in (1,3)})
    for x,u in zip(xs,xs[1:]):
        for y,v in zip(ys,ys[1:]):
            mx,my=(x+u)/2,(y+v)/2
            if any(a<=mx<=c and b<=my<=d for a,b,c,d in rects):
                B.box((mx,my,-.025),(u-x,v-y,.05),road)
    for x,y,w,h in [(-36,13,25,14),(-36,49,26,14),(-72,49,27,11),(72,-14,28,12),(36,49,28,14),(108,-13,27,12),(144,-22,29,24),(159,36,29,26)]:
        B.box((x,y,-.02),(w,h,.03),paving)
    for x in (-44,-36,-28):
        B.box((x,52,2),(5.8,2.6,.35),wood)
        for dx in (-2.35,2.35):
            for dy in (-.9,.9): B.box((x+dx,52+dy,.94),(.27,.27,1.88),wood)
        for dx in (-2.4,2.4):
            for dy in (-1,1):
                B.box((x+dx,52+dy,3),(.2,.2,6),dark)
        B.box((x,52,6.1),(6.5,3.7,.28),mat("bo_stall","#b8493e",.65))
    for x,y in ((23,67),(49,67),(24,73),(48,73)):
        _round_tree(B,x,y,1,green,wood,rng)
    for name in ("residential","square","main_street","parking","intersection","lamp_street","market","school","bus_stop","park","garage","basketball"):
        x,y=W["nodes"][name]
        if name=="lamp_street":
            # Pole outside the road; arm reaches over the pedestrian.
            B.box((x-10,y,4.6),(.35,.35,9.2),dark)
            B.box((x-5,y,9.3),(10.5,.45,.3),dark)
        else:
            B.box((x+11,y+11,4.6),(.35,.35,9.2),dark)
            B.box((x+11,y+10,9.3),(1,2.8,.3),dark)
    dress(B,W,rng,rects)
    B.build()
    # Soft directional fill only at night; avoid flattening the daytime gallery.
    if os.environ.get("BO_EP")=="world": return
    for name,energy,direction,color in [
        ("bo_front_fill",0.85,(0,-1,-0.65),(0.81,0.89,1.0)),
        ("bo_side_fill",0.55,(-1,0.2,-0.55),(1.0,0.88,0.74))]:
        d=bpy.data.lights.new(name,"SUN"); o=bpy.data.objects.new(name,d)
        bpy.context.scene.collection.objects.link(o)
        o.rotation_euler=Vector(direction).to_track_quat("-Z","Y").to_euler()
        d.energy=energy; d.color=color; d.angle=.3
        if hasattr(d,"use_shadow"): d.use_shadow=False
    if os.environ.get("BO_EP")=="ep02":
        lamp=light("story_lamp",(0,36,9),2600,(0,36,0),55)
        lamp.keyframe_insert("energy",frame=1)
        lamp.keyframe_insert("energy",frame=20)
        lamp.energy=0; lamp.keyframe_insert("energy",frame=21)
        light("night_fill",(9,45,14),1400)
    elif os.environ.get("BO_EP")=="ep01":
        light("street_fill",(6,11,16),3800)
        light("rim",(-17,-9,18),5200)
''')
creatures=root/"bounce/render/creatures.py"
with creatures.open("a",encoding="utf8") as f:
    f.write('''
# BO-specific variants; preserve every original creature.
_original_bo_build=build
STYLES=STYLES+("bo_eyeless","bo_shadow")
def build(style_spec,loc=(0,0,0),yaw=0.0,scale=1.0):
    if style_spec not in ("bo_eyeless","bo_shadow"):
        return _original_bo_build(style_spec,loc,yaw,scale)
    k=proplib.Kit(style_spec)
    if style_spec=="bo_eyeless":
        native_box=k.box
        def box(size,loc,color,*a,**kw):
            # Keep original stone rig/arm geometry, remove visual eye surfaces and glowing cracks.
            if abs(loc[1]-1.78)<.001 and abs(loc[2]-6.95)<.001:
                return native_box(size,loc,"#29313d",*a,**{**kw,"emit":0})
            return native_box(size,loc,"#424b58" if color=="#b3b6b8" else "#29313d",*a,**{**kw,"emit":0})
        k.box=box
        gatekeeper(k,pose="reach")
    else:
        black="#08090e"
        k.box((2,1,2),(0,0,3),black,bevel=.08)
        k.box((1.65,1.45,1.4),(0,0,4.7),black,bevel=.12)
        for x in (-1.5,1.5): k.box((.9,.9,2),(x,.3,3.2),black,rot=(-32,0,0),bevel=.07)
        for x in (-.5,.5): k.box((.95,.9,2),(x,0,1),black,bevel=.07)
    k.root.location=loc; k.root.rotation_euler=(0,0,math.radians(yaw)); k.root.scale=(scale,)*3
    return k.root
''')
# Keep the actual story creature visible; the original moving-prop auto-hide is for accidental foreground blockers.
with (root/"bounce/render/sets.py").open("a",encoding="utf8") as f:
    f.write('''
_bo_original_prop=prop
def prop(p,fps=24):
    out=_bo_original_prop(p,fps)
    if p.get("style") in ("bo_eyeless","bo_shadow") and MOVERS:
        MOVERS.pop()
    return out
''')
scene=root/"bounce/scenes/bo_opening.py"
scene.write_text('''
import os,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/x) for x in ("core","moves","camera")]
import anim, shots as C, walk as W, act as A
def build():
    ep=os.environ["BO_EP"]
    if ep in ("world","world_night"):
        views=[(-72,-14,12,0),(-36,17,10,180),(0,0,12,90),(36,0,12,0),(72,-17,8,180),(72,36,12,135),(108,36,12,90),(159,36,8,180),(-36,49,9,180),(-72,49,12,180),(-36,-48,8,180),(0,36,12,90),(36,55,9,180),(108,-20,10,180),(144,-24,12,180),(-72,-25,8,15),(108,-22,7,180),(0,-16,10,25)]
        S=anim.Scene("town_gallery",duration=float(len(views)),set_name="bo_town")
        S.look="night" if ep=="world_night" else "day"
        for i,(x,y,h,az) in enumerate(views):
            C.shot(S,float(i),dict(pos=(x,y,0),size=(16,14,h)),size="wide",height="high",az=az,world_az=True,move="hold")
        return S
    S=anim.Scene(ep+"_opening",duration=5.0,set_name="bo_town")
    S.look="night"
    if ep=="ep01":
        bo=S.actor("bo",avatar="red",x=5,y=2,yaw=90)
        dad=S.actor("dad",avatar="dad",x=9,y=2,yaw=90)
        S.props.append(dict(kind="turkey",style="bo_eyeless",pos=(-15,0,-12),yaw=-90,scale=3.1,path=[(0,-15,0,-90,-12,16),(.9,-15,0,-90,0,12),(2.2,-12,0,-90,0,6),(5,-7,0,-90,0,12)]))
        giant=dict(pos=(-11,0,0),size=(12,9,24))
        A.shock(bo,.8); A.shock(dad,1.0)
        W.walk(bo,1.4,20,2,scene=S,gait="run")
        W.walk(dad,1.65,23,2,scene=S,gait="run")
        C.shot(S,0,[bo,dad,giant],size="wide",height="high",az=0,world_az=True,move="pull",amount=.3)
        C.shot(S,2.35,[bo,dad,giant],size="wide",height="high",az=-20,world_az=True,move="pull",follow=True)
    else:
        dad=S.actor("dad",avatar="dad",x=0,y=36,yaw=0)
        bo=S.actor("bo",avatar="red",x=6,y=36,yaw=35)
        S.props.append(dict(kind="turkey",style="bo_shadow",pos=(0,36,-6),yaw=0,scale=.01,path=[(0,0,36,-90,-6,0,.01),(.85,0,36,-90,-6,0,.01),(1.5,0,35,-90,-1,0,.65),(2.2,-1,35,-90,0,0,1.15),(3,-3,35,-90,0,0,1.35),(5,9,35,-90,0,0,1.35)]))
        A.shock(dad,1.05); A.shock(bo,1.3)
        W.walk(dad,2.35,18,36,scene=S,gait="run")
        W.walk(bo,2.55,24,36,scene=S,gait="run")
        C.shot(S,0,[dad,bo],size="wide",height="high",az=0,world_az=True,move="orbit",orbit=22)
        C.shot(S,1.0,[dad,dict(pos=(0,35,0),size=(4,3,6))],size="medium",height="chest",az=-28,world_az=True,move="orbit",orbit=28)
        C.shot(S,2.6,[dad,bo],size="wide",height="high",az=165,world_az=True,move="pull",follow=True)
    return S
''')
print("Installed BO Town opening scene and shared world")
