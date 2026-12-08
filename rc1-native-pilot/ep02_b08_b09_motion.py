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
# Joint staging search: vary lateral/longitudinal offsets without changing authored joints.
# Ground/body proxy checks on the entire continuous path; keep the original as a candidate.
names=list(actors)
radius={k:(4.0 if k=="red_shadow" else 2.5 if k.endswith("_shadow") else 1.5) for k in names}
height={k:(9.72 if k=="red_shadow" else 5.94 if k.endswith("_shadow") else 5.4) for k in names}
orig={k:[tuple(f["actors"][k]["loc"]) for f in frames] for k in names}
ground_cache={}
def ground(x,y):
    key=(round(x,4),round(y,4))
    if key not in ground_cache:
        hit,p,norm,idx,ob,m=scene0.ray_cast(dg0,(x,y,18),(0,0,-1),distance=25)
        ground_cache[key]=float(p.z) if hit and norm.z>=.8 and ob.name.lower().startswith(("road_","sidewalk","crosswalk")) else None
    return ground_cache[key]
def shifted_path(k,dx,dy):
    ps=orig[k];r=radius[k];h=height[k]
    xx=ps[0][0]+dx
    lo=min(p[1] for p in ps)+dy;hi=max(p[1] for p in ps)+dy
    n=max(1,math.ceil((hi-lo)*4))
    prior=None
    for yy in sorted(set([p[1]+dy for p in ps]+[lo+(hi-lo)*i/n for i in range(n+1)])):
        g=ground(xx,yy)
        hs=[ground(xx+a,yy+b) for a in (-r,0,r) for b in (-r,0,r)]
        if g is None or any(z is None for z in hs) or max(hs+[g])-min(hs+[g])>.35:return None
        for a in (-r,0,r):
            if not unobstructed((xx+a,yy,g+.15),(xx+a,yy,g+h)):return None
            if prior:
                py,pg=prior
                if any(not unobstructed((xx+a,py,pg+z),(xx+a,yy,g+z)) for z in (.6,h*.5,h*.9)):return None
        prior=(yy,g)
    result=[]
    for x,y,z in ps:
        old=ground(x,y);new=ground(x+dx,y+dy)
        if old is None or new is None:return None
        result.append((x+dx,y+dy,z+new-old))
    return result
