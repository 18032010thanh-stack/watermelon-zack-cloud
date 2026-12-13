"""R01: native Blender point-control rig and art/interaction studies.
Not a new episode. Not a recovered original armature. No image textures.
Reuses approved mascot geometry and its native polygon primitives.
"""
import bpy, sys, os, json, math, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
from kay_mascot import render as base
D=json.loads((ROOT/"kay_master/pose_study.json").read_text())
OUT=Path(os.environ.get("KAY_R01_OUT","output/kay_r01")).resolve()
OUT.mkdir(parents=True,exist_ok=True)
MODE=os.environ.get("KAY_R01_MODE","pose")
P=base
Z=0
def disk(name,x,y,r,c,z,n=48):return P.disk(name,x,y,r,c,z,n)
def rect(name,x,y,w,h,c,z):return P.rect(name,x,y,w,h,c,z)
def cap(name,a,b,w,c,z):return P.capsule(name,a,b,w,c,z)
def configure():
    # Original pose05 header is loaded as editable native geometry.
    bpy.ops.wm.open_mainfile(filepath=str(Path(os.environ["KAY_HEADER_BLEND"]).resolve()))
    s=bpy.context.scene
    for o in list(s.objects):
        if o.type!="CAMERA":
            o.location.y+=1715
    s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
    s.render.fps=60;s.render.fps_base=1
    s.render.engine="BLENDER_WORKBENCH"
    s.display.render_aa="8"
    s.camera.data.ortho_scale=1920;s.camera.location=(540,960,500)
    s.camera.data.clip_end=1000
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.view_settings.view_transform="Raw";s.view_settings.look="None"
    s.render.film_transparent=False
    rect("V5_canvas",0,0,1080,1715,"#090A0D",-2)
    return s
def bounds(i):
    B=D["source_bounds"]; h=D["v5_heights"][i]; sc=h/(B[i+1]-B[i])
    x=(1080-round(1080*sc))/2; top=1920-D["v5_y"][i]
    return x,top,h,sc
def px(i,p):
    x,top,h,sc=bounds(i)
    return x+p[0]*sc,top-(p[1]-D["source_bounds"][i])*sc
def rgba(x):return P.rgba(x)
def label(i):
    x,t,h,sc=bounds(i)
    rect("label dark field",x,t-48,1080*sc,48,"#0D0E13",1.7)
    disk("label dot",x+26,t-24,6,D["label_colors"][i],2.0)
    # Existing approved code provides text geometry; font loaded locally.
    P.font=bpy.data.fonts.load("/usr/share/fonts/truetype/lato/Lato-Black.ttf")
    P.label("lane label",D["names"][i],x+44,t-35,31,D["label_colors"][i],2.1)
def rotor(cx,cy,r,z):
    # Independent editable native geometric components. Design based on EP01
    # measured radius, nested rings, metallic edges, and curved blade silhouette.
    disk("rotor outer dark",cx,cy,r,"#11151C",z)
    for k in range(7):
        a=2*math.pi*k/7
        local=[(.47,-.18),(.77,-.25),(1.03,-.03),(.82,.19),(.72,.04),(.49,.15)]
        verts=[(cx+r*(u*math.cos(a)-v*math.sin(a)),cy+r*(u*math.sin(a)+v*math.cos(a))) for u,v in local]
        P.mesh("blade steel",verts,[tuple(range(len(verts)))],"#C1C7D0",z+.1)
        cap("blade edge",verts[1],verts[2],1.1,"#E8E9E8",z+.2)
    for f,c in [(0.58,"#080B10"),(.54,"#5D6673"),(.5,"#262D38"),(.39,"#12171F"),(.34,"#636D7A"),(.28,"#303B49"),(.16,"#ADB4BA")]:
        z+=.11;disk("concentric hub",cx,cy,r*f,c,z)
    for k in range(4):
        a=k*math.pi/2+math.pi/4;disk("hub bolt",cx+math.cos(a)*r*.42,cy+math.sin(a)*r*.42,2.4,"#959EAA",z+.1)
