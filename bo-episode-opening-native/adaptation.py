"""Beat 02 production staging on the frozen native town, actual R6 motion.
Only shot-dependent additions; no source blend saved, no private narration.
Local scene time is provisional; source draft line boundaries recorded separately.
"""
import bpy, pathlib, sys, json, math, time
from mathutils import Vector
out,engine,ep=sys.argv[sys.argv.index("--")+1:]
out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True);engine=pathlib.Path(engine).resolve()
sys.path[:0]=[str(engine/"bounce"/s) for s in ("core","moves","render","camera")]+[str(engine/"blender"),str(pathlib.Path(__file__).resolve().parent.parent/"bo-scene-props")]
import anim,act,walk,rbx_import,proplib,small_props,large_props
from jax_outfit import import_jax
small_props.register();large_props.register()
sc=bpy.context.scene;native=set(bpy.data.objects)
sc.render.engine="BLENDER_EEVEE";sc.render.resolution_x=432;sc.render.resolution_y=768;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG"
if hasattr(sc,"eevee"):
    for key in ("taa_samples","taa_render_samples"):
        if hasattr(sc.eevee,key):setattr(sc.eevee,key,8)
sc.world=bpy.data.worlds.new("adaptation night");sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.10,.14,.25,1);bg.inputs[1].default_value=.45
sc.view_settings.exposure=0.0
def light(name,kind,pos,target,energy,color=(.83,.91,1),size=8):
    d=bpy.data.lights.new(name,kind);d.energy=energy;d.color=color
    if kind=="AREA":d.shape="DISK";d.size=size
    if kind=="SUN":d.angle=.12
    if kind=="SPOT":d.spot_size=math.radians(48);d.spot_blend=.28
    o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler();return o
sun=light("adaptation moon","SUN",(20,20,40),(0,0,0),1.35)
cam=bpy.data.objects.new("adaptation camera",bpy.data.cameras.new("adaptation camera"));sc.collection.objects.link(cam);sc.camera=cam
cam.data.type="PERSP";cam.data.clip_end=10000;cam.data.lens=36
keep=set(bpy.data.objects);rows=[]
ground={"Part.170","Part.171","Part.173","Part.174","Part.175","Part.176","Part.177"}
def support(x,y):
    dg=bpy.context.evaluated_depsgraph_get()
    ok,p,n,_,o,_=sc.ray_cast(dg,(x,y,4.5),(0,0,-1),distance=9)
    if not ok or not(o.name in ground or o.name.lower().startswith(("road_","sidewalk","crosswalk"))) or n.z<.88:raise ValueError("unsupported "+str((x,y))+": "+(o.name if ok else "none"))
    return p.z
def choose(base,half):
    # One neighbourhood search, no speculative render loop.
    for dx,dy in sorted(((dx,dy) for dx in range(-16,17,4) for dy in range(-16,17,4)),key=lambda q:q[0]**2+q[1]**2):
        x,y=base[0]+dx,base[1]+dy
        try:
            vals=[support(x+i,y+j) for i in (-half[0],0,half[0]) for j in (-half[1],0,half[1])]
            if max(vals)-min(vals)<.55:return x,y,support(x,y)
        except ValueError:pass
    raise ValueError("no sampled site "+str(base))
def kit(name,x,y,z):
    k=proplib.Kit(name);k.root.location=(x,y,z);return k
def prop(kind,x,y,z,yaw=0):
    root=proplib.build(kind);root.location=(x,y,z);root.rotation_euler.z=math.radians(yaw);return root
def pose(rig,st,z):
    rig["root"].location=(st["loc"][0],st["loc"][1],st["loc"][2]+z);rig["root"].rotation_euler=(0,0,st["yaw"])
    for n,e in st["joints"].items():
        j=rig["joints"][n];j.rotation_mode=anim.JOINT_ORDER.get(n,"XYZ");j.rotation_euler=e
def cast(S,name,avatar,x,y,yaw=0):
    a=S.actor(name,avatar=avatar,x=x,y=y,yaw=yaw)
    rig=import_jax(engine/"assets/avatars_classic",name,shirt="jax") if avatar=="jax" else rbx_import.import_avatar(str(engine/"assets/avatars_classic"/avatar),name)
    if avatar=="red":small_props.remove_bo_beanie(rig,name)
    return a,rig
def table(k,padded=False):
    k.box((5.6,3,.23),(0,0,3),"#9a7855")
    for i in (-2.4,2.4):
        for j in (-1.2,1.2):
            k.box((.32,.32,2.9),(i,j,1.45),"#604b3d")
            if padded:k.box((.72,.72,.62),(i,j,.32),"#e5ddcb",rough=1,bevel=.12)
def hat(rig,kind,z,width=1):
    r=proplib.build(kind,parent=rig["parts"]["Head"]);r.location=(0,0,z);r.scale=(width,width,1);return r
def show_lamp(o,on):
    m=o.data.materials[0]
    if not o.get("private"):
        m=m.copy();o.data.materials[0]=m;o["private"]=True
    n=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    n.inputs["Emission Strength"].default_value=3 if on else 0
