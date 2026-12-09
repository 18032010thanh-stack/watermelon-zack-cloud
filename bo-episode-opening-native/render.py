"""Actual episode opening staging on the frozen full native city.
No source blend save, no private narration text in public CI.
Render four review frames per episode at 540x960, using the author's actual Scene.bake and renderer.
Draft action timing only; final episode narration has not been generated.
"""
import bpy, pathlib, sys, json, math, os
from mathutils import Vector
out,engine,ep= sys.argv[sys.argv.index("--")+1:]
out=pathlib.Path(out).resolve();engine=pathlib.Path(engine).resolve();out.mkdir(parents=True,exist_ok=True)
assert ep in ("EP01","EP02")
B=engine/"bounce"
sys.path[:0]=[str(B/x) for x in ("core","moves","camera","render")]
import anim,act,walk,sets as bsets,creatures,proplib
scene=bpy.context.scene
native_count=len(scene.objects)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def floor(x,y):
    ok,p,n,i,o,m=scene.ray_cast(dg,(x,y,5.5),(0,0,-1),distance=12)
    if not ok or not o.name.lower().startswith(("road_","sidewalk","crosswalk")):raise RuntimeError("invalid native support at "+str((x,y))+": "+(o.name if ok else "none"))
    return float(p.z),o.name
FPS=24
S=anim.Scene(ep+"_opening_actual",duration=10.704 if ep=="EP01" else 12.229,set_name="modern_city_native")
bsets.SET_LOOK["modern_city_native"]="night"
S.look=dict(exposure=.45,sat=1.04,contrast=.02,ambient=dict(color="#9ba7cf",strength=.75),sun=dict(energy=3.6,elev=48,az=-35,color="#d8e5ff",angle=6))
rays=[]
def check(x,y):
    z,n=floor(x,y);rays.append({"xy":[x,y],"z":z,"object":n});return z
