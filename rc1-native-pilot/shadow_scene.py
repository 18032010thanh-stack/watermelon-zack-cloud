"""Scoped native lamp, dark shadow and author motion integration. No episode narration or approved production location."""
import os,sys,pathlib,hashlib,json,math,time
from pathlib import Path
import bpy
from mathutils import Vector,Euler
root=Path.cwd(); out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
first,last=map(int,sys.argv[sys.argv.index("--")+2].split("-"))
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
require(all(bpy.context.scene.objects.get(n) is not None for n in ("bulbs.024","lantern_glass.024")),"native lamp missing")
before={o:(o.data,o.parent,tuple(tuple(row) for row in o.matrix_basis),o.hide_render,o.hide_viewport) for o in native}
def assert_native():
    require(native.issubset(set(bpy.context.scene.objects)),"native removed")
    for o,(d,p,m,hr,hv) in before.items():
        require(o.data==d and o.parent==p and tuple(tuple(row) for row in o.matrix_basis)==m and o.hide_render==hr and o.hide_viewport==hv,"native changed "+o.name)
sys.path[:0]=[str(root/"engine/bounce"/p) for p in ("core","moves","camera","render")]+[str(root/"engine/blender")]
import anim,act,use,shots,sets as bsets
# Anonymous integration of native lamp and shadow. No episode narration.
import walk
scene=bpy.context.scene
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def floor(x,y):
    hit,p,n,idx,o,m=scene.ray_cast(dg,(x,y,5.5),(0,0,-1),distance=12)
    if not hit or not o.name.lower().startswith(("road_","sidewalk","crosswalk")):raise ValueError("bad support "+str((x,y))+" "+(o.name if hit else "none"))
    return float(p.z)
# Choose a real walkable lane and a clear aperture together, rather than moving
# the emitter away from its housing or removing its hanging flower baskets.
bulb=scene.objects["bulbs.024"]
glass=scene.objects["lantern_glass.024"]
corners=[bulb.matrix_world@Vector(v) for v in bulb.bound_box]
p=sum(corners,Vector((0,0,0)))/8
lens_corners=[glass.matrix_world@Vector(v) for v in glass.bound_box]
bottom=min(v.z for v in corners+lens_corners)
origin=Vector((p.x,p.y,bottom))
lamp_trials=[]
def candidates():
    # Search nearby existing sidewalks first. No new road/floor, no moving objects.
    lanes=[(577.4046020507812,-178.1368408203125),(576.0,-173.8)]
    lanes += [(p.x+dx,p.y+dy) for dx in (3,-3,5,-5,7,-7,9,-9,11,-11,0) for dy in (0,-4,4,-7,7,-10,10)]
    for xx,yy in lanes:
        try:
            heights=[floor(xx+off,yy+t) for t in (-4,-3,-2,-1,0,1,2,3,4,4.5,5) for off in (0,-.65,.65)]
        except ValueError:continue
        if max(heights)-min(heights)>.7:continue
        zz=floor(xx,yy)
        goal=Vector((xx,yy+2.25,zz+2.5))
        # Keep the emitter attached at the measured lens underside.
        for dz in (.15,.4,.8):
            for rad in (.8,.5,.25,0):
                for ang in range(0,360,45) if rad else (0,):
                    theta=math.radians(ang)
                    q=origin+Vector((rad*math.cos(theta),rad*math.sin(theta),-dz))
                    direction=(goal-q).normalized()
                    clear=True
                    for dt in (0,1,2,3,4,4.5):
                        for h in (2.0,3.5):
                            t=Vector((xx,yy+dt, floor(xx,yy+dt)+h))
                            d=t-q
                            hit,pt,n,idx,ob,m=scene.ray_cast(dg,q,d.normalized(),distance=max(.001,d.length-.15))
                            if hit or d.normalized().dot(direction)<math.cos(math.radians(32)):
                                clear=False
                                if len(lamp_trials)<150:lamp_trials.append(dict(lane=[xx,yy],origin=list(q),blocker=ob.name if hit else "cone"))
                                break
                        if not clear:break
                    if clear:
                        yield xx,yy,zz,q,direction,goal
                        break
                else:continue
                break
            else:continue
            break
