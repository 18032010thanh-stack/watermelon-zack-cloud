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
# Visual inspection of the supplied face images found the two brow shapes
# opposite their filenames. Select the existing image by its actual expression;
# do not modify the author's PNGs or renderer.
FACE_FILE_FOR_MEANING = {'angry':'sad', 'sad':'angry'}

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
            return original_face(t,FACE_FILE_FOR_MEANING.get(value,value))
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
                      face_asset_selection=FACE_FILE_FOR_MEANING,
                      prop_frames=pframes,action_frames=aframes,
                      disable_default_props=True,subtitles=False,
                      world_parameters='Estimated reconstruction; no source scene/engine/lens recovered.',
                      source_action=self.spec['action'],observed_action=self.spec.get('description',self.spec['action']),
                      show_fountain=self.spec['action']=='community_read',
                      hide_backpack_for=['hero'] if self.spec['action'] in ('hero_pack','valley_view','binoculars',
                            'hero_alarm','dam_reveal','hero_relief','hero_end','crowd_thanks','pool_gag') else [])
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
    start=orbit(target,pos)
    S.cam=anim.Camera(**start)
    if target_end is not None or pos_end is not None:
        end=orbit(target_end or target,pos_end or pos)
        # atan2 wraps at +/-180. The intended camera move follows the short
        # angular arc rather than crossing the scene through a full orbit.
        if abs(end['az']-start['az'])>180:
            end['az']=start['az']+((end['az']-start['az']+180)%360-180)
        S.cam.move(0,max(.05,S.duration-.033),**end)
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
        # Exact source frames 559/576/593 show empty hands while waiting.
        # The green shapes are shoes, not a book. Keep the waiting action.
        a=S.person('baker',loc=(0,0,.2),face='sad');seated(a)
        pose(a,0,{'arms.swing':42,'arms.twist':4,'head.nod':3},face='sad')
        pose(a,d*.5,{'head.turn':16,'head.nod':0},face='sad',dur=.12)
        camera(S,(0,.2,2.9),(4.5,11.4,6.4),50,(0,.2,2.9),(4.35,11.15,6.3))
    else:
        # The reference bag rests on the bed before it is picked up.
        a=S.person('hero',loc=(-4.5,-1.2,0),yaw=90,face='worried')
        pose(a,0,{'torso.pitch':15,'head.nod':6,'rarm.swing':115,'larm.swing':10},dur=.01)
        pose(a,d*.65,{'torso.pitch':0,'rarm.swing':120,'larm.swing':12,'head.nod':2},dur=d*.30)
        start=(-6.10,.30,2.76)
        def pick_pack(t):
            if t<d*.65:return world('pack',start,(0,0,90),scale=(.65,.65,.65))
            grip=part_anchor(a,t,'Right Arm',local=(0,0,-1),offset_world=(0,0,-1.1))
            if t<d*.88:
                u=smooth((t-d*.65)/(d*.23))
                return world('pack',mix(start,grip,u),(0,0,90),scale=(.65,.65,.65))
            return world('pack',grip,(0,0,90),scale=(.65,.65,.65))
        S.prop('pack','backpack',pick_pack)
        camera(S,(-5.4,-1.2,3.2),(-10.5,7.2,6.9),50,(-5.4,-1.2,3.3),(-10.35,7.0,6.8))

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
        camera(S,(0,-1,4.2),(0,19,7.8),50,(0,-1,4.2),(0,18.5,7.6))
    elif key in ('traffic_walk','festival_procession'):
        positions=[(x,y,0) for y in (1,-2.7,-6.4) for x in (-6,-2,2,6)]
        crowd=walking_crowd(S,positions,delta=(0,5),prefix='procession')
        if key=='traffic_walk':
            camera(S,(0,1,2.5),(0,24,15),50,(0,3,2.6),(0,25,14.2))
        else:
            camera(S,(0,5,3.5),(0,-22.5,8.8),50,(0,8,3.8),(0,-20,8.5))
            for j,a in enumerate((crowd[5],crowd[6])):
                joint='Left Arm' if j==0 else 'Right Arm'
                channel='larm.swing' if j==0 else 'rarm.swing'
                # Native walk authored later arm keys too; keep the real grip
                # raised throughout so balloon bodies remain above the heads.
                a.ch[channel].keys=[];a.key(0,{channel:158})
                a.nospring([channel],0,d)
                for k,col in enumerate(('#ec262d','#2cd83c','#2665df','#e9e32a','#c8a4e9')):
                    ident=f'procession_balloon_{j}_{k}'
                    S.prop(ident,'balloon',lambda t,ident=ident,a=a,k=k,joint=joint:
                           world(ident,part_anchor(a,t,joint),(0,(-55,-20,0,20,55)[k],0),
                                 scale=((.65,.45,.80,.45,.65)[k],)*3),color=col)
    elif key in ('lottery_closed','lottery_hero'):
        if key=='lottery_closed':
            # F282 starts on the locked green ball machine. The black-coated
            # adult enters from screen-right only after the establishing beat.
            # Static lock/chains/sign belong to lottery_repair_v8's acquired set.
            mayor=S.person('mayor',role='lottery_mayor',avatar='teacher',
                           loc=(-7.0,.8,0),yaw=-90)
            mayor.key(0,{'head.nod':6,'rarm.swing':-8,'larm.swing':12})
            mayor.move(.18,.48,{'root.x':-4.03,'root.y':.8},ease='smooth')
            for t,sgn in ((.18,1),(.34,-1),(.50,1),(.66,0)):
                mayor.key(t,{'rleg.swing':sgn*18,'lleg.swing':-sgn*18,
                             'rarm.swing':-sgn*14,'larm.swing':sgn*14})
            mayor.move(.65,.25,{'root.yaw':-145,'head.turn':-8,
                                'torso.pitch':8,'rarm.swing':26,'larm.swing':18})
            mayor.nospring(['root.x','root.y','root.yaw'],0,d)
            # Joint fit of the observed board corners, post and machine foot.
            # A wider lens reproduces the oblique source while keeping the
            # actual camera above the pavement, unlike the fixed-50deg fit.
            camera(S,(-.10364,-3.5,6.01305),(2.27944,14.0,1.38408),60.11599,
                   (-.10364,-3.5,6.01305),(2.252,13.80,1.436))
        else:
            # On the hard cut the child is foreground-left, looking off to
            # screen-left with the screen-left arm already extended sideways.
            a=S.person('hero',loc=(1.65,2.35,0),yaw=0)
            a.key(0,{'rarm.raise':88,'rarm.swing':12,'larm.raise':5,
                     'head.turn':-82,'head.tilt':-3,'legs.raise':3})
            pose(a,.42,{'rarm.raise':69,'rarm.swing':15,'head.turn':-82},dur=.18)
            pose(a,.92,{'rarm.raise':91,'rarm.swing':8,'head.turn':-12,
                        'head.tilt':4},dur=.30)
            a.face(1.15,'smug')
            camera(S,(0,-3.5,4.06),(0,16.2,5.5),50,
                   (0,-3.5,4.06),(0,16.00,5.48))
    elif key in ('baker_read_ots','baker_read_front'):
        a=S.person('baker',loc=(0,-1,0))
        pose(a,0,'carry');a.key(0,{'head.nod':18})
        paper(S,a,'news_baker.png')
        if key=='baker_read_ots':
            a.key(0,{'arms.swing':95,'head.nod':25})
            S.prop_tracks[-1]=lambda t:held('paper','baker',offset=(0,.25,.10),rot=(-58,0,0))
            camera(S,(0,1.1,4.0),(-1.5,-1.3,11.3),52,(0,1.1,4.0),(-1.4,-1.2,11.1))
        else:
            a.face(d*.22,'shock');pose(a,d*.28,{'head.nod':-7,'torso.pitch':-5,'arms.swing':18,'arms.raise':12},dur=.1)
            # The reaction follows the paper falling onto the pavement.
            S.prop_tracks[-1]=lambda t:held('paper','baker',offset=(0,.25,-.30)) if t<d*.20 else world('paper',(-2.4,1.0,.04),(90,0,18))
            close_camera(S,a,az=-35,el=4,size=.70,top=.19,amount=.08)
    elif key=='five_oclock':
        a=S.person('courier',loc=(-7,0,0),yaw=-90)
        W.walk(a,0,6,0,gait='carry',stop_at_end=False)
        S.prop('deliverytruck','deliverytruck',lambda t:world('deliverytruck',(-16+28*clamp(t/d),1,0),(0,0,90)))
        S.action(lambda t:{'clock_hour_deg':-150,'clock_minute_deg':0})
        camera(S,(4,-1,6),(4,27,7.5),48,(4,-1,6),(4,26,7.3))
    elif key=='community_read':
        crowd=villagers(S,[(-4,0,0),(0,-.3,0),(4,0,0),(-7,-4,0),(7,-4,0)])
        for i,a in enumerate(crowd):
            pose(a,0,'carry');a.key(0,{'head.nod':16});paper(S,a,ident=f'paper_{i}')
        camera(S,(0,-2.5,5.1),(0,20.5,6.7),50,(0,-2.5,5.1),(0,20,6.6))
    elif key=='hero_neighbors':
        a=S.person('hero',loc=(-4,-2.2,0),face='sad')
        others=villagers(S,[(-4,2,0),(5,3,0),(-2,-6.2,0)],face='worried')
        walk_for(a,0,3,-2.2,d,gait='walk',stop=False)
        for i,p in enumerate(others):pose(p,.2+i*.1,'arms_crossed',face='worried')
        camera(S,(0,-1.5,3.2),(-1,18,6.2),50,(1,-1.5,3.2),(0,17.5,6.1))
    elif key=='hero_headline':
        a=S.person('hero',face='worried');pose(a,0,'carry')
        S.prop('paper','newspaper',lambda t:held('paper','hero',offset=(0,.4,.65-.9*smooth(t/d))),
               texture='news_hero_headline.png',size=[3.8,3.0])
        pose(a,d*.65,{'arms.swing':66,'head.nod':-3},dur=.15)
        close_camera(S,a,az=0,el=3,size=.54,top=.20,amount=.035)
    elif key=='hero_walk_news':
        a=S.person('hero',loc=(0,-6,0),face='worried')
        W.walk(a,0,0,6,gait='walk',stop_at_end=False)
        close_camera(S,a,az=28,el=-7,size=.55,top=.24,amount=.05)
    elif key=='hero_left_out':
        a=S.person('hero',face='sad')
        crowd=walking_crowd(S,[(-4.6,3,0),(4.6,2,0),(-4,-2,0),(4,-2,0),(-2,6,0),(2,7,0)],delta=(0,5))
        pose(a,.18,{'head.turn':-35,'rarm.swing':30},face='worried')
        pose(a,.42,{'head.turn':25,'larm.swing':30},dur=.10)
        camera(S,(0,2,3.2),(0,18,6),50,(0,2.5,3.2),(0,17.5,5.8))
        for j,p in enumerate(crowd[:4]):
            ident=f'leftout_balloon_{j}'
            S.prop(ident,'balloon',lambda t,ident=ident,p=p:world(ident,part_anchor(p,t),scale=(1.2,)*3),color=('#e73036','#f0e82b','#5b56da','#43c948')[j])
    else:raise ValueError(key)