def render(name,focus,offset,frame):
    cam.location=Vector(focus)+Vector(offset);cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=str(out/(name+".png"));bpy.context.view_layer.update()
    t=time.perf_counter();bpy.ops.render.render(write_still=True);return round(time.perf_counter()-t,2)
def stage(role,base,half,times):
    x,y,z=choose(base,half);S=anim.Scene(ep+"_"+role,duration=3.2);rigs={};actions={}
    def person(name,avatar,dx,dy,yaw=0):
        a,r=cast(S,name,avatar,x+dx,y+dy,yaw);rigs[name]=r;return a,r
    k=kit(role,x,y,z);focus=(x,y,z+2.8);offset=(9,14,5);frames=[7,48]
    if role=="market":
        table(k,padded=ep=="EP01")
        if ep=="EP01":
            basket=prop("bo_bread_basket",x,y,z+3.14);basket.parent=k.root;basket.location=(0,0,3.14)
            a,r=person("vendor","dad",0,-2.6)
            a.move(.2,.55,{"rarm.swing":65,"larm.swing":65},ease="smooth")
            a.move(1.0,.7,{"rarm.swing":72,"larm.swing":72,"torso.pitch":12},ease="smooth")
            # Move the entire padded table, not detached legs.
            actions["table"]=k.root
            focus=(x,y,z+1.8);offset=(7,12,3.5)
        else:
            # No supplied fish prop in the author model index; simple
            # recognizable small fish using existing Kit, no external asset.
            for i in (-1.6,0,1.6):
                k.sphere(.48,(i,0,3.35),"#8eacb9",scale=(1.7,.7,.48))
                k.box((.34,.48,.16),(i-.66,0,3.35),"#7997a5",rot=(0,0,30),bevel=.04)
                k.sphere(.055,(i+.46,.18,3.42),"#18232b")
            a,r=person("vendor","dad",0,-2.6)
            a.move(.2,.6,{"head.nod":20,"rarm.swing":55},ease="smooth")
            actions["headlamp"]=hat(r,"bo_headlamp",.5562100172,1.15)
            small_props.set_lamps(actions["headlamp"],True,energy=180,angle_deg=48)
            focus=(x,y-.6,z+3.8);offset=(6,12,3)
    elif role=="school":
        k.box((8,.4,1.1),(0,-2,4.8),"#596977")
        for i in (-3.7,3.7):k.box((.4,.4,5),(i,-2,2.5),"#596977")
        lamp=k.box((.72,.28,.65),(0,-1.72,4.85),"#f4ca67",emit=3,bevel=.08)
        actions["signal"]=lamp
        a,r=person("student","jax",-1.7,2,0);b,rr=person("peer","kai",1.8,2,0)
        if ep=="EP01":
            a.move(.5,.3,{"head.turn":-25,"rarm.swing":35},ease="smooth");b.move(.55,.3,{"head.turn":25},ease="smooth")
            walk.walk(a,1.1,x-1.7,y+4,scene=S,gait="walk")
            walk.walk(b,1.25,x+1.8,y+4,scene=S,gait="walk")
        else:
            # A bag and lamp attach to torso and follow the existing R6 motion.
            bag=proplib.Kit("school_bag");bag.root.parent=r["parts"]["Torso"];bag.root.location=(0,-.72,0)
            bag.box((1.45,.55,1.55),(0,-.25,0),"#355779",bevel=.13)
            bag.box((1.16,.22,.55),(0,-.62,-.32),"#51769a",bevel=.08)
            l=proplib.build("bo_flashlight",parent=bag.root);l.location=(.62,-.55,-.35);l.rotation_euler=(math.radians(-90),0,0);l.scale=(.75,)*3
            small_props.set_lamps(l,True,energy=100,angle_deg=48)
            walk.walk(a,.35,x-1.7,y+4,scene=S,gait="walk");walk.walk(b,.55,x+1.8,y+4,scene=S,gait="walk")
            offset=(11,-7,5.5)
        focus=(x,y+1,z+3)
        if ep=="EP01":offset=(11,9,4.5)
    elif role=="ice_van":
        van=prop("bo_ice_van",x,y,z)
        a,r=person("ice_seller","ben",5.9,-4.0,-90)
        a.move(.25,.65,{"rarm.swing":90,"rarm.raise":10},ease="smooth")
        # Visible speaker switch and indicator on the serving-side panel.
        k.box((.16,.78,.65),(5.14,-3.8,3.8),"#303a44",bevel=.03)
        lamp=k.box((.08,.23,.23),(5.25,-3.8,4.0),"#eab247",emit=3,bevel=.03);actions["signal"]=lamp
        focus=(x+4,y-3.5,z+4.8);offset=(15,-11,6)
    elif role=="resident":
        a,r=person("neighbor","red",0,0,0);prop("bo_open_bin",x+4,y,z);prop("bo_bin_lid",x+4,y,z+5.55)
        if ep=="EP01":
            # Soft slippers parented to the actual lower limbs.
            for n in ("Left Leg","Right Leg"):
                ob=proplib.Kit("soft_slipper");ob.root.parent=r["parts"][n]
                ob.box((1.12,1.45,.34),(0,.21,-.86),"#ece2d0",rough=1,bevel=.13)
            walk.walk(a,.25,x,y+2,scene=S,gait="walk");a.move(1.5,.35,{"torso.pitch":-8,"rarm.swing":35},ease="smooth")
        else:
            # Retain user-selected four-lamp option 04.
            l=hat(r,"bo_four_lamp_hat",.5062100172);small_props.set_lamps(l,True,energy=125,angle_deg=45)
            a.move(.25,.5,{"rarm.swing":90,"larm.swing":30,"torso.pitch":-8},ease="smooth")
            a.move(1.2,.55,{"rarm.swing":65,"larm.swing":65},ease="smooth")
        focus=(x+1,y,z+2.8);offset=(8,12,3.5)
    elif role=="bus":
        # Native bus-stop anchor; use original author school bus recipe.
        import sets_school
        bus=sets_school.school_bus((x,y-8,z),90)
        a,r=person("neighbor","red",0,13,0)
        sh,sr=person("shadow","red",0,10,0)
        for ob in sr["collection"].objects:
            if ob.type=="MESH":
                m=bpy.data.materials.get("adaptation black shadow")
                if m is None:
                    m=bpy.data.materials.new("adaptation black shadow");m.diffuse_color=(.009,.009,.014,1);m.use_nodes=True
                    bsdf=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED");bsdf.inputs["Base Color"].default_value=(.009,.009,.014,1);bsdf.inputs["Roughness"].default_value=.95
                for slot in ob.material_slots:slot.material=m
        walk.walk(a,.25,x,y+16,scene=S,gait="run");walk.walk(sh,.35,x,y+13,scene=S,gait="run")
        actions["shadow"]=sr["root"]
        actions["beams"]=[light("bus rescue headlight","SPOT",(x+dx,y+10.2,z+4.2),(x,y+16,z+2.5),0,(1,.9,.68)) for dx in (-3.2,3.2)]
        actions["bus_mats"]=[m for ob in bus.children_recursive if ob.type=="MESH" for m in ob.data.materials if m and m.name.startswith("bus_light")]
        focus=(x,y+10,z+4);offset=(13,22,8);frames=[10,40,65]
    data=S.bake(24)
    local_fill=light("shot fill","AREA",(x+7,y+10,z+11),(x,y,z+2.5),1800,size=10)
    for f in frames:
        st=data["frames"][f-1]["actors"]
        for name,r in rigs.items():pose(r,st[name],z)
        if "signal" in actions:show_lamp(actions["signal"],f<30 if role=="ice_van" else f>=30)
        if "table" in actions:actions["table"].location.y=y+(.4 if f>=30 else 0)
        if "shadow" in actions:
            root=actions["shadow"]
            if f>=40:
                root.location=rigs["neighbor"]["root"].location.copy();root.scale=(.75,.75,.04) if f<60 else (.02,.02,.02)
            for beam in actions["beams"]:beam.data.energy=4200 if f>=40 else 0
            for mat in actions["bus_mats"]:
                if mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        sock=node.inputs.get("Strength") if node.type=="EMISSION" else node.inputs.get("Emission Strength") if node.type=="BSDF_PRINCIPLED" else None
                        if sock is not None:sock.default_value=3 if f>=40 else 0
        sec=render(role+"_"+str(f).zfill(3),focus,offset,f)
        rows.append({"role":role,"frame":f,"file":role+"_"+str(f).zfill(3)+".png","center":[x,y,z],"draft_line_window":times,"seconds":sec,"status":"VISUAL_QA_PENDING"})
    return
