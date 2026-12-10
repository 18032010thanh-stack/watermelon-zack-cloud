#!/usr/bin/env python3
"""EP01 native Bounce scene. Bake only: this script never invokes Blender.

Usage:
  python build_ep01.py --author-root AUTHOR --assets scene_assets.json --out bake.json --mode full
  python build_ep01.py --author-root AUTHOR --assets scene_assets.json --out interaction.json --mode interaction
The original author tree is imported, not copied or rewritten. Imported model slots are resolved by
render_ep01.py. Missing asset files are a renderer error, never a procedural furniture fallback.
"""
from __future__ import annotations
import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DEFAULT_SHOTS = HERE.parent.parent / 'EP01_PREPARE' / 'shots.json'
FPS = 24
CHAIR = (3.0, 1.0, 0.0)
TABLE = (-4.0, 1.0, 0.0)
POST = (-4.5, 4.7, 1.0)
BO_PULL = (-1.4, 6.2)
DAD_PULL = (-5.0, 9.6)
# Stand alongside the tension line so it runs in front of both torsos and through both hands.
PULL_FRONT = (0.6866235329637165, 0.7270131525498175)


def clamp(x, lo=0.0, hi=1.0): return max(lo, min(hi, x))
def smooth(x):
    x = clamp(x); return x*x*(3-2*x)
def mix(a, b, q): return a+(b-a)*q
def vadd(a,b): return tuple(x+y for x,y in zip(a,b))
def vsub(a,b): return tuple(x-y for x,y in zip(a,b))
def vmul(a,k): return tuple(x*k for x in a)
def yaw_to(x,y,tx,ty): return math.degrees(math.atan2(-(tx-x),ty-y))


class Timeline:
    def __init__(self, shots, mode):
        self.mode=mode
        self.shots={s['shot_id']:(float(s.get('start_s',s.get('start'))),float(s.get('end_s',s.get('end')))) for s in shots}
        self.duration=95.0 if mode=='full' else 8.0
        if mode=='interaction':
            self.shots.update(S03=(-5,-4), S04=(-4,-3), S05=(-3,-2), S06=(-2,0),
                              S07=(0,2), S08=(2,3.4), S09=(3.4,6.8), S10=(6.8,7.1),
                              S11=(7.1,8), S12=(8,9), S13=(9,10), S14=(10,11))
    def t(self, shot, q=0):
        a,b=self.shots[shot];return mix(a,b,q)
    def q(self, shot,t):
        a,b=self.shots[shot];return smooth((t-a)/(b-a))


def source_modules(author):
    for p in ('bounce','bounce/core','bounce/moves','bounce/camera'):
        sys.path.insert(0,str(author/p))
    import anim, walk, sit, act
    from camera import shots as cameras
    return anim,walk,sit,act,cameras


def hand_world(anim, st, side):
    """Original R6 FK, centre of the lower hand surface; no guessed actor-root attachment."""
    part='Left Arm' if side=='left' else 'Right Arm'
    sign=-1 if side=='left' else 1
    T=anim.euler_matrix(st['joints']['Torso'])
    A=anim.joint_matrix(part,st['joints'][part])
    p=anim.mat_vec(A,(sign*0.5,0,-1.43))
    p=vadd((sign,0,.5),p)
    p=vadd((0,0,3),anim.mat_vec(T,p))
    R=anim.euler_matrix((0,0,st['yaw']))
    return vadd(st['loc'],anim.mat_vec(R,p))


def head_world(anim,st):
    T=anim.euler_matrix(st['joints']['Torso'])
    R=anim.euler_matrix((0,0,st['yaw']))
    return vadd(st['loc'],anim.mat_vec(R,vadd((0,0,3),anim.mat_vec(T,(0,0,1.5)))))


def prop_state(pos,rot=(0,0,0),vis=True,scale=1.0):
    return {'pos':list(pos),'rot_deg':list(rot),'vis':bool(vis),'scale':scale}