def make_baker_retreat(S):
    a=S.person('baker',loc=(0,1.8,0),yaw=180,face='worried')
    walk_for(a,0,0,-15.5,S.duration*.85,gait='scurry',stop=True)
    a.key(0,{'root.ground':1})
    a.layer(lambda actor,t:{'root.z':clamp((-actor._raw('root.y',t)+3)/8)*3.2+
                           .08*clamp((-actor._raw('root.y',t)-13.8)/.8)})
    S.action(lambda t:{'door_open_deg':-105*smooth(t/max(.1,S.duration*.28))})
    camera(S,(0,-8,6.2),(5,12,8.0),48,(0,-9,6.2),(4.5,11.5,8.0))

def make_news_exterior(S):
    key=S.spec['action'];d=S.duration
    a=S.person('hero',loc=(0,1,0))
    if key in ('track_record','newsroom_arrive'):
        if key=='newsroom_arrive':
            W.walk(a,0,0,-3,gait='walk')
            camera(S,(0,-8,12.5),(0,66,18),46,(0,-8,12.5),(0,63,17.5))
        else:
            a.key(0,{'root.yaw':180});pose(a,.22,{'rarm.swing':110,'head.nod':-25},face='talk')
            camera(S,(0,-4,7.1),(0,22,9.2),48,(0,-4,7.3),(0,21,9.2))
    elif key=='hero_plan':
        pose(a,0,{'rarm.swing':100,'rarm.twist':60,'rarm.raise':0,'larm.swing':5,'head.tilt':7,'head.nod':9},face='sad');pose(a,d*.55,{'head.turn':-22,'head.tilt':-5},face='smug')
        close_camera(S,a,az=0,el=5,size=.73,top=.18,amount=.09)
    else:
        pose(a,0,'point',face='talk');pose(a,d*.45,'both_arms_up',face='smug')
        pose(a,d*.72,{'rarm.swing':150,'larm.swing':18,'head.turn':-15},dur=.10)
        close_camera(S,a,az=-38,el=-9,size=.64,top=.24,amount=.06)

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
    hero=S.person('hero',loc=(-6.75,-5.8,.9),face=None)
    if key in ('watergun_intro','watergun_take'):
        hero.key(0,{'arms.swing':78,'arms.twist':8})
        mayor=S.person('mayor',role='leader',loc=(-10.5,-5.7,.9),yaw=-20)
        pose(mayor,0,{'rarm.swing':55,'head.turn':14})
        if key=='watergun_intro':
            walk_for(mayor,0,-10.0,-5.7,d,gait='walk',stop=True)
            pose(hero,d*.4,{'head.turn':-25},face='worried')
            S.prop('watergun','watergun',lambda t:held('watergun','hero',offset=(0,.25,-.1),rot=(0,0,90)))
            camera(S,(-8,-5.7,3.7),(-8,8.3,6.5),50,(-8,-5.7,3.7),(-8,7.8,6.4))
        else:
            pose(mayor,.05,{'rarm.swing':96,'rarm.twist':-24,'torso.pitch':12},dur=.12)
            pose(hero,.24,{'arms.swing':20,'head.turn':-24},face='shock',dur=.13)
            pose(mayor,.43,{'rarm.swing':145,'head.nod':0,'torso.pitch':0},face='happy',dur=.10)
            S.prop('watergun','watergun',lambda t:held('watergun','hero',offset=(0,.25,-.1),rot=(0,0,90))
                   if t<.26 else held('watergun','mayor','Right Arm',offset=(0,0,-1.1),rot=(-85,0,90)))
            camera(S,(-8,-5.7,4.2),(-8.7,9.3,6.7),50,(-8,-5.7,4.2),(-8.5,8.8,6.6))
    elif key=='firetruck_arrive':
        pose(hero,.4,'hands_on_head',face='shock')
        S.prop('firetruck','firetruck',lambda t:world('firetruck',(-16+17*smooth(t/d),15,0),(0,0,-90)))
        cam=camera(S,(0,8,4.5),(0,48,10.5),50)
        # Match the moving asset exactly; the native camera's default easing
        # otherwise outruns the truck and clips its nose in mid-shot.
        cam.layer(lambda t:{'tx':-16+17*smooth(t/d)})
    elif key=='firefighters':
        f=S.person('firefighter',role='firefighter',avatar='principal',loc=(-1.0,1.0,0),yaw=180)
        pose(f,0,'point');pose(f,d*.45,{'rarm.swing':125,'larm.swing':30},face='talk')
        pose(hero,d*.20,'shrug',face='worried')
        for i,x in enumerate([-2,0,2]):S.prop(f'bag_{i}','sandbag',lambda t,i=i,x=x:world(f'bag_{i}',(x,-4,.1)))
        camera(S,(-4.5,-3,3.5),(-3.5,14.8,6.5),50,(-4.5,-3,3.6),(-3.5,14.3,6.3))
    elif key in ('accusation_high','accusation_near'):
        hero.key(0,{'root.x':-3.8,'root.y':.5,'root.z':0,'root.yaw':180})
        walk_for(hero,0,-3.8,-6.0,d*.34,gait='walk',stop=True)
        hero.layer(lambda actor,t:{'root.z':.9*clamp((-actor._raw('root.y',t)-4.4)/1.4)})
        S.action(lambda t:{'accusation_visible':1})
        if key=='accusation_high':
            camera(S,(-5.8,-6.4,4.7),(-.8,13.5,19),50,(-5.8,-6.4,4.7),(-1.5,12.8,17.7))
        else:
            hero.move(d*.30,d*.16,{'root.yaw':0},ease='smooth')
            for channel in ('larm.swing','rarm.swing','larm.twist','rarm.twist','larm.raise','rarm.raise'):
                hero.ch[channel].keys=[k for k in hero.ch[channel].keys if k[0]<d*.32]
            # Place the existing hand blocks at the temples before the source
            # reaction frame. The walk spring otherwise leaves them at chest level.
            hero.nospring(['larm','rarm'],d*.34,d)
            pose(hero,d*.34,dict(A._full('hands_on_head'),**{'larm.swing':160,'rarm.swing':160,
                 'larm.twist':28,'rarm.twist':28,'head.nod':3,'head.turn':0}),face='sad',dur=.10)
            camera(S,(-5.7,-5.8,4.7),(-5.7,10.4,6.8),50,(-5.7,-5.8,4.7),(-5.7,9.8,6.6))
    elif key in ('neighbours_reject','shutters_close'):
        hero.key(0,{'root.x':3.69,'root.y':1.5,'root.z':0,'root.yaw':180})
        walk_for(hero,0,3.69,-2.5,d*.55,gait='walk',stop=True)
        crowd=villagers(S,[(-5.9,-4.8,.9),(5.5,-4.8,0)],face='worried')
        for a in crowd:
            pose(a,.1,'arms_crossed')
            if a.name.endswith('_0'):walk_for(a,.45,-6.75,-7.5,max(.25,d-.45),gait='scurry',stop=True)
            else:a.show(d*.65,False)
        if key=='shutters_close':
            for a in crowd:a.show(0,False)
        S.action(lambda t:{'shutter_open':1-smooth((t-.18)/max(.1,d-.22))})
        if key=='neighbours_reject':
            camera(S,(1,-4.6,4.2),(9,15,7.3),50,(1,-4.6,4.2),(8.5,14.4,7.1))
        else:
            camera(S,(3.69,-6.2,8.3),(-.5,17.0,8.5),50,(3.69,-6.2,8.3),(-.4,16.6,8.4))
    elif key=='hero_tears':
        hero.key(0,{'root.x':3.69,'root.y':-1.8,'root.z':0})
        hero.face(0,'sad');pose(hero,0,{'head.nod':8,'arms.raise':2})
        S.action(lambda t:{'shutter_open':0})
        close_camera(S,hero,az=0,el=4,size=.68,top=.18,amount=.045)
    else:raise ValueError(key)

