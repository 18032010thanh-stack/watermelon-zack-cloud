"""Original editable Blender geometry for the approved BUILT DIFFERENT V2.
Research-only references are in production_spec.json; no downloaded geometry/images.
All dimensions below are artistic stage units; vehicle silhouette ratios are preserved.
"""
import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","from_code_to_mars"))
from native_scene_core import *
from mathutils import Quaternion
def clamp(x):return max(0,min(1,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def parent(root,o):o.parent=root;return o
def group(n,loc,objs=()):
    root=empty(n)
    for o in objs:o.parent=root
    root.location=loc
    return root
def visibility(root,on):
    root.hide_render=not on
    for o in root.children_recursive:o.hide_render=not on
silver=mat("Brushed stainless steel",(.62,.69,.75),.80,.29)
glossblack=mat("Robot visor black",(.009,.014,.020),.28,.15)
robot_white=mat("Optimus white molded shell",(.83,.86,.89),.12,.30)
robot_joint=mat("Exposed graphite actuators",(.042,.050,.063),.55,.31)
cyan=mat("Cool indicator",(.025,.55,.85),0,.32,2.2)
paintred=mat("Deep metallic red",(.48,.012,.026),.42,.23)
paintwhite=mat("Pearl automotive white",(.81,.85,.89),.30,.22)
glass=mat("Tinted panoramic glass",(.018,.035,.052),.55,.13)
rubber=mat("Rubber",(.009,.01,.013),0,.76)
wheelmetal=mat("Machined alloy",(.35,.40,.46),.74,.27)
hotwhite=mat("Headlight",(.78,.87,1),0,.28,4)
taillight=mat("Red light strip",(.78,.012,.022),0,.30,3)
def mesh(n,vs,faces,m,bevel=0,smooth_faces=False):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],faces);me.update()
    o=bpy.data.objects.new(n,me);S.collection.objects.link(o);attach(o,m)
    if smooth_faces:
        for f in me.polygons:f.use_smooth=True
    if bevel:
        mod=o.modifiers.new("Manufactured edge radii","BEVEL");mod.width=bevel;mod.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def plate(n,pts,depth,material):
    # Extruded outline in X/Z, front facing -Y.
    vs=[(x,y,z) for y in (-depth/2,depth/2) for x,z in pts];N=len(pts)
    fs=[tuple(reversed(range(N))),tuple(range(N,2*N))]
    fs.extend((i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N))
    return mesh(n,vs,fs,material,.003)
def tesla_mark(root,loc,size=.3,material=textmat):
    # Hand-built stylized T identifier, not a copied official vector file.
    pieces=[plate("T tapered stem",[(-.12,.17),(.12,.17),(.035,-.34),(0,-.49),(-.035,-.34)],.012,material),
            plate("T arched top",[(-.38,.24),(-.30,.35),(-.13,.42),(0,.43),(.13,.42),(.30,.35),(.38,.24),(.29,.17),(.11,.23),(0,.26),(-.11,.23),(-.29,.17)],.012,material)]
    q=group("Stylized Tesla T",loc,pieces);q.scale=(size,)*3;q.parent=root;return q
def x_mark(loc,size=1,material=textmat):
    # Editorial geometric reconstruction of the outlined diagonal seen in
    # the 2023 mark. No external SVG or texture embedded.
    outlines=[
      [(-.53,.50),(-.31,.50),(.53,-.50),(.40,-.50),(-.47,.40),(-.36,.40)],
      [(-.53,.50),(-.43,.50),(.40,-.50),(.25,-.50)],
      [(-.53,.50),(-.31,.50),(-.23,.40),(-.46,.40)],
      [(.25,-.50),(.53,-.50),(.44,-.40),(.17,-.40)],
      [(.31,.50),(.45,.50),(-.39,-.50),(-.53,-.50)]
    ]
    # Separate the open ribbon from the reverse diagonal at the crossing.
    a=plate("X ribbon left edge",[(-.53,.50),(-.43,.50),(.36,-.50),(.25,-.50)],.025,material)
    b=plate("X ribbon right edge",[(-.31,.50),(-.20,.50),(.55,-.50),(.44,-.50)],.025,material)
    c=plate("X ribbon top",[(-.53,.50),(-.20,.50),(-.28,.40),(-.45,.40)],.025,material)
    d=plate("X ribbon base",[(.25,-.50),(.55,-.50),(.47,-.40),(.17,-.40)],.025,material)
    e=plate("X reverse upper stroke",[(.34,.50),(.47,.50),(.06,.02),(-.02,.12)],.025,material)
    f=plate("X reverse lower stroke",[(-.07,-.06),(-.16,.04),(-.54,-.50),(-.40,-.50)],.025,material)
    q=group("X editorial 2023 identification",loc,[a,b,c,d,e,f]);q.scale=(size,)*3;return q