if ep=="EP01":
    # Road J04, existing native intersection, not the old procedural stand-in.
    # Keep the staging in the same junction, avoiding the detected manhole.
    # Search actual native support; never allow the failed ray by name alone.
    def choose_line(x0,y0,length,width):
        attempts=[]
        for dy in (0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6):
            yy=y0+dy
            try:
                heights=[floor(x0+j*.25,yy+off)[0] for j in range(round(length/.25)+1) for off in (0,-width,width)]
                if max(heights)-min(heights)<.7:
                    attempts.append(dict(y=yy,support=True));return yy,attempts
            except RuntimeError as e:
                attempts.append(dict(y=yy,error=str(e)))
        raise RuntimeError("no continuous native road support: "+repr(attempts))
    gx=598.
    gy,giant_attempts=choose_line(gx,-322.5,4,1.0)
    gz=check(gx,gy)
    x=622.
    y,bo_attempts=choose_line(x,-320.,8,.55)
    z=check(x,y)
    (out/"EP01_LANE_QA.json").write_text(json.dumps(dict(giant=giant_attempts,bo=bo_attempts),indent=2))
    bo=S.actor("bo",avatar="jax",x=x,y=y,yaw=90)
    act.shock(bo,2.15)
    walk.walk(bo,3.05,630.,y,scene=S,gait="run")
    # Two separated residents illustrate relative sound intensity.
    def resident_site(candidates):
        for px,py in candidates:
            try:return px,py,check(px,py)
            except RuntimeError:pass
        raise RuntimeError("No supported resident staging site")
    qx,qy,qz=resident_site([(gx-14+dx,gy+dy) for dx in (0,-4,4,-8,8) for dy in (0,-2,2,-4,4)])
    lx,ly,lz=resident_site([(636+dx,y+dy) for dx in (0,4,-4,8,-8) for dy in (0,-3,3,-5,5) if abs(636+dx-630)>3])
    quiet=S.actor("quiet_resident",avatar="kai",x=qx,y=qy,yaw=-90)
    loud=S.actor("loud_resident",avatar="dad",x=lx,y=ly,yaw=90)
    quiet.visible=[(0,False),(7.76,True)];loud.visible=[(0,False),(7.76,True)]
    quiet.move(7.88,.25,{"rarm.swing":60,"larm.swing":55},ease="smooth")
    loud.move(8.55,.30,{"rarm.swing":105,"larm.swing":100,"head.nod":-8},ease="smooth")
    S.effect(8.06,"impact",pos=(qx,qy,qz+3.5),radius=.8,n=3,frames=15)
    S.effect(8.95,"impact",pos=(lx,ly,lz+4.3),radius=3.0,n=9,frames=24)
    def toward(px,py):return math.degrees(math.atan2(-(px-(gx+4)),py-gy))
    def near(a,b):return a+360*round((b-a)/360)
    qa=near(toward(qx,qy),-62);la=near(toward(lx,ly),qa)
    S.props.append(dict(kind="turkey",style="bo_eyeless",pos=(gx,gy,gz-13),yaw=-90,scale=3.7,path=[(0,gx,gy,-90,gz-20,5),(1.5,gx+1,gy,-90,gz-12,5),(3.9,gx+3,gy,-90,gz,2),(4.47,gx+3,gy,-90,gz,0),(7.76,gx+4,gy,-62,gz,0),(8.14,gx+4,gy,-62,gz,0),(8.60,gx+4,gy,qa,gz,0),(9.03,gx+4,gy,qa,gz,0),(9.80,gx+4,gy,la,gz,0),(10.70,gx+6,gy,la,gz,0)]))
    # Frame the whole threat and Bo, then isolate the eyeless face without clipping it.
    c=S.cut(0,tx=611,ty=(gy+y)/2,tz=gz+10,dist=64,az=-70,el=10,fov=54)
    c.move(0,4.4,tx=612,dist=79,tz=gz+14.6,az=-62)
    c=S.cut(4.471519,tx=602,ty=gy,tz=gz+23.3,dist=49,az=-60,el=5,fov=50)
    c.move(4.471519,3.1,dist=46,az=-45)
    c=S.cut(7.76,tx=(qx+lx)/2,ty=gy,tz=gz+12.0,dist=103,az=0,el=15,fov=57)
    c.move(7.76,2.9,dist=97,tz=gz+12.5)
    sample=[190,198,207,218,236,256]