OFF=13; RESTORE=53; RETURN=65; N=72
def build(az,gap,profile,delay,end_y):
    S=anim.Scene("native_light_integration",duration=N/24,set_name="modern_city_native")
    S.look=dict(exposure=.45,sat=1.04,contrast=.02,ambient=dict(color="#9ba7cf",strength=.75),sun=dict(energy=3.6,elev=48,az=-35,color="#d8e5ff",angle=6))
    a=S.actor("resident",avatar="kai",x=x,y=y,yaw=0)
    sh=S.actor("live_shadow",avatar="kai",x=x,y=y-gap,yaw=0)
    use.alive_layer(a,-.2,3.2);use.alive_layer(sh,.5,3.2)
    act.look(a,.12,turn=20,nod=8,scene=S)
    act.shock(a,.62,face="worried",scene=S)
    a.face(2.45,"neutral")
    walk.walk(a,.83,x,y+4.5,scene=S,gait="run")
    walk.walk(sh,delay,x,y+end_y,scene=S,gait="run")
    act.look(a,2.32,turn=-25,nod=12,scene=S)
    sh.visible=[(0,False),((OFF-1)/24,True),((RETURN-1)/24,False)]
    shots.shot(S,0,a,size="wide",height="chest",az=az,move="pull",amount=.10,follow=True)
    # Preserve the proven opening and return; change only pursuit coverage.
    width,height,elev,pursuit_az=profile
    shots.shot(S,1.0,[a,sh],size=.45,height=height,el=elev,az=pursuit_az,move="pull",amount=.07,width=width,follow=False,face_y=.48,pose_t=1.5)
    shots.shot(S,2.125,[a,sh],size="group",height="chest",az=az,move="push",amount=.06,follow=True)
    data=S.bake(24)
    for i,fr in enumerate(data["frames"],1):
        st=fr["actors"]["live_shadow"];owner=fr["actors"]["resident"]
        t=(i-1)/24
        original={name:tuple(q["loc"]) for name,q in fr["actors"].items()}
        posed={"resident":a.bounds(t),"live_shadow":sh.bounds(t)}
        if OFF<=i<29:
            u=(i-OFF)/16
            st["loc"]=[owner["loc"][0]*(1-u)+st["loc"][0]*u,owner["loc"][1]*(1-u)+st["loc"][1]*u,st["loc"][2]]
            scale=[.85+.25*u,.85+.25*u,.025+1.075*u]
        elif RESTORE<=i<RETURN:
            u=(i-RESTORE)/(RETURN-RESTORE)
            st["loc"]=[owner["loc"][0]*u+st["loc"][0]*(1-u),owner["loc"][1]*u+st["loc"][1]*(1-u),st["loc"][2]]
            scale=[1.1*(1-u)+.05*u,1.1*(1-u)+.05*u,1.1*(1-u)+.025*u]
        elif OFF<=i<RETURN:scale=[1.1,1.1,1.1]
        else:scale=[.05,.05,.025]
        fr["rc1_shadow_scale"]=scale
        fr["rc1_lamp_on"]=bool(i<OFF or i>=RESTORE)
        fr["rc1_shadow_state"]="attached" if i<OFF or i>=RETURN else ("detaching" if i<29 else ("pursuit" if i<RESTORE else "returning"))
        for q in fr["actors"].values():
            q["loc"]=[*q["loc"][:2],q["loc"][2]+floor(*q["loc"][:2])]
        for k in ("pos","target"):fr["cam"][k]=[*fr["cam"][k][:2],fr["cam"][k][2]+z]
        if 29<=i<RESTORE:
            fr["rc1_pose_boxes"]={}
            for name,b in posed.items():
                origin=original[name];dest=fr["actors"][name]["loc"]
                s=scale if name=="live_shadow" else (1,1,1)
                lo=[dest[k]+(b["min"][k]-origin[k])*s[k] for k in range(3)]
                hi=[dest[k]+((b["top"] if k==2 else b["max"][k])-origin[k])*s[k] for k in range(3)]
                fr["rc1_pose_boxes"][name]=[lo,hi]
    return data
def visible(p,q):
    d=q-p
    hit,*_=scene.ray_cast(dg,p,d.normalized(),distance=max(.001,d.length-.15))
    return not hit
