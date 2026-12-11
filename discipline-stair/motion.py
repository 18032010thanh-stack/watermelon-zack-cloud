"""Deterministic, screen-matched stick-figure animation for source F0..F1106.

All points are in the unzoomed 1080x1920 stage coordinate system.  Rendering
primitives, camera and text rasterization are supplied by the caller.  State is
computed directly from an integer or fractional source frame; no integration,
randomness or previous render is required.  Labels intentionally keep pixel size.
"""
from __future__ import annotations
import math
from copy import deepcopy

FPS = 30
FRAME_COUNT = 1107

# Continuous travel in physical staircase steps.  Slower sections are authored
# for contact work; each leg's stance point stays fixed in this world coordinate.
_PROGRESS = [
    (0, 0.0), (77, 4.75), (96, 5.50), (140, 8.15), (174, 9.70),
    (216, 12.0), (258, 14.3), (336, 17.25), (348, 17.55), (366, 18.8),
    (390, 19.85), (432, 20.55), (473, 23.10), (516, 23.65), (522, 24.0),
    (552, 24.25), (582, 24.50), (618, 24.65), (642, 24.80), (684, 25.50),
    (730, 28.0), (774, 29.15), (786, 29.60), (817, 31.55), (858, 32.60),
    (882, 34.05), (918, 34.70), (948, 35.80), (978, 38.10), (1008, 39.00),
    (1044, 39.70), (1050, 40.0), (1092, 43.0), (1106, 43.75),
]

PROP_EVENTS = {
    'door': dict(spawn=10, impact=85, width=200, hit_height=240, step_offset=1.8),
    'tv': dict(spawn=101, impact=149, width=260, hit_height=210),
    'phone': dict(spawn=376, impact=396, width=150, hit_height=170),
    'burger': dict(spawn=431, impact=480, width=220, hit_height=110),
    'slot': dict(spawn=683, impact=736, width=180, hit_height=230),
    'drinks': dict(spawn=773, impact=822, width=200, hit_height=220),
    'bed': dict(spawn=857, impact=888, width=320, hit_height=130),
}

# impact, kind, prop, contact type, pre-roll, recovery
_ACTIONS = [
    (85, 'push', 'door', 'hand', 9, 8),
    (149, 'punch', 'tv', 'hand', 8, 14),
    (396, 'punch', 'phone', 'hand', 7, 8),
    (408, 'punch', 'phone', 'hand', 6, 8),
    (420, 'kick', 'phone', 'foot', 6, 10),
    (480, 'kick', 'burger', 'foot', 8, 9),
    (492, 'kick', 'burger', 'foot', 6, 12),
    (736, 'punch', 'slot', 'hand', 8, 8),
    (750, 'punch', 'slot', 'hand', 7, 8),
    (762, 'kick', 'slot', 'foot', 6, 12),
    (822, 'kick', 'drinks', 'foot', 7, 9),
    (834, 'punch', 'drinks', 'hand', 6, 10),
    (888, 'upper', 'bed', 'hand', 8, 12),
    (906, 'punch', 'bed', 'hand', 6, 10),
]

IMPACT_EVENTS = [
    dict(frame=f, kind=k, prop=p, contact=c) for f,k,p,c,_,_ in _ACTIONS
] + [
    dict(frame=342, kind='breakout', prop=None, contact='body'),
    dict(frame=534, kind='block', prop=None, contact='hand'),
    dict(frame=558, kind='punch', prop=None, contact='hand'),
    dict(frame=576, kind='upper', prop=None, contact='hand'),
    dict(frame=600, kind='grapple', prop=None, contact='body'),
    dict(frame=612, kind='grapple', prop=None, contact='body'),
    dict(frame=636, kind='throw', prop=None, contact='ground'),
    dict(frame=654, kind='kick', prop=None, contact='foot'),
    dict(frame=672, kind='punch', prop=None, contact='hand'),
    dict(frame=942, kind='clock', prop=None, contact='distraction'),
]
IMPACT_EVENTS.sort(key=lambda e: e['frame'])
KEY_IMPACT_FRAMES = [e['frame'] for e in IMPACT_EVENTS]


def clamp(x, lo=0.0, hi=1.0):
    return min(hi, max(lo, x))


def smooth(x):
    x=clamp(x)
    return x*x*(3.0-2.0*x)


def lerp(a,b,t):
    return a+(b-a)*t


def mix(a,b,t):
    return (lerp(a[0],b[0],t),lerp(a[1],b[1],t))


def add(a,b):
    return (a[0]+b[0],a[1]+b[1])


def sub(a,b):
    return (a[0]-b[0],a[1]-b[1])


def mul(a,t):
    return (a[0]*t,a[1]*t)


def rotate(p, angle, pivot=(0,0)):
    a=math.radians(angle);c=math.cos(a);s=math.sin(a)
    x=p[0]-pivot[0];y=p[1]-pivot[1]
    return (pivot[0]+c*x-s*y,pivot[1]+s*x+c*y)


def _root_progress_base(frame):
    """Base world travel in staircase steps."""
    if frame<=_PROGRESS[0][0]: return _PROGRESS[0][1]
    for (fa,pa),(fb,pb) in zip(_PROGRESS,_PROGRESS[1:]):
        if frame<=fb:
            return lerp(pa,pb,(frame-fa)/(fb-fa))
    return _PROGRESS[-1][1]


def root_progress(frame):
    """World travel, including the source-matched final landing approach."""
    return _root_progress_base(frame)+1.5*smooth((frame-1044)/36)


def scalar_keys(frame, keys):
    if frame<=keys[0][0]: return keys[0][1]
    for (fa,va),(fb,vb) in zip(keys,keys[1:]):
        if frame<=fb:return lerp(va,vb,smooth((frame-fa)/(fb-fa)))
    return keys[-1][1]


def envelope(frame, start, peak, end):
    if frame<start or frame>end:return 0.0
    if frame<=peak:return smooth((frame-start)/max(1,peak-start))
    return 1-smooth((frame-peak)/max(1,end-peak))


