"""Native geometry and motion for SC04, SC05, SC07, SC08, SC09, SC10.
Production candidate, not approved visuals. Frame ranges are half-open in spec.
No footage reprojection or generated images; all props here are editable mesh.
"""
import os,sys,argparse,json,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from native_scene_core import *
from character_rig import create_stickman,control_at
from mathutils import Quaternion
p=argparse.ArgumentParser()
p.add_argument("--scene",choices=["SC04","SC05","SC07","SC08","SC09","SC10"],required=True)
p.add_argument("--frames",required=True)
p.add_argument("--out",default="industry_preview")
p.add_argument("--scale",type=int,default=50)
p.add_argument("--samples",type=int,default=16)
p.add_argument("--no-blend",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
os.makedirs(a.out,exist_ok=True)
S.render.resolution_percentage=a.scale;S.cycles.samples=a.samples
S.render.use_persistent_data=True
S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.035
S.render.fps=30
def clamp(x):return min(1,max(0,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def group(name,objects,loc=(0,0,0)):
    e=empty(name)
    for o in objects:o.parent=e
    e.location=loc;return e
def visible(obj,on):
    obj.hide_render=not on
    for o in obj.children_recursive:o.hide_render=not on
def camera():
    d=bpy.data.cameras.new("Cinema camera")
    c=bpy.data.objects.new("Cinema camera",d);S.collection.objects.link(c);S.camera=c;d.type="ORTHO"
    return c
cam=camera()
def look(loc,target,scale):
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=scale
cap=worldtext("Year caption","",(0,0,0),.38);cap.parent=cam;cap.location=(0,7,-7);cap.rotation_euler=(0,0,0)
sub=worldtext("Milestone caption","",(0,0,0),.22);sub.parent=cam;sub.location=(0,6.4,-7);sub.rotation_euler=(0,0,0)
def titles(top,bottom):
    cap.data.body=top;sub.data.body=bottom
    cap.data.size=cam.data.ortho_scale*min(.029,.84*(9/16)/max(1,len(top)*.60));sub.data.size=cam.data.ortho_scale*min(.0165,.84*(9/16)/max(1,len(bottom)*.60))
    cap.location.y=cam.data.ortho_scale*.37;sub.location.y=cam.data.ortho_scale*.33
def base_world():
    sky();city();cube("Wet dark industrial apron",(0,0,-.12),(220,220,.24),floor)
    area("Cool area key",(-7,-6,13),(0,0,4),1050,(.48,.62,1),9)
    area("Neutral blue rim",(4,7,14),(0,0,5),1300,(.72,.81,1),8)
    sd=bpy.data.lights.new("Directional moon fill","SUN");sd.energy=.6;sd.color=(.72,.82,1);sd.angle=.15
    so=bpy.data.objects.new("Directional moon fill",sd);S.collection.objects.link(so);so.rotation_euler=Vector((.35,.65,-1)).to_track_quat("-Z","Y").to_euler()
    for x in (-7,7):
        rod("Floodlight mast",(x,3,0),(x,3,6),.045,steel)
        cube("Floodlight bank",(x,2.94,5.9),(.8,.26,.24),lit,.04)
        area("Floodlight",(x,2.8,5.8),(0,0,.8),220,(.55,.7,1),3)
def pad(x=0,y=0,width=5):
    cube("Concrete pad",(x,y,.13),(width,4,.26),steel,.035)
    for i in range(int(width/.34)):
        cube("Safety stripe",(x-width/2+.18+i*.34,y-1.88,.272),(.16,.18,.025),amber)
    for dx in (-width*.38,width*.38):
        cube("Ground equipment",(x+dx,y+1.2,.40),(.66,.62,.78),steel,.03)
def white_rocket(n,height=10,r=.45,nose=True,metallic=False,booster=False):
    material=shell if not metallic else mat("Brushed ship steel",(.65,.70,.76),.78,.29)
    root=empty(n)
    def add(o):o.parent=root;return o
    if nose:
        add(lathe(n+" main hull",[(0,r*.86),(.2,r),(height*.80,r),(height*.82,r)],material))
        add(lathe(n+" fairing",[(height*.82,r),(height*.89,r*.91),(height*.95,r*.53),(height*.99,r*.15),(height,0)],material))
    else:
        add(lathe(n+" booster hull",[(0,r*.86),(.18,r),(height*.99,r),(height,r*.94)],material))
    for z in (height*.08,height*.32,height*.68,height*.81):
        add(cyl("Seam ring",(0,0,z),r*1.003,.045,steel))
    add(cyl("Dark base band",(0,0,height*.035),r*1.006,height*.055,black))
    if booster:
        add(cyl("Black interstage",(0,0,height*.92),r*1.008,height*.12,black))
    # Markings deliberately typographic, not endorsement logos.
    mark=worldtext("Vehicle marking",n.upper(),(0,-r*1.015,height*.55),r*.32,black)
    add(mark)
    engine=add(lathe("Stylized exhaust nozzle",[(-r*.55,r*.49),(-r*.3,r*.39),(0,r*.23),(.10,r*.20)],steel))
    return root
def engine(root,length=3.2,r=.27):
    parts=[]
    for material,lr,rr in [(flame,1,.98),(inner,.63,.52)]:
        o=lathe("Exhaust VFX",[(-length*lr,0),(-length*.79*lr,r*.35*rr),(-length*.43*lr,r*.87*rr),(-.30,r*rr)],material)
        o.parent=root;parts.append(o)
    light=point("Engine warm light",(0,0,0),0,(1,.33,.09),1.2)
    return parts,light
def thrust(root,pair,on,strength=1):
    parts,light=pair
    for o in parts:o.hide_render=not on;o.scale=(strength,strength,max(.3,strength))
    light.location=root.location+Vector((0,0,-.2));light.data.energy=3000*strength if on else 0
def volume_mat():
    m=bpy.data.materials.new("Procedural exhaust vapor");m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    coord=t.nodes.new("ShaderNodeTexCoord")
    dist=t.nodes.new("ShaderNodeVectorMath");dist.operation="DISTANCE";dist.inputs[1].default_value=(.5,.5,.5);t.links.new(coord.outputs["Generated"],dist.inputs[0])
    rem=t.nodes.new("ShaderNodeMapRange");rem.inputs["From Min"].default_value=.14;rem.inputs["From Max"].default_value=.5;rem.inputs["To Min"].default_value=1.8;rem.inputs["To Max"].default_value=0;t.links.new(dist.outputs["Value"],rem.inputs[0])
    no=t.nodes.new("ShaderNodeTexNoise");no.inputs["Scale"].default_value=5;no.inputs["Detail"].default_value=3;t.links.new(coord.outputs["Generated"],no.inputs["Vector"])
    mul=t.nodes.new("ShaderNodeMath");mul.operation="MULTIPLY";t.links.new(rem.outputs[0],mul.inputs[0]);t.links.new(no.outputs["Fac"],mul.inputs[1])
    pv=t.nodes.new("ShaderNodeVolumePrincipled");pv.inputs["Color"].default_value=(.52,.56,.63,1);t.links.new(mul.outputs[0],pv.inputs["Density"])
    output=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(pv.outputs[0],output.inputs["Volume"])
    return m
def smoke_pool(n=32):
    m=volume_mat()
    return [sphere("Vapor %02d"%i,(0,0,-50),1,m,segments=16) for i in range(n)]
def ground_smoke(pool,t,xs):
    for i,o in enumerate(pool):
        age=t-(i//max(1,len(xs)))*.07
        o.hide_render=age<=0
        if age<=0:continue
        x=xs[i%len(xs)]
        drift=.25+min(3.1,age*.9)
        o.location=(x+cos(i*2.399)*drift,sin(i*2.399)*drift*.6,.30+.12*min(4,age))
        r=.32+.16*min(3.4,age)
        o.scale=(r*1.7,r,r*.66)
def deployable_legs(root,radius=.6):
    result=[]
    for i in range(4):
        ang=i*pi/2+pi/4
        pivot=empty("Leg hinge",(0,0,0));pivot.parent=root
        pivot.location=(cos(ang)*radius,sin(ang)*radius,1.0);pivot.rotation_euler.z=ang
        o=rod("Landing strut",(0,0,0),(0,0,-1.46),.065,black);o.parent=pivot
        foot=cube("Landing foot",(0,0,-1.46),(.32,.22,.09),black,.03);foot.parent=pivot
        result.append(pivot)
    return result
def leg_pose(legs,amount):
    for leg in legs:
        leg.rotation_euler.y=-pi+.035+(pi-.035-.54)*smooth(amount)
        for foot in leg.children:
            if foot.name.startswith("Landing foot"):foot.rotation_euler.y=-leg.rotation_euler.y
def fins(root,r,h):
    for i in range(4):
        ang=i*pi/2
        o=cube("Grid fin",(0,0,0),(.45,.065,.48),black,.018);o.parent=root
        o.location=(cos(ang)*(r+.10),sin(ang)*(r+.10),h*.86);o.rotation_euler.z=ang
def starship():
    h=15;r=1.16
    root=white_rocket("Starship",h,r,True,True)
    for z in (.5,6.5):
        for sign in (-1,1):
            o=cube("Stylized ship flap",(0,0,0),(.65,.10,1.6 if z<1 else .9),steel,.07);o.parent=root
            o.location=(sign*(r+.15),0,z+.55);o.rotation_euler.y=sign*.30
    return root
def sports_car(x,y):
    # Editable silhouette of an early compact electric roadster, not an exact OEM CAD model.
    redpaint=mat("Deep roadster red",(.42,.017,.025),.38,.24)
    glass=mat("Dark tinted automotive glass",(.025,.044,.063),.58,.13)
    tire=mat("Rubber tire",(.014,.015,.019),0,.73)
    rims=mat("Brushed rim",(.48,.50,.54),.7,.3)
    vs=[];fs=[]
    # Long axis X; eight gently rounded cross sections define wheel arches and low body.
    sections=[(-1.85,.34,.45),(-1.66,.72,.55),(-1.18,.81,.70),(-.60,.84,.68),(.20,.84,.65),(.90,.80,.63),(1.50,.69,.53),(1.82,.40,.40)]
    for xx,w,h in sections:
        vs.extend([(xx,-w,.24),(xx,-w,.42),(xx,-w*.86,h),(xx,0,h+.06),(xx,w*.86,h),(xx,w,.42),(xx,w,.24),(xx,0,.18)])
    for i in range(len(sections)-1):
        for j in range(8):fs.append((i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j))
    fs.extend([tuple(reversed(range(8))),tuple(range((len(sections)-1)*8,len(sections)*8))])
    me=bpy.data.meshes.new("Roadster loft");me.from_pydata(vs,[],fs);me.update()
    body=bpy.data.objects.new("Roadster body",me);S.collection.objects.link(body);attach(body,redpaint)
    bevel=body.modifiers.new("Rounded shell seams","BEVEL");bevel.width=.10;bevel.segments=4
    subd=body.modifiers.new("Continuous body","SUBSURF");subd.levels=2
    objs=[body]
    for xx in (-1.15,1.13):
        for sign in (-1,1):
            o=cyl("Tire",(xx,sign*.77,.36),.35,.22,tire,48);o.rotation_euler.x=pi/2;objs.append(o)
            o=cyl("Rim",(xx,sign*.895,.36),.24,.045,rims,32);o.rotation_euler.x=pi/2;objs.append(o)
    objs.append(cube("Dark passenger cockpit",(-.15,0,.72),(1.12,1.14,.16),black,.08))
    o=cube("Windshield",(-.66,0,.99),(.08,1.12,.48),glass,.035);o.rotation_euler.y=-.43;objs.append(o)
    for sign in (-1,1):
        objs.append(cube("Front headlamp",(-1.72,sign*.48,.51),(.16,.27,.09),textmat,.035))
        objs.append(cube("Rear tail lamp",(1.70,sign*.48,.46),(.09,.23,.10),red,.02))
    return group("Early electric roadster silhouette",objs,(x,y,.04))
def actor_arm_bind(root, side):
    # Bind the two editable cylindrical limbs and their joint spheres once.
    indices=(5,6) if side=="L" else (7,8)
    limbs=[next(o for o in root.children if (" limb %02d"%i) in o.name) for i in indices]
    spheres=[o for o in root.children if " joint" in o.name]
    joints=[]
    for o in limbs:
        zs=[v.co.z for v in o.data.vertices];length=max(zs)-min(zs)
        direction=o.rotation_quaternion @ Vector((0,0,1))
        end=o.location+direction*length*.5
        j=min(spheres,key=lambda q:(q.location-end).length)
        joints.append((o,j,length))
    return joints
def actor_arm_pose(binding,points):
    for (o,j,rest),aa,bb in zip(binding,points,points[1:]):
        aa,bb=Vector(aa),Vector(bb);direction=bb-aa
        o.location=(aa+bb)*.5;o.rotation_quaternion=direction.to_track_quat("Z","Y");o.scale.z=direction.length/rest
        j.location=bb
def actor_point(bind_left,bind_right,amount):
    q=smooth(amount)
    # Interpolate across shoulder-elbow-wrist poses; feet stay planted.
    shoulder=Vector((0,0,1.24))
    le=Vector((-.27,0,1.27)).lerp(Vector((-.19,0,1.05)),q)
    lw=Vector((-.48,-.02,1.32)).lerp(Vector((-.25,-.04,.83)),q)
    re=Vector((.19,0,1.05)).lerp(Vector((.27,0,1.23)),q)
    rw=Vector((.25,-.04,.83)).lerp(Vector((.48,-.03,1.28)),q)
    actor_arm_pose(bind_left,[shoulder,le,lw]);actor_arm_pose(bind_right,[shoulder,re,rw])
if a.scene!="SC10":base_world()
if a.scene=="SC04":
    start,end=554,664
    pad(-3,0,4);tower(-5,.7,9)
    rocket=white_rocket("Falcon 1",7.6,.43);rocket.location=(-3,0,.53)
    car=sports_car(3,-.4);car.rotation_euler.z=.12
    car_wheels=[(o,o.rotation_euler.to_quaternion()) for o in car.children if o.name.startswith(("Tire","Rim"))]
    # Industrial factory bays are real geometry; no pasted photograph.
    for x in (-7,7):
        cube("Factory dark wall",(x,4,1.85),(5.5,.28,3.7),dark,.04)
        for k in range(5):cube("Factory ribs",(x-2.4+k*1.2,3.82,1.85),(.12,.15,3.7),steel)
    elon04=human("Elon",(.1,-1.8,.03));engineer04=human("Engineer",(4.8,-1.2,.03),"work",.92)
    elon_arms=(actor_arm_bind(elon04,"L"),actor_arm_bind(elon04,"R"))
    engineer_arms=(actor_arm_bind(engineer04,"L"),actor_arm_bind(engineer04,"R"))
elif a.scene=="SC05":
    start,end=665,881;pad();tower(-3,.7,9)
    rocket=white_rocket("Falcon 1",7.6,.43);fx=engine(rocket);pool=smoke_pool(36)
    human("Elon",(3,-1.5,.03));human("Engineer",(4.4,-1,.03),"work",.94)
elif a.scene=="SC07":
    start,end=1108,1328;pad(width=8)
    for x in (-5,5):cube("Landing pad edge lamps",(x,0,.16),(.25,4,.15),lit)
    rocket=white_rocket("Falcon 9",11,.55,False,False,True);fx=engine(rocket,3.5,.32);legs=deployable_legs(rocket,.55);fins(rocket,.55,11);pool=smoke_pool(32)
    human("Observer",(5.3,-1.8,.04))
elif a.scene=="SC08":
    start,end=1329,1550
    pad(width=8);tower(-5,.75,14)
    central=white_rocket("Heavy core",13,.58)
    side=[white_rocket("Side booster",11.1,.55,False,False,True) for i in range(2)]
    for booster_side in side:
        capcone=lathe("Side booster aerodynamic nose",[(11.1,.55),(11.55,.49),(12.0,.27),(12.35,.0)],shell);capcone.parent=booster_side
    rocketlist=[central]+side
    effects=[engine(o,3.7,.34) for o in rocketlist]
    landinglegs=[deployable_legs(o,.55) for o in side]
    for o in side:fins(o,.55,11.1)
    pool=smoke_pool(44)
elif a.scene=="SC09":
    start,end=1551,1661
    pad(width=9);tower(-4.6,1,23)
    ship=starship()
    booster=white_rocket("Super Heavy",12,1.18,False,True)
    booster.location=(.7,0,.44);ship.location=(.7,0,12.44)
    fx=engine(booster,5.0,.8);pool=smoke_pool(38)
    human("Elon", (4,-1.8,.04));human("Engineer",(5.2,-1.15,.04),"work",.94)
else:
    start,end=1662,1799
    world=bpy.data.worlds.new("Deep space");world.use_nodes=True;S.world=world
    world.node_tree.nodes.get("Background").inputs[0].default_value=(.001,.002,.008,1)
    world.node_tree.nodes.get("Background").inputs[1].default_value=.15
    # Physically shaded stylized Mars, no sourced map or generated image.
    planet=mat("Procedural Mars regolith",(.48,.16,.055),0,.81)
    nt=planet.node_tree;n=nt.nodes;links=nt.links;sh=n.get("Principled BSDF")
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=5.5;tex.inputs["Detail"].default_value=8;tex.inputs["Roughness"].default_value=.73
    ramp=n.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=(.07,.018,.012,1);ramp.color_ramp.elements[1].color=(.73,.32,.13,1);ramp.color_ramp.elements.new(.50).color=(.37,.115,.049,1)
    links.new(tex.outputs["Fac"],ramp.inputs[0]);links.new(ramp.outputs[0],sh.inputs["Base Color"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.29;bump.inputs["Distance"].default_value=.09;links.new(tex.outputs["Fac"],bump.inputs["Height"]);links.new(bump.outputs[0],sh.inputs["Normal"])
    mars=sphere("Mars",(2,8,-1),6.6,planet,segments=128)
    ship=starship();ship.scale=(.16,)*3;ship.rotation_euler.y=.85
    star=mat("Distant starlight",(.72,.83,1),0,.4,2.8)
    for i in range(200):
        sphere("Distant star",(random.uniform(-40,40),random.uniform(22,38),random.uniform(-30,30)),random.uniform(.008,.033),star,segments=8)
    area("Sun across Mars",(-10,-12,14),(2,8,-1),2700,(1,.82,.67),8)
    area("Blue ship rim",(8,-6,12),(0,0,0),400,(.36,.56,1),6)
def state(frame):
    S.frame_set(frame);t=(frame-start)/30;u=clamp((frame-start)/max(1,end-start))
    if a.scene=="SC04":
        arrival=smooth((u-.26)/.52);distance=3.4*arrival
        car.location=(6.4-distance,-.4,.04)
        for wheel,base in car_wheels:
            wheel.rotation_mode="QUATERNION";wheel.rotation_quaternion=base @ Quaternion((0,0,1),distance/.35)
        actor_point(*elon_arms,(u-.38)/.22)
        actor_point(*engineer_arms,1-(u-.22)/.50)
        look((.5-1.2*u,-37,8.9),(-.55+1.0*smooth(u),0,4.8),20.8+.6*smooth(u))
        titles("2002  /  SPACEX" if u<.50 else "2004  /  TESLA","A NEW VISION")
    elif a.scene=="SC05":
        attempt=min(3,int(u*4));q=(u*4)%1
        if attempt<3:
            rise=(1.4,6.0,4.7)[attempt]*smooth(q/.72)
            rocket.location=((0,.55,-.65)[attempt]*smooth(q),0,.5+rise)
            rocket.rotation_euler.y=(.08,.27,-.34)[attempt]*smooth(q)
            visible(rocket,q<.86)
            thrust(rocket,fx,q<.63,.9)
            ground_smoke(pool,q*1.65,[0])
            titles(("2006","2007","2008")[attempt]+"  /  FLIGHT "+str(attempt+1),"FAILED" if q>.60 else "ANOTHER ATTEMPT")
        else:
            visible(rocket,True);rocket.location=(0,0,.50);rocket.rotation_euler.y=0;thrust(rocket,fx,False);ground_smoke(pool,-1,[0])
            titles("2008  /  FLIGHT 04","TRY AGAIN")
        look((.2,-34,9.0),(0,0,6+max(0,rocket.location.z-.8)*.3),19)
    elif a.scene=="SC07":
        altitude=15*(1-smooth(u/.88))+.562
        rocket.location=(0,0,altitude)
        leg_pose(legs,(u-.38)/.30);thrust(rocket,fx,u<.88,max(.45,1-.4*u))
        ground_smoke(pool,max(0,(u-.42)*5),[0])
        follow=max(0,altitude-1)*.7
        look((.1,-35,9+follow),(0,0,5.3+follow),21.5)
        titles("2015  /  FALCON 9","FIRST LANDING" if u>.86 else "RETURN TO EARTH")
    elif a.scene=="SC08":
        if u<.50:
            q=u*2;height=.5+15*q*q
            for o,x,effect in zip(rocketlist,(0,-1.25,1.25),effects):
                visible(o,True);o.location=(x,0,height);thrust(o,effect,q>.06,1)
            for ll in landinglegs:leg_pose(ll,0)
            ground_smoke(pool,q*3,[0,-1.25,1.25])
            look((.2,-40,12+height*.60),(0,0,7+height*.60),25)
            titles("2018  /  FALCON HEAVY","THREE CORES. ONE LIFTOFF.")
        else:
            q=(u-.5)*2
            visible(central,False);thrust(central,effects[0],False)
            for i,o in enumerate(side):
                visible(o,True);o.location=((-3.1,3.1)[i],0,12*(1-smooth(q/.9))+.562)
                leg_pose(landinglegs[i],(q-.25)/.4);thrust(o,effects[i+1],q<.9,.72)
            ground_smoke(pool,max(0,(q-.35)*4),[-3.1,3.1])
            follow=max(0,side[0].location.z-.52)*.5
            look((.1,-40,10+follow),(0,0,6+follow),23)
            titles("2018  /  TWIN BOOSTERS","BACK TO EARTH")
    elif a.scene=="SC09":
        lift=1.3*smooth((u-.78)/.22)
        booster.location.z=.44+lift;ship.location.z=12.44+lift
        look((2.3-2*u,-46,13+7*smooth(u)),(.7,0,13.1+6.7*smooth(u)),36-6*smooth(u))
        thrust(booster,fx,u>.62,.90);ground_smoke(pool,max(0,(u-.62)*4),[.7])
        titles("STARSHIP","DESIGNED FOR THE NEXT FRONTIER")
    else:
        mars.rotation_euler.z=.17*u
        ship.location=(-4.4+4.1*u,-4,1.4+.65*u)
        look((-1.4,-22,2.2),(1,4,.1),18-2*smooth(u))
        titles("MARS","THE NEXT FRONTIER  /  FUTURE VISION")
    bpy.context.view_layer.update()
S.frame_start=start;S.frame_end=end
# Bake deterministic transforms into editable native objects for preview and continuation.
animated=[o for o in S.objects if o.type in {"EMPTY","CAMERA","LIGHT"} or o.name.startswith(("Vapor","Exhaust VFX"))]
for frame in ([] if a.no_blend else sorted(set(range(start,end+1,3))|{end})):
    state(frame)
    for o in animated:
        o.keyframe_insert("location",frame=frame);o.keyframe_insert("rotation_euler",frame=frame);o.keyframe_insert("scale",frame=frame);o.keyframe_insert("hide_render",frame=frame)
        if o.type=="LIGHT":o.data.keyframe_insert("energy",frame=frame)
    cam.data.keyframe_insert("ortho_scale",frame=frame)
state(start)
if not a.no_blend:bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.out,a.scene+"_native.blend")))
out=[]
for frame in map(int,a.frames.split(",")):
    assert start<=frame<=end
    state(frame)
    path=os.path.abspath(os.path.join(a.out,a.scene+"_%04d.png"%frame));S.render.filepath=path
    import time
    tick=time.monotonic();bpy.ops.render.render(write_still=True)
    out.append({"frame":frame,"file":os.path.basename(path),"bytes":os.path.getsize(path),"render_seconds":round(time.monotonic()-tick,3)})
with open(os.path.join(a.out,"receipt.json"),"w") as f:json.dump({"status":"UNVALIDATED_NATIVE_SCENE","scene":a.scene,"frames":out},f,indent=2)
