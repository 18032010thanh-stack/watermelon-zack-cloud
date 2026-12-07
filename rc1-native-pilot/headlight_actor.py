"""Scoped technical pilot, not EP02 approval. P02 standing evidence 15998404687.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
label=sys.argv[sys.argv.index("--")+2]
first,last=1,36
if label not in ("red","white"):raise ValueError("unknown sedan")
author=root/"engine/bounce/render/blender_render.py";sets_path=author.with_name("sets.py")
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
require(os.environ.get("GITHUB_ACTIONS")=="true","GitHub Actions only")
require(sha(author)=="77a85c97b1ec1a3e00bd2c32dd770f15a306d145fb52e7a5246df171e053a33f" and sha(sets_path)=="487575bd32384d97447e6d92ad01eb362689dd945875c8ae8ed6c8ddf334e261","author drift")
native_path=Path(bpy.data.filepath);native_hash=sha(native_path)
native=set(bpy.context.scene.objects)
require(label in ("red","white"),"invalid variant")
before={o:(o.data,o.parent,tuple(tuple(row) for row in o.matrix_basis),o.hide_render,o.hide_viewport) for o in native}
def assert_native():
    require(native.issubset(set(bpy.context.scene.objects)),"native removed")
    for o,(d,p,m,hr,hv) in before.items():
        require(o.data==d and o.parent==p and tuple(tuple(row) for row in o.matrix_basis)==m and o.hide_render==hr and o.hide_viewport==hv,"native changed "+o.name)
sys.path[:0]=[str(root/"engine/bounce"/p) for p in ("core","moves","camera","render")]+[str(root/"engine/blender")]
import anim,act,use,shots,sets as bsets
# Exactly the measured standing anchor, no claim of approved dynamic route.
CARS={
"red":("Sedan (red)","light_white",(296.6706848144531,-346.2516174316406,1.7500076293945312),((281.6654357910156,-343.7611083984375,4.10630464553833),(281.6758728027344,-338.7420959472656,4.07164192199707)),0),
"white":("Sedan (white)","light_white.001",(370.42431640625,-248.41270446777344,1.1067804098129272),((372.9338073730469,-256.41790771484375,4.106303691864014),(367.914794921875,-256.4075012207031,4.0716400146484375)),1)}
root_name,lens_name,anchor,origins,axis=CARS[label]
x,y,z=anchor
require(bpy.context.scene.objects.get(root_name) is not None and bpy.context.scene.objects.get(lens_name) is not None,"native car/lens absent")
target=Vector((x,y,z+2.5))
mid=sum((Vector(p) for p in origins),Vector((0,0,0)))/2
direction=mid-Vector(anchor)
yaw=math.degrees(math.atan2(-direction.x,direction.y))
LAMP=[]
LENS=[]
def make_bake(az):
    S=anim.Scene("rc1_native_bridge_pilot",duration=1.5)
    a=S.actor("resident",avatar="kai",x=x,y=y,yaw=yaw)
    use.alive_layer(a,-.2,1.7)
    act.look(a,.12,turn=12,nod=5,scene=S)
    act.shock(a,.55,face="worried",scene=S)
    a.face(1.15,"neutral")
    shots.shot(S,0,a,size="wide",height="chest",az=az,move="push",amount=.10)
    data=S.bake(24)
    for fr in data["frames"]:
        for st in fr["actors"].values():st["loc"]=[*st["loc"][:2],st["loc"][2]+z]
        for k in ("pos","target"):fr["cam"][k]=[*fr["cam"][k][:2],fr["cam"][k][2]+z]
    return data

# Evaluate complete author-generated orbit paths before rendering any pixels.
# No per-frame correction, no hiding or moving native geometry.
scene=bpy.context.scene
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
def path_clear(data):
    blocked=[]
    for i,fr in enumerate(data["frames"]):
        cam=Vector(fr["cam"]["pos"])
        loc=Vector(fr["actors"]["resident"]["loc"])
        for label,dz in (("head",4.5),("torso",3.0)):
            target=loc+Vector((0,0,dz))
            delta=target-cam
            hit,point,normal,index,ob,matrix=scene.ray_cast(deps,cam,delta.normalized(),distance=max(.001,delta.length-.15))
            if hit:
                blocked.append((i+1,label,ob.name))
    return blocked
attempts=[]
data=None
for az in (35,-35,55,-55,0,70,-70,90,-90):
    candidate=make_bake(az)
    blocked=path_clear(candidate)
    attempts.append(dict(az=az,blocked=len(blocked),examples=blocked[:3]))
    if not blocked:
        data=candidate
        break
(out/"CAMERA_PATH.json").write_text(json.dumps(dict(attempts=attempts,selected=az if data is not None else None),indent=2))
require(data is not None,"no unobstructed orbit path; do not render")
data["set"]="modern_city_native";data["look"]=dict(exposure=.25,sat=1.04,contrast=.02,ambient=dict(color="#9ba7cf",strength=.30),sun=dict(energy=.35,elev=48,az=-35,color="#d8e5ff",angle=6))
require(len(data["frames"])==36,"unexpected bake duration")
require(all(a["cam"]!=b["cam"] for a,b in zip(data["frames"],data["frames"][1:])),"static camera")
require(all(a["actors"]!=b["actors"] for a,b in zip(data["frames"],data["frames"][1:])),"static actor")
bake=out/"pilot_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="night"
def native_build(name,scene,look):
    require(name=="modern_city_native","unexpected set")
    night=look["name"]=="night" or bool(look.get("night"))
    bsets.sky(scene,"night" if night else "day",look)
    s=look["sun"]
    if s["energy"]>0:bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    lens=scene.objects[lens_name]
    require(lens.type=="MESH","lens is not mesh")
    threshold=min(p[axis] for p in origins)-.95
    for slot in lens.material_slots:
        require(slot.material is not None and slot.material.use_nodes,"lens material unsupported")
        mat=slot.material.copy();slot.link="OBJECT";slot.material=mat
        nt=mat.node_tree;out_node=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
        require(len(out_node.inputs["Surface"].links)==1,"lens surface unsupported")
        old=out_node.inputs["Surface"].links[0].from_socket
        geo=nt.nodes.new("ShaderNodeNewGeometry");xyz=nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"],xyz.inputs[0])
        mask=nt.nodes.new("ShaderNodeMath");mask.operation="GREATER_THAN";nt.links.new(xyz.outputs[axis],mask.inputs[0])
        emit=nt.nodes.new("ShaderNodeEmission");emit.inputs["Color"].default_value=(1,.88,.70,1)
        mix=nt.nodes.new("ShaderNodeMixShader");nt.links.new(mask.outputs[0],mix.inputs[0]);nt.links.new(old,mix.inputs[1]);nt.links.new(emit.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out_node.inputs["Surface"])
        strength=emit.inputs["Strength"];LENS.append(strength)
        for f in range(1,37):
            mask.inputs[1].default_value=threshold if f>=13 else 1e6
            mask.inputs[1].keyframe_insert("default_value",frame=f)
            strength.default_value=3 if f>=13 else 0
            strength.keyframe_insert("default_value",frame=f)
    require(LENS,"no lens material")
    for i,p in enumerate(origins):
        d=bpy.data.lights.new("RC1_headlight_"+str(i),"SPOT");d.color=(1,.88,.70);d.spot_size=math.radians(38);d.spot_blend=.25
        ob=bpy.data.objects.new(d.name,d);scene.collection.objects.link(ob);ob.location=p
        ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
        LAMP.append(d)
        for f in range(1,37):
            d.energy=10000 if f>=13 else 0;d.keyframe_insert("energy",frame=f)
    return dict(night=True,look=look)
bsets.build=native_build
def attest(scene,cam,rigs,data,samples,res):
    assert_native()
    require(scene.camera==cam and scene.render.engine=="BLENDER_EEVEE","engine/camera mismatch")
    require([scene.render.resolution_x,scene.render.resolution_y]==res==[270,480] and int(scene.eevee.taa_render_samples)==samples==4,"actual profile mismatch")
    require(scene.render.fps==24 and scene.render.fps_base==1 and (scene.frame_start,scene.frame_end)==(first,last),"timing mismatch")
    sampled=[]
    for f in sorted({first,(first+last)//2,last}):
        scene.frame_set(f);bpy.context.view_layer.update();c=data["frames"][f-1]["cam"]
        require((cam.location-Vector(c["pos"])).length<.001,"camera pos mismatch")
        require(abs(cam.data.angle-math.radians(c["fov"]))<.001 and abs(cam.data.shift_x-c["sx"])<.001 and abs(cam.data.shift_y-c["sy"])<.001,"camera optics mismatch")
        expected=(Vector(c["target"])-Vector(c["pos"])).to_track_quat("-Z","Y") @ Euler((0,0,math.radians(c["roll"]))).to_quaternion()
        require(abs(cam.rotation_quaternion.dot(expected))>.99999,"camera direction mismatch")
        for name,st in data["frames"][f-1]["actors"].items():
            rig=rigs[name]
            require((rig["root"].location-Vector(st["loc"])).length<.001,"actor root mismatch")
            require(abs(math.sin((rig["root"].rotation_euler.z-st["yaw"])/2))<.001,"actor yaw mismatch")
            for j,angles in st["joints"].items():
                require(all(abs(math.sin((a-b)/2))<.001 for a,b in zip(rig["joints"][j].rotation_euler,angles)),"joint mismatch "+j)
        require(all(abs(d.energy-(10000 if f>=13 else 0))<.01 for d in LAMP),"headlight energy drift")
        require(all(abs(s.default_value-(3 if f>=13 else 0))<.01 for s in LENS),"lens strength drift")
        sampled.append(f)
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_TECHNICAL_ONLY",location=root_name,placement_evidence=16075537516,native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE",fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
def finish():
    try:
        assert_native();require(sha(native_path)==native_hash,"source changed")
        files=sorted((out/"frames").glob("*.png"));require(len(files)==last-first+1,"missing frames")
        receipt=json.loads((out/"RUNTIME_RECEIPT.json").read_text())
        receipt.update(status="TECHNICAL_RENDER_COMPLETE",native_retained=True,files={p.name:sha(p) for p in files})
        (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(receipt,indent=2))
    except Exception:
        (out/"RUNTIME_RECEIPT.json").unlink(missing_ok=True);raise
code=author.read_text()
for old,new in {
    "bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
    "for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in RC1_NATIVE] + [cam.data]:",
    "bpy.ops.render.render(animation=True)":"RC1_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nRC1_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","270x480","--samples","4","--frames",f"{first}-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",RC1_NATIVE=native,RC1_ATTEST=attest,RC1_FINISH=finish))