def art(i,shift=0,machine=True):
    x,t,h,sc=bounds(i);w=round(1080*sc);floor=t-h+15
    rect("wall base",x,t-h,w,h,"#141921",0)
    for j in range(9):
        xx=x+j*w/9
        rect("panel",xx+3,floor+56,w/9-6,h-124,"#181D28",.1)
        rect("panel highlight",xx+3,floor+56,w/9-6,1.6,"#2A303A",.2)
        rect("panel dark edge",xx+3,t-69,w/9-6,3,"#10151C",.2)
        rect("beam",xx+3,floor+5,13,h-65,"#0E1218",.3)
        rect("beam edge",xx+16,floor+5,2,h-65,"#2A303B",.31)
    rect("floor",x,t-h,w,16,"#10151C",.6)
    rect("floor upper lip",x,floor,w,2,"#666C73",.7)
    rect("floor lower shadow",x,floor-3,w,2,"#262C36",.71)
    if machine:
        # Fully inside the lane: not a copy of baked geometry. R01 art candidate.
        mx=x+77
        for j in range(18):
            width=160-j*6
            rect("red ambient field",x+7,floor+3,width,h-68,"#%02x%02x%02x"%(28+j*2,27-j//3,34-j//3),.35+j*.001)
        rect("machine frame",mx-56,floor+4,112,h-73,"#232A34",.8)
        for yy in [floor+23,t-72]:
            for xx in [mx-45,mx+45]:
                disk("frame bolt",xx,yy,4,"#89939E",.85);disk("bolt inset",xx,yy,2.2,"#303A48",.86)
        for yy in [floor+70,floor+208]:
            rotor(mx,yy,68,.9)
        for k in range(7):
            P.mesh("hazard stripe",[(mx-48+k*14,floor+4),(mx-40+k*14,floor+4),(mx-34+k*14,floor+14),(mx-42+k*14,floor+14)],[(0,1,2,3)],"#E7B741",1.6)
    label(i)
def empty(name,p,z):
    ob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(ob)
    ob.empty_display_type="PLAIN_AXES";ob.empty_display_size=4;ob.location=(p[0],p[1],z)
    return ob
def add_driver(ob,prop,idx,expr,points):
    fc=ob.driver_add(prop,idx);dr=fc.driver;dr.type="SCRIPTED";dr.expression=expr
    for name,target,channel in points:
        v=dr.variables.new();v.name=name;v.type="TRANSFORMS";tt=v.targets[0];tt.id=target;tt.transform_type=channel;tt.transform_space="WORLD_SPACE"
def drv_pos(ob,pt):
    add_driver(ob,"location",0,"x",[("x",pt,"LOC_X")])
    add_driver(ob,"location",1,"y",[("y",pt,"LOC_Y")])
def segment(name,a,b,w,c,z):
    # Stretchable straight core + independently driven circular endpoints.
    ob=P.mesh(name+" core",[(0,-w/2),(1,-w/2),(1,w/2),(0,w/2)],[(0,1,2,3)],c,z)
    drv_pos(ob,a)
    v=[("ax",a,"LOC_X"),("ay",a,"LOC_Y"),("bx",b,"LOC_X"),("by",b,"LOC_Y")]
    add_driver(ob,"rotation_euler",2,"atan2(by-ay,bx-ax)",v)
    add_driver(ob,"scale",0,"sqrt((bx-ax)**2+(by-ay)**2)",v)
    for j,p in enumerate([a,b]):
        d=disk(name+" cap "+str(j),0,0,w/2,c,z+.001);drv_pos(d,p)
def points(q,i,fill=None):
    result={}
    for k in ["head","shoulder","hip"]:result[k]=px(i,[q["origin"][j]+q[k][j] for j in range(2)])
    for k in ["near_arm","far_arm","near_leg","far_leg"]:
        chain=q[k]
        if chain is None and fill is not None:chain=fill[k]
        if chain is None:continue
        for n,v in enumerate(chain):result[k+str(n)]=px(i,[q["origin"][j]+v[j] for j in range(2)])
    return result
def rig(i,samples):
    color,far=D["colors"][i];sc=bounds(i)[3]
    q=samples[0][1];prefix=D["names"][i]+"_"
    controls={k:empty(prefix+k,pt,2.3) for k,pt in q.items()}
    for k,ob in controls.items():
        for frame,pts in samples:
            if k not in pts:continue
            ob.location.x,ob.location.y=pts[k];ob.keyframe_insert("location",frame=frame)
    def limb(k,c,z):
        if k+"0" not in controls:return
        root="shoulder" if "arm" in k else "hip"
        a,b=controls[k+"0"],controls[k+"1"]
        segment(prefix+k+" upper",controls[root],a,8.5*sc,c,z)
        segment(prefix+k+" lower",a,b,8.5*sc,c,z+.01)
    limb("far_leg",far,2.4);limb("far_arm",far,2.5)
    segment(prefix+" torso",controls["hip"],controls["shoulder"],8.5*sc,color,2.6)
    limb("near_leg",color,2.7);limb("near_arm",color,2.8)
    radius=D["track_summary"]["head_diameter_median"][i]*sc/2
    d=disk(prefix+" head",0,0,radius,color,2.9);drv_pos(d,controls["head"])
    return controls
def risk_render(s,frame,name):
    s.frame_set(frame);bpy.context.view_layer.update();s.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True)
def save(s,name):
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/name),compress=True)
def pose_mode():
    s=configure()
    for i in range(4):art(i)
    keys=D["opening"]
    # Exact annotated timestamps at 60fps. Occluded far-arm keys are omitted;
    # interpolation is an explicitly provisional reconstruction, not evidence.
    samples=[(q["frame"]-47,points(q,0)) for q in keys]
    ctrls=rig(0,samples)
    for i,q in enumerate(D["other_frame60"],1):rig(i,[(1,points(q,i))])
    s.frame_start=1;s.frame_end=43
    # Blender 5 action slots; use default Bezier for this first pose interpolation.
    s["study"]="R01 pose study: Madness animated; other three static observations"
    s["not_verified"]="Not calibrated world motion; not full rig; no missing limb invented"
    risk_render(s,13,"pose_risk_f60.png")
    risk_render(s,37,"pose_risk_f84.png")
    save(s,"pose_controls.blend")
    # Native Blender frames, 30fps preview with source duration preserved.
    s.render.resolution_percentage=50
    for f in range(1,44,2):risk_render(s,f,f"pose_{(f-1)//2:04d}.png")
    return {"mode":"pose","source_frames":[48,90],"render_sample_frames":22,"preview_fps":30,"keyframes":8,"control_count":len(ctrls),"other_lanes":"static frame60 observations","limitations":["Manual visible joints approximate","Occluded arms interpolated or omitted","Camera locked study","Procedural art candidate"]}