def make_grocery(S):
    d=S.duration
    hero=S.person('hero',loc=(3.55,4.4,0),yaw=-171)
    keeper=S.person('keeper',role='shopkeeper',avatar='principal',loc=(3.9,-.2,0),yaw=12,face='angry')
    pose(keeper,0,{'rarm.swing':92,'rarm.twist':-28,'head.nod':6})
    pose(keeper,d*.30,{'head.turn':-18,'rarm.swing':112},face='angry')
    pose(keeper,d*.68,{'rarm.swing':84,'larm.swing':35,'torso.pitch':8},face='angry',dur=.10)
    pose(hero,d*.2,'shrug',face='worried')
    S.prop('bottle','bottle',lambda t:held('bottle','keeper','Right Arm',offset=(0,0,-1.05),rot=(-90,0,0)))
    S.prop('counter_bottle','bottle',lambda t:world('counter_bottle',(2.6,1.6,3.15),scale=(1.05,1.05,1.05)))
    cam=camera(S,(4.3,.3,3.8),(.4,8.2,8.1),52,(4.3,.3,3.9),(.6,7.7,7.9))
    C.punch(cam,min(.64,d*.5),amount=.07,frames=4,anchor=(.5,.40))

def make_school(S):
    key=S.spec['action'];d=S.duration
    in_class=S.spec['set']=='classroom'
    hero=S.person('hero',loc=(0,0,.2 if in_class else 0),face='worried')
    if in_class:
        seated(hero);pose(hero,0,{'arms.swing':60,'head.nod':10},face='worried')
    else:pose(hero,0,{'arms.swing':5},face='worried')
    if key in ('classroom_high','bullies_laugh'):
        # Source F1582: the three pupils crowd immediately behind the seated
        # hero. Keep these marks through the following reaction cut.
        specs=[('kai','pupil_denim',(-1.62,-.88,.004)),('pizza_guy','pupil_redcap',(.01,-2.32,.004)),('ben','pupil_blond',(2.00,-1.58,.004))]
        bullies=[S.person(f'bully_{i}',role=role,avatar=av,loc=p,face='grin') for i,(av,role,p) in enumerate(specs)]
        for i,a in enumerate(bullies):
            if key=='bullies_laugh' and i==1:continue
            pose(a,.07+i*.08,'point',face='grin')
            pose(a,d*.45+i*.04,{'torso.pitch':10,'head.nod':-5,'arms.swing':58,'arms.raise':14},face='grin')
            pose(a,d*.75,{'torso.pitch':-4,'arms.swing':95,'arms.raise':8},face='grin',dur=.12)
        if key=='classroom_high':
            pose(hero,0,{'torso.pitch':20,'head.nod':15,'head.turn':-8,'arms.swing':90},face='worried')
            bullies[1].layer(lambda a,t:{'head.nod':22,'torso.pitch':10})
            for i,(a,release) in enumerate(zip(bullies,(.35,1.10,1.65))):
                pose(a,max(0,release-.20),{'rarm.swing':152,'rarm.twist':-36,'torso.twist':-13},face='grin',dur=.10)
                pose(a,release-.04,{'rarm.swing':91,'rarm.twist':8,'torso.twist':8},face='grin',dur=.08)
                end=(-.9+i*.9,1.6,3.12)
                def boat(t,i=i,a=a,release=release,end=end):
                    if t<release:return held(f'boat_{i}',a.name,'Right Arm',offset=(0,0,-1),rot=(0,0,90),scale=(.65,.65,.65))
                    start=part_anchor(a,release);u=clamp((t-release)/.5);p=mix(start,end,u);p[2]+=2.0*math.sin(math.pi*u)
                    return world(f'boat_{i}',p,(0,-22*math.sin(math.pi*u),90+20*u),scale=(.65,.65,.65))
                S.prop(f'boat_{i}','paperboat',boat);a.event(release,'paper_boat_release',prop=f'boat_{i}')
            # Native projection fit at local frame37: desk slab spans x20..1027,
            # y1295..1785, and the bowed hero's hair x417..700,y842..1107.
            camera(S,(.0065,2.0,5.848),(-.455,7.84,10.41),50,(.0065,2.0,5.848),(-.455,7.73,10.325))
        else:
            hero.show(0,False);lead=bullies[1]
            lead.key(0,{'root.y':3.8,'root.yaw':0})
            bullies[0].key(0,{'root.x':2.2,'root.y':1.2});bullies[2].key(0,{'root.x':-3.0,'root.y':1.2})
            pose(lead,0,{'rarm.swing':78,'rarm.twist':-20,'larm.swing':4,'head.nod':2},face='sus')
            pose(lead,d*.55,{'rarm.swing':87,'rarm.twist':-16,'larm.swing':9,'head.turn':-7},face='sus')
            camera(S,(.72,3.8,3.55),(.72,12.65,4.8),50,(.72,3.8,3.55),(.72,12.45,4.77))
    elif key=='friend_turns':
        friend=S.person('friend',role='pupil_greencap',avatar='pizza_guy',loc=(4,.5,.2),face='sus');seated(friend)
        pose(friend,0,{'head.turn':-25,'arms.swing':65},face='sus')
        friend.move(.25,.16,{'root.yaw':-45,'head.turn':0},ease='out')
        pose(hero,.32,{'rarm.swing':75,'rarm.twist':-12,'larm.swing':45,'head.turn':-25},face='worried')
        camera(S,(2.3,.3,3.4),(9.8,7.6,6.4),50,(2.3,.3,3.4),(9.66,7.47,6.36))
    elif key in ('desk_exile','teacher_orders'):
        teacher=S.person('teacher',loc=(0,0,0),yaw=0,face='sus')
        if key=='desk_exile':
            teacher.key(0,{'root.y':-6})
            hero.key(0,{'root.x':-3.8,'root.y':-8,'root.yaw':0})
            walk_for(teacher,0,0,0,d,gait='carry')
            walk_for(hero,0,-3.8,-2,d,gait='walk')
            # The same sampled native root drives both desk and teacher. This
            # eliminates the mismatched linear desk/accelerating walk contact.
            S.action(lambda t:{'corridor_desk_dy':teacher.world(t)['loc'][1]})
            pose(teacher,0,{'arms.swing':68,'arms.twist':3,'head.nod':3},face='sus')
            teacher.key(0,{'arms.swing':68,'arms.twist':3,'head.nod':3})
            teacher.nospring(['larm.swing','rarm.swing','larm.twist','rarm.twist'],0,d)
            camera(S,(-1,-3.3,3.6),(-1,15.0,5.4),50,(-1,-1,3.6),(-1,15.6,5.4))
        else:
            teacher.key(0,{'root.x':-1.5,'root.y':1.3,'root.yaw':5})
            hero.key(0,{'root.x':-3.9,'root.y':-1.8})
            pose(teacher,0,{'arms.swing':70,'arms.twist':5,'head.turn':-10},face='sus')
            pose(teacher,d*.55,{'rarm.swing':82,'larm.swing':63,'rarm.twist':5,'head.turn':-14},face='sus',dur=.12)
            camera(S,(-1.5,1.3,3.8),(-3.2,11.5,4.5),50,(-1.5,1.3,3.8),(-3.16,11.25,4.48))
    elif key in ('friends_doubt','friends_disbelieve'):
        hero.key(0,{'root.x':0,'root.y':2.1,'root.z':0,'root.yaw':0,'legs.swing':0})
        specs=[('kai','pupil_denim',(3,-1.1,0)),('ben','pupil_blond',(-3,-1.1,0)),('pizza_guy','pupil_greencap',(1.6,-3.8,0))]
        friends=[S.person(f'friend_{i}',role=role,avatar=av,loc=p,face='sus') for i,(av,role,p) in enumerate(specs)]
        for i,a in enumerate(friends):
            pose(a,0,{'arms.swing':3,'arms.raise':3,'head.nod':-3},face='sus')
            pose(a,d*.55,{'arms.swing':4,'head.turn':-12 if i%2 else 12,'head.nod':-2},face='sus')
        if key=='friends_doubt':
            pose(hero,0,{'arms.swing':42,'arms.raise':18,'head.turn':-10},face='worried')
            pose(hero,d*.55,{'arms.swing':63,'arms.twist':12,'head.turn':0},face='worried')
        else:
            pose(hero,0,{'arms.swing':0,'arms.raise':3,'head.turn':0},face='worried')
        camera(S,(0,.0,3.6),(-.7,16.0,6.6 if key=='friends_doubt' else 7.4),50,(0,.0,3.6),(-.68,15.7,6.55 if key=='friends_doubt' else 7.32))
    elif key=='hero_defends':
        hero.key(0,{'root.y':1.5,'root.z':0,'legs.swing':0})
        pose(hero,0,{'arms.swing':77,'arms.twist':33,'head.nod':-4,'head.turn':-5},face='sus')
        pose(hero,d*.40,{'arms.swing':84,'arms.twist':29,'head.nod':-4,'head.turn':2},face='sus',dur=.10)
        pose(hero,d*.76,{'rarm.swing':91,'rarm.twist':12,'larm.swing':76,'larm.twist':30,'head.turn':-5},face='sus',dur=.10)
        camera(S,(0,1.5,4.4),(0,8.5,4.9),50,(0,1.5,4.4),(0,8.3,4.86))
    else:raise ValueError(key)