if __name__=="__main__":
    roles=[
     ("market",(455,27),(6,5),[10.703,15.2] if ep=="EP01" else [12.228,16.1]),
     ("school",(242,25),(6,6),[15.2,17.6] if ep=="EP01" else [16.1,18.0]),
     ("ice_van",(420,-470),(11,12),[17.6,20.176]) if ep=="EP01" else ("resident",(163,-217),(6,4),[18,23.114]),
     ("resident",(163,-217),(6,4),[20.176,26.492]) if ep=="EP01" else ("bus",(352.5,-143),(5,26),[23.114,28.758])
    ]
    for role,base,half,times in roles:
        try:stage(role,base,half,times)
        except Exception as e:
            import traceback;traceback.print_exc();rows.append({"role":role,"status":"HOLD","error":str(e)})
        finally:
            for ob in list(bpy.data.objects):
                if ob not in keep:bpy.data.objects.remove(ob,do_unlink=True)
            bpy.context.view_layer.update()
            (out/"ADAPTATION_QA.json").write_text(json.dumps({"episode":ep,"native_count":len(native),"source_saved":False,"timing":"draft voice windows only; intra-line cuts provisional","samples":rows},indent=2))
    assert native.issubset(set(bpy.data.objects))
    print("ADAPTATION RESULTS:",json.dumps(rows))