def move_pose(p, delta):
    return {k:add(v,delta) for k,v in p.items()}


def rotate_pose(p,angle,pivot=None):
    pivot=pivot or p['hip']
    return {k:rotate(v,angle,pivot) for k,v in p.items()}


def blend_pose(a,b,t):
    return {k:mix(v,b.get(k,v),t) for k,v in a.items()}


def elbow_between(shoulder, hand, bend=1, length=72):
    """Planar two-link IK with a stable pole.  Mild cartoon stretch at reach."""
    dx=hand[0]-shoulder[0];dy=hand[1]-shoulder[1]
    d=max(.001, math.hypot(dx,dy))
    # Long straight arm profiles in the reference; max bend remains readable.
    h=min(43.0, math.sqrt(max(0.0,length*length-(d*.5)**2)))
    return ((shoulder[0]+hand[0])*.5+dy/d*h*bend,
            (shoulder[1]+hand[1])*.5-dx/d*h*bend)


def set_arm(p, which, hand, bend=1, elbow=None):
    p[which+'_hand']=hand
    p[which+'_elbow']=elbow or elbow_between(p['shoulder'],hand,bend)


def leg_knee(hip,ankle, pole=1, compress=1):
    dx=ankle[0]-hip[0];dy=ankle[1]-hip[1]
    d=max(.001,math.hypot(dx,dy))
    # Screen-calibrated bend: the source deliberately compresses the far leg.
    h=min(39*compress, math.sqrt(max(0,91*91-(d*.5)**2)))
    return ((hip[0]+ankle[0])*.5+dy/d*h*pole,
            (hip[1]+ankle[1])*.5-dx/d*h*pole)


def set_foot(p,which,contact,pole=1):
    p[which+'_foot']=contact
    p[which+'_ankle']=add(contact,(-8,-7))
    p[which+'_toe']=add(contact,(16,0))
    p[which+'_knee']=leg_knee(p['hip'],p[which+'_ankle'],pole)


def gait_pose(frame,stage,offset=0.0,scale=1.0,lean=0.0):
    q=root_progress(frame)+offset
    k=math.floor(q);u=q-k
    # Leading foot bears weight during the swing. Its integer world-step stays
    # fixed throughout this interval; stage.foot applies only camera travel.
    planted=stage.foot(k+1,lane=.5)
    start=stage.foot(k,lane=.5)
    finish=stage.foot(k+2,lane=.5)
    swing=smooth(clamp((u-.12)/.76))
    mobile=mix(start,finish,swing)
    mobile=add(mobile,(0,-52*math.sin(math.pi*swing)))
    near,far=(mobile,planted) if k%2==0 else (planted,mobile)
    centre=stage.foot(q+.32,lane=.5)
    hip=add(centre,(0,-157-4*math.sin(math.pi*u)))
    shoulder=add(hip,(13+lean,-105))
    head=add(shoulder,(5+lean*.14,-55))
    p=dict(hip=hip,shoulder=shoulder,head=head,neck=add(shoulder,(2,-22)))
    set_foot(p,'near',near)
    set_foot(p,'far',far)
    # At the start/end of swing the lower trailing leg is straight, exactly
    # the reference's characteristic long white supporting silhouette.
    moving_side='near' if k%2==0 else 'far'
    moving_knee=p[moving_side+'_knee']
    straight=mix(hip,p[moving_side+'_ankle'],.51)
    p[moving_side+'_knee']=mix(straight,moving_knee,smooth(swing*3))
    planted_side='far' if moving_side=='near' else 'near'
    p[planted_side+'_knee']=mix(p[planted_side+'_knee'],mix(hip,p[planted_side+'_ankle'],.51),smooth((u-.65)/.35))
    c=math.cos(math.pi*q)
    nh=add(shoulder,(-8+44*c,108+16*c))
    fh=add(shoulder,(-8-44*c,108-16*c))
    set_arm(p,'near',nh,-1, mix(shoulder,nh,.51))
    set_arm(p,'far',fh,1, mix(shoulder,fh,.51))
    if scale!=1:
        pivot=centre
        p={key:add(pivot,mul(sub(v,pivot),scale)) for key,v in p.items()}
    return p


def prop_world_step(name):
    return root_progress(PROP_EVENTS[name]['impact'])+PROP_EVENTS[name].get('step_offset',2.6)


def prop_contact(name,stage,kind='hand',secondary=False):
    e=PROP_EVENTS[name];x,y=stage.foot(prop_world_step(name),lane=.5)
    height=e['hit_height']
    if kind=='foot' and name in ('phone','slot'):height-=75
    if name=='bed' and secondary: height=70
    return (x-e['width']*.42, y-height)


def action_pose(base, target, kind):
    p=deepcopy(base)
    if kind=='kick':
        p['hip']=add(p['hip'],(-13,-8))
        p['shoulder']=add(p['shoulder'],(-29,-16))
        p['head']=add(p['head'],(-37,-17))
        p['neck']=add(p['neck'],(-30,-16))
        set_foot(p,'near',target,1)
        p['far_knee']=leg_knee(p['hip'],p['far_ankle'],1)
        set_arm(p,'near',add(p['shoulder'],(98,15)),-1)
        set_arm(p,'far',add(p['shoulder'],(-43,76)),1)
    else:
        lean=8 if kind=='push' else 24
        p['shoulder']=add(p['shoulder'],(lean,3))
        p['head']=add(p['head'],(lean+3,7 if kind!='upper' else -4))
        p['neck']=add(p['neck'],(lean,3))
        set_arm(p,'near',target,-1)
        set_arm(p,'far',add(p['shoulder'],(-20,77)),1)
    return p