# Positive Y is behind the fleeing group (travel is -Y).
# Separate the main silhouettes rather than optimize a camera around a single-file formation.
desired={"jax":(4,0),"red":(0,0),"dad":(-4,0),"red_shadow":(0,2),"dad_shadow":(-2,12)} if case=="b08" else {"red":(0,0),"resident":(-2,0),"helper":(3,1),"jax":(6,-1),"dad":(-3,0),"red_shadow":(0,0),"resident_shadow":(-2,0),"helper_shadow":(3,2),"dad_shadow":(-2,2)}
def cost(k,dx,dy,ps):
    tx,ty=desired[k]
    v=abs(dx-tx)+.8*abs(dy-ty)+.05*(abs(dx)+abs(dy))
    if case=="b09" and k in ("jax","dad"):
        # Reduce exposure by relocating supporting characters outside the strong beam center.
        for x,y,z in ps[::max(1,last//5)]:
            for lx,ly in ((372.933807,-256.417908),(367.914795,-256.407501)):
                along=y-ly
                if along>0 and abs(x-lx)<along*math.tan(math.radians(32)):
                    v+=1.5/(1+along/10)
    return v
options={}
for k in names:
    tx,ty=desired[k]
    shifts=set(itertools.product((0,-2,2,-4,4,-6,6),(0,-2,2,-4,4)))
    shifts.update((tx+a,ty+b) for a in (-2,0,2) for b in (-2,0,2))
    shifts.add((0,0))
    opts=[]
    for dx,dy in sorted(shifts):
        ps=shifted_path(k,dx,dy)
        if ps is not None:opts.append((cost(k,dx,dy,ps),dx,dy,ps))
    options[k]=sorted(opts,key=lambda v:v[:3])
def compatible(k,c,m,q):
    # Owner/shadow and owner/owner separation. Includes every sampled frame.
    min_gap=radius[k]+radius[m]+.15
    return all(math.hypot(a[0]-b[0],a[1]-b[1])>=min_gap for a,b in zip(c[3],q[3]))
order=sorted(names,key=lambda k:(len(options[k]),0 if k=="red" else 1,k))
beam=[(0.,{})]
tried=0
for k in order:
    next_beam=[]
    for total,chosen in beam:
        for c in options[k]:
            tried+=1
            if all(compatible(k,c,m,q) for m,q in chosen.items()):
                next_beam.append((total+c[0],dict(chosen,**{k:c})))
    next_beam.sort(key=lambda p:p[0])
    beam=next_beam[:96]
    if not beam:break
stage={"case":case,"candidate_counts":{k:len(v) for k,v in options.items()},"combinations_tried":tried,"status":"BLOCKED_NO_FORMATION","selected":{},"scope":"native floor and swept proxy only; authored joints unchanged"}
if beam:
    chosen=beam[0][1]
    require(set(chosen)==set(names),"incomplete formation")
    for k,c in chosen.items():
        for f,p in zip(frames,c[3]):f["actors"][k]["loc"]=list(p)
        stage["selected"][k]={"offset":[c[1],c[2]],"cost":c[0]}
    stage["status"]="CANDIDATE_ONLY"
(out/"FORMATION_RECEIPT.json").write_text(json.dumps(stage,indent=2))
require(stage["status"]=="CANDIDATE_ONLY","no compatible native formation; do not render")

# Shot-wide camera optimization: actor readability, foreground occlusion and facing.
# Retain a single axis and smoothly push in along it. Never jump between per-frame optima.
allpts=[]
for i,fr in enumerate(frames):
    pts={k:proxy_points(st,scales[k][i] if k in scales else (1,1,1)) for k,st in fr["actors"].items()}
    focus_names=("red","red_shadow","jax") if case=="b08" else ("red","red_shadow")
    flat=[p for k in focus_names for p in pts[k]]
    mid=Vector(tuple((min(p[j] for p in flat)+max(p[j] for p in flat))/2 for j in range(3)))
    allpts.append((pts,mid))
def candidate(i,az,el,dist,fov):
    pts,mid=allpts[i]
    theta,phi=math.radians(az),math.radians(el)
    direction=Vector((math.sin(theta)*math.cos(phi),math.cos(theta)*math.cos(phi),math.sin(phi)))
    u=i/max(1,last-1);u=u*u*(3-2*u)
    return dict(pos=list(mid+dist*(1-.12*u)*direction),target=list(mid),roll=0.,fov=float(fov),sx=0.,sy=.025)
def assess(i,cam):
    pts,mid=allpts[i];fr=frames[i]
    boxes={};inframe={};native_clear={};head_visible={};facing={}
    for k,rows in pts.items():
        uv=[shots.project(cam,p) for p in rows]
        boxes[k]=(min(p[0] for p in uv),max(p[0] for p in uv),min(p[1] for p in uv),max(p[1] for p in uv),sum(p[2] for p in uv)/len(uv))
        inframe[k]=sum(.025<=u<=.975 and .025<=v<=.975 and d>0 for u,v,d in uv)
        native_clear[k]=sum(unobstructed(cam["pos"],p) for p in rows)
    overlaps={}
    for k in owners:
        st=fr["actors"][k];x,y,z=st["loc"]
        head=Vector((x,y,z+4.65));u,v,dep=shots.project(cam,head)
        q=Vector(cam["pos"])-head;q.z=0
        # Native avatar forward is +Y before root yaw rotation.
        forward=Vector((-math.sin(st["yaw"]),math.cos(st["yaw"]),0))
        facing[k]=q.normalized().dot(forward) if q.length>.001 else 0.
        occluded=any(m!=k and b[4]<dep and b[0]<=u<=b[1] and b[2]<=v<=b[3] for m,b in boxes.items())
        head_visible[k]=int(.025<=u<=.975 and .025<=v<=.975 and dep>0 and not occluded and unobstructed(cam["pos"],head))
        a=boxes[k];area=max(1e-9,(a[1]-a[0])*(a[3]-a[2]))
        overlaps[k]=max([max(0,min(a[1],b[1])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[2],b[2]))/area for m,b in boxes.items() if m!=k and b[4]<a[4]]+[0.])
    focus_h=boxes["red"][3]-boxes["red"][2]
    priority=["red","jax"]
    focus_native=min(native_clear[k]/8 for k in priority)
    focus_inside=min(inframe[k]/8 for k in priority)
    priority=["red","jax"] if case=="b08" else ["red"]
    focus_native=min(native_clear[k]/8 for k in priority)
    focus_inside=min(inframe[k]/8 for k in priority)
    red_shadow_ok=min(native_clear["red_shadow"],inframe["red_shadow"])/8
    ov=max(overlaps[k] for k in priority)
    score=(focus_native,focus_inside,min(head_visible[k] for k in priority),red_shadow_ok,ov<=.20, min(focus_h,.42),-ov,min(facing[k] for k in priority),sum(head_visible[k] for k in owners),sum(inframe.values())/(8*len(pts)))
    return score,dict(native_clear=native_clear,inframe=inframe,head_visible=head_visible,facing=facing,foreground_overlap=overlaps,red_height=focus_h)
samples_idx=sorted(set([0,last//4,last//2,3*last//4,last-1]))
best=None
for az,el,dist,fov in itertools.product(range(-180,180,15),(5,12,20),(12,16,20,25,32),(45,55,65)):
    vals=[assess(i,candidate(i,az,el,dist,fov))[0] for i in samples_idx]
    score=tuple(min(v[j] for v in vals) for j in range(len(vals[0])))+(-dist,-el)
    if best is None or score>best[0]:best=(score,az,el,dist,fov)
_,az,el,dist,fov=best
camera_report=[]
for i,fr in enumerate(frames):
    cam=candidate(i,az,el,dist,fov);score,details=assess(i,cam);fr["cam"]=cam
    camera_report.append(dict(source_frame=payload["source_frames"][i],selection=dict(az=az,el=el,distance=dist,fov=fov,push=.12),**details,scope="shot-wide native and actor proxy; not posed-mesh approval"))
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
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(status="RENDERING",scope="CONTIGUOUS_MOTION_FALLBACK_DIAGNOSTIC_NOT_PRODUCTION",case=case,source_frames=payload["source_frames"],input_sha256=expected[case],bake_sha256=sha(bake),native_sha256=native_hash,native_objects=len(native),resolution=res,samples=samples),indent=2))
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
