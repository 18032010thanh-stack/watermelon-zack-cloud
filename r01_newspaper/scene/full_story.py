"""R01 complete-film shot factories, including repaired source-aligned proof ranges.

Source timings/framing are observations; world coordinates/lenses/interpolation
are reconstruction choices. Each bake is independent, with absolute prop and
effect state for every frame. No source-video pixels or audio are assets here.
"""
from pathlib import Path
import json
import math
import hashlib
import os
import sys

R01_ROOT = Path(__file__).resolve().parents[3]
AUTHOR_ROOT = Path(os.environ.get('R01_AUTHOR_ROOT', str(R01_ROOT/'author/town-story-engine-main')))
for part in ('core', 'moves', 'camera'):
    p = str(AUTHOR_ROOT/'bounce'/part)
    if p not in sys.path:
        sys.path.insert(0, p)
import anim
import act as A
import walk as W
import sit as SI
import shots as C
import jump as J

FPS = 30
FRAME_COUNT = 4646
PROOF_RANGES = ((0,192,'opening'), (639,831,'baker'), (4188,4462,'climax'))

def clamp(v, lo=0.0, hi=1.0):
    return min(hi, max(lo, v))

def smooth(v):
    v=clamp(v);return v*v*(3-2*v)

def mix(a,b,u):
    return [x+(y-x)*u for x,y in zip(a,b)]

def world(ident, loc, rot=(0,0,0), scale=(1,1,1), visible=True):
    return dict(id=ident,visible=visible,mode='world',loc=list(loc),rot_deg=list(rot),scale=list(scale))

def held(ident, actor, joint='hands', offset=(0,.25,-.30), rot=(0,0,0), scale=(1,1,1), visible=True):
    return dict(id=ident,visible=visible,mode='held',attach_actor=actor,attach_joint=joint,
                offset=list(offset),rot_deg=list(rot),scale=list(scale))

class StoryScene(anim.Scene):
    def __init__(self, spec):
        super().__init__('r01_'+spec['id'].lower(), duration=(spec['out']-spec['in'])/FPS, set_name='r01_story')
        self.spec=spec;self.look='day';self.skybox=True
        self.roles={};self.prop_specs=[];self.prop_tracks=[];self.action_tracks=[]

    def person(self,name,role=None,avatar=None,loc=(0,0,0),yaw=0,face=None):
        role=role or name
        av=avatar or {'hero':'principal','baker':'lunchlady','courier':'principal',
                      'leader':'teacher','editor':'teacher','mom':'mom','dad':'dad',
                      'teacher':'mom','driver':'dad','clown':'red','stilt_performer':'red'}.get(role,'dad')
        a=self.actor(name,avatar=av,x=loc[0],y=loc[1],yaw=yaw)
        # Actor.face sorts (time,value) tuples. Normal avatar faces use None;
        # replace an existing face key at a time rather than comparing None/str.
        original_face=a.face
        def replace_face(t,value):
            a.face_keys=[k for k in a.face_keys if abs(k[0]-t)>1e-9]
            return original_face(t,value)
        a.face=replace_face
        a.held=[];a.key(0,{'root.z':loc[2],'arms.raise':4});a.face(0,face)
        self.roles[name]=role
        return a

    def prop(self,ident,kind,track,**spec):
        self.prop_specs.append(dict(id=ident,kind=kind,**spec));self.prop_tracks.append(track)

    def action(self,fn):
        self.action_tracks.append(fn)

    def bake(self,fps=FPS):
        d=super().bake(fps)
        pframes=[];aframes=[]
        for i in range(len(d['frames'])):
            t=i/fps
            ps=[]
            for fn in self.prop_tracks:
                st=fn(t)
                ps.extend(st if isinstance(st,list) else [st])
            channels={}
            for fn in self.action_tracks:channels.update(fn(t))
            pframes.append({'frame':i,'props':ps})
            aframes.append({'frame':i,'channels':channels})
        d['r01']=dict(proof='story',shot_id=self.spec['id'],set_variant=self.spec['set'],
                      source_in_frame=self.spec['in'],source_out_frame_exclusive=self.spec['out'],
                      source_fps=FPS,cast_roles=self.roles,props=self.prop_specs,
                      prop_frames=pframes,action_frames=aframes,
                      disable_default_props=True,subtitles=False,
                      world_parameters='Estimated reconstruction; no source scene/engine/lens recovered.',
                      source_action=self.spec['action'],observed_action=self.spec.get('description',self.spec['action']),
                      show_fountain=self.spec['action']=='community_read',
                      hide_backpack_for=['hero'] if self.spec['action'] in ('hero_pack','valley_view','binoculars',
                            'hero_alarm','hero_looks_down','dam_reveal','hero_relief','hero_end','crowd_thanks','pool_gag') else [])
        return d

def pose(a,t,p,face=None,dur=.10):
    if hasattr(a,'_r01_leg_pose'):
        p=A._full(p) if isinstance(p,str) else dict(p)
        if not any(k in p for k in ('legs.swing','lleg.swing','rleg.swing')):
            p.update({'lleg.swing':a._r01_leg_pose,'rleg.swing':a._r01_leg_pose})
    A.pose(a,t,p,dur=dur,face=face,dip=False)

def seated(a):
    a._r01_leg_pose=90
    a.key(0,{'root.ground':0,'root.z':.2,'legs.swing':90,'legs.raise':4})
    a.nospring(['root.z','lleg.swing','rleg.swing'],0,30)

def alive(a,duration,amount=1.0):
    def fn(actor,t):
        return {'torso.roll':amount*math.sin(t*2.3),
                'head.tilt':amount*.55*math.sin(t*2.1+.5)}
    a.layer(fn)

def paper(S,actor,texture='news_hero_headline.png',ident='paper',offset=(0,.25,-.30),rot=(0,0,0)):
    S.prop(ident,'newspaper',lambda t:held(ident,actor.name,offset=offset,rot=rot),
           texture=texture,size=[3.4,2.5])

def hand_anchor(actor,t,offset=(0,0,0)):
    w=actor.world(t);T=anim.euler_matrix(w['eul']['Torso']);Y=anim.euler_matrix((0,0,w['yaw']))
    pts=[]
    for name in ('Left Arm','Right Arm'):
        piv,_,cen=anim.PARTS[name]
        arm=anim.mat_vec(anim.joint_matrix(name,w['eul'][name]),(cen[0],cen[1],cen[2]-1))
        q=anim.mat_vec(T,tuple(piv[i]+arm[i] for i in range(3)))
        q=(q[0],q[1],q[2]+3)
        q=anim.mat_vec(Y,q);pts.append(tuple(w['loc'][i]+q[i] for i in range(3)))
    off=anim.mat_vec(anim.mat_mul(Y,T),offset)
    return tuple((pts[0][i]+pts[1][i])/2+off[i] for i in range(3))

def part_anchor(actor,t,name='Right Arm',local=(0,0,-1),offset_world=(0,0,0)):
    w=actor.world(t);T=anim.euler_matrix(w['eul']['Torso']);Y=anim.euler_matrix((0,0,w['yaw']))
    piv,_,cen=anim.PARTS[name]
    q=anim.mat_vec(anim.joint_matrix(name,w['eul'][name]),tuple(cen[i]+local[i] for i in range(3)))
    q=anim.mat_vec(T,tuple(piv[i]+q[i] for i in range(3)))
    q=anim.mat_vec(Y,(q[0],q[1],q[2]+3))
    return tuple(w['loc'][i]+q[i]+offset_world[i] for i in range(3))

def close_camera(S,subject,az=0,el=7,size=.75,top=.22,move='push',amount=.07,pose_t=.25):
    return C.shot(S,0,subject,size=size,height='chest',az=az,world_az=True,el=el,
                  fov=50,top_y=top,move=move,amount=amount,drift=.025,
                  pose_t=min(pose_t,S.duration-.01),follow=True)

def camera(S, target, pos, fov=50, target_end=None, pos_end=None):
    """Explicit native orbit camera for set/prop inserts and long establishing views."""
    def orbit(t,p):
        delta=[p[i]-t[i] for i in range(3)];dist=math.sqrt(sum(v*v for v in delta))
        return dict(tx=t[0],ty=t[1],tz=t[2],dist=dist,
                    az=math.degrees(math.atan2(-delta[0],delta[1])),
                    el=math.degrees(math.asin(delta[2]/max(.0001,dist))),fov=fov)
    S.cam=anim.Camera(**orbit(target,pos))
    if target_end is not None or pos_end is not None:
        S.cam.move(0,max(.05,S.duration-.033),**orbit(target_end or target,pos_end or pos))
    return S.cam

def villagers(S,marks,face=None,gesture=None,yaw=0,prefix='citizen'):
    avs=('dad','mom','ben','teacher','skye','gary','lunchlady','fogg')
    result=[]
    for i,p in enumerate(marks):
        a=S.person(f'{prefix}_{i}',role='citizen',avatar=avs[i%len(avs)],loc=p,yaw=yaw,face=face)
        alive(a,S.duration,.65+(i%3)*.25)
        if gesture:
            pose(a,.05+(i%3)*.05,gesture,face=face)
            pose(a,min(S.duration*.65,.7)+(i%2)*.04,
                 {'head.turn':(-1 if i%2 else 1)*12,'head.tilt':(-1 if i%2 else 1)*7})
        result.append(a)
    return result

def walking_crowd(S,marks,delta=(0,6),prefix='walker',gait='walk'):
    crowd=villagers(S,marks,prefix=prefix)
    for i,a in enumerate(crowd):
        x,y=marks[i][:2]
        W.walk(a,-.15*(i%3),x+delta[0],y+delta[1],gait=gait,stop_at_end=False)
    return crowd