def cable_mode():
    # A standalone interaction proof in the Discipline lane. The camera is held
    # fixed and the timing follows selected events from source. No new story.
    s=configure()
    for i in range(4):art(i)
    i=2;x,t,h,sc=bounds(i);floor=t-h+15
    anchor=(x+675,t-65); rotor_contact=(x+122,floor+70)
    rect("cable switch box",anchor[0]-21,anchor[1]-5,42,25,"#414955",1.9)
    rect("switch inset",anchor[0]-8,anchor[1]+5,16,5,"#DCBD56",2)
    # source observed events (screen coords, manually designed interpolation,
    # not reconstructed exact trajectory) on a fixed-camera test stage.
    times=[0,24,48,72,108,162,222,252,282,312,342]
    ev=["approach","grasp","pull","carry","throw","catch","taut","break","fall","down","recover"]
    # scaled local actor body positions, with visibly different acting.
    xy=[(570,150),(612,151),(575,151),(535,151),(485,151),(560,150),(650,152),(660,159),(700,48),(715,38),(715,75)]
    pose=[(-8,0),(-3,0),(-12,0),(-4,0),(20,0),(-12,0),(2,0),(25,0),(62,0),(80,0),(8,0)]
    samples=[]
    endpts=[]
    for j,(f,(a,b)) in enumerate(zip(times,xy)):
        hx=x+a;hy=floor+b
        hip=(hx,hy-58);shoulder=(hx+pose[j][0]*.6,hy+3)
        head=(shoulder[0]+4,shoulder[1]+24)
        if j>=8:
            hip=(hx-55,floor+15);shoulder=(hx-5,floor+15+(20 if j==10 else 0));head=(shoulder[0]+19,shoulder[1]+10)
        hand=(hx+27,hy-5)
        if j in (1,2,3):hand=(hx+23,hy+25)
        if j==4:hand=(hx-45,hy+6)
        knee1=(hip[0]+18,hip[1]-40);ankle1=(hip[0]+22,floor)
        knee2=(hip[0]-20,hip[1]-38);ankle2=(hip[0]-26,floor)
        if j>=8:
            knee1=(hip[0]-33,floor+25);ankle1=(hip[0]-62,floor+5);knee2=(hip[0]-23,floor+6);ankle2=(hip[0]-55,floor+3)
        p={"head":head,"shoulder":shoulder,"hip":hip,"near_arm0":((shoulder[0]+hand[0])/2-13,(shoulder[1]+hand[1])/2-8),"near_arm1":hand,"far_arm0":(shoulder[0]-17,shoulder[1]-22),"far_arm1":(shoulder[0]+1,shoulder[1]-35),"near_leg0":knee1,"near_leg1":ankle1,"far_leg0":knee2,"far_leg1":ankle2}
        samples.append((f+1,p));endpts.append(hand)
    c=rig(i,samples)
    # Native cable curve with keyframed control points. Contact at wrist during
    # grasp/carry is enforced with the endpoint driver. After release, it has a
    # separate endpoint key track and explicit catch/break state.
    cu=bpy.data.curves.new("cable_state_curve","CURVE");cu.dimensions="3D";cu.bevel_depth=2.8;cu.resolution_u=16;cu.bevel_resolution=3
    sp=cu.splines.new("BEZIER");sp.bezier_points.add(3)
    ob=bpy.data.objects.new("Cable_controlled",cu);bpy.context.collection.objects.link(ob);ob.color=rgba("#E89A62")
    for f,j in zip(times,range(len(times))):
        end=(anchor[0],floor+125) if j==0 else endpts[j] if j<=3 else (x+300,floor+90) if j==4 else rotor_contact if j<=6 else (anchor[0]-100,floor+8)
        if j==6: mids=[(anchor[0]*2/3+end[0]/3,anchor[1]*2/3+end[1]/3),(anchor[0]/3+end[0]*2/3,anchor[1]/3+end[1]*2/3)]
        else:mids=[(anchor[0]-8,anchor[1]-85),((anchor[0]+end[0])/2,floor+12 if j<7 else floor+22)]
        for k,p in enumerate([anchor]+mids+[end]):
            bp=sp.bezier_points[k];bp.co=(p[0],p[1],3.3);bp.handle_left_type="AUTO";bp.handle_right_type="AUTO";bp.keyframe_insert(data_path="co",frame=f+1)
        s.timeline_markers.new(ev[j],frame=f+1)
    s.frame_start=1;s.frame_end=343;s["study"]="Discipline cable event-order and contact candidate; not source-exact choreography"
    for f in [25,73,163,223,253,283,343]:risk_render(s,f,f"cable_risk_{f:03d}.png")
    save(s,"cable_controls.blend")
    # 3-second interval from catch through fall sampled at 15fps, not entire episode.
    s.render.resolution_percentage=50
    for n,f in enumerate(range(163,344,4)):risk_render(s,f,f"cable_{n:04d}.png")
    return {"mode":"cable","key_events":ev,"preview_fps":15,"render_sample_frames":46,"limitations":["Fixed camera and approximate designed poses","Hand/cable endpoint equality on grasp/carry keyframes only; interpolation needs QA","Cable tension and break are authored, not a physical solver","Other lanes empty study stage"]}
if __name__=="__main__":
    result=pose_mode() if MODE=="pose" else cable_mode()
    result.update(blender=bpy.app.version_string,engine=bpy.context.scene.render.engine,baseline=D["baseline"],no_ai_images=True,qa_status="candidate_requires_visual_review")
    result["files"]={p.name:{"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(OUT.iterdir()) if p.is_file()}
    (OUT/"receipt.json").write_text(json.dumps(result,indent=2))
    print("R01_RECEIPT",json.dumps({k:v for k,v in result.items() if k!="files"}))