def _hero_pose(frame,stage):
    p=gait_pose(frame,stage)
    active=None
    # Frame-specific authored strikes, keyed to the measured visible flashes.
    for hit,kind,prop,contact,pre,recovery in _ACTIONS:
        if hit-pre<=frame<=hit+recovery:
            active=(hit,kind,prop,contact,pre,recovery)
    if active:
        hit,kind,prop,contact,pre,recovery=active
        target=prop_contact(prop,stage,contact,secondary=(hit==906))
        strike=action_pose(p,target,kind)
        if frame<hit-2:
            w=smooth((frame-(hit-pre))/max(1,pre-2))
            wind=deepcopy(p)
            set_arm(wind,'near',add(p['shoulder'],(-48,67)),1)
            if kind=='kick':
                set_foot(wind,'near',add(p['hip'],(49,35)),1)
                set_arm(wind,'near',add(p['shoulder'],(65,37)),-1)
            p=blend_pose(p,wind,w*.9)
        elif frame<=hit+1:
            # Fast, almost linear snap into contact followed by two-frame hold.
            w=clamp((frame-(hit-2))/2)
            p=blend_pose(p,strike,w)
        else:
            w=1-smooth((frame-hit-1)/max(1,recovery-1))
            p=blend_pose(p,strike,w)

    # First visitor receives a calm, open-handed refusal, before the crowd grips.
    if 178<=frame<=204:
        b=deepcopy(p);set_arm(b,'near',add(p['shoulder'],(101,33)),-1)
        p=blend_pose(p,b,envelope(frame,178,185,204)*.95)

    # Dragging the four visitors: body pitches forward, rear hand gets pulled,
    # forward hand keeps reaching towards the next step.
    if 222<=frame<=346:
        w=smooth((frame-222)/36)*(1-smooth((frame-337)/9))
        b=deepcopy(p)
        b['head']=add(b['head'],(46,-8))
        # Screen-matched F300: upright torso under the head, raised lead knee,
        # open forward arm, rear arm stretched into the brown-haired grip.
        b['hip']=add(b['head'],(-7,149))
        b['shoulder']=add(b['head'],(2,53));b['neck']=add(b['head'],(0,27))
        set_arm(b,'near',add(b['head'],(114,25)),-1,add(b['head'],(57,58)))
        set_arm(b,'far',add(b['head'],(-100,118)),1,
                add(b['head'],(-48,83)))
        lead=gait_pose(frame,stage,offset=1.15)
        for side in ('near','far'):
            contact=lead[side+'_foot']
            if side=='far':contact=add(contact,(5.4,22.2))
            set_foot(b,side,contact,1)
        p=blend_pose(p,b,w)
    if 334<=frame<=351:
        w=envelope(frame,334,342,351)
        b=deepcopy(p)
        b['head']=add(b['head'],(12,-17));b['shoulder']=add(b['shoulder'],(8,-13))
        set_arm(b,'near',add(b['shoulder'],(150,10)),-1)
        set_arm(b,'far',add(b['shoulder'],(-112,-36)),1)
        p=blend_pose(p,b,w)

    # Fear/Doubt, blocked strike followed by low strike and upward counter.
    if 526<=frame<=546:
        b=deepcopy(p)
        set_arm(b,'near',add(p['head'],(63,82)),-1)
        set_arm(b,'far',add(p['head'],(22,104)),1)
        p=blend_pose(p,b,envelope(frame,526,534,546))
    if 548<=frame<=567:
        b=deepcopy(p)
        b['hip']=add(b['hip'],(15,6));b['shoulder']=add(b['shoulder'],(48,24))
        b['neck']=add(b['neck'],(48,24));b['head']=add(b['head'],(52,30))
        set_arm(b,'near',add(b['shoulder'],(125,45)),-1)
        set_arm(b,'far',add(b['shoulder'],(-32,79)),1)
        p=blend_pose(p,b,envelope(frame,548,558,567))
    if 570<=frame<=586:
        # The actual uppercut uses the FAR grey arm, while the white near arm
        # stays bent against the torso. Preserve the established head anchor.
        b=action_pose(p,add(p['head'],(152,-22)),'upper')
        h=b['head'];b['hip']=add(h,(11,160));b['shoulder']=add(h,(3,55));b['neck']=add(h,(0,28))
        set_arm(b,'far',add(h,(122,-84)),-1,add(h,(69,-25)))
        set_arm(b,'near',add(h,(36,119)),1,add(h,(-18,78)))
        back=math.ceil(root_progress(576))
        set_foot(b,'near',stage.foot(back,lane=.7),1)
        set_foot(b,'far',stage.foot(back+1,lane=.6),1)
        b['near_knee']=mix(b['hip'],b['near_ankle'],.52)
        p=blend_pose(p,b,envelope(frame,570,576,586))
    if 590<=frame<=621:
        w=smooth((frame-590)/6)*(1-smooth((frame-617)/4))
        b=deepcopy(p)
        set_arm(b,'near',add(p['head'],(69,31)),-1)
        set_arm(b,'far',add(p['head'],(16,64)),1)
        b['head']=add(b['head'],(7,-5))
        p=blend_pose(p,b,w)
    if 619<=frame<=640:
        w=envelope(frame,619,628,640)
        b=deepcopy(p)
        b['hip']=add(b['hip'],(3,11))
        b['shoulder']=add(b['hip'],(98,-36))
        b['neck']=add(b['shoulder'],(21,-13))
        b['head']=add(b['neck'],(31,-6))
        set_arm(b,'near',add(b['shoulder'],(-4,113)),1)
        set_arm(b,'far',add(b['shoulder'],(-76,57)),1)
        b['near_knee']=leg_knee(b['hip'],b['near_ankle'])
        b['far_knee']=leg_knee(b['hip'],b['far_ankle'])
        p=blend_pose(p,b,w)
    if 646<=frame<=663:
        target=add(p['hip'],(184,-72))
        b=action_pose(p,target,'kick')
        p=blend_pose(p,b,envelope(frame,646,654,663))
    if 665<=frame<=681:
        target=add(p['head'],(107,100))
        b=action_pose(p,target,'punch')
        p=blend_pose(p,b,envelope(frame,665,672,681))

    # Catch the same alarm clock and throw it before it hits at F942.
    if 916<=frame<=936:
        b=deepcopy(p)
        hand=add(p['head'],(82,17))
        if frame>=927:
            z=smooth((frame-927)/5)
            hand=mix(hand,add(p['shoulder'],(149,-26)),z)
        set_arm(b,'near',hand,-1)
        set_arm(b,'far',add(p['shoulder'],(-15,86)),1)
        w=smooth((frame-916)/3)*(1-smooth((frame-932)/4))
        p=blend_pose(p,b,w)

    # The final grab is authored rather than another walk/punch loop.
    if 979<=frame<=1042:
        w=smooth((frame-979)/6)*(1-smooth((frame-1037)/5))
        b=deepcopy(p)
        lean=scalar_keys(frame,[(979,0),(987,57),(1007,22),(1021,5),(1030,-12),(1042,0)])
        b['shoulder']=add(b['shoulder'],(lean,10 if frame<1000 else -5))
        b['neck']=add(b['neck'],(lean,8 if frame<1000 else -5))
        b['head']=add(b['head'],(lean+9,12 if frame<1000 else -8))
        hand=add(b['head'],(90,16 if frame<1008 else -20))
        set_arm(b,'near',hand,-1)
        set_arm(b,'far',add(b['shoulder'],(-67,70)),1)
        p=blend_pose(p,b,w)
    if 1008<=frame<=1034:
        w=envelope(frame,1008,1021,1034)
        b=deepcopy(p);h=b['head']
        b['hip']=add(h,(21,151));b['shoulder']=add(h,(0,55));b['neck']=add(h,(0,28))
        back=math.ceil(root_progress(1021))
        set_foot(b,'far',stage.foot(back,lane=.5),1)
        set_foot(b,'near',stage.foot(back+1,lane=.6),1)
        b['far_knee']=mix(b['hip'],b['far_ankle'],.51)
        b['near_knee']=add(b['hip'],(49,56))
        set_arm(b,'far',add(h,(-37,88)),1,add(h,(-50,78)))
        p=blend_pose(p,b,w)
    return p


