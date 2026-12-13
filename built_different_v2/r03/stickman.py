"""R03 continuous-stroke character master. No exposed mechanical joints.
Original Blender curves driven by deterministic two-link IK and planted-foot trajectories.
Legacy mechanical Optimus is deliberately kept separate.
"""
import os,sys,math
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import *
from models import Actor as MechanicalActor
from mathutils import Vector
from math import sin,cos,pi,sqrt
def ease(x):
    x=clamp(x);return x*x*x*(x*(x*6-15)+10)
def rounded_path(points,radius=.065):
    """Quadratic corner fillets, not splines that overshoot contacts."""
    p=[Vector(q) for q in points]
    out=[p[0]]
    for i in range(1,len(p)-1):
        prev,cur,nxt=p[i-1:i+2];a=prev-cur;b=nxt-cur
        dist=min(radius,a.length*.27,b.length*.27)
        aa=cur+a.normalized()*dist;bb=cur+b.normalized()*dist
        out.append(aa)
        for j in range(1,9):
            t=j/8;out.append(aa*(1-t)**2+2*cur*t*(1-t)+bb*t*t)
    out.append(p[-1]);return out
def joint(a,b,length1,length2,pole):
    """Stable analytical two-bone IK. Clamp unreachable target, never stretch."""
    a,b,pole=Vector(a),Vector(b),Vector(pole)
    delta=b-a;dist=delta.length;axis=delta.normalized() if dist>1e-6 else Vector((0,0,-1))
    reach=max(abs(length1-length2)+.0001,min(length1+length2-.0001,dist))
    target=a+axis*reach
    d=(length1**2-length2**2+reach**2)/(2*reach)
    ortho=pole-axis*pole.dot(axis)
    if ortho.length<.0001:
        ortho=Vector((1,0,0))-axis*axis.x
    if ortho.length<.0001:ortho=Vector((0,1,0))-axis*axis.y
    middle=a+axis*d+ortho.normalized()*sqrt(max(0,length1**2-d*d))
    return middle,target
class Stroke:
    def __init__(self,root,name,point_count,radius,material,cap=False):
        self.radius=radius
        self.data=bpy.data.curves.new(name,"CURVE");self.data.dimensions="3D"
        self.data.resolution_u=16;self.data.bevel_depth=radius;self.data.bevel_resolution=4
        self.data.use_fill_caps=True
        self.spline=self.data.splines.new("POLY");self.spline.points.add(point_count-1)
        self.obj=bpy.data.objects.new(name,self.data);S.collection.objects.link(self.obj);self.obj.parent=root
        self.data.materials.append(material)
        self.endcap=parent(root,sphere(name+" rounded end",(0,0,0),radius,material,segments=16)) if cap else None
    def set(self,path):
        assert len(path)==len(self.spline.points),(len(path),len(self.spline.points))
        for p,q in zip(self.spline.points,path):p.co=(*q,1)
        if self.endcap:self.endcap.location=path[-1]
