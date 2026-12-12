"""Source-constrained planar rig recovery, not a claim to recover the original rig.
42 visually digitized pose samples from the approved EP01 MP4. All coordinates in
nominal source pixels at 40px head diameter. Occluded joints are estimates.
No images/video textures are used in rendering."""
import math,json
from pathlib import Path
from mathutils import Vector,Matrix
import bpy
D=Path(__file__).resolve().parent
GAITS=json.loads((D/'gait_data.json').read_text())
H=218.0
COLORS=['#FFFFFF','#DA1452','#3F7FE9','#F6C93A']
FAR=['#858585','#8A1037','#28518E','#A08327']
BONE_NAMES=['torso','head','upper_arm.near','forearm.near','upper_arm.far','forearm.far','thigh.near','shin.near','thigh.far','shin.far']
PARENTS=[None,'torso','torso','upper_arm.near','torso','upper_arm.far','torso','thigh.near','torso','thigh.far']
# Stance start/length, in source frame phase. These are reconstructed contact
# intervals, not asserted to be exact source touchdown frames.
STANCE=[[(0,9),(16,9)],[(12,9),(27,9)],[(0,9),(15,9)],[(20,10),(2,10)]]
def V(a):return Vector(a)
def vec(deg,l):
    a=math.radians(deg);return V((math.cos(a)*l,math.sin(a)*l))
def dangle(a,b):return (b-a+180)%360-180
def mix(a,b,t):return a+(b-a)*t
def pose_keys(g,frame):
    phase=frame%g['period'];keys=g['keys'];n=len(keys)
    j=min(int(phase/3),n-1);k=(j+1)%n;span=3 if k else g['period']-3*j
    t=(phase-j*3)/max(1,span)
    # angle interpolation follows source key samples at 20Hz, not a sine gait.
    return [mix(keys[j][i],keys[k][i],t) if i<2 else keys[j][i]+dangle(keys[j][i],keys[k][i])*t for i in range(11)]
