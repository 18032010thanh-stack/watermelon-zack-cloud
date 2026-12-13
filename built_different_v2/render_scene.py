"""Render any of fourteen approved BUILT DIFFERENT scenes on GitHub.
Deterministic per-frame animation; native Blender geometry only.
Every output is a production candidate until visual, motion and final QA.
"""
import os,sys,argparse,json,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from models import *
p=argparse.ArgumentParser()
p.add_argument("--scene",required=True)
p.add_argument("--frames",required=True)
p.add_argument("--out",default="preview")
p.add_argument("--scale",type=int,default=50)
p.add_argument("--samples",type=int,default=16)
p.add_argument("--no-blend",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
spec=json.load(open(os.path.join(os.path.dirname(__file__),"production_spec.json")))
entry=next(x for x in spec["scenes"] if x[0]==a.scene)
start,end=entry[1],entry[2]
os.makedirs(a.out,exist_ok=True)
S.render.resolution_percentage=a.scale;S.cycles.samples=a.samples
S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.035
S.render.use_persistent_data=True
S.frame_start=start;S.frame_end=end-1;S.render.fps=30
scene=a.scene
industrial_stage()
camd=bpy.data.cameras.new("Cinematic portrait lens")
cam=bpy.data.objects.new("Cinematic portrait lens",camd);S.collection.objects.link(cam);S.camera=cam
camd.type="PERSP";camd.sensor_fit="VERTICAL";camd.sensor_height=36;camd.clip_start=.05;camd.clip_end=500
cap=worldtext("Title","",(0,0,0),.3);cap.parent=cam;cap.rotation_euler=(0,0,0)
sub=worldtext("Milestone","",(0,0,0),.2);sub.parent=cam;sub.rotation_euler=(0,0,0)
def view(loc,target,lens=38):
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    camd.lens=lens
def caption(top,bottom=""):
    # Camera-space typography uses vertical sensor, preserving 9:16 safe margins.
    plane=4.0;height=plane*camd.sensor_height/camd.lens;width=height*9/16
    for o,s,k,y in [(cap,top,.046,.375),(sub,bottom,.026,.32)]:
        o.data.body=s;o.data.size=min(height*k,width*.87/max(1,len(s)*.59))
        o.location=(0,height*y,-plane)
def attach_at(root,o,xyz):
    o.parent=root;o.location=xyz;return o
def sign(n,xyz,size=.5,m=textmat):
    return worldtext(n,n,xyz,size,m)
def nameplate(actor,text="ELON MUSK"):
    return label(actor.root,"Founder identifier",text,(0,-.08,1.89),.13,textmat)
def stage_sign(root,name,xyz,size=.42):
    return label(root,"Installed sign",name,xyz,size,textmat)
def factory_bay(x,y,w=6,h=5,n="TESLA",door=True):
    root=empty(n+" factory bay")
    parts=[cube("Industrial wall",(0,.5,h*.5),(w,.26,h),dark,.045),
           cube("Bay header",(0,-.02,h-.37),(w,.48,.74),steel,.03)]
    for signx in (-1,1):
        parts.append(cube("Portal column",(signx*(w*.5-.16),-.12,h*.5),(.30,.6,h),steel,.035))
        for j in range(3):
            parts.append(cube("Industrial LED strip",(signx*(w*.5-.22),-.44,1.1+j*1.05),(.06,.025,.7),hotwhite))
    for o in parts:o.parent=root
    stage_sign(root,n,(0,-.29,h-.38),.37)
    root.location=(x,y,0)
    doors=[]
    if door:
        for sg in (-1,1):
            d=parent(root,cube("Sliding metal bay door",(sg*w*.245,-.21,(h-.85)*.5),(w*.49,.19,h-.85),steel,.035))
            for j in range(7):
                parent(d,cube("Door horizontal rib",(0,-.11,-(h-.85)*.43+j*(h-.85)*.14),(w*.47,.03,.035),black,.006))
            doors.append((d,sg,w))
    return root,doors
def open_door(doors,amount):
    q=smooth(amount)
    for o,sg,w in doors:o.location.x=sg*(w*.245+w*.50*q)
def starship_tower(x,y,h=22):
    # Narrow trussed tower, work platforms, service pipes and paired lift arms.
    tower(x,y,h)
    for sg in (-1,1):
        cube("Tower equipment lift rail",(x+sg*.83,y+.40,h*.51),(.14,.17,h*.98),steel,.02)
    for z in (h*.39,h*.64,h*.80):
        cube("Tower platform",(x,y,z),(2.0,1.95,.10),steel,.025)
        for side in (-1,1):
            rod("Platform safety rail",(x-1,y+side*.98,z+.55),(x+1,y+side*.98,z+.55),.035,amber)
    for zz in (h*.47,h*.49):
        rod("Paired tower lift arms",(x,y,zz),(x-2.4,y,zz),.145,steel)
def full_stack(x,y,scale=1):
    booster=Vehicle("Super Heavy",(x,y,.35),scale)
    ship=Vehicle("Starship",(x,y,.35+booster.h*scale),scale)
    return booster,ship
def mars_material():
    m=mat("Procedural Mars terrain",(.48,.15,.06),0,.84)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get("Principled BSDF")
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=4.2;tex.inputs["Detail"].default_value=8;tex.inputs["Roughness"].default_value=.76
    ramp=n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=(.035,.009,.006,1);ramp.color_ramp.elements[1].color=(.73,.28,.095,1)
    ramp.color_ramp.elements.new(.51).color=(.34,.095,.041,1)
    l.new(tex.outputs["Fac"],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs["Base Color"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.28;bump.inputs["Distance"].default_value=.13
    l.new(tex.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs[0],p.inputs["Normal"])
    return m
def earth_setup():
    m=mat("Procedural orbital Earth",(.02,.15,.38),0,.65)
    n=m.node_tree.nodes;l=m.node_tree.links;pr=n.get("Principled BSDF")
    t=n.new("ShaderNodeTexNoise");t.inputs["Scale"].default_value=3.1;t.inputs["Detail"].default_value=6
    r=n.new("ShaderNodeValToRGB");r.color_ramp.elements[0].color=(.005,.025,.105,1);r.color_ramp.elements[1].color=(.40,.43,.22,1)
    for pos,col in [(.48,(.016,.17,.43,1)),(.52,(.045,.19,.075,1)),(.65,(.22,.33,.13,1))]:r.color_ramp.elements.new(pos).color=col
    l.new(t.outputs["Fac"],r.inputs[0])
    clouds=n.new("ShaderNodeTexNoise");clouds.inputs["Scale"].default_value=8;clouds.inputs["Detail"].default_value=5
    mask=n.new("ShaderNodeMapRange");mask.inputs["From Min"].default_value=.53;mask.inputs["From Max"].default_value=.75
    l.new(clouds.outputs["Fac"],mask.inputs["Value"]);mix=n.new("ShaderNodeMixRGB");mix.inputs[2].default_value=(.83,.90,.96,1)
    l.new(mask.outputs[0],mix.inputs[0]);l.new(r.outputs[0],mix.inputs[1]);l.new(mix.outputs[0],pr.inputs["Base Color"])
    earth=sphere("Earth orbital curvature",(200,10,-4.3),8.4,m,segments=128)
    obg=mat("Orbit night sky",(.001,.003,.012),0,.9,1)
    cube("Space field",(200,48,6),(80,.06,65),obg)
    star=mat("Star emission",(.65,.77,1),0,.8,2)
    for i in range(65):sphere("Orbit star",(200+random.uniform(-18,18),36,random.uniform(-7,21)),random.uniform(.009,.025),star,segments=8)
    upper=group("Falcon 1 upper stage",(199,-2,3.8),[lathe("White upper-stage hull",[(0,.25),(.12,.29),(1.6,.29),(1.85,.19),(1.98,.005)],shell),lathe("Upper-stage nozzle",[(-.27,.18),(-.10,.11),(.04,.06)],steel)])
    area("Orbital sun",(191,-7,13),(200,6,-1),2700,(.9,.95,1),8)
    area("Earth reflected rim",(206,-6,4),(200,-2,4),500,(.36,.62,1),5)
    return earth,upper
beige=mat("Vintage warm plastic",(.53,.48,.37),0,.54)
wood=mat("Desk walnut laminate",(.18,.085,.039),.03,.37)
green=mat("CRT phosphor",(.08,.82,.32),0,.3,2.7)
crtglass=mat("Dark CRT",(.005,.025,.018),.12,.2)
keycaps=mat("Vintage keycaps",(.72,.68,.57),0,.63)
def workstation(x,y,kind="code",with_actor=False):
    root=empty("CRT workstation")
    def add(o):return parent(root,o)
    add(cube("Desk top",(0,0,.88),(1.83,.95,.075),wood,.025))
    for xx in (-.80,.80):
        for yy in (-.39,.39):add(cube("Steel desk leg",(xx,yy,.43),(.075,.075,.86),steel,.012))
    add(cube("Computer case",(0,.20,1.28),(.86,.66,.62),beige,.076))
    add(cube("CRT front bezel",(0,-.17,1.28),(.88,.10,.64),beige,.045))
    add(cube("CRT phosphor glass",(0,-.225,1.28),(.70,.021,.47),crtglass,.035))
    add(cube("Keyboard base",(0,-.41,.944),(.78,.29,.052),beige,.015))
    for row in range(4):
        for col in range(13):add(cube("Keyboard key",(-.35+col*.057,-.50+row*.060,.975),(.046,.046,.021),keycaps,.004))
    add(cube("Spacebar",(0,-.56,.976),(.28,.035,.021),keycaps,.004))
    for i in range(7):add(cube("Computer air slot",(-.22+i*.07,.2,1.596),(.024,.25,.008),black))
    ship=None
    if kind=="blastar":
        label(root,"Blastar screen title","BLASTAR",(0,-.239,1.44),.060,green)
        ship=group("Original pixel spaceship",(0,-.239,1.26),[cube("Pixel center",(0,0,.035),(.042,.012,.085),green),cube("Pixel wings",(0,0,0),(.16,.012,.034),green),cube("Pixel engine",(0,0,-.045),(.027,.012,.028),green)])
        ship.parent=root
        for i in range(15):add(cube("CRT star",(random.uniform(-.30,.30),-.239,random.uniform(1.09,1.40)),(.009,.012,.009),green))
        label(root,"Game score","SCORE 0500",(0,-.239,1.095),.035,green)
    else:
        for i in range(5):
            w=random.uniform(.25,.56);add(cube("Code",(w*.5-.30,-.239,1.44-i*.076),(w,.012,.016),cyan if kind=="payment" else green))
    root.location=(x,y,0)
    light=area("Screen light",(x,y-.22,1.30),(x,y-.90,1.1),32,(.24,.85,.49),.65)
    actor=None
    if with_actor:
        cube("Chair seat",(x,y-.89,.48),(.52,.45,.075),black,.038)
        for xx in (-.20,.20):
            for yy in (-.15,.15):rod("Chair leg",(x+xx,y-.89+yy,.02),(x+xx,y-.89+yy,.45),.022,steel)
        cube("Low chair back",(x,y-1.12,.69),(.48,.07,.36),black,.03)
        actor=Actor("Seated Musk",(x,y-.91,0),1.0);actor.root.rotation_euler.z=pi;actor.pose(sit=1)
    return root,actor,ship
def desk_light(x,y):
    rod("Desk lamp stand",(x,y,.90),(x,y,1.46),.022,steel)
    cube("Warm shade",(x,y-.1,1.48),(.27,.27,.10),amber,.025)
    area("Warm desk light",(x,y-.1,1.42),(x,y-.35,.9),30,(1,.65,.32),.35)
# Build only geometry actually used in the selected shot.
if scene=="BD01":
    elon=Actor("Musk hero",(-.30,-4.4,0));nameplate(elon)
    car=Car("Roadster",(-2.6,-.15,.015),.78)
    car.root.rotation_euler.z=.28
    boost,ship=full_stack(3.2,14,.62);starship_tower(5.3,15,18.3)
    launch_pad(3.2,14,6)
    area("Hero frontal fill",(-1.4,-8.4,4),(-.3,-4.4,1.1),190,(.81,.87,1),3)
elif scene=="BD02":
    station,elon,pixel=workstation(0,0,"blastar",True);desk_light(.75,.22)
    # Young Musk stays readable in a three-quarter side view.
    elon.root.scale=(.93,)*3;elon.root.location.z=.04
    area("Warm side light",(2.4,-2.0,3.2),(0,-.6,1.1),90,(1,.71,.48),2)
elif scene=="BD03":
    desks=[]
    for x,y in [(-1.6,.5),(1.5,1.5),(0,3.7)]:desks.append(workstation(x,y,"code",True))
    elon=Actor("Walking founder",(-1.15,-3.1,0));nameplate(elon)
    # Visible era cues, not a generic futuristic interface.
    for i,(t,x) in enumerate([("ZIP2",-3),("X.COM",0),("PAYPAL",3)]):
        cube("Era panel",(x,5.5,2.5),(2.65,.17,1.2),steel,.07)
        sign(t,(x,5.39,2.5),.32)
    for i in range(6):
        aa=(-1.6,.3,1.30);bb=(1.0+i*.32,4.3,1.9+i*.09)
        rod("Data connection",aa,bb,.011,cyan)
    area("Founder fill",(-1,-5,3),(-1,-3,1),150,(.75,.83,1),3)
elif scene=="BD04":
    bay1,doors1=factory_bay(-4.2,6.5,5.9,7.7,"SPACEX",True)
    bay2,doors2=factory_bay(4.2,6.5,5.9,5.5,"TESLA",True)
    tesla_mark(bay2,(0,-.32,4.62),.54,textmat)
    rocket=Vehicle("Falcon 1",(-4.1,4.0,.3),.67)
    car=Car("Roadster",(4.3,4.2,.02),.82);car.root.rotation_euler.z=pi/2
    elon=Actor("Musk",(-.22,-4.5,0));nameplate(elon)
    tech=Actor("Engineer",(2.0,-2.8,0),.95)
    launch_pad(-4.1,4,4.3)
    area("Bay reveal warm light",(3.8,2.8,4.3),(4.3,4,0.8),420,(1,.63,.34),3)
elif scene=="BD05":
    bay,_=factory_bay(0,8,7.4,5.6,"TESLA",False);tesla_mark(bay,(0,-.29,4.70),.60,textmat)
    car=Car("Roadster",(2.6,0,.02),1.0);car.root.rotation_euler.z=.08
    elon=Actor("Musk",(3.5,3.4,0));nameplate(elon)
    for i in range(6):cube("Workshop ceiling strip",(-5+i*2,3.5,4.6),(1.45,.12,.06),hotwhite)
    area("Automotive softbox",(0,-3,4.7),(0,0,.7),1100,(.83,.91,1),6)
    area("Red paint warm rim",(4,4,3),(-.5,0,.8),700,(1,.64,.47),4)
elif scene in ("BD06","BD07","BD08"):
    launch_pad(0,4.5,5.7);tower(-2.0,5.0,10.7)
    rocket=Vehicle("Falcon 1",(0,4.5,.32),.91)
    fx=Plume(rocket)
    elon=Actor("Musk foreground",(-.35,-4.0,0));nameplate(elon)
    tech=Actor("Flight engineer",(2.3,-1.7,0),.93)
    for x in (-3.1,3.1):
        cube("Flight desk cabinet",(x,2.2,.44),(.75,.65,.87),steel,.035)
        cube("Flight data screen",(x,1.86,.58),(.43,.024,.23),cyan)
    area("Founder face fill",(-1.9,-7.0,3.2),(-.35,-4.0,1),170,(.72,.84,1),3)
    if scene=="BD08":earth,upper=earth_setup()
elif scene=="BD09":
    launch_pad(0,5,11.0)
    lone=Vehicle("Falcon booster",(0,5,5),.72);lfx=Plume(lone)
    twins=[Vehicle("Heavy side",(x,5,5),.72) for x in (-3,3)]
    tfx=[Plume(o) for o in twins]
    center=Vehicle("Heavy core",(0,5,.31),.72)
    cfx=Plume(center)
    elon=Actor("Musk foreground",(-.7,-4.2,0));nameplate(elon)
    for x in (-5.2,5.2):
        cube("Landing zone LED strip",(x,5,.18),(.12,4.8,.095),hotwhite)
elif scene=="BD10":
    bay,_=factory_bay(0,9,10,5.8,"TESLA",False);tesla_mark(bay,(0,-.30,4.9),.62,textmat)
    cars=[Car("Model S",(-3.5,2.0,.025),.75),Car("Model 3",(0.1,4.0,.025),.75),Car("Cybertruck",(3.6,5.9,.025),.72)]
    for j,o in enumerate(cars):o.root.rotation_euler.z=.30
    elon=Actor("Musk",(-.65,-4.7,0));nameplate(elon)
    arms=[]
    for x in (-3.2,3.2):
        cube("Industrial manipulator base",(x,6.6,.25),(.65,.65,.5),steel,.05)
        piv=empty("Robot arm pivot",(x,6.6,.51))
        parent(piv,sphere("Industrial shoulder",(0,0,.05),.22,amber))
        parent(piv,rod("Industrial upper arm",(0,0,.06),(.5,0,1.30),.12,amber))
        joint=parent(piv,empty("Elbow pivot"));joint.location=(.5,0,1.30)
        parent(joint,sphere("Elbow housing",(0,0,0),.16,steel))
        parent(joint,rod("Industrial lower arm",(0,0,0),(0,-.80,.10),.095,amber))
        parent(joint,cube("Gripper",(0,-.80,.10),(.19,.28,.13),steel,.02))
        arms.append((piv,joint))
    for i in range(6):area("Factory overhead strip",(-5+2*i,4,5.4),(-4+2*i,4,0),240,(.75,.86,1),2)
elif scene=="BD11":
    bay,doors=factory_bay(0,5.2,5.6,4.5,"OPTIMUS",True)
    tesla_mark(bay,(0,-.3,3.69),.44,textmat)
    bot=Actor("Optimus Gen 2 inspired",(.3,1.1,0),1.08,True)
    elon=Actor("Musk",(-1.20,-1.30,0));nameplate(elon)
    area("Robot soft key",(-3,-4,4.6),(0,0,1.2),350,(.80,.88,1),3)
    area("Robot sharp rim",(2.0,3.0,3.2),(.4,0,1.1),290,(.48,.78,1),2.3)
    for x in (-1.75,1.75):
        cube("Research platform light",(x,1,.04),(.07,3.2,.06),cyan)
elif scene=="BD12":
    platform=cube("Black brand installation",(0,3.0,.35),(5.6,2.3,.7),black,.055)
    mark=x_mark((0,3.1,2.45),3.1)
    elon=Actor("Musk",(-.55,-3.9,0));nameplate(elon)
    nodes=[]
    for i in range(14):
        ang=i*2*pi/14;pos=(3.9*cos(ang),4.5+1.25*sin(ang),.5+2.2*abs(sin(ang)))
        nodes.append((Vector(pos),sphere("Network node",pos,.065,cyan,segments=16)))
        rod("Network data link",pos,(0,3.1,2.3),.012,cyan)
    area("X installation rim",(0,4.0,5.0),(0,3.1,2.5),400,(.58,.72,1),4)
elif scene=="BD13":
    boost,ship=full_stack(1.8,10,.78);starship_tower(5.0,10.8,23.0);launch_pad(1.8,10,8)
    fx=Plume(boost)
    elon=Actor("Musk",(0,-3.8,0));nameplate(elon)
    area("Foreground portrait light",(-1.3,-7,4),(-.2,-3.8,1),200,(.78,.86,1),3)
    area("Stainless vertical reflection",(-5,4,15),(1.8,10,11),1600,(.72,.81,1),9)
elif scene=="BD14":
    elon=Actor("Musk central hero",(-.14,-4.7,0));nameplate(elon)
    bot=Actor("Optimus",(1.33,-3.5,0),1.02,True)
    car=Car("Roadster",(-2.7,-.40,.02),.78);car.root.rotation_euler.z=.28
    mark=x_mark((-4.8,8.7,4.0),2.5)
    boost,ship=full_stack(4.6,16.0,.66);starship_tower(6.8,16.5,19.7);launch_pad(4.6,16,6)
    mars=sphere("Mars future vision",(0,32,17.7),6.9,mars_material(),segments=128)
    area("Warm Mars illumination",(-8,5,18),(0,32,17),2800,(1,.74,.48),10)
    area("Hero white key",(-1.8,-8.0,4.2),(0,-4.6,1.0),200,(.80,.88,1),3)
    # Small foreground safety lights and floor seams give physical depth.
    for i in range(9):cube("Stage amber practical",(-6+i*1.5,2.5,.06),(.09,.12,.10),lit,.015)
else:raise ValueError(scene)
def state(frame):
    S.frame_set(frame)
    t=(frame-start)/30;u=clamp((frame-start)/max(1,end-start-1));e=smooth(u)
    if scene=="BD01":
        elon.pose(gesture=.25+.6*e,look=-.25)
        view((.36,-10.1+1.7*e,1.68),(.04,-1.7,3.25-.5*e),34)
        caption("ELON MUSK","BUILT DIFFERENT")
    elif scene=="BD02":
        elon.pose(sit=1,phase=t*7)
        if pixel:pixel.location.x=.23*sin(t*2.5)
        view((4.0-.80*e,-5.0+.50*e,2.65-.30*e),(0,-.18,1.10),45)
        caption("1983 / AGE 12","BLASTAR  •  $500")
    elif scene=="BD03":
        elon.root.location=(-1.35+1.65*e,-3.2+.25*e,0)
        elon.root.rotation_euler.z=pi/2
        elon.pose(walk=.9*sin(pi*u),phase=t*5.8,gesture=smooth((u-.55)/.30))
        view((2.2-1.9*e,-9.2+1.5*e,3.15),(-.3,.20,1.9),37)
        caption("ZIP2  /  X.COM  /  PAYPAL","$1.5 BILLION DEAL" if u>.48 else "THE INTERNET")
    elif scene=="BD04":
        open_door(doors1,(u-.06)/.55);open_door(doors2,(u-.20)/.55)
        elon.pose(gesture=smooth((u-.42)/.32),look=.25*sin(t*1.4))
        tech.pose(gesture=.25+.35*sin(t*2.0))
        car.root.location.y=4.3-1.3*smooth((u-.47)/.5);car.roll(-1.3*e)
        view((.40-1.3*e,-11.4+1.0*e,2.55),(0,1.4,3.15),31.5)
        caption("2002 / SPACEX" if u<.50 else "2004 / TESLA","TWO BIG BETS")
    elif scene=="BD05":
        q=smooth(u);car.root.location=(3.6-5.4*q,0,.025);car.roll(5.4*q)
        elon.pose(gesture=.7*smooth((u-.55)/.40))
        # Track the car at wheel height, finish on a wider three-quarter view.
        x=car.root.location.x
        view((x-4.4+1.8*e,-5.5-.9*e,.86+1.2*e),(x,.12,.78+.12*e),41-5*e)
        caption("2008 / TESLA ROADSTER","ELECTRIC REVOLUTION")
    elif scene=="BD06":
        attempt=min(2,int(u*3));q=min(.999,(u*3)%1)
        rise=(2.0,7.2,5.3)[attempt]*smooth(q/.69)
        dx=(.10,.80,-.72)[attempt]*smooth(q)
        rocket.at(dx,4.5,.32+rise)
        rocket.root.rotation_euler.y=(.10,.32,-.35)[attempt]*smooth(q)
        active=q<.76
        visibility(rocket.root,active)
        fx.state(active and q<.64,q*1.8,(0,4.5),trail=active and q>.30,strength=.87)
        if not active:fx.outer.hide_render=fx.inner.hide_render=True
        elon.pose(gesture=.35*(1-smooth((q-.50)/.28)),look=-.3+.65*smooth((q-.65)/.25))
        tech.pose(gesture=.35*(1-smooth((q-.55)/.30)))
        if q>.77:
            view((.2,-8.3,1.5),(-.28,-3.8,1.11),43)
        else:
            view(((.8,-1.2,.5)[attempt],-12.6,3.8+rise*.33),(0,3.6,4.0+rise*.40),33)
        caption(("2006","2007","2008")[attempt]+" / FLIGHT "+str(attempt+1),"FAILED "+str(attempt+1).zfill(2) if q>.64 else "THE ATTEMPT")
    elif scene=="BD07":
        rocket.at(0,4.5,.32);rocket.root.rotation_euler.y=0;fx.state(False,-1,(0,4.5))
        elon.pose(gesture=.80*e,look=-.45);tech.pose(gesture=.6*(1-e))
        view((.28,-9.0+1.35*e,1.60-.2*e),(-.15,-1.0,2.8+.28*e),38)
        caption("ONE MORE TRY","2008 / FLIGHT 04")
    elif scene=="BD08":
        q=max(0,t-.04);z=.32+1.60*q*q
        rocket.at(.045*sin(q)*q,4.5,z);rocket.root.rotation_euler.y=.015*sin(t*1.6)
        fx.state(True,t,(0,4.5),trail=True,strength=1)
        elon.pose(gesture=.8*smooth(t/.7),look=-.6)
        if u<.23:
            view((.30,-9.0-.7*e,1.5),(-.05,-.65,3.0+z*.30),36)
        elif u<.74:
            q2=smooth((u-.23)/.51)
            view((.15,-16-3*q2,4.5+z*.8),(0,4.5,z+4.7),35)
        else:
            v=smooth((u-.74)/.26)
            upper.location=(198.5+1.9*v,-2.0,3.2+.72*v);upper.rotation_euler.y=.72
            earth.rotation_euler.z=.10*v
            view((200,-23,3.6),(200,3,1.45),34)
        caption("2008 / FLIGHT 04","ORBIT ACHIEVED" if u>.74 else "LIFTOFF")
    elif scene=="BD09":
        if u<.43:
            q=u/.43;z=.29+9.8*(1-smooth(q/.89))
            visibility(lone.root,True);visibility(center.root,False)
            for o,f in zip(twins,tfx):visibility(o.root,False);f.state(False,-1,(0,5))
            cfx.state(False,-1,(0,5))
            lone.at(0,5,z);lone.deploy(smooth((q-.20)/.56))
            lfx.state(q<.86,max(0,(q-.35)*2.8),(0,5),False,.65)
            view((.18,-15,3.7+z*.58),(0,5,5.0+z*.65),34)
            caption("2015 / FALCON 9","FIRST LAND LANDING" if q>.88 else "RETURN TO EARTH")
        elif u<.65:
            q=(u-.43)/.22;z=.32+6*q*q
            visibility(lone.root,False);lfx.state(False,-1,(0,5))
            visibility(center.root,True);center.at(0,5,z)
            cfx.state(True,q*1.8,(0,5),True,.9)
            for i,(o,f) in enumerate(zip(twins,tfx)):
                visibility(o.root,True);o.at((-1,1)[i]*.88,5,z);o.deploy(0);f.state(True,q*1.6,((-1,1)[i]*.88,5),True,.74)
            view((.20,-16,5.2+z*.60),(0,5,z+6.1),34)
            caption("2018 / FALCON HEAVY","THREE CORES")
        else:
            q=(u-.65)/.35;z=.29+9*(1-smooth(q/.90))
            visibility(lone.root,False);lfx.state(False,-1,(0,5))
            visibility(center.root,False);cfx.state(False,-1,(0,5))
            for i,(o,f) in enumerate(zip(twins,tfx)):
                visibility(o.root,True);o.at((-3.0,3.0)[i],5,z);o.deploy(smooth((q-.19)/.56));f.state(q<.86,max(0,(q-.30)*2.8),((-3.0,3.0)[i],5),False,.66)
            view((.20,-18,4.0+z*.52),(0,5,4.5+z*.63),33)
            caption("2018 / FALCON HEAVY","TWIN BOOSTERS")
        elon.pose(gesture=.8*smooth(u/.7),look=-.5)
    elif scene=="BD10":
        for i,o in enumerate(cars):
            dx=.78*e;o.root.location.x=(-3.5,.1,3.6)[i]-dx;o.roll(dx)
        for i,(p,j) in enumerate(arms):
            p.rotation_euler.z=.28*sin(t*2.3+i*pi)
            j.rotation_euler.x=.33*sin(t*2.3+i*pi+.7)
        elon.root.location=(-.65+1.25*e,-4.7+.15*e,0);elon.root.rotation_euler.z=pi/2
        elon.pose(walk=.80*sin(pi*u),phase=t*5.9,gesture=.7*smooth((u-.6)/.35))
        view((1.15-1.1*e,-10.5,2.5),(0,1.2,1.9),32)
        caption("TESLA","ELECTRIC FUTURE")
    elif scene=="BD11":
        open_door(doors,u/.28)
        q=smooth((u-.12)/.52)
        bot.root.location=(.30,1.1-2.1*q,0)
        bot.pose(walk=.88*sin(pi*clamp((u-.10)/.62)),phase=t*6.0,gesture=smooth((u-.60)/.28),look=.10*sin(t))
        elon.pose(gesture=.6*smooth((u-.60)/.30),look=.2)
        # Full reveal, insert hand/visor close-up, then paired hero frame.
        if u<.43:
            view((.8,-5.8+.6*e,1.44),(.25,-.22,1.15),43)
        elif u<.70:
            view((1.85,-3.2,1.74),(.39,-.80,1.35),51)
        else:
            view((.20,-6.5-.6*e,1.72),(-.40,-.85,1.14),43)
        caption("OPTIMUS","HUMANOID ROBOTICS")
    elif scene=="BD12":
        elon.pose(gesture=.72*e,look=.1)
        mark.rotation_euler.y=.04*sin(t*2)
        for j,(pos,node) in enumerate(nodes):
            node.scale=(1+.22*sin(t*9+j),)*3
        view((.55,-8.7+1.2*e,2.00),(-.15,.65,2.0),37)
        caption("2023 / X","TWITTER TO X")
    elif scene=="BD13":
        lift=3.4*smooth((u-.63)/.37)
        boost.at(1.8,10,.35+lift);ship.at(1.8,10,.35+boost.h*.78+lift)
        fx.state(u>.51,max(-1,(u-.51)*3.8),(1.8,10),trail=lift>1.0,strength=1.1)
        elon.pose(gesture=.75*smooth(u/.5),look=-.5)
        if u<.30:view((.14,-8.8,1.60),(.05,2.3,4.2),32)
        else:
            v=smooth((u-.30)/.7)
            view((.2,-15-5*v,4.6+6.6*v+lift*.55),(1.8,10,10+5.7*v+lift*.64),30)
        caption("STARSHIP","BEYOND EARTH")
    else:
        elon.pose(gesture=.2+.55*e,look=-.22)
        bot.pose(gesture=.15+.45*e)
        mars.rotation_euler.z=.09*e
        view((.18,-10.2-1.8*e,1.86+.35*e),(0,-.6,3.10+.30*e),34)
        caption("THE FUTURE IS UNWRITTEN","A VISION FOR TOMORROW")
    bpy.context.view_layer.update()
# For production, exact-frame state() is authoritative, no stateful cross-shard cache.
# Saved blend is a useful representative editable scene; source controls all motion.
if not a.no_blend:
    state(start+(end-start)//2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.out,scene+"_editable.blend")))
out=[]
for f in map(int,a.frames.split(",")):
    assert start<=f<end,(scene,f,start,end)
    state(f)
    path=os.path.abspath(os.path.join(a.out,scene+"_%04d.png"%f))
    S.render.filepath=path
    tick=time.monotonic();bpy.ops.render.render(write_still=True)
    out.append({"frame":f,"file":os.path.basename(path),"bytes":os.path.getsize(path),"render_seconds":round(time.monotonic()-tick,3)})
with open(os.path.join(a.out,"receipt.json"),"w") as f:
    json.dump({"status":"V2_NATIVE_CANDIDATE_NOT_FINAL","scene":scene,"frames":out,"engine":S.render.engine,"version":bpy.app.version_string,"width":S.render.resolution_x*a.scale//100,"height":S.render.resolution_y*a.scale//100,"samples":a.samples,"fps":30},f,indent=2)