def walk_for(a,t,x,y,duration,gait='walk',stop=False):
    """Retimes native walk's gait step parameter, keeping its planted-foot solver.

    No native source is edited. Every invocation receives its own gait dictionary,
    and author-global parameters are restored before another actor is authored.
    """
    dx=x-a.value('root.x',t);dy=y-a.value('root.y',t);D=math.hypot(dx,dy)
    if D<.1:return t
    old=W.P['gaits'][gait];G=dict(old)
    n=max(1,int(round(D/(4*math.sin(math.radians(G['amp']))))))
    stride=D/n;lo=.02;hi=2.0
    for _ in range(24):
        step=(lo+hi)/2
        T=W._profile(D,stride/step,G['accel'],G['decel'])[0]
        if T<duration:lo=step
        else:hi=step
    G['step']=(lo+hi)/2
    old_grid=W.P['grid_fps'];W.P['gaits'][gait]=G;W.P['grid_fps']=0
    try:return W.walk(a,t,x,y,gait=gait,stop_at_end=stop)
    finally:W.P['gaits'][gait]=old;W.P['grid_fps']=old_grid

def make_home_special(S):
    key=S.spec['action'];d=S.duration
    if key=='baker_wait':
        a=S.person('baker',loc=(0,0,.2));seated(a)
        pose(a,0,{'arms.swing':76,'arms.twist':12,'head.nod':12})
        pose(a,d*.5,{'head.turn':16,'head.nod':3},face='smug',dur=.12)
        S.prop('book','book',lambda t:held('book','baker',offset=(0,.25,-.40),rot=(80,0,0),scale=(1.5,1.5,1.5)))
        close_camera(S,a,az=-18,el=9,size=.59,top=.18,amount=.06)
    else:
        a=S.person('hero',loc=(0,0,0),yaw=18)
        pose(a,0,{'torso.pitch':50,'head.nod':25,'arms.swing':16},dur=.01)
        pose(a,d*.24,{'torso.pitch':35,'arms.swing':38,'head.nod':12},dur=.12)
        pose(a,d*.56,{'torso.pitch':0,'arms.swing':70,'head.nod':0},dur=.15)
        S.prop('pack','backpack',lambda t:world('pack',(0,1.3,.1)) if t<d*.24 else
               held('pack','hero',offset=(0,.30,-.7),rot=(0,0,180)))
        camera(S,(0,.5,3.0),(5.5,10.2,6.8),50,(0,.5,3.3),(5.0,9.5,6.6))

def make_street(S):
    key=S.spec['action'];d=S.duration
    if key=='rain_readers':
        actors=[S.person('hero',loc=(0,0,0))]+villagers(S,[(-4,-2,0),(4,-1.5,0),(-1,-6,0),(5,-6,0)])
        for i,a in enumerate(actors):
            pose(a,0,{'rarm.swing':74,'rarm.raise':-18,'larm.swing':8,'head.nod':-4})
            a.move(d*.25,d*.35,{'head.turn':(-1 if i%2 else 1)*12})
            S.prop(f'umbrella_{i}','umbrella',lambda t,i=i,a=a:
                   world(f'umbrella_{i}',part_anchor(a,t),(0,0,i*31)))
        S.action(lambda t:{'rain':1.0})
        close_camera(S,actors[:3],az=-12,el=7,size=.61,top=.15,amount=.08)
    elif key in ('traffic_walk','festival_procession'):
        crowd=walking_crowd(S,[(-6,2,0),(-2,4,0),(2,1,0),(6,3,0),(-5,-3,0),(3,-4,0)],
                             delta=(0,8),prefix='procession')
        if key=='traffic_walk':
            camera(S,(0,5,0),(13,19,23),50,(0,7,0),(12,21,21))
        else:
            camera(S,(0,3,3.0),(1,-13,8),50,(0,5,3.2),(1,-10.5,7.7))
    elif key in ('lottery_closed','lottery_hero'):
        a=S.person('hero',loc=(0,-2,0))
        S.prop('lock','padlock',lambda t:world('lock',(0,-8.0,3.7)))
        if key=='lottery_closed':
            a.show(0,False)
            mayor=S.person('mayor',role='leader',loc=(-3,-6,0),yaw=-100)
            pose(mayor,0,{'rarm.swing':96,'head.nod':4});pose(mayor,d*.5,'arms_crossed')
            camera(S,(0,-7.0,6.0),(9,12,8.5),50,(0,-7.0,6.0),(8,10.5,8))
        else:
            pose(a,.10,'shrug');pose(a,.65,'point',face='talk')
            close_camera(S,a,az=-10,el=3,size=.66,top=.33,amount=.07)
    elif key in ('baker_read_ots','baker_read_front'):
        a=S.person('baker',loc=(0,-1,0))
        pose(a,0,'carry');a.key(0,{'head.nod':18})
        paper(S,a,'news_baker.png')
        if key=='baker_read_ots':
            close_camera(S,a,az=150,el=40,size=.75,top=.15,amount=.10)
        else:
            a.face(d*.22,'shock');pose(a,d*.28,{'head.nod':-7,'torso.pitch':-5},dur=.1)
            close_camera(S,a,az=0,el=4,size=.74,top=.22,amount=.15)
    elif key=='five_oclock':
        a=S.person('courier',loc=(-7,0,0),yaw=-90)
        W.walk(a,0,6,0,gait='carry',stop_at_end=False)
        S.prop('deliverytruck','deliverytruck',lambda t:world('deliverytruck',(-16+28*clamp(t/d),1,0),(0,0,90)))
        S.action(lambda t:{'clock_hour_deg':150,'clock_minute_deg':0})
        camera(S,(8.5,-8,10),(4.5,8,15),48,(8.5,-8,10),(5.1,6.3,14.2))
    elif key=='community_read':
        crowd=villagers(S,[(-4,0,0),(0,-1,0),(4,0,0),(-7,-5,0),(7,-5,0)])
        for i,a in enumerate(crowd):
            pose(a,0,'carry');a.key(0,{'head.nod':16});paper(S,a,ident=f'paper_{i}')
        camera(S,(0,-1.8,3.3),(-10,15,14),50,(0,-1.8,3.5),(-8.5,14,12.5))
    elif key=='hero_neighbors':
        a=S.person('hero',loc=(2,-4,0))
        others=villagers(S,[(-4,2,0),(5,3,0),(-2,-3,0)],face='worried')
        W.walk(a,0,2,4,gait='walk',stop_at_end=False)
        for i,p in enumerate(others):pose(p,.2+i*.1,'arms_crossed',face='worried')
        close_camera(S,a,az=-18,el=5,size=.58,top=.18,amount=.04)
    elif key=='hero_headline':
        a=S.person('hero',face='worried');pose(a,0,'carry')
        S.prop('paper','newspaper',lambda t:held('paper','hero',offset=(0,.4,.65-.9*smooth(t/d))),
               texture='news_hero_headline.png',size=[3.8,3.0])
        pose(a,d*.65,{'arms.swing':66,'head.nod':-3},dur=.15)
        close_camera(S,a,az=0,el=6,size=.88,amount=.08)
    elif key=='hero_walk_news':
        a=S.person('hero',loc=(0,-6,0),face='worried')
        W.walk(a,0,0,6,gait='walk',stop_at_end=False)
        close_camera(S,a,az=0,el=-7,size=.56,top=.23,amount=.05)
    elif key=='hero_left_out':
        a=S.person('hero',face='sad')
        walking_crowd(S,[(-4,2,0),(4,1,0),(-1,5,0)],delta=(0,7))
        pose(a,.18,{'head.turn':-35,'rarm.swing':30},face='worried')
        pose(a,.42,{'head.turn':25,'larm.swing':30},dur=.10)
        close_camera(S,a,az=0,el=6,size=.66,amount=.06)
    else:raise ValueError(key)

def make_baker_retreat(S):
    a=S.person('baker',loc=(0,1.8,0),yaw=180,face='worried')
    W.walk(a,0,0,-4.8,gait='scurry',stop_at_end=False)
    a.key(0,{'root.ground':0})
    a.layer(lambda actor,t:{'root.z':clamp((-actor._raw('root.y',t)+3)/8)*3.2})
    close_camera(S,a,az=0,el=11,size=.62,top=.20,move='pull',amount=.10)

def make_news_exterior(S):
    key=S.spec['action'];d=S.duration
    a=S.person('hero',loc=(0,1,0))
    if key in ('track_record','newsroom_arrive'):
        if key=='newsroom_arrive':W.walk(a,0,0,-3,gait='walk')
        else:pose(a,.22,'point',face='talk')
        camera(S,(0,-5,6.5),(11,21,12),50,(0,-5,7),(9,18.5,11.5))
    elif key=='hero_plan':
        pose(a,0,'think',face='worried');pose(a,d*.55,{'head.turn':-22,'head.tilt':-5},face='smug')
        close_camera(S,a,az=0,el=5,size=.73,top=.18,amount=.09)
    else:
        pose(a,0,'point',face='talk');pose(a,d*.45,'both_arms_up',face='smug')
        pose(a,d*.72,{'rarm.swing':150,'larm.swing':18,'head.turn':-15},dur=.10)
        close_camera(S,a,az=-20,el=-7,size=.69,top=.23,amount=.08)