def inspect(data):
    blocked=[];back=[];beam=[]
    for i,fr in enumerate(data["frames"],1):
        cam=Vector(fr["cam"]["pos"]);a=fr["actors"]["resident"];loc=Vector(a["loc"])
        v=cam-loc;v.z=0
        front=Vector((-math.sin(a["yaw"]),math.cos(a["yaw"]),0))
        if v.length<.1 or v.normalized().dot(front)<.15:back.append(i)
        for dz in (3.0,4.5):
            if not visible(cam,loc+Vector((0,0,dz))):blocked.append((i,"owner",dz))
        if 29<=i<RESTORE:
            sh=Vector(fr["actors"]["live_shadow"]["loc"])
            if not visible(cam,sh+Vector((0,0,3.5))):blocked.append((i,"shadow",3.5))
            def rect(name):
                lo,hi=fr["rc1_pose_boxes"][name]
                pts=[shots.project(fr["cam"],(xx,yy,zz)) for xx in (lo[0],hi[0]) for yy in (lo[1],hi[1]) for zz in (lo[2],hi[2])]
                if any(p[2]<=0 for p in pts):return None
                return (min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts))
            ar,sr=rect("resident"),rect("live_shadow")
            if ar is None or sr is None:blocked.append((i,"bounds_behind_camera",0))
            else:
                gap=max(sr[0]-ar[1],ar[0]-sr[1],sr[2]-ar[3],ar[2]-sr[3])
                inside=all(.025<=q<=.975 for q in (*ar,*sr))
                if gap<.015 or not inside:blocked.append((i,"body_box_gap_or_crop",round(gap,3),inside))
        if i<OFF or RESTORE<=i<RETURN:
            target=loc+Vector((0,0,2.5));d=target-lamp_pos
            if d.normalized().dot(lamp_dir)<math.cos(math.radians(32)) or not visible(lamp_pos,target):beam.append(i)
    return blocked,back,beam
# One joint selection pass; reject candidate lanes rather than forcing a light through flowers.
attempts=[];data=None;selected_lane=None
for x,y,z,lamp_pos,lamp_dir,lamp_target in candidates():
    # R4 opening/return angle already verified. Decouple pursuit camera from it.
    # The shadow starts later so the owner creates a real lead, not just apparent camera separation.
    az=30;gap=3.6
    for delay,end_y in ((1.55,-.9),(1.75,-1.4),(1.35,-.4)):
        for pursuit_az in (70,-70,75,-75,60,-60,80,-80):
            for elev in (12,28):
                profile=(.68,"high",elev,pursuit_az)
                try:
                    candidate=build(az,gap,profile,delay,end_y);blocked,back,beam=inspect(candidate)
                except ValueError as e:
                    attempts.append(dict(lane=[x,y],az=az,gap=gap,profile=profile,delay=delay,end_y=end_y,error=str(e)));continue
                attempts.append(dict(lane=[x,y],az=az,gap=gap,profile=profile,delay=delay,end_y=end_y,blocked=len(blocked),back=len(back),beam_miss=len(beam),examples=blocked[:3]))
                if not blocked and not back and not beam:
                    data=candidate;selected_lane=[x,y,z];break
            if data is not None:break
        if data is not None:break
    if data is not None:break
(out/"CAMERA_LIGHT_PATH.json").write_text(json.dumps(dict(attempts=attempts,selected=az if data is not None else None,selected_gap=gap if data is not None else None,selected_profile=profile if data is not None else None,selected_delay=delay if data is not None else None,selected_end_y=end_y if data is not None else None,lamp="bulbs.024",lens="lantern_glass.024",lane=selected_lane,lamp_bottom=bottom,lamp_trials=lamp_trials,selected_lamp=list(lamp_pos) if data is not None else None,beam_scope="geometric cone and line of sight"),indent=2))
require(data is not None,"no nearby native lane with clear author camera and light; stop")
require(len(data["frames"])==N,"duration mismatch")
require(all(a["cam"]!=b["cam"] for a,b in zip(data["frames"],data["frames"][1:])),"static camera")
bake=out/"pilot_bake.json";bake.write_text(json.dumps(data,sort_keys=True))
bsets.SET_LOOK["modern_city_native"]="night"
LAMP={}
def native_build(name,scene,look):
    require(name=="modern_city_native","unexpected set")
    bsets.sky(scene,"night",look)
    s=look["sun"];bsets.sun(s["energy"],s["elev"],s["az"],s["color"],s["angle"],s.get("shadow",True))
    fill=bpy.data.lights.new("RC1_moon_fill","AREA");fill.energy=3600;fill.shape="DISK";fill.size=12;fill.color=(.68,.80,1)
    ob=bpy.data.objects.new("RC1_moon_fill",fill);scene.collection.objects.link(ob);ob.location=(590,-185,17);ob.rotation_euler=(lamp_target-ob.location).to_track_quat("-Z","Y").to_euler()
    d=bpy.data.lights.new("RC1_native_lamp","SPOT");ob=bpy.data.objects.new("RC1_native_lamp",d);scene.collection.objects.link(ob)
    ob.location=lamp_pos;ob.rotation_euler=lamp_dir.to_track_quat("-Z","Y").to_euler();d.color=(1,.82,.52);d.spot_size=math.radians(64);d.spot_blend=.32
    mat=bsets.emit_mat("RC1_lamp_lens_instance","#ffe3ad",3.0)
    for ob in (bulb,glass):
        for slot in ob.material_slots:slot.link="OBJECT";slot.material=mat
    strength=next(n for n in mat.node_tree.nodes if n.type=="EMISSION").inputs["Strength"]
    for i,fr in enumerate(data["frames"],1):
        on=fr["rc1_lamp_on"];d.energy=28000 if on else 0;strength.default_value=3.0 if on else 0.0
        d.keyframe_insert("energy",frame=i);strength.keyframe_insert("default_value",frame=i)
    LAMP.update(data=d,strength=strength)
    return dict(night=True,look=look)