def label(root,n,text,xyz,size,material=black,rotation=None):
    o=worldtext(n,text,xyz,size,material);o.parent=root
    if rotation is not None:o.rotation_euler=rotation
    return o
def segment(n,r,m,robot=False):
    o=cyl(n,(0,0,0),r,1,m,20)
    if robot:
        o.modifiers.new("Mechanical edge radius","BEVEL").width=.018
    return o
def align_segment(o,a,b):
    a,b=Vector(a),Vector(b);d=b-a;o.location=(a+b)*.5
    o.rotation_mode="QUATERNION";o.rotation_quaternion=d.to_track_quat("Z","Y")
    o.scale.z=max(.001,d.length)
class Actor:
    """Native editable segment rig; foot/hand targets solved analytically per shot."""
    def __init__(self,name,loc=(0,0,0),size=1,robot=False):
        self.root=empty(name,loc);self.root.scale=(size,)*3;self.robot=robot
        self.shell=robot_white if robot else white
        self.parts={};self.joints={}
        widths={"trunk":.039,"neck":.035,"thigh":.034,"shin":.031,"upper":.030,"fore":.028}
        for n,r in widths.items():
            if robot:r={"trunk":.135,"neck":.049,"thigh":.088,"shin":.065,"upper":.064,"fore":.055}[n]
            else:r*=.65
            for side in ("",) if n in ("trunk","neck") else ("L","R"):
                k=n+side
                o=segment(name+" "+k,r,self.shell,robot);parent(self.root,o);self.parts[k]=o
        for side in ("L","R"):
            for n,r in (("hip",.05),("knee",.04),("ankle",.032),("shoulder",.05),("elbow",.04),("wrist",.03)):
                if robot:r*=1.6
                else:r*=.56
                self.joints[n+side]=parent(self.root,sphere(name+" "+n+side,(0,0,0),r,robot_joint if robot else white,segments=16))
        self.head=parent(self.root,sphere(name+" head",(0,0,1.59),.143 if robot else .126,glossblack if robot else white,scale=(.85,.80,1.15) if robot else (1,1,1),segments=32))
        self.feet={};self.hands={}
        for side in ("L","R"):
            self.feet[side]=parent(self.root,cube(name+" shoe "+side,(0,0,0),(.16,.27,.09) if robot else (.068,.14,.043),robot_joint if robot else white,.019))
            hand=empty(name+" hand "+side);hand.parent=self.root
            parent(hand,cube("Palm",(0,0,-.04),(.09,.052,.10) if robot else (.037,.032,.055),robot_white if robot else white,.013))
            if robot:
                for i in range(4):
                    x=-.033+i*.022
                    for j in range(3):
                        parent(hand,cube("Finger phalanx",(x,-.003,-.103-j*.026),(.016,.021,.025),robot_joint if j==1 else robot_white,.004))
                thumb=rod("Articulated thumb",(.045,0,-.035),(.071,-.01,-.105),.012,robot_white);parent(hand,thumb)
            self.hands[side]=hand
        if robot:
            self.chest=parent(self.root,sphere("White upper chest shell",(0,0,1.22),1,robot_white,scale=(.224,.126,.224),segments=32))
            self.belly=parent(self.root,sphere("Black lower torso shell",(0,0,1.02),1,robot_joint,scale=(.166,.108,.122),segments=24))
            self.pelvis=parent(self.root,cube("Exposed pelvic actuator",(0,0,.84),(.32,.17,.12),robot_joint,.028))
            self.visor_rim=parent(self.root,sphere("Subtle cyan visor perimeter",(0,-.018,1.59),.145,cyan,scale=(.88,.78,1.16),segments=32))
            self.head.location.y=-.035
            self.chest_mark=label(self.root,"Robot chest branding","T E S L A",(0,-.126,1.26),.037,black)
        self.pose()
    def pose(self,walk=0,phase=0,gesture=0,sit=0,look=0,feet_override=None):
        # Local forward = -Y. Stable planted foot during stance is maintained by
        # translating the local ankle back at the same speed as root advances.
        sit=clamp(sit);walk=clamp(walk);g=clamp(gesture)
        hip=Vector((0,0,.81-.28*sit+.015*walk*cos(phase*2)))
        sh=hip+Vector((0,-.045*sit,.43))
        neck=sh+Vector((0,-.015,.17))
        head=neck+Vector((0,-.023*sin(look),.16))
        align_segment(self.parts["trunk"],hip,sh)
        align_segment(self.parts["neck"],sh,neck)
        self.head.location=head+Vector((0,-.032 if self.robot else 0,0));self.head.rotation_euler.x=look*.25
        if self.robot:
            self.chest.location=hip+Vector((0,0,.40));self.belly.location=hip+Vector((0,0,.20));self.pelvis.location=hip+Vector((0,0,.025))
            self.visor_rim.location=head+Vector((0,-.008,0));self.chest_mark.location=hip+Vector((0,-.126,.44))
        for side,sign in (("L",-1),("R",1)):
            q=(phase/(2*pi)+(0 if sign<0 else .5))%1
            if q<.6:
                y=walk*(-.23+.46*q/.6);lift=0
            else:
                k=(q-.6)/.4;y=walk*(.23-.46*smooth(k));lift=.11*walk*sin(pi*k)
            ankle=Vector((sign*.14,y-.16*sit,.067+lift))
            if feet_override is not None:ankle=Vector(feet_override[side])
            h=hip+Vector((sign*.09,0,0))
            # Knee flexes forward toward the line of travel; seat mode bends more.
            d=ankle-h;L=d.length
            mid=(h+ankle)*.5
            kdir=Vector((0,-1,0));kdir-=d.normalized()*kdir.dot(d.normalized())
            if kdir.length<.001:kdir=Vector((0,-1,0))
            knee=mid+kdir.normalized()*math.sqrt(max(.0025,.39**2-(L*.5)**2))
            for name,a,b in (("thigh",h,knee),("shin",knee,ankle)):
                align_segment(self.parts[name+side],a,b)
            self.feet[side].location=ankle+Vector((0,-.042,-.034))
            self.feet[side].rotation_euler.x=-.15*lift
            shoulder=sh+Vector((sign*(.19 if self.robot else .065),0,0))
            arm_y=.19*walk*sin(phase+(0 if sign<0 else pi))
            elbow=shoulder+Vector((sign*.17,arm_y,-.23))
            wrist=elbow+Vector((sign*.05,arm_y*.65,-.24))
            if sit:
                elbow=shoulder+Vector((sign*.16,-.12,-.21))
                wrist=Vector((sign*.18,-.48,.974+.012*sin(phase*5+sign)))
            elif sign>0 and g:
                elbow=elbow.lerp(shoulder+Vector((.23,-.04,.06)),g)
                wrist=wrist.lerp(shoulder+Vector((.42,-.11,.23)),g)
            for name,a,b in (("upper",shoulder,elbow),("fore",elbow,wrist)):
                align_segment(self.parts[name+side],a,b)
            hand=self.hands[side];hand.location=wrist
            hand.rotation_euler=(Vector(elbow)-wrist).to_track_quat("Z","Y").to_euler()
            for n,p in (("hip",h),("knee",knee),("ankle",ankle),("shoulder",shoulder),("elbow",elbow),("wrist",wrist)):
                self.joints[n+side].location=p