def make_home_front(S):
    key=S.spec['action'];d=S.duration
    if key=='sandbags':
        workers=[S.person('worker_0',role='citizen',avatar='dad',loc=(-3.2,3.8,0),yaw=180,face='worried'),
                 S.person('worker_1',role='citizen',avatar='grandma',loc=(3.2,3.5,0),yaw=180,face='worried')]
        for i,a in enumerate(workers):
            pose(a,0,'carry')
            walk_for(a,0,a.value('root.x',0),a.value('root.y',0)-1.9,d,gait='carry',stop=True)
            S.prop(f'carried_bag_{i}','sandbag',lambda t,i=i,a=a:
                   held(f'carried_bag_{i}',a.name,offset=(0,.2,-.3),scale=(1.6,1.6,1.6)))
        for i,(x,y,z) in enumerate([(-2,.5,0),(0,.5,0),(2,.5,0),(-1,.5,1.04),(1,.5,1.04)]):
            S.prop(f'bag_{i}','sandbag',lambda t,i=i,x=x,y=y,z=z:world(f'bag_{i}',(x,y,z),scale=(1.6,1.6,1.6)))
        camera(S,(0,2.7,3.2),(0,-13.5,7.2),50,(0,2.5,3.2),(0,-12.5,6.8))
        return
    hero=S.person('hero',loc=(0,-2.3,0),face=None)
    if key in ('watergun_intro','watergun_take'):
        hero.key(0,{'arms.swing':78,'arms.twist':8})
        mayor=S.person('mayor',role='leader',loc=(-3.6,-2.1,0),yaw=-72)
        pose(mayor,0,{'rarm.swing':55,'head.turn':14})
        if key=='watergun_intro':
            W.walk(mayor,0,-2.8,-2.1,gait='walk')
            pose(hero,d*.4,{'head.turn':-25},face='worried')
            S.prop('watergun','watergun',lambda t:held('watergun','hero',offset=(0,.25,-.1),rot=(0,0,90)))
            close_camera(S,[hero,mayor],az=-18,el=7,size=.58,top=.19,amount=.05)
        else:
            pose(mayor,.05,{'rarm.swing':96,'rarm.twist':-24,'torso.pitch':12},dur=.12)
            pose(hero,.24,{'arms.swing':20,'head.turn':-24},face='shock',dur=.13)
            pose(mayor,.43,{'rarm.swing':74,'head.nod':0,'torso.pitch':0},dur=.10)
            S.prop('watergun','watergun',lambda t:held('watergun','hero',offset=(0,.25,-.1),rot=(0,0,90))
                   if t<.26 else held('watergun','mayor','Right Arm',offset=(0,0,-1.1),rot=(-85,0,90)))
            close_camera(S,[hero,mayor],az=17,el=9,size=.64,top=.18,amount=.08)
    elif key=='firetruck_arrive':
        hero.key(0,{'root.y':-4.0});pose(hero,.4,'hands_on_head',face='shock')
        S.prop('firetruck','firetruck',lambda t:world('firetruck',(-16+17*smooth(t/d),7,0),(0,0,90)))
        camera(S,(0,-1,4),(25,37,20),50,(0,0,4),(22,34,18))
    elif key=='firefighters':
        f=S.person('firefighter',role='citizen',avatar='dad',loc=(2,5,0),yaw=180)
        pose(f,0,'point');pose(f,d*.45,{'rarm.swing':125,'larm.swing':30},face='talk')
        pose(hero,d*.20,'shrug',face='worried')
        for i,x in enumerate([-2,0,2]):S.prop(f'bag_{i}','sandbag',lambda t,i=i,x=x:world(f'bag_{i}',(x,-4,.1)))
        close_camera(S,[hero,f],az=0,el=12,size=.62,top=.18,amount=.06)
    elif key in ('accusation_high','accusation_near'):
        hero.key(0,{'root.y':2.5,'root.yaw':180})
        W.walk(hero,0,0,-2.5,gait='walk')
        S.action(lambda t:{'accusation_visible':1})
        if key=='accusation_high':
            camera(S,(0,-3,3.8),(8,21,25),50,(0,-3,4),(6.5,18,21))
        else:
            pose(hero,d*.60,'hands_on_head',face='shock')
            camera(S,(0,-3.5,4),(0,14,10.5),50,(0,-4,4.7),(0,12.5,9.6))
    elif key in ('neighbours_reject','shutters_close'):
        hero.key(0,{'root.x':0,'root.y':5,'root.yaw':180})
        W.walk(hero,0,0,0,gait='walk')
        crowd=villagers(S,[(-6,-4,0),(5,-4,0)],face='worried')
        for a in crowd:
            pose(a,.1,'arms_crossed');W.walk(a,.45,a.value('root.x',0),-7,gait='scurry')
        S.action(lambda t:{'shutter_open':1-smooth((t-.18)/max(.1,d-.22))})
        if key=='neighbours_reject':
            close_camera(S,[hero]+crowd,az=-20,el=10,size=.58,top=.18,amount=.07)
        else:
            camera(S,(0,-5,5),(1,6,6.8),50,(0,-5,5),(1,4.4,6.3))
    elif key=='hero_tears':
        hero.face(0,'teary');pose(hero,0,{'head.nod':8,'arms.raise':2})
        close_camera(S,hero,az=0,el=4,size=.92,top=.19,amount=.08)
    else:raise ValueError(key)

def make_grocery(S):
    d=S.duration
    hero=S.person('hero',loc=(-1,4.3,0),yaw=-135)
    keeper=S.person('keeper',role='shopkeeper',avatar='principal',loc=(3.9,-.2,0),yaw=24,face='worried')
    pose(keeper,0,{'rarm.swing':92,'rarm.twist':-28,'head.nod':6})
    pose(keeper,d*.30,{'head.turn':-18,'rarm.swing':112},face='angry')
    pose(keeper,d*.68,{'rarm.swing':48,'larm.swing':35,'torso.pitch':8},dur=.10)
    pose(hero,d*.2,'shrug',face='worried')
    S.prop('bottle','bottle',lambda t:held('bottle','keeper','Right Arm',offset=(0,0,-1.05),rot=(-90,0,0)))
    S.prop('counter_bottle','bottle',lambda t:world('counter_bottle',(3.9,1.5,3.15),scale=(.65,.65,.65)))
    cam=camera(S,(3.2,-.1,3.9),(-2.2,10.8,7.1),48,(3.4,-.1,4.1),(-1.5,9.9,6.8))
    C.punch(cam,min(.64,d*.5),amount=.15,frames=4,anchor=(.5,.40))

def make_school(S):
    key=S.spec['action'];d=S.duration
    hero=S.person('hero',loc=(0,0,.2),face='worried');seated(hero)
    pose(hero,0,{'arms.swing':45,'head.nod':10})
    if key in ('classroom_high','bullies_laugh'):
        bullies=[S.person(f'bully_{i}',role='pupil',avatar=av,loc=p,face='grin')
                 for i,(av,p) in enumerate(zip(('kai','milo','ben'),[(-2.9,-2.5,0),(0,-3.6,0),(2.9,-2.5,0)]))]
        for i,a in enumerate(bullies):
            pose(a,.07+i*.08,'point',face='grin')
            pose(a,d*.45+i*.04,{'torso.pitch':15,'head.nod':-8,'arms.swing':55,'arms.raise':22},face='joy')
            pose(a,d*.75,{'torso.pitch':-8,'arms.swing':130,'arms.raise':-20},dur=.12)
        if key=='classroom_high':
            hero.face(.4,'worried');pose(hero,.55,{'torso.pitch':20,'head.nod':25,'head.turn':-8,'arms.swing':90})
            for i,(a,release) in enumerate(zip(bullies,(.35,1.10,1.65))):
                pose(a,max(0,release-.20),{'rarm.swing':152,'rarm.twist':-36,'torso.twist':-13},dur=.10)
                pose(a,release-.04,{'rarm.swing':91,'rarm.twist':8,'torso.twist':8},dur=.08)
                end=(-.9+i*.9,1.6,3.12)
                def boat(t,i=i,a=a,release=release,end=end):
                    if t<release:
                        return held(f'boat_{i}',a.name,'Right Arm',offset=(0,0,-1),rot=(0,0,90),scale=(.65,.65,.65))
                    start=part_anchor(a,release)
                    u=clamp((t-release)/.5);p=mix(start,end,u);p[2]+=2.0*math.sin(math.pi*u)
                    return world(f'boat_{i}',p,(0,-22*math.sin(math.pi*u),90+20*u),scale=(.65,.65,.65))
                S.prop(f'boat_{i}','paperboat',boat)
                a.event(release,'paper_boat_release',prop=f'boat_{i}')
            camera(S,(0,-1.3,3.4),(0,14.5,11.8),50,(0,-1.3,3.4),(0,13.9,11.5))
        else:
            hero.show(0,False)
            close_camera(S,bullies,az=0,el=9,size=.61,top=.18,amount=.08)
    elif key=='friend_turns':
        friend=S.person('friend',role='citizen',avatar='ben',loc=(4,.5,.2));seated(friend)
        pose(friend,0,{'head.turn':-32,'arms.swing':45})
        friend.move(.25,.14,{'root.yaw':-55,'head.turn':0},ease='out')
        pose(hero,.32,{'rarm.swing':80,'rarm.twist':-22,'head.turn':-32},face='worried')
        close_camera(S,[friend,hero],az=-28,el=9,size=.62,top=.2,amount=.09)
    elif key in ('desk_exile','teacher_orders'):
        teacher=S.person('teacher',loc=(-3.5,1.5,0),yaw=-26)
        if key=='desk_exile':
            hero.key(0,{'root.y':-6})
            hero.move(0,d,{'root.y':0},ease='linear')
            teacher.key(0,{'root.y':-4.5,'root.yaw':0})
            walk_for(teacher,0,-3.5,1.5,d,gait='carry')
            S.action(lambda t:{'corridor_desk_dy':-6+6*clamp(t/d)})
            pose(teacher,0,{'arms.swing':80,'torso.pitch':15,'head.nod':4})
            pose(teacher,d*.55,{'rarm.swing':105,'larm.swing':35,'torso.pitch':0},face='talk')
            camera(S,(0,-2.3,3),(9,17,11),50,(0,-1,3),(7.5,15,9.7))
        else:
            teacher.key(0,{'root.yaw':20})
            pose(teacher,0,{'larm.swing':55,'larm.twist':20,'rarm.swing':65,'rarm.twist':20},face='angry')
            pose(teacher,d*.55,{'rarm.swing':78,'head.turn':-7},face='angry',dur=.12)
            camera(S,(-3.5,1.5,4.2),(-8.3,10.5,3.4),50,(-3.5,1.5,4.2),(-8.1,10.1,3.4))
    elif key in ('friends_doubt','friends_disbelieve'):
        friends=[S.person(f'friend_{i}',role='pupil',avatar=av,loc=p,face='worried')
                 for i,(av,p) in enumerate(zip(('ben','kai','milo'),[(-4,1,0),(4,1,0),(-1,-4,0)]))]
        for i,a in enumerate(friends):
            pose(a,.08*i,'arms_crossed',face='sus')
            pose(a,d*.50,{'head.turn':-20 if i%2 else 20,'head.nod':-4})
        pose(hero,.1,'shrug',face='talk')
        close_camera(S,[hero]+friends[:2],az=18 if key=='friends_doubt' else -22,el=12,size=.60,top=.20,amount=.07)
    elif key=='hero_defends':
        pose(hero,0,{'arms.swing':90,'arms.twist':14,'head.nod':-8},face='worried')
        pose(hero,d*.30,{'arms.swing':118,'arms.raise':15,'head.tilt':9},face='talk')
        pose(hero,d*.68,{'rarm.swing':150,'larm.swing':60,'head.turn':10},dur=.10)
        close_camera(S,hero,az=0,el=6,size=.85,top=.20,amount=.10)
    else:raise ValueError(key)

