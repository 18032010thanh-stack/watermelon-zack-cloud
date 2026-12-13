"""R04 revision: scoped seated Musk pose and isolated speech overlay.
Deterministic per-frame animation; native Blender geometry only.
Every output is a production candidate until visual, motion and final QA.
"""
import os,sys,argparse,json,time
R03_DIR=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.dirname(R03_DIR))
sys.path.insert(0,R03_DIR)
from models import *
from stickman import Actor,ease
from seated_musk_revision import TypingMusk
from dialogue_layer import DialogueLayer
from approved_vehicle import Car
from launch_vfx import Plume,launch_context,fog_material
p=argparse.ArgumentParser()
p.add_argument("--scene",required=True)
p.add_argument("--frames",required=True)
p.add_argument("--out",default="preview")
p.add_argument("--scale",type=int,default=50)
p.add_argument("--samples",type=int,default=16)
p.add_argument("--no-blend",action="store_true")
p.add_argument("--dialogue-only",action="store_true")
p.add_argument("--pose-audit-only",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
spec=json.load(open(os.path.join(os.path.dirname(R03_DIR),"production_spec.json")))
entry=next(x for x in spec["scenes"] if x[0]==a.scene)
start,end=entry[1],entry[2]
os.makedirs(a.out,exist_ok=True)
S.render.resolution_percentage=a.scale;S.cycles.samples=a.samples
S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.035
S.render.use_persistent_data=True
S.frame_start=start;S.frame_end=end-1;S.render.fps=30
scene=a.scene
# Fail closed for car-dependent shots rather than showing the rejected R02 car.
if scene in ("BD01","BD04","BD05","BD10","BD14"):
    from approved_vehicle import require_scene_assets
    require_scene_assets(scene)
industrial_stage()
# Preserve the original absolute-height sky colors while expanding the
# backing plane for high-angle ascent shots. Prevent visible top/side edges.
if scene in ("BD06","BD07","BD08","BD09","BD13","BD14"):
    backdrop=bpy.data.objects.get("Huge gradient backdrop")
    if backdrop:
        old_bottom=backdrop.location.z-backdrop.dimensions.z/2
        ratio=backdrop.dimensions.z/210.0
        backdrop.dimensions=(420,.08,210)
        backdrop.location.z=old_bottom+105
        for material in backdrop.data.materials:
            if material and material.use_nodes:
                for node in material.node_tree.nodes:
                    if node.type=="VALTORGB":
                        for element in node.color_ramp.elements:
                            element.position*=ratio
# Reference-led tonal hierarchy: darker foreground, softer blue-purple horizon.
floor.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.008,.010,.015,1)
floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.073
floor.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value=.16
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
    for o,s,k,y in [(cap,top,.039,.418),(sub,bottom,.023,.372)]:
        o.data.body=s;o.data.size=min(height*k,width*.87/max(1,len(s)*.59))
        o.location=(0,height*y,-plane)
def attach_at(root,o,xyz):
    o.parent=root;o.location=xyz;return o
def sign(n,xyz,size=.5,m=textmat):
    return worldtext(n,n,xyz,size,m)
def nameplate(actor,text="ELON MUSK"):
    o=label(actor.root,"Founder identifier",text,(0,-.08,1.82),.082,textmat)
    o.hide_render=scene not in ("BD01","BD07","BD14")
    return o
def stage_sign(root,name,xyz,size=.42):
    return label(root,"Installed sign",name,xyz,size,textmat)
