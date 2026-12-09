"""Scoped technical pilot, not EP02 approval. P02 standing evidence 15998404687.
Same 3 author bridge anchors as RC1 candidate; no new city geometry, no story text.
"""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=12,27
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
roots={"road076":"straight_90x45.076","j02":"t_intersection","j06":"t_intersection.004","j01":"4way_intersection"}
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
# Multi-actor native movement check; use verified route anchors, not map centers.
from itertools import combinations
anchors={"j02":(824.49951171875,-359.4998779296875,1),"road076":(375.49951171875,-195.49993896484375,1)}
require(label in anchors,"unsupported group site")
x,y,dy=anchors[label]
def build(az,el,spacing,layout,ox,oy,travel):
    xx,yy=x+ox,y+oy
    S=anim.Scene("native_group_probe",duration=1.5)
    avatars=["jax","dad"] if label=="j02" else ["red","jax","dad"]
    names=["actor_"+str(i) for i in range(len(avatars))]
    A={}
    for i,(name,av) in enumerate(zip(names,avatars)):
        dx,oy=layout[i]
        px,py=xx+dx*spacing,yy+oy*spacing
        yaw=0 if label=="road076" else (180 if layout[1][1]<0 else 0) if i==0 else (0 if layout[1][1]<0 else 180)
        a=S.actor(name,avatar=av,x=px,y=py,yaw=yaw)
        A[name]=a
        use.alive_layer(a,-.2,1.7)
        if label=="j02":
            if i==0:
                act.point(a,.18,at_xy=(xx+layout[1][0]*spacing,yy+layout[1][1]*spacing),side="r",hold=.8,scene=S)
            else:
                act.look(a,.36,turn=8,nod=6,scene=S)
                act.nod(a,.65,deg=10,scene=S)
        else:
            walk.walk(a,.12+i*.05,px,py+travel,scene=S,gait="run")
    # Fit the complete action envelope using the author's own box-subject camera.
    shots.prepare(S)
    pts=[]
    for i in range(36):
        for a in A.values():
            p,_=shots.points(a,i/24);pts.extend(p)
    lo=[min(p[k] for p in pts) for k in range(3)]
    hi=[max(p[k] for p in pts) for k in range(3)]
    box=dict(pos=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]),size=tuple(max(.1,hi[k]-lo[k]) for k in range(3)),yaw=0)
    shots.shot(S,0,box,size="group",height="chest",az=az,el=el,world_az=True,move="pull",amount=.03,drift=0,width=.86,face_y=.49,follow=False)
    data=S.bake(24)
    min_root_gap=1e9
    for i,fr in enumerate(data["frames"]):
        boxes={}
        heights=[]
        for name,a in A.items():
            st=fr["actors"][name];px,py,pz=st["loc"];g=support(px,py);heights.append(g)
            local=[support(px+ox,py+oy) for ox,oy in ((-.5,0),(.5,0),(0,-.5),(0,.5))]
            if max(local+[g])-min(local+[g])>.35:raise ValueError("uneven actor support")
            st["loc"]=[px,py,pz+g]
            b=a.bounds(i/24)
            boxes[name]=([b["min"][0],b["min"][1],b["min"][2]+g],[b["max"][0],b["max"][1],b["top"]+g])
            if i:
                prev=data["frames"][i-1]["actors"][name]["loc"]
                for h in (.65,2.6,4.2):
                    for side in (-.65,0,.65):
                        if not clear((prev[0]+side,prev[1],prev[2]+h),(px+side,py,g+h)):raise ValueError("body trajectory obstruction")
        for k in ("pos","target"):fr["cam"][k]=[*fr["cam"][k][:2],fr["cam"][k][2]+sum(heights)/len(heights)]
        rects={}
        for name,(lo,hi) in boxes.items():
            px,py,pz=fr["actors"][name]["loc"]
            for h in (.12,.35,1.4,2.6,4.5):
                for side in ((-.35,0,.35) if h<.4 else (0,)):
                    if not clear(fr["cam"]["pos"],(px+side,py,pz+h)):raise ValueError("native foreground occlusion")
            pts=[shots.project(fr["cam"],(u,v,w)) for u in (lo[0],hi[0]) for v in (lo[1],hi[1]) for w in (lo[2],hi[2])]
            if any(q[2]<=0 or not (.02<=q[0]<=.98 and .02<=q[1]<=.98) for q in pts):raise ValueError("group body crop")
            rects[name]=(min(q[0] for q in pts),max(q[0] for q in pts),min(q[1] for q in pts),max(q[1] for q in pts))
        for a,b in combinations(names,2):
            al,ah=boxes[a];bl,bh=boxes[b]
            if all(min(ah[k],bh[k])-max(al[k],bl[k])>.05 for k in range(3)):raise ValueError("body envelope intersection")
            ar,br=rects[a],rects[b]
            overlap=max(0,min(ar[1],br[1])-max(ar[0],br[0]))*max(0,min(ar[3],br[3])-max(ar[2],br[2]))
            area=min((ar[1]-ar[0])*(ar[3]-ar[2]),(br[1]-br[0])*(br[3]-br[2]))
            if overlap/max(area,.0001)>.12:raise ValueError("screen envelope overlap")
            dist=(Vector(fr["actors"][a]["loc"])-Vector(fr["actors"][b]["loc"])).xy.length
            min_root_gap=min(min_root_gap,dist)
    return data,min_root_gap