def chair_motion(t,tl):
    # Lift, springy hold, assisted lowering, contact, then keep tension until the second bell.
    if tl.mode=='interaction':
        h=mix(3.2,0.0,smooth((t-getattr(tl,'pull_start',4.9))/(7.7-getattr(tl,'pull_start',4.9))))
        ang=1.0*math.sin(t*2.8)*(1-smooth((t-6.7)/1.0))
        return (CHAIR[0],CHAIR[1],h), (ang,0,0)
    up=tl.q('S05',t)
    h=4.1*up
    if t>=tl.t('S06'):
        h=4.1+0.10*math.sin((t-tl.t('S06'))*1.8)
    if t>=tl.t('S07',.7):
        u=t-tl.t('S07',.7)
        h=4.08+0.16*math.exp(-u*1.8)*math.sin(u*7)
    if t>=getattr(tl,'pull_start',tl.t('S09',.44)):
        ps=getattr(tl,'pull_start',tl.t('S09',.44))
        h=mix(4.08,1.45,smooth((t-ps)/(tl.t('S09',1)-ps)))
    if t>=tl.t('S10'):
        h=1.45+0.045*math.sin((t-tl.t('S10'))*3)
    if t>=tl.t('S11'):
        h=mix(1.45,0.0,smooth((t-tl.t('S11'))/(tl.t('S11',.66)-tl.t('S11'))))
    if t>=tl.t('S11',.66): h=0.0
    angle=0.0
    if tl.t('S05')<t<tl.t('S11',.68):
        angle=1.8*math.sin((t-tl.t('S05'))*1.9)*up
    if tl.t('S10')<=t<tl.t('S10',1):
        angle+=5.0*math.sin(math.pi*clamp((t-tl.t('S10'))/(tl.t('S10',1)-tl.t('S10'))))
    return (CHAIR[0],CHAIR[1],h),(angle,0,0)


def chair_point(anim,point,t,tl):
    p,r=chair_motion(t,tl)
    return vadd(p,anim.mat_vec(anim.euler_matrix(tuple(math.radians(a) for a in r)),point))


def camera_from_points(S,anim,t,xyz,dist,az,el=10,fov=40,dolly=-.04):
    cam=S.cut(t,tx=xyz[0],ty=xyz[1],tz=xyz[2],dist=dist,az=az,el=el,fov=fov)
    cam.layer(anim.drift(t, t+12, dist=dolly,az=.10))
    return cam


