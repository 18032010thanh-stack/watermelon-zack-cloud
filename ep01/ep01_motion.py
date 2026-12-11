"""EP01 authored motion. Absolute frames, shared contacts, no raster assets.

Coordinates are the Master's unzoomed 1080x1920 image-plane world.  Stage.foot
is the only stair projection and camera transforms are exclusively renderer-side.
Foot metadata distinguishes intentional dragging/airborne poses from stance.
"""
from __future__ import annotations

import math
from copy import deepcopy
import base_motion as bm
from canvas import mix as color_mix
from ep01_contract import EVENTS

FPS = 30
FRAME_COUNT = 1107
_AUTHORED_EVENTS = {'trophy_touch':128,'mirror_assist':208,'mirror_break':230,
    'npc_parry':285,'npc_dodge':310,'npc_kick':338,'clock_setup':470,
    'trip':510,'support':516,'chain_attach':560,'hand_grab':600,'chain_break':720,
    'hand_release':756,'shadow_contact':805,'shadow_repel':836,'clock_throw':878,
    'clock_catch':897,'clock_return':929,'clock_hit':946,'final_block':984,'final_push':1013}
assert all(EVENTS.get(k)==v for k,v in _AUTHORED_EVENTS.items()), 'Motion/audio event contract drift'

PROGRESS_KEYS = [
    (0,0.0),(75,3.7),(128,6.0),(165,7.2),(208,8.6),(230,9.0),
    (255,10.0),(285,11.5),(310,12.3),(338,13.0),(360,14.1),
    (390,15.25),(450,17.0),(470,18.0),(500,18.8),(516,19.05),
    (540,19.4),(560,19.65),(590,19.3),(600,19.25),(660,19.1),
    (700,19.25),(720,19.3),(740,19.75),(756,20.5),(780,21.3),
    (805,21.8),(826,21.68),(836,22.0),(855,22.8),(878,23.3),
    (897,23.4),(929,23.5),(946,23.6),(960,23.7),(984,24.1),
    (1013,24.3),(1030,25.0),(1050,25.8),(1107,28.8),
]
MOTIVATION_OFFSETS = [
    (0,-1.6),(18,-.45),(38,1.0),(58,2.8),(75,2.8),(100,3.0),
    (128,3.15),(145,2.7),(165,2.35),(190,2.0),(204,1.5),
    (208,1.25),(220,-.8),(230,-1.3),(250,-.9),(275,.1),(295,.5),
    (310,.8),(338,1.3),(360,1.4),(395,.25),(425,-1.3),(450,-1.35),
    (480,.9),(500,1.5),(510,1.4),(516,1.55),(540,.6),(560,.2),
    (585,-1.3),(610,-2.0),(660,-2.1),(690,-1.65),(720,-1.05),
    (740,-.5),(756,.2),(780,.9),(805,1.05),(836,1.05),(855,1.1),
    (880,1.2),(897,1.3),(929,1.3),(946,1.4),(960,1.2),(984,1.55),
    (1013,1.55),(1030,1.2),(1050,1.25),(1107,1.3),
]
DISTRACTION_OFFSETS = [
    (0,7.2),(75,7.0),(165,7.3),(255,7.4),(360,7.0),
    (450,6.8),(540,7.0),(660,7.2),(780,7.4),(855,7.0),
    (878,6.9),(946,6.6),(960,6.1),(970,4.8),(984,3.35),
    (1000,3.0),(1013,2.65),(1020,1.7),(1030,-.6),(1050,-5.2),(1075,-11.0),
]