def make_pool(S):
    from pool_repair_v7 import make_pool as build_pool
    return build_pool(S)


def make_home(S):
    key=S.spec['action'];d=S.duration
    hero=S.person('hero',loc=(0,0,.2),face='neutral');seated(hero)
    mom=S.person('mom',loc=(-3.5,.2,.2));seated(mom)
    dad=S.person('dad',loc=(3.5,.2,.2));seated(dad)
    for a in [hero,mom,dad]:alive(a,d)
    if key in ('breakfast_start','breakfast_ots','breakfast_overhead','breakfast_alarm'):
        mom.show(0,False);dad.show(0,False)
    pose(hero,0,{'arms.swing':53,'head.nod':15})
    if key=='breakfast_start':
        # World-to-hands switch occurs only after the lifting arms meet the paper.
        pose(hero,.80,{'arms.swing':80,'arms.twist':10,'head.nod':8},dur=.22)
        def lift_paper(t):
            if t<.80:return world('paper',(0,1.8,3.18),(-90,0,0))
            if t<1.10:
                u=smooth((t-.80)/.30)
                return world('paper',mix((0,1.8,3.18),hand_anchor(hero,t,(0,.25,.05)),u),(-90+35*u,0,0))
            return held('paper','hero',offset=(0,.25,.05),rot=(-55,0,0))
        S.prop('paper','newspaper',lift_paper,
               texture='news_hero_headline.png',reverse_texture='news_text_reverse.png',size=[3.4,2.5])
        camera(S,(0,.6,3.9),(0,8.4,5.2),50,(0,.6,3.9),(0,8.1,5.15))
    elif key=='breakfast_parents':
        mom.key(0,{'root.x':-.8});dad.key(0,{'root.x':2.6})
        hero.key(0,{'root.x':-2.2,'root.y':5.2,'root.yaw':180})
        pose(mom,0,{'arms.swing':48,'arms.raise':0,'head.turn':-20},face='neutral')
        pose(dad,0,{'arms.swing':48,'arms.raise':0,'head.nod':4},face='neutral')
        hero.face(0,'worried');paper(S,hero,offset=(0,.25,.85),rot=(55,0,0))
        camera(S,(.9,.5,4.4),(.9,12.0,5.5),50,(.9,.5,4.4),(.9,11.8,5.45))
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
        else:
            # These two inserts see the opposite edge of the same held leaf.
            # Rotate the page in its own plane, leaving its contact plane intact.
            insert=key in ('breakfast_overhead','breakfast_ots')
            page_rot=(90,0,180) if insert else (55,0,0)
            page_height=.1 if insert else -.05 if key=='breakfast_alarm' else .85
            paper(S,reader,tex,offset=(0,.25,page_height),rot=page_rot)
        if key=='breakfast_overhead':
            S.cam=anim.Camera(tx=0,ty=1.8,tz=3.4,dist=10.4,az=180,el=85,fov=46)
            S.cam.move(0,d,dist=10.0,ty=1.8)
        elif key=='breakfast_ots':
            camera(S,(-.35,1.7,3.8),(-3.9,-3.6,10.8),45,(-.35,1.7,3.8),(-3.8,-3.5,10.6))
        elif key=='breakfast_alarm':
            reader.face(.12,'shock');pose(reader,.18,{'head.nod':-6,'head.turn':-16,'torso.pitch':-5},dur=.12)
            camera(S,(0,.6,4.2),(5.5,6.5,6.4),48,(0,.6,4.2),(5.2,6.2,6.3))
        elif key=='traffic_reader':
            camera(S,(-3.5,1.1,3.7),(-6.6,5.4,6.3),45,(-3.5,1.1,3.7),(-6.5,5.25,6.2))
        else:close_camera(S,reader,az=0,el=12,size=.57,top=.20,amount=.07)
    for a in [mom,dad]:
        if key!='breakfast_parents' and not (key=='traffic_reader' and a is mom):
            pose(a,0,{'arms.swing':45,'head.nod':7});pose(a,min(.7,d*.6),{'head.turn':18 if a is mom else -18})