def make_pool(S):
    # Source gag: a guarded boy stands on grass beyond a small raised pool.
    # His feet stay planted; the previous invented jump/splash is removed.
    d=S.duration
    hero=S.person('hero',loc=(0,-7.2,0),face='smug')
    hero.key(0,{'root.ground':0,'arms.swing':82,'arms.twist':16,'arms.raise':8,
                'legs.swing':0,'torso.pitch':-3,'head.nod':8})
    hero.move(d*.20,d*.25,{'arms.swing':88,'head.turn':-8,'head.nod':11},ease='smooth')
    hero.move(d*.58,d*.28,{'arms.swing':82,'head.turn':0,'torso.pitch':-5},ease='smooth')
    S.action(lambda t:{'pool_splash':0})
    camera(S,(0,-4,3.5),(0,10.8,6.3),50,(0,-4,3.5),(0,10.6,6.25))

def make_home(S):
    key=S.spec['action'];d=S.duration
    hero=S.person('hero',loc=(0,0,.2));seated(hero)
    mom=S.person('mom',loc=(-3.5,.2,.2));seated(mom)
    dad=S.person('dad',loc=(3.5,.2,.2));seated(dad)
    for a in [hero,mom,dad]:alive(a,d)
    pose(hero,0,{'arms.swing':53,'head.nod':15})
    if key=='breakfast_start':
        # World-to-hands switch occurs only after the lifting arms meet the paper.
        pose(hero,.48,{'arms.swing':80,'arms.twist':10,'head.nod':8},dur=.22)
        def lift_paper(t):
            if t<.48:return world('paper',(0,1.8,3.18),(90,0,0))
            if t<.78:
                u=smooth((t-.48)/.30)
                return world('paper',mix((0,1.8,3.18),hand_anchor(hero,t,(0,.25,.85)),u),(90-35*u,0,0))
            return held('paper','hero',offset=(0,.25,.85),rot=(55,0,0))
        S.prop('paper','newspaper',lift_paper,
               texture='news_hero_headline.png',size=[3.4,2.5])
        S.cam=anim.Camera(tx=0,ty=.5,tz=3.2,dist=17,az=0,el=5,fov=50)
        S.cam.move(0,d,dist=16.2)
    elif key=='breakfast_parents':
        pose(mom,.12,'hands_on_head',face='shock');pose(dad,.22,'shrug',face='worried')
        hero.face(0,'worried');paper(S,hero,offset=(0,.25,.85),rot=(55,0,0))
        close_camera(S,[mom,dad],size=.70,el=6,amount=.05)
    else:
        reader=mom if key=='traffic_reader' else hero
        if reader is mom:hero.show(0,False);dad.show(0,False)
        pose(reader,0,'carry');reader.key(0,{'head.nod':15})
        tex='news_traffic.png' if key=='traffic_reader' else 'news_hero_headline.png'
        if key=='traffic_reader':
            reader.key(0,{'head.turn':20})
            reader.face(0,'neutral')
            S.prop('paper','newspaper',lambda t:held('paper',reader.name,offset=(0,.25,.1),rot=(55,0,0)),
                   texture=tex,size=[2.3,2.8])
        else:paper(S,reader,tex,offset=(0,.25,.85),rot=(55,0,0))
        if key=='breakfast_overhead':
            S.cam=anim.Camera(tx=0,ty=1.7,tz=3.2,dist=8.0,az=180,el=85,fov=46)
            S.cam.move(0,d,dist=6.5,ty=1.8)
        elif key=='breakfast_ots':
            close_camera(S,reader,az=145,el=42,size=.78,top=.17,amount=.10)
        elif key=='breakfast_alarm':
            reader.face(.12,'shock');pose(reader,.18,{'head.nod':-6,'head.turn':-16,'torso.pitch':-5},dur=.12)
            close_camera(S,reader,az=-35,el=10,size=.88,amount=.12)
        elif key=='traffic_reader':
            camera(S,(-3.5,1.1,3.7),(-6.6,5.4,6.3),45,(-3.5,1.1,3.7),(-6.5,5.25,6.2))
        else:close_camera(S,reader,az=0,el=12,size=.57,top=.20,amount=.07)
    for a in [mom,dad]:
        if key!='breakfast_parents' and not (key=='traffic_reader' and a is mom):
            pose(a,0,{'arms.swing':45,'head.nod':7});pose(a,min(.7,d*.6),{'head.turn':18 if a is mom else -18})

def make_newsroom(S):
    key=S.spec['action'];d=S.duration
    editor=S.person('editor',loc=(4,0,.2),yaw=0);seated(editor)
    hero=S.person('hero',loc=(-1.7,3,0),yaw=-118,face='worried')
    pose(editor,0,{'rarm.swing':72,'rarm.twist':24,'larm.swing':12,'head.turn':38})
    alive(editor,d,1.6)
    S.prop('cup','cup',lambda t:world('cup',part_anchor(editor,t,offset_world=(0,.55,-.12)),
                                    (0,0,0),scale=(.75,.75,.9)))
    S.action(lambda t:{'press_spin_deg':(S.spec['in']/FPS+t)*125,
                       'press_paper_feed':.35*((t*1.25)%1)})
    if key in ('hero_plead','hero_kneel','hero_kneel_side'):
        if key!='hero_plead':
            hero._r01_leg_pose=-90
            hero.key(0,{'root.ground':0,'root.z':-1.5,'lleg.swing':-90,'rleg.swing':-90,'torso.pitch':0})
            if key=='hero_kneel':
                hero.key(0,{'root.z':0,'legs.swing':0})
                hero.move(.08,.22,{'root.z':-1.5,'legs.swing':-90,'torso.pitch':9},ease='in')
        pose(hero,0,{'arms.swing':68,'arms.twist':28,'head.nod':-8},face='worried')
        pose(hero,d*.30,{'arms.swing':111,'arms.twist':20,'torso.pitch':15,'head.nod':-16},dur=.12)
        pose(hero,d*.68,{'rarm.swing':135,'larm.swing':70,'head.tilt':8},face='talk',dur=.12)
        if key=='hero_kneel':hero.key(0,{'legs.swing':0});hero.key(.29,{'legs.swing':-90})
        if key=='hero_plead':camera(S,(-1.7,3,3),(8,-2.7,9.5),50,(-1.7,3,3.2),(7.4,-2.4,9.1))
        else:camera(S,(-1.7,3,1.9),(3.0,8.0,5.6),50,(-1.7,3,2.0),(2.6,7.6,5.3))
    elif key=='newsroom_wide':
        W.walk(hero,0,-.4,1.8,gait='walk')
        close_camera(S,[hero,editor,{'pos':(-5,-2,0),'size':(8,6,11)}],az=-24,el=15,size='group',amount=.06)
    elif key=='hero_at_press':
        hero.key(0,{'root.x':-1,'root.y':4,'root.yaw':135})
        pose(hero,0,{'head.nod':-20,'arms.raise':8})
        camera(S,(-4.8,-2,6.4),(-.1,10.0,6.0),50,(-4.8,-2,6.8),(-.2,8.5,6.3))
    elif key=='hero_explains':
        pose(hero,0,'shrug',face='talk');pose(hero,d*.4,'point',face='worried')
        pose(hero,d*.75,{'arms.swing':94,'arms.twist':20,'head.tilt':6},dur=.10)
        close_camera(S,hero,az=-105,el=5,size=.71,top=.20,amount=.08)
    elif key=='press_gears':
        hero.show(0,False);editor.show(0,False)
        camera(S,(-5,-.1,6.0),(-9.4,9.5,8.4),46,(-5,-.1,6.0),(-8.6,7.7,7.9))
    elif key=='press_output':
        hero.show(0,False);editor.show(0,False)
        def delivered_paper(t):
            u=clamp(t/max(1/FPS,d-1/FPS))
            drop=smooth((u-.55)/.45)
            return world('fresh_paper',(-5,3.2+3.5*u,2.60-1.08*drop),(-90,0,180))
        S.prop('fresh_paper','newspaper',delivered_paper,
               texture='news_opening.png',size=[3.0,3.8])
        camera(S,(-5,5.4,1.2),(-4,12.1,13.3),48,(-5,5.4,1.2),(-4,11.9,13.0))
    elif key in ('editor_record','editor_points'):
        if key=='editor_points':
            pose(editor,0,{'larm.swing':144,'larm.raise':-20,'rarm.swing':72,'head.turn':-30},face='talk')
            pose(editor,d*.5,{'head.turn':0,'larm.swing':95},dur=.10)
        else:pose(editor,.2,'shrug',face='talk')
        camera(S,(1.8,-1.5,5.0),(0.5,16,7.3),50,(1.8,-1.5,5.0),(0.9,14.8,7.1))
    else:
        if key!='editor_sips':pose(editor,.25,{'rarm.swing':110,'rarm.twist':30,'head.nod':4},face='talk')
        pose(hero,.3,'shrug',face='worried')
        if key=='editor_sips':
            pose(editor,0,{'rarm.swing':110,'rarm.twist':30,'head.nod':4,'head.turn':-75})
            editor.face(0,'neutral')
            pose(editor,d*.4,{'rarm.swing':75,'head.nod':-3,'head.turn':-75},face='neutral',dur=.15)
        elif key=='editor_final':
            pose(editor,.18,{'larm.swing':87,'larm.twist':-30,'head.turn':-9},face='smug')
        if key=='editor_sips':
            camera(S,(2.8,-.3,2.9),(10,7,5.4),50,(2.8,-.3,2.9),(9.8,6.8,5.3))
        else:
            close_camera(S,editor,az=32 if key=='editor_side' else -12 if key=='editor_final' else 8,
                         el=9,size=.78,amount=.07)