attempts=[];data=None;selected=None
# Start at exact R3 anchors; test modest variations, not the whole town again.
layouts=[[(0,0),(0,-1),(0,-2)]]
offsets=[(0,0),(0,2),(0,-2),(-1,0),(1,0)] if label=="j02" else [(2,0),(2,2),(2,-2),(3,0),(1,0)]
for travel in ((0,) if label=="j02" else (8.0,6.0,4.5)):
    for ox,oy in offsets:
        for spacing in (4.0,3.6,4.5):
            for az in (70,110,90,-70,-110,-90):
                for el in (22,30):
                    try:
                        data,gap=build(az,el,spacing,layouts[0],ox,oy,travel)
                        selected=dict(anchor=[x+ox,y+oy,support(x+ox,y+oy)],az=az,el=el,spacing=spacing,layout=layouts[0],travel=travel,min_root_gap=gap)
                        break
                    except ValueError as e:
                        attempts.append(dict(az=az,el=el,spacing=spacing,offset=[ox,oy],travel=travel,error=str(e)))
                if data is not None:break
            if data is not None:break
        if data is not None:break
    if data is not None:break

(out/"GROUP_RECEIPT.json").write_text(json.dumps(dict(scope="native group route and camera; not episode approval",root=roots[label],selected=selected,attempts=attempts),indent=2))
require(data is not None,"no valid group layout")
data["set"]="modern_city_native";data["look"]=dict(exposure=.5,sat=1.04,contrast=.02,ambient=dict(color="#e4ecff",strength=1.0),sun=dict(energy=3.0,elev=48,az=-35,color="#fff1dc",angle=6))
require(len(data["frames"])==36,"unexpected duration")
bake=out/"pilot_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="day"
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
        sampled.append(f)
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_TECHNICAL_ONLY",location=roots[label],placement_evidence="GROUP_RECEIPT.json",native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE",fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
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
sys.path.insert(0,str(root/"bo-scene-props"))
from jax_outfit import import_jax
for old,new in {
    "    rig = rbx_import.import_avatar(adir, name)":"    rig = RC1_JAX(os.path.dirname(adir),name,shirt=\"jax\") if avatar==\"jax\" else rbx_import.import_avatar(adir,name)",
    "bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
    "for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in RC1_NATIVE] + [cam.data]:",
    "bpy.ops.render.render(animation=True)":"RC1_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nRC1_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","270x480","--samples","4","--frames",f"{first}-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",RC1_NATIVE=native,RC1_ATTEST=attest,RC1_FINISH=finish,RC1_JAX=import_jax))
