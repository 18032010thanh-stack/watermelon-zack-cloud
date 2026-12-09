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
case=sys.argv[sys.argv.index("--")+2]
input_path=root/"rc1-native-pilot"/"checkpoint_data"/(case+".json")
envelope=json.loads(input_path.read_text())
raw=zlib.decompress(base64.b64decode(envelope["encoded"]))
expected={case:envelope["sha256"]}
require(hashlib.sha256(raw).hexdigest()==expected[case],"sample data drift")
payload=json.loads(raw);data=payload["bake"];scales=payload["scales"];lamp_states=payload["lamp_states"];last=len(data["frames"]);first=1
require(last=={"b10":8}[case] and data["fps"]==24,"sample size")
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
"020":([378.567047,-253.137314,20.354145],[382.310455,-253.121933,4.250009]),
"009":([326.654449,-223.136826,20.354141],[322.897858,-223.121429,4.250011]),
"013":([326.654419,-275.636841,20.354145],[322.897827,-275.62146,4.250013]),
"023":([221.730347,-223.136841,20.354143],[225.473755,-223.12146,4.25001]),
"024":([573.604614,-178.136841,20.354147],[567.404602,-171.886841,4.250008])}
data["set"]="modern_city_native"
data["look"]=dict(exposure=.3,sat=1.08,contrast=.06,ambient=dict(color="#7d88c6",strength=.54),sun=dict(energy=2.25,az=155.,angle=6.))
# Native ray-checked camera candidate search, retaining poses and source geometry.
import shots
scene0=bpy.context.scene
bpy.context.view_layer.update()
dg0=bpy.context.evaluated_depsgraph_get()
def unobstructed(a,b):
    a,b=Vector(a),Vector(b);delta=b-a
    return delta.length<.1 or not scene0.ray_cast(dg0,a,delta.normalized(),distance=max(.001,delta.length-.12))[0]
def proxy_points(st,scale):
    x,y,z=st["loc"]; sx,sy,sz=scale
    return [(x+dx*sx,y+dy*sy,z+dz*sz) for dx in (-1.5,1.5) for dy in (-.9,.9) for dz in (.1,5.4)]
camera_report=[]
for fi,(frame,source_frame) in enumerate(zip(data["frames"],payload["source_frames"])):
    old=frame["cam"]
    focus="resident" if source_frame<=107 else "helper"
    require(frame["actors"][focus]["vis"],"focus not visible")
    subjects=[focus]
    # Preserve the helper and reaction subjects, not just the chased actor.
    for name in ("jax","dad"):
        if name!=focus and name in frame["actors"] and frame["actors"][name]["vis"]:
            subjects.append(name)
    for name in subjects:
        if name not in scales and frame["actors"].get(name+"_shadow",{}).get("vis"):
            frame["actors"][name]["face"]="shock"
    sh=focus+"_shadow"
    if sh in frame["actors"] and frame["actors"][sh]["vis"]:
        subjects.append(sh)
    pts={name:proxy_points(frame["actors"][name],scales[name][fi] if name in scales else (1,1,1)) for name in subjects}
    targets=[p for rows in pts.values() for p in rows]
    mid=Vector(tuple((min(p[k] for p in targets)+max(p[k] for p in targets))/2 for k in range(3)))
    mid.z+=.55
    def assess(cam):
        xy={name:[shots.project(cam,p) for p in rows] for name,rows in pts.items()}
        inside=sum(.025<=u<=.975 and .025<=v<=.975 and d>0 for rows in xy.values() for u,v,d in rows)
        clear_count=sum(unobstructed(cam["pos"],p) for p in targets)
        focus_h=max(v for u,v,d in xy[focus])-min(v for u,v,d in xy[focus])
        boxes={n:(min(p[0] for p in rows),max(p[0] for p in rows),min(p[1] for p in rows),max(p[1] for p in rows)) for n,rows in xy.items()}
        overlap=0.
        for n in boxes:
            for m in boxes:
                if n>=m:continue
                u,v=boxes[n],boxes[m]
                inter=max(0,min(u[1],v[1])-max(u[0],v[0]))*max(0,min(u[3],v[3])-max(u[2],v[2]))
                area=min((u[1]-u[0])*(u[3]-u[2]),(v[1]-v[0])*(v[3]-v[2]))
                overlap=max(overlap,inter/max(area,1e-9))
        return clear_count,inside,focus_h,overlap
    oldclear,oldinside,oldh,oldover=assess(old)
    total=len(targets)
    chosen=old; chosen_meta={"mode":"original"}; best=None; trials=0
    if oldclear<total or oldinside<total or oldh<.26 or oldover>.18:
        origin=Vector(old["pos"])-mid
        original_az=math.degrees(math.atan2(origin.x,origin.y))
        for az_delta in (0,25,-25,55,-55,90,-90,135,-135,180):
            az=math.radians(original_az+az_delta)
            for el_deg in (12,25,38,0):
                el=math.radians(el_deg)
                direction=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)))
                for distance in (12,16,20,25,31,38):
                    for fov in (45,55):
                        c=dict(pos=list(mid+distance*direction),target=list(mid),roll=0.,fov=float(fov),sx=0.,sy=.04)
                        cc,ic,h,ov=assess(c);trials+=1
                        if cc==total and ic==total:
                            score=(1,ov<=.18,min(h,.55),-ov,-abs(az_delta),-distance)
                        else:
                            score=(0,cc/total,ic/total,-ov,min(h,.55))
                        if best is None or score>best[0]:
                            best=(score,c,cc,ic,h,az_delta,el_deg,distance,ov)
        if best is not None:
            _,c,cc,ic,h,az_delta,el_deg,distance,ov=best
            if (cc==total and ic==total and h>=.26) or cc>oldclear or (cc==oldclear and ic>oldinside):
                chosen=c;chosen_meta=dict(mode="native_sweep",az_delta=az_delta,el=el_deg,distance=distance)
    cc,ic,h,ov=assess(chosen)
    frame["cam"]=chosen
    camera_report.append(dict(source_frame=source_frame,subjects=subjects,points=total,old_clear=oldclear,new_clear=cc,old_inside=oldinside,new_inside=ic,old_height=oldh,new_height=h,old_overlap=oldover,new_overlap=ov,trials=trials,selection=chosen_meta,scope="native ray and axis-aligned proxy; no posed mesh or temporal camera approval"))
(out/"CAMERA_SWEEP_RECEIPT.json").write_text(json.dumps(camera_report,indent=2))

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
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(status="RENDERING",scope="ACTUAL_CHECKPOINT_SPARSE_FALLBACK_STILLS_NOT_PRODUCTION",case=case,source_frames=payload["source_frames"],input_sha256=expected[case],bake_sha256=sha(bake),native_sha256=native_hash,native_objects=len(native),resolution=res,samples=samples),indent=2))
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