def make_busroad(S):
    key=S.spec['action'];d=S.duration
    if key=='ticket_buy':
        hero=S.person('hero',loc=(0,-3.2,0),yaw=180)
        seller=S.person('seller',role='citizen',avatar='grandma',loc=(0,-7.5,0))
        pose(seller,0,{'rarm.swing':70,'head.nod':4})
        pose(seller,d*.2,{'rarm.swing':94,'head.nod':-2},face='talk')
        pose(hero,d*.34,{'rarm.swing':88,'larm.swing':15},dur=.1)
        S.prop('ticket','ticket',lambda t:held('ticket','seller','Right Arm',offset=(0,0,-1.1),rot=(0,90,0))
               if t<d*.5 else held('ticket','hero','Right Arm',offset=(0,0,-1.1),rot=(0,90,0)))
        camera(S,(0,-7,4.4),(3.5,1.4,6.4),48,(0,-7,4.4),(3.0,.4,6.0))
        return
    hero=S.person('hero',loc=(6,0,0))
    driver=S.person('driver',role='driver',avatar='dad',loc=(3.2,8.7,0),yaw=90)
    bus_track=lambda t:world('bus',(0,0,0))
    if key=='ticket_show':
        hero.key(0,{'root.yaw':-90})
        pose(hero,0,{'rarm.swing':85,'rarm.twist':-12,'larm.swing':5,'head.nod':-3},face='happy')
        pose(hero,d*.65,{'rarm.swing':95,'head.tilt':6},dur=.12)
        S.prop('ticket','ticket',lambda t:held('ticket','hero','Right Arm',offset=(0,0,-1.1),rot=(0,90,0)))
        driver.show(0,False)
        camera(S,(5.3,0,4.2),(20,1,5.4),50,(5.3,0,4.2),(19.3,1,5.35))
    elif key in ('bus_depart','bus_break'):
        hero.show(0,False);driver.show(0,False)
        if key=='bus_depart':
            bus_track=lambda t:world('bus',(0,-12+22*smooth(t/d),0))
            camera(S,(0,4,4),(20,32,11),49,(0,8,4),(19,34,10.6))
        else:
            bus_track=lambda t:world('bus',(0,4+1.2*smooth(t/.25),0))
            camera(S,(0,5,3.8),(26,34,12),50,(0,5.2,3.8),(25,32.5,11.6))
        S.action(lambda t:{'bus_wheel_deg':t*280 if key=='bus_depart' else min(t,.25)*100,
                           'smoke':0 if key=='bus_depart' else .5})
    elif key=='driver_engine':
        hero.show(0,False)
        pose(driver,0,{'torso.pitch':44,'head.nod':17,'arms.swing':82})
        pose(driver,d*.42,{'torso.pitch':20,'rarm.swing':120,'larm.swing':55},face='worried')
        pose(driver,d*.75,{'torso.pitch':38,'arms.swing':80},dur=.1)
        S.action(lambda t:{'bus_hood_open_deg':-58})
        close_camera(S,driver,az=50,el=13,size=.68,top=.20,amount=.08)
    elif key=='driver_defeat':
        hero.show(0,False);driver.key(0,{'root.yaw':0,'root.x':0,'root.y':10})
        pose(driver,.1,'hands_on_head',face='worried')
        pose(driver,d*.56,'shrug',face='sad')
        S.action(lambda t:{'bus_hood_open_deg':-58})
        close_camera(S,driver,az=0,el=4,size=.72,top=.20,amount=.08)
    elif key in ('passengers_push','push_return'):
        hero.show(0,False);driver.show(0,False)
        crowd=villagers(S,[(-2.2,-10.2,0),(0,-10.3,0),(2.2,-10.2,0),(-4.5,-9,0),(4.5,-9,0)])
        for i,a in enumerate(crowd):
            walk_for(a,0,a.value('root.x',0),a.value('root.y',0)+3.4,d,gait='carry')
            a.key(0,{'torso.pitch':22,'head.nod':-8})
            a.layer(lambda actor,t:{'torso.pitch':12,'head.nod':-8})
        leader=crowd[1]
        bus_track=lambda t:world('bus',(0,leader.value('root.y',t)+10.3,0))
        if key=='passengers_push':camera(S,(0,-7.2,3.3),(13,-27,9),50,(0,-4.5,3.2),(12,-24,8.8))
        else:camera(S,(0,-4,3.5),(22,-41,13),50,(0,-1,3.5),(20,-38,12.5))
        S.action(lambda t:{'bus_wheel_deg':t*42})
    elif key=='bus_blame':
        driver.show(0,False);hero.key(0,{'root.x':6,'root.y':2,'root.yaw':0})
        crowd=villagers(S,[(2,0,0),(9,-1,0),(5,-3,0)],face='angry')
        for i,a in enumerate(crowd):pose(a,.15+i*.08,'point',face='angry')
        pose(hero,.1,'shrug',face='worried');pose(hero,d*.5,{'head.nod':14,'arms.swing':10},face='sad')
        close_camera(S,hero,az=-15,el=5,size=.71,top=.19,amount=.08)
    else:raise ValueError(key)
    S.prop('bus','bus',bus_track)

def clap(a,t,d,phase=0):
    pose(a,t,{'arms.swing':82,'arms.twist':26,'head.nod':-5},face='happy')
    for k in range(int(d/.22)+2):
        tt=t+k*.22+phase
        if tt>d:break
        a.move(tt,.10,{'arms.twist':65 if k%2 else 20,'torso.pitch':2 if k%2 else -3},ease='out')

def make_townhall(S):
    key=S.spec['action'];d=S.duration
    mayor=S.person('mayor',role='leader',loc=(0,-3,2),face=None)
    pose(mayor,0,{'rarm.swing':75,'larm.swing':25})
    pose(mayor,.18,{'rarm.swing':130,'rarm.twist':-22,'head.nod':-5},face='talk')
    pose(mayor,d*.53,{'rarm.swing':100,'larm.swing':97,'arms.raise':10},dur=.12)
    if key in ('mayor_wide','mayor_declare','festival_banner','mayor_bans'):
        crowd=villagers(S,[(-5,8,0),(-1.5,10,0),(3,8,0),(6.5,11,0)],yaw=180)
        if key=='mayor_wide':
            camera(S,(0,-1,5),(8,27,10),50,(0,-1,5),(7,25,9.5))
        elif key=='festival_banner':
            pose(mayor,.2,'both_arms_up',face='talk')
            camera(S,(0,-5,10),(0,29,14),50,(0,-5,11),(0,27,14))
        else:
            if key=='mayor_bans':pose(mayor,.1,'point',face='angry')
            close_camera(S,mayor,az=0,el=4,size=.65,top=.18,amount=.07)
    else:
        mayor.show(0,False)
        hero=S.person('hero',loc=(0,7.0,0),face='worried')
        crowd=villagers(S,[(-5,1,0),(0,.5,0),(5,1,0),(-3,-3,1),(3,-3,1)],face='happy')
        if key=='hero_excluded':
            pose(hero,.12,'hands_on_head',face='shock')
            close_camera(S,hero,az=0,el=3,size=.65,top=.20,amount=.10)
        elif key=='crowd_applaud':
            for i,a in enumerate(crowd):clap(a,.03,d,i*.02)
            hero.face(.2,'teary');pose(hero,.3,{'head.nod':12,'arms.raise':2})
            close_camera(S,[hero]+crowd[:3],az=0,el=6,size=.65,top=.18,amount=.08)
        elif key=='crowd_shout':
            hero.show(0,False)
            for i,a in enumerate(crowd):
                pose(a,.04*i,'point',face='angry');pose(a,d*.45,'both_arms_up',face='talk')
            close_camera(S,crowd[:3],az=0,el=6,size=.67,top=.20,amount=.12)
        elif key=='hero_isolated':
            hero.face(0,'teary');pose(hero,0,{'head.nod':8,'arms.raise':2})
            close_camera(S,hero,az=0,el=5,size=.92,top=.19,amount=.10)
        else:raise ValueError(key)