def lengths(g):
    t,u,f,l,s=g['lengths'];head=sorted(math.hypot(k[0],k[1]) for k in g['keys'])[len(g['keys'])//2]
    return [t,head,u,f,u,f,l,s,l,s]
def raw_pose(g,frame):
    a=pose_keys(g,frame);ls=lengths(g);hip=V((0,0));shoulder=-vec(a[2],ls[0])
    head=shoulder+V((-a[0],a[1])).normalized()*ls[1]
    en=shoulder+vec(a[3],ls[2]);wn=en+vec(a[4],ls[3])
    ef=shoulder+vec(a[5],ls[4]);wf=ef+vec(a[6],ls[5])
    kn=vec(a[7],ls[6]);an=kn+vec(a[8],ls[7])
    kf=vec(a[9],ls[8]);af=kf+vec(a[10],ls[9])
    return [(hip,shoulder),(shoulder,head),(shoulder,en),(en,wn),(shoulder,ef),(ef,wf),(hip,kn),(kn,an),(hip,kf),(kf,af)]
def ik(a,b,l1,l2,bend):
    v=b-a;d=v.length
    if d<1e-6:v=V((0,-1));d=1
    d2=max(abs(l1-l2)+.01,min(l1+l2-.01,d));u=v.normalized()
    x=(l1*l1-l2*l2+d2*d2)/(2*d2);y=math.sqrt(max(0,l1*l1-x*x))*bend
    return a+u*x+V((-u.y,u.x))*y,a+u*d2
def contact_pose(i,frame):
    g=GAITS[i];p=raw_pose(g,frame);ls=lengths(g)
    speed=g['speed_Hps']*H/60;phase=frame%g['period']
    h=4.25-min(p[7][1].y,p[9][1].y)
    contacts=[]
    # constrain planted foot to a fixed world position for each stance interval
    for k,(start,duration) in enumerate(STANCE[i]):
        age=(phase-start)%g['period']
        if age<=duration:
            j=7+2*k;initial=raw_pose(g,start)[j][1].x
            tx=initial-speed*age
            lim=math.sqrt(max(1,(ls[j-1]+ls[j]-.1)**2-tx*tx))+4.25
            h=min(h,lim)
            contacts.append((k,tx,age))
    # Avoid forcing every frame onto the floor: slight source-like flight between
    # the reconstructed stance intervals. Contact targets remain exact.
    if not contacts:h+=3.0+3.0*math.sin(math.pi*phase/g['period'])**2
    for k,tx,age in contacts:
        j=7+2*k
        target=V((tx,4.25-h))
        # Knee bends toward the forward side for this side-view rig.
        knee,ankle=ik(V((0,0)),target,ls[j-1],ls[j],1)
        p[j-1]=(V((0,0)),knee);p[j]=(knee,ankle)
    # Do not allow the swing foot to intersect the surface.
    for k in range(2):
        j=7+2*k
        if p[j][1].y+h<4.25-1e-4:
            knee,ankle=ik(V((0,0)),V((p[j][1].x,4.25-h)),ls[j-1],ls[j],1)
            p[j-1]=(V((0,0)),knee);p[j]=(knee,ankle)
    return p,h,contacts
def rgba(s):return tuple(int(s.lstrip('#')[k:k+2],16)/255 for k in (0,2,4))+(1,)
def apply_color(ob,c):
    ob.color=rgba(c)
    if ob.type=='MESH':
        at=ob.data.color_attributes.get('DisplayRGB') or ob.data.color_attributes.new(name='DisplayRGB',type='FLOAT_COLOR',domain='POINT')
        at.data.foreach_set('color',list(ob.color)*len(ob.data.vertices));ob.data.color_attributes.active_color=at
def capsule_vertices(a,b,r,z):
    a,b=V(a),V(b);d=b-a;ang=math.atan2(d.y,d.x);vs=[]
    for center,offset in [(b,-math.pi/2),(a,math.pi/2)]:
        for i in range(17):
            t=ang+offset+math.pi*i/16;vs.append((center.x+r*math.cos(t),center.y+r*math.sin(t),z))
    return vs
class Rig:
    def __init__(self,i,collection):
        self.i=i;self.g=GAITS[i];self.L=lengths(self.g);self.collection=collection
        dat=bpy.data.armatures.new(self.g['name']+'_RecoveredPlanarSkeleton')
        ob=bpy.data.objects.new(self.g['name']+'_Rig',dat);collection.objects.link(ob)
        self.ob=ob;ob.show_in_front=True
        bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
        rest={}
        for k,name in enumerate(BONE_NAMES):
            b=dat.edit_bones.new(name)
            parent=PARENTS[k]
            if k==0:b.head=(0,0,0)
            elif parent=='torso':b.head=rest[parent][1] if k<6 else rest[parent][0]
            else:b.head=rest[parent][1]
            b.tail=Vector(b.head)+Vector((0,self.L[k],0))
            if parent:b.parent=dat.edit_bones[parent]
            b.use_connect=bool(parent and k not in (6,8))
            rest[name]=(b.head.copy(),b.tail.copy())
        bpy.ops.object.mode_set(mode='OBJECT');ob.select_set(False)
        for k,name in enumerate(BONE_NAMES):
            pb=ob.pose.bones[name];pb.rotation_mode='QUATERNION'
            if k==1:
                center=rest[name][1];vs=[(center.x+20*math.cos(j*math.tau/64),center.y+20*math.sin(j*math.tau/64),.8) for j in range(64)]
                z=.8
            else:
                a,b=rest[name];z=.1 if k in (4,5,8,9) else .4 if k==0 else .6
                vs=capsule_vertices(a.xy,b.xy,4.25,z)
            me=bpy.data.meshes.new(name+'_Capsule');me.from_pydata(vs,[],[tuple(range(len(vs)))]);me.update()
            obj=bpy.data.objects.new(self.g['name']+'_'+name,me);collection.objects.link(obj)
            apply_color(obj,FAR[i] if k in (4,5,8,9) else COLORS[i])
            obj.parent=ob;vg=obj.vertex_groups.new(name=name);vg.add(list(range(len(vs))),1,'REPLACE')
            mod=obj.modifiers.new('RecoveredPlanarRig','ARMATURE');mod.object=ob
        ob['source_frames']=str(self.g['source_frames']);ob['reference']='EP01 manually digitized, hidden joints estimated'
        ob['speed_H_per_s']=self.g['speed_Hps'];ob['nominal_height_px']=H;ob['cycle_frames']=self.g['period']
    def set_pose(self,frame,screen_x,floor_y,scale=.9,z=100,keyframe=None):
        p,h,contacts=contact_pose(self.i,frame)
        return self.apply_pose(p,h,screen_x,floor_y,scale,z,keyframe,contacts)
    def apply_pose(self,p,h,screen_x,floor_y,scale=.9,z=100,keyframe=None,contacts=None):
        ob=self.ob
        ob.location=(screen_x,floor_y+h*scale,z);ob.scale=(scale,scale,scale)
        targets={}
        for k,name in enumerate(BONE_NAMES):
            a,b=p[k];ang=math.atan2(b.y-a.y,b.x-a.x)
            target=Matrix.Translation((a.x,a.y,0))@Matrix.Rotation(ang-math.pi/2,4,'Z')
            bone=ob.data.bones[name];parent=bone.parent
            base=targets[parent.name]@parent.matrix_local.inverted()@bone.matrix_local if parent else bone.matrix_local
            pb=ob.pose.bones[name];pb.matrix_basis=base.inverted()@target
            targets[name]=target
            if keyframe is not None:
                for prop in ('location','rotation_quaternion','scale'):pb.keyframe_insert(data_path=prop,frame=keyframe,group=name)
        if keyframe is not None:
            ob.keyframe_insert(data_path='location',frame=keyframe);ob.keyframe_insert(data_path='scale',frame=keyframe)
        return p,h,contacts
def numeric_qa():
    out=[]
    for i,g in enumerate(GAITS):
        err=0;minfoot=1e9;slips=[];L=lengths(g);v=g['speed_Hps']*H/60
        for n in range(g['period']*3):
            p,h,c=contact_pose(i,n)
            err=max(err,max(abs((b-a).length-L[k]) for k,(a,b) in enumerate(p)))
            minfoot=min(minfoot,min(p[7][1].y+h,p[9][1].y+h)-4.25)
            for k,tx,age in c:
                p2,h2,c2=contact_pose(i,n+1)
                if any(k==kk and abs(aa-age-1)<.001 for kk,_,aa in c2):slips.append(abs(p2[7+2*k][1].x+v-p[7+2*k][1].x))
        out.append(dict(name=g['name'],source_frames=g['source_frames'],speed_Hps=g['speed_Hps'],cycle_frames=g['period'],steps_per_second=120/g['period'],bone_max_abs_error_px=err,foot_min_clearance_px=minfoot,planted_max_slip_px_per_frame=max(slips or [0]),contact_samples=len(slips)))
    return out