else:
    # Real lamp mesh bulbs.024, native sidewalk west of J01–J04 road.
    # The previous centerline intersects native frame.002.
    # Keep the same native lamp and sidewalk area, select a supported nearby lane.
    # This is only a foot-support check, not full body/vehicle clearance.
    y=-173.8
    lane_attempts=[]
    x=None
    for dx in (0,-.8,.8,-1.6,1.6,-2.4,2.4,-3.2,3.2,-4,4):
        xx=574.4+dx
        failures=[];heights=[]
        for j in range(105):
            yy=-176.9+j*.1
            for ox in (0,-.55,.55):
                ok,p,n,i,o,m=scene.ray_cast(dg,(xx+ox,yy,5.5),(0,0,-1),distance=12)
                if not ok or not o.name.lower().startswith(("road_","sidewalk","crosswalk")):
                    failures.append((round(xx+ox,2),round(yy,2),o.name if ok else "none"))
                    break
                heights.append(float(p.z))
            if failures:break
        lane_attempts.append(dict(x=xx,first_obstruction=failures[:1],height_range=(max(heights)-min(heights)) if heights else None))
        if not failures and heights and max(heights)-min(heights)<.7:
            x=xx;break
    (out/"EP02_LANE_QA.json").write_text(json.dumps(lane_attempts,indent=2))
    if x is None:raise RuntimeError("No continuous native support in the lamp staging area")
    z=check(x,y);check(x,-166.5)
    lamp_target=(x,y,z+2.5)
    owner=S.actor("pedestrian",avatar="ben",x=x,y=y,yaw=-90)
    act.shock(owner,3.1)
    walk.walk(owner,5.4,x,-166.5,scene=S,gait="run")
    sh=S.actor("live_shadow",avatar="ben",x=x,y=y-.25,yaw=-90)
    sh.visible=[(0,False),(3.1,True)]
    walk.walk(sh,3.35,x,y-3,scene=S,gait="walk")
    walk.walk(sh,5.65,x,-170.2,scene=S,gait="run")
    c=S.cut(0,tx=x,ty=-176,tz=z+9.8,dist=35,az=-82,el=8,fov=52)
    c.move(0,3.05,dist=31,tz=z+9.8)
    c=S.cut(3.6,tx=x,ty=y-1.2,tz=z+2.8,dist=17,az=-90,el=14,fov=50)
    c.move(3.6,1.65,dist=18,tz=z+3.2,az=-82)
    c=S.cut(5.27356,tx=x,ty=-171,tz=z+3.7,dist=20,az=-95,el=14,fov=51)
    c.move(5.27356,3.2,ty=-168.8,dist=23)
    rescuer_pos=None
    for xx,yy in [(x,-163.3),(x,-162.6),(x+2,-165),(x-2,-165),(x+3,-166.5),(x,-170.5)]:
        try:rescuer_pos=(xx,yy,check(xx,yy));break
        except RuntimeError:pass
    if rescuer_pos is None:raise RuntimeError("No supported light rescuer site")
    rx,ry,rz=rescuer_pos
    yaw=math.degrees(math.atan2(-(x-rx),-166.5-ry))
    rescuer=S.actor("jax_rescuer",avatar="jax",x=rx,y=ry,yaw=yaw)
    rescuer.visible=[(0,False),(8.662,True)]
    rescuer.move(8.662,.25,{"rarm.swing":88,"rarm.raise":-6},ease="smooth")
    c=S.cut(8.662,tx=(x+rx)/2,ty=(-166.5+ry)/2,tz=z+2.5,dist=21,az=-88,el=14,fov=50)
    c.move(8.662,3.5,dist=18,tz=z+2.6,az=-78)
    sample=[209,223,232,245,263,292]
# A 3s diagnostic strip, 0.25s steps, native 24fps bake unchanged.
# Include the last prior review frame for EP01 face QA separately.
if os.environ.get("BO_OPENING_QA_MODE")=="motion":
    sample=[190,198,207,218,236,256] if ep=="EP01" else [209,223,232,245,263,292]
data=S.bake(FPS)
if ep=="EP02":
    first=round(9.3*FPS);last=round(10.65*FPS)
    start=tuple(data["frames"][first]["actors"]["live_shadow"]["loc"])
    for i in range(first,len(data["frames"])):
        fr=data["frames"][i]["actors"];sh=fr["live_shadow"];owner=fr["pedestrian"]
        u=min(1,(i-first)/max(1,last-first))
        sh["loc"]=[a+(b-a)*u for a,b in zip(start,owner["loc"])]
        sh["vis"]=i<last
# Resolve floor against native road/sidewalk before creating actors. Cache at 0.1-unit intervals.
cache={}
for fr in data["frames"]:
    for name,st in fr["actors"].items():
        ax,ay,az=st["loc"];k=(round(ax,1),round(ay,1))
        if k not in cache:cache[k]=check(*k)
        st["loc"]=[ax,ay,az+cache[k]]