def clamp(x, a=0., b=1.): return max(a, min(b, x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def add(a,b): return (a[0]+b[0],a[1]+b[1])
def sub(a,b): return (a[0]-b[0],a[1]-b[1])
def mul(a,s): return (a[0]*s,a[1]*s)
def mix(a,b,t): return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
def distance(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])


def arm_path(shoulder,a,b,t,side='near'):
    """Interpolate a hand around its shoulder, avoiding the folded IK singularity."""
    if t<=0:return a
    if t>=1:return b
    # Fixed-side quadratic control avoids atan2/shortest-arc branch switches.
    # All three control points remain inside the144px reach disk.
    control=add(shoulder,(100 if side=='near' else -100,30))
    u=1-t
    return (a[0]*u*u+2*control[0]*u*t+b[0]*t*t,
            a[1]*u*u+2*control[1]*u*t+b[1]*t*t)


def keys(f, values, eased=False):
    if f<=values[0][0]: return float(values[0][1])
    for (a,va),(b,vb) in zip(values,values[1:]):
        if f<=b:
            u=(f-a)/(b-a)
            if eased:u=smooth(u)
            return va+(vb-va)*u
    return float(values[-1][1])


def pulse(f,a,b,c):
    if f<a or f>c:return 0.
    return smooth((f-a)/max(1,b-a)) if f<=b else 1-smooth((f-b)/max(1,c-b))


def root_progress(frame):return keys(frame,PROGRESS_KEYS)


def actor_progress(frame, actor_id):
    h=root_progress(frame)
    if actor_id=='discipline':return h
    if actor_id=='motivation':return h+keys(frame,MOTIVATION_OFFSETS,True)
    if actor_id=='distraction':return h+keys(frame,DISTRACTION_OFFSETS,True)
    raise KeyError(actor_id)


def _world(p,stage):return add(p,(stage.progress*64.,-stage.progress*42.))
def _screen(p,stage):return add(p,(-stage.progress*64.,stage.progress*42.))


def _stage_at(stage,f):return type(stage)(int(f),progress=root_progress(f))


def _arm(p,side,target,bend=1):
    """The shoulder placement is authored to remain within two 72px links."""
    # A stable per-side pole prevents an action's first zero-weight frame from
    # flipping the elbow to the other IK branch.  Projected lengths stay72px.
    bend=1 if side=='near' else -1
    dx=target[0]-p['shoulder'][0];dy=target[1]-p['shoulder'][1]
    length=max(.0001,math.hypot(dx,dy));half=length*.5
    rise=math.sqrt(max(0.,72.*72.-half*half))
    p[side+'_hand']=target
    p[side+'_elbow']=((p['shoulder'][0]+target[0])*.5+dy/length*rise*bend,
                      (p['shoulder'][1]+target[1])*.5-dx/length*rise*bend)


def _resolve_legs(p):
    for side in ('near','far'):
        p[side+'_knee']=bm.leg_knee(p['hip'],p[side+'_ankle'],1)


def _reshape(p, hip=(0,0), lean=0., crouch=0.):
    """Move torso only, retaining planted world feet and recomputing knees."""
    p=deepcopy(p)
    for name in ('hip','shoulder','head','neck','near_hand','near_elbow','far_hand','far_elbow'):
        p[name]=add(p[name],(hip[0],hip[1]+crouch))
    pivot=p['hip']
    for name in ('shoulder','head','neck','near_hand','near_elbow','far_hand','far_elbow'):
        p[name]=bm.rotate(p[name],math.degrees(lean),pivot)
    _resolve_legs(p)
    return p


def _gait(frame,stage,q,lane=.5,size=1.,energy=1.):
    k=math.floor(q);u=q-k
    planted=stage.foot(k+1,lane)
    start=stage.foot(k,lane);end=stage.foot(k+2,lane)
    swing=smooth((u-.12)/.76)
    mobile=add(mix(start,end,swing),(0,-52*size*math.sin(math.pi*swing)*energy))
    near,far=(mobile,planted) if k%2==0 else (planted,mobile)
    center=stage.foot(q+.32,lane)
    hip=add(center,(0,-157*size-4*math.sin(math.pi*u)))
    shoulder=add(hip,(13*size,-105*size))
    p={'hip':hip,'shoulder':shoulder,'head':add(shoulder,(5*size,-55*size)),
       'neck':add(shoulder,(2*size,-22*size))}
    bm.set_foot(p,'near',near);bm.set_foot(p,'far',far)
    c=math.cos(math.pi*q)
    for side,direction in [('near',1),('far',-1)]:
        target=add(shoulder,((-8+44*c*direction)*size,(108+16*c*direction)*size))
        _arm(p,side,target,-direction)
    moving='near' if k%2==0 else 'far'
    fixed='far' if moving=='near' else 'near'
    contacts=[{'side':fixed,'step':k+1,'lane':lane,'phase':'stance','anchor':planted}]
    if u<=.12:
        contacts.append({'side':moving,'step':k,'lane':lane,'phase':'stance','anchor':start})
    elif u>=.88:
        contacts.append({'side':moving,'step':k+2,'lane':lane,'phase':'stance','anchor':end})
    else:
        contacts.append({'side':moving,'step':None,'lane':lane,'phase':'swing','anchor':mobile})
    return p,contacts


def _aim(p,target,amount,side='near',windup=0.,bend=1):
    normal=p[side+'_hand']
    if windup:
        normal=add(p['shoulder'],(-55*windup,70-35*windup))
    _arm(p,side,arm_path(p['shoulder'],normal,target,amount,side),bend)


def _trophy_center(f,stage):
    # Let the false reward float into clear space before the final reach.
    # Applying this offset at spawn would intersect the conjurer. It settles
    # by118; its contact128 and fragment origin use this same master point.
    base=add(stage.foot(actor_progress(128,'motivation')+1.12,.18),(0,-267))
    drift=smooth((f-98)/20)*(1-smooth((f-162)/3))
    return add(base,(120*drift,-25*drift))


def _trophy_arm(p,target,amount,bend=-1):
    """Rotate two fixed72px links through one unwrapped reaching arc.

    The elbow stays below/right of the raised grip rather than crossing the
    face. Positive forearm angles preserve the chosen arc on both recovery
    branches; there is no instantaneous IK-pole swap at the contact frame.
    """
    if amount<=0:return
    s=p['shoulder'];v=sub(target,s);d=max(.0001,math.hypot(*v))
    if d>143.999:
        v=mul(v,143.999/d);d=143.999
    goal=add(s,v);rise=math.sqrt(max(0.,72*72-d*d*.25))
    e=((s[0]+goal[0])*.5+v[1]/d*rise*bend,
       (s[1]+goal[1])*.5-v[0]/d*rise*bend)
    def angle(a,b,positive=False):
        value=math.atan2(b[1]-a[1],b[0]-a[0])
        return value+math.tau if positive and value<0 else value
    upper=angle(s,p['near_elbow']);lower=angle(p['near_elbow'],p['near_hand'],True)
    upper+=(angle(s,e)-upper)*amount
    lower+=(angle(e,goal,True)-lower)*amount
    p['near_elbow']=add(s,(72*math.cos(upper),72*math.sin(upper)))
    p['near_hand']=add(p['near_elbow'],(72*math.cos(lower),72*math.sin(lower)))


def _clock_stair_fall(f,stage,normal,normal_feet):
    """Recoil/hold, a real stair collapse at960, then a supported rise.

    This bounded override preserves946 and973 exactly.  The frozen pose is
    stored in world space; only the character arrests, not the camera/clock.
    """
    start_stage=_stage_at(stage,946)
    start=_actor_core(946,start_stage)['distraction']['pose']
    start={k:_screen(_world(v,start_stage),stage) for k,v in start.items()}
    pivot=stage.foot(31,.32)
    recoil=.10*smooth((f-946)/2)
    held=bm.rotate_pose(start,math.degrees(recoil),pivot)
    if f<=952:
        feet=[{'side':'far','step':31,'lane':.32,'phase':'stance','anchor':held['far_foot']},
              {'side':'near','step':None,'lane':.32,'phase':'airborne','anchor':held['near_foot']}]
        return held,feet,True

    # F953..960: the supporting foot slips, torso tips across the tread,
    # knees lift/fold, and the hip plus bracing palm land on the lower stair.
    # A bent upright gait is deliberately not used as the fallen pose.
    held=bm.rotate_pose(start,math.degrees(.10),pivot)
    land_angle=-1.15
    land_hip=add(stage.foot(30,.35),(0,-12))
    land=bm.move_pose(bm.rotate_pose(start,math.degrees(land_angle),start['hip']),
                      sub(land_hip,start['hip']))
    brace=add(stage.foot(29,.35),(0,-7))
    land_hand={'near':sub(brace,land['shoulder']),'far':(-55.,-80.)}
    if f<960:
        u=smooth((f-952)/8)
        hip=mix(held['hip'],land_hip,u)
        angle=.10+(land_angle-.10)*u
        p=bm.move_pose(bm.rotate_pose(start,math.degrees(angle),start['hip']),sub(hip,start['hip']))
        for side,step,lift in [('near',31,54.),('far',30,32.)]:
            foot=add(mix(held[side+'_foot'],stage.foot(step,.35),u),(0,-lift*math.sin(math.pi*u)))
            p[side+'_foot']=foot
            for part,off in [('ankle',(-8.,-7.)),('toe',(16.,0.))]:
                p[side+'_'+part]=add(foot,mix(sub(held[side+'_'+part],held[side+'_foot']),off,u))
            local=sub(bm.rotate(start[side+'_hand'],math.degrees(angle),start['shoulder']),start['shoulder'])
            _arm(p,side,add(p['shoulder'],mix(local,land_hand[side],u)))
        _resolve_legs(p)
        feet=[{'side':side,'step':None,'lane':.35,'phase':'airborne','anchor':p[side+'_foot']} for side in ('near','far')]
        return p,feet,False

    if f>=973:
        return normal,normal_feet,True
    # F960 is the existing body-hit audio cue. Both boots and the hip have
    # reached actual stair anchors; the subsequent rise replants one boot
    # at a time instead of resetting the actor to a standing gait.
    u=smooth((f-960)/13)
    a0=math.atan2(start['shoulder'][1]-start['hip'][1],start['shoulder'][0]-start['hip'][0])
    a1=math.atan2(normal['shoulder'][1]-normal['hip'][1],normal['shoulder'][0]-normal['hip'][0])-a0
    angle=land_angle+(a1-land_angle)*u
    hip=mix(land_hip,normal['hip'],u)
    p=bm.move_pose(bm.rotate_pose(start,math.degrees(angle),start['hip']),sub(hip,start['hip']))
    for part in ('head','neck'):
        p[part]=add(p['shoulder'],mix(sub(p[part],p['shoulder']),sub(normal[part],normal['shoulder']),u))
    for side in ('near','far'):
        local=mix(land_hand[side],sub(normal[side+'_hand'],normal['shoulder']),u)
        _arm(p,side,add(p['shoulder'],local))

    feet=[]
    final_lane=keys(973,[(0,.32),(958,.32),(980,.88),(1013,.88),(1050,.6)],True)
    if f<=961:
        near=stage.foot(31,.35);near_step=31;near_phase='stance'
    elif f<967:
        t=smooth((f-961)/6)
        near=add(mix(stage.foot(31,.35),stage.foot(29,.35),t),(0,-45*math.sin(math.pi*t)))
        near_step=None;near_phase='swing'
    elif f<=971:
        near=stage.foot(29,.35);near_step=29;near_phase='stance'
    else:
        near=mix(stage.foot(29,.35),normal['near_foot'],smooth((f-971)/2))
        near_step=None;near_phase='swing'
    if f<=966:
        far=stage.foot(30,.35);far_step=30;far_lane=.35;far_phase='stance'
    elif f<971:
        t=smooth((f-966)/5)
        far=add(mix(stage.foot(30,.35),stage.foot(29,final_lane),t),(0,-28*math.sin(math.pi*t)))
        far_step=None;far_lane=final_lane;far_phase='swing'
    else:
        far=stage.foot(29,final_lane);far_step=29;far_lane=final_lane;far_phase='stance'
    for side,foot,step,lane,phase in [('near',near,near_step,.35,near_phase),('far',far,far_step,far_lane,far_phase)]:
        bm.set_foot(p,side,foot)
        feet.append({'side':side,'step':step,'lane':lane,'phase':phase,'anchor':foot})
    return p,feet,True


def _actor_core(frame,stage):
    f=float(frame)
    hp=actor_progress(f,'discipline');mp=actor_progress(f,'motivation');dp=actor_progress(f,'distraction')
    hl=.61
    ml=keys(f,[(0,.12),(190,.18),(230,.09),(360,.2),(540,.18),(620,.2),(756,.18),(855,.18),(960,.15),(1050,.18)],True)
    dl=keys(f,[(0,.32),(958,.32),(980,.88),(1013,.88),(1050,.6)],True)
    h,hfeet=_gait(f,stage,hp,hl)
    m,mfeet=_gait(f,stage,mp,ml,energy=1.18 if f<128 else .87)
    d,dfeet=_gait(f,stage,dp,dl,energy=.85)
    grounded={'discipline':True,'motivation':True,'distraction':True}

    # Opening: independent running gait, two-step hop, beckoning shoulder/head.
    if f<85:
        run_weight=1-smooth((f-61)/14)
        m=_reshape(m,lean=.13*run_weight)
        run=.8*math.sin(f*.32)
        _aim(m,add(m['shoulder'],(-64*run,55+35*run)),run_weight,'near',bend=-1)
        _aim(m,add(m['shoulder'],(64*run,55-35*run)),run_weight,'far',bend=1)
        if 39<=f<=63:
            u=(f-39)/24
            lift=75*math.sin(math.pi*u)
            m=bm.move_pose(m,(0,-lift))
            grounded['motivation']=u in (0.,1.)
            for q in mfeet:q['phase']='airborne'
        jump_arms=smooth((f-31)/8)*(1-smooth((f-58)/12))
        _aim(m,add(m['shoulder'],(75,-75)),jump_arms,'near',bend=-1)
        _aim(m,add(m['shoulder'],(-55,-42)),jump_arms,'far',bend=1)
        beckon=pulse(f,61,68,84)
        _aim(m,add(m['shoulder'],(-105,0)),beckon,'far',bend=-1)
        m['head']=add(m['head'],(-8*beckon,0))

    # Trophy lure / overreach / recovery.
    tr_center=_trophy_center(f,stage)
    tr_grip=add(tr_center,(-52,-12))
    if 93<=f<=151:
        a=pulse(f,102,128,146)
        m=_reshape(m,hip=(18*a,0),lean=.19*a,crouch=8*a)
        # Preserve a visible cap-to-handle gap through125; the final grab
        # closes in126..128 rather than touching several frames before POP.
        reach=min(a,.74+.26*smooth((f-125)/3)) if f<128 else a
        _trophy_arm(m,tr_grip,reach,-1)
        stumble=pulse(f,128,136,151)
        m=_reshape(m,lean=.36*stumble,crouch=16*stumble)
        _aim(m,add(m['shoulder'],(-90,-25+30*math.sin(f*.7))),max(a,stumble),'far',bend=-1)
        if f>128:
            _trophy_arm(m,add(m['shoulder'],(110,35)),stumble,1)
    if 140<=f<=165:
        _aim(h,add(h['shoulder'],(112,-15)),pulse(f,139,152,165),'near')

    # Mirror: hero reaches the companion shoulder before drawing them back.
    mirror_center=add(stage.foot(root_progress(230)+3.22,.39),(0,-221))
    mirror_hit=add(mirror_center,(-78,0))
    if 170<=f<226:
        lure=pulse(f,170,194,226)
        m=_reshape(m,lean=.12*lure)
        m['head']=add(m['head'],(5*lure,-3*lure))
        _aim(m,add(m['shoulder'],(75,-28)),lure,'near',bend=1)
        _aim(m,add(m['shoulder'],(33,73)),lure,'far',bend=-1)
        if 197<=f<=220:
            grip=m['shoulder']
            _aim(h,grip,pulse(f,197,208,220),'far',bend=-1)
    if 214<=f<=248:
        strike=pulse(f,218,230,246)
        h=_reshape(h,hip=(19*strike,0),lean=.09*strike,crouch=3*strike)
        target=mirror_hit
        rest=h['near_hand'];windup=add(h['shoulder'],(-53,54))
        if f<222:hand=arm_path(h['shoulder'],rest,windup,smooth((f-214)/8))
        elif f<=230:hand=arm_path(h['shoulder'],windup,target,smooth((f-222)/8))
        else:hand=arm_path(h['shoulder'],target,rest,smooth((f-230)/18))
        _arm(h,'near',hand,1)

    # The three crowd obstacles are a parry, head duck, then kick.
    if 270<=f<=299:
        u=pulse(f,274,285,298)
        h=_reshape(h,lean=.06*u)
        _aim(h,add(h['shoulder'],(90,-64)),u,'near',bend=1)
        _aim(m,add(m['head'],(12,-14)),.7*u,'far')
    if 300<=f<=322:
        u=pulse(f,301,310,322)
        h=_reshape(h,lean=.38*u,crouch=52*u)
        _aim(h,add(h['shoulder'],(-18,104)),u,'near',bend=-1)
        m=_reshape(m,lean=.08*u,crouch=19*u)
    if 325<=f<=354:
        u=pulse(f,325,338,354)
        h=_reshape(h,hip=(-8*u,2*u),lean=-.18*u)
        kick=add(stage.foot(root_progress(338)+2.2,.61),(0,-54))
        foot=mix(h['near_foot'],kick,u)
        bm.set_foot(h,'near',foot,1)
        for q in hfeet:
            if q['side']=='near':q['phase']='kick';q['step']=None;q['anchor']=foot
        _aim(h,add(h['shoulder'],(-55,60)),u,'near',bend=-1)

    # Fatigue grows smoothly through the walking pause and alarm sequence.
    tired=keys(f,[(0,0),(345,.05),(370,.18),(420,.8),(450,1),(500,.62),(540,.7),(660,1),(720,.8),(756,.28),(780,.1),(1107,0)],True)
    if f>=340:
        m=_reshape(m,lean=.22*tired,crouch=20*tired)
        m['head']=add(m['head'],(7*tired,10*tired))
        if 360<=f<=455:
            for side,dx in [('near',25),('far',-16)]:
                _aim(m,add(m['shoulder'],(dx,110)),smooth((f-360)/9)*(1-smooth((f-442)/13)),side,bend=1 if side=='near' else -1)
            glance=pulse(f,398,425,451)
            h['head']=add(h['head'],(-9*glance,3*glance))

    # Alarm startle, foot catches a riser, hero supports the upper arm.
    if 468<=f<=533:
        alarm=pulse(f,468,480,498)
        _aim(m,add(m['head'],(30,25)),alarm,'near',bend=1)
        _aim(m,add(m['head'],(-28,26)),alarm,'far',bend=-1)
        if f<499:m=_reshape(m,lean=.08*alarm,crouch=-8*alarm)
        trip=pulse(f,501,510,526)
        m=_reshape(m,lean=.48*trip,crouch=12*trip)
        _aim(m,add(m['shoulder'],(104,3)),trip,'near',bend=1)
        if 508<=f<=533:
            support=add(m['shoulder'],(-7,22))
            support_body=trip*smooth((f-508)/5)
            h=_reshape(h,hip=(12*support_body,0),lean=.1*support_body)
            _aim(h,support,pulse(f,508,516,533),'near',bend=1)

    # Chain: both travel slows and motivation actually loses world steps.
    pull=pulse(f,548,610,755)
    if 548<=f<=774:
        m=_reshape(m,hip=(-7*pull,0),lean=-.3*pull,crouch=49*pull)
        h=_reshape(h,hip=(10*pull,0),lean=-.19*pull,crouch=27*pull)
        for q in mfeet:
            if 560<=f<692:q['phase']='drag'
        # Motivation bends the chained knee; the other boot still bears load.
        # This raises a real chain segment within a crouching hero's reach.
        lift=smooth((f-628)/30)*(1-smooth((f-720)/26))
        lifted_foot=mix(m['far_foot'],add(m['hip'],(72,3)),lift)
        bm.set_foot(m,'far',lifted_foot)
        for q in mfeet:
            if q['side']=='far' and lift>.001:
                q.update(phase='chain_lift',step=None,anchor=lifted_foot)
        lower=smooth((f-628)/26)*(1-smooth((f-690)/42))
        h=_reshape(h,lean=-.16*lower,crouch=55*lower)
        shared=mix(add(m['shoulder'],(87,-35)),add(h['shoulder'],(-45,68)),.52)
        reach=smooth((f-578)/22)*(1-smooth((f-756)/14))
        _aim(h,shared,reach,'near',bend=-1)
        _aim(m,shared,reach,'near',bend=1)
        _aim(m,add(m['shoulder'],(-61,60)),pull,'far',bend=-1)
        chain_origin=add(stage.foot(16.2,.32),(0,-5))
        rope_point=mix(chain_origin,m['far_ankle'],.96)
        grip=mix(rope_point,add(h['hip'],(-38,8)),smooth((f-660)/52))
        grasp=smooth((f-646)/14)*(1-smooth((f-720)/18))
        _aim(h,grip,grasp,'far',bend=1)
        if 694<=f<=737:
            strength=pulse(f,694,718,737)
            h=_reshape(h,hip=(11*strength,0),lean=.035*strength)
            # Reassert one master hand anchor after the whole-torso load shift.
            _arm(h,'near',shared,-1);_arm(m,'near',shared,1)
            _aim(h,grip,grasp,'far',bend=1)

    # Shadow arm resisted by separately planted actors; support at another height.
    if 786<=f<=849:
        strain=smooth((f-786)/19)*(1-smooth((f-836)/13))
        counter=pulse(f,823,836,850)
        h=_reshape(h,hip=(-11*strain+19*counter,0),lean=.12*strain,crouch=12*strain)
        m=_reshape(m,hip=(-7*strain+14*counter,0),lean=.18*strain,crouch=9*strain)
        _aim(h,add(h['shoulder'],(115,-48)),strain,'near',bend=1)
        _aim(m,add(m['shoulder'],(84,88)),strain,'near',bend=1)
        _aim(h,add(h['shoulder'],(61,80)),strain,'far',bend=1)
        _aim(m,add(m['shoulder'],(-24,103)),strain,'far',bend=-1)

    # Antagonist casting hand and the one continuously retained alarm clock.
    casting=max(pulse(f,74,90,112),pulse(f,165,176,197),pulse(f,254,266,280),
                pulse(f,539,555,585),pulse(f,778,791,815))
    if casting:
        _aim(d,add(d['shoulder'],(-107,-5)),casting,'far',bend=-1)
        d['head']=add(d['head'],(-7*casting,0))
    if 450<=f<878:
        ringing=max(pulse(f,450,474,500),pulse(f,851,864,877))
        pocket=add(d['hip'],(39,-7))
        raised=add(d['shoulder'],(-81,-23+4*math.sin(f*1.1)))
        _aim(d,mix(pocket,raised,ringing),smooth((f-450)/12),'near',bend=1)
    if 864<=f<=895:
        wind=smooth((f-864)/8)
        release=smooth((f-872)/6)
        if f<872:target=mix(d['near_hand'],add(d['shoulder'],(58,-68)),wind)
        elif f<=878:target=mix(add(d['shoulder'],(58,-68)),add(d['shoulder'],(-112,-28)),release)
        else:target=mix(add(d['shoulder'],(-112,-28)),d['near_hand'],smooth((f-878)/17))
        _arm(d,'near',target,-1)

    # Catch -> held beat -> windup -> return. The clock center uses these hands.
    if 884<=f<=938:
        catch=add(h['shoulder'],(102,-32))
        hold=add(h['shoulder'],(105,-35))
        front_up=add(h['shoulder'],(108,-86))
        windup=add(h['shoulder'],(-54,-127))
        release=add(h['shoulder'],(116,-53))
        if f<897:target=mix(h['near_hand'],catch,smooth((f-884)/13))
        elif f<904:target=mix(catch,hold,smooth((f-897)/7))
        elif f<912:target=mix(hold,front_up,smooth((f-904)/8))
        elif f<923:target=mix(front_up,windup,smooth((f-912)/11))
        elif f<=929:target=mix(windup,release,smooth((f-923)/6))
        else:target=mix(release,h['near_hand'],smooth((f-929)/9))
        _arm(h,'near',target,1)
        h['head']=add(h['head'],(3*smooth((f-914)/12),0))
    if 875<=f<=945:
        duck=smooth((f-875)/8)*(1-smooth((f-931)/14))
        m=_reshape(m,hip=(85*duck,0),lean=1.12*duck,crouch=65*duck)
        _aim(m,add(m['head'],(14,14)),duck,'near',bend=1)
        _aim(m,add(m['shoulder'],(-48,82)),duck,'far',bend=-1)
    if 930<=f<=973:
        # Confident pose survives until actual impact, so anticipation is visible.
        confidence=smooth((f-930)/5)*(1-smooth((f-961)/12))
        _aim(d,add(d['hip'],(-24,-40)),confidence,'near',bend=-1)
        _aim(d,add(d['shoulder'],(-78,48)),confidence,'far',bend=-1)
        d['head']=add(d['head'],(-4*confidence,-4*confidence))
    if 946<=f<=973:
        recoil=min(f-946,4)/4
        fall=smooth((f-950)/11)
        recover=smooth((f-961)/12)
        amount=(.13*recoil+.6*fall)*(1-recover)
        d=_reshape(d,lean=amount,crouch=43*fall*(1-recover))
        d['head']=add(d['head'],(13*recoil*(1-recover),-3*recoil*(1-recover)))
        shock=smooth((f-946)/4)*(1-smooth((f-961)/12))
        _aim(d,add(d['shoulder'],(90,-25)),shock,'near',bend=1)
        _aim(d,add(d['shoulder'],(-46,-77)),shock,'far',bend=-1)
    if 946<f<974:
        d,dfeet,grounded['distraction']=_clock_stair_fall(f,stage,d,dfeet)
    if 947<=f<=968:
        surprise=pulse(f,947,952,968)
        m['head']=add(m['head'],(-10*surprise,-4*surprise))

    # Final cooperative block and supported push. Motivation changes the outcome.
    if 973<=f<=1002:
        attack=pulse(f,973,984,1002)
        d=_reshape(d,lean=-.22*attack)
        m=_reshape(m,hip=(12*attack,0),lean=.08*attack,crouch=10*attack)
        contact=mix(add(m['shoulder'],(91,-18)),add(d['shoulder'],(-90,40)),.5)
        _aim(m,contact,attack,'near',bend=1)
        _aim(d,contact,attack,'far',bend=-1)
        _aim(m,add(m['shoulder'],(43,93)),attack,'far',bend=1)
    if 1001<=f<=1024:
        push=pulse(f,1001,1013,1024)
        h=_reshape(h,hip=(44*push,0),lean=.10*push,crouch=4*push)
        target=add(d['shoulder'],(-7,66))
        _aim(h,target,push,'near',bend=1)
        _aim(h,add(h['shoulder'],(47,83)),push,'far',bend=1)
        m=_reshape(m,lean=.06*push)
    if f>=1013:
        fall=clamp((f-1013)/37)
        pivot=d['hip']
        d=bm.rotate_pose(d,math.degrees(-fall*math.pi*2.25),pivot)
        d=bm.move_pose(d,(-30*fall,40*fall+180*fall*fall))
        grounded['distraction']=False
        for q in dfeet:q['phase']='airborne'
    actors={
        'discipline':{'pose':h,'progress':hp,'lane':hl,'opacity':1.,'glow':0.,'foot_contacts':hfeet,'grounded':grounded['discipline']},
        'motivation':{'pose':m,'progress':mp,'lane':ml,'opacity':1.,'glow':keys(f,[(0,1),(128,.9),(230,.78),(360,.62),(450,.27),(540,.24),(660,.16),(720,.32),(756,.6),(836,.72),(1013,.87),(1107,.87)],True),'foot_contacts':mfeet,'grounded':grounded['motivation']},
        'distraction':{'pose':d,'progress':dp,'lane':dl,'opacity':1-smooth((f-1043)/28),'glow':0.,'foot_contacts':dfeet,'grounded':grounded['distraction']},
    }
    return actors


def _ballistic(frame,start,end,p0,p1,gravity=.36):
    t=clamp(frame-start,0,end-start);T=end-start
    vx=(p1[0]-p0[0])/T;vy=(p1[1]-p0[1]-.5*gravity*T*T)/T
    return (p0[0]+vx*t,p0[1]+vy*t+.5*gravity*t*t)


def _point_at(stage,f,actor,joint,offset=(0,0)):
    s=_stage_at(stage,f)
    p=add(_actor_core(f,s)[actor]['pose'][joint],offset)
    return _world(p,s)


def _clock_state(f,stage,actors):
    if f<450:return {'visible':False,'id':'alarm_clock_01','scale':1.4,'phase':'inactive'}
    d=actors['distraction']['pose'];h=actors['discipline']['pose']
    p={'id':'alarm_clock_01','visible':True,'opacity':smooth((f-450)/9),
       'scale':1.4,'rotation':0.,'angle':0.,'impact_frame':946,
       'ring':450<=f<493 or 852<=f<878,'owner':'distraction','phase':'held'}
    if f<878:
        ring_decay=1-smooth((f-489)/4) if f<800 else 1-smooth((f-874)/4)
        p['rotation']=.06*math.sin(f*1.2)*ring_decay if p['ring'] else 0.
        p['center']=add(d['near_hand'],(-44*math.sin(p['rotation']),44*math.cos(p['rotation'])))
    elif f<897:
        p0=_point_at(stage,878,'distraction','near_hand',(0,44))
        p1=_point_at(stage,897,'discipline','near_hand',(0,44))
        p['center']=_screen(_ballistic(f,878,897,p0,p1,.4),stage)
        p['rotation']=(f-878)*math.tau/19;p['owner']=None;p['phase']='incoming'
    elif f<929:
        p['rotation']=-math.pi*smooth((f-904)/8)
        offset=(-44*math.sin(p['rotation']),44*math.cos(p['rotation']))
        p['center']=add(h['near_hand'],offset);p['owner']='discipline';p['phase']='caught'
    elif f<=946:
        p0=_point_at(stage,929,'discipline','near_hand',(0,-44))
        p1=_point_at(stage,946,'distraction','head',(-62,0))
        p['center']=_screen(_ballistic(f,929,946,p0,p1,.24),stage)
        p['rotation']=-math.pi+(f-929)*.34;p['owner']=None;p['phase']='return_flight'
    else:
        origin=_point_at(stage,946,'distraction','head',(-62,0))
        dt=f-946
        p['center']=_screen(add(origin,(-1.4*dt,-8.5*dt+.35*dt*dt)),stage)
        p['rotation']=-math.pi+17*.34+dt*.24;p['owner']=None;p['phase']='bounce_fall'
        # A physical out-of-frame departure, not a timed disappearance.
        p['visible']=p['center'][1]<2100 and p['center'][0]>-150
    p['angle']=p['rotation']
    p['grip_point']=add(p['center'],(44*math.sin(p['rotation']),-44*math.cos(p['rotation'])))
    p['impact_origin']=_screen(_point_at(stage,946,'distraction','head',(-28,0)),stage)
    return p


def _npc_states(f,stage):
    result=[]
    if not 251<=f<=382:return result
    definitions=[('npc_left',-2.6,.94,.79,'#548487','#344B59',0),
                 ('npc_high',6.3,.02,.77,'#9B705D','#553945',1),
                 ('npc_right',8.1,.92,.83,'#557367','#304840',2)]
    for i,(name,off,lane,size,shirt,pants,hair) in enumerate(definitions):
        departure=max(0,f-(344+i*5))*.065
        q=root_progress(f)+off-departure
        p,feet=_gait(f,stage,q,lane,size=size,energy=.6)
        pointing=math.sin(f*.13+i*2.)
        direction=1 if i==0 else -1
        _arm(p,'near',add(p['shoulder'],(direction*(70+7*pointing),-10-22*pointing)),direction)
        if i==1:_arm(p,'far',add(p['head'],(-30,30)),1)
        elif i==2:_arm(p,'far',add(p['shoulder'],(35,-61)),-1)
        else:_arm(p,'far',add(p['hip'],(-23,-37)),-1)
        alpha=smooth((f-(251+i*4))/12)*(1-smooth((f-(350+i*5))/23))
        result.append({'id':name,'pose':p,'opacity':alpha,'size':size,'shirt':shirt,'pants':pants,'hair_style':hair,
                       'layer':42 if lane<.1 else 76,'foot_contacts':feet})
    return result


def scene_state(frame,stage):
    f=float(frame);actors=_actor_core(f,stage)
    h=actors['discipline']['pose'];m=actors['motivation']['pose'];d=actors['distraction']['pose']
    trophy_center=_trophy_center(f,stage)
    mirror_center=add(stage.foot(root_progress(230)+3.22,.39),(0,-221))
    props={
        'trophy':{'id':'false_trophy','center':trophy_center,'visible':75<=f<165,
                  'opacity':smooth((f-75)/12),'phase':'solid' if f<128 else 'dissolve',
                  'impact_frame':128,'impact_origin':add(trophy_center,(-52,-12)),
                  'age':max(0,f-128),'source':d['far_hand']},
        'mirror':{'id':'illusion_mirror','center':mirror_center,'visible':165<=f<298,
                  'opacity':smooth((f-165)/11),'phase':'solid' if f<230 else 'broken',
                  'impact_frame':230,'hit_point':add(mirror_center,(-78,0)),
                  'impact_origin':add(mirror_center,(-78,0)),'age':max(0,f-230),'source':d['far_hand']},
        'clock':_clock_state(f,stage,actors),
    }
    chain_a=add(stage.foot(16.2,.32),(0,-5))
    chain_b=m['far_ankle']
    break_point=h['far_hand'] if 660<=f<=720 else mix(chain_a,chain_b,.96)
    if f>720:
        s720=_stage_at(stage,720)
        release_actors=_actor_core(720,s720)
        break_point=_screen(_world(release_actors['discipline']['pose']['far_hand'],s720),stage)
        chain_b=_screen(_world(release_actors['motivation']['pose']['far_ankle'],s720),stage)
    props['chain']={'id':'tension_chain','a':chain_a,'b':chain_b,'break_point':break_point,
                    'release_a':chain_a,'release_b':chain_b,'points':[chain_a,break_point,chain_b],'visible':540<=f<798,'opacity':smooth((f-540)/18),
                    'impact_frame':720,'attach_frame':560,'age':max(0,f-720),'broken':f>=720,
                    'tension':keys(f,[(540,0),(560,.5),(590,.85),(680,.91),(719,1),(720,0)],True),
                    'source':d['far_hand']}
    props['shadow']={'id':'shadow_arm','visible':780<=f<870,'opacity':smooth((f-780)/13),
                    'contact_point':h['near_hand'],'support_point':m['near_hand'],'origin':d['far_hand'],
                    'impact_frame':836,'age':max(0,f-836),'phase':'push' if f<836 else 'dissolve'}
    obstacles=[]
    for idx,hit,kind in [(0,285,'wood'),(1,310,'stone'),(2,338,'metal')]:
        hs=_stage_at(stage,hit);pose=_actor_core(hit,hs)['discipline']['pose']
        point=pose['near_hand'] if idx==0 else add(pose['head'],(-118,-130)) if idx==1 else pose['near_toe']
        origin=_world(add(point,(27 if idx==0 else 18 if idx==2 else 0,0)),hs)
        age=f-hit
        if idx==1:
            # One continuous falling arc passes the standing-head corridor,
            # left of Motivation, while Discipline ducks forward underneath.
            center=add(origin,(-20*age,28*age+.06*age*age))
        elif age<0:
            dt=age
            center=add(origin,(-7.5*dt,-2.8*dt-.04*dt*dt))
        else:
            # The parried crate clears both heads on its upward deflection.
            velocities=[(-8,-30),(-9,3),(9,-9)]
            vx,vy=velocities[idx]
            center=add(origin,(vx*age,vy*age+.32*age*age))
        obstacles.append({'id':'obstacle_'+str(idx+1),'kind':kind,'center':_screen(center,stage),
                          'visible':hit-22<=f<hit+63,'rotation':age*(.06+.03*idx),
                          'opacity':smooth((f-(hit-22))/4),'impact_frame':hit,'age':age,'impact_origin':_screen(_world(point,hs),stage)})
    props['obstacles']=obstacles
    contacts=[]
    def contact(cid,actor,joint,point,active,frame,owner):
        if active:
            contacts.append({'id':cid,'actor':actor,'joint':joint,'point':point,'owner':owner,
                             'frame':frame,'gap':distance(actors[actor]['pose'][joint],point)})
    contact('trophy_touch','motivation','near_hand',props['trophy']['impact_origin'],f==128,128,'false_trophy')
    contact('mirror_assist','discipline','far_hand',m['shoulder'],f==208,208,'motivation')
    contact('mirror_break','discipline','near_hand',props['mirror']['hit_point'],f==230,230,'illusion_mirror')
    contact('npc_parry','discipline','near_hand',props['obstacles'][0]['impact_origin'],f==285,285,'obstacle_1')
    contact('npc_kick','discipline','near_toe',props['obstacles'][2]['impact_origin'],f==338,338,'obstacle_3')
    contact('support','discipline','near_hand',add(m['shoulder'],(-7,22)),f==516,516,'motivation')
    contact('chain_attach','motivation','far_ankle',props['chain']['b'],f==560,560,'tension_chain')
    contact('hand_grab','discipline','near_hand',m['near_hand'],600<=f<=756,600,'discipline')
    contact('chain_break','discipline','far_hand',props['chain']['break_point'],f==720,720,'tension_chain')
    contact('hand_release','discipline','near_hand',m['near_hand'],f==756,756,'discipline')
    contact('shadow_contact','discipline','near_hand',props['shadow']['contact_point'],f==805,805,'shadow_arm')
    contact('shadow_support','motivation','near_hand',props['shadow']['support_point'],f==805,805,'shadow_arm')
    contact('shadow_repel','discipline','near_hand',props['shadow']['contact_point'],f==836,836,'shadow_arm')
    contact('clock_setup','distraction','near_hand',props['clock'].get('grip_point',(0,0)),f==470,470,'alarm_clock_01')
    contact('clock_throw','distraction','near_hand',props['clock'].get('grip_point',(0,0)),f==878,878,'alarm_clock_01')
    contact('clock_catch','discipline','near_hand',props['clock'].get('grip_point',(0,0)),f==897,897,'alarm_clock_01')
    contact('clock_return','discipline','near_hand',props['clock'].get('grip_point',(0,0)),f==929,929,'alarm_clock_01')
    if f==946:
        contacts.append({'id':'clock_hit','point':add(d['head'],(-28,0)),'owner':'alarm_clock_01',
                         'frame':946,'gap':abs(distance(props['clock']['center'],d['head'])-62)})
    if f==960:
        tread=stage.foot(30,.35)
        contacts.append({'id':'clock_distraction_fall','point':tread,'owner':'stage',
                         'part':'hip_capsule_bottom','actor_point':add(d['hip'],(0,12)),
                         'frame':960,'gap':distance(add(d['hip'],(0,12)),tread)})
    contact('final_block','motivation','near_hand',d['far_hand'],f==984,984,'motivation')
    contact('final_push','discipline','near_hand',add(d['shoulder'],(-7,66)),f==1013,1013,'discipline')
    return {'frame':int(frame),'progress':root_progress(f),'actors':actors,'props':props,
            'contacts':contacts,'npcs':_npc_states(f,stage),'event_contract_version':'EP01_V1'}


def _draw_motivation(canvas,p,glow,layer=67,opacity=1.):
    # Same stroke and featureless-head grammar, distinct stable yellow palette.
    fill=color_mix('#AD8730','#FFD252',.35+.65*glow)
    far=color_mix('#6F6035','#BD9B40',glow)
    outline='#14120C';body=20.
    if glow>.01:
        canvas.glow(*p['head'],63,'#FFC53E',.028+.07*glow,layer-2)
        canvas.glow(*p['shoulder'],75,'#E8B12C',.018+.035*glow,layer-3)
    for side,col,lev in [('far',far,layer),('near',fill,layer+3)]:
        bm._stroke(canvas,[p['hip'],p[side+'_knee'],p[side+'_ankle'],p[side+'_toe']],col,outline,body,lev,opacity)
        bm._stroke(canvas,[p['shoulder'],p[side+'_elbow'],p[side+'_hand']],col,outline,body*.84,lev+.5,opacity)
    bm._stroke(canvas,[p['hip'],p['shoulder']],fill,outline,body+1,layer+2,opacity)
    bm._stroke(canvas,[p['shoulder'],p['neck'],add(p['head'],(0,24))],fill,outline,body*.69,layer+2.1,opacity)
    canvas.circle(*p['head'],28,fill,stroke=outline,width=3.5,layer=layer+5,opacity=opacity)
    canvas.text(p['head'][0],p['head'][1]-76,'MOTIVATION',36,'#FFDE74',layer=150,
                stroke='#03040A',stroke_width=2,opacity=opacity)


def draw_characters(canvas,frame,stage,state=None):
    state=state or scene_state(frame,stage)
    for npc in state['npcs']:
        bm._draw_actor(canvas,npc['pose'],'npc',layer=npc['layer'],opacity=npc['opacity'],
                       shirt=npc['shirt'],pants=npc['pants'],hair=['#272326','#A88A53','#342A39'][npc['hair_style']],
                       hair_style=npc['hair_style'],scale=npc['size'])
    a=state['actors'];d=a['distraction'];m=a['motivation'];h=a['discipline']
    bm._draw_actor(canvas,d['pose'],'distraction',layer=63,opacity=d['opacity'],label='DISTRACTION',label_offset=(0,-76))
    _draw_motivation(canvas,m['pose'],m['glow'],layer=67,opacity=m['opacity'])
    bm._draw_actor(canvas,h['pose'],'hero',layer=72,opacity=h['opacity'],label='DISCIPLINE',label_offset=(0,-76))
    # Compatibility fields, explicit actor IDs are authoritative.
    state['hero']=h['pose'];state['motivation']=m['pose'];state['distraction']=d['pose']
    return state


if __name__=='__main__':
    import json
    from stage import Stage
    frames=[0,58,128,208,230,285,310,338,450,516,600,660,720,756,805,836,878,897,929,946,984,1013,1050,1106]
    checks=[]
    for f in frames:
        s=Stage(f,progress=root_progress(f));st=scene_state(f,s)
        checks.append({'frame':f,'progress':st['progress'],'contacts':st['contacts'],
                       'actors':{k:{'head':v['pose']['head'],'hip':v['pose']['hip'],'progress':v['progress']} for k,v in st['actors'].items()}})
    print(json.dumps(checks,indent=2))
