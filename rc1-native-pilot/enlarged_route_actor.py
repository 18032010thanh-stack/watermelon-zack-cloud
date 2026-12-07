"""Scoped technical pilot, not EP02 approval. P02 standing evidence 15998404687.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=8,15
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
variant=sys.argv[sys.argv.index("--")+3]
require(variant in ("charcoal","slate"),"unknown look variant")
material_color,material_spec,ambient_strength,sun_energy,sun_az={
    "charcoal":("#252a36",.12,.60,2.6,155.0),
    "slate":("#353b49",.18,.68,3.0,135.0),
}[variant]
roots={"a":"t_intersection.004","b":"straight_90x45.076"}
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
scale=1.1 if label=="a" else 1.8
radius=2.5 if label=="a" else 4.0
travel=4.5 if label=="a" else 8.0
def build(x,y,dx,dy,az,el):
    S=anim.Scene("anonymous_route_probe",duration=1.5)
    yaw=math.degrees(math.atan2(-dx,dy))
    a=S.actor("resident",avatar="kai",x=x,y=y,yaw=yaw)
    use.alive_layer(a,-.2,1.7)
    walk.walk(a,.15,x+dx*travel,y+dy*travel,scene=S,gait="run")
    shots.shot(S,0,a,size=.30,height="chest",az=az,el=el,move="pull",amount=.05,follow=True)
    data=S.bake(24)
    for i,fr in enumerate(data["frames"]):
        st=fr["actors"]["resident"];px,py,pz=st["loc"];g=support(px,py)
        heights=[support(px+ox,py+oy) for ox in (-radius,0,radius) for oy in (-radius,0,radius)]
        if max(heights+[g])-min(heights+[g])>.35:raise ValueError("uneven foot support")
        st["loc"]=[px,py,pz+g]
        for k in ("pos","target"):
            v=Vector(fr["cam"][k]);base=Vector((px,py,0));v=base+(v-base)*scale;v.z+=g;fr["cam"][k]=list(v)
        b=a.bounds(i/24)
        # Native collision probe: full movement segment, not only standing anchor.
        if i:
            prev=data["frames"][i-1]["actors"]["resident"]["loc"]
            for h in (1.1,2.6*scale,4.2*scale):
                for side in (-radius*.7,0,radius*.7):
                    q=Vector((px-dy*side,py+dx*side,g+h))
                    p=Vector((prev[0]-dy*side,prev[1]+dx*side,prev[2]+h))
                    if not clear(p,q):raise ValueError("body trajectory obstruction")
        for h in (.18,.65,1.4*scale,2.4*scale,4.5*scale):
            for side_offset in (-.65*scale,0,.65*scale):
                view=Vector(fr["cam"]["pos"])-Vector((px,py,g));view.z=0
                side=view.normalized().cross(Vector((0,0,1)))
                q=Vector((px,py,g+h))+side*side_offset
                if not clear(fr["cam"]["pos"],q):raise ValueError("camera silhouette line blocked")
        pts=[shots.project(fr["cam"],(px+(xx-px)*scale,py+(yy-py)*scale,zz*scale+g)) for xx in (b["min"][0],b["max"][0]) for yy in (b["min"][1],b["max"][1]) for zz in (b["min"][2],b["top"])]
        if any(q[2]<=0 or not (.02<=q[0]<=.98 and .02<=q[1]<=.98) for q in pts):raise ValueError("body crop")
    if (Vector(data["frames"][-1]["actors"]["resident"]["loc"])-Vector(data["frames"][0]["actors"]["resident"]["loc"])).xy.length<3:raise ValueError("insufficient motion")
    score=0
    for f in (0,17,35):
        fr=data["frames"][f];pos=Vector(fr["cam"]["pos"]);target=Vector(fr["cam"]["target"])
        forward=(target-pos).normalized()
        side=forward.cross(Vector((0,0,1))).normalized()
        up=side.cross(forward).normalized()
        for u in (-.18,0,.18):
            for v in (.03,.17,.30):
                direction=(forward+side*u+up*v).normalized()
                hit,p,n,idx,o,m=scene.ray_cast(dg,pos,direction,distance=120)
                if hit and not o.name.lower().startswith(("road_","sidewalk","crosswalk")):score+=1
    return data,score
attempts=[];data=None;selected=None
# A uses measured clear section; B tests only adjacent existing native lanes.
anchors={"a":[(318.3978576660156,-223.12142944335938,1,0)],
         "b":[(367.49951171875-off,-193.49993896484375,0,-1) for off in (4,8,6,10,12)]}
best=-1
for x,y,dx,dy in anchors[label]:
    for az in ((-55,-70,-35,55,70,35) if label=="a" else (-70,-55,55,35,-35,70)):
        for el in (12,22):
            try:
                candidate,score=build(x,y,dx,dy,az,el)
                attempts.append(dict(anchor=[x,y],az=az,el=el,background_score=score))
                if score>best:
                    best=score;data=candidate;selected=dict(anchor=[x,y,support(x,y)],direction=[dx,dy],az=az,el=el,scale=scale,travel=travel,background_score=score)
            except ValueError as e:
                attempts.append(dict(anchor=[x,y],az=az,el=el,error=str(e)))
    if data is not None:break
(out/"ROUTE_RECEIPT.json").write_text(json.dumps(dict(scope="native one-actor route and camera only",root=roots[label],selected=selected,attempts=attempts),indent=2))
require(data is not None,"no verified route candidate")
data["set"]="modern_city_native";data["look"]=dict(exposure=.3,sat=1.08,contrast=.06,ambient=dict(color="#7d88c6",strength=ambient_strength),sun=dict(energy=sun_energy,az=sun_az,angle=6.0))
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
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_TECHNICAL_ONLY",location=roots[label],placement_evidence="ROUTE_RECEIPT.json",native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE",variant=variant,material_color=material_color,material_spec=material_spec,look=data["look"],fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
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
    rig=rigs["resident"]
    mat=bsets.mat("RC1_generic_dark_surface_"+variant,material_color,rough=.85,spec=material_spec)
    for ob in rig["collection"].objects:
        if ob.type=="MESH":
            for slot in ob.material_slots:slot.link="OBJECT";slot.material=mat
    rig["root"].scale=(scale,)*3
    for i in range(1,len(data["frames"])+1):rig["root"].keyframe_insert("scale",frame=i)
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