def _distraction_pose(frame,stage,hero):
    p=gait_pose(frame,stage,offset=8.0,scale=.96,lean=40)
    p['hip']=add(p['hip'],(48,0))
    p['shoulder']=add(p['shoulder'],(18,10))
    p['head']=add(p['head'],(12,7));p['neck']=add(p['neck'],(14,6))
    for side in ('near','far'):
        p[side+'_knee']=leg_knee(p['hip'],p[side+'_ankle'],1)
    q=root_progress(frame)+8.0;u=q-math.floor(q)
    moving='near' if math.floor(q)%2==0 else 'far'
    swing=smooth(clamp((u-.12)/.76))
    p[moving+'_knee']=mix(mix(p['hip'],p[moving+'_ankle'],.51),p[moving+'_knee'],smooth(swing*3))
    planted='far' if moving=='near' else 'near'
    p[planted+'_knee']=mix(p[planted+'_knee'],mix(p['hip'],p[planted+'_ankle'],.51),smooth((u-.65)/.35))
    # The antagonist looks downhill, with both forearms held out in front.
    set_arm(p,'near',add(p['head'],(-65,107)),1,
            add(p['head'],(-7,115)))
    set_arm(p,'far',add(p['head'],(-99,84)),1,
            add(p['head'],(-47,111)))
    casts=[(-8,0,17),(89,97,112),(166,171,183),(196,203,216),
           (228,235,248),(247,254,263),(360,368,383),(415,424,437),
           (508,516,529),(675,684,697),(757,767,783),(845,853,868),(925,933,942)]
    power=max([envelope(frame,a,b,c) for a,b,c in casts]+[0])
    raised=deepcopy(p)
    set_arm(raised,'near',add(p['head'],(26,-56)),1,
            add(p['head'],(28,42)))
    set_arm(raised,'far',add(p['head'],(-43,-43)),1,
            add(p['head'],(-31,32)))
    p=blend_pose(p,raised,power)
    if 258<=frame<=342:
        b=deepcopy(p)
        set_arm(b,'near',add(p['head'],(-100,21)),1)
        set_arm(b,'far',add(p['head'],(-131,44)),1)
        p=blend_pose(p,b,.82+.12*math.sin(frame*.27))
    if frame>=942:
        # Hit, slide down the steps, recover to seated, get grabbed, lifted,
        # rotated and thrown. Head trajectory and angles are matched key poses.
        angle=scalar_keys(frame,[(942,0),(950,46),(958,58),(976,47),
                                 (987,8),(1008,0),(1021,-3),(1030,84),(1041,142),(1056,225)])
        p=rotate_pose(p,angle,p['hip'])
        dx=scalar_keys(frame,[(942,566),(950,500),(958,425),(976,190),
                              (987,101),(1008,104),(1021,68),(1030,132),(1041,-80),(1056,-590)])
        dy=scalar_keys(frame,[(942,-312),(950,65),(958,121),(976,42),
                              (987,-39),(1008,-65),(1021,-88),(1030,42),(1041,221),(1056,800)])
        target=add(hero['head'],(dx,dy))
        p=move_pose(p,sub(target,p['head']))
        if 978<=frame<=1003:
            # Seated bent legs before being pulled upright.
            for side,dyfoot in [('near',0),('far',-18)]:
                foot=add(p['hip'],(-90,127+dyfoot))
                set_foot(p,side,foot,-1)
                p[side+'_knee']=add(p['hip'],(-88,42+dyfoot))
        if 1006<=frame<=1033:
            w=envelope(frame,1006,1021,1033)
            b=deepcopy(p);h=b['head']
            b['hip']=add(h,(-43,150));b['shoulder']=add(h,(-17,59));b['neck']=add(h,(-10,29))
            set_foot(b,'near',add(h,(-129,305)),-1)
            set_foot(b,'far',add(h,(-118,285)),-1)
            b['near_knee']=mix(b['hip'],b['near_ankle'],.53)
            b['far_knee']=mix(b['hip'],b['far_ankle'],.53)
            p=blend_pose(p,b,w)
        if 984<=frame<=1024:
            # Both hands respond to Discipline's gripping wrist.
            h=hero['near_hand']
            set_arm(p,'near',add(h,(9,3)),1)
            set_arm(p,'far',add(h,(-13,-7)),1)
    if 1021<frame<1058:
        head_target=p['head']
        seed,_=_distraction_pose(1021,stage,_hero_pose(1021,stage))
        grip=add(seed['shoulder'],(4,-4))
        set_arm(seed,'near',add(grip,(6,0)),1)
        set_arm(seed,'far',add(grip,(-11,-8)),1)
        turn=scalar_keys(frame,[(1021,0),(1023,0),(1026,28),(1030,84),
                                (1035,122),(1041,145),(1056,225)])
        p=rotate_pose(seed,turn,seed['head'])
        p=move_pose(p,sub(head_target,p['head']))
    return p,power


