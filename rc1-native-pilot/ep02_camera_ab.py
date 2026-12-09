import os,sys,pathlib,hashlib,json,math,zlib,base64
from pathlib import Path
import bpy
from mathutils import Vector,Euler
from mathutils import Quaternion
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()
require(os.environ.get("GITHUB_ACTIONS")=="true","GitHub Actions only")
root=Path.cwd();out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
variant=sys.argv[sys.argv.index("--")+2]
require(variant in ("A","B"),"exactly two variants")
case="b09"
import copy
import itertools
envelope=json.loads((root/"rc1-native-pilot/checkpoint_data/b08_b09_motion.json").read_text())[case]
raw=zlib.decompress(base64.b64decode(envelope["encoded"]))
expected={case:envelope["sha256"]}
require(hashlib.sha256(raw).hexdigest()==expected[case],"motion data drift")
last=envelope["count"];first=1
require(last=={"b08":48,"b09":38}[case],"frame count")
def decode_columns():
    pos=0;cols=[]
    for col in range(envelope["columns"]):
        vals=[];prev=0
        for i in range(last):
            shift=0;u=0
            while True:
                v=raw[pos];pos+=1;u|=(v&127)<<shift
                if v<128:break
                shift+=7
            prev+=u//2 if u%2==0 else -(u//2)-1
            vals.append(prev/1000.)
        cols.append(vals)
    require(pos==len(raw),"trailing data")
    return zip(*cols)
owners=["jax","red","dad"] if case=="b08" else ["red","resident","helper","jax","dad"]
shadow_owners=["red","dad"] if case=="b08" else ["red","resident","helper","dad"]
joint_order={"Torso":"XYZ","Head":"XYZ","Left Arm":"XZY","Right Arm":"XZY","Left Leg":"XZY","Right Leg":"XZY"}
actors={k:{"resident":"kai","helper":"ivy"}.get(k,k) for k in owners}
actors.update({k+"_shadow":actors[k] for k in shadow_owners})
scales={k+"_shadow":[[1.8 if k=="red" else 1.1]*3 for _ in range(last)] for k in shadow_owners}
frames=[]
for i,row in enumerate(decode_columns()):
    it=iter(row);states={}
    take=lambda n:[next(it) for _ in range(n)]
    for k in owners:
        states[k]=dict(loc=take(3),yaw=next(it),joints={j:take(3) for j in joint_order},vis=True,face="shock")
    for k in shadow_owners:
        st=copy.deepcopy(states[k]);st["loc"]=take(3);st["face"]=None;states[k+"_shadow"]=st
    cam=dict(pos=take(3),target=take(3),roll=next(it),fov=next(it),sx=next(it),sy=next(it))
    require(next(it,None) is None,"column drift")
    frames.append(dict(t=i/24,actors=states,cam=cam,cut=1))