def make_newsroom(S):
    key=S.spec['action'];d=S.duration
    editor=S.person('editor',loc=(-3,0,.2),yaw=0,face='neutral');seated(editor)
    # Seat surface reaches z2.3725. At the former root z.2 the rotated
    # thighs reached z1.67 and sank through it; this root seats their underside.
    editor.key(0,{'root.z':.92})
    hero=S.person('hero',loc=(.2,3.8,.123),yaw=140,face='worried')
    if key!='editor_sips':pose(editor,0,{'rarm.swing':42,'larm.swing':42,'head.turn':-34},face='neutral')
    alive(editor,d,.45)
    # The frontal reply also holds the cup: source2310-2357 lowers it from
    # chest to lap. Other reply/record cuts leave the actual cup on the table.
    if key in ('newsroom_wide','editor_sips','editor_front'):
        if key!='editor_front':
            cup_pose={'rarm.swing':68,'rarm.twist':6,'rarm.raise':2,'larm.swing':10,'head.turn':-58}
            if key=='editor_sips':
                # Rest the saucer on the actual imported arm rail, then lift
                # only the cup. The source retains the saucer below the sip.
                cup_pose.update({'rarm.swing':27,'rarm.twist':12,'rarm.raise':5,
                                 'larm.swing':48,'head.turn':-20})
                editor.key(0,cup_pose)
            else:pose(editor,0,cup_pose,face='neutral')
        def cup_track(t):
            p=part_anchor(editor,t,local=(0,.28,-.72),offset_world=(0,0,.035 if key=='editor_sips' else .17))
            tilt=22*math.sin(math.pi*clamp((t-d*.48)/(d*.32))) if key=='editor_sips' else 0
            return world('cup',p,(tilt,0,0),scale=(.62,.62,.75))
        S.prop('cup','cup',cup_track,saucer=key!='editor_sips')
        if key=='editor_sips':
            S.prop('cup_saucer','saucer',lambda t:world('cup_saucer',(-1.5955,.88975,3.453),scale=(.62,.62,.75)))
    S.action(lambda t:{'press_spin_deg':(S.spec['in']/FPS+t)*125,
                       'press_paper_feed':.35*((t*1.25)%1)})
    if key in ('hero_plead','hero_kneel','hero_kneel_side','hero_explains'):
        hero.key(0,{'root.x':-1.0,'root.y':6.5,'root.yaw':180})
        # Palms stay together ahead of the chest. The former shrug/raised-arm
        # poses changed pleading into surprise and hid the intended gesture.
        kneeling=key in ('hero_kneel','hero_kneel_side')
        turn=(50 if key=='hero_kneel_side' else -25) if kneeling else -10
        plea={'arms.swing':79,'arms.twist':47,'arms.raise':2,'head.nod':-17 if kneeling else -10,'head.turn':turn}
        # Semantic sad selects the author's raised-inner-brow texture via the
        # shared filename mapping; worried's lowered brows read as anger here.
        pose(hero,0,plea,face='sad')
        pose(hero,d*.55,dict(plea,**{'arms.swing':86,'head.nod':-17 if kneeling else -14}),face='sad',dur=.12)
        if kneeling:
            hero._r01_leg_pose=-92
            # A three-degree leg spread removes coplanar torso/leg side faces;
            # the solved root preserves knee contact with the .123-high floor.
            kneel_z=-1.3518214235664938
            hero.key(0,dict(plea,**{'root.ground':0,'root.z':kneel_z,'legs.swing':-92,'legs.raise':3,'torso.pitch':0}))
            hero.nospring(['root.z','lleg.swing','rleg.swing'],0,d)
            if key=='hero_kneel':
                hero.key(0,{'root.z':.123,'legs.swing':0})
                hero.move(.04,.17,{'root.z':kneel_z,'legs.swing':-92},ease='in')
            pos=(8.5,.5,8.0) if key=='hero_kneel_side' else (-10.5,.5,6.2)
            end=(8.32,.62,7.88) if key=='hero_kneel_side' else (-10.32,.62,6.1)
            camera(S,(-1,6.5,1.8),pos,42,(-1,6.5,1.8),end)
        elif key=='hero_plead':
            camera(S,(-1,6.5,2.7),(-3.0,-3.5,8.5),50,(-1,6.5,2.7),(-2.95,-3.25,8.35))
        else:
            editor.show(0,False)
            hero.key(0,{'head.turn':-25})
            hero.key(d*.55,{'head.turn':-25})
            camera(S,(-1,6.5,4.1),(-7.5,.5,6.7),48,(-1,6.5,4.1),(-7.37,.62,6.65))
    elif key=='newsroom_wide':
        hero.key(0,{'root.x':.1,'root.y':5.2,'root.yaw':180})
        W.walk(hero,0,.1,3.8,gait='walk')
        camera(S,(.25,-.3,6.5),(.25,23.8,13.8),50,(.25,-.3,6.5),(.25,23.3,13.65))
    elif key=='hero_at_press':
        # The output stack begins at y4.8. Leave the actor's complete footprint
        # on the floor behind that edge, rather than standing inside the paper.
        hero.key(0,{'root.x':3.5,'root.y':3.6,'root.yaw':180})
        pose(hero,0,{'head.nod':-15,'arms.raise':4,'arms.swing':5},face='neutral')
        camera(S,(3.5,-.3,5.2),(3.5,14.1,6.0),50,(3.5,-.3,5.2),(3.5,13.8,5.98))
    elif key=='press_gears':
        hero.show(0,False);editor.show(0,False)
        camera(S,(6.3,.0,5.2),(9.5,9.8,6.8),44,(6.3,.0,5.2),(9.3,9.4,6.7))
    elif key=='press_output':
        hero.show(0,False);editor.show(0,False)
        def delivered_paper(t):
            u=clamp(t/max(1/FPS,d-1/FPS));drop=smooth((u-.55)/.45)
            return world('fresh_paper',(3.5,3.2+3.5*u,2.60-1.08*drop),(-90,0,180))
        S.prop('fresh_paper','newspaper',delivered_paper,texture='news_opening.png',size=[3.0,3.8])
        camera(S,(3.5,5.4,1.2),(4.5,12.1,13.3),48,(3.5,5.4,1.2),(4.5,11.9,13.0))
    elif key in ('editor_record','editor_points'):
        hero.show(0,False)
        if key=='editor_points':
            pose(editor,0,{'larm.swing':128,'larm.raise':-22,'rarm.swing':42,'head.turn':-22},face='neutral')
            pose(editor,d*.52,{'larm.swing':128,'larm.raise':-22,'rarm.swing':42,'head.turn':0},face='neutral',dur=.10)
        else:
            pose(editor,0,{'arms.swing':42,'arms.raise':36,'head.turn':0},face='neutral')
            pose(editor,d*.6,{'arms.swing':45,'arms.raise':32,'head.nod':-3,'head.turn':0},face='neutral',dur=.12)
        if key=='editor_record':
            editor.key(0,{'head.turn':-20})
            camera(S,(-3.4,-.2,3.7),(.4,11.3,5.7),50,(-3.4,-.2,3.7),(.3,11.05,5.65))
        else:
            camera(S,(-3.35,-.2,3.6),(-3.35,11.5,5.7),50,(-3.35,-.2,3.6),(-3.35,11.25,5.65))
    elif key=='editor_sips':
        hero.show(0,False)
        pose(editor,d*.40,{'rarm.swing':109,'rarm.twist':52,'rarm.raise':5,'larm.swing':48,'head.nod':3,'head.turn':-20},face='neutral',dur=.18)
        pose(editor,d*.83,{'rarm.swing':27,'rarm.twist':12,'rarm.raise':5,'larm.swing':48,'head.turn':-12},face='neutral',dur=.18)
        editor.nospring(['rarm.swing','rarm.twist','rarm.raise'],0,d)
        # Look diagonally across the rocker so the actual press sits behind
        # the editor, as in the source; the record plaque stays outside this cut.
        camera(S,(-3,-.4,3.35),(-7.5,7.2,4.8),50,(-3,-.4,3.35),(-7.43,7.06,4.78))
    elif key in ('editor_side','editor_front','editor_final'):
        hero.show(0,False)
        if key=='editor_front':
            raised={'rarm.swing':68,'rarm.twist':6,'rarm.raise':2,'larm.swing':48,'head.turn':0,'head.nod':-2}
            pose(editor,0,raised,face='neutral')
            editor.key(0,raised)
            # Tuck inward above the armrest first, then lower beside the lap;
            # a straight downward arc put the cup through the rocker post.
            tucked=dict(raised,**{'rarm.twist':35,'rarm.raise':-10,'head.turn':-3,'head.nod':0})
            pose(editor,.20,tucked,face='neutral',dur=.12)
            pose(editor,.32,dict(tucked,**{'rarm.swing':30}),face='neutral',dur=.25)
            editor.nospring(['rarm.swing','rarm.twist','rarm.raise'],0,d)
            # Native mesh projection matches the source's low seated view:
            # hair near y490 and the front boot soles ending near y1820.
            # Looking upward also avoids the former view down onto the lap.
            camera(S,(-2.978,0,4.716),(-2.52,7.02,3.80),50.446,(-2.978,0,4.716),(-2.51,6.88,3.81))
        else:
            # The source still shows both lenses. The prior -48-degree head
            # turn added to the side camera and hid the far eye in profile.
            pose(editor,0,{'arms.swing':12,'head.turn':-8,'head.nod':0},face='neutral')
            editor.move(d*.25,d*.18,{'head.turn':-2},ease='smooth')
            editor.move(d*.6,d*.18,{'head.turn':-12},ease='smooth')
            camera(S,(-3.063,0,4.943),(-7.72,5.57,3.92),56.742,(-3.063,0,4.943),(-7.638,5.439,3.905))
    else:raise ValueError(key)
    if key in ('editor_side','editor_front','editor_record','editor_final','editor_points'):
        # Source reply shots visibly speak; preserve the authored head action
        # while choosing the existing native talking face for the spoken beat.
        editor.face_keys=[]
        editor.face(0,'talk')
        editor.face(max(.03,d-.10),'neutral')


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
        # Observed high, near-left view: hero's back in the lower-left;
        # grey-haired seller is framed behind the upper window bars.
        camera(S,(0,-7,2.352),(-1.889,.671,9.368),48,
               (0,-7,2.352),(-1.86,.53,9.28))
        S.cam.key(0,sx=.05365)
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
        # Low view and a bus parked farther behind the foreground boy: the
        # roof aligns just below his face, as in the station source frame.
        bus_track=lambda t:world('bus',(-10.5,0,0))
        camera(S,(5.3,0,4.7),(20,1,3.1),50,(5.3,0,4.7),(19.7,1,3.1))
    elif key in ('bus_depart','bus_break'):
        hero.show(0,False);driver.show(0,False)
        if key=='bus_depart':
            bus_track=lambda t:world('bus',(0,7-17*smooth(t/d),0),(0,0,180))
            camera(S,(4,10,3.7),(14,43,3.0),49,(4,7,3.7),(14,43,3.0))
        else:
            bus_track=lambda t:world('bus',(0,4+1.2*smooth(t/.25),0))
            camera(S,(0,5,3.8),(-16,31,7.5),50,(0,5.2,3.8),(-15.5,30,7.3))
        S.action(lambda t:{'bus_wheel_deg':math.degrees((17*smooth(t/d) if key=='bus_depart' else 1.2*smooth(t/.25))/.989295),
                           'smoke':0 if key=='bus_depart' else .5})
    elif key=='driver_engine':
        hero.show(0,False)
        pose(driver,0,{'torso.pitch':18,'head.nod':10,'arms.swing':82})
        pose(driver,d*.42,{'torso.pitch':11,'rarm.swing':108,'larm.swing':70},face='worried')
        pose(driver,d*.75,{'torso.pitch':19,'arms.swing':80},dur=.1)
        # The source bonnet remains closed; a red pipe wrench is the visible
        # repair action at the front grille (94.85--95.9 seconds).
        S.prop('engine_wrench','pipe_wrench',lambda t:held('engine_wrench','driver','Right Arm',offset=(0,-.04,-1.02)))
        # Source sees the driver's back/near shoulder, with the grille left.
        close_camera(S,driver,az=-50,el=6,size=.68,top=.20,amount=.04)
        S.cam.key(0,sx=-.08)
    elif key=='driver_defeat':
        hero.show(0,False);driver.key(0,{'root.yaw':0,'root.x':0,'root.y':10})
        pose(driver,.05,'shrug',face='sad')
        pose(driver,d*.46,{'arms.swing':18,'head.nod':10,'head.tilt':-6},face='sad')
        close_camera(S,driver,az=0,el=4,size=.60,top=.23,amount=.05)
    elif key in ('passengers_push','push_return'):
        # Keep the boy/backpack in this story beat. Three people push the rear
        # and two guide the rear flanks; a solid five-wide row hid the vehicle.
        hero.key(0,{'root.x':0,'root.y':-10.3,'root.yaw':0})
        driver.key(0,{'root.x':-4.05,'root.y':-10.21,'root.yaw':0})
        near=S.person('pusher_right',role='citizen',avatar='mom',loc=(4.05,-10.21,0))
        left=S.person('pusher_far_flank',role='citizen',avatar='teacher',loc=(4.7,-1.4,0))
        right=S.person('pusher_right_flank',role='citizen',avatar='dad',loc=(4.7,-5.7,0))
        crowd=[hero,driver,near,left,right]
        for i,a in enumerate(crowd):
            walk_for(a,0,a.value('root.x',0),a.value('root.y',0)+3.4,d,gait='carry')
            extra={'torso.pitch':12,'head.nod':-8}
            if i==0:extra.update({'arms.twist':25})
            elif i==1:extra.update({'larm.swing':-72})
            else:extra.update({'rarm.swing':-72})
            a.layer(lambda actor,t,extra=extra:extra)
        # The acquired bus rear is y=-8. Evaluate actual native hand endpoints
        # so the moving body meets the palms instead of travelling0.8 ahead.
        bus_track=lambda t:world('bus',(0,hand_anchor(hero,t)[1]+7.98,0))
        if key=='passengers_push':camera(S,(0,-6.5,3.2),(-15,-32,7.4),50,(0,-3.1,3.2),(-15,-28.6,7.4))
        else:camera(S,(0,-6,3.2),(-16,-37,8.0),50,(0,-2.6,3.2),(-16,-33.6,8.0))
        S.action(lambda t:{'bus_wheel_deg':math.degrees((hand_anchor(hero,t)[1]-hand_anchor(hero,0)[1])/.989295)})
    elif key=='bus_blame':
        driver.show(0,False);hero.key(0,{'root.x':6,'root.y':2,'root.yaw':0})
        crowd=villagers(S,[(5.2,-3.0,0),(10.0,1.1,0),(10.0,-3.6,0)],face='angry')
        for i,a in enumerate(crowd):pose(a,.15+i*.08,'point',face='angry')
        pose(hero,.1,'shrug',face='worried');pose(hero,d*.42,{'head.nod':10,'head.turn':-35,'arms.swing':10},face='sad')
        camera(S,(7.1,-.5,3.2),(15.0,16.5,6.8),50,(7.1,-.5,3.2),(14.7,16.0,6.7))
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
    mayor=S.person('mayor',role='leader',loc=(.25,-3,2),face=None)
    pose(mayor,0,{'rarm.swing':75,'larm.swing':25})
    pose(mayor,.18,{'rarm.swing':130,'rarm.twist':-22,'head.nod':-5},face='angry' if key=='mayor_bans' else 'happy')
    if key!='festival_banner':pose(mayor,d*.53,{'rarm.swing':100,'larm.swing':97,'arms.raise':10},dur=.12)
    if key in ('mayor_wide','mayor_declare','festival_banner','mayor_bans'):
        # The source keeps an open aisle, with two smaller onlookers by the
        # stairs and two bodies cropped at the nearer edges.
        crowd=villagers(S,[(5.29,-1.75,.07),(-5.53,-1.29,.07),
                          (5.22,6.09,.07),(-3.37,8.11,.07)],yaw=180)
        if key=='mayor_wide':
            camera(S,(0,-2,5.3),(2,23,8.6),50,(0,-2,5.3),(1.8,22,8.3))
        elif key=='festival_banner':
            mayor.key(0,{'root.x':-1.1})
            open_arms=A._full('neutral')
            open_arms.update({'arms.raise':87,'arms.swing':0,'arms.twist':0,'head.nod':-4})
            pose(mayor,.20,open_arms,face='happy',dur=.16)
            mayor.nospring(['larm','rarm'],0,d)
            camera(S,(0,-6.7,10.704),(0,10.331,4.618),73.952,(0,-6.7,10.704),(0,10.181,4.598))
        else:
            if key=='mayor_bans':pose(mayor,.1,'point',face='angry')
            camera(S,(0,-1.8,5.4),(0,13.5,7.2),50,(0,-1.8,5.4),(0,13,7.1))
    else:
        mayor.show(0,False)
        hero=S.person('hero',loc=(0,7.0,0),face='worried')
        crowd=villagers(S,[(-5,1,2),(0,1.2,2),(5,1,2),(-3,-3,2),(3,-3,2)],face='happy')
        if key=='hero_excluded':
            for a in crowd:a.key(0,{'root.yaw':180})
            pose(hero,.12,'hands_on_head',face='shock')
            close_camera(S,hero,az=0,el=3,size=.65,top=.20,amount=.10)
        elif key=='crowd_applaud':
            for i,a in enumerate(crowd):clap(a,.03,d,i*.02)
            hero.face(.2,'sad');pose(hero,.3,{'head.nod':12,'arms.raise':2})
            camera(S,(1,3,5.4),(1,23.5,8.7),50,(1,3,5.4),(1,22.5,8.5))
        elif key=='crowd_shout':
            hero.show(0,False)
            for i,a in enumerate(crowd):
                arm='rarm' if i%2==0 else 'larm';other='larm' if i%2==0 else 'rarm'
                # One raised hand and one hanging arm are unambiguous in the
                # front view; fix the entire upper pose rather than layering
                # a second partial gesture over the point pose.
                shout=A._full('neutral')
                shout.update({arm+'.swing':150+5*(i%3),arm+'.twist':-15,
                              arm+'.raise':-12,other+'.swing':6,other+'.raise':3,
                              'torso.pitch':6,'head.nod':-6})
                a.key(0,shout);a.face(0,'angry');a.nospring(['larm','rarm'],0,d)
                a.move(d*.30,.12,{arm+'.swing':138+5*(i%3)},ease='smooth')
                a.move(d*.65,.12,{arm+'.swing':155+5*(i%3)},ease='smooth')
            camera(S,(0,0,5.3),(0,21,8.6),50,(0,0,5.3),(0,19.7,8.3))
        elif key=='hero_isolated':
            hero.face(0,'sad');pose(hero,0,{'head.nod':8,'arms.raise':2})
            close_camera(S,hero,az=0,el=5,size=.72,top=.15,amount=.06)
        else:raise ValueError(key)

