"""Anonymous two-actor scale and staging pilot; no episode data.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=8,19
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
# Anonymous two-actor scale and chase readability; no episode data.
import walk
label=sys.argv[sys.argv.index("--")+2]
variant=sys.argv[sys.argv.index("--")+3]
require(label in ("a","b") and variant in ("charcoal","slate"),"unknown case")
require(native_hash=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9","native drift")
roots={"a":"straight_90x45.076","b":"straight_90x45.076"}
require(bpy.context.scene.objects.get(roots[label]) is not None,"native root absent")
scale=1.1 if label=="a" else 1.8
radius=2.5 if label=="a" else 4.0
material_color,material_spec,ambient_strength,sun_energy,sun_az={
    "charcoal":("#252a36",.12,.60,2.6,155.0),
    "slate":("#353b49",.18,.68,3.0,135.0)}[variant]
scene=bpy.context.scene
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
cache={}
def support(x,y):
    k=(round(x,4),round(y,4))
    if k not in cache:
        hit,p,n,idx,o,m=scene.ray_cast(dg,(x,y,12),(0,0,-1),distance=20)
        cache[k]=p.z if hit and n.z>=.8 and o.name.lower().startswith(("road_","sidewalk","crosswalk")) else None
    if cache[k] is None:raise ValueError("unsupported")
    return cache[k]
def clear(a,b):
    a,b=Vector(a),Vector(b);d=b-a
    return d.length<.05 or not scene.ray_cast(dg,a,d.normalized(),distance=max(.001,d.length-.10))[0]
def lane(x,y,dx,dy,travel,rad,height):
    for step in range(round(travel*2)+1):
        u,v=x+dx*step*.5,y+dy*step*.5
        g=support(u,v)
        hs=[support(u+ox,v+oy) for ox in (-rad,0,rad) for oy in (-rad,0,rad)]
        if max(hs+[g])-min(hs+[g])>.35:raise ValueError("uneven envelope support")
        for side in (-rad*.65,0,rad*.65):
            px=u-dy*side;py=v+dx*side
            if not clear((px,py,g+.35),(px,py,g+height)):raise ValueError("vertical body obstacle")
            if step:
                for h in (1.,height*.5,height*.9):
                    if not clear((px-dx*.5,py-dy*.5,g+h),(px,py,g+h)):raise ValueError("swept body obstacle")
def build(x,y,dx,dy,gap,lat,az,el,sz):
    travel=4.5 if label=="a" else 8.
    sx,sy=x,y
    ox,oy=x+dx*gap-dy*lat,y+dy*gap+dx*lat
    lane(sx,sy,dx,dy,travel,radius,4.9*scale)
    lane(ox,oy,dx,dy,travel,1.25,4.9)
    S=anim.Scene("anonymous_pair",duration=1.5)
    yaw=math.degrees(math.atan2(-dx,dy))
    a=S.actor("resident",avatar="kai",x=ox,y=oy,yaw=yaw)
    b=S.actor("dark_rig",avatar="kai",x=sx,y=sy,yaw=yaw)
    for actor,px,py in ((a,ox,oy),(b,sx,sy)):
        use.alive_layer(actor,-.2,1.7)
        walk.walk(actor,.15,px+dx*travel,py+dy*travel,scene=S,gait="run")
    shots.shot(S,0,a,size=sz,height="chest",az=az,el=el,move="push",amount=.06,follow=True)
    shots.shot(S,13/24,b,size=sz,height="chest",az=az,el=el,move="push",amount=.06,follow=True)
    data=S.bake(24)
    min_gap=999.;max_overlap=0.
    for i,fr in enumerate(data["frames"]):
        focus="resident" if i<13 else "dark_rig"
        bounds={}
        root_base=None;ground=None;focus_scale=None
        for name,actor,sc in (("resident",a,1.),("dark_rig",b,scale)):
            st=fr["actors"][name];px,py,pz=st["loc"];g=support(px,py)
            st["loc"]=[px,py,pz+g]
            ab=actor.bounds(i/24)
            bounds[name]=[(px+(xx-px)*sc,py+(yy-py)*sc,pz+(zz-pz)*sc+g) for xx in (ab["min"][0],ab["max"][0]) for yy in (ab["min"][1],ab["max"][1]) for zz in (ab["min"][2],ab["top"])]
            if name==focus:root_base=Vector((px,py,pz));ground=g;focus_scale=sc
        p,q=(Vector(fr["actors"][n]["loc"]) for n in ("resident","dark_rig"))
        gap_now=(p-q).xy.length;min_gap=min(min_gap,gap_now)
        if gap_now<radius+1.5:raise ValueError("root envelope gap")
        for k in ("pos","target"):
            fr["cam"][k]=list(root_base+(Vector(fr["cam"][k])-root_base)*focus_scale+Vector((0,0,ground)))
        if first-1<=i<last:
            corners=bounds[focus]
            pts=[shots.project(fr["cam"],co) for co in corners]
            if any(t[2]<=0 or not (.025<=t[0]<=.975 and .025<=t[1]<=.975) for t in pts):raise ValueError("focus crop")
            if max(t[1] for t in pts)-min(t[1] for t in pts)<.28:raise ValueError("focus too small")
            for j in (0,3,4,7):
                if not clear(fr["cam"]["pos"],corners[j]):raise ValueError("focus camera occlusion")
            # Only the active shot subject must fit. Check potential foreground overlap,
            # rather than requiring the other rig to stay visible in the frame.
            other=bounds["dark_rig" if focus=="resident" else "resident"]
            op=[shots.project(fr["cam"],co) for co in other]
            if all(t[2]>0 for t in op):
                u=(min(t[0] for t in pts),max(t[0] for t in pts),min(t[1] for t in pts),max(t[1] for t in pts))
                v=(min(t[0] for t in op),max(t[0] for t in op),min(t[1] for t in op),max(t[1] for t in op))
                inter=max(0,min(u[1],v[1])-max(u[0],v[0]))*max(0,min(u[3],v[3])-max(u[2],v[2]))
                overlap=inter/max((u[1]-u[0])*(u[3]-u[2]),1e-9)
                if sum(t[2] for t in op)/len(op)<sum(t[2] for t in pts)/len(pts):
                    max_overlap=max(max_overlap,overlap)
    if max_overlap>.20:raise ValueError("foreground focus overlap exceeds .20")
    return data,min_gap,max_overlap
anchors={k:[(363.49951171875,-193.49993896484375,0,-1)] for k in ("a","b")}
attempts=[];data=None;selected=None
for x,y,dx,dy in anchors[label]:
    for gap,lat in ((6,0),):
        for az,el,sz in ((-55,22,.42),(-70,12,.42),(-90,12,.42),(-55,22,.36),(-70,22,.36),(-90,22,.36)):
            try:
                data,mg,mo=build(x,y,dx,dy,gap,lat,az,el,sz)
                selected=dict(anchor=[x,y],direction=[dx,dy],gap=gap,lateral=lat,az=az,el=el,size=sz,scale=scale,min_root_gap=mg,max_projected_overlap=mo)
                attempts.append(selected);break
            except ValueError as e:attempts.append(dict(anchor=[x,y],gap=gap,lateral=lat,az=az,el=el,size=sz,error=str(e)))
        if data is not None:break
    if data is not None:break
(out/"ROUTE_RECEIPT.json").write_text(json.dumps(dict(scope="anonymous two-cut focus coverage; sparse support and camera proxies; not exact mesh collision; frames 8-13 owner, 14-19 dark rig",root=roots[label],selected=selected,attempts=attempts),indent=2))
require(data is not None,"no viable pair candidate")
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
    rig=rigs["dark_rig"]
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
