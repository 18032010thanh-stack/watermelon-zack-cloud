"""SC01–SC03 native office/progression source. Not visually validated yet.
All props are original procedural meshes. Shot time is global frame index.
Use Blender on GitHub, not local rendering.
"""
import os,sys,argparse,json,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from native_scene_core import *
from character_rig import create_stickman, control_at
p=argparse.ArgumentParser()
p.add_argument("--scene",choices=["SC01","SC02","SC03"],required=True)
p.add_argument("--frames",required=True)
p.add_argument("--out",default="office_preview")
p.add_argument("--scale",type=int,default=50)
p.add_argument("--samples",type=int,default=16)
p.add_argument("--no-blend",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
os.makedirs(a.out,exist_ok=True)
S.render.resolution_percentage=a.scale;S.cycles.samples=a.samples
S.render.use_persistent_data=True
S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.035
S.render.fps=30
beige=mat("1980s aged ABS",(.46,.42,.34),0,.54)
screen_dark=mat("CRT dark glass",(.005,.028,.023),.1,.16)
green=mat("CRT green phosphor",(.10,.95,.46),0,.3,2.6)
wood=mat("Dark desk laminate",(.16,.078,.043),.02,.36)
keys=mat("Keyboard warm keycaps",(.70,.66,.54),0,.6)
blue=mat("Blue interface phosphor",(.10,.48,.96),0,.38,2)
sky();city()
cube("Reflective floor",(0,0,-.10),(70,60,.2),floor)
def parent_group(n,origin,objects):
    root=empty(n)
    for o in objects:o.parent=root
    root.location=origin
    return root
def desk(x,y,scale=1):
    objs=[]
    objs.append(cube("Desk worktop",(0,0,.87),(1.85,.94,.075),wood,.025))
    for xx in (-.8,.8):
        for yy in (-.39,.39):
            objs.append(cube("Desk steel leg",(xx,yy,.43),(.08,.08,.86),steel,.01))
    objs.append(cube("Under-desk crossbar",(0,.37,.51),(1.6,.06,.06),steel))
    root=parent_group("Desk",(x,y,0),objs);root.scale=(scale,)*3
    return root
def computer(x,y,kind="blastar"):
    objs=[]
    objs += [cube("CRT plinth",(0,.15,.97),(.55,.47,.075),beige,.028),
             cube("CRT molded rear case",(0,.24,1.31),(.85,.69,.61),beige,.07),
             cube("CRT front surround",(0,-.12,1.31),(.88,.10,.64),beige,.055),
             cube("CRT inset glass",(0,-.179,1.34),(.70,.022,.48),screen_dark,.04)]
    for i in range(6):
        objs.append(cube("CRT vent",(.26+i*.075-.18,.26,1.62),(.025,.27,.008),black))
    objs += [cube("CRT power indicator",(.35,-.181,1.055),(.035,.018,.018),green),
             cube("Keyboard base",(0,-.39,.943),(.78,.29,.055),beige,.015)]
    for row in range(4):
        for col in range(13):
            objs.append(cube("Keyboard keycap",(-.35+col*.057,-.48+row*.059,.978),(.047,.044,.021),keys,.006))
    objs.append(cube("Space bar",(0,-.56,.978),(.32,.045,.021),keys,.004))
    if kind=="blastar":
        objs.append(worldtext("CRT title","BLASTAR",(0,-.197,1.51),.062,green))
        # Pixel-style spaceship made of original emissive geometry, not a source screenshot.
        for xx,zz,w,h in [(0,1.31,.045,.10),(-.07,1.27,.045,.055),(.07,1.27,.045,.055),(0,1.22,.03,.035)]:
            objs.append(cube("Pixel ship",(xx,-.197,zz),(w,.013,h),green))
        for i in range(12):
            xx=random.uniform(-.29,.29);zz=random.uniform(1.15,1.47)
            objs.append(cube("Star pixel",(xx,-.197,zz),(.012,.01,.012),green))
        objs.append(worldtext("CRT score","SCORE 0500",(0,-.197,1.14),.040,green))
    else:
        for i in range(5):
            width=random.uniform(.22,.54)
            objs.append(cube("Code line",(-.29+width/2,-.197,1.49-i*.067),(width,.012,.014),blue if kind=="payment" else green))
    return parent_group("Editable CRT station",(x,y,0),objs)
def chair(x,y):
    objs=[cube("Chair cushion",(0,0,.50),(.51,.48,.09),black,.045),
          cube("Chair back",(0,-.23,.73),(.46,.07,.38),black,.035)]
    for xx in (-.2,.2):
        for yy in (-.17,.17):objs.append(rod("Chair leg",(xx,yy,.02),(xx,yy,.48),.022,steel))
    return parent_group("Task chair",(x,y,0),objs)
def seated(name,x,y,size=1):
    rig=create_stickman(name,(x,y,0),size,white)
    rig.rotation_euler.z=pi
    # Seated body lowered while feet stay fixed using IK.
    rig.pose.bones["pelvis"].location.y=-.23
    for side,sg in (("L",-1),("R",1)):
        control_at(rig,"foot_ik."+side,(sg*.18,-.17,.085))
        control_at(rig,"hand_ik."+side,(sg*.19,-.40,.98))
    return rig
def lamp(x,y):
    rod("Desk lamp stem",(x,y,.90),(x,y,1.46),.022,steel)
    cube("Desk lamp shade",(x,y-.12,1.47),(.25,.30,.10),amber,.025)
    area("Warm desk lamp",(x,y-.12,1.40),(x,y-.4,.9),32,(1,.66,.36),.3)
def caption(body,subtext):
    camdata=bpy.data.cameras.new("Scene camera")
    cam=bpy.data.objects.new("Scene camera",camdata);S.collection.objects.link(cam);S.camera=cam
    camdata.type="ORTHO"
    for n,text,z,size in [("Year",body,1,.22),("Milestone",subtext,2,.14)]:
        o=worldtext(n,text,(0,0,0),size);o.parent=cam;o.rotation_euler=(0,0,0)
        o.location=(0,2.03-(z-1)*.29,-8)
    return cam
rigs=[];stations=[]
if a.scene=="SC01":
    desk(0,0);stations.append(computer(0,0));chair(0,-.87)
    # Character is younger; proportional stature is achieved via scale.
    rigs.append(seated("Elon_age_12",0,-.80,.91))
    lamp(.78,.27)
    # Quiet, layered space around workstation with deep city backdrop.
    for x in (-2.3,2.3):
        cube("Office side column",(x,1.5,1.9),(.13,.16,3.8),steel)
    area("Cool CRT fill",(0,-.17,1.35),(0,-.9,1.13),38,(.18,.8,.42),.65)
    cam=caption("1983  /  AGE 12","BLASTAR  •  $500")
    start,end=0,221
elif a.scene=="SC02":
    for j,(x,y) in enumerate([(-1.65,.2),(1.65,.2),(-1.65,2),(1.65,2),(0,3.8)]):
        desk(x,y);stations.append(computer(x,y,"code"));chair(x,y-.87)
        rigs.append(seated("Elon" if j==0 else "Zip2_colleague_%02d"%j,x,y-.8,1))
        if j<3:lamp(x+.75,y+.27)
    cube("Whiteboard backing",(0,4.85,2.2),(3.4,.09,1.65),steel,.03)
    for j in range(3):
        worldtext("Whiteboard heading","ZIP2  /  CITY GUIDE" if j==0 else "MAPS   •   DIRECTORY",(0,4.79,2.65-j*.32),.16,blue)
    cam=caption("1995  /  ZIP2","BUILDING THE INTERNET")
    start,end=222,442
else:
    desk(-2.0,.0);computer(-2.0,.0,"payment");chair(-2.0,-.87)
    rigs.append(seated("Elon_Xcom",-2.0,-.8))
    for j in range(5):
        x=-1.0+j*.85
        cube("Data server cabinet",(x,2.5,1.25),(.68,.75,2.5),black,.03)
        for k in range(10):
            z=.22+k*.22
            cube("Server rack module",(x,2.10,z),(.58,.07,.13),steel,.01)
            cube("Server LED",(x+.19,2.054,z),(.045,.012,.027),blue)
    # Actual emissive tubes, animated pulses between systems.
    paths=[]
    for j in range(5):
        startpos=(-2,-.05,1.15);endpos=(-1+j*.85,2.02,1.38)
        paths.append((Vector(startpos),Vector(endpos),sphere("Payment packet "+str(j),startpos,.045,blue)))
        rod("Data link",startpos,endpos,.009,blue)
    cam=caption("1999–2002  /  X.COM → PAYPAL","$1.5 BILLION ACQUISITION")
    start,end=443,553
area("Office cool key",(-5,-4,6),(0,0,1),900,(.53,.67,1),6)
area("Office rim",(4,4,7),(0,1,1),950,(.64,.73,1),5)
def state(frame):
    S.frame_set(frame)
    t=(frame-start)/max(1,end-start)
    for j,rig in enumerate(rigs):
        for side,sg in (("L",-1),("R",1)):
            control_at(rig,"hand_ik."+side,(sg*.19,-.40+.025*sin(frame*.73+j+sg),.98+.018*sin(frame*.91+j*1.1+sg)))
    if a.scene=="SC01":
        cam.location=(5.0-1.2*t,-8.3+1.2*t,3.4-.45*t)
        target=(0,0,1.0)
        cam.data.ortho_scale=5.1-1.0*t
    elif a.scene=="SC02":
        # Pull back from the first workstation to reveal the larger office.
        e=t*t*(3-2*t)
        cam.location=(2.9-3.8*e,-8.6-2.0*e,3.9+2.0*e)
        target=(-1.45+1.45*e,.25+1.65*e,1.05)
        cam.data.ortho_scale=5.7+4.8*e
    else:
        cam.location=(3.8-2.0*t,-10.8,4.9)
        target=(-.55,1.1,1.2)
        cam.data.ortho_scale=9.5
        for j,(aa,bb,o) in enumerate(paths):
            q=(frame*.055+j*.19)%1;o.location=aa.lerp(bb,q)
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    for o in cam.children:
        if o.type=="FONT":
            o.location.y=cam.data.ortho_scale*.37-(.28 if o.name.startswith("Milestone") else 0)
            o.data.size=cam.data.ortho_scale*min(.040 if o.name.startswith("Year") else .025, .84*(9/16)/max(1,len(o.data.body)*.60))
    bpy.context.view_layer.update()
S.frame_start=start;S.frame_end=end
for f in ([] if a.no_blend else sorted(set(range(start,end+1,3))|{end})):
    state(f)
    for rig in rigs:
        for name in ("hand_ik.L","hand_ik.R"):
            rig.pose.bones[name].keyframe_insert("location",frame=f)
    cam.keyframe_insert("location",frame=f);cam.keyframe_insert("rotation_euler",frame=f)
    cam.data.keyframe_insert("ortho_scale",frame=f)
state(start)
if not a.no_blend:bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.out,a.scene+"_native.blend")))
out=[]
for f in map(int,a.frames.split(",")):
    assert start<=f<=end
    state(f)
    path=os.path.abspath(os.path.join(a.out,a.scene+"_%04d.png"%f))
    import time
    S.render.filepath=path;tick=time.monotonic();bpy.ops.render.render(write_still=True)
    out.append({"frame":f,"file":os.path.basename(path),"bytes":os.path.getsize(path),"render_seconds":round(time.monotonic()-tick,3)})
with open(os.path.join(a.out,"receipt.json"),"w") as fp:json.dump({"status":"UNVALIDATED_NATIVE_SCENE","scene":a.scene,"frames":out},fp,indent=2)