class Vehicle:
    def __init__(self,kind,loc=(0,0,0),scale=1):
        self.root=empty(kind,loc);self.root.scale=(scale,)*3;self.kind=kind;self.legs=[];self.fins=[]
        add=lambda o:parent(self.root,o)
        # Distinct family silhouettes, normalized for an editorial stage.
        if kind=="Falcon 1":
            h,r=11.8,.48;self.h=h;self.r=r
            add(lathe("Falcon 1 white first stage",[(0,.39),(.15,r),(7.25,r),(7.38,r)],shell))
            add(lathe("Characteristic broad dark interstage",[(7.38,r),(9.03,r)],black))
            add(lathe("Upper white stage and ogive",[(9.03,r),(10.3,r),(10.68,.43),(11.18,.29),(11.57,.12),(11.8,.004)],shell))
            add(lathe("Single engine bell",[(-.27,.24),(-.14,.18),(.08,.11)],steel))
            label(self.root,"SPACEX side identification","SPACEX",(0,-r-.009,6.1),.21,black)
            label(self.root,"Falcon 1 identifier","FALCON 1",(0,-r-.009,5.7),.105,black)
        elif kind in ("Falcon 9","Falcon booster","Heavy core","Heavy side"):
            booster=kind in ("Falcon booster","Heavy side")
            h=15.2 if booster else 20.0;r=.55;self.h=h;self.r=r
            add(lathe("Long white lower core",[(0,.47),(.16,r),(13.75,r)],shell))
            add(lathe("Black interstage collar",[(13.75,r),(15.05,r)],black))
            if not booster:
                add(lathe("White second stage and payload fairing",[(15.05,r),(16.1,r),(16.3,.73),(17.7,.73),(18.7,.57),(19.6,.27),(20,0.008)],shell))
            elif kind=="Heavy side":
                add(lathe("Side core aerodynamic cone",[(15.05,r),(15.5,r),(16.1,.32),(16.75,.008)],shell));self.h=16.75
            else:add(lathe("Recovered booster open collar",[(15.05,r),(15.2,r*.93)],black))
            # Nine nozzle silhouettes; no engineering instructions or internal machinery.
            for i in range(9):
                ang=i*pi/4;xx=0 if i==8 else .32*cos(ang);yy=0 if i==8 else .32*sin(ang)
                o=lathe("Merlin bell silhouette",[(-.20,.12),(-.10,.095),(.05,.06)],steel,24);o.location=(xx,yy,0);add(o)
            for i in range(4):
                ang=i*pi/2
                fin=empty("Grid fin assembly");fin.parent=self.root;fin.location=(cos(ang)*(r+.035),sin(ang)*(r+.035),13.6);fin.rotation_euler.z=ang
                for j in range(5):
                    parent(fin,cube("Fin lattice longitudinal",(.13,-.21+j*.105,0),(.29,.018,.38),black))
                    parent(fin,cube("Fin lattice transverse",(.13,0,-.18+j*.09),(.29,.45,.014),black))
                self.fins.append(fin)
                leg=empty("Landing leg hinge");leg.parent=self.root;leg.location=(cos(ang)*r,sin(ang)*r,1.45);leg.rotation_euler.z=ang
                parent(leg,rod("Carbon landing leg",(0,0,0),(0,0,-1.92),.067,black))
                parent(leg,rod("White outer landing leg cover",(0,0,-.14),(0,0,-1.68),.095,shell))
                foot=parent(leg,cube("Landing pad foot",(0,0,-1.92),(.35,.27,.09),black,.035))
                self.legs.append((leg,foot))
            self.deploy(0)
            label(self.root,"Rocket SPACEX marking","SPACEX",(0,-r-.009,8.8),.25,black)
            label(self.root,"Rocket family marking",kind.upper(),(0,-r-.009,8.3),.12,black)
        elif kind=="Starship":
            r=1.10;h=12.0;self.h=h;self.r=r
            add(lathe("Starship stainless steel hull",[(0,r),(.3,r),(8.3,r),(9.6,.97),(10.7,.61),(11.55,.21),(12,.008)],silver))
            # Black thermal-protection half-shell geometry, not texture projection.
            vs=[];fs=[]
            for z,rr in [(0,r+.008),(8.3,r+.008),(9.6,.98),(10.7,.62),(11.55,.22)]:
                for j in range(33):
                    an=pi*.02+j*pi*.96/32;vs.append((rr*cos(an),-rr*sin(an),z))
            for k in range(4):
                for j in range(32):fs.append((k*33+j,k*33+j+1,(k+1)*33+j+1,(k+1)*33+j))
            add(mesh("Dark tile-side heat shield",vs,fs,black,smooth_faces=True))
            for z,w,l in [(1.1,1.05,2.9),(8.7,.63,1.36)]:
                for sign in (-1,1):
                    o=plate("Aerodynamic flap",[(0,-l*.5),(sign*w,-l*.39),(sign*w*.75,l*.27),(0,l*.5)],.12,silver);o.location=(sign*r*.94,0,z);add(o)
            label(self.root,"STARSHIP marking","STARSHIP",(0,-r-.025,5.8),.32,textmat)
        elif kind=="Super Heavy":
            self.h=16.6;self.r=1.1
            add(lathe("Super Heavy stainless booster",[(0,1.06),(.5,1.1),(16.25,1.1),(16.6,1.06)],silver))
            for z in [1.1,5.0,9.3,13.5,16.1]:add(cyl("Steel weld seam",(0,0,z),1.103,.022,steel))
            for i in range(4):
                ang=i*pi/2
                q=cube("Booster grid fin",(cos(ang)*1.22,sin(ang)*1.22,15.7),(.78,.13,.57),steel,.02);q.rotation_euler.z=ang;add(q)
            label(self.root,"Super Heavy marking","SPACEX",(0,-1.112,8),.45,black)
        else:raise ValueError(kind)
    def deploy(self,a):
        a=smooth(a)
        for leg,foot in self.legs:
            leg.rotation_euler.y=-pi+.04+(pi-.04-.72)*a
            foot.rotation_euler.y=-leg.rotation_euler.y
    def at(self,x,y,z):self.root.location=(x,y,z)