FESTIVAL_CROWD=[(-2,-42,0),(-6,-44,0),(2.5,-45,0),(7,-46,0),
                (-11,-47,0),(12,-43,0),(-16,-38,0),(17,-38,0)]

def festival_people(S,panic=False,thank=False):
    result=[]
    for i,p in enumerate(FESTIVAL_CROWD):
        name='leader' if i==0 else 'baker' if i==1 else f'visitor_{i}'
        role='leader' if i==0 else 'baker' if i==1 else 'citizen'
        av=None if i<2 else ('mom','ben','fogg','lunchlady','skye','gary')[i-2]
        a=S.person(name,role=role,avatar=av,loc=p,yaw=180,face='terror' if panic else None)
        alive(a,S.duration,1.0)
        if panic:
            pose(a,.04*(i%3),'hands_on_head' if i%2 else 'both_arms_up',face='terror')
            pose(a,S.duration*.48,{'head.turn':(-1 if i%2 else 1)*28,'torso.roll':(-1 if i%2 else 1)*6})
        elif thank:
            a.key(0,{'root.yaw':0,'head.nod':-27})
            A.wave(a,.12+(i%3)*.08,n=2,face='happy')
        result.append(a)
    return result

def make_festival(S):
    key=S.spec['action'];d=S.duration
    source_t=S.spec['in']/FPS
    fire_keys={'fire_aerial','crowd_trapped','hero_alarm','hero_looks_down','dam_reveal','wall_gate'}
    end_keys={'wet_look_up','wet_newspaper','hero_relief','crowd_thanks','hero_end'}
    if key in fire_keys:
        S.action(lambda t:{'fire':clamp((source_t+t-131.0)/3.0),'smoke':clamp((source_t+t-131.5)/3.5),
                           'flood':0,'gate_open':0,'wheel_deg':0})
    elif key in end_keys:
        S.action(lambda t:{'fire':0,'smoke':.12,'flow_u':1,'flood':1,'wet':1,'droplets':.15,'gate_open':1,'wheel_deg':1060})
    else:
        S.action(lambda t:{'fire':0,'smoke':0,'flood':0,'gate_open':0,'wheel_deg':0})

    if key in ('festival_establish','reservoir_wide','fire_aerial'):
        if key!='reservoir_wide':
            crowd=festival_people(S,panic=key=='fire_aerial')
            if key=='festival_establish':
                for i,a in enumerate(crowd):
                    p=FESTIVAL_CROWD[i]
                    walk_for(a,0,p[0]+(1 if i%2 else -1)*2.2,p[1]+2.5,d,gait='walk')
            camera(S,(0,-32,4),(27,-78,53),49,(0,-32,4),(23,-73,48))
        else:
            hero=S.person('hero',loc=(12,-7,18),yaw=0)
            walk_for(hero,0,8,-1,d,gait='walk')
            camera(S,(0,5,17),(47,-32,43),50,(0,7,17),(43,-29,40))
    elif key in ('dam_climb_lower','dam_climb_upper'):
        if key=='dam_climb_lower':start=(12,-20,5);end=(12,-13,12)
        else:start=(12,-9,16);end=(12,-7,18)
        hero=S.person('hero',loc=start,yaw=0)
        hero.key(0,{'root.ground':0})
        walk_for(hero,0,end[0],end[1],d,gait='run' if key=='dam_climb_lower' else 'walk')
        hero.layer(lambda a,t,z0=start[2],y0=start[1]:{'root.z':a._raw('root.y',t)-y0})
        if key=='dam_climb_lower':
            camera(S,(12,-16,11),(22,-26,18),49,(12,-12,15),(22,-22,22))
        else:
            camera(S,(12,-8,20),(21,-13,29),48,(12.5,-6.5,20),(21.5,-11.5,28))
    elif key=='hero_crest':
        hero=S.person('hero',loc=(2,4.5,18),yaw=130)
        walk_for(hero,0,1.4,2.2,d,gait='walk')
        close_camera(S,hero,az=180,el=5,size=.62,top=.20,amount=.06)
    elif key in ('valley_view','binoculars'):
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=180)
        S.prop('ground_pack','backpack',lambda t:world('ground_pack',(4.1,2.5,18),(0,0,140)))
        if key=='valley_view':
            pose(hero,.15,{'head.nod':8,'arms.raise':5})
            hero.move(d*.35,.22,{'head.turn':-18,'torso.twist':-6})
            camera(S,(0,-25,12),(0,16,31),50,(0,-27,12),(1.2,15,30.4))
        else:
            pose(hero,0,{'arms.swing':65,'arms.twist':16,'head.nod':4})
            pose(hero,.18,{'arms.swing':140,'arms.twist':30,'head.nod':-2},dur=.16)
            S.prop('binoculars','binoculars',lambda t:held('binoculars','hero',offset=(0,.15,-.3),rot=(0,0,0)))
            close_camera(S,hero,az=180,el=10,size=.65,top=.20,amount=.09)
    elif key=='pie_stall':
        baker=S.person('baker',loc=(20,-30.5,0),yaw=180)
        pose(baker,.12,{'arms.swing':70,'arms.raise':25,'head.nod':-4},face='happy')
        pose(baker,d*.55,{'rarm.swing':105,'larm.swing':50,'head.turn':14},dur=.10)
        visitor=S.person('visitor',role='citizen',avatar='mom',loc=(24,-37,0),yaw=15)
        pose(visitor,.28,'wave',face='happy')
        S.prop('giant_pie','pie',lambda t:world('giant_pie',(20,-33.0,3.25),scale=(2.2,2.2,1.1)))
        camera(S,(20,-32.4,4.4),(25,-47,8.1),48,(20,-32.4,4.6),(24.3,-45,7.8))
    elif key=='stilt_clown':
        clown=S.person('stilt_performer',loc=(-4,-40,5),yaw=180)
        pose(clown,0,{'arms.raise':58,'arms.swing':23,'head.tilt':7},face='happy')
        clown.move(.15,d*.4,{'torso.roll':7,'head.tilt':-8,'rarm.swing':155},ease='smooth')
        clown.move(d*.58,d*.3,{'torso.roll':-5,'head.tilt':8,'larm.swing':150,'rarm.swing':35},ease='smooth')
        villagers(S,[(-9,-43,0),(3,-43,0)],gesture='wave',yaw=180)
        S.prop('background_elephant','elephant',lambda t:world('background_elephant',(8,-38,0),(0,0,90)))
        camera(S,(-4,-40,5.6),(5,-55,9.5),50,(-4,-40,5.6),(4.4,-53.9,9.3))
    elif key=='elephant_rider':
        S.prop('elephant','elephant',lambda t:world('elephant',(0,-40,0),(0,0,90),scale=(1,1,1+.006*math.sin(t*2))))
        rider=S.person('rider',role='citizen',avatar='ben',loc=(.3,-40,5),yaw=180)
        seated(rider);rider.key(0,{'root.z':5})
        A.wave(rider,.1,n=3,face='happy')
        rider.layer(lambda a,t:{'root.z':.035*math.sin(t*2)})
        guide=S.person('guide',role='citizen',avatar='dad',loc=(5,-41,0),yaw=180)
        pose(guide,.1,'wave',face='happy')
        camera(S,(0,-40,5.0),(14,-61,12),50,(0,-40,5.2),(12.8,-59,11.6))
    elif key=='juggler':
        clown=S.person('clown',loc=(-19,-30,2),yaw=180)
        pose(clown,0,{'arms.swing':98,'arms.twist':-18,'head.nod':-9},face='happy')
        for k in range(int(d/.23)+1):
            t=k*.23
            pose(clown,t,{'larm.swing':134 if k%2 else 73,'rarm.swing':73 if k%2 else 134,
                          'head.tilt':-8 if k%2 else 8,'torso.roll':-3 if k%2 else 3},dur=.10)
        for j in range(3):
            def torch(t,j=j):
                u=(t*1.25+j/3)%1
                p=(-20.7+3.4*u,-30.8,5.2+3.4*math.sin(math.pi*u))
                r=(0,360*u,0)
                if j==0 and t>d-.4:
                    v=clamp((t-(d-.4))/.4);p=mix(p,(-27,-27,2.1),v);r=(0,90*v,15*v)
                return world(f'torch_{j}',p,r)
            S.prop(f'torch_{j}','torch',torch)
        pose(clown,d-.25,'hands_on_head',face='shock',dur=.1)
        cam=camera(S,(-19,-30,5.7),(-19,-46,7.2),49,(-19,-30,5.7),(-18.6,-44.8,7.0))
        # The source has a brief same-stage pull around f3891. This remains one
        # authored shot with a native camera move, not an invented hard cut.
        cam.move(1.85,.12,dist=cam.ch['dist'].sample(1.85)*1.10,tz=5.7)
    elif key=='torch_curtain':
        S.prop('fallen_torch','torch',lambda t:world('fallen_torch',(-27,-27,2.1),(0,90,15)))
        S.action(lambda t:{'stage_fire':.15+.55*smooth(t/d),'smoke':.20*smooth(t/d)})
        camera(S,(-27,-27,4.1),(-25,-36,5.5),48,(-27,-27,4.6),(-25.5,-34.8,5.6))
    elif key=='crowd_trapped':
        crowd=festival_people(S,panic=True)
        close_camera(S,crowd[:3],az=180,el=6,size=.70,top=.18,amount=.10)
    elif key in ('hero_alarm','hero_looks_down','dam_reveal'):
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=180,face='shock')
        S.prop('ground_pack','backpack',lambda t:world('ground_pack',(4.1,2.5,18),(0,0,140)))
        if key=='hero_alarm':
            pose(hero,0,'hands_on_head',face='shock');pose(hero,d*.5,{'head.nod':15,'arms.swing':130},face='worried')
            close_camera(S,hero,az=180,el=8,size=.75,top=.18,amount=.10)
        elif key=='hero_looks_down':
            pose(hero,0,{'torso.pitch':28,'head.nod':38,'arms.swing':35})
            pose(hero,d*.5,{'torso.pitch':44,'head.nod':34},dur=.14)
            camera(S,(1.4,-2,12),(1.4,9,31),48,(1.4,-4,9),(1.4,8.4,29))
        else:
            pose(hero,0,{'head.nod':18,'arms.raise':12})
            camera(S,(1.4,1,18),(0,-23,23),48,(0,1,13),(2,-37,23))
    elif key=='wall_gate':
        camera(S,(0,-1,10),(5,-23,12),48,(0,-1,10),(4,-20,11.7))
    elif key=='wet_look_up':
        crowd=festival_people(S)
        for i,a in enumerate(crowd):
            a.key(0,{'root.yaw':0,'head.nod':22,'arms.raise':3})
            pose(a,.08+(i%3)*.035,{'head.nod':-31,'arms.swing':10},face='shock',dur=.14)
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=180)
        camera(S,(-3,-40,5.2),(-3,-58,9),50,(-2,-38,7.5),(-2,-55,10))
    elif key=='wet_newspaper':
        S.prop('paper','newspaper',lambda t:world('paper',(0,-40,.31),(90,0,-12)),
               texture='news_hero_headline.png',size=[4.0,5.3])
        camera(S,(0,-40,.32),(1.1,-39.8,9.8),45,(0,-40,.32),(.8,-39.85,8.9))
    elif key in ('hero_relief','hero_end'):
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=180)
        pose(hero,0,{'arms.raise':6,'head.nod':5})
        pose(hero,d*.22,'shrug',face='talk',dur=.10)
        pose(hero,d*.58,{'arms.swing':16,'arms.raise':6,'head.tilt':7,'head.nod':-3},face='happy',dur=.12)
        close_camera(S,hero,az=180,el=6,size=.66 if key=='hero_relief' else .89,top=.20,amount=.08)
    elif key=='crowd_thanks':
        crowd=festival_people(S,thank=True)
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=180)
        pose(hero,0,'wave',face='happy')
        camera(S,(0,-32,3),(2,15,31),50,(0,-33,3),(3,14.5,30))
    else:raise ValueError(key)