FESTIVAL_CROWD=[(-2,-42,0),(-6,-44,0),(2.5,-45,0),(7,-46,0),
                (-11,-47,0),(12,-43,0),(-16,-38,0),(17,-38,0)]

def festival_people(S,panic=False,thank=False):
    result=[]
    # The close panic beat is the same compact group visible in the fire wide.
    # A front subject and three staggered neighbours read as a trapped crowd,
    # rather than a tidy horizontal row across an empty plaza.
    marks=([(0,-48,0),(-2.65,-44.7,0),(2.65,-44.5,0),(.1,-42.8,0),
            (-8.5,-39.5,0),(8.5,-40,0),(-16,-38,0),(17,-38,0)] if panic else FESTIVAL_CROWD)
    if thank:
        marks=[(-7.5+3*i,-42,0) for i in range(6)]+[(-7.5+3*i,-46.2,0) for i in range(6)]
    for i,p in enumerate(marks):
        name='leader' if i==0 else 'baker' if i==1 else f'visitor_{i}'
        role='leader' if i==0 else 'baker' if i==1 else 'citizen'
        av=None if i<2 else ('mom','ben','fogg','lunchlady','skye','gary')[(i-2)%6]
        a=S.person(name,role=role,avatar=av,loc=p,yaw=180,face='terror' if panic else None)
        alive(a,S.duration,1.0)
        if panic:
            pose(a,.04*(i%3),'hands_on_head' if i%2 else 'both_arms_up',face='terror')
            pose(a,S.duration*.48,{'head.turn':(-1 if i%2 else 1)*28,'torso.roll':(-1 if i%2 else 1)*6})
        elif thank:
            a.key(0,{'root.yaw':0,'head.nod':-27})
            A.wave(a,.12+(i%3)*.08,n=2,face='happy')
        elif i in (3,6):
            # Reused helium-balloon mesh includes its string; the string end is
            # evaluated at the real hand, so it never floats away from its owner.
            ident=f'festival_balloon_{i}'
            S.prop(ident,'balloon',lambda t,a=a,ident=ident:world(
                ident,part_anchor(a,t,'Left Arm',(0,0,-1))),
                color='#e6bd28' if i==3 else '#d94949')
        result.append(a)
    return result