# Joint traces measured from source F300.  Coordinates are source-screen pixels
# and converted about each head at the established 1.60 camera zoom.  These
# are authored dragging poses, not elongated walking rigs.
_NPC_TRACE=[
 dict(head=(314,963),neck=(342,1003),shoulder=(360,1032),hip=(438,1162),
      near_elbow=(440,1050),near_hand=(526,1006),far_elbow=(383,1105),far_hand=(427,1154),
      near_knee=(548,1239),near_ankle=(535,1398),near_foot=(543,1405),near_toe=(551,1427),
      far_knee=(457,1280),far_ankle=(447,1409),far_foot=(455,1416),far_toe=(468,1435)),
 dict(head=(183,1084),neck=(226,1126),shoulder=(241,1148),hip=(310,1287),
      near_elbow=(326,1155),near_hand=(427,1155),far_elbow=(325,1135),far_hand=(421,1136),
      near_knee=(428,1296),near_ankle=(366,1390),near_foot=(359,1400),near_toe=(351,1410),
      far_knee=(334,1360),far_ankle=(326,1455),far_foot=(334,1462),far_toe=(355,1481)),
 dict(head=(555,742),neck=(571,794),shoulder=(584,830),hip=(620,975),
      near_elbow=(617,875),near_hand=(659,885),far_elbow=(600,900),far_hand=(644,934),
      near_knee=(690,1010),near_ankle=(707,1104),near_foot=(715,1111),near_toe=(729,1112),
      far_knee=(655,1074),far_ankle=(673,1228),far_foot=(681,1235),far_toe=(700,1232)),
 dict(head=(637,1050),neck=(635,1110),shoulder=(626,1139),hip=(571,1296),
      near_elbow=(653,1200),near_hand=(672,1244),far_elbow=(642,1238),far_hand=(644,1269),
      near_knee=(518,1422),near_ankle=(399,1461),near_foot=(407,1468),near_toe=(415,1491),
      far_knee=(445,1412),far_ankle=(378,1450),far_foot=(386,1457),far_toe=(390,1490)),
]

def _npc_drag_pose(index,head,hero,frame):
    tr=_NPC_TRACE[index];origin=tr['head']
    p={k:add(head,mul(sub(v,origin),1/1.6)) for k,v in tr.items()}
    # Small resisted motion preserves the compact bent knees, without a walk
    # cycle moving suspended feet hundreds of pixels below the cluster.
    sway=(math.sin((frame-300)*.19+index)-math.sin(index))*2.0
    for key in ('near_knee','far_knee'):
        p[key]=add(p[key],(sway,sway*.4))
    if index==0:
        set_arm(p,'near',hero['far_hand'],-1,p['near_elbow'])
    elif index==1:
        # The blonde holds the brown visitor's hip/hand, not Discipline's hip.
        set_arm(p,'near',add(hero['head'],((-167.3)*.9375,221.3*.9375)),-1,p['near_elbow'])
    elif index==2:
        set_arm(p,'near',add(hero['shoulder'],(-6,-4)),-1,p['near_elbow'])
    else:
        # Orange visitor wraps the lower grey leg, not the raised white knee.
        grip=mix(hero['far_knee'],hero['far_ankle'],.65)
        set_arm(p,'near',grip,-1,p['near_elbow'])
        set_arm(p,'far',add(grip,(-13,18)),1,p['far_elbow'])
    return p


def _npc_pose(frame,stage,hero,index):
    starts=[174,210,239,250]
    if frame<starts[index] or frame>369:return None
    if frame>=343:
        released=_npc_pose(342,stage,_hero_pose(342,stage),index)
        if released is None:return None
        p,opacity,_=released;u=(frame-343)/24
        p=rotate_pose(p,[-100,-155,110,-125][index]*u,p['hip'])
        p=move_pose(p,(-260*u-75*index*u,100*u+620*u*u))
        return p,opacity*(1-smooth((frame-360)/9)),0.0
    # Appearance first takes place at distinct world positions. The first two
    # arrive on stairs, the latter two drop into the developing tangle.
    spawn=starts[index]
    offset_world=[3.2,-1.5,.5,.3][index]+root_progress(spawn)
    offset=offset_world-root_progress(frame)
    p=gait_pose(frame,stage,offset=offset,scale=[.96,.88,.98,.90][index])
    set_arm(p,'near',add(p['shoulder'],(-28,48)),1)
    set_arm(p,'far',add(p['shoulder'],(33,91)),-1)
    if index==2:p=move_pose(p,(0,-220*(1-smooth((frame-spawn)/12))))
    if index==3:p=move_pose(p,(0,-90*(1-smooth((frame-spawn)/10))))
    # Deliberately distinct silhouettes around the principal character.
    head_offsets=[(-243,93),(-330,174),(-84,-53),(-27,151)]
    head=add(hero['head'],mul(head_offsets[index],.9375))
    drag=_npc_drag_pose(index,head,hero,frame)
    grabstart=[219,231,247,252][index]
    grab=smooth((frame-grabstart)/max(5,258-grabstart))
    p=blend_pose(p,drag,grab)
    opacity=smooth((frame-spawn)/5)
    return p,opacity,grab