assert all(1<=f<=len(data["frames"]) for f in sample)
bake=out/"opening-bake.json";bake.write_text(json.dumps(data))
# Author's exact set lighting and grade, without generating a replacement town.
def native_build(name,sc,lk):
    bsets.sky(sc,"night",lk)
    s=lk["sun"];bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    def fill(name,pos,target,energy,size,color):
        d=bpy.data.lights.new(name,"AREA");d.energy=energy;d.shape="DISK";d.size=size;d.color=color
        o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=pos
        o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    if ep=="EP01":
        fill("EP01_key", (625,-303,39),(604,gy,gz+18),4200,17,(.78,.86,1))
        fill("EP01_rim", (591,-345,35),(601,gy,gz+18),4200,12,(.62,.76,1))
    if ep=="EP02":
        fill("EP02_moon_fill",(590,-185,17),lamp_target,3600,12,(.68,.80,1))
        bulb=sc.objects["bulbs.024"]
        corners=[bulb.matrix_world@Vector(v) for v in bulb.bound_box]
        p=sum(corners,Vector((0,0,0)))/8
        d=bpy.data.lights.new("EP02_native_lamp_light","SPOT");o=bpy.data.objects.new("EP02_native_lamp_light",d);sc.collection.objects.link(o)
        o.location=(p.x,p.y,min(v.z for v in corners)-1.4);o.rotation_euler=(Vector(lamp_target)-o.location).to_track_quat("-Z","Y").to_euler()
        d.energy=28000;d.color=(1,.82,.52);d.spot_size=math.radians(64);d.spot_blend=.32
        material=bsets.emit_mat("EP02_private_bulb","#ffe3ad",3.0)
        # The visible native lantern glass, not only the occluded bulb, must glow.
        for ob in (bulb,sc.objects["lantern_glass.024"]):
            for slot in ob.material_slots:slot.material=material
        strength=next(n for n in material.node_tree.nodes if n.type=="EMISSION").inputs["Strength"]
        off=round(3.1*FPS)+1
        for f,e,a in [(1,28000,3.),(off-1,28000,3.),(off,0,.04)]:
            d.energy=e;d.keyframe_insert("energy",frame=f);strength.default_value=a;strength.keyframe_insert("default_value",frame=f)
    return dict(night=True,look=lk)
bsets.build=native_build
if ep=="EP01":
    # Existing gatekeeper recipe, omit eye meshes rather than merely recoloring eyes.
    original=creatures.build
    def eyeless(style,loc=(0,0,0),yaw=0,scale=1):
        if style!="bo_eyeless":return original(style,loc,yaw,scale)
        k=proplib.Kit("bo_eyeless")
        box=k.box
        def dark_box(size,pos,color,*args,**kw):
            if abs(pos[1]-1.78)<.001 and abs(pos[2]-6.95)<.001:return None
            if kw.get("emit",0):kw["emit"]=0;color="#1d232a"
            else:color={"#a2a6aa":"#303841","#b3b6b8":"#414952","#4f9a3f":"#39483c"}.get(color,color)
            return box(size,pos,color,*args,**kw)
        k.box=dark_box;creatures.gatekeeper(k,pose="down")
        # Reuse existing arm pivots; keep long hands below the eyeless face.
        for arm in k.root.children:
            if not arm.name.startswith("gk_arm_"):continue
            sx=-1 if arm.name.startswith("gk_arm_L") else 1
            for t,rx,ry,rz in [(0,34,sx*12,sx*3),(1.5,38,sx*15,sx*6),(3.9,33,sx*14,sx*2),(4.5,34,sx*12,0),(5.5,39 if sx==-1 else 33,sx*14,sx*4),(7.76,34,sx*12,sx*2)]:
                arm.rotation_euler=tuple(math.radians(v) for v in (rx,ry,rz))
                arm.keyframe_insert("rotation_euler",frame=round(t*FPS)+1)
        k.root.location=loc;k.root.rotation_euler=(0,0,math.radians(yaw));k.root.scale=(scale,)*3
        return k.root
    creatures.STYLES=creatures.STYLES+("bo_eyeless",);creatures.build=eyeless
    original_prop=bsets.prop
    def prop(p,fps=24):
        result=original_prop(p,fps)
        if p.get("style")=="bo_eyeless" and bsets.MOVERS:bsets.MOVERS.pop()
        return result
    bsets.prop=prop