def make_native_scene(author,assets,shotlist,mode='full'):
    anim,walk,sit,act,cameras=source_modules(author)
    tl=Timeline(shotlist,mode)
    S=anim.Scene('ep01_gravity_'+mode,duration=tl.duration,set_name='ep01_asset_yard')
    # The author renderer merges these small look overrides with its original daylight preset.
    S.look=dict(sun=dict(energy=2.5,elev=38,az=-40,color='#fff0d4',angle=3),
                ambient=dict(color='#c1d5ee',strength=.66),sat=1.04,contrast=.025,bloom=.12,
                haze=dict(color='#cfe4ef',start=80,scale=210,max=.42),dof=None)
    slot=assets.get('slots',{})
    chaircfg=slot.get('chair',{})
    anchors=chaircfg.get('anchors',{})
    seat=tuple(anchors.get('seat',(0,-.2,2.1)))
    seat_h=seat[2]
    bo=S.actor('Bo',avatar='red',x=-15 if mode=='full' else -5.8,y=8.0,yaw=90)
    dad=S.actor('Dad',avatar='dad',x=-20 if mode=='full' else -10.5,y=7.6,yaw=90)
    gary=S.actor('Gary',avatar='gary',x=CHAIR[0]+seat[0],y=CHAIR[1]+seat[1],yaw=0)
    # Native author sit is primed before the visible action. No procedural box is emitted.
    sit.sit(gary,-2,seat=dict(h=seat_h,x=CHAIR[0]+seat[0],y=CHAIR[1]+seat[1],yaw=0,box=False),scene=S,face='smug')
    gary.key(-.4,{'torso.pitch':5,'legs.twist':-9,'legs.swing':95,'arms.raise':5,'arms.swing':30,'arms.twist':-6,'head.nod':-4})
    sit.hold(gary,0,tl.duration,kind='alive')
    # This hold has small body motion; final pelvis correction below keeps true seating contact.
    for a in (bo,dad):
        a.key(0,{'arms.raise':4})
        a.face(0,'neutral')
    if mode=='full':
        bo.show(0,False);dad.show(0,False);gary.show(0,False)
        bo.show(16,True);dad.show(16,True);gary.show(16,True)
        bintro=S.actor('Bo_intro',avatar='red',x=-8,y=8,yaw=120)
        dintro=S.actor('Dad_intro',avatar='dad',x=-5,y=4.7,yaw=180)
        bintro.show(0,False);dintro.show(0,False)
        bintro.show(10,True);dintro.show(10,True)
        bintro.show(16,False);dintro.show(16,False)
        sit.hold(bintro,0,16,kind='alive');sit.hold(dintro,0,16,kind='alive')
        act.look(bintro,1.2,turn=-18,nod=-30)
        act.look(dintro,2.0,turn=10,nod=-15)
        act.pose(dintro,10.2,{'torso.pitch':20,'arms.swing':72,'arms.twist':35,'head.nod':25})
        act.pose(bintro,12.8,{'rarm.swing':112,'rarm.twist':25,'larm.swing':75,'head.nod':-25})
        bintro.face(12.8,'happy')
        walk.walk(bo,16.05,-7.0,7.7,scene=S,gait='walk')
        walk.walk(dad,16.1,-12.0,6.3,scene=S,gait='walk')
        walk.face(bo,19.2,CHAIR[0],CHAIR[1]);walk.face(dad,19.1,CHAIR[0],CHAIR[1])
        # act.pose otherwise compensates torso.pitch with standing-leg angles. Keep the seated
        # leg channels explicit while the original helper handles Gary's upper-body gestures.
        act.pose(gary,16.4,{'rarm.swing':70,'rarm.twist':58,'head.nod':-9,'torso.pitch':-5,'legs.swing':95})
        act.pose(gary,19.7,{'arms.swing':30,'arms.twist':-6,'torso.pitch':5,'legs.swing':95})
        gary.face(22.7,'grin');act.look(gary,23.4,turn=22,nod=-18)
        act.look(bo,22,turn=0,nod=-12);act.look(dad,23,turn=0,nod=-10)
    # Reaction, then reach. Timings are relative to editable shot boundaries.
    gary.face(max(0,tl.t('S05',.14)),'shock')
    gary.move(max(0,tl.t('S05',.2)),.2,{'arms.swing':44,'arms.twist':-6,'arms.raise':8,'head.nod':-6,'torso.pitch':3})
    gary.face(max(0,tl.t('S05',.7)),'scream')
    act.look(bo,max(0,tl.t('S06',.22)),nod=24)
    start=max(.15,tl.t('S07',.16))
    arrive=walk.walk(bo,start,*BO_PULL,scene=S,gait='run')
    face_end=walk.face(bo,arrive+.05,BO_PULL[0]+PULL_FRONT[0]*3,BO_PULL[1]+PULL_FRONT[1]*3)
    contact=max(tl.t('S07',.70 if mode=='interaction' else .35),face_end+.25)
    act.pose(bo,contact-.20,{'arms.swing':(80,76),'arms.twist':(40,40),'arms.raise':(0,0),'torso.pitch':10,'head.nod':8,'head.turn':50})
    bo.event(contact,'rope_grip',side='both',prop='chair_rope')
    bo.face(contact+.08,'worried')
    # Weight and original planted-foot compensation stay active through the pulls.
    act.weight(bo,contact+.05)
    bo.move(contact+.4,.28,{'torso.pitch':-10,'head.nod':-5,'arms.swing':(86,80),'arms.twist':(40,40)})
    dad_start=max(.5,tl.t('S09',.04)-.60)
    dad_arrive=walk.walk(dad,dad_start,*DAD_PULL,scene=S,gait='run')
    dad_face=walk.face(dad,dad_arrive+.04,DAD_PULL[0]+PULL_FRONT[0]*3,DAD_PULL[1]+PULL_FRONT[1]*3)
    dad_contact=max(tl.t('S09',.30),dad_face+.22)
    act.pose(dad,dad_contact-.18,{'arms.swing':(82,76),'arms.twist':(40,40),'arms.raise':0,'torso.pitch':8,'head.nod':4,'head.turn':50})
    dad.event(dad_contact,'rope_grip',side='both',prop='chair_rope')
    dad.face(dad_contact,'worried');act.weight(dad,dad_contact+.07)
    pull0=max(dad_contact+.3,tl.t('S09',.44))
    tl.pull_start=pull0
    for a,delay in ((bo,0),(dad,.04)):
        a.move(pull0+delay,.42,{'torso.pitch':-15,'arms.swing':(91,83),'head.nod':-5})
        a.move(pull0+.9+delay,.38,{'torso.pitch':-10,'arms.swing':(83,78)})
        if mode=='full':
            a.move(tl.t('S11',.12)+delay,.44,{'torso.pitch':-17,'arms.swing':(92,85),'head.nod':3})
            a.move(tl.t('S11',.52)+delay,.40,{'torso.pitch':-9,'arms.swing':(82,77),'head.nod':-4})
            a.hold(81,['torso.pitch','larm.swing','rarm.swing'])
            a.move(81.15,.45,{'torso.pitch':0,'arms.swing':(16,16),'arms.twist':(0,0),'head.nod':0,'head.turn':0})
            a.face(81.6,'happy')
    if mode=='full':
        # Small unsafe-to-step gesture, then return to a seated leg shape.
        gary.move(tl.t('S10',.12),.3,{'legs.swing':68,'head.nod':22})
        gary.move(tl.t('S10',.38),.3,{'legs.swing':96,'head.nod':-8,'arms.swing':45})
        gary.face(tl.t('S10',.4),'shock')
        gary.face(81.15,'worried');gary.face(82.7,'happy')
        gary.move(82.0,.3,{'head.nod':18});gary.move(82.5,.4,{'head.nod':0,'arms.swing':30})
        gary.face(tl.t('S13'),'smug');gary.move(tl.t('S13')+.3,.4,{'torso.pitch':-7,'head.nod':-8,'rarm.swing':70,'rarm.twist':55})
        gary.move(88,.4,{'torso.pitch':4,'arms.swing':30,'arms.twist':-6})
        bo.show(tl.t('S13'),False);dad.show(tl.t('S13'),False)
        gary.face(91.4,'shock');gary.move(91.3,.35,{'head.turn':24,'head.nod':-15})
        gary.face(93,'sus');gary.move(93.1,.4,{'head.nod':10,'head.tilt':-8})
    # Camera composition stays in 16:9; no author portrait-third defaults or caption areas.
    if mode=='interaction':
        camera_from_points(S,anim,0,(-.2,4.8,4.4),25,-25,11,38,dolly=-.12)
    else:
        cameras_spec=[('S01',(-3.2,1.0,4.3),13,4,8,37),
                      ('S02',(-6,5,6.9),24,-12,6,42),
                      ('S03',(2,1,3.8),16,-12,9,38),
                      ('S04',(-.6,1,5.2),20,-10,8,39),
                      ('S05',(3,1,6.6),20,-18,5,39),
                      ('S06',(-.7,3.4,4),24,-12,15,39),
                      ('S07',(-2.1,5.2,4.7),26,-22,9,38),
                      ('S08',(-.1,4.1,5.4),25,-34,9,39),
                      ('S09',(-.9,5.2,4.7),29,-24,13,38),
                      ('S10',(3,1,5),17,-24,5,38),
                      ('S11',(-.8,4.9,3.9),27,-25,12,38),
                      ('S12',(3,1,4.8),15,-12,4,38),
                      ('S13',(.4,1.1,4),20,-12,9,38),
                      ('S14',(-.4,1.0,5),19,-13,6,38)]
        for sn,xyz,d,az,el,fov in cameras_spec:
            camera_from_points(S,anim,tl.t(sn),xyz,d,az,el,fov)
    # Props are actual imported slots, no native lib/box/bus procedural branches.
    S.props=[{'kind':'ep01_slot','slot':role,'name':role} for role in
             ('chair','table','cup','rope','hat','kite','post')]
    # Existing author assets for the immediate courtyard/backdrop. Their placements are in studs.
    def model(name,mid,pos,scale=1,yaw=0):
        S.props.append({'kind':'model','id':str(mid),'name':name,'pos':list(pos),'scale':scale,'yaw':yaw})
    model('main_house',slot.get('house',{}).get('model_id','8881398029'),(1,-19,0),1,0)
    model('far_house','8881398029',(42,-40,0),.90,-12)
    model('fence_left','115166383514065',(-17,-1,0),1,90)
    model('fence_back','115166383514065',(-13,-10,0),1,0)
    for i,(x,y,sc) in enumerate([(-17,-7,.45),(-12,-11,.36),(17,-12,.48),(15,-8,.36),(29,-25,.60)]):
        model('flower_'+str(i),'1353190583',(x,y,0),sc,15*i)
    for i,(x,y,sc) in enumerate([(-26,-20,1.4),(28,-30,1.6),(48,-26,1.2)]):
        model('bush_'+str(i),'5003870763',(x,y,0),sc,33*i)
    if mode=='full':
        for when in (0.25,21.4,90.4):
            S.effect(when,'sparkle',pos=(TABLE[0]+.2,TABLE[1],3.5),size=.16,n=1,hold=2,area=.12)
    else:S.effects=[]
    # Existing native walk dust + one small repeated glint: no asset objects are generated for decoration.
    S.captions=[] # User: captions are post-video only, never part of this scene/render.
    return S,tl,dict(bo_contact=contact,dad_contact=dad_contact,pull_start=pull0,seat=seat)


