"""Anonymous elevated-support rig test. No production story.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=5,24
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
# Independent anonymous rig / elevated support test.
import jump
variant=sys.argv[sys.argv.index("--")+2]
h=1.4
require(variant in ("front_left","front_right"),"unknown camera variant")
az={"front_left":-35,"front_right":35}[variant]
require(native_hash=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9","native asset drift")
roots={"seat":"parkBench_A.001"}
label="seat"
material_color="original";material_spec=None
scene=bpy.context.scene
floor=1.7500101327896118
seat=3.5316295623779297
x,y0,y1=593.9283,-346.8528,-349.1028
S=anim.Scene("anonymous_elevated_support",duration=1.5)
a=S.actor("resident",avatar="red",x=x,y=y0,yaw=180)
start=.20
lift=start+(jump.P["crouch_fr"]+jump.P["crouch_hold_fr"]+jump.P["unroll_fr"])*jump.F
land=lift+jump.P["air_fr"]*jump.F*math.sqrt(h/jump.P["clearance"])
jump.jump(a,start,dx=0,dy=y1-y0,height=h,scene=None)
@a.layer
def raised_landing(actor,t):
    return {"root.z":(seat-floor)*min(1.,max(0.,(t-lift)/(land-lift)))}
shots.shot(S,0,a,size=.35,height="chest",az=az,el=12,move="hold",follow=True)
data=S.bake(24)
for fr in data["frames"]:
    st=fr["actors"]["resident"]
    st["loc"]=[*st["loc"][:2],st["loc"][2]+floor]
    for k in ("pos","target"):
        p=fr["cam"][k]
        fr["cam"][k]=[*p[:2],p[2]+floor]
data["set"]="modern_city_native"
data["look"]=dict(exposure=.3,sat=1.08,contrast=.06,ambient=dict(color="#7d88c6",strength=.54),sun=dict(energy=2.25,az=155.0,angle=6.0))
require(len(data["frames"])==36,"unexpected duration")
(out/"SEAT_JUMP_INPUT.json").write_text(json.dumps(dict(scope="anonymous technical rig only",source_artifact=16099623785,seat=seat,floor=floor,start=[x,y0],end=[x,y1],height=h,camera_az=az,lift=lift,land=land),indent=2))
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
    # Keep the author joint animation. Correct the lowest posed leg proxy
    # only on the measured ground/seat phases, not during airborne travel.
    corrections=[]
    rig=rigs["resident"]
    root_ob=rig["root"]
    for f in range(1,len(data["frames"])+1):
        t=(f-1)/24
        if lift<t<land:continue
        scene.frame_set(f);bpy.context.view_layer.update()
        support_z=floor if t<=lift else seat
        leg_min=[]
        for part in ("Left Leg","Right Leg"):
            ob=rig["parts"][part]
            leg_min.append(min((ob.matrix_world@Vector(p)).z for p in ob.bound_box))
        delta=support_z-min(leg_min)
        require(abs(delta)<.5,"unexpected support correction")
        root_ob.location.z+=delta
        root_ob.keyframe_insert("location",frame=f)
        st=data["frames"][f-1]["actors"]["resident"]
        st["loc"]=list(root_ob.location)
        corrections.append(dict(frame=f,support=support_z,delta=delta,original_leg_min=leg_min))
    bake.write_text(json.dumps(data,sort_keys=True))
    (out/"SUPPORT_CORRECTIONS.json").write_text(json.dumps(dict(scope="lowest leg bounding box plane correction; exact seat footprint and mesh intersection unverified",rows=corrections),indent=2))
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
        sampled.append(f)
    contact_samples(scene,rigs)
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_TECHNICAL_ONLY",location=roots[label],placement_evidence="SEAT_JUMP_INPUT.json",native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE_PLUS_MEASURED_SUPPORT_CORRECTION",variant=variant,material_color=material_color,material_spec=material_spec,look=data["look"],fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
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
    pass  # original author rig and materials

def contact_samples(scene,rigs):
    rows=[]
    for f in range(first,last+1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        row={"frame":f,"phase":"air" if lift<(f-1)/24<land else ("after_landing" if (f-1)/24>=land else "before_lift"),"legs":{}}
        for part in ("Left Leg","Right Leg"):
            ob=rigs["resident"]["parts"][part]
            bb=[ob.matrix_world@Vector(p) for p in ob.bound_box]
            low=sorted(bb,key=lambda p:p.z)[:4]
            row["legs"][part]={"min_z":min(p.z for p in bb),"lowest_bbox_corners":[list(p) for p in low],"seat_reference_delta":min(p.z for p in bb)-seat,"floor_reference_delta":min(p.z for p in bb)-floor}
        rows.append(row)
    (out/"POSED_FOOT_BOUNDS.json").write_text(json.dumps(dict(scope="posed leg bounding box proxy only; no exact collision or contact approval",samples=rows),indent=2))
    scene.frame_set(first)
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