# Execute exact author renderer, only bypass fresh-scene reset and select review frames.
renderer=B/"render/blender_render.py";code=renderer.read_text(encoding="utf-8")
def replace(a,b):
    global code
    assert code.count(a)==1,a
    code=code.replace(a,b,1)
replace("bpy.ops.wm.read_factory_settings(use_empty=True)","# native scene loaded by command; do not reset")
if ep in ("EP01","EP02"):
    sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"bo-scene-props"))
    anchor="    rig = rbx_import.import_avatar(adir, name)"
    replace(anchor,'''    if avatar=="jax":
        from jax_outfit import import_jax
        rig=import_jax(os.path.join(ROOT,"assets","avatars_classic"),name,shirt="jax")
    else:
        rig = rbx_import.import_avatar(adir, name)''')
if ep=="EP02":
    anchor="# hand props (phone / camera)"
    insert="""# Dark duplicate uses the actual owner's mesh; no new character rig.
_shadow=rigs["live_shadow"]
_shadow_mat=bsets.mat("EP02_shadow_private","#08090e",rough=.95,spec=0)
for _ob in _shadow["collection"].objects:
    if _ob.type=="MESH":
        for _slot in _ob.material_slots:_slot.material=_shadow_mat
for _f,_s in [(1,(1,1,.025)),(75,(1,1,.025)),(87,(1,1,.06)),(106,(1,1,.65)),(128,(1.18,1.18,1.18)),(208,(1.28,1.28,1.28)),(224,(1.28,1.28,1.28)),(242,(.8,.8,.5)),(257,(.05,.05,.015))]:
    _shadow["root"].scale=_s;_shadow["root"].keyframe_insert("scale",frame=_f)
"""
    replace(anchor,insert+"\n"+anchor)
    anchor="# hand props (phone / camera)"
    insert='''import small_props as _rule_props
_rule_props.register()
_rule_arm=rigs["jax_rescuer"]["parts"]["Right Arm"]
_rule_light=_rule_props.proplib.build("bo_flashlight",parent=_rule_arm)
_rule_light.location=(0,0,-1.38)
_rule_lamps=_rule_props.set_lamps(_rule_light,False,energy=5500,angle_deg=38)
'''
    replace(anchor,insert+"\n"+anchor)
review_loop="\nfor _frame in "+repr(sample)+":\n    scene.frame_set(_frame)\n"
if ep=="EP02":
    review_loop += """    from mathutils import Vector
    bpy.context.view_layer.update()
    _owner=rigs["pedestrian"]["parts"]["Torso"].matrix_world.translation
    _origin=_rule_arm.matrix_world@Vector((0,0,-1.38))
    _direction=_owner-_origin
    _worldrot=_direction.to_track_quat('Y','Z')
    _rule_light.rotation_euler=(_rule_arm.matrix_world.to_quaternion().inverted()@_worldrot).to_euler()
    for _ob in _rule_light.children_recursive:
        _ob.hide_render=(_frame<209)
    _rule_props.set_lamps(_rule_light,_frame>=224,energy=5500,angle_deg=38)
    bpy.context.view_layer.update()
"""
review_loop+="    scene.render.filepath=os.path.join(outdir, f'{_frame:04d}.png')\n    bpy.ops.render.render(write_still=True)"
replace("bpy.ops.render.render(animation=True)",review_loop)
(out/"STAGING.json").write_text(json.dumps(dict(episode=ep,source_native_objects=native_count,ground_rays=rays,frames=sample,fps=FPS,duration=S.duration,status="OPENING_VISUAL_QA_PENDING",note="Actual author bake + native scene; sampled frames only; not full clip; draft voice timing, no audio uploaded."),indent=2))
sys.argv=["blender","--",str(bake),str(out),"--res","540x960","--samples","16","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(renderer),"exec"),{"__file__":str(renderer),"__name__":"__main__"})