def factory_bay(x,y,w=6,h=5,n="TESLA",door=True):
    root=empty(n+" factory bay")
    parts=[cube("Industrial back wall",(0,4.0,h*.5),(w,.26,h),dark,.045),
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
    earth=sphere("Earth orbital curvature",(200,14,-10.8),14.2,m,segments=128)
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
        advance=TypingMusk.CHAIR_ADVANCE if scene=="BD02" else 0
        cube("Chair seat",(x,y-.89+advance,.48),(.52,.45,.075),black,.038)
        for xx in (-.20,.20):
            for yy in (-.15,.15):rod("Chair leg",(x+xx,y-.89+yy+advance,.02),(x+xx,y-.89+yy+advance,.45),.022,steel)
        cube("Low chair back",(x,y-1.12+advance,.65),(.43,.06,.27),black,.03)
        actor_class=TypingMusk if scene=="BD02" else Actor
        actor=actor_class("Seated Musk",(x,y-.91+advance,0),1.0)
        actor.root.rotation_euler.z=pi;actor.pose(sit=1)
    return root,actor,ship
def desk_light(x,y):
    rod("Desk lamp stand",(x,y,.90),(x,y,1.46),.022,steel)
    cube("Warm shade",(x,y-.1,1.48),(.27,.27,.10),amber,.025)
    area("Warm desk light",(x,y-.1,1.42),(x,y-.35,.9),30,(1,.65,.32),.35)
# Build only geometry actually used in the selected shot.
if scene=="BD01":
    elon=Actor("Musk hero",(-.30,-4.4,0));nameplate(elon)
    car=Car("Roadster",(-1.70,.4,.015),.68)
    car.root.rotation_euler.z=.60
    boost,ship=full_stack(2.8,16,.59);ship.root.rotation_euler.z=.84;starship_tower(4.5,16.8,17.5)
    launch_pad(2.8,16,6)
    area("Hero frontal fill",(-1.4,-8.4,4),(-.3,-4.4,1.1),190,(.81,.87,1),3)
elif scene=="BD02":
    station,elon,pixel=workstation(0,0,"blastar",True);desk_light(.75,.22)
    # Period-appropriate work area, with no unrelated decorative clutter.
    cube("Low workroom cabinet",(-1.40,.55,.49),(.65,.72,.98),wood,.035)
    for i in range(3):
        cube("Cabinet drawer",(-1.4,.17,.22+i*.29),(.58,.045,.24),steel,.012)
        cube("Drawer handle",(-1.4,.136,.22+i*.29),(.16,.036,.033),steel,.008)
    for i,colr in enumerate([(.20,.17,.11),(.18,.27,.34),(.25,.14,.13)]):
        m=mat("Period book cover "+str(i),colr,0,.63)
        cube("Programming reference book",(-1.4,.51,1.0+i*.085),(.48,.39,.075),m,.012)
    paper=mat("Warm paper",(.78,.76,.68),0,.85)
    cube("Printed code notes",(.58,-.06,.932),(.22,.28,.012),paper,.002)
    # Young Musk stays readable in a three-quarter side view.
    elon.root.scale=(1.0,)*3;elon.root.location.z=0.0
    area("Warm side light",(2.4,-2.0,3.2),(0,-.6,1.1),90,(1,.71,.48),2)
elif scene=="BD03":
    desks=[]
    for x,y in [(-1.6,.5),(1.5,1.5),(0,3.7)]:
        desks.append(workstation(x,y,"code",True))
        desk_light(x+.66,y+.21)
    elon=Actor("Walking founder",(-1.15,-3.1,0));nameplate(elon)
    # Physical office framework connects the three startup milestones.
    for x in (-3.4,-1.10,1.10,3.4):
        cube("Office mullion",(x,6.62,1.72),(.10,.20,3.44),steel,.012)
    cube("Office upper crossbar",(0,6.60,3.42),(6.85,.21,.15),steel,.018)
    cube("Low partition wall",(0,6.73,.30),(6.85,.22,.60),dark,.025)
    for x in (-2.25,0,2.25):
        cube("Workstation strip light",(x,5.95,3.33),(1.35,.08,.07),lit,.015)
        area("Office task wash",(x,5.6,3.28),(x,2.0,.9),95,(1,.78,.49),1.5)
    # Visible era cues, not a generic futuristic interface.
    for i,(t,x) in enumerate([("ZIP2",-2.25),("X.COM",0),("PAYPAL",2.25)]):
        cube("Era panel",(x,6.2,2.5),(2.0,.17,1.0),steel,.07)
        sign(t,(x,6.09,2.5),.28)
    for i in range(3):
        # Quiet physical cabling below each desk, no huge floating diagram.
        x,y=[(-1.6,.5),(1.5,1.5),(0,3.7)][i]
        rod("Desk cable",(x,y+.38,.78),(x,y+.39,.18),.009,black)
    area("Founder fill",(-1,-5,3),(-1,-3,1),150,(.75,.83,1),3)
elif scene=="BD04":
    bay1,doors1=factory_bay(-3.0,3.1,5.3,9.1,"SPACEX",True)
    bay2,doors2=factory_bay(3.0,3.1,5.3,5.2,"TESLA",True)
    tesla_mark(bay2,(0,-.32,4.62),.54,textmat)
    rocket=Vehicle("Falcon 1",(-3.0,4.9,.3),.62)
    car=Car("Roadster",(2.5,4.6,.012),.72);car.root.rotation_euler.z=pi/2
    elon=Actor("Musk",(-.22,-4.5,0));nameplate(elon)
    tech=Actor("Engineer",(2.0,-2.8,0),.95)
    launch_pad(-3,4.9,4.2)
    area("Bay reveal warm light",(3.8,2.8,4.3),(4.3,4,0.8),420,(1,.63,.34),3)
elif scene=="BD05":
    bay,_=factory_bay(0,8,7.4,5.6,"TESLA",False);tesla_mark(bay,(0,-.29,4.70),.60,textmat)
    car=Car("Roadster",(2.6,0,.007),1.0);car.root.rotation_euler.z=0
    elon=Actor("Musk",(3.5,3.4,0));nameplate(elon)
    for i in range(6):cube("Workshop recessed light",(-5+i*2,8.2,4.60),(1.45,.12,.045),lit)
    area("Automotive softbox",(0,-3,4.7),(0,0,.7),1100,(.83,.91,1),6)
    area("Red paint warm rim",(4,4,3),(-.5,0,.8),700,(1,.64,.47),4)
elif scene in ("BD06","BD07","BD08"):
    launch_pad(0,4.5,5.7);tower(-2.0,5.0,10.7)
    launch_context(0,4.5)
    rocket=Vehicle("Falcon 1",(0,4.5,.32),.91)
    fx=Plume(rocket)
    failure_flash=sphere("Symbolic failure vapor",(0,4.5,-30),1,fog_material("Soft failure vapor",3.1,6.5),segments=20)
    failure_light=point("Symbolic momentary failure glow",(0,4.5,0),0,(1,.34,.07),1.6)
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
    cars=[Car("Model S",(-2.2,3.0,.025),.63),Car("Model 3",(0.05,5.0,.025),.66),Car("Cybertruck",(2.15,7.2,.025),.65)]
    for j,o in enumerate(cars):o.root.rotation_euler.z=.65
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
    bay,doors=factory_bay(0,2.5,5.6,4.5,"OPTIMUS",True)
    tesla_mark(bay,(0,-.3,3.69),.44,textmat)
    bot=Actor("Optimus Gen 2 inspired",(.15,3.7,0),1.08,True)
    elon=Actor("Musk",(-1.05,-1.30,0));nameplate(elon)
    header_sign=next(o for o in bay.children if o.name.startswith("Installed sign"))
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
    boost,ship=full_stack(1.8,11,.74);ship.root.rotation_euler.z=.93;starship_tower(4.7,11.8,22.0);launch_pad(1.8,11,8)
    fx=Plume(boost)
    launch_context(1.8,11)
    elon=Actor("Musk",(0,-3.8,0));nameplate(elon)
    area("Foreground portrait light",(-1.3,-7,4),(-.2,-3.8,1),200,(.78,.86,1),3)
    area("Stainless vertical reflection",(-5,4,15),(1.8,10,11),1600,(.72,.81,1),9)
elif scene=="BD14":
    elon=Actor("Musk central hero",(-.14,-4.3,0));nameplate(elon)
    bot=Actor("Optimus",(1.00,-3.4,0),1.02,True)
    car=Car("Roadster",(-1.90,.2,.015),.66);car.root.rotation_euler.z=.65
    mark=x_mark((-2.8,10.0,4.0),2.2)
    boost,ship=full_stack(2.8,17.0,.56);ship.root.rotation_euler.z=.85;starship_tower(4.5,17.7,16.9);launch_pad(2.8,17,6)
    mars=sphere("Mars future vision",(-.8,34,15.0),5.6,mars_material(),segments=128)
    area("Warm Mars illumination",(-8,5,18),(0,32,17),2800,(1,.74,.48),10)
    area("Hero white key",(-1.8,-8.0,4.2),(0,-4.6,1.0),200,(.80,.88,1),3)
    # Small foreground safety lights and floor seams give physical depth.
    for i in range(9):cube("Stage amber practical",(-6+i*1.5,2.5,.06),(.09,.12,.10),lit,.015)
else:raise ValueError(scene)
# Avoid large studio softbox discs reflected on the wet floor. Keep practical reflections.
for light in [o for o in S.objects if o.type=="LIGHT" and o.data.type=="AREA"]:
    if hasattr(light,"visible_glossy"):light.visible_glossy=False
    if hasattr(light.data,"specular_factor"):light.data.specular_factor=.18
# Exhaust light should illuminate smoke and nearby surfaces, not show a
# large circular emitter reflected in the wet apron. Preserve the visible
# emissive engine flame and diffuse/volume contribution.
for l in S.objects:
    if l.type=="LIGHT" and l.data.type=="POINT" and (l.name.startswith("Exhaust bounce") or l.name.startswith("Symbolic momentary failure glow")):
        if hasattr(l,"visible_glossy"):l.visible_glossy=False
        if hasattr(l.data,"specular_factor"):l.data.specular_factor=0.0
# The old blanket glossy exclusion made the high-quality metallic car almost
# black. Local light linking restores paint highlights without lighting the
# entire wet apron. Broad key + warm shoulder reflection, follow each vehicle.
car_lights=[]
if scene in ("BD01","BD04","BD05","BD10","BD14"):
    floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.115
    subject_cars=cars if scene=="BD10" else [car]
    for index,v in enumerate(subject_cars):
        rec=bpy.data.collections.new("Vehicle light receivers "+str(index))
        for obj in v.root.children_recursive:
            if obj.type=="MESH":rec.objects.link(obj)
        for name,offset,energy,color,size in [
            ("Vehicle softbox",Vector((-2.6,-3.8,4.4)),1450 if scene=="BD05" else 920,(.86,.93,1),4.0),
            ("Vehicle rim strip",Vector((2.0,2.0,3.3)),850 if scene=="BD05" else 540,(1,.72,.50),3.0)]:
            target=v.root.location+Vector((0,0,.55))
            l=area(name+" "+str(index),v.root.location+offset,target,energy,color,size)
            if hasattr(l,"visible_glossy"):l.visible_glossy=True
            if hasattr(l.data,"specular_factor"):l.data.specular_factor=1
            if hasattr(l,"light_linking"):l.light_linking.receiver_collection=rec
            car_lights.append((l,v,offset))
if scene in ("BD02","BD03","BD04","BD05","BD10","BD11","BD12","BD14"):
    moon=bpy.data.objects.get("Textured moon")
    if moon:moon.hide_render=True
def state(frame):
    S.frame_set(frame)
    t=(frame-start)/30;u=clamp((frame-start)/max(1,end-start-1));e=smooth(u)
    if scene=="BD01":
        elon.pose(gesture=.25+.6*e,look=-.25)
        view((.28,-10.8+1.1*e,1.85),(-.20,1.0,3.25-.25*e),30.0)
        caption("ELON MUSK","BUILT DIFFERENT")
    elif scene=="BD02":
        elon.pose(sit=1,phase=t*7,look=.08*sin(t*3.2))
        if pixel:pixel.location.x=.23*sin(t*2.5)
        view((4.65-.55*e,-4.10+.35*e,2.45-.24*e),(0,-.27,1.08),42)
        caption("1983 / AGE 12","BLASTAR  •  $500")
    elif scene=="BD03":
        elon.root.location=(-1.35+1.65*e,-3.2,0)
        elon.root.rotation_euler.z=pi/2
        elon.walk_pose(e,1.65,7,gesture=.28*smooth((u-.55)/.30))
        view((1.5-1.2*e,-10.2+1.1*e,3.15),(-.1,1.4,1.9),32)
        caption("ZIP2  /  X.COM  /  PAYPAL","$1.5 BILLION DEAL" if u>.48 else "THE INTERNET")
    elif scene=="BD04":
        open_door(doors1,(u-.06)/.55);open_door(doors2,(u-.20)/.55)
        elon.pose(gesture=smooth((u-.42)/.32),look=.25*sin(t*1.4))
        tech.pose(gesture=.25+.35*sin(t*2.0))
        travel=2.65*smooth((u-.47)/.5);car.root.location.y=4.6-travel;car.roll(travel)
        view((.25-.8*e,-13.3+.65*e,2.85),(0,2.0,3.65),28.5)
        caption("2002 / SPACEX" if u<.50 else "2004 / TESLA","TWO BIG BETS")
    elif scene=="BD05":
        q=smooth(u);car.root.location=(3.6-5.4*q,0,.007);car.roll(5.4*q)
        elon.pose(gesture=.7*smooth((u-.55)/.40))
        # Track the car at wheel height, finish on a wider three-quarter view.
        x=car.root.location.x
        view((x-4.9+1.5*e,-6.8-.35*e,1.15+1.0*e),(x,.12,.78+.12*e),35-2*e)
        caption("2008 / TESLA ROADSTER","ELECTRIC REVOLUTION")
    elif scene=="BD06":
        attempt=min(2,int(u*3));q=min(.999,u*3-attempt)
        rise=(2.0,7.2,5.3)[attempt]*smooth(q/.69)
        dx=(.10,.80,-.72)[attempt]*smooth(q)
        rocket.at(dx,4.5,.32+rise)
        rocket.root.rotation_euler.y=(.10,.32,-.35)[attempt]*smooth(q)
        active=q<.83
        visibility(rocket.root,active)
        if q>.62:
            fall=smooth((q-.62)/.21)
            rocket.root.rotation_euler.y+=(.48,.34,-.46)[attempt]*fall
            rocket.root.location.z=max(.32,.32+rise-(2.1,3.4,4.4)[attempt]*fall)
        fx.state(active and q<.60,q*2.15,(0,4.5),trail=active and q>.30,strength=.87)
        if not active:fx.outer.hide_render=fx.inner.hide_render=True
        # Symbolic visual failure, not a factual simulation of the incident.
        flash=smooth((q-.64)/.065)*(1-smooth((q-.72)/.12)) if attempt!=1 else 0
        failure_flash.hide_render=flash<.02;failure_flash.location=rocket.root.location+Vector((0,0,.35));failure_flash.scale=(.05+.85*flash,.05+.67*flash,.05+.61*flash)
        failure_light.location=failure_flash.location;failure_light.data.energy=1700*flash
        elon.pose(gesture=.24*(1-smooth((q-.50)/.28)),look=-.3+.85*smooth((q-.65)/.25),reaction=-ease((q-.56)/.32))
        tech.pose(gesture=.35*(1-smooth((q-.55)/.30)))
        if q>.77:
            view((.2,-8.3,1.5),(-.28,-3.8,1.11),43)
        else:
            view(((.8,-1.2,.5)[attempt],-15.0,3.9+rise*.38),(0,3.6,4.0+rise*.53),27.5)
        caption(("2006","2007","2008")[attempt]+" / FLIGHT "+str(attempt+1),"FAILED "+str(attempt+1).zfill(2) if q>.64 else "THE ATTEMPT")
    elif scene=="BD07":
        rocket.at(0,4.5,.32);rocket.root.rotation_euler.y=0;fx.state(False,-1,(0,4.5))
        failure_flash.hide_render=True;failure_light.data.energy=0
        elon.pose(gesture=.32*e,look=-.45,reaction=.18*e);tech.pose(gesture=.28*(1-e))
        view((.18,-10.8+.35*e,1.85),(-.10,2.1,3.85),30)
        caption("ONE MORE TRY","2008 / FLIGHT 04")
    elif scene=="BD08":
        failure_flash.hide_render=True;failure_light.data.energy=0
        q=max(0,t-.04);z=.32+1.60*q*q
        rocket.at(.045*sin(q)*q,4.5,z);rocket.root.rotation_euler.y=.015*sin(t*1.6)
        fx.state(True,t,(0,4.5),trail=True,strength=1)
        elon.pose(gesture=.22*smooth(t/.7),look=-.6,reaction=ease((t-.45)/1.2))
        if u<.23:
            view((.20,-10.8-.5*e,1.85),(-.05,1.8,3.85+z*.28),30)
        elif u<.74:
            q2=smooth((u-.23)/.51)
            view((.15,-17-3*q2,4.5+z*.8),(0,4.5,z+5.3),30)
        else:
            v=smooth((u-.74)/.26)
            upper.location=(198.5+1.9*v,-2.0,3.2+.72*v);upper.rotation_euler.y=.72
            earth.rotation_euler.z=.10*v
            view((200,-23,3.6),(200,3,1.85),38)
        caption("2008 / FLIGHT 04","ORBIT ACHIEVED" if u>.74 else "LIFTOFF")
    elif scene=="BD09":
        if u<.43:
            q=u/.43;z=.267+9.8*(1-smooth(q/.89))
            visibility(lone.root,True);visibility(center.root,False)
            for o,f in zip(twins,tfx):visibility(o.root,False);f.state(False,-1,(0,5))
            cfx.state(False,-1,(0,5))
            lone.at(0,5,z);lone.deploy(smooth((q-.20)/.56))
            lfx.state(q<.86,max(0,(q-.35)*2.8),(0,5),False,.65,settle=clamp((q-.84)/.13))
            view((.18,-15,3.7+z*.58),(0,5,5.0+z*.65),34)
            caption("2015 / FALCON 9","FIRST LANDING ON LAND" if q>.88 else "RETURN TO EARTH")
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
            q=(u-.65)/.35;z=.267+9*(1-smooth(q/.90))
            visibility(lone.root,False);lfx.state(False,-1,(0,5))
            visibility(center.root,False);cfx.state(False,-1,(0,5))
            for i,(o,f) in enumerate(zip(twins,tfx)):
                visibility(o.root,True);o.at((-3.0,3.0)[i],5,z);o.deploy(smooth((q-.19)/.56));f.state(q<.86,max(0,(q-.30)*2.8),((-3.0,3.0)[i],5),False,.66,settle=clamp((q-.84)/.13))
            view((.20,-18,4.0+z*.52),(0,5,4.5+z*.63),33)
            caption("2018 / FALCON HEAVY","TWIN BOOSTERS")
        elon.pose(gesture=.24*smooth(u/.7),look=-.5,reaction=.25*smooth(u/.7))
    elif scene=="BD10":
        for i,o in enumerate(cars):
            dx=.78*e;o.root.location.x=(-2.2,.05,2.15)[i]-dx*cos(.65);o.root.location.y=(3.0,5.0,7.2)[i]-dx*sin(.65);o.roll(dx)
        for i,(p,j) in enumerate(arms):
            p.rotation_euler.z=.28*sin(t*2.3+i*pi)
            j.rotation_euler.x=.33*sin(t*2.3+i*pi+.7)
        elon.root.location=(-.65+1.25*e,-4.7,0);elon.root.rotation_euler.z=pi/2
        elon.walk_pose(e,1.25,5,gesture=.25*smooth((u-.6)/.35))
        view((.45-.7*e,-12.5,2.8),(0,3.1,1.9),30.5)
        caption("ELECTRIC FUTURE","MODEL S  /  MODEL 3  /  CYBERTRUCK")
    elif scene=="BD11":
        open_door(doors,u/.28)
        q=smooth((u-.12)/.52)
        bot.root.location=(.15,3.7-4.5*q,0)
        bot.pose(walk=.88*sin(pi*clamp((u-.10)/.62)),phase=t*6.0,gesture=.55*smooth((u-.60)/.28),look=.10*sin(t))
        elon.pose(gesture=.28*smooth((u-.60)/.30),look=.2)
        # Full reveal, insert hand/visor close-up, then paired hero frame.
        if u<.43:
            view((.6,-6.6+.35*e,1.62),(.25,1.20,1.65),40)
        elif u<.70:
            view((1.85,-3.2,1.74),(.39,-.80,1.35),51)
        else:
            view((.15,-7.0-.65*e,1.75),(-.28,-.55,1.35),37.5)
        # The physical header already identifies the product in the pair shot.
        header_sign.hide_render=u>=.43
        caption("OPTIMUS","HUMANOID ROBOTICS") if u>=.43 else caption("","")
    elif scene=="BD12":
        elon.pose(gesture=.30*e,look=.1)
        mark.rotation_euler.y=.04*sin(t*2)
        for j,(pos,node) in enumerate(nodes):
            node.scale=(1+.22*sin(t*9+j),)*3
        view((.55,-9.5+.6*e,2.0),(-.12,1.10,2.0),34)
        caption("2023 / X","TWITTER TO X")
    elif scene=="BD13":
        lift=3.4*smooth((u-.63)/.37)
        boost.at(1.8,11,.35+lift);ship.at(1.8,11,.35+boost.h*.74+lift)
        fx.state(u>.51,max(-1,(u-.51)*3.8),(1.8,11),trail=lift>1.0,strength=1.1)
        elon.pose(gesture=.30*smooth(u/.5),look=-.5,reaction=.20*e)
        if u<.30:view((.12,-10.4,1.75),(.05,3.0,3.65),31)
        else:
            v=smooth((u-.30)/.7)
            view((.2,-16-5*v,4.6+6.6*v+lift*.55),(1.8,11,10+4.8*v+lift*.64),30)
        caption("STARSHIP","BEYOND EARTH")
    else:
        elon.pose(gesture=.10+.24*e,look=-.22,reaction=.22*e)
        bot.pose(gesture=.15+.45*e)
        mars.rotation_euler.z=.09*e
        view((.18,-10.4-1.4*e,1.95+.28*e),(0,1.0,3.20+.25*e),31.5)
        caption("THE FUTURE IS UNWRITTEN","A VISION FOR TOMORROW")
    for l,v,offset in car_lights:
        l.location=v.root.location+offset
        l.rotation_euler=(v.root.location+Vector((0,0,.55))-l.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.update()
# Separate typography layer reuses exact camera projection and actor geometry.
# No full scene render when only the speech is requested.
if a.dialogue_only:
    all_cues=json.load(open(os.path.join(R03_DIR,"dialogue_cues_r04.json")))["cues"]
    cue=next(q for q in all_cues if q["scene"]==scene)
    layer=DialogueLayer(S,cam,cue,a.scale,a.out)
    for f in map(int,a.frames.split(",")):
        assert cue["start"]<=f<cue["end"]
        state(f);layer.render(f,elon)
    layer.finish()
    sys.exit(0)
if a.pose_audit_only:
    assert scene=="BD02"
    entries=[]
    for f in map(int,a.frames.split(",")):
        state(f)
        entries.append({"frame":f,"typing_qa":elon.typing_qa})
    with open(os.path.join(a.out,"pose_audit.json"),"w") as fp:
        json.dump({"status":"POSE_CONTACT_PASS_VISUAL_REVIEW_REQUIRED","frames":entries},fp,indent=2)
    sys.exit(0)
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
    result={"frame":f,"file":os.path.basename(path),"bytes":os.path.getsize(path),"render_seconds":round(time.monotonic()-tick,3)}
    if scene=="BD09" and f in (1135,1257,1259):
        vehicles=[lone] if f==1135 else twins
        gaps=[]
        for v in vehicles:
            for leg,foot in v.legs:
                low=min((foot.matrix_world@Vector(p)).z for p in foot.bound_box)
                gaps.append(float(low-.24))
        assert max(abs(x) for x in gaps)<.012,(f,gaps,"Landing contact error")
        result["landing_foot_ground_gap_stage_units"]=gaps
    if scene=="BD02":result["typing_qa"]=elon.typing_qa
    out.append(result)
with open(os.path.join(a.out,"receipt.json"),"w") as f:
    json.dump({"status":"R03_NATIVE_CANDIDATE_NOT_FINAL","scene":scene,"frames":out,"engine":S.render.engine,"version":bpy.app.version_string,"width":S.render.resolution_x*a.scale//100,"height":S.render.resolution_y*a.scale//100,"samples":a.samples,"fps":30},f,indent=2)