def _enemy_idle(frame,stage,which):
    offset=(scalar_keys(frame,[(520,3.05),(534,2.5),(540,2.3),(552,2.7),
                              (558,3.05),(570,3.45),(576,3.68),(589,3.05)])
            if which=='FEAR' else 4.55)
    p=gait_pose(frame,stage,offset=offset,scale=1.03)
    set_arm(p,'near',add(p['head'],(-72,97)),1)
    set_arm(p,'far',add(p['head'],(-108,74)),1)
    p['near_knee']=mix(p['hip'],p['near_ankle'],.51)
    p['far_knee']=mix(mix(p['hip'],p['far_ankle'],.51),p['far_knee'],.55)
    return p


def _doubt_grapple(frame,stage):
    hero=_hero_pose(frame,stage);p=_enemy_idle(frame,stage,'DOUBT')
    b=move_pose(p,sub(add(hero['head'],(-43,-10)),p['head']))
    set_arm(b,'near',add(hero['shoulder'],(8,22)),1)
    set_arm(b,'far',add(hero['neck'],(20,16)),1)
    return blend_pose(p,b,smooth((frame-584)/9))


def _doubt_flip(frame,stage):
    p=_doubt_grapple(623,stage);u=smooth((frame-623)/15)
    p=rotate_pose(p,-180*u,p['hip'])
    return move_pose(p,(145*u,-145*math.sin(math.pi*u)))


def _doubt_floor(stage):
    h=_hero_pose(638,stage);p=gait_pose(638,stage,offset=2.3)
    p=rotate_pose(p,89,p['hip'])
    return move_pose(p,sub(add(h['head'],(77,186)),p['head']))


def _doubt_up(frame,stage):
    h=_hero_pose(frame,stage);p=_enemy_idle(frame,stage,'DOUBT')
    p=move_pose(p,sub(add(h['head'],(73,31)),p['head']))
    set_arm(p,'near',add(h['shoulder'],(21,9)),1)
    set_arm(p,'far',add(h['neck'],(17,6)),1)
    return p


def _enemy_pose(frame,stage,hero,which):
    if frame<520 or frame>692:return None
    opacity=smooth((frame-520)/7)
    if which=='DOUBT':
        if frame<584:p=_enemy_idle(frame,stage,which)
        elif frame<623:p=_doubt_grapple(frame,stage)
        elif frame<638:p=_doubt_flip(frame,stage)
        elif frame<645:p=blend_pose(_doubt_flip(638,stage),_doubt_floor(stage),smooth((frame-638)/7))
        elif frame<662:p=_doubt_floor(stage)
        elif frame<674:p=blend_pose(_doubt_floor(stage),_doubt_up(frame,stage),smooth((frame-662)/9))
        else:
            # Frozen event pose, never a fresh standing/walking base at F677.
            p=_doubt_up(674,stage);u=(frame-674)/15
            p=rotate_pose(p,92*u,p['hip'])
            p=move_pose(p,(-160*u,130*u+340*u*u))
            opacity*=1-smooth((frame-684)/8)
        return p,opacity
    p=_enemy_idle(frame,stage,which)
    if 528<=frame<=543:
        b=deepcopy(p)
        b['head']=add(b['head'],(-33,14));b['shoulder']=add(b['shoulder'],(-23,8))
        set_arm(b,'near',add(hero['head'],(55,85)),1)
        p=blend_pose(p,b,envelope(frame,528,534,543))
    if 551<=frame<=567:
        p=blend_pose(p,rotate_pose(p,-16,p['hip']),envelope(frame,551,558,567))
    if 576<=frame<619:
        p=_enemy_idle(576,stage,'FEAR');u=clamp((frame-576)/34)
        p=rotate_pose(p,-53*smooth(u),p['hip'])
        p=move_pose(p,(180*u,-210*math.sin(math.pi*min(1,u*.9))))
        opacity*=1-smooth((frame-602)/11)
    elif 619<=frame<=636:
        # The return starts from its own above-frame pose. It never stacks on
        # the outbound flight for two frames and then snaps at F621.
        p=_enemy_idle(636,stage,'FEAR');u=smooth((frame-619)/17)
        p=rotate_pose(p,-30*(1-u),p['hip'])
        p=move_pose(p,(110*(1-u),-280*(1-u)))
        opacity=smooth((frame-619)/4)
        if 625<=frame<=636:
            v=envelope(frame,625,631,636)
            p=rotate_pose(p,-125*v,p['hip'])
            p=move_pose(p,(-160*v,-55*v))
    if frame>=654:
        p=_enemy_idle(654,stage,'FEAR');u=smooth((frame-654)/17)
        p=rotate_pose(p,-65*u,p['hip'])
        p=move_pose(p,(260*u,-155*math.sin(math.pi*u*.7)))
        opacity*=1-smooth((frame-667)/7)
    if frame>674:opacity=0
    return p,opacity


def _stroke(canvas,pts,fill,outline,inner,layer,opacity):
    if opacity<=0:return
    canvas.line(pts,outline,inner+7,layer=layer,opacity=opacity)
    canvas.line(pts,fill,inner,layer=layer+.1,opacity=opacity)


