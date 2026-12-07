"""Scoped technical pilot, not EP02 approval. P02 standing evidence 15998404687.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=12,15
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

before={o:(o.data,o.parent,tuple(tuple(row) for row in o.matrix_basis),o.hide_render,o.hide_viewport) for o in native}
def assert_native():
    require(native.issubset(set(bpy.context.scene.objects)),"native removed")
    for o,(d,p,m,hr,hv) in before.items():
        require(o.data==d and o.parent==p and tuple(tuple(row) for row in o.matrix_basis)==m and o.hide_render==hr and o.hide_viewport==hv,"native changed "+o.name)
sys.path[:0]=[str(root/"engine/bounce"/p) for p in ("core","moves","camera","render")]+[str(root/"engine/blender")]
import anim,act,use,shots,sets as bsets
# Anonymous production-route probes, using native support and author movement.
import walk
label=sys.argv[sys.argv.index("--")+2]
roots={"hat":"t_intersection.004","flashlight":"t_intersection.004"}
root_obj=bpy.context.scene.objects.get(roots[label])
require(root_obj is not None,"native root absent")
center=root_obj.matrix_world.translation
scene=bpy.context.scene
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def support(x,y):
    hit,p,n,idx,o,m=scene.ray_cast(dg,(x,y,12),(0,0,-1),distance=20)
    if not hit or not o.name.lower().startswith(("road_","sidewalk","crosswalk")) or n.z<.8:raise ValueError("unsupported "+(o.name if hit else "NO_HIT"))
    return p.z
def clear(a,b):
    a,b=Vector(a),Vector(b);d=b-a
    if d.length<.05:return True
    hit,*_=scene.ray_cast(dg,a,d.normalized(),distance=max(.001,d.length-.15))
    return not hit
# Fit candidates on real Red rig, using verified J06 support and author camera/acting.
require(label in ("hat","flashlight"),"invalid prop variant")
x,y=285.49951171875,-285.4999694824219
z=support(x,y)
S=anim.Scene("anonymous_prop_fit",duration=1.5)
a=S.actor("resident",avatar="red",x=x,y=y,yaw=180)
use.alive_layer(a,-.2,1.7)
act.look(a,.25,turn=12,nod=-3,scene=S)
if label=="flashlight":
    act.point(a,.18,at_xy=(x+2,y-8),side="r",hold=.9,scene=S)
shots.shot(S,0,a,size=.48,height="chest",az=55,el=8,move="push",amount=.04,follow=False)
data=S.bake(24)
for fr in data["frames"]:
    st=fr["actors"]["resident"]
    st["loc"]=[*st["loc"][:2],st["loc"][2]+z]
    for k in ("pos","target"):fr["cam"][k]=[*fr["cam"][k][:2],fr["cam"][k][2]+z]
    for h in (1.1,2.6,4.5):
        if not clear(fr["cam"]["pos"],(x,y,z+h)):raise RuntimeError("native foreground blocked")
data["set"]="modern_city_native";data["look"]=dict(exposure=.3,sat=1.08,contrast=.06,ambient=dict(color="#7d88c6",strength=.54),sun=dict(energy=2.25,az=155.0,angle=6.0))
require(len(data["frames"])==36,"unexpected duration")
bake=out/"pilot_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="night"
def native_build(name,scene,look):
    require(name=="modern_city_native","unexpected set")
    night=look["name"]=="night" or bool(look.get("night"))
    bsets.sky(scene,"night" if night else "day",look)
    s=look["sun"]
    if s["energy"]>0:bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    return dict(night=night,look=look)
bsets.build=native_build
def attest(scene,cam,rigs,data,samples,res):
    assert_native()
    require(scene.camera==cam and scene.render.engine=="BLENDER_EEVEE","engine/camera mismatch")
    require([scene.render.resolution_x,scene.render.resolution_y]==res==[270,480] and int(scene.eevee.taa_render_samples)==samples==16,"actual profile mismatch")
    require(scene.render.fps==24 and scene.render.fps_base==1 and (scene.frame_start,scene.frame_end)==(first,last),"timing mismatch")
    sampled=[]
    for f in range(first,last+1):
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
        fit_sample(scene,f)
        sampled.append(f)
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_TECHNICAL_ONLY",location=roots[label],placement_evidence="PROP_FIT_RECEIPT.json",native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE",fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
def finish():
    try:
        assert_native();require(sha(native_path)==native_hash,"source changed")
        files=sorted((out/"frames").glob("*.png"));require(len(files)==last-first+1,"missing frames")
        receipt=json.loads((out/"RUNTIME_RECEIPT.json").read_text())
        receipt.update(status="TECHNICAL_RENDER_COMPLETE",native_retained=True,files={p.name:sha(p) for p in files})
        (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(receipt,indent=2))
    except Exception:
        (out/"RUNTIME_RECEIPT.json").unlink(missing_ok=True);raise
sys.path.insert(0,str(root/"bo-scene-props"))
import proplib,propinfo
from small_props import register,set_lamps,remove_bo_beanie
register()
FIT={}
def local_bounds(objects,parent):
    bpy.context.view_layer.update()
    inv=parent.matrix_world.inverted()
    pts=[inv@ob.matrix_world@Vector(v) for ob in objects for v in ob.bound_box]
    require(bool(pts),"empty fit bounds")
    return [[min(v[k] for v in pts) for k in range(3)],[max(v[k] for v in pts) for k in range(3)]]
def bind_prop(rigs,data):
    rig=rigs["resident"]
    kind="bo_four_lamp_hat" if label=="hat" else "bo_flashlight"
    part=rig["parts"]["Head" if label=="hat" else "Right Arm"]
    if label=="hat":
        remove_bo_beanie(rig,"resident")
        hair=[o for o in rig["collection"].objects if o.type=="MESH" and o.name=="resident_Messy Hair"]
        require(len(hair)==1,"original hair missing")
        lo,hi=local_bounds([part]+hair,part)
        cx=(lo[0]+hi[0])/2;cy=(lo[1]+hi[1])/2
        # Conservative elliptical fit from actual head/hair width and depth; visual review mandatory.
        s=max((hi[0]-lo[0])/1.98,(hi[1]-lo[1])/2.32)*1.13
        base=(cx,cy,hi[2]-.60*s)
        trials=[(12,base,False),(13,base,True),(14,base,True),(15,base,False)]
        rot=(0,0,0)
    else:
        lo,hi=local_bounds([part],part)
        base,rot=propinfo.grip(kind)
        base=tuple(base);s=1.0
        trials=[(12,base,False),(13,base,True),(14,base,True),(15,base,False)]
    item=proplib.build(kind,parent=part)
    item.rotation_euler=tuple(math.radians(v) for v in rot);item.scale=(s,)*3
    for f,loc,on in trials:
        item.location=loc;item.keyframe_insert("location",frame=f)
        lights=set_lamps(item,on,frame=f)
        require(len(lights)==(4 if label=="hat" else 1),"wrong lamp count")
    FIT.update(root=item,part=part,lights=lights,trials=trials,scale=s,rotation=list(rot),bounds=[lo,hi],checks=[])
def fit_sample(scene,frame):
    root=FIT["root"];part=FIT["part"]
    f,loc,on=next(t for t in FIT["trials"] if t[0]==frame)
    require(root.parent==part and (root.location-Vector(loc)).length<.001,"attachment drift")
    require(all((l.data.energy>0)==on for l in FIT["lights"]),"lamp energy state mismatch")
    emit=[]
    for lens in (o for o in root.children_recursive if o.get("bo_lens")):
        mat=lens.data.materials[0]
        node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        e=node.inputs["Emission Strength"].default_value
        require((e>0)==on,"lens emission mismatch")
        emit.append(e)
    rays=[]
    deps=bpy.context.evaluated_depsgraph_get()
    for light in FIT["lights"]:
        p=light.matrix_world.translation
        d=(light.matrix_world.to_quaternion()@Vector((0,0,-1))).normalized()
        hit,pos,normal,idx,obj,matrix=scene.ray_cast(deps,p+d*.04,d,distance=25)
        rays.append(dict(origin=list(p),direction=list(d),first_hit=obj.name if hit else None,distance=(pos-p).length if hit else None))
    FIT["checks"].append(dict(frame=frame,loc=list(loc),on=on,energy=[l.data.energy for l in FIT["lights"]],emission=emit,central_ray_hits=rays))
    (out/"PROP_FIT_RECEIPT.json").write_text(json.dumps(dict(scope="candidate rig attachment and lamp state only; no contact or beam approval",prop=label,part=part.name,scale=FIT["scale"],rotation=FIT["rotation"],measured_bounds=FIT["bounds"],trials=FIT["trials"],checks=FIT["checks"]),indent=2))
code=author.read_text()
for old,new in {
    "# hand props (phone / camera)":"RC1_BIND_PROP(rigs,data)\n# hand props (phone / camera)",
    "bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
    "for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in RC1_NATIVE] + [cam.data]:",
    "bpy.ops.render.render(animation=True)":"RC1_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nRC1_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","270x480","--samples","16","--frames",f"{first}-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",RC1_NATIVE=native,RC1_ATTEST=attest,RC1_FINISH=finish,RC1_BIND_PROP=bind_prop,RC1_FIT_SAMPLE=fit_sample))
