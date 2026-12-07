"""Anonymous paired lamp response test, no private story data.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=1,2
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
# Anonymous fixed-pose lamp on/off reference, independent of any episode.
label=sys.argv[sys.argv.index("--")+2]
variant=label
material_color="original";material_spec=None
sites={
 "009":("lantern_glass.009",[322.8978576660156,-223.12142944335938,1.75001060962677]),
 "013":("lantern_glass.013",[322.8978271484375,-275.6214599609375,1.7500131130218506]),
 "023":("lantern_glass.023",[225.4737548828125,-223.1214599609375,1.750009536743164]),
 "020":("lantern_glass.020",[382.3104553222656,-253.12193298339844,1.7500088214874268]),
}
require(native_hash=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9","native drift")
lens_name,anchor=sites[label]; roots={label:lens_name}
scene=bpy.context.scene
glass=scene.objects[lens_name];bulb=scene.objects["bulbs."+label]
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
x,y,z=anchor
hit,p,n,idx,o,m=scene.ray_cast(dg,(x,y,z+5),(0,0,-1),distance=10)
require(hit and n.z>.8 and abs(p.z-z)<.05,"support drift")
corners=[bulb.matrix_world@Vector(v) for v in bulb.bound_box]
lens_corners=[glass.matrix_world@Vector(v) for v in glass.bound_box]
center=sum(corners,Vector((0,0,0)))/8
origin=Vector((center.x,center.y,min(v.z for v in corners+lens_corners)))
goal=Vector((x,y,z+2.5))
def clear(q,t):
    d=t-q
    return not scene.ray_cast(dg,q,d.normalized(),distance=max(.001,d.length-.15))[0]
targets=[Vector((x+dx,y,z+h)) for dx in (-.6,0,.6) for h in (1.1,2.5,4.5)]
trials=[];lamp_pos=None
for dz in (.15,.4,.8):
    for rad in (0,.25,.5,.8):
        for angle in range(0,360,45) if rad else (0,):
            t=math.radians(angle);q=origin+Vector((rad*math.cos(t),rad*math.sin(t),-dz))
            direction=(goal-q).normalized()
            count=sum(clear(q,v) and (v-q).normalized().dot(direction)>=math.cos(math.radians(32)) for v in targets)
            trials.append({"origin":list(q),"clear_targets":count})
            if count==len(targets):lamp_pos=q;break
        if lamp_pos is not None:break
    if lamp_pos is not None:break
(out/"LAMP_PROBE.json").write_text(json.dumps(dict(lens=lens_name,anchor=anchor,source="native survey artifact 16091371433",trials=trials,selected=list(lamp_pos) if lamp_pos is not None else None,scope="geometric clearance only"),indent=2))
require(lamp_pos is not None,"no clear native emitter aperture")
S=anim.Scene("anonymous_light_reference",duration=1.0)
a=S.actor("resident",avatar="kai",x=x,y=y,yaw=0)
camera_options=[]
data=None
for az in (35,-35,55,-55,70,-70):
    SS=anim.Scene("anonymous_light_reference",duration=1.0)
    aa=SS.actor("resident",avatar="kai",x=x,y=y,yaw=0)
    shots.shot(SS,0,aa,size="medium",height="chest",az=az,el=12,move="hold")
    d=SS.bake(24)
    fr=d["frames"][0];c0=fr["cam"]
    p0=Vector(c0["pos"]);p0.z+=z
    if not all(clear(p0,t) for t in targets):continue
    data=d;camera_options.append(az);break
require(data is not None,"no clear fixed camera")
import copy
template=copy.deepcopy(data["frames"][0])
data["frames"]=[]
for i in range(2):
    fr=copy.deepcopy(template);fr["t"]=i/24
    st=fr["actors"]["resident"];st["loc"]=[*st["loc"][:2],st["loc"][2]+z]
    for k in ("pos","target"):
        v=fr["cam"][k];fr["cam"][k]=[*v[:2],v[2]+z]
    data["frames"].append(fr)
data["set"]="modern_city_native"
data["look"]=dict(exposure=.3,sat=1.08,contrast=.06,ambient=dict(color="#7d88c6",strength=.54),sun=dict(energy=2.25,az=155.0,angle=6.0))
bake=out/"pilot_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="night"
LAMP={}
def native_build(name,scene,look):
    require(name=="modern_city_native","unexpected set")
    night=look["name"]=="night" or bool(look.get("night"))
    bsets.sky(scene,"night" if night else "day",look)
    s=look["sun"]
    if s["energy"]>0:bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    light=bpy.data.lights.new("RC1_reference_lamp","SPOT")
    ob=bpy.data.objects.new("RC1_reference_lamp",light);scene.collection.objects.link(ob)
    ob.location=lamp_pos;ob.rotation_euler=(goal-lamp_pos).to_track_quat("-Z","Y").to_euler()
    light.color=(1,.82,.52);light.spot_size=math.radians(64);light.spot_blend=.32
    mat=bsets.emit_mat("RC1_reference_lens","#ffe3ad",3.0)
    for part in (glass,bulb):
        for slot in part.material_slots:slot.link="OBJECT";slot.material=mat
    strength=next(n for n in mat.node_tree.nodes if n.type=="EMISSION").inputs["Strength"]
    for f,on in ((1,False),(2,True)):
        light.energy=28000 if on else 0
        strength.default_value=3.0 if on else 0
        light.keyframe_insert("energy",frame=f);strength.keyframe_insert("default_value",frame=f)
    LAMP.update(light=light,strength=strength)
    return dict(night=night,look=look)
bsets.build=native_build
def attest(scene,cam,rigs,data,samples,res):
    assert_native()
    require(scene.camera==cam and scene.render.engine=="BLENDER_EEVEE","engine/camera mismatch")
    require([scene.render.resolution_x,scene.render.resolution_y]==res==[270,480] and int(scene.eevee.taa_render_samples)==samples==16,"actual profile mismatch")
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
        require(abs(LAMP["light"].energy-(28000 if f==2 else 0))<.001,"lamp state drift")
        require(abs(LAMP["strength"].default_value-(3 if f==2 else 0))<.001,"lens state drift")
        sampled.append(f)
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_TECHNICAL_ONLY",location=roots[label],placement_evidence="LAMP_PROBE.json",native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE",variant=variant,material_color=material_color,material_spec=material_spec,look=data["look"],fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
def finish():
    try:
        assert_native();require(sha(native_path)==native_hash,"source changed")
        files=sorted((out/"frames").glob("*.png"));require(len(files)==last-first+1,"missing frames")
        receipt=json.loads((out/"RUNTIME_RECEIPT.json").read_text())
        receipt.update(status="TECHNICAL_RENDER_COMPLETE",native_retained=True,files={p.name:sha(p) for p in files})
        (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(receipt,indent=2))
    except Exception:
        (out/"RUNTIME_RECEIPT.json").unlink(missing_ok=True);raise
def bind_scaled(rigs,data):
    pass # retain original author actor materials
code=author.read_text()
for old,new in {
    "# hand props (phone / camera)":"RC1_BIND_SCALED(rigs,data)\n# hand props (phone / camera)",
    "bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
    "for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in RC1_NATIVE] + [cam.data]:",
    "bpy.ops.render.render(animation=True)":"RC1_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nRC1_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","270x480","--samples","16","--frames",f"{first}-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",RC1_NATIVE=native,RC1_ATTEST=attest,RC1_FINISH=finish,RC1_BIND_SCALED=bind_scaled))