def make_festival(S):
    key=S.spec['action'];d=S.duration
    def juggle_pose(t,j,phase=0):
        u=((t+phase)*1.25+j/3)%1;angle=math.tau*u+math.radians(j*50)
        p=[-21.6+5.2*u-1.05*math.sin(angle),-30.8,
           6+3.75*math.sin(math.pi*u)-1.05*math.cos(angle)]
        # Keep the burning end above the hat while it crosses the centre.
        # At the two side catches this correction fades out to zero.
        fx=p[0]+2.12*math.sin(angle);fz=p[2]+2.12*math.cos(angle)
        p[2]+=max(0,10.1-fz)*smooth((2.2-abs(fx+19))/.45)
        return p,(0,math.degrees(angle),0)
    def wide_performers(crowd):
        # The establishing/crest view contains the same attractions as the
        # later close cuts, rather than a line of idle people on empty paving.
        for i,a in enumerate(crowd):
            if i==1:
                a.key(0,{'root.x':16.35,'root.y':-31.3,'root.yaw':180})
                pose(a,.03,{'arms.swing':70,'arms.raise':25},face='happy')
                continue
            px,py=a.value('root.x',0),a.value('root.y',0)
            tx,ty=(-19,-30) if i in (4,6) else (20,-33) if i in (5,7) else (-4,-40)
            a.key(0,{'root.yaw':math.degrees(math.atan2(-(tx-px),ty-py))})
            if i in (0,3,7):A.wave(a,.1,n=2,face='happy')
        stilt=S.person('wide_stilt',role='stilt_performer',loc=(-4,-40,5),yaw=180)
        pose(stilt,0,{'arms.raise':58,'arms.swing':23,'head.tilt':7},face='happy')
        stilt.layer(lambda a,t:{'torso.roll':4*math.sin(t*2.5),'head.tilt':2*math.sin(t*2.5)})
        juggler=S.person('wide_juggler',role='clown',loc=(-19,-30,2),yaw=180)
        pose(juggler,0,{'arms.swing':98,'arms.twist':-18,'head.nod':-9},face='happy')
        for j in range(3):
            def torch(t,j=j):
                p,r=juggle_pose(t,j)
                return world(f'wide_torch_{j}',p,r)
            S.prop(f'wide_torch_{j}','torch',torch)
        S.prop('wide_elephant','elephant',lambda t:world('wide_elephant',(2,-33,0),(0,0,90)))
        S.prop('wide_pie','pie',lambda t:world('wide_pie',(21.2,-33,3.25),scale=(2,2,2.2)))
        # The reference establishes a seated audience in front of the open
        # stage, in addition to visitors watching the other attractions.
        for i,(dx,row) in enumerate([(-4.8,0),(0,0),(4.8,0),(-4.8,1),(0,1),(4.8,1)]):
            a=S.person('stage_audience_%d'%i,role='citizen',
                       avatar=('mom','ben','fogg','lunchlady','skye','gary')[i],
                       loc=(-19+dx,-36-row*3.2,0),yaw=0)
            seated(a);a.key(0,{'root.z':.60,'arms.swing':20,'head.nod':-4})
            alive(a,d,.25)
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
                    if i==1:continue
                    p=FESTIVAL_CROWD[i]
                    walk_for(a,0,p[0]+(1 if i%2 else -1)*2.2,p[1]+2.5,d,gait='walk')
                wide_performers(crowd)
            if key=='fire_aerial':
                # Read the whole threatened fair against the dam, with the
                # stage behind the trapped group as in the source wide.
                camera(S,(-8,-31,4),(-3,-87,62),57,(-8,-31,4),(-3,-86,61.5))
                S.action(lambda t:{'fire':1.0,'smoke':.86,'stage_fire':1.0})
            else:
                camera(S,(-8,-31,4),(-3,-87,62),57,(-8,-31,4),(-3,-86,61.5))
        else:
            # Native walking can reset root.z while turning. Author the gait
            # at zero, then add the crest elevation exactly once as a layer.
            hero=S.person('hero',loc=(12,-7,0),yaw=0)
            walk_for(hero,0,8,-1,d,gait='walk')
            hero.layer(lambda a,t:{'root.z':18.05})
            camera(S,(0,5,17),(47,-32,43),50,(0,7,17),(43,-29,40))
    elif key in ('dam_climb_lower','dam_climb_upper'):
        if key=='dam_climb_lower':
            start=(12,-20,5);end=(12,-13,12)
            hero=S.person('hero',loc=start,yaw=0)
            hero.key(0,{'root.ground':0})
            walk_for(hero,0,end[0],end[1],d,gait='run')
            hero.layer(lambda a,t,z0=start[2],y0=start[1]:{'root.z':a._raw('root.y',t)-y0+.35})
            cam=camera(S,(12,-20,8.1),(22,-28,16.1),49)
            cam.layer(lambda t:{'ty':hero._raw('root.y',t)+20,
                                'tz':hero._raw('root.y',t)+20})
        else:
            # The upper beat is a two-hand clamber, seen from above/front.
            # Keep the actual palms on the existing landing lip throughout
            # the pull; walking the last stairs lost the source's action.
            hero=S.person('hero',loc=(12,-9,14.5),yaw=0,face='worried')
            hero.key(0,{'root.ground':0,'torso.pitch':45,'arms.swing':140,
                        'arms.raise':0,'head.nod':-23,'lleg.swing':42,'rleg.swing':-18})
            hero.move(.04,d*.82,{'torso.pitch':35,'arms.swing':125,
                                'head.nod':-20,'lleg.swing':28,'rleg.swing':6},ease='smooth')
            hero.nospring(['root','torso','larm','rarm','head','lleg','rleg'],0,d+.2)
            def ledge_grip(a,t):
                e=anim.joint_eulers({c:a._raw(c,t) for c in anim.ALL})
                T=anim.euler_matrix(e['Torso']);palms=[]
                for name in ('Left Arm','Right Arm'):
                    piv,_,cen=anim.PARTS[name]
                    q=anim.mat_vec(anim.joint_matrix(name,e[name]),(cen[0],cen[1],cen[2]-1))
                    q=anim.mat_vec(T,tuple(piv[i]+q[i] for i in range(3)))
                    palms.append((q[0],q[1],q[2]+3))
                py=sum(p[1] for p in palms)/2;pz=sum(p[2] for p in palms)/2
                return {'root.y':-6.94-py-a._raw('root.y',t),
                        'root.z':18.12-pz-a._raw('root.z',t)}
            hero.layer(ledge_grip)
            camera(S,(12,-8.7,18.4),(12.7,-1.0,25.8),49,
                     (12,-8.6,18.5),(12.65,-.9,25.7))
    elif key=='hero_crest':
        hero=S.person('hero',loc=(-5.2,4.5,0),yaw=170,face='sad')
        walk_for(hero,0,-5.5,2.2,d,gait='walk')
        hero.layer(lambda a,t:{'root.z':18.05})
        camera(S,(-5.3,3.6,21.1),(-5.3,-10.2,23.5),48,
                 (-5.5,2.6,21.1),(-5.5,-10.4,23.2))
    elif key in ('valley_view','binoculars'):
        hero=S.person('hero',loc=(-5.5,2.2,18),yaw=180)
        S.prop('ground_pack','backpack',lambda t:world('ground_pack',(-2.8,2.5,18),(0,0,140)))
        if key=='valley_view':
            wide_performers(festival_people(S))
            pose(hero,.15,{'head.nod':8,'arms.raise':5})
            hero.move(d*.35,.22,{'head.turn':-18,'torso.twist':-6})
            camera(S,(-5.5,-27,4),(-5.5,14.5,31),56,(-5.5,-27,4),(-5.5,14.1,30.8))
        else:
            # Source action is seated at the crest with feet over the edge.
            # The architectural ledge supports the pelvis at z18; leg shafts
            # stay in front of the dam rather than intersecting its wall.
            hero._r01_leg_pose=25
            hero.key(0,{'root.y':-2.45,'root.z':16.0,'root.ground':0,'legs.swing':25,'legs.raise':0})
            hero.nospring(['root.z','lleg.swing','rleg.swing'],0,d+.2)
            pose(hero,0,{'arms.swing':65,'arms.twist':16,'head.nod':4})
            pose(hero,.18,{'arms.swing':140,'arms.twist':30,'head.nod':-2},dur=.16)
            S.prop('binoculars','binoculars',lambda t:held('binoculars','hero',offset=(0,.15,-.25),rot=(0,0,0),scale=(.68,.68,.68)))
            close_camera(S,hero,az=180,el=10,size=.42,top=.38,amount=.06)
    elif key=='pie_stall':
        baker=S.person('baker',loc=(16.35,-31.3,0),yaw=180)
        pose(baker,.12,{'arms.swing':70,'arms.raise':25,'head.nod':-4},face='happy')
        pose(baker,d*.55,{'rarm.swing':105,'larm.swing':50,'head.turn':14},dur=.10)
        visitor=S.person('visitor',role='citizen',avatar='mom',loc=(24,-36.7,0),yaw=15)
        pose(visitor,.28,'wave',face='happy')
        S.prop('giant_pie','pie',lambda t:world('giant_pie',(21.2,-33.0,3.25),scale=(2.0,2.0,2.2)))
        # Stand beyond the neighbouring yellow canopy; the previous lens was
        # above that roof and its lower half was a solid occluding yellow slab.
        camera(S,(19.4,-32.4,4.0),(18.5,-44.3,8.0),60,
                 (19.4,-32.4,4.0),(18.5,-44.0,7.9))
    elif key=='stilt_clown':
        clown=S.person('stilt_performer',loc=(-4,-40,5),yaw=180)
        pose(clown,0,{'arms.raise':58,'arms.swing':23,'head.tilt':7},face='happy')
        clown.move(.15,d*.4,{'torso.roll':7,'head.tilt':-8,'rarm.swing':155},ease='smooth')
        clown.move(d*.58,d*.3,{'torso.roll':-5,'head.tilt':8,'larm.swing':150,'rarm.swing':35},ease='smooth')
        watchers=villagers(S,[(-7.8,-40,0),(0,-42,0)],gesture='wave',yaw=180)
        S.prop('stilt_balloon','balloon',lambda t:world('stilt_balloon',
            part_anchor(watchers[1],t,'Left Arm',(0,0,-1))),color='#e1bd27')
        S.prop('background_elephant','elephant',lambda t:world('background_elephant',(2,-33,0),(0,0,90)))
        camera(S,(-4,-40,5.6),(5,-55,9.5),50,(-4,-40,5.6),(4.4,-53.9,9.3))
    elif key=='elephant_rider':
        S.prop('elephant','elephant',lambda t:world('elephant',(0,-40,0),(0,0,90),scale=(1,1,1+.006*math.sin(t*2))))
        rider=S.person('rider',role='citizen',avatar='ben',loc=(.3,-40,6.65),yaw=270)
        seated(rider);rider.key(0,{'root.z':6.65,'legs.raise':22,'head.turn':-50})
        A.wave(rider,.1,n=3,face='happy')
        rider.layer(lambda a,t:{'root.z':.035*math.sin(t*2)})
        guide=S.person('guide',role='citizen',avatar='dad',loc=(7.5,-43.5,0),yaw=180)
        pose(guide,.1,'wave',face='happy')
        camera(S,(1.5,-40,5.6),(17,-66,14),52,(1.5,-40,5.6),(16,-64.5,13.6))
    elif key in ('juggler','torch_curtain'):
        is_curtain=key=='torch_curtain'
        phase_offset=(3927-3832)/FPS if is_curtain else 0
        clown=S.person('clown',loc=(-19,-30.4,2),yaw=180)
        pose(clown,0,{'arms.swing':98,'arms.twist':-18,'head.nod':-9},face='happy')
        for k in range(int(d/.23)+1):
            t=k*.23
            pose(clown,t,{'larm.swing':134 if k%2 else 73,'rarm.swing':73 if k%2 else 134,
                          'head.tilt':-8 if k%2 else 8,'torso.roll':-3 if k%2 else 3},dur=.10)
        for j in range(3):
            def torch(t,j=j):
                u=((t+phase_offset)*1.25+j/3)%1
                angle=math.tau*u+math.radians(j*50)
                # Trajectory follows the centre of the rotating torch, keeping
                # three silhouettes separated above the face rather than piling
                # all of the flames across the clown's hat.
                p,r=juggle_pose(t,j,phase_offset)
                if is_curtain and j==0:
                    # F3927 cuts to the left curtain, following one falling
                    # club through the close insert. Keep its impact on the
                    # visible cloth, before any flood/steam exists.
                    if t>.45:
                        start,rotation=juggle_pose(.45,j,phase_offset)
                        u=clamp((t-.45)/max(.01,d-.45-.033))
                        p=mix(start,(-23.5,-27.62,2.15),u)
                        p[2]+=3.8*math.sin(math.pi*u)
                        r=(0,rotation[1]+(-90-rotation[1])*u,0)
                return world(f'torch_{j}',p,r)
            S.prop(f'torch_{j}','torch',torch)
        if is_curtain:
            pose(clown,1.00,'hands_on_head',face='shock',dur=.12)
            S.action(lambda t:{'stage_fire':.30*smooth((t-1.32)/max(.1,d-1.32)),
                               'smoke':0})
            cam=camera(S,(-19,-30,6.14),(-19,-39.78,11.37),85.24)
            def follow_torch(at,duration,target,position,fov):
                delta=[position[i]-target[i] for i in range(3)]
                distance=math.sqrt(sum(v*v for v in delta))
                az=math.degrees(math.atan2(-delta[0],delta[1]))
                previous=cam.ch['az'].sample(at)
                az=previous+((az-previous+180)%360-180)
                cam.move(at,duration,tx=target[0],ty=target[1],tz=target[2],
                         dist=distance,az=az,
                         el=math.degrees(math.asin(delta[2]/distance)),fov=fov)
            # Source 131.35..131.95 tilts upward after the bad throw, then
            # 131.95..132.25 follows the club down into the left curtain.
            follow_torch(.43,.46,(-20.3,-28,10.0),(-20.1,-39.0,11.2),62)
            follow_torch(.89,.20,(-22.0,-27.5,11.2),(-22.3,-38.0,11.1),58)
            follow_torch(1.09,.30,(-24.0,-27.3,4.4),(-24.0,-38.5,8.1),58)
        else:
            cam=camera(S,(-19,-30,6.14),(-19,-39.78,11.37),85.24,
                         (-19,-30,6.14),(-18.92,-39.56,11.26))
            # Same-stage short pull recorded inside this production unit.
            cam.move(1.85,.12,dist=cam.ch['dist'].sample(1.85)*1.025,tz=6.14)
    elif key=='crowd_trapped':
        crowd=festival_people(S,panic=True)
        camera(S,(0,-45.4,3.2),(0,-63,6.6),39,(0,-45.4,3.3),(0,-61.6,6.3))
    elif key in ('hero_alarm','hero_looks_down','dam_reveal'):
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=180,face='shock')
        S.prop('ground_pack','backpack',lambda t:world('ground_pack',(-2.8,2.5,18),(0,0,140)))
        if key=='hero_alarm':
            # The reaction continues the seated binocular beat before the boy
            # gets up to inspect the gate; the ledge supports the same pelvis.
            hero._r01_leg_pose=25
            hero.key(0,{'root.x':-5.5,'root.y':-2.45,'root.z':16.0,'root.ground':0,
                        'legs.swing':25,'legs.raise':0})
            hero.nospring(['root.z','lleg.swing','rleg.swing'],0,d+.2)
            pose(hero,0,'hands_on_head',face='shock');pose(hero,d*.5,{'head.nod':15,'arms.swing':130},face='worried')
            close_camera(S,hero,az=180,el=8,size=.60,top=.23,amount=.06)
        elif key=='hero_looks_down':
            hero.key(0,{'root.x':-11,'root.y':-1.25,'root.z':18.05,'root.ground':1,'root.yaw':205})
            pose(hero,0,{'torso.pitch':28,'head.nod':38,'arms.swing':35})
            pose(hero,d*.5,{'torso.pitch':44,'head.nod':34},dur=.14)
            camera(S,(-8.147326733,-7.367577562,8),(-10.964781812,-1.325525649,38),40,
                     (-8.041672168,-7.594154509,7.8),(-10.953042415,-1.350700866,37.8))
        else:
            pose(hero,0,{'head.nod':18,'arms.raise':12})
            camera(S,(2.03,-.5,14.25),(1.97,-10.75,14.37),42,
                     (2.05,-.5,14.27),(1.99,-10.95,14.39))
    elif key=='wall_gate':
        hero=S.person('hero',loc=(1.4,2.2,18),yaw=0)
        pose(hero,0,{'head.nod':12,'arms.swing':18})
        camera(S,(0,2,12),(8,-34,10),60,(0,2,12),(7.5,-32.5,10.3))
    elif key=='wet_look_up':
        crowd=festival_people(S)
        for i,a in enumerate(crowd):
            if i<2:continue
            a.key(0,{'root.x':8+(i-2)*3.4,'root.y':-42,
                     'root.yaw':0,'head.nod':22,'arms.raise':3})
            pose(a,.08+(i%3)*.035,{'head.nod':-27,'arms.swing':10},face='shock',dur=.14)
        # Two citizens frame the bottom of a low upward view. The boy and
        # wheel must remain visible together above the real height of the dam.
        for a,x,y,yaw,turn in ((crowd[0],-6.10,-25.414,-130,36.7),
                               (crowd[1],-3.60,-25.414,130,-43.3)):
            a.key(0,{'root.x':x,'root.y':y,'root.yaw':yaw,'head.nod':-8})
            pose(a,0,{'head.nod':-8,'head.turn':turn,'arms.swing':3,'arms.raise':0},face='shock',dur=.01)
            pose(a,.10,{'head.nod':-48,'head.turn':turn},face='shock',dur=.22)
            a.nospring(['head'],0,d+.2)
        # Shot-specific taller crest, re-coursed from existing dam masonry by
        # wet_lookup_v8. Actors retain scale1; the feet meet its real walkway.
        hero=S.person('hero',loc=(-4.497,-1.0,35.4),yaw=180,face='happy')
        hero.key(0,{'root.ground':0});hero.nospring(['root.z'],0,d+.2)
        pose(hero,0,{'arms.swing':122,'arms.raise':15,'torso.pitch':0,'head.nod':7},face='happy')
        camera(S,(-4.93,0,17.108),(-4.93,-33.55,4.2),66.528,
                 (-4.93,0,17.108),(-4.93,-33.41,4.2))
    elif key=='wet_newspaper':
        # The folded page spans z=.08..18, entirely below the shallow surface
        # at z=.29. No panel crosses the water plane and produces blue strips.
        S.prop('paper','newspaper',lambda t:world('paper',(0,-55,.18),(90,0,-12)),
               texture='news_hero_headline.png',size=[5.3,4.0])
        cam=camera(S,(0,-55,.32),(.12,-54.45,14.7),45,
                   (0,-55,.32),(.10,-54.5,14.0))
        cam.key(0,sy=.12)
    elif key in ('hero_relief','hero_end'):
        hero=S.person('hero',loc=(-5.5,2.2,18),yaw=0,face='happy')
        if key=='hero_relief':
            pose(hero,0,'hands_on_head',face='happy')
            pose(hero,d*.65,{'arms.swing':35,'arms.raise':8,'head.nod':-2},face='happy',dur=.15)
        else:
            pose(hero,0,'both_arms_up',face='happy')
            pose(hero,d*.38,{'head.tilt':5,'torso.roll':2,'head.nod':-3},face='happy',dur=.12)
        camera(S,(-5.5,2.2,21.0),(-5.5,13.8,24.3),48,
                 (-5.5,2.2,21.0),(-5.5,13.0,24.0))
    elif key=='crowd_thanks':
        crowd=festival_people(S,thank=True)
        hero=S.person('hero',loc=(-5.5,2.2,18),yaw=180)
        pose(hero,0,'wave',face='happy')
        camera(S,(0,-44,2.5),(-5.5,1.0,30),43,(0,-44,2.5),(-5.1,.5,29.4))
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
             source_project_status='Reference video and exported frames are available; the original 3D project and exact source assets are not. Physical camera travel versus digital reframing and original lenses cannot be uniquely recovered.',
             inspection_scope='Previously inspected41 content blocks,11 cut-pair sheets and3 proof motion strips. Only7 ambiguous remaining candidate boundaries were additionally decoded at n-1/n/n+1. No full realtime playback or audio audition claimed by this authoring task.',
             reconstruction_status='User authorized production through final video on 2026-12-11. This permission supersedes the earlier image-approval gate; visual and motion quality remain subject to the three-pass review.',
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