class Stickman:
    """Exterior: five uninterrupted slim strokes and one spherical head.
    IK control objects are non-rendering. No visible knee/elbow balls, palms or shoe blocks.
    """
    def __init__(self,name,loc=(0,0,0),size=1):
        self.root=empty(name,loc);self.root.scale=(size,)*3
        self.material=mat("R03 neutral white ink",(.94,.95,.97),0,.57,.20)
        self.head=parent(self.root,sphere(name+" simple spherical head",(0,0,1.545),.121,self.material,segments=48))
        self.trunk=Stroke(self.root,name+" continuous spine",20,.021,self.material)
        self.arms={s:Stroke(self.root,name+" continuous arm "+s,11,.0175,self.material,True) for s in ("L","R")}
        self.legs={s:Stroke(self.root,name+" continuous leg and toe "+s,20,.0185,self.material,True) for s in ("L","R")}
        self.controls={}
        for n in ("hip","shoulder","wristL","wristR","ankleL","ankleR"):
            o=empty("IK "+name+" "+n);o.parent=self.root;o.hide_render=True;o.empty_display_size=.04;self.controls[n]=o
        self.root["design"]="R03 continuous round silhouette; hidden analytical IK"
        self.pose()
    @staticmethod
    def feet_for_travel(u,distance,steps):
        """Local ankle coordinates for an alternating foot-locked walk.
        World-space stance positions are exactly constant for every planted interval.
        Root must advance forward by distance*u along its local -Y.
        """
        u=clamp(u);steps=max(1,int(steps));stride=distance/steps
        s=u*steps;k=min(steps-1,int(s));q=clamp(s-k);travel=distance*u
        placed={"L":0.0,"R":0.0}
        for i in range(k):
            placed["L" if i%2==0 else "R"]=min(distance,(i+1.30)*stride)
        moving="L" if k%2==0 else "R"
        dest=min(distance,(k+1.30)*stride)
        foot=placed.copy();foot[moving]=placed[moving]+(dest-placed[moving])*ease(q)
        lift=.080*sin(pi*q)**2
        return {side:(sg*.100,travel-foot[side],.037+(lift if side==moving else 0))
                for side,sg in (("L",-1),("R",1))}
    def walk_pose(self,u,distance,steps=5,gesture=0,look=0):
        u=clamp(u);env=sin(pi*u)**.6
        self.pose(walk=.75*env,phase=u*steps*pi,gesture=gesture,look=look,
                  feet_override=self.feet_for_travel(u,distance,steps))
    def pose(self,walk=0,phase=0,gesture=0,sit=0,look=0,feet_override=None,reaction=0):
        walk=clamp(walk);sit=clamp(sit);g=clamp(gesture);reaction=max(-1,min(1,reaction))
        # Coordinated hip/shoulder motion: restrained, not mechanical.
        hips=Vector((.018*walk*sin(phase),.015*walk,.739-.221*sit-.055*max(0,-reaction)+.014*walk*cos(phase*2)))
        if feet_override is not None:
            # Lower the pelvis when needed so a planted target stays within reach.
            heights=[]
            for side,sg in (("L",-1),("R",1)):
                ank=Vector(feet_override[side]);dx=ank.x-(hips.x+sg*.010);dy=ank.y-hips.y
                heights.append(ank.z+sqrt(max(.035,.727**2-dx*dx-dy*dy)))
            hips.z=min(hips.z,min(heights))
        shoulder=hips+Vector((-.019*walk*sin(phase),-.026-.045*sit+.071*max(0,-reaction),.421-.025*max(0,-reaction)))
        middle=hips.lerp(shoulder,.54)+Vector((-.010*walk*sin(phase),.014,0))
        neck=shoulder+Vector((0,.014*look-.025*reaction,.146))
        hc=neck+Vector((0,.038*look+.026*reaction,.119))
        self.head.location=hc
        self.trunk.set(rounded_path([hips,middle,shoulder,neck],.09))
        self.controls["hip"].location=hips;self.controls["shoulder"].location=shoulder
        for side,sign in (("L",-1),("R",1)):
            if feet_override is not None:
                ankle=Vector(feet_override[side])
            else:
                y=walk*.14*sin(phase+(0 if sign<0 else pi))-.21*sit
                lift=walk*.065*max(0,cos(phase+(0 if sign<0 else pi)))
                ankle=Vector((sign*(.105+.040*g),y,.037+lift))
            # Connected silhouette at the pelvis; two anatomically constrained legs.
            hip=hips+Vector((sign*.010,0,0))
            knee,ankle=joint(hip,ankle,.355,.375,(sign*.11,-1,.02))
            toe=ankle+Vector((sign*.015,-.108,-.015))
            self.legs[side].set(rounded_path([hip,knee,ankle,toe],.056))
            self.controls["ankle"+side].location=ankle
            sh=shoulder+Vector((sign*.012,0,0))
            swing=.13*walk*sin(phase+(0 if sign<0 else pi))
            wrist=sh+Vector((sign*.145,-.012+swing,-.465))
            if sit:
                wrist=Vector((sign*.178,-.50,.986+.006*sin(phase*4+sign)))
            elif sign>0 and g:
                wrist=wrist.lerp(sh+Vector((.459,-.045,.112)),g)
            elif reaction<0:
                wrist+=Vector((sign*.03,.04,-.007))*abs(reaction)
            if reaction>.4:
                wrist=wrist.lerp(sh+Vector((sign*.30,-.08,.345)),ease((reaction-.4)/.6))
            elbow,wrist=joint(sh,wrist,.266,.251,(sign*.90,.25,-.16))
            self.arms[side].set(rounded_path([sh,elbow,wrist],.069))
            self.controls["wrist"+side].location=wrist
def Actor(name,loc=(0,0,0),size=1,robot=False):
    if robot:return MechanicalActor(name,loc,size,True)
    return Stickman(name,loc,size)