def _draw_actor(canvas,p,style='hero',layer=70,opacity=1,label=None,
                shirt=None,hair=None,hair_style=0,scale=1,pants=None):
    if opacity<=.002:return
    if style=='hero':
        fill='#f9faff';far='#b7bcc8';outline='#03050a';body_width=21
    elif style=='distraction':
        fill='#625875';far='#453c58';outline='#312b46';body_width=22
    elif style=='spirit':
        fill='#10111d';far='#0e101b';outline='#8170c7';body_width=14
    else:
        fill='#c9cbd1';far='#9397a1';outline='#08090f';body_width=17
    body_width*=scale
    # Feet and arms behind the body are always drawn first.
    for which,color,lev in [('far',far,layer),('near',fill,layer+3)]:
        leg=[p['hip'],p[which+'_knee'],p[which+'_ankle'],p[which+'_toe']]
        _stroke(canvas,leg,color,outline,body_width,lev,opacity)
        arm=[p['shoulder'],p[which+'_elbow'],p[which+'_hand']]
        _stroke(canvas,arm,color,outline,body_width*.84,lev+.5,opacity)
    _stroke(canvas,[p['hip'],p['shoulder']],fill,outline,body_width+1,layer+2,opacity)
    _stroke(canvas,[p['shoulder'],p['neck'],add(p['head'],(0,24*scale))],
            fill,outline,body_width*.69,layer+2.1,opacity)
    # Clothing belongs to the stylized NPCs only; their faces remain featureless.
    if style=='npc':
        canvas.line([p['hip'],mix(p['hip'],p['shoulder'],.62)],pants or '#1b1d26',
                    body_width+1,layer=layer+3.5,opacity=opacity)
        if shirt:
            canvas.line([mix(p['hip'],p['shoulder'],.59),p['shoulder']],shirt,
                        body_width+3,layer=layer+3.6,opacity=opacity)
        # Black trousers keep the distinct bent and dragged silhouettes.
        for which in ('far','near'):
            canvas.line([p['hip'],p[which+'_knee'],p[which+'_ankle']],
                        (pants or '#1c1d26') if which=='near' else (pants or '#14151e'),body_width-1,
                        layer=layer+3.7,opacity=opacity)
    hr=(28 if style!='spirit' else 29)*scale
    hx,hy=p['head']
    face=fill if style!='npc' else '#dad9da'
    canvas.circle(hx,hy,hr,face,stroke=outline,width=3.5 if style!='spirit' else 3,
                  layer=layer+5,opacity=opacity)
    if style=='spirit':
        # Small highlights evoke the reference's dark, glowing orb heads.
        canvas.ellipse(hx-10*scale,hy-7*scale,7*scale,8*scale,'#bdb0ff',
                       layer=layer+5.1,opacity=opacity*.55)
        canvas.circle(hx-8*scale,hy-9*scale,2.8*scale,'#f2eaff',
                      layer=layer+5.2,opacity=opacity*.85)
    if style=='npc' and hair:
        # Asymmetric silhouettes distinguish brown bob, blonde ponytail,
        # black long hair and orange bob rather than anonymous cloned NPCs.
        if hair_style==0:
            canvas.polygon([(hx-hr-3,hy+7),(hx-hr-6,hy-12),(hx-hr*.4,hy-hr-5),
                            (hx+hr*.6,hy-hr-3),(hx+hr+2,hy-5),(hx+8,hy-8),
                            (hx+12,hy+hr+10),(hx-hr-4,hy+hr+15)],hair,
                           stroke=outline,width=3,layer=layer+5.4,opacity=opacity)
            canvas.ellipse(hx+10,hy+5,hr*.56,hr*.80,face,layer=layer+5.5,opacity=opacity)
        elif hair_style==1:
            canvas.polygon([(hx-hr,hy+2),(hx-hr-1,hy-13),(hx-7,hy-hr-4),
                            (hx+hr-2,hy-hr*.55),(hx+hr+2,hy+1),(hx+6,hy-6),
                            (hx-1,hy+14)],hair,stroke=outline,width=2.5,
                           layer=layer+5.4,opacity=opacity)
            tail=[(hx-hr+2,hy-6),(hx-hr-21,hy+7),(hx-hr-15,hy+47),(hx-hr-22,hy+73),
                  (hx-hr-4,hy+49),(hx-hr-5,hy+18)]
            canvas.polygon(tail,hair,stroke=outline,width=2,layer=layer+4.8,opacity=opacity)
        elif hair_style==2:
            canvas.polygon([(hx-hr-5,hy+18),(hx-hr-6,hy-12),(hx-14,hy-hr-6),
                            (hx+13,hy-hr-8),(hx+hr+2,hy-10),(hx+12,hy-5),
                            (hx+4,hy+24),(hx-5,hy+53),(hx-hr-9,hy+69)],hair,
                           stroke=outline,width=3,layer=layer+5.4,opacity=opacity)
            canvas.ellipse(hx+11,hy+3,hr*.50,hr*.77,face,layer=layer+5.5,opacity=opacity)
        else:
            canvas.polygon([(hx-hr-3,hy+13),(hx-hr-5,hy-7),(hx-12,hy-hr-4),
                            (hx+12,hy-hr-7),(hx+hr+4,hy-4),(hx+12,hy-7),
                            (hx+4,hy+15),(hx-hr+4,hy+29)],hair,
                           stroke=outline,width=3,layer=layer+5.4,opacity=opacity)
    if label and opacity>.18:
        # Text primitive must transform its anchor but not its font size.
        canvas.text(hx,hy-82,label,36,'#fafaff',layer=150,anchor='center',
                    stroke='#03040a',stroke_width=2,opacity=opacity)


def _clock_anchor(frame,hero,distraction):
    if frame<918 or frame>979:return None
    if frame<=926:return hero['near_hand'],-16
    if frame<=942:
        t=clamp((frame-927)/15)
        # A short, forceful arc; endpoints are the same clock, not replacements.
        start=(400,977)
        target=distraction['head'] if frame<942 else (881,642)
        pos=mix(start,target,t)
        pos=add(pos,(0,-96*math.sin(math.pi*t)))
        return pos,-16+450*t
    t=(frame-942)/37
    return (881-670*t,642-120*math.sin(math.pi*t)+790*t*t),434+600*t


def _hero_trail_enabled(frame):
    return any(a<=frame<=b for a,b in [
        (338,348),(395,399),(407,412),(479,485),(491,498),(554,560),
        (574,582),(624,639),(651,660),(669,680),(735,741),(749,755),
        (821,826),(887,893),(927,934),(982,990),(1018,1046)])