def transpose(M): return tuple(zip(*M))
def matrix_euler(M,order='XYZ'):
    if order=='XZY':
        return [math.atan2(-M[1][2],M[1][1]),math.atan2(-M[2][0],M[0][0]),math.asin(clamp(M[1][0],-1,1))]
    return [math.atan2(M[2][1],M[2][2]),math.asin(clamp(-M[2][0],-1,1)),math.atan2(M[1][0],M[0][0])]
def direction_rotation(a,b):
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    a=vmul(a,1/max(na,1e-9));b=vmul(b,1/max(nb,1e-9))
    v=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    c=sum(x*y for x,y in zip(a,b));sn=sum(x*x for x in v)
    if sn<1e-12:return ((1,0,0),(0,1,0),(0,0,1))
    K=((0,-v[2],v[1]),(v[2],0,-v[0]),(-v[1],v[0],0))
    K2=tuple(tuple(sum(K[i][k]*K[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return tuple(tuple((1 if i==j else 0)+K[i][j]+K2[i][j]*(1-c)/sn for j in range(3)) for i in range(3))


def move_seated_actor(anim,st,chair_pos,chair_rot,seat):
    """Carry the native posed skeleton while pinning the back of both thighs to the real seat."""
    T=anim.euler_matrix(st['joints']['Torso'])
    C=anim.euler_matrix((math.radians(chair_rot[0]),math.radians(chair_rot[1]),0))
    R=anim.euler_matrix((0,0,math.radians(chair_rot[2])))
    newT=anim.mat_mul(C,T)
    pelvis_local=vadd((0,0,3),anim.mat_vec(newT,(0,0,-1)))
    target_local=anim.mat_vec(C,(seat[0],seat[1],seat[2]+.48))
    st['loc']=list(vadd(chair_pos,anim.mat_vec(R,vsub(target_local,pelvis_local))))
    st['joints']['Torso']=matrix_euler(newT)
    st['yaw']=math.radians(chair_rot[2])


def arm_contact(anim,st,side,target):
    """Minimal one-joint R6 correction; keeps the original rigid arm length and native pose twist."""
    sign=-1 if side=='left' else 1;name='Left Arm' if side=='left' else 'Right Arm'
    T=anim.euler_matrix(st['joints']['Torso']);R=anim.euler_matrix((0,0,st['yaw']))
    to_root=anim.mat_vec(transpose(R),vsub(target,st['loc']))
    local=anim.mat_vec(transpose(T),vsub(to_root,(0,0,3)))
    desired=vsub(local,(sign,0,.5))
    A=anim.joint_matrix(name,st['joints'][name]);tip=anim.mat_vec(A,(sign*.5,0,-1.43))
    D=direction_rotation(tip,desired)
    st['joints'][name]=matrix_euler(anim.mat_mul(D,A),'XZY')
    return math.dist(hand_world(anim,st,side),target)


def wrap_box(center,half_xy,toward,radius=.075,turns=1.0625):
    """Contact path for the existing rope around a measured rectangular asset section."""
    cx,cy,cz=center;hx,hy=half_xy
    ring=[]
    for sx,sy,deg in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for q in range(4):
            a=math.radians(deg+q*22.5)
            ring.append((cx+sx*hx+radius*math.cos(a),cy+sy*hy+radius*math.sin(a),cz))
    start=min(range(len(ring)),key=lambda i:math.dist(ring[i],toward))
    count=round(len(ring)*turns)
    return [(ring[(start+i)%len(ring)][0],ring[(start+i)%len(ring)][1],cz-.12*i/count) for i in range(count+1)]


def post_wrap(toward,z=1.0,radius=.075):
    # Existing native picket asset, normalized to height2.2: .4889 by .19556 cross-section.
    points=wrap_box((POST[0],POST[1],z),(.24445,.09778),toward,radius=radius)
    points.append(vadd(points[-1],(0,0,-.35)))
    return points


def sample_props(anim,fr,t,tl,meta,assets):
    a=assets.get('slots',{});ca=a.get('chair',{}).get('anchors',{})
    cp,cr=chair_motion(t,tl)
    g=fr['actors']['Gary']
    move_seated_actor(anim,g,cp,cr,meta['seat'])
    grip_errors={}
    for side in ('left','right'):
        gesture=(tl.mode=='full' and ((16.3<t<19.9) or (tl.t('S13')+.2<t<88.5)))
        if side=='right' and gesture:continue
        target=chair_point(anim,tuple(ca.get(side+'_armrest',((-1.58 if side=='left' else 1.58),1.55,2.8867))),t,tl)
        grip_errors[side]=arm_contact(anim,g,side,target)
    fr['ep01_contacts']={'Gary_armrest_error':grip_errors}
    seat=meta['seat']
    chair_anchor=chair_point(anim,tuple(ca.get('rope',(0,1.0,.85))),t,tl)
    table_top=float(a.get('table',{}).get('top_height',3.1))
    cup_z=table_top+.06
    if tl.mode=='full':
        if t<10:
            cup_z+=2.1*smooth(t/5)-2.1*smooth((t-7.8)/1.3)
        elif 21<=t<81:
            cup_z+=3.5*smooth((t-21.4)/5.5)
        elif 81<=t<tl.t('S13'):
            cup_z+=3.5*(1-smooth((t-81)/1.1))
        elif t>=90:
            cup_z+=2.8*smooth((t-90.4)/2.2)
    cup=prop_state((TABLE[0]+.2,TABLE[1]+.15,cup_z),rot=(0,0,20))
    # Hat asset is native head-local geometry; renderer uses root at the head centre, not the avatar feet.
    head=head_world(anim,g)
    if tl.mode=='full' and 24<=t<81:
        hatp=(CHAIR[0],CHAIR[1]+seat[1],7.3+4*smooth((t-24)/7))
        hatrot=(0,0,8*math.sin(t))
    elif tl.mode=='full' and 81<=t<82.2:
        q=smooth((t-81)/1.2);hatp=tuple(mix(v,w,q) for v,w in zip((CHAIR[0],CHAIR[1]+seat[1],11.3),head));hatrot=(0,0,0)
    else: hatp=head;hatrot=(0,0,0)
    # The existing kite lies in source XY with its tail along +X. Turn +X down and the colored
    # +Z face toward the S02 camera, so the complete real kite reads as a kite rather than an edge.
    kite_pos=(-6.8,4,11.2+0.10*math.sin(t*2))
    kite_rot=(180,83,-103+1.5*math.sin(t*1.2))
    kite_M=anim.euler_matrix(tuple(math.radians(v) for v in kite_rot))
    kite_tie=vadd(kite_pos,anim.mat_vec(kite_M,(-1.092582856,0,.041)))
    props={'chair':prop_state(cp,cr,True),'table':prop_state(TABLE), 'cup':cup, 'post':prop_state((POST[0],POST[1],0)),
           'hat':prop_state(hatp,hatrot,tl.mode=='full' and t>=16),
           'kite':prop_state(kite_pos,rot=kite_rot,vis=tl.mode=='full' and 12.2<=t<16)}
    bo=fr['actors']['Bo'];dad=fr['actors']['Dad']
    # Along the tension direction the right hand is encountered before the left. Both actors
    # stand alongside the rope: the continuation to Dad now stays in front of Bo's torso.
    bg=[hand_world(anim,bo,'right'),hand_world(anim,bo,'left')]
    dg=[hand_world(anim,dad,'right'),hand_world(anim,dad,'left')]
    boheld=t>=meta['bo_contact'] and (tl.mode=='interaction' or t<81.13)
    dadheld=t>=meta['dad_contact'] and (tl.mode=='interaction' or t<81.13)
    # Keep the entire existing tail present before either grip. A loose loop initially ends beside
    # the post, then straightens along the lawn as Bo takes the load. Dad lifts that visible tail.
    resting_tail=[(-3.8,6.4,.10),(-5.8,6.2,.10),(-3.8,4.55,.10)]
    ready_tail=[(-2.7,8.0,.10),(-3.7,10.1,.10),(-5.05,11.0,.10)]
    uncoil=smooth((t-meta['bo_contact'])/1.5)
    ground_tail=[tuple(mix(x,y,uncoil) for x,y in zip(p,q)) for p,q in zip(resting_tail,ready_tail)]
    dad_lift=smooth((t-(meta['dad_contact']-.40))/.40)
    # Before contact the rope approaches the pickup point; it is not yet attached to a moving hand.
    # The endpoint is the exact native FK at contact, then the original live FK takes over.
    dad_pickup=tl.grip_targets['Dad']
    held_tail=[*dad_pickup,vadd(dad_pickup[-1],(-.7,.7,-.4))]
    # Imported rope has one continuous path. Its endpoints and hand bends share exact FK with native poses.
    if tl.mode=='full' and t>=tl.t('S13'):
        rope=[chair_anchor]+post_wrap(chair_anchor,z=1.20)
        taut=True
    elif boheld:
        rope=[chair_anchor,*bg]
        if dadheld: rope+=dg+[vadd(dg[-1],(-.7,.7,-.4))]
        else: rope += [tuple(mix(x,y,dad_lift) for x,y in zip(p,q)) for p,q in zip(ground_tail,held_tail)]
        taut=True
    elif t<meta['bo_contact']:
        reach=smooth((t-tl.t('S07'))/(meta['bo_contact']-tl.t('S07')))
        rest=[(1.2,2.7,max(.10,cp[2]*.22)),(-1.3,4,.10),*resting_tail]
        target=[*tl.grip_targets['Bo'],*ground_tail]
        rope=[chair_anchor]+[tuple(mix(x,y,reach) for x,y in zip(p,q)) for p,q in zip(rest,target)]
        # Slack is in the ground path itself, so no sag-mode switch moves vertices at the grip frame.
        taut=True
    else:
        end=(-3.8,4.55,.10)
        if tl.mode=='full' and t>=81.13: end=(-6,8,.09)
        rope=[chair_anchor,(1.2,2.7,max(.10,cp[2]*.22)),(-1.3,4,.10),end]
        taut=False
    # The source rope loops around the existing chair leg before continuing to the free end or hands.
    local_anchor=tuple(ca.get('rope',(0,1.0,.85)))
    local_loop=wrap_box(local_anchor,(.11,.11),vadd(local_anchor,(-1,1,0)),radius=.075)
    chair_loop=[chair_point(anim,p,t,tl) for p in local_loop]
    rope=chair_loop+rope[1:]
    # Measured near front leg of the real table; no point in empty space below its tabletop.
    table_leg=(TABLE[0]-3.286,TABLE[1]+1.594,.70)
    leg_loop=wrap_box(table_leg,(.146,.135),POST,radius=.075)
    table_tie=leg_loop+post_wrap(leg_loop[-1],z=.82)
    props['rope']={'points':[list(p) for p in rope],'vis':True,'taut':taut,'radius_scale':1.0}
    props['table_rope']={'points':[list(p) for p in table_tie],'vis':True,'taut':True,'radius_scale':1.0}
    if tl.mode=='full' and 12.2<=t<16:
        bi=fr['actors']['Bo_intro'];h=hand_world(anim,bi,'right')
        props['kite_rope']={'points':[list(h),list(kite_tie)],'vis':True,'taut':True,'radius_scale':.45}
    else: props['kite_rope']={'points':[[0,0,0],[0,0,1]],'vis':False,'taut':True,'radius_scale':.45}
    if tl.mode=='full' and t>=tl.t('S13'):
        props['hat_rope']={'points':[list(vadd(head,(0,-.6,-.1))),[2.3,-.5,3],[-1,-1,.3]]+[list(p) for p in post_wrap((-1,-1,.3),z=1.55,radius=.04)],'vis':True,'taut':False,'radius_scale':.45}
    else:props['hat_rope']={'points':[[0,0,0],[0,0,1]],'vis':False,'taut':False,'radius_scale':.45}
    return props


def bake(author,assets,shotlist,mode):
    S,tl,meta=make_native_scene(author,assets,shotlist,mode)
    anim,_,_,_,_=source_modules(author)
    data=S.bake(FPS)
    tl.grip_targets={}
    for name,when in (('Bo',meta['bo_contact']),('Dad',meta['dad_contact'])):
        actor=next(a for a in S.actors if a.name==name)
        world=actor.world(when)
        st={'loc':world['loc'],'yaw':world['yaw'],'joints':world['eul']}
        tl.grip_targets[name]=[hand_world(anim,st,side) for side in ('right','left')]
    for fr in data['frames']:
        fr['ep01_props']=sample_props(anim,fr,float(fr['t']),tl,meta,assets)
    data.update(ep01=dict(version=1,mode=mode,duration=tl.duration,contact=meta,
                          aspect='16:9',author_api='anim.Scene + walk + sit + act',
                          captions=False,asset_primitives=False,
                          required_slots=['chair','table','rope','cup','post']+(['kite','hat'] if mode=='full' else [])))
    return data


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--author-root',type=Path,required=True)
    ap.add_argument('--assets',type=Path,required=True)
    ap.add_argument('--shots',type=Path,default=DEFAULT_SHOTS)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--mode',choices=['full','interaction'],default='full')
    args=ap.parse_args()
    assets=json.loads(args.assets.read_text());shotlist=json.loads(args.shots.read_text())
    data=bake(args.author_root.resolve(),assets,shotlist,args.mode)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False))
    receipt={'file':str(args.out),'frames':len(data['frames']),'fps':FPS,'duration_s':len(data['frames'])/FPS,
             'mode':args.mode,'native_actor_avatars':data['actors'],'contact':data['ep01']['contact'],
             'stage':'BAKED_NOT_RENDERED','captions':0,'procedural_furniture':False}
    print(json.dumps(receipt,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