# Source frame boundaries chosen from the already inspected cut-pair contact
# sheets. These are production edit units, not an assertion that every rapid
# optical reframe is a physical source-camera cut. The full manifest records
# the evidence qualification separately. Source intervals of the 3 proofs stay fixed;
# their reconstruction geometry, animation and camera are revisioned for repair.
_SHOT_TEXT='''
192|street|rain_readers|Umbrellas and rain demonstrate the weather forecast
219|home_room|traffic_reader|Mother reads the traffic prediction at breakfast
246|street|traffic_walk|High wide view of neighbours walking instead of driving
282|street|lottery_closed|Closed lottery storefront and ban sign
322|street|lottery_hero|Hero gestures below the lottery ban sign
370|newsroom_exterior|track_record|Newsroom facade and fifty-year record sign
411|street|baker_read_ots|High over-shoulder view of the baker headline
468|street|baker_read_front|Baker reacts to his predicted accident
498|baker_front|baker_retreat|Baker backs toward his front steps to avoid fate
559|home_room|baker_wait|Baker waits indoors in an armchair
594|street|five_oclock|Clock shows five as the bakery delivery passes
831|home_room|breakfast_start|Boy lifts the newspaper from the breakfast table
873|home_room|breakfast_ots|High diagonal over-shoulder view of the hero headline
934|home_room|breakfast_overhead|Straight overhead newspaper insert
970|home_room|breakfast_alarm|Boy turns with alarm while reading
1017|home_room|breakfast_parents|Both parents react to the headline
1039|street|community_read|Crowd gathers and reads the prediction
1077|street|hero_neighbors|Boy walks past worried neighbours
1108|home_front|sandbags|Neighbours prepare bags and barricades
1158|home_front|watergun_intro|Mayor confronts the boy carrying a water gun
1186|home_front|watergun_take|Mayor reaches for and confiscates the water gun
1227|grocery|grocery_refusal|Shopkeeper refuses a water bottle at the counter
1291|home_front|firetruck_arrive|Fire engine arrives outside the white house
1333|home_front|firefighters|Firefighter confronts the boy on the porch
1371|home_front|accusation_high|High wide reveal of accusation across the front door
1423|home_front|accusation_near|Boy approaches and reacts to the accusation
1459|home_front|neighbours_reject|Boy approaches neighbours who withdraw indoors
1521|home_front|shutters_close|Close over-shoulder rejection as the shutters close
1534|home_front|hero_tears|Front reaction of the boy in tears
1546|classroom|classroom_high|High classroom view with paper boats and bullies
1620|classroom|bullies_laugh|Three bullies laugh and gesture
1674|classroom|friend_turns|Best friend turns away from the boy
1720|corridor|desk_exile|Teacher moves the boy to the corridor desk
1758|corridor|teacher_orders|Teacher gestures outside the classroom
1788|corridor|friends_doubt|Friends gather around the exiled pupil
1818|corridor|hero_defends|Close pleading gesture from the boy
1855|pool|pool_gag|Pool insert shows the boy frightened of deep water
1888|corridor|friends_disbelieve|Friends dismiss his explanation
1917|street|hero_headline|The headline paper fills the frame before he lowers it
1959|street|hero_walk_news|Low view of the boy walking toward the newsroom
2011|newsroom_exterior|newsroom_arrive|Newsroom exterior and sign establish his destination
2061|newsroom_interior|newsroom_wide|Boy approaches editor beside the printing press
2097|newsroom_interior|hero_at_press|Low over-shoulder view toward the giant press
2125|newsroom_interior|editor_sips|Seated editor calmly drinks tea
2193|newsroom_interior|hero_explains|Boy explains his predicament by the window
2239|newsroom_interior|hero_plead|High angle from editor to the pleading boy
2271|newsroom_interior|hero_kneel|Boy drops to his knees
2290|newsroom_interior|editor_side|Editor listens in three-quarter profile
2310|newsroom_interior|editor_front|Front view of editor responding with his cup
2358|newsroom_interior|press_gears|Close insert of turning press gears
2419|newsroom_interior|press_output|Fresh newspaper feeds from the printing machine
2448|newsroom_interior|editor_record|Editor and fifty-year sign in a wider frame
2479|newsroom_interior|hero_kneel_side|Kneeling boy appeals again in profile
2512|newsroom_interior|editor_points|Editor points at the record sign
2535|newsroom_interior|editor_final|Editor dismisses the idea of an error
2560|newsroom_exterior|hero_plan|Boy thinks outside the newsroom
2607|newsroom_exterior|hero_resolves|Boy points toward the sign and decides to leave
2668|home_room|hero_pack|Boy picks up his yellow bag in his room
2695|busroad|ticket_buy|Ticket purchase at the barred ticket window
2739|busroad|ticket_show|Boy displays the ticket beside the bus
2779|busroad|bus_depart|Bus drives past the town boundary sign
2827|busroad|bus_break|Bus stops with engine trouble
2845|busroad|driver_engine|Driver inspects the open hood
2884|busroad|driver_defeat|Driver gives up in frustration
2904|busroad|passengers_push|Passengers push the stranded bus
2946|busroad|push_return|Wider view of the group pushing back toward town
2970|busroad|bus_blame|Passengers glare at the boy after the failed escape
3025|townhall|mayor_wide|Mayor addresses the gathered town
3090|townhall|mayor_declare|Closer declaration from the podium
3135|townhall|festival_banner|Wider view reveals the festival announcement
3180|townhall|mayor_bans|Mayor points and excludes the boy
3199|townhall|hero_excluded|Boy reacts alone in front of the crowd
3228|townhall|crowd_applaud|Crowd applauds behind the distressed boy
3273|townhall|crowd_shout|Neighbours jeer and shout their rejection
3316|townhall|hero_isolated|Close view of the boy near tears
3331|festival_dam|festival_establish|Aerial festival layout below the dam
3382|street|festival_procession|Crowd walks toward the celebration
3436|street|hero_left_out|Boy is left standing amid departing neighbours
3456|festival_dam|dam_climb_lower|Boy climbs the steep access stairs
3487|festival_dam|dam_climb_upper|Boy reaches the upper stairs and railing
3507|festival_dam|reservoir_wide|Wide reveal of reservoir crest and wheel
3567|festival_dam|hero_crest|Boy walks along the lonely crest
3600|festival_dam|valley_view|Rear view of boy looking down on the fair
3676|festival_dam|binoculars|Boy raises binoculars to watch the festival
3720|festival_dam|pie_stall|Vendor presents the giant pie
3769|festival_dam|stilt_clown|Stilt performer sways above visitors
3801|festival_dam|elephant_rider|Stationary elephant with waving riders
3832|festival_dam|juggler|Stage performer juggles flaming torches
3927|festival_dam|torch_curtain|Fallen torch ignites the stage curtain
3973|festival_dam|fire_aerial|Aerial view reveals spreading festival fire
4041|festival_dam|crowd_trapped|Terrified visitors are surrounded by flames
4084|festival_dam|hero_alarm|Boy on crest reacts with his hands to his head
4099|festival_dam|hero_looks_down|High rear view down the wall below his feet
4125|festival_dam|dam_reveal|Pulling out reveals the wall and spillway
4161|festival_dam|wall_gate|Close wall and outlet reveal that this is a dam
4462|festival_dam|wet_look_up|Wet mayor and baker look up toward the boy
4492|festival_dam|wet_newspaper|Newspaper lies on wet paving with the predicted headline
4524|festival_dam|hero_relief|Boy relaxes on the crest after saving the town
4578|festival_dam|crowd_thanks|High view from the crest to the grateful crowd
4617|festival_dam|hero_end|Final close reaction of the hero
'''