bsets.build=native_build
def bind_shadow(rigs,data):
    rig=rigs["live_shadow"]
    mat=bsets.mat("RC1_shadow_dark_private","#08090e",rough=.95,spec=0)
    node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    require(node.inputs["Emission Strength"].default_value==0,"shadow emission")
    count=0
    for ob in rig["collection"].objects:
        if ob.type=="MESH":
            for slot in ob.material_slots:slot.link="OBJECT";slot.material=mat
            require(len(ob.material_slots)>0,"shadow mesh missing material")
            count+=1
    require(count>0,"missing shadow meshes")
    require(not any(n.type=="TEX_IMAGE" for n in mat.node_tree.nodes),"shadow texture")
    for i,fr in enumerate(data["frames"],1):
        rig["root"].scale=fr["rc1_shadow_scale"];rig["root"].keyframe_insert("scale",frame=i)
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
        fr=data["frames"][f-1]
        require(abs(LAMP["data"].energy-(28000 if fr["rc1_lamp_on"] else 0))<.001,"lamp state mismatch")
        require(abs(LAMP["strength"].default_value-(3 if fr["rc1_lamp_on"] else 0))<.001,"lens state mismatch")
        sh=rigs["live_shadow"]
        require((sh["root"].scale-Vector(fr["rc1_shadow_scale"])).length<.001,"shadow scale mismatch")
        for ob in sh["collection"].objects:
            if ob.type=="MESH":
                require(all(slot.material.name.startswith("RC1_shadow_dark_private") for slot in ob.material_slots),"shadow material drift")
                require(ob.hide_render== (not fr["actors"]["live_shadow"]["vis"]),"shadow visibility mismatch")
        sampled.append(f)
    scene.frame_set(first)
    (out/"RUNTIME_RECEIPT.json").write_text(json.dumps(dict(scope="SCOPED_SHADOW_LIGHT_INTEGRATION",location="native_lamp_bulbs.024",beam_scope="geometry_only",native_objects=len(native),native_sha256=native_hash,bake_sha256=sha(bake),camera_source="AUTHOR_BAKE",actor_source="AUTHOR_BAKE",fps=24,resolution=res,samples=samples,first=first,last=last,sampled=sampled,status="RENDERING"),indent=2))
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
    "# hand props (phone / camera)":"RC1_BIND_SHADOW(rigs,data)\n# hand props (phone / camera)",
    "bpy.ops.wm.read_factory_settings(use_empty=True)":"# retain native scene",
    "for ob in list(bpy.data.objects) + [cam.data]:":"for ob in [o for o in bpy.data.objects if o not in RC1_NATIVE] + [cam.data]:",
    "bpy.ops.render.render(animation=True)":"RC1_ATTEST(scene,cam,rigs,data,SAMPLES,RES)\nbpy.ops.render.render(animation=True)\nRC1_FINISH()"
}.items():
    require(code.count(old)==1,"anchor drift");code=code.replace(old,new,1)
sc=bpy.context.scene;sc.render.fps_base=1;sc.frame_step=1;sc.render.use_persistent_data=False
sys.argv=["blender","--",str(bake),str(out/"frames"),"--res","270x480","--samples","4","--frames",f"{first}-{last}","--quality","preview","--blur","0","--dof","-1"]
exec(compile(code,str(author),"exec"),dict(__file__=str(author),__name__="__main__",RC1_NATIVE=native,RC1_ATTEST=attest,RC1_FINISH=finish,RC1_BIND_SHADOW=bind_shadow))