props={"red_hat":{"kind":"bo_four_lamp_hat","parent_actor":"red","parent_part":"Head","local_position":[-.04013502597808838,.04742500185966492,.4807162880897522],"rotation_degrees":[0,0,0],"scale":.7924895485242207,"on":False,"remove_only_original_beanie":True},"jax_flashlight":{"kind":"bo_flashlight","parent_actor":"jax","parent_part":"Right Arm","grip":[0,0,-1.38],"rotation_degrees":[-90,0,0],"scale":1,"on":False}}
data=dict(name="EP02_motion_diagnostic_"+case,fps=24,set="modern_city_native",actors=actors,joint_order=joint_order,frames=frames,captions=[],effects=[],props=[],events=[],held={})
lamp_states=[{} for _ in frames]
payload=dict(source_frames=list(range(envelope["first"],envelope["first"]+last)),prop_states=[props for _ in frames],bake=data,scales=scales,lamp_states=lamp_states)
author=root/"engine/bounce/render/blender_render.py";sets_path=author.with_name("sets.py")
require(sha(author)=="77a85c97b1ec1a3e00bd2c32dd770f15a306d145fb52e7a5246df171e053a33f" and sha(sets_path)=="487575bd32384d97447e6d92ad01eb362689dd945875c8ae8ed6c8ddf334e261","author drift")
native_path=Path(bpy.data.filepath);native_hash=sha(native_path)
require(native_hash=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9","native drift")
native=set(bpy.context.scene.objects)
before={o:(o.data,o.parent,tuple(tuple(row) for row in o.matrix_basis),o.hide_render,o.hide_viewport) for o in native}
def assert_native():
    require(native.issubset(set(bpy.context.scene.objects)),"native removed")
    for o,(d,p,m,hr,hv) in before.items():
        require(o.data==d and o.parent==p and tuple(tuple(row) for row in o.matrix_basis)==m and o.hide_render==hr and o.hide_viewport==hv,"native changed "+o.name)
sys.path[:0]=[str(root/"engine/bounce"/p) for p in ("core","moves","camera","render")]+[str(root/"engine/blender")]
import sets as bsets
profiles={
"009":([326.654449,-223.136826,20.354141],[322.897858,-223.121429,4.250011]),
"013":([326.654419,-275.636841,20.354145],[322.897827,-275.62146,4.250013]),
"023":([221.730347,-223.136841,20.354143],[225.473755,-223.12146,4.25001]),
"024":([573.604614,-178.136841,20.354147],[567.404602,-171.886841,4.250008])}
data["set"]="modern_city_native"
# Reuse the actual R3 staged bake; no spatial search, no new animation.
fixed=Path("source/b09-sample-bake.json")
require(sha(fixed)=="b91e27e74dcd7a9ed8923f4d62aec34a40e06967da7258d3809c9b8a929e8fa5","reference bake drift")
source=json.loads(fixed.read_text())
require(len(source["frames"])==38 and source["actors"]==actors,"reference actor mismatch")
# Camera comparison only. Preserve R3 actors and use selected A lighting.
import anim
import shots
require(sha(root/"engine/bounce/camera/shots.py")=="3d6ae4b5040d4991a194535a2c1fda6de3183c1ecb092f7ae681d763ed9768c5","author camera drift")
full=source["frames"]
# Bridge already-baked poses to the original author's bounds API; no reanimation.
class BakedSubject:
    def __init__(self,name): self.name=name
    def world(self,t):
        j=max(0,min(len(full)-1,int(round(t*24))))
        st=full[j]["actors"][self.name]
        return dict(loc=st["loc"],yaw=st["yaw"],eul=st["joints"])
    def bounds(self,t):
        b=anim.Actor.bounds(self,t)
        loc=self.world(t)["loc"]
        k=1.8 if self.name=="red_shadow" else 1.0
        if k!=1.0:
            for name in ("min","max","head"):
                b[name]=tuple(loc[i]+k*(b[name][i]-loc[i]) for i in range(3))
            b["top"]=loc[2]+k*(b["top"]-loc[2])
        return b
red=BakedSubject("red"); shadow=BakedSubject("red_shadow")
S=anim.Scene("camera_ab",duration=len(full)/24)
# Same side as the R3 reference, correcting azimuth convention to author Camera.sample.
if variant=="A":
    cam=shots.shot(S,0,[red,shadow],size="group",height="chest",az=-135,world_az=True,move="push",follow=True)
    cameras=[cam.sample(i/24) for i in range(len(full))]
    rule="Original shots.shot: group, chest, default lens and push/drift, damped follow; world azimuth chosen from R3"
else:
    # B camera_and_shots.md: player-camera default, track (0.2-0.4s lag).
    # One chosen setting within source intervals: FOV 70, 13 above ground, 16 distance, lag 0.3s.
    # A single subject-follow route, no search or alternate angles.
    theta=math.radians(135)
    direction=Vector((math.sin(theta),math.cos(theta),0))
    current=None;cameras=[]
    for i in range(len(full)):
        t=i/24
        rb=red.bounds(t);sb=shadow.bounds(t)
        target=(Vector(rb["head"])+Vector(sb["head"]))/2
        if current is None: current=target.copy()
        else: current+=(target-current)*(1-math.exp(-1/(24*.3)))
        # Native ground baseline from R3 bound path; body root is not floor.
        floor=0.0
        if i==0:
            dg=bpy.context.evaluated_depsgraph_get()
            xy=full[0]["actors"]["red"]["loc"]
            hit,point,normal,index,obj,mat=bpy.context.scene.ray_cast(dg,(xy[0],xy[1],18),(0,0,-1),distance=25)
            require(hit and normal.z>.8,"B ground not verified")
            ground_z=float(point.z)
        h=ground_z+13.-current.z
        require(abs(h)<16.,"B player height outside distance")
        pos=current+direction*math.sqrt(16.**2-h**2)+Vector((0,0,h))
        cameras.append(dict(pos=list(pos),target=list(current),fov=70.,roll=0.,sx=0.,sy=0.))
    rule="B player camera: 70 degree vertical FOV, 13 studs above measured floor, 16 stud distance, 0.3 s follow lag; Blender adaptation"
# Native visibility diagnostic at seven selected frames only, no search.
idx=[0,6,12,18,24,30,37]
scene=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
checks=[]
for i in idx:
    c=cameras[i];p=Vector(c["pos"]);row={}
    for subject in (red,shadow):
        b=subject.bounds(i/24);q=Vector(b["head"]);d=q-p
        hit=scene.ray_cast(dg,p,d.normalized(),distance=max(.001,d.length-.12))[0]
        u,v,z=shots.project(c,q)
        row[subject.name]=dict(native_head_ray_clear=not hit,head_in_frame=0<=u<=1 and 0<=v<=1 and z>0,uv=[u,v])
    checks.append(dict(source_frame=85+i,subjects=row))
frames=[copy.deepcopy(full[i]) for i in idx]
for j,(i,f) in enumerate(zip(idx,frames)):
    f["t"]=j/24;f["cam"]=cameras[i]
data["frames"]=frames;data["look"]="night"
last=len(frames)
scales={k:[rows[i] for i in idx] for k,rows in scales.items()}
lamp_states=[lamp_states[i] for i in idx]
payload.update(bake=data,source_frames=[85+i for i in idx],scales=scales,lamp_states=lamp_states,prop_states=[props for _ in idx])
(out/"COMPARISON_RECEIPT.json").write_text(json.dumps(dict(variant=variant,source_bake_sha256=sha(fixed),frames=payload["source_frames"],rule=rule,lighting="author LOOKS[night] both, identical diagnostic headlights and DOF off",assets="identical",searches=0,checks=checks,scope="sampled stills only; not motion approval"),indent=2))
(out/"CAMERA_PATH.json").write_text(json.dumps(cameras,indent=2))
bake=out/"sample_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="night"; lamps={}
def native_build(name,scene,look):
    require(name=="modern_city_native","unexpected set")
    bsets.sky(scene,"night",look)
    s=look["sun"];bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    for lens in lamp_states[0]:
        suffix=lens.rsplit(".",1)[-1];pos,aim=profiles[suffix]
        light=bpy.data.lights.new("EP02_ref_"+suffix,"SPOT");ob=bpy.data.objects.new(light.name,light);scene.collection.objects.link(ob)
        ob.location=pos;ob.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
        light.color=(1,.82,.52);light.spot_size=math.radians(64);light.spot_blend=.32
        mat=bsets.emit_mat("EP02_lens_"+suffix,"#ffe3ad",3.0)
        for n in (lens,"bulbs."+suffix):
            part=scene.objects[n];require(len(part.material_slots)>0,"missing native lens material")
            for slot in part.material_slots:slot.link="OBJECT";slot.material=mat
        strength=next(n for n in mat.node_tree.nodes if n.type=="EMISSION").inputs["Strength"]
        for i,state in enumerate(lamp_states,1):
            on=state[lens];light.energy=28000 if on else 0;strength.default_value=3. if on else 0.
            light.keyframe_insert("energy",frame=i);strength.keyframe_insert("default_value",frame=i)
        lamps[lens]=(light,strength)
    # Diagnostic headlight baseline only; no claim of shadow reattachment.
    if case=="b09":
        for j,pos in enumerate(([372.9338073730469,-256.41790771484375,4.106303691864014],[367.914794921875,-256.4075012207031,4.0716400146484375])):
            ld=bpy.data.lights.new("EP02_white_car_beam_"+str(j),"SPOT");ob=bpy.data.objects.new(ld.name,ld);scene.collection.objects.link(ob)
            ob.location=pos;ob.rotation_euler=Vector((0,1,0)).to_track_quat("-Z","Y").to_euler();ld.energy=3500.;ld.color=(1.,.92,.8);ld.spot_size=math.radians(64);ld.spot_blend=.32
    return dict(night=True,look=look)
bsets.build=native_build
def bind(rigs,data):
    for name,rows in scales.items():
        rig=rigs[name];mat=bsets.mat("EP02_shadow_"+name,"#252a36",rough=.85,spec=.12)
        node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        require(node.inputs["Emission Strength"].default_value==0,"shadow emission")
        meshes=[o for o in rig["collection"].objects if o.type=="MESH"];require(bool(meshes),"missing shadow meshes")
        for ob in meshes:
            require(len(ob.material_slots)>0,"missing material")
            for slot in ob.material_slots:slot.link="OBJECT";slot.material=mat
        for i,scale in enumerate(rows,1):
            rig["root"].scale=scale;rig["root"].keyframe_insert("scale",frame=i)
prop_receipt=[]
prop_roots={}
def bind_props(rigs,data,held):
    sys.path.insert(0,str(root/"bo-scene-props"))
    import small_props
    import proplib
    small_props.register()
    states=payload["prop_states"]
    for name,spec in states[0].items():
        owner=spec["parent_actor"]; part=spec["parent_part"]
        rig=rigs[owner]
        # Retain the source avatar; remove only the exactly named beanie mesh.
        if spec.get("remove_only_original_beanie"):
            small_props.remove_bo_beanie(rig,owner)
        ob=proplib.build(spec["kind"],parent=rig["parts"][part])
        ob.location=spec.get("grip",spec.get("local_position"))
        ob.rotation_euler=tuple(math.radians(v) for v in spec["rotation_degrees"])
        ob.scale=(spec["scale"],)*3
        for i,fr in enumerate(data["frames"],1):
            on=states[i-1][name]["on"] and fr["actors"][owner]["vis"]
            lights=small_props.set_lamps(ob,on,frame=i)
            require(bool(lights),"missing prop lamps")
        prop_roots[name]=(ob,lights)
        held.setdefault(owner,[]).append(([ob]+list(ob.children_recursive),0,(last-1)/data["fps"]+.0001))
        prop_receipt.append(dict(prop=name,owner=owner,part=part,states=[row[name]["on"] for row in states],scope="attachment fit and beam coverage not yet approved"))
    (out/"PROP_RECEIPT.json").write_text(json.dumps(prop_receipt,indent=2))
def aim_flashlight(scene,rigs):
    # Diagnostic only: rotate the existing flashlight at its measured grip.
    # Never detach the light from its physical lens or silently approve the rescue.
    if case!="b06":return
    ob,lights=prop_roots["jax_flashlight"]
    rows=[]
    for i,f in enumerate(data["frames"],1):
        scene.frame_set(i);bpy.context.view_layer.update()
        on=payload["prop_states"][i-1]["jax_flashlight"]["on"]
        target=Vector(f["actors"]["dad"]["loc"])+Vector((0,0,3.3))
        origin=ob.matrix_world.translation.copy()
        direction=target-origin
        require(direction.length>.1,"flashlight target coincides with grip")
        parent_rot=ob.parent.matrix_world.to_quaternion()
        local=parent_rot.inverted()@direction.normalized()
        ob.rotation_mode="QUATERNION";ob.rotation_quaternion=Vector((0,1,0)).rotation_difference(local)
        ob.keyframe_insert("rotation_quaternion",frame=i)
        bpy.context.view_layer.update()
        measurements=[]
        for light in lights:
            light.data.energy=300. if on else 0.
            light.data.keyframe_insert("energy",frame=i)
            src=light.matrix_world.translation.copy()
            forward=light.matrix_world.to_quaternion()@Vector((0,0,-1))
            delta=target-src
            angle=math.degrees(forward.angle(delta))
            measurements.append(dict(angle_deg=angle,distance=delta.length,inside_cone=angle<=math.degrees(light.data.spot_size)/2,energy=light.data.energy))
        rows.append(dict(source_frame=payload["source_frames"][i-1],on=on,beam=measurements,scope="lens axis test only; grip fit, mesh occlusion, brightness and rescue unapproved"))
    (out/"FLASHLIGHT_AIM_RECEIPT.json").write_text(json.dumps(rows,indent=2))
    scene.frame_set(1)
def attest(scene,cam,rigs,data,samples,res):
    aim_flashlight(scene,rigs)
    assert_native();require(scene.camera==cam and scene.render.engine=="BLENDER_EEVEE","camera or engine drift")
    require([scene.render.resolution_x,scene.render.resolution_y]==res==[540,960] and samples==16,"profile mismatch")
    for i,f in enumerate(data["frames"],1):
        scene.frame_set(i);bpy.context.view_layer.update()
        require((cam.location-Vector(f["cam"]["pos"])).length<.001,"camera drift")
        for name,st in f["actors"].items():
            rig=rigs[name];require((rig["root"].location-Vector(st["loc"])).length<.001,"root drift")
            for part,angles in st["joints"].items():
                require(all(abs(math.sin((a-b)/2))<.001 for a,b in zip(rig["joints"][part].rotation_euler,angles)),"joint drift")
            if name in scales:
                require((rig["root"].scale-Vector(scales[name][i-1])).length<.001,"scale drift")
        for lens,(light,strength) in lamps.items():
            require(abs(light.energy-(28000 if lamp_states[i-1][lens] else 0))<.001,"lamp drift")
    scene.frame_set(1)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(status="RENDERING",scope="CAMERA_AB_STILLS_ONLY_NOT_PRODUCTION",case=case,variant=variant,source_frames=payload["source_frames"],input_sha256=expected[case],bake_sha256=sha(bake),native_sha256=native_hash,native_objects=len(native),resolution=res,samples=samples),indent=2))
def finish():
    assert_native();require(sha(native_path)==native_hash,"native input changed")
    files=sorted((out/"frames").glob("*.png"));require(len(files)==last,"missing frames")
    p=out/"RUNTIME_RECEIPT.json";r=json.loads(p.read_text());r.update(status="TECHNICAL_RENDER_COMPLETE",files={f.name:sha(f) for f in files});p.write_text(json.dumps(r,indent=2))
code=author.read_text()
for old,new in {
"# hand props (phone / camera)":"EP02_BIND(rigs,data)\n# hand props (phone / camera)",
"HELD = {}":"HELD = {}\nEP02_PROPS(rigs,data,HELD)",
"bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
"for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in EP02_NATIVE] + [cam.data]:",
"bpy.ops.render.render(animation=True)":"EP02_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nEP02_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","540x960","--samples","16","--frames",f"1-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",EP02_NATIVE=native,EP02_ATTEST=attest,EP02_FINISH=finish,EP02_BIND=bind,EP02_PROPS=bind_props))