def car_loft(n,sections,material,rounded=True):
    vs=[];fs=[]
    # Sections: longitudinal X, half-width, lower sill, shoulder, bonnet/roof.
    for x,w,bottom,shoulder,top in sections:
        vs.extend([(x,-w*.80,bottom),(x,-w,shoulder*.72),(x,-w*.93,shoulder),(x,-w*.54,top),(x,w*.54,top),(x,w*.93,shoulder),(x,w,shoulder*.72),(x,w*.8,bottom)])
    for i in range(len(sections)-1):
        for k in range(8):fs.append((i*8+k,i*8+(k+1)%8,(i+1)*8+(k+1)%8,(i+1)*8+k))
    fs.extend([tuple(reversed(range(8))),tuple(range((len(sections)-1)*8,len(sections)*8))])
    return mesh(n,vs,fs,material,.028 if rounded else .014,rounded)
class Car:
    """Recognizable silhouettes, original simplified exterior models, no third-party CAD."""
    def __init__(self,kind,loc=(0,0,0),scale=1):
        self.root=empty(kind,loc);self.root.scale=(scale,)*3;self.kind=kind
        self.wheels=[];add=lambda o:parent(self.root,o)
        if kind=="Roadster":
            L=2.0;W=.85;wr=.34;ax=1.22
            body=[(-2,.36,.26,.40,.46),(-1.83,.67,.25,.52,.55),(-1.3,.85,.26,.73,.77),(-.72,.81,.24,.60,.63),(-.28,.78,.24,.58,.62),(.62,.83,.24,.60,.65),(1.26,.85,.26,.72,.76),(1.78,.69,.26,.60,.66),(2,.47,.29,.47,.53)]
            body_mesh=add(car_loft("Roadster contoured body",body,paintred))
            # Open cockpit and tilted windshield; separate dark glass.
            add(cube("Open two-seat cockpit",(.02,0,.68),(1.05,1.12,.12),black,.07))
            for yy in (-.28,.28):add(cube("Sport bucket seat",(.26,yy,.81),(.35,.37,.33),black,.075))
            # Thin slanted windshield shell, rather than a filled glass block.
            ws=[(-.83,-.63,.73),(-.83,.63,.73),(-.40,.51,1.12),(-.40,-.51,1.12)]
            add(mesh("Raked windshield",ws,[(0,1,2,3)],glass))
            for sy in (-1,1):
                add(rod("Windshield A-pillar",(-.83,sy*.63,.73),(-.40,sy*.51,1.12),.029,black))
                add(rod("Side mirror stem",(-.52,sy*.66,.78),(-.52,sy*.91,.86),.024,black))
                add(sphere("Body color mirror",(-.52,sy*.94,.86),1,paintred,scale=(.15,.105,.075),segments=20))
                add(rod("Door seam",(-.57,sy*.813,.56),(.61,sy*.825,.55),.011,black))
                add(cube("Door handle",(.49,sy*.825,.63),(.16,.021,.034),black,.012))
            add(rod("Windshield upper crossbar",(-.40,-.51,1.12),(-.40,.51,1.12),.026,black))
            add(cube("Dark lower air intake",(-1.975,0,.365),(.043,.67,.145),black,.028))
            for sy in (-1,1):
                add(cube("Side intake",(.72,sy*.826,.42),(.22,.024,.12),black,.035))
            add(cube("Rear deck spoiler",(1.79,0,.67),(.14,1.17,.045),paintred,.023))
            for yy in (-.52,.52):
                o=add(sphere("Swept headlamp lens",(-1.73,yy,.555),1,hotwhite,scale=(.22,.13,.045),segments=24));o.rotation_euler.y=-.13
                add(sphere("Dark headlamp surround",(-1.69,yy,.53),1,black,scale=(.23,.145,.028),segments=24))
                add(cube("Rear black lamp housing",(1.93,yy,.53),(.04,.30,.135),black,.04))
                for zoff in (-.058,.058):
                    lamp=add(cyl("Circular rear lamp",(1.961,yy+zoff,.532),.050,.02,taillight,24));lamp.rotation_euler.y=pi/2
            label(self.root,"Roadster rear lettering","T E S L A",(1.965,0,.53),.084,textmat,rotation=(pi/2,0,pi/2))
        elif kind in ("Model S","Model 3"):
            L=2.38 if kind=="Model S" else 2.25;W=.93;wr=.35;ax=1.38
            paint=paintred if kind=="Model S" else paintwhite
            body=[(-L,.46,.24,.44,.52),(-L+.22,.83,.23,.58,.68),(-1.38,.94,.23,.72,.79),(-.65,.91,.24,.77,.79),(.68,.92,.24,.77,.80),(1.38,.93,.24,.70,.75),(L-.19,.79,.24,.59,.66),(L,.52,.27,.49,.55)]
            body_mesh=add(car_loft(kind+" lower body",body,paint))
            cabin=[(-1.05,.61,.77,.82,.83),(-.72,.75,.78,1.06,1.17),(-.25,.77,.79,1.27,1.32),(.49,.75,.79,1.25,1.30),(1.06,.61,.78,.92,1.02),(1.34,.50,.75,.76,.80)]
            add(car_loft(kind+" glass cabin",cabin,glass))
            for y in (-.61,.61):
                add(cube("Slim headlamp",(-L+.12,y,.62),(.15,.28,.055),hotwhite,.02))
                add(cube("Slim taillamp",(L-.08,y,.63),(.06,.30,.065),taillight,.015))
            add(cube("Glass roof longitudinal edge",(0,0,1.27),(1.32,.10,.038),paint,.015))
        elif kind=="Cybertruck":
            L=2.82;W=1.0;wr=.42;ax=1.65
            body=[(-L,.75,.27,.63,.69),(-2.49,1.02,.27,.80,.88),(-1.05,1.03,.28,.96,1.0),(.02,1.02,.28,1.55,1.61),(1.52,1.01,.28,1.11,1.16),(L, .95,.29,.82,.89)]
            body_mesh=add(car_loft("Cybertruck angular stainless body",body,silver,False))
            cab=[(-1.66,.78,.96,.97,1.00),(-.11,.85,1.02,1.52,1.57),(.62,.83,1.01,1.35,1.40),(1.12,.81,1.01,1.18,1.23)]
            add(car_loft("Angular windshield and side glass",cab,glass,False))
            add(cube("Cybertruck continuous front lightbar",(-L-.01,0,.63),(.027,1.49,.052),hotwhite,.007))
            add(cube("Cybertruck rear lightbar",(L+.008,0,.81),(.027,1.64,.055),taillight,.007))
        else:raise ValueError(kind)
        # Real wheel arch openings; temporary cutters are removed.
        bpy.context.view_layer.update()
        for xx in (-ax,ax):
            for sy in (-1,1):
                cutter=parent(self.root,cyl("Temporary wheel arch cutter",(xx,sy*W,wr),wr*1.11,.77,None,48))
                cutter.rotation_euler.x=pi/2
                bpy.context.view_layer.update()
                mod=body_mesh.modifiers.new("Physical wheel arch","BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
                bpy.context.view_layer.objects.active=body_mesh
                bpy.ops.object.modifier_apply(modifier=mod.name)
                bpy.data.objects.remove(cutter,do_unlink=True)
        self.wheel_radius=wr
        for xx in (-ax,ax):
            for sg in (-1,1):
                w=empty("Rolling wheel");w.parent=self.root;w.location=(xx,sg*W,wr)
                o=cyl("Tire",(0,0,0),wr,.22,rubber,48);o.rotation_euler.x=pi/2;parent(w,o)
                o=cyl("Wheel alloy disc",(0,sg*.125,0),wr*.69,.045,wheelmetal,48);o.rotation_euler.x=pi/2;parent(w,o)
                for j in range(7):
                    ang=j*2*pi/7
                    o=rod("Alloy spoke",(0,sg*.155,0),(cos(ang)*wr*.55,sg*.155,sin(ang)*wr*.55),.023,wheelmetal);parent(w,o)
                self.wheels.append(w)
        # Small identification at the nose; do not imply sponsored production.
        mark=label(self.root,"Tesla nose identification","T",(-L-.01,0,.52 if kind!="Cybertruck" else .72),.075,textmat,rotation=(pi/2,0,-pi/2))
    def roll(self,distance):
        for w in self.wheels:w.rotation_euler.y=distance/self.wheel_radius
def industrial_stage():
    sky();city()
    # Lower moon and strengthen physical reflected environment.
    moon=bpy.data.objects.get("Textured moon")
    if moon:moon.location.z=9.8
    cube("Wet mirror concrete",(0,0,-.12),(220,220,.24),floor)
    floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.083
    area("Cold soft key",(-6,-9,12),(0,0,3),1700,(.64,.76,1),9)
    area("Industrial rim",(7,7,12),(0,0,4),2000,(.55,.69,1),8)
    area("Warm practical",(-6,-1,5),(0,0,1),450,(1,.58,.29),4)
    d=bpy.data.lights.new("Moon directional fill","SUN");d.energy=.46;d.color=(.73,.82,1);d.angle=.18
    o=bpy.data.objects.new("Moon directional fill",d);S.collection.objects.link(o);o.rotation_euler=Vector((.3,.55,-1)).to_track_quat("-Z","Y").to_euler()
    for x in (-9,9):
        rod("Floodlight mast",(x,5,0),(x,5,5),.055,steel)
        cube("Floodlight bank",(x,4.94,5),(.75,.20,.17),lit,.025)
        area("Practical cool beam",(x,4.8,4.9),(x*.4,0,0),300,(.70,.80,1),3)
def launch_pad(x,y,w=5):
    cube("Launch apron",(x,y,.12),(w,4,.24),steel,.035)
    for i in range(int(w/.34)):
        cube("Yellow safety marking",(x-w/2+.18+i*.34,y-1.88,.25),(.16,.20,.024),amber)
    for dx in (-w*.39,w*.39):
        cube("Pad service cabinet",(x+dx,y+1.2,.39),(.53,.58,.77),steel,.04)
        cube("Control indicator",(x+dx,y+.899,.49),(.18,.025,.13),lit)
class Plume:
    """Continuous emission and bounded procedural vapor. No stateful simulation."""
    def __init__(self,vehicle):
        self.v=vehicle
        r=vehicle.r*.57
        self.outer=parent(vehicle.root,lathe("Orange plume",[(-4.0,0),(-3.1,r*.40),(-1.25,r),(-.25,r*.76)],flame,32))
        self.inner=parent(vehicle.root,lathe("White flame core",[(-2.45,0),(-1.5,r*.52),(-.3,r*.50)],inner,24))
        self.light=point("Exhaust bounce",(0,0,0),0,(1,.29,.065),1.2)
        m=bpy.data.materials.new("Procedural smoke soft edges");m.use_nodes=True;t=m.node_tree;t.nodes.clear()
        tc=t.nodes.new("ShaderNodeTexCoord");dist=t.nodes.new("ShaderNodeVectorMath");dist.operation="DISTANCE";dist.inputs[1].default_value=(.5,.5,.5);t.links.new(tc.outputs["Generated"],dist.inputs[0])
        fade=t.nodes.new("ShaderNodeMapRange");fade.inputs["From Min"].default_value=.10;fade.inputs["From Max"].default_value=.50;fade.inputs["To Min"].default_value=1.8;fade.inputs["To Max"].default_value=0;t.links.new(dist.outputs["Value"],fade.inputs[0])
        noise=t.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=4.6;noise.inputs["Detail"].default_value=2.4;t.links.new(tc.outputs["Generated"],noise.inputs["Vector"])
        mult=t.nodes.new("ShaderNodeMath");mult.operation="MULTIPLY";t.links.new(fade.outputs[0],mult.inputs[0]);t.links.new(noise.outputs["Fac"],mult.inputs[1])
        pv=t.nodes.new("ShaderNodeVolumePrincipled");pv.inputs["Color"].default_value=(.64,.66,.70,1);t.links.new(mult.outputs[0],pv.inputs["Density"])
        out=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(pv.outputs[0],out.inputs["Volume"])
        self.smoke=[sphere("Bounded pad smoke "+str(i),(0,0,-30),1,m,segments=16) for i in range(10)]
        self.trail=sphere("Continuous vapor column",(0,0,-20),1,m,segments=24)
    def state(self,on,age,ground,trail=False,strength=1):
        self.outer.hide_render=self.inner.hide_render=not on
        self.outer.scale=(strength,strength,max(.12,strength*(.88+.10*sin(age*22))))
        self.inner.scale=self.outer.scale
        self.light.location=self.v.root.location+Vector((0,0,-.25));self.light.data.energy=3200*strength if on else 0
        for i,o in enumerate(self.smoke):
            q=age-i*.067
            o.hide_render=q<=0
            if q<=0:continue
            r=.49+.22*min(3.8,q);drift=.2+min(3.8,q*.95)
            o.location=(ground[0]+cos(i*2.399)*drift,ground[1]+sin(i*2.399)*drift*.66,.32+.12*min(4,q))
            o.scale=(r*1.4,r,r*.67)
        h=max(.1,self.v.root.location.z-.5)
        self.trail.hide_render=not trail or h<1.25
        self.trail.location=(self.v.root.location.x,ground[1],.35+h*.5)
        self.trail.scale=(self.v.r*.7,self.v.r*.7,h*.63)