SHOTS=[]
_rows=[r.split('|',3) for r in _SHOT_TEXT.strip().splitlines()]
for j,(start,variant,action,description) in enumerate(_rows):
    start=int(start)
    stop=int(_rows[j+1][0]) if j+1<len(_rows) else FRAME_COUNT
    for a,b,_ in PROOF_RANGES:
        if start<a<stop:stop=a
    SHOTS.append(dict(id=f'F{start:04d}',**{'in':start,'out':stop},set=variant,action=action,description=description))

def build(shot_id):
    if isinstance(shot_id,int):shot_id=f'F{shot_id:04d}'
    spec=next(s for s in SHOTS if s['id']==shot_id)
    S=StoryScene(spec)
    if spec['action'] in ('baker_wait','hero_pack'):make_home_special(S)
    elif spec['set']=='home_room':make_home(S)
    elif spec['set']=='newsroom_interior':make_newsroom(S)
    elif spec['set']=='newsroom_exterior':make_news_exterior(S)
    elif spec['set']=='street':make_street(S)
    elif spec['set']=='baker_front':make_baker_retreat(S)
    elif spec['set']=='home_front':make_home_front(S)
    elif spec['set']=='grocery':make_grocery(S)
    elif spec['set'] in ('classroom','corridor'):make_school(S)
    elif spec['set']=='pool':make_pool(S)
    elif spec['set']=='busroad':make_busroad(S)
    elif spec['set']=='townhall':make_townhall(S)
    elif spec['set']=='festival_dam':make_festival(S)
    else:raise ValueError(spec)
    return S

def build_shots(ids=None):
    return [build(s['id']) for s in SHOTS if ids is None or s['id'] in ids]

def write_bakes(outdir,ids=None):
    outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=True)
    paths=[]
    for S in build_shots(ids):
        p=outdir/(S.spec['id']+'.json')
        p.write_text(json.dumps(S.bake(FPS),ensure_ascii=False,separators=(',',':'))+'\n')
        paths.append(str(p))
    return paths

def write_manifest(path=None):
    """Write the source-aligned EDL plus render-unit and evidence records."""
    project=R01_ROOT/'project/r01_newspaper'
    ref=json.loads((R01_ROOT/'reference/PROOF_SHOTS.json').read_text())
    visual=R01_ROOT.parent/'REFERENCE_REBUILD/visual'
    candidates=json.loads((visual/'cut_pairs_manifest.json').read_text())
    by_frame={round(c['time']*FPS):c for c in candidates}
    verified={192,322,831,1186,1423,4462}
    edits=[];units=[]
    for spec in SHOTS:
        file=project/'bakes/story'/(spec['id']+'.json')
        d=json.loads(file.read_text());r=d['r01'];n=len(d['frames'])
        assert n==spec['out']-spec['in'],spec['id']
        assert len(r['prop_frames'])==len(r['action_frames'])==n
        assert len({p['id'] for p in r['props']})==len(r['props'])
        prop_ids={p['id'] for p in r['props']}
        for f in r['prop_frames']:
            assert {p['id'] for p in f['props']}==prop_ids,(spec['id'],f['frame'])
            for p in f['props']:
                if p['mode']=='held':assert p['attach_actor'] in d['actors'],(spec['id'],p)
        def finite(x):
            if isinstance(x,dict):return all(finite(v) for v in x.values())
            if isinstance(x,list):return all(finite(v) for v in x)
            return not isinstance(x,float) or math.isfinite(x)
        assert finite(d),spec['id']
        unit=dict(id=spec['id'],kind='new_native_scene',
                  source_in_frame=spec['in'],source_out_frame_exclusive=spec['out'],
                  duration_frames=n,duration_s=n/FPS,set_variant=spec['set'],action=spec['action'],
                  description=spec['description'],bake_path=str(file.relative_to(project)),
                  bake_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),cast_roles=r['cast_roles'],
                  prop_kinds=sorted({p['kind'] for p in r['props']}),
                  action_channels=sorted({k for f in r['action_frames'] for k in f['channels']}))
        units.append(unit)
        c=by_frame.get(spec['in'])
        ev={'status':'adjacent_source_frames_inspected' if spec['in'] in verified else
                      'candidate_boundary_supported_by_before_after_visual_pair',
            'source_boundary_uncertainty_frames':0 if spec['in'] in verified else 3,
            'note':'Production is cut at the stated exact frame. Non-proof source boundaries were not all redecoded adjacently.'}
        if c:ev.update(candidate_id=c['candidate_id'],before_frame=c['before_frame'],after_frame=c['after_frame'],
                       evidence=[str(visual/c['before_path']),str(visual/c['after_path'])])
        edits.append(dict(unit,render_unit=unit['id'],cut_in_evidence=ev,
                          reconstructed_camera_first=d['frames'][0]['cam'],
                          reconstructed_camera_last=d['frames'][-1]['cam']))
    for a,b,name in PROOF_RANGES:
        file=project/'bakes'/(name+'.json')
        d=json.loads(file.read_text())
        assert len(d['frames'])==b-a,(name,len(d['frames']))
        unit=dict(id='REUSE_'+name.upper(),kind='repaired_proof_source_range',proof=name,
                  source_in_frame=a,source_out_frame_exclusive=b,duration_frames=b-a,duration_s=(b-a)/FPS,
                  bake_path=str(file.relative_to(project)),bake_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        units.append(unit)
        src=next(p for p in ref['proofs'] if p['source_in_frame']==a)
        for s in src['shots']:
            edits.append(dict(id=s['id'],kind='proof_internal_shot',render_unit=unit['id'],proof=name,
                              source_in_frame=s['source_in_frame'],source_out_frame_exclusive=s['source_out_frame_exclusive'],
                              duration_frames=s['duration_frames'],duration_s=s['duration_s'],
                              cut_in_evidence=s['cut_in'],source_reference='reference/PROOF_SHOTS.json'))
    edits.sort(key=lambda s:s['source_in_frame']);units.sort(key=lambda s:s['source_in_frame'])
    for seq in (edits,units):
        cur=0
        for s in seq:
            assert s['source_in_frame']==cur,(s['id'],cur)
            cur=s['source_out_frame_exclusive']
        assert cur==FRAME_COUNT
    excluded=[(77,'Same reading angle and subtitle/pose change; verified in proof analysis.'),
              (679,'Continuous fast push in baker front shot; verified in proof analysis.'),
              (860,'Paper-lift action in same breakfast front setup.'),
              (905,'Continuing push in the high diagonal newspaper setup.'),
              (1247,'Fast continuing grocery reframe, no new editorial unit.'),
              (2544,'Continuing editor push; adjacent2543/2544/2545 inspected.'),
              (3299,'Continuing crowd scale change; adjacent3298/3299/3300 inspected.'),
              (3891,'Same-stage rapid pull; reconstructed as camera movement inside F3832.'),
              (4267,'Wheel effort/FX change within same view; verified in proof analysis.')]
    out=dict(schema='r01.full_shots.v1',source_video=ref['source_video'],source_fps=FPS,
             source_resolution=[1080,1920],picture_frames=FRAME_COUNT,picture_duration_s=FRAME_COUNT/FPS,
             frame_convention='zero-based CFR30; ranges are [in,out_exclusive)',
             production_edit_unit_count=len(edits),render_unit_count=len(units),new_native_scene_count=len(SHOTS),
             source_aligned_proof_frames=sum(b-a for a,b,_ in PROOF_RANGES),new_frames=sum(s['out']-s['in'] for s in SHOTS),
             count_qualification='118 production edit units. This is not a claim of 118 independently verified source camera shots; three proofs have18 adjacent-frame-confirmed source edits, other units use visually reviewed scene-detector pairs with the uncertainty below.',
             source_project_status='Only exported reference frames are available. Physical camera travel versus digital reframing, original lenses, 3D assets and engine cannot be uniquely recovered.',
             inspection_scope='Previously inspected41 content blocks,11 cut-pair sheets and3 proof motion strips. Only7 ambiguous remaining candidate boundaries were additionally decoded at n-1/n/n+1. No full realtime playback or audio audition claimed by this authoring task.',
             reconstruction_status='Repair V2 bakes. Preview images require actual rendered visual review and user acceptance before any final film is authorized.',
             excluded_detector_events=[{'source_frame':n,'reason':why} for n,why in excluded],
             render_units=units,shots=edits,
             structural_validation={'coverage_exact':True,'no_gaps_or_overlap':True,'all_numbers_finite':True,
                                    'each_prop_has_absolute_state_every_frame':True,
                                    'held_actor_references_valid':True,'proof_source_intervals_preserved':True})
    path=Path(path) if path else R01_ROOT/'reference/FULL_SHOTS.json'
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    return str(path)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--out',default=str(R01_ROOT/'project/r01_newspaper/bakes/story'))
    p.add_argument('--shots',default='');p.add_argument('--manifest',action='store_true');a=p.parse_args()
    paths=write_bakes(a.out,a.shots.split(',') if a.shots else None)
    print(json.dumps({'bakes_written':len(paths),'directory':a.out,'manifest':write_manifest() if a.manifest else None}))