def draw_characters(canvas,frame,stage):
    """Draw all actors and return deterministic prop/effect attachment anchors."""
    frame=float(frame)
    hero=_hero_pose(frame,stage)
    distraction,power=_distraction_pose(frame,stage,hero)
    if 984<=frame<=1025:
        # A single master contact prevents the two independently authored rigs
        # from sliding apart during the grab and lift.
        grip=add(distraction['shoulder'],(4,-4))
        set_arm(hero,'near',grip,-1)
        set_arm(distraction,'near',add(grip,(6,0)),1)
        set_arm(distraction,'far',add(grip,(-11,-8)),1)
    npcs=[]
    for i in range(4):
        item=_npc_pose(frame,stage,hero,i)
        if item:npcs.append((i,*item))
    # Four control strings, anchored to the antagonist's hands and followers.
    if 255<=frame<343:
        op=smooth((frame-255)/4)
        for i,p,alpha,grab in npcs:
            target=p['shoulder'] if i in (0,1) else p['near_hand']
            start=distraction['near_hand'] if i%2==0 else distraction['far_hand']
            canvas.line([start,target],'#5d347c',5,layer=48,opacity=op*.20)
            canvas.line([start,target],'#b687ce',2.0,layer=48.1,opacity=op*.78)
    palette=[('#ba274c','#533b36',0),('#2bb5a9','#d9c358',1),
             ('#8541bc','#171722',2),('#e5bc2e','#b86137',3)]
    for i,p,op,grab in npcs:
        shirt,hair,hs=palette[i]
        _draw_actor(canvas,p,'npc',layer=79 if i==3 else 50+i*1.5,opacity=op,
                    shirt=shirt,hair=hair,hair_style=hs,scale=[.96,.88,.98,.90][i],
                    pants=['#28344b','#191b21','#526c87','#1f1e25'][i])

    hide_distraction=522<=frame<=679
    distraction_alpha=(1-smooth((frame-1045)/12)) if frame>=1045 else 1.0
    if not hide_distraction and frame<1058:
        if 943<=frame<=958 or 1019<=frame<=1050:
            for delay,op in [(6,.085),(4,.12),(2,.18)]:
                h=_hero_pose(frame-delay,stage)
                old,_=_distraction_pose(frame-delay,stage,h)
                _draw_actor(canvas,old,'distraction',layer=58,opacity=op*distraction_alpha)
        _draw_actor(canvas,distraction,'distraction',layer=80 if 1008<=frame<=1034 else 60,
                    opacity=distraction_alpha,label='DISTRACTION')

    enemies={}
    for which in ('FEAR','DOUBT'):
        item=_enemy_pose(frame,stage,hero,which)
        if not item:continue
        ep,op=item;enemies[which]=ep
        rapid=(574<=frame<=588 or 622<=frame<=642 or 650<=frame<=690)
        if rapid:
            for delay,ghostop in [(8,.055),(6,.08),(4,.12),(2,.17)]:
                old=_enemy_pose(frame-delay,stage,_hero_pose(frame-delay,stage),which)
                if old:_draw_actor(canvas,old[0],'spirit',layer=59,
                                   opacity=ghostop*op)
        _draw_actor(canvas,ep,'spirit',layer=64 if which=='DOUBT' else 62,
                    opacity=op,label=which)

    if _hero_trail_enabled(frame):
        for delay,op in [(4,.075),(2,.13)]:
            _draw_actor(canvas,_hero_pose(frame-delay,stage),'hero',layer=68,opacity=op)
    _draw_actor(canvas,hero,'hero',layer=70,label='DISCIPLINE')

    active_prop=None;contact_point=hero['near_hand']
    active_action=None
    for hit,kind,prop,contact,pre,recovery in _ACTIONS:
        if hit-pre<=frame<=hit+recovery:
            active_prop=prop;active_action=kind
            contact_point=hero['near_foot'] if contact=='foot' else hero['near_hand']
    impacts=[]
    for event in IMPACT_EVENTS:
        age=frame-event['frame']
        if 0<=age<=9:
            # Evaluate the event pose against today's camera/stage transform,
            # anchoring the burst to its original world contact, not the hand
            # already recovering from the hit.
            at_hit=_hero_pose(event['frame'],stage)
            if event.get('prop'):
                where=prop_contact(event['prop'],stage,event['contact'],secondary=(event['frame']==906))
            elif event['contact']=='body':where=add(at_hit['shoulder'],(2,40))
            elif event['contact']=='ground':where=stage.foot(root_progress(event['frame'])+2.1,lane=.5)
            elif event['contact']=='distraction':
                old_distraction,_=_distraction_pose(941,stage,_hero_pose(941,stage))
                where=old_distraction['head']
            elif event['contact']=='foot':where=at_hit['near_foot']
            elif event['frame']==576:where=at_hit['far_hand']
            else:where=at_hit['near_hand']
            impacts.append(dict(event,age=age,position=where,point=where))
    result={
        'hero_head':hero['head'], 'hero_shoulder':hero['shoulder'],
        'hero_hip':hero['hip'], 'hero_hands':{'near':hero['near_hand'],'far':hero['far_hand']},
        'hero_feet':{'near':hero['near_foot'],'far':hero['far_foot']},
        'hero_forearm':(hero['near_elbow'],hero['near_hand']),
        'hero_hand':hero['near_hand'], 'hero_foot':hero['near_foot'],
        'distraction_head':distraction['head'],
        'distraction_hands':{'near':distraction['near_hand'],'far':distraction['far_hand']},
        'distraction_glow':power if not hide_distraction else 0,
        'distraction_opacity':distraction_alpha if not hide_distraction else 0,
        'active_prop':active_prop, 'active_action':active_action,
        'hit_point':contact_point, 'impacts':impacts,
        'hero_pose':hero, 'distraction_pose':distraction, 'enemy_poses':enemies,
        'npc_poses':[p for _,p,_,_ in npcs],
        'progress':root_progress(frame),
    }
    clock=_clock_anchor(frame,hero,distraction)
    if clock:
        result['clock'],result['clock_angle']=clock
        result['clock_opacity']=1-smooth((frame-969)/10)
    return result
