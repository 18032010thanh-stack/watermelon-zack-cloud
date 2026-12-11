"""Independent, deterministic 2.5D performance for FIRE REFERENCE.

All points are (world X, world Z), metres, with floor Z=0. No bpy import.
This is a procedural joint rig with analytic two-link IK, not a claim to
possess the reference author's animation files. Evaluation is stateless.
"""
import math
import json
from pathlib import Path
from functools import lru_cache

FPS = 60
DURATION = 48.5
LANES = ('madness', 'obsession', 'discipline', 'motivation')
COLORS = {'madness':'BCEE09', 'obsession':'FD3F49', 'discipline':'3481FA',
          'motivation':'FDC325', 'npc':'A59DA2', 'purpose':'FFF8E4'}
JOINTS = ('hip','shoulder','head','elbow_l','hand_l','elbow_r','hand_r',
          'knee_l','foot_l','knee_r','foot_r')
REFERENCE_RUN_PERIOD = 37/60
REFERENCE_RUN_DISTANCE = 1.64
REFERENCE_RUN_SPEED = REFERENCE_RUN_DISTANCE/REFERENCE_RUN_PERIOD
DISCIPLINE_APPROACH_OFFSET = (REFERENCE_RUN_SPEED-2.)*17.5
ANCHORS = {
 'madness': {'slab':(30.95,.20), 'exit':55.8},
 'obsession': {'pile_first':(8.2,0), 'pile_second':(48.93,0), 'exit':49.3},
 'discipline': {'slab':(39.08,.22), 'fulcrum':(37.8,.40), 'exit':68.3},
 'motivation': {'seat':(8.30,.19), 'slab':(13.5,.22), 'beam':(13.475,2.05+2.075*math.tan(.16)), 'exit':17.6},
}

def clamp(v, a=0., b=1.): return max(a,min(b,v))
def ease(v): v=clamp(v); return v*v*(3-2*v)
def ramp(t,a,b): return ease((t-a)/(b-a)) if b!=a else float(t>=a)
def mix(a,b,u): return a+(b-a)*u
def mixp(a,b,u): return (mix(a[0],b[0],u),mix(a[1],b[1],u))
def add(a,b): return (a[0]+b[0],a[1]+b[1])
def hex_mix(a,b,u):
    return ''.join(f'{round(mix(int(a[i:i+2],16),int(b[i:i+2],16),u)):02X}' for i in (0,2,4))
def ik(start,end,a=.38,b=.38,bend=1):
    """Joint at a two-link bend. Targets stay authoritative; stretch is capped
    by callers' layout, and the returned joint is finite even at coincidence."""
    dx,dz=end[0]-start[0],end[1]-start[1]
    distance=max(math.hypot(dx,dz),1e-7)
    d=min(distance,a+b-1e-5)
    c=clamp((a*a+d*d-b*b)/(2*a*d),-1.,1.)
    s=math.sqrt(max(0.,1-c*c))*bend
    ux,uz=dx/distance,dz/distance
    return (start[0]+a*(ux*c-uz*s),start[1]+a*(uz*c+ux*s))

def _hermite_points(keys,x,zero_ends=False):
    """C1 interpolation of unevenly spaced observed/reconstructed key points."""
    if x<=keys[0][0]:return keys[0][1]
    if x>=keys[-1][0]:return keys[-1][1]
    i=next(i for i in range(len(keys)-1) if keys[i][0]<=x<keys[i+1][0])
    xa,a=keys[i];xb,b=keys[i+1];h=xb-xa;u=(x-xa)/h
    def slope(j):
        if zero_ends and j in (0,len(keys)-1):return (0.,0.)
        left=max(0,j-1);right=min(len(keys)-1,j+1)
        dt=keys[right][0]-keys[left][0]
        return tuple((keys[right][1][k]-keys[left][1][k])/dt for k in (0,1))
    ma,mb=slope(i),slope(i+1)
    h00=2*u**3-3*u**2+1;h10=u**3-2*u*u+u;h01=-2*u**3+3*u*u;h11=u**3-u*u
    return tuple(h00*a[k]+h10*h*ma[k]+h01*b[k]+h11*h*mb[k] for k in (0,1))

@lru_cache(maxsize=1)
def _source_run_tracks():
    path=Path(__file__).resolve().parents[1]/'reference'/'RUN_CYCLE_KEYPOSES.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    mapping={'hip':'hip','shoulder':'shoulder','head':'head',
             'near_elbow':'elbow_r','near_wrist':'hand_r','far_elbow':'elbow_l','far_wrist':'hand_l',
             'near_knee':'knee_r','near_ankle':'foot_r','far_knee':'knee_l','far_ankle':'foot_l'}
    tracks={joint:[] for joint in JOINTS}
    samples=data['keyposes']
    for key,ours in mapping.items():
        clear=[]
        for sample in samples:
            value=sample['joints_hip_relative_xz_m'][key]
            if value is not None:
                clear.append((sample['source_frame_zero_based'],
                              (sample['estimated_hip_world_dx_from_f0_m']+value[0],
                               sample['hip_height_m']+value[1])))
        for sample in samples:
            f=sample['source_frame_zero_based']
            value=next((v for ff,v in clear if ff==f),None)
            # F24 obscured far arm is reconstructed between the clearF20/F30
            # samples. It is never silently converted to a zero joint.
            if value is None:value=_hermite_points(clear,f)
            tracks[ours].append((f,value))
        first=tracks[ours][0][1]
        tracks[ours].append((37,(first[0]+REFERENCE_RUN_DISTANCE,first[1])))
        # Periodic neighbours ensure derivative continuity at cycle closure.
        before=tracks[ours][-2]
        after=tracks[ours][1]
        tracks[ours].insert(0,(before[0]-37,(before[1][0]-REFERENCE_RUN_DISTANCE,before[1][1])))
        tracks[ours].append((after[0]+37,(after[1][0]+REFERENCE_RUN_DISTANCE,after[1][1])))
    return tracks

def reference_run(root_x,t):
    """Source-derived Discipline gait with measured footplant anchors.

    root_x retains the existing scenario coordinates. pose_at applies the
    shared corridor offset so the actual root travels at the observed speed.
    No screenshot texture, optical-flow frames, or author asset is used.
    """
    phase_frame=(t*60)%37;cycle_index=math.floor(t*60/37)
    tracks=_source_run_tracks()
    p={key:_hermite_points(track,phase_frame) for key,track in tracks.items()}
    if phase_frame<=16:
        far=(.23,0.)
    elif phase_frame>=34:
        far=(1.87,0.)
    else:
        far=_hermite_points([(16,(.23,0)),(20,(.41,.22)),(24,(.86,.32)),
                              (30,(1.58,.25)),(34,(1.87,0))],phase_frame,zero_ends=True)
    if 18.5<=phase_frame<=31:
        near=(1.04,0.)
    else:
        phase=phase_frame if phase_frame<18.5 else phase_frame-37
        near=_hermite_points([(-6,(-.60,0)),(0,(-.53,.18)),(5,(-.02,.32)),
                               (10,(.59,.28)),(15,(1.01,.09)),(18.5,(1.04,0))],phase,zero_ends=True)
        if phase_frame>31:near=(near[0]+REFERENCE_RUN_DISTANCE,near[1])
    p['foot_l']=(far[0],max(0.,far[1]));p['foot_r']=(near[0],max(0.,near[1]))
    # Preserve fixed endpoints and segment lengths instead of freely blending
    # every knee. Slight drawn limb length variation remains in upper-body data.
    p['knee_l']=ik(p['hip'],p['foot_l'],.445,.445,1)
    p['knee_r']=ik(p['hip'],p['foot_r'],.445,.445,1)
    nominal_travel=REFERENCE_RUN_SPEED*t
    dx=root_x-.035+cycle_index*REFERENCE_RUN_DISTANCE-nominal_travel
    return shift(p,dx)

def actor(name,p,color,facing=1,outline=False,depth=-.70,injured=False,**extra):
    result={'id':name,'points':p,'color':color,'far_color':hex_mix(color,'282124',.48),
            'outline':outline,'facing':facing,'depth':depth,'injured':injured,
            'radius':.045,'head_radius':.175,'visible':True}
    result.update(extra)
    return result

def standing(x,t=0,facing=1,stance=.24,lean=0,hip_z=.90):
    breath=.009*math.sin(t*3.0)
    hip=(x,hip_z+breath); shoulder=(x+facing*lean,hip_z+.53+breath)
    p={'hip':hip,'shoulder':shoulder,'head':add(shoulder,(.025*facing,.23)),
       'foot_l':(x-.20*facing,.035),'foot_r':(x+stance*facing,.035)}
    for side,dx in [('l',-.18),('r',.20)]:
        foot=p['foot_'+side]
        p['knee_'+side]=ik(hip,foot,.49,.49,facing)
        hand=add(shoulder,(dx*facing,-.55))
        p['hand_'+side]=hand;p['elbow_'+side]=ik(shoulder,hand,.34,.34,-facing)
    return p

def run(x,t,speed=2.0,facing=1,phase=0.,load=False,energy=1.,cycle=None,period_override=None):
    cadence=2.25 if not load else 1.95
    cadence*=.75+.25*energy
    period=period_override if period_override else 1./cadence
    cyc=(t/period+phase if cycle is None else cycle)%1.
    bob=.035*math.cos(4*math.pi*cyc)
    hip=(x,.72+bob)
    shoulder=(x+facing*(.19 if not load else .09),1.41+bob)
    p={'hip':hip,'shoulder':shoulder,'head':add(shoulder,(.075*facing,.23))}
    stride=speed*period
    for side,offset in [('l',0.),('r',.5)]:
        u=(cyc+offset)%1.
        if u<.44:
            foot=(x+facing*(.36*stride-speed*period*u),.035)
        else:
            s=(u-.44)/.56
            # Heel first folds behind the hip, then swings through. During
            # stance, x-speed cancels root travel exactly for linear runs.
            fx=mix(-.08*stride,-.82*stride,ease(s/.30)) if s<.30 else mix(-.82*stride,.36*stride,ease((s-.30)/.70))
            foot=(x+facing*fx,.035+.44*energy*math.sin(math.pi*s))
        p['foot_'+side]=foot
        p['knee_'+side]=ik(hip,foot,.49,.49,facing)
        arm_phase=math.sin(2*math.pi*(cyc+offset))
        hand=(shoulder[0]+facing*(.02+.38*arm_phase),shoulder[1]-.28+.25*max(0.,arm_phase))
        p['hand_'+side]=hand
        p['elbow_'+side]=ik(shoulder,hand,.34,.34,-facing)
    return p

def blend(a,b,u): return {key:mixp(a[key],b[key],u) for key in JOINTS}
def shift(p,dx=0.,dz=0.): return {k:(v[0]+dx,v[1]+dz) for k,v in p.items()}
def mirror(p,x): return {k:(2*x-v[0],v[1]) for k,v in p.items()}
def hands(p,left,right,bend=1):
    p=dict(p)
    for side,point in [('l',left),('r',right)]:
        p['hand_'+side]=point;p['elbow_'+side]=ik(p['shoulder'],point,.35,.35,bend)
    return p

def seated(x,t=0,ground=False,facing=1):
    z=.18 if ground else .56
    p=standing(x,t,facing,hip_z=z)
    p['shoulder']=(x-.12*facing,z+.52);p['head']=add(p['shoulder'],(0,.23))
    p['knee_l']=(x+.48*facing,z-.03);p['foot_l']=(x+.70*facing,.035)
    p['knee_r']=(x+.52*facing,z+.05);p['foot_r']=(x+.88*facing,.035)
    if ground:
        p['hand_l']=(x-.42*facing,.06);p['hand_r']=(x-.30*facing,.06)
        p['elbow_l']=(x-.45*facing,.28);p['elbow_r']=(x-.37*facing,.28)
    else:
        p['hand_l']=(x+.30*facing,z+.05);p['hand_r']=(x+.34*facing,z+.06)
        p['elbow_l']=(x+.04*facing,z+.21);p['elbow_r']=(x+.02*facing,z+.24)
    return p

def crawl(x,t,injured=True):
    cyc=(t*1.30)%1.; bob=.018*math.sin(cyc*math.tau)
    p={'hip':(x-.36,.25+bob),'shoulder':(x+.22,.42+bob),'head':(x+.44,.57+bob),
       'knee_l':(x-.78,.13),'foot_l':(x-1.17,.06),
       'knee_r':(x-.63,.20),'foot_r':(x-.86,.09)}
    for side,phase in [('l',0),('r',.5)]:
        u=(cyc+phase)%1
        if u<.62: hx=x+.61-.47*u/.62; hz=.055
        else:
            s=(u-.62)/.38; hx=x+.14+.47*ease(s);hz=.055+.16*math.sin(math.pi*s)
        p['hand_'+side]=(hx,hz)
        p['elbow_'+side]=ik(p['shoulder'],p['hand_'+side],.34,.34,-1)
    return p

def prone_victim(x,t=0,injured=True):
    breath=.010*math.sin(t*3.7)
    return {'hip':(x,.24),'shoulder':(x+.52,.33+breath),'head':(x+.76,.48+breath),
            'knee_l':(x-.44,.10),'foot_l':(x-.85,.045),
            'knee_r':(x-.46,.16),'foot_r':(x-.89,.08),
            'elbow_l':(x+.70,.08),'hand_l':(x+.97,.06),
            'elbow_r':(x+.44,.07),'hand_r':(x+.78,.06)}

def punch(x,t,start=5.,facing=1,power=1.,target=None):
    period=.84 if power>.7 else 1.16
    u=((t-start)/period)%1.
    strike=ramp(u,.19,.32)*(1-ramp(u,.36,.63))
    recoil=.045*math.sin(u*math.tau)
    p=standing(x,t,facing,stance=.40,lean=.09+strike*.11,hip_z=.85-recoil)
    s=p['shoulder']
    target=target or (x+facing*.80,1.36)
    rear=(s[0]-facing*.15,s[1]+.12)
    hand=mixp(rear,target,strike)
    guard=(s[0]+facing*.25,s[1]-.04)
    p=hands(p,guard,hand,-facing)
    # Direct elbow arc prevents a two-link branch flip when the fist travels
    # close to its shoulder during wind-up. Both endpoints remain continuous.
    elbow_back=(s[0]-.20*facing,s[1]-.25)
    elbow_hit=((s[0]+target[0])*.5,(s[1]+target[1])*.5-.045)
    p['elbow_r']=mixp(elbow_back,elbow_hit,strike)
    p['head']=add(s,(facing*.03,.23))
    return p,{'phase':u,'impact':u>=.31 and u<.40,'power':power,'point':target}

def carry_pose(carrier,t):
    """Victim torso across shoulders: head behind/left, injured legs forward/right."""
    s=carrier['shoulder']; sway=.025*math.sin(t*math.tau*1.95)
    return {'hip':(s[0]+.35,s[1]-.08),
            'shoulder':(s[0]-.30,s[1]-.19),
            'head':(s[0]-.57,s[1]-.63+sway),
            'elbow_l':(s[0]-.61,s[1]-.89+sway),'hand_l':(s[0]-.57,s[1]-1.06+sway),
            'elbow_r':(s[0]-.44,s[1]-.83+sway),'hand_r':(s[0]-.40,s[1]-.99+sway),
            'knee_l':(s[0]+.28,s[1]-.32),'foot_l':(s[0]+.30+sway,s[1]-.70),
            'knee_r':(s[0]+.39,s[1]-.28),'foot_r':(s[0]+.40+sway,s[1]-.65)}

def carry_support(p):
    """Observed source arm silhouette, with rear tip below head centre."""
    p=dict(p);s=(p['head'][0],p['shoulder'][1]);p['shoulder']=s
    p['elbow_l']=add(s,(-.35,.11));p['hand_l']=add(s,(-.12,-.06))
    p['elbow_r']=add(s,(.08,-.32));p['hand_r']=add(s,(.18,-.02))
    return p

def motivation_rest(t):
    x=8.30;breath=.004*math.sin(t*2.5)
    return {'hip':(x,.19),'shoulder':(x+.05,.92+breath),'head':(x+.06,1.15+breath),
            'elbow_l':(x-.06,.51),'hand_l':(x+.33,.46),
            'elbow_r':(x-.03,.49),'hand_r':(x+.30,.45),
            'knee_l':(x+.37,.39),'foot_l':(x+.69,.035),
            'knee_r':(x+.40,.34),'foot_r':(x+.75,.015)}

MADNESS_PIN_CAMERA_X=31.11032331434413+122/(1080/5.82)
def madness_pin_pose(t):
    # Visible joints measured from F945. The mostly obscured far arm is a
    # reconstructed brace, explicitly not claimed as an observed landmark.
    pixels={'head':(703,471),'shoulder':(663,497),'hip':(537,531),
            'elbow_r':(640,558),'hand_r':(694,575),'elbow_l':(616,552),'hand_l':(666,575),
            'knee_r':(549,580),'foot_r':(468,574),'knee_l':(495,567),'foot_l':(418,573)}
    scale=1080/5.82
    p={k:(MADNESS_PIN_CAMERA_X+(v[0]-540)/scale,(584-v[1])/scale) for k,v in pixels.items()}
    breath=.008*math.sin((t-15.75)*3.0)
    for k in ('head','shoulder'):p[k]=add(p[k],(0,breath))
    return p

def purpose_npc_pass(p,t):
    """Step over the persistent slab and lower the torso under the held beam.

    Each foot samples a continuous approach/exit to the existing slab surface.
    A planted world foot retains its anchor. The object itself never moves to
    clear a passing actor. Beam clearance uses the same actual underside plane.
    """
    p=dict(p);terrain={}
    for side in ('l','r'):
        fx,fz=p['foot_'+side]
        # Keep a fast-flight ankle within the rig's attainable reach.
        if fz>.08:fx=clamp(fx,p['hip'][0]-.85,p['hip'][0]+.85)
        terrain[side]=.44*ramp(fx,12.10,12.70)*(1-ramp(fx,14.30,14.80))
        p['foot_'+side]=(fx,fz+terrain[side])
    support=.20*max(terrain.values())+.65*min(terrain.values())
    for key in ('hip','shoulder','head','elbow_l','hand_l','elbow_r','hand_r'):
        p[key]=add(p[key],(0,support))
    if t>=38.6:
        head=p['head']
        if 10.05<head[0]<16.90:
            reference_height=mix(3.6,2.05,ramp(t,38.6,39.18))
            beam_under=reference_height+(head[0]-11.4)*math.tan(.16)-.175/math.cos(.16)
            duck_margin=mix(.25,.04,ramp(head[0],11.7,12.6))
            lower=max(0.,head[1]+.175+duck_margin-beam_under)
            for key in ('shoulder','head','elbow_l','hand_l','elbow_r','hand_r'):
                p[key]=add(p[key],(0,-lower))
            p['hip']=add(p['hip'],(0,-.60*lower))
    # Knees are solved after the surface and clearance adjustments.
    for side in ('l','r'):
        p['knee_'+side]=ik(p['hip'],p['foot_'+side],.49,.49,1)
    return p

def camera(x,width=10.8,z=.82): return {'x':x,'z':z,'width':width}
def prop(x,z=0.,angle=0.,visible=True,**extra):
    d={'x':x,'z':z,'angle':angle,'visible':visible};d.update(extra);return d

def _npc_runs(t,cam,lane,until=15.):
    if t>until:return []
    # Independent IDs/phase/speeds; no randomized process seed or reset at shard.
    actors=[]
    for i,(offset,speed) in enumerate([(-4.42,2.05),(-3.08,2.28),(-1.96,2.16),(2.77,2.02),(4.33,2.19)]):
        x=offset+speed*t
        gait_speed=speed
        if lane in (0,3):
            dt=max(0.,t-2.0)
            direction=-1 if i<3 and lane==0 else 1
            distance=.24*dt*dt if dt<3 else 1.44*dt-2.16
            x+=direction*distance
            gait_speed=max(.7,speed+direction*.48*min(dt,3.))
        if lane==2:
            # The hero overtakes the left group while the front group pulls
            # ahead; no camera-following gray crowd persists into the rescue.
            dt=max(0.,t-2);direction=-1 if i<3 else 1
            distance=.225*dt*dt if dt<2 else .9*(dt-1)
            x+=direction*distance;gait_speed+=direction*.9*clamp(dt/2)
        if abs(x-cam['x'])<cam['width']*.65:
            actors.append(actor(f'npc_{lane}_{i}',run(x,t,gait_speed,phase=.17*i+.11*lane),COLORS['npc'],depth=-.65+i*.004))
    return actors

def _madness(t):
    color=COLORS['madness']; props={};events={};injured=t>=15.63
    if t<15.25:
        x=2.05*t;p=run(x,t,2.05,phase=.27)
        jump=.50*math.sin(math.pi*clamp((t-5.60)/.86)) if 5.6<t<6.46 else 0
        p=shift(p,dz=jump)
        cam=camera(x+1.065)
    elif t<16.25:
        x=31.2625;u=ramp(t,15.25,15.70)
        p=blend(run(x,15.25,2.05,phase=.27),madness_pin_pose(t),u)
        p['foot_l']=mixp(run(x,15.25,2.05,phase=.27)['foot_l'],madness_pin_pose(t)['foot_l'],ramp(t,15.25,15.42))
        cam=camera(mix(x+1.065,MADNESS_PIN_CAMERA_X,u),mix(10.8,5.82,u),mix(.82,145/(1080/5.82),u))
    elif t<21.75:
        x=32.206
        pull=ramp(t,20.75,21.32)
        p=madness_pin_pose(t)
        tug=.10*math.sin((t-16.25)*2.8)+.45*pull
        for key in ('hip','shoulder','head'):p[key]=add(p[key],(tug,0))
        for side,phase in [('l',0),('r',math.pi)]:
            p['hand_'+side]=add(p['hand_'+side],(.05*math.sin(t*2.8+phase),0))
            p['elbow_'+side]=ik(p['shoulder'],p['hand_'+side],.35,.35,-1)
        p['foot_l']=add(p['foot_l'],(.45*ramp(t,21.30,21.55),0))
        p['knee_l']=ik(p['hip'],p['foot_l'],.445,.445,1)
        cam=camera(MADNESS_PIN_CAMERA_X,5.82,145/(1080/5.82))
        events['injury_jerk']=20.95<t<21.50
    elif t<40.75:
        x=32.65+(56.50-32.65)*clamp((t-21.75)/19.)
        p=crawl(x,t);cam=camera(x+.80,mix(7.2,10.0,ramp(t,21.75,23.0)))
    else:
        x=57.20
        final={'hip':(x+.62,.13),'shoulder':(x+.08,.54),'head':(x-.05,.79),
               'elbow_l':(x-.06,.28),'hand_l':(x+.23,.05),'elbow_r':(x,.26),'hand_r':(x+.30,.05),
               'knee_l':(x+1.04,.15),'foot_l':(x+1.15,.14),
               'knee_r':(x+1.03,.32),'foot_r':(x+1.32,.035)}
        p=blend(crawl(56.5,t),final,ramp(t,40.75,41.8));cam=camera(x-.47,9.0,z=.93)
    props['slab']=prop(30.981,mix(3.4,.20,ramp(t,15.25,15.63)),angle=.06,visible=t>=15.25,scale=(.96/1.8,1.,.34/.4))
    # Keep the withdrawing leg behind the concrete until its full stroke has
    # cleared the tilted slab's conservative right edge. A time-only release
    # at 21.30 s exposed the still-covered shin for one frame.
    slab_right=30.981+.48*math.cos(.06)+.17*math.sin(.06)
    covered_ankle=min(p[k][0] for k in ('hip','knee_l','foot_l'))-.045<=slab_right
    pinned=(15.25<=t<21.3) or (21.3<=t<21.75 and covered_ankle)
    hero=actor('hero',p,color,injured=injured,injured_leg='l',pinned_leg=('l' if pinned else None))
    rank='2ND' if t>=2413/60 else ''
    return {'actors':_npc_runs(t,cam,0)+[hero],'camera':cam,'props':props,'events':events,
            'labels':{'title':'MADNESS','rank':rank,'saved':None,'color':color}}

@lru_cache(maxsize=1)
def _red_ram_data():
    path=Path(__file__).resolve().parents[1]/'reference'/'RED_RAM_KEYPOSES.json'
    return json.loads(path.read_text(encoding='utf-8'))

def _red_sample(section,frame):
    """Interpolate traced visible joints, not a generic punching IK target.

    Duplicate observed keys preserve the actual holds. Short drive/recoil
    intervals use linear timing and long load intervals use ease-in/out.
    Hidden feet are explicit reconstructed endpoints, never source measurements.
    """
    data=_red_ram_data()[section]
    keys=data['keyposes']
    if frame<=keys[0]['frame']:return {k:tuple(v) for k,v in keys[0]['points'].items()}
    if frame>=keys[-1]['frame']:return {k:tuple(v) for k,v in keys[-1]['points'].items()}
    a,b=next((a,b) for a,b in zip(keys,keys[1:]) if a['frame']<=frame<b['frame'])
    span=b['frame']-a['frame'];u=(frame-a['frame'])/span
    if span>8:u=ease(u)
    return {k:mixp(a['points'][k],b['points'][k],u) for k in JOINTS}

def _red_world(pixel_pose,section):
    c=_red_ram_data()[section]['camera'];scale=1080/c['width']
    return {k:(c['x']+(v[0]-540)/scale,c['z']+(189-v[1])/scale)
            for k,v in pixel_pose.items()}

def _red_first_pixels(frame):
    # These are distinct source impact episodes; the measured 510..558
    # action is not silently treated as a seamless 0.8-second loop.
    bursts=(330,380,450,538)
    for index,burst in enumerate(bursts):
        begin=burst-28;end=burst+20
        if begin<=frame<=end:return _red_sample('first',frame-burst+538),burst
        if index+1<len(bursts) and end<frame<bursts[index+1]-28:
            a=_red_sample('first',558);b=_red_sample('first',510)
            u=ramp(frame,end,bursts[index+1]-28)
            return blend(a,b,u),burst
    if frame<302:return _red_sample('first',510),330
    # The later source hit raises the arms behind the head. Use the observed
    # overhead silhouette, mirrored toward the first barrier, instead of
    # repeating the low braced-arm ram for every strike.
    if frame<=650:
        source_frame=frame-619+1777
        pixels=_red_sample('second',source_frame)
        pixels={k:(573.69-(v[0]-550)*.90,111.82+(v[1]-120)*.90) for k,v in pixels.items()}
        if frame<582:
            pixels=blend(_red_sample('first',558),pixels,ramp(frame,558,582))
        return pixels,619
    return _red_sample('first',510),619

def _red_afterimages(motion, frame, age, pose, facing):
    """Show the recoil trail where Red has moved away from the held pose."""
    if not 0 <= age < .22:
        return []
    fade = 1 - ramp(age, .10, .22)
    ghosts = []
    for index, (lag, peak) in enumerate(((2, .22), (5, .12))):
        previous = motion((frame - lag) / FPS, False)[0]
        dx = pose['head'][0] - previous['head'][0]
        dz = pose['head'][1] - previous['head'][1]
        opacity = peak * fade * ramp(math.hypot(dx, dz), .065, .26)
        if opacity >= .015:
            ghosts.append(actor(
                f'red_afterimage_{index}', previous, COLORS['obsession'], facing,
                depth=-.54 - index * .025, opacity=opacity, radius=.027,
                afterimage=True, neck_bridge=True,
            ))
    return ghosts


def _red_first_motion(t,with_ghosts=True):
    frame=t*60
    pixels,burst=_red_first_pixels(frame)
    p=_red_world(pixels,'first')
    cam=dict(_red_ram_data()['first']['camera'])
    point=_red_world({'point':(579,150)},'first')['point']
    age=(frame-burst)/60
    outline=0<=age<14/60
    if t>=10.83:
        # Source shifts to a low charge before the wall breaks at ~11.5s.
        start=_red_world(_red_first_pixels(650)[0],'first')
        q=_red_world(_red_sample('first',524),'first')
        q['head']=add(q['head'],(.18,-.13));q['shoulder']=add(q['shoulder'],(.12,-.14))
        q['hand_l']=add(q['hip'],(-.43,.29));q['hand_r']=add(q['hip'],(-.48,.21))
        q['elbow_l']=add(q['shoulder'],(-.35,-.10));q['elbow_r']=add(q['shoulder'],(-.39,-.16))
        p=blend(start,q,ramp(t,10.83,11.18))
        drive=ramp(t,11.18,12.6)
        p=shift(p,drive*(9.0-q['hip'][0]),.12*math.sin(math.pi*drive))
        cam['x']=mix(cam['x'],9.1,ramp(t,11.55,12.6))
        cam['width']=mix(cam['width'],10.8,ramp(t,11.75,12.6))
        outline=t>=685/60
        burst=690;age=(frame-burst)/60
    event={'type':'body_ram','facing':1,'point':point,'contact_frame':burst-4 if burst!=690 else 690,
           'burst_frame':burst,'age_s':age,'active':0<=age<.34,
           'surface':'diagonal_beam_end','strength':1.0}
    ghosts=[]
    if with_ghosts and t < 10.83:
        ghosts = _red_afterimages(_red_first_motion, frame, age, p, 1)
    return p,cam,event,outline,ghosts

def _red_second_pixels(frame):
    # The two observed attacks alternate: overhead windup, then crouched ram.
    # Their measured first impulses are1777and1873 (96frames apart). Later
    # cadence is a reconstruction, explicitly recorded in the reference JSON.
    entries=[]
    for i in range(13):
        section='second' if i%2==0 else 'second_low'
        ref=1777 if i%2==0 else 1873
        burst=1777+96*i
        keys=_red_ram_data()[section]['keyposes']
        begin=burst+keys[0]['frame']-ref;end=burst+keys[-1]['frame']-ref
        entries.append((begin,end,burst,section,ref))
    if frame<=entries[0][0]:return _red_sample('second',1740),1777
    for i,(begin,end,burst,section,ref) in enumerate(entries):
        if begin<=frame<=end:return _red_sample(section,frame-burst+ref),burst
        if i+1<len(entries) and end<frame<entries[i+1][0]:
            next_begin,_,next_burst,next_section,next_ref=entries[i+1]
            a=_red_sample(section,end-burst+ref)
            b=_red_sample(next_section,next_begin-next_burst+next_ref)
            return blend(a,b,ramp(frame,end,next_begin)),burst
    return _red_sample('second_low',1905),entries[-1][2]

def _red_second_motion(t,with_ghosts=True):
    frame=t*60;pixels,burst=_red_second_pixels(frame)
    p=_red_world(pixels,'second')
    c=_red_ram_data()['second']['camera']
    zoom=ramp(t,28.5,28.95)
    cam=camera(mix(49.70,c['x'],zoom),mix(7.5,c['width'],zoom),z=mix(.99,c['z'],zoom))
    if t<29.0:
        ready=standing(50.8,t,facing=-1,stance=.35,lean=.06)
        p=blend(ready,p,ramp(t,28.2,29.0))
    age=(frame-burst)/60
    # Source has a small drawn gap at the rough surface; the event follows
    # the first visible chip impulse rather than inventing a fist collision.
    point=(49.72,1.47)
    event={'type':'body_ram','facing':-1,'point':point,'contact_frame':burst,
           'burst_frame':burst,'age_s':age,'active':0<=age<.34,
           'surface':'second_rubble_edge','strength':1.0 if t<40.8666667 else .72}
    ghosts=[]
    if with_ghosts:
        ghosts = _red_afterimages(_red_second_motion, frame, age, p, -1)
    return p,cam,event,ghosts

def _obsession_r8(t):
    color=COLORS['obsession'];mania=685/60<=t<2452/60;events={};facing=1
    ghosts=[];burst_outline=False;ram_style=False
    if t<2.5:
        x=2.32*t;p=run(x,t,2.32,phase=.04);cam=camera(x+1.075)
    elif t<5.0:
        x=5.8;p=blend(run(x,2.5,2.32,phase=.04),standing(x,t,stance=.36),ramp(t,2.5,3.15))
        p=hands(p,(x+.21,1.30),(x+.35,1.41),-1)
        cam=camera(mix(x+.8,6.55,ramp(t,2.5,4)),mix(10.8,6.8,ramp(t,2.5,4)),z=mix(.82,1.05,ramp(t,3.6,5)))
    elif t<12.6:
        p,cam,event,burst_outline,ghosts=_red_first_motion(t)
        events['ram']=event;ram_style=True
    elif t<24.716666667:
        u=(t-12.6)/(24.716666667-12.6);x=mix(9.0,50.1,u)
        p=run(x,t,3.39,phase=.03,energy=1.25);cam=camera(x+.80,10.8)
    elif t<26.5:
        x=mix(50.1,51.4,ramp(t,24.716666667,25.6))
        p=blend(run(x,t,2,phase=.03),standing(x,t),ramp(t,24.716666667,25.6));cam=camera(50.1,8.4,z=.91)
    elif t<28.2:
        facing=-1;x=mix(51.4,50.8,ramp(t,26.5,27.8))
        p=blend(standing(x,t),run(x,t,1.3,facing=-1),ramp(t,26.5,26.85)*(1-ramp(t,27.6,28.2)))
        cam=camera(49.70,7.5,z=.99)
    else:
        facing=-1;ram_style=True
        p,cam,event,ghosts=_red_second_motion(t);events['ram']=event
        if t>47.7:
            x=p['hip'][0];q=standing(x,t,facing=-1,stance=.36)
            q=hands(q,(x-.11,1.86),(x+.10,1.89),-1)
            p=blend(p,q,ramp(t,47.7,48.25));ghosts=[]
    props={
        'pile_first':prop(8.2,visible=t<13.0,destruction=ramp(t,11.5,12.55)),
        'pile_second':prop(48.93,visible=t>=25.05,destruction=0.,drop=mix(3.,0.,ramp(t,25.05,25.65))),
    }
    hit=events.get('ram',{})
    if hit.get('active'):
        age = hit['age_s']
        # Start the barrier response on the same frame as the outward chips.
        peak = .038 if facing == 1 else .058
        rebound = peak * hit['strength'] * math.exp(-age * 16) * math.cos(age * math.pi * 12)
        key='pile_first' if facing==1 else 'pile_second'
        props[key]['impact_dx']=facing*rebound
        props[key]['impact_turn']=rebound*.13
    if t>=25.0:
        victim=standing(47.65,t,stance=.24)
        victim=hands(victim,(48.22,1.22),(48.29,1.40),-1)
        npcs=[actor('trapped_victim',victim,COLORS['npc'],depth=-.65)]
    else:npcs=_npc_runs(t,cam,1,until=2.5)
    style={'radius':.035,'outline_inner_ratio':.73,'head_inner_ratio':.90,'outline_fill':'070507','neck_bridge':True} if ram_style else {}
    hero=actor('hero',p,color,facing,outline=mania or burst_outline,**style)
    return {'actors':npcs+ghosts+[hero],'camera':cam,'props':props,'events':events,
            'labels':{'title':'MANIA' if mania else 'OBSESSION','rank':'1ST' if t>=1483/60 else '',
                      'saved':None,'color':color,'flash':685<=round(t*60)<687}}

def _discipline(t):
    color=COLORS['discipline'];events={};victim=None
    fulcrum=(37.8,.40);angle=mix(-.45,.20,ramp(t,21.8,22.65))
    angle=mix(angle,-.45,ramp(t,23.75,24.05))
    # Authoritative geometric lever contacts: left grip and right load tip.
    # Measured imported bar has .08m vertical thickness after glTF conversion:
    # fulcrum, and its upper load surface meets the slab underside.
    normal=(-math.sin(angle),math.cos(angle))
    axis=add(fulcrum,(normal[0]*.04,normal[1]*.04))
    grip=(axis[0]-1.48*math.cos(angle),axis[1]-1.48*math.sin(angle))
    tip_center=(axis[0]+.62*math.cos(angle),axis[1]+.62*math.sin(angle))
    # Actual bevel at the long-axis endpoint measures .0346667m above centre.
    tip=add(tip_center,(normal[0]*.0346667,normal[1]*.0346667))
    clearance=max(0.,tip[1]-.13)
    # Rotate the slab about its right underside, with the lever load tip
    # lying exactly on the resulting underside line (no floating load).
    slab_angle=-math.atan2(max(0.,tip[1]-.02),39.98-tip[0]) if t>=21.25 else 0.
    slab_angle*=1-ramp(t,24.05,24.30)
    slab_center=(39.98-.9*math.cos(slab_angle)-.20*math.sin(slab_angle),
                 .02-.9*math.sin(slab_angle)+.20*math.cos(slab_angle))
    props={'slab':prop(*slab_center,angle=slab_angle,visible=t>=17.70,width=1.8,height=.40),
           'fulcrum':prop(*fulcrum,visible=True),
           'lever':prop(axis[0],axis[1],angle,visible=True,length=2.1,pivot_fraction=1.48/2.1,
                        grip=grip,load_tip=tip)}
    if t<17.5:
        x=2*t;p=reference_run(x,t);cam=camera(x+.715)
    elif t<19.8:
        x=mix(35.,36.25,ramp(t,17.5,18.55))
        p=blend(run(x,t,1.0,phase=.06),standing(x,t,stance=.27,lean=.08),ramp(t,17.5,18.55))
        cam=camera(mix(x+.45,37.8,ramp(t,17.5,19.0)),9.2)
    elif t<21.25:
        x=36.35;u=ramp(t,19.8,20.50);v=ramp(t,20.50,21.25)
        p=standing(x,t,stance=.43,lean=-.10+.20*v,hip_z=.90-.74*u+.69*v)
        end_center=(37.8-.04*math.sin(-.45)-.43*math.cos(-.45),.40+.04*math.cos(-.45)-.43*math.sin(-.45))
        center=mixp((36.95,.075),end_center,v)
        a=-.45*v
        grip=(center[0]-1.05*math.cos(a),center[1]-1.05*math.sin(a))
        grip2=add(grip,(.20*math.cos(a),.20*math.sin(a)))
        reach=ramp(t,20.18,20.50)
        p=hands(p,mixp(p['hand_l'],grip,reach),mixp(p['hand_r'],grip2,reach),-1)
        props['lever']=prop(*center,a,True,length=2.1,pivot_fraction=.5,grip=grip)
        cam=camera(37.6,9.2)
    elif t<24.05:
        x=36.45;u=ramp(t,21.8,22.65)*(1-ramp(t,23.75,24.05))
        p=standing(x,t,stance=.42,lean=.12,hip_z=.85-.55*u)
        p=hands(p,grip,add(grip,(.20*math.cos(angle),.20*math.sin(angle))),1)
        cam=camera(37.8,9.2)
        events['lever_contacts']={'fulcrum':fulcrum,'axis':axis,'grip':grip,'load_tip':tip,
                                  'load_tip_center':tip_center,'bar_half_thickness':.04,'load_tip_upper_normal':.0346667,'clearance':clearance}
    elif t<24.30:
        x=36.45;u=ramp(t,24.05,24.30)
        start_center=(37.8-.04*math.sin(-.45)-.43*math.cos(-.45),.40+.04*math.cos(-.45)-.43*math.sin(-.45))
        center=mixp(start_center,(37.0,.075),u);a=mix(-.45,0.,u)
        grip=(center[0]-1.05*math.cos(a),center[1]-1.05*math.sin(a))
        p=standing(x,t,stance=.42,lean=mix(.12,-.23,u),hip_z=mix(.85,.16,u))
        p=hands(p,grip,add(grip,(.20*math.cos(a),.20*math.sin(a))),1)
        props['lever']=prop(*center,a,True,length=2.1,pivot_fraction=.5,grip=grip)
        cam=camera(37.8,9.2)
    elif t<25.5:
        x=mix(36.45,40.3,ramp(t,24.30,25.5))
        p=run(x,t,2.40,phase=.06)
        p=shift(p,dz=.42*math.sin(math.pi*clamp((t-24.30)/1.20)))
        cam=camera(mix(37.8,40.5,ramp(t,24.3,25.5)),9.2)
    elif t<27.75:
        x=40.3;u=ramp(t,25.5,26.5);v=ramp(t,26.5,27.75)
        p=standing(x,t,stance=.35,lean=.24,hip_z=.62+.26*v)
        s=p['shoulder']
        p=hands(p,(x+.28,1.05),(x+.56,1.12),-1)
        support=carry_support(p)
        for key in ('shoulder','elbow_l','hand_l','elbow_r','hand_r'):p[key]=mixp(p[key],support[key],v)
        cam=camera(40.7,8.4)
    elif t<46.2:
        x=40.3+1.64*(min(t,44.866666667)-27.75)
        x+=1.05*ramp(t,44.866666667,46.2)
        p=run(x,t,1.64,phase=.06,load=True)
        if t>44.866666667:p=blend(p,standing(x,t,stance=.28,lean=.07),ramp(t,44.866666667,46.2))
        p=carry_support(p)
        exit_close=ramp(t,44.0,44.866666667)
        cam=camera(x+mix(-.335,.45,exit_close),mix(10.8,9.0,exit_close),z=mix(.82,.90,exit_close))
    else:
        x=40.3+1.64*(44.866666667-27.75)+1.05
        p=standing(x,t,stance=.28,lean=.07)
        p=carry_support(p)
        u=ramp(t,47.3,48.48)
        q={'hip':(x-.13,.35),'shoulder':(x-.03,1.08),'head':(x+.07,1.29),
           'knee_l':(x-.025,.025),'foot_l':(x-.40,.015),'knee_r':(x+.30,.35),'foot_r':(x+.055,.015),
           'elbow_l':(x-.23,.78),'hand_l':(x+.02,.64),'elbow_r':(x-.20,.78),'hand_r':(x+.10,.62)}
        p=blend(p,q,u);cam=camera(x+.496944444,8.7,z=.894166667)
    if t>=17.70:
        vx=40.05+.72*ramp(t,22.55,23.70)
        victim=prone_victim(vx,t)
        if 25.5<=t<27.75:
            vv=standing(40.65,t,hip_z=.78)
            victim=blend(victim,vv,ramp(t,25.5,26.50))
            victim=blend(victim,carry_pose(p,t),ramp(t,26.50,27.75))
        elif 27.75<=t<47.3:victim=carry_pose(p,t)
        elif t>=47.3:
            final={'head':(x-.02,.975),'shoulder':(x-.03,.84),'hip':(x+.14,.16),
                   'elbow_l':(x-.08,.44),'hand_l':(x+.06,.17),
                   'elbow_r':(x+.05,.47),'hand_r':(x+.15,.18),
                   'knee_l':(x+.56,.24),'foot_l':(x+.98,.02),
                   'knee_r':(x+.66,.25),'foot_r':(x+1.03,.015)}
            victim=blend(carry_pose(p,t),final,ramp(t,47.3,48.48))
    if t<19.8:props['lever']=prop(36.95,.075,0,True,length=2.1,pivot_fraction=.5)
    elif t>=24.30:props['lever']=prop(37.0,.075,0,True,length=2.1,pivot_fraction=.5)
    npcs=_npc_runs(t,cam,2,until=17.5)
    if victim is not None:npcs.append(actor('victim',victim,COLORS['npc'],depth=-.66,injured=True,pinned_leg=('both' if t<23.70 else None)))
    npcs.append(actor('hero',p,color))
    return {'actors':npcs,'camera':cam,'props':props,'events':events,
            'labels':{'title':'DISCIPLINE','rank':'3RD' if t>=2692/60 else '',
                      'saved':1 if t>=2692/60 else None,'color':color}}

def _motivation(t):
    color=COLORS['motivation'];purpose=t>=33.9;events={};victim=None
    lift=ramp(t,33.2,35.0)*(1-ramp(t,35.8,36.7))
    slab_angle=-lift*.35
    slab_x=14.4-.9*math.cos(slab_angle)-.20*math.sin(slab_angle)
    slab_z=.02-.9*math.sin(slab_angle)+.20*math.cos(slab_angle)
    props={'slab':prop(slab_x,mix(3.0,slab_z,ramp(t,14.8,15.2)),slab_angle,visible=t>=14.8,width=1.8,height=.40),
           'beam':prop(13.475,mix(3.6,2.05,ramp(t,38.6,39.18))+2.075*math.tan(.16),.16,visible=t>=38.6,width=6.5,height=.35)}
    if t<3.2:
        x=2.1*t;p=run(x,t,2.1,phase=.27,energy=1.1);cam=camera(x+1.025)
    elif t<9.8:
        # Integrated deceleration: same cadence envelope as forward velocity.
        u=clamp((t-3.2)/6.6);x=6.72+1.82*(1-(1-u)**7.615384615)
        speed=1.82*7.615384615/6.6*(1-u)**6.615384615
        dt=t-3.2;cycle=3.2*2.30625+.27+2.25*(1.025*dt-.09375*dt*dt/6.6)
        p=run(x,t,speed,phase=.27,energy=1.1-.75*u,cycle=cycle)
        q=standing(x,t,stance=.22,lean=.30,hip_z=.83)
        p=blend(p,q,ramp(t,7.1,9.3))
        p=blend(p,motivation_rest(t),ramp(t,9.2,9.8))
        color=hex_mix(color,'8A8074',ramp(t,5.4,9.8))
        close=ramp(t,7.5,9.8)
        cam=camera(mix(x+.8,10.6378,close),mix(10.8,8.2,close),mix(.82,1.025,close))
    elif t<16.6:
        x=8.30;p=motivation_rest(t)
        if t>=14.8:
            p['head']=add(p['head'],(.008*ramp(t,15.0,15.5),0))
        color=hex_mix('8A8074',color,ramp(t,15.65,16.25));cam=camera(10.6378,8.2,1.025)
    elif t<18.6:
        x=mix(8.30,12.12,ramp(t,16.9,18.6))
        p=blend(motivation_rest(t),standing(8.30,t),ramp(t,16.6,17.1))
        p=blend(p,run(x,t,2.25,phase=.27,energy=.6),ramp(t,17.1,17.3)*(1-ramp(t,18.1,18.6)))
        if t>18.1:p=blend(p,standing(x,t,stance=.42,lean=.25,hip_z=.67),ramp(t,18.1,18.6))
        cam=camera(mix(10.6378,13.1,ramp(t,16.6,18.6)),mix(8.2,8.7,ramp(t,16.6,18.6)),mix(1.025,.88,ramp(t,16.6,18.6)))
    elif t<36.7:
        x=12.12
        # Slowly changing attempts: reach/brace, strain, exhaustion, renewed effort.
        efforts=[(18.6,19.8,21.3),(21.6,22.6,24.0),(24.5,25.5,27.2),
                 (27.5,28.4,29.5),(30.1,31.2,32.6)]
        push=max((ramp(t,a,b)*(1-ramp(t,b,c)) for a,b,c in efforts),default=0.)
        fatigue=ramp(t,20,32)
        effort=.012*math.sin(t*7.7)+.17*push
        hip_z=.30-.07*fatigue+effort+.50*lift
        p=standing(x,t,stance=.52,lean=.40-.20*push-.14*lift,hip_z=hip_z)
        # The left slab edge is an explicit common target for both hands.
        edge=(slab_x-.90*math.cos(slab_angle),slab_z-.90*math.sin(slab_angle))
        edge2=add(edge,(.15*math.cos(slab_angle),.15*math.sin(slab_angle)))
        p=hands(p,edge,edge2,1)
        cam=camera(13.2,mix(8.7,7.5,ramp(t,33.2,33.9)),z=.88)
        events['lift_contacts']={'grip_left':edge,'grip_right':edge2,'clearance':-1.8*math.sin(slab_angle)}
    elif t<38.6:
        # The rescuer steps BACK to the left; the placed slab stays on the
        # right of the later beam pose, as in the observed final frame.
        x=mix(12.12,11.0,ramp(t,36.7,38.05))
        p=run(x,t,.9,facing=-1,phase=.27,energy=.6)
        gesture=standing(x,t,stance=.26)
        gesture=hands(gesture,(x+.23,1.21),(x+.72,1.35),-1)
        p=blend(p,gesture,ramp(t,37.55,38.25))
        close=ramp(t,36.7,38.6)
        cam=camera(mix(13.2,11.093,close),mix(7.5,7.56,close),z=mix(.88,1.19,close))
    else:
        x=11.0;u=ramp(t,38.6,39.3)
        q={'hip':(x+.02,.51),'shoulder':(x-.03,1.26),'head':(x-.04,1.56),
           'knee_l':(x-.37,.43),'foot_l':(x-.45,.015),
           'knee_r':(x+.15,.11),'foot_r':(x+.58,.05),
           'elbow_l':(x-.36,1.40),'hand_l':(x-.42,1.74),
           'elbow_r':(x+.23,1.49),'hand_r':(x+.205,1.84)}
        # Two beam anchors expressed in the same XZ transform as scene beam.
        beam=props['beam'];underside=.175/math.cos(beam['angle'])
        left=(10.58,beam['z']-underside+(10.58-beam['x'])*math.tan(beam['angle']))
        right=(11.205,beam['z']-underside+(11.205-beam['x'])*math.tan(beam['angle']))
        q=hands(q,left,right,1)
        q['elbow_r']=ik(q['shoulder'],right,.35,.35,-1)
        p=blend(standing(x,t,stance=.40),q,u)
        if t>=39.12:
            p=hands(p,left,right,1);p['elbow_r']=ik(p['shoulder'],right,.35,.35,-1)
        if t>=39.3:p=q
        cam=camera(11.093,7.56,z=1.19)
        events['beam_contacts']={'left':left,'right':right,'kneeling':True}
    if purpose:color=COLORS['purpose']
    actors=_npc_runs(t,cam,3,until=14.8)
    if 14.8<=t<38.8:
        vx=11.85-.82*ramp(t,34.5,35.75)
        victim=mirror(prone_victim(vx,t),vx)
        victim['hip']=(vx,.18)
        victim['shoulder']=(vx-.52,.20)
        victim['head']=(vx-.76,.26+.004*math.sin(t*2.5))
        if t>=36.25:
            vstand=standing(11.40,t,hip_z=.80)
            victim=blend(victim,vstand,ramp(t,36.25,37.1))
            if t>37.1:victim=purpose_npc_pass(run(11.40+2.72*(t-37.1),t,2.72,phase=.31,energy=.6),t)
        actors.append(actor('victim',victim,COLORS['npc'],depth=-.65,injured=True,pinned_leg=('both' if t<35.75 else None)))
    crossing_times=(39.38,41.38,42.38,44.38,44.88,48.13)
    if t>=37.4:
        for i,ct in enumerate(crossing_times):
            if i==0 and t<38.8:continue
            speed=2.72 if i==0 else 2.25+.08*(i%3)
            xx=17.6+(t-ct)*speed
            if abs(xx-cam['x'])<cam['width']*.65:
                actors.append(actor(f'escape_{i+1}',purpose_npc_pass(run(xx,t,speed,phase=.17*i),t),COLORS['npc'],depth=-.65+i*.005,injured=(i==0)))
        # The source final frame still shows approaching gray people while
        # six have already crossed. These two inferred approach trajectories
        # are visible, but neither increments the six completed crossings.
        for i,ct,speed in [(7,50.36,2.33),(8,51.65,2.25)]:
            xx=17.6+(t-ct)*speed
            if abs(xx-cam['x'])<cam['width']*.65:
                actors.append(actor(f'pending_{i}',purpose_npc_pass(run(xx,t,speed,phase=.17*i),t),
                                    COLORS['npc'],depth=-.61+i*.002,rescue_state='approaching'))
    actors.append(actor('hero',p,color,glow=purpose,glow_color=COLORS['motivation']))
    count=sum(t>=ct for ct in crossing_times) if purpose else None
    return {'actors':actors,'camera':cam,'props':props,'events':events,
            'labels':{'title':'PURPOSE' if purpose else 'MOTIVATION','rank':'','saved':count if count else None,
                      'color':COLORS['motivation'],'flash':2034<=round(t*60)<=2092,
                      'flash_alpha':1. if 2034<=round(t*60)<=2092 else 1-ramp(t,2093/60,2114/60) if 2093<=round(t*60)<=2114 else 0.}}

def _obsession(t):
    import sys
    import red_r9
    return red_r9.evaluate(t, _obsession_r8, sys.modules[__name__])

_EVALUATORS={'madness':_madness,'obsession':_obsession,'discipline':_discipline,'motivation':_motivation}
_TRANSITIONS={
 'madness':((15.25,.18),(16.25,.15),(21.75,.22),(40.75,.24)),
 'obsession':(),
 'discipline':((17.5,.22),(19.8,.20),(21.25,.12),(24.30,.28),(25.5,.23),(27.75,.28),(44.,.35),(46.2,.20)),
 'motivation':((3.2,.15),(16.6,.12),(18.6,.30),(36.7,.45),(38.6,.22)),
}
# Source-measured first authored key poses, pixels in the original1080x1920.
# R denotes the bright/near limb; L denotes the darker/far limb.
_OPENING={
 'madness':{'head':(460,369),'shoulder':(448,391),'hip':(423,454),
  'elbow_r':(416,394),'hand_r':(427,424),'elbow_l':(456,429),'hand_l':(475,402),
  'knee_r':(444,493),'foot_r':(410,519),'knee_l':(465,462),'foot_l':(426,483)},
 'obsession':{'head':(459,748),'shoulder':(442,767),'hip':(406,826),
  'elbow_r':(466,789),'hand_r':(488,767),'elbow_l':(410,786),'hand_l':(401,815),
  'knee_r':(404,868),'foot_r':(361,873),'knee_l':(439,851),'foot_l':(444,897)},
 'discipline':{'head':(494,1110),'shoulder':(488,1132),'hip':(465,1199),
  'elbow_r':(493,1168),'hand_r':(520,1150),'elbow_l':(456,1151),'hand_l':(463,1184),
  'knee_r':(450,1241),'foot_r':(412,1259),'knee_l':(488,1231),'foot_l':(488,1277)},
 'motivation':{'head':(464,1487),'shoulder':(459,1511),'hip':(436,1577),
  'elbow_r':(424,1512),'hand_r':(428,1543),'elbow_l':(474,1545),'hand_l':(491,1518),
  'knee_r':(476,1591),'foot_r':(491,1632),'knee_l':(421,1617),'foot_l':(378,1622)},
}

def _smooth_transition(lane,t,result):
    # Short authored transition windows remove instantaneous pose/camera jumps.
    # State labels remain frame-exact; props retain authoritative contact tracks.
    for start,duration in _TRANSITIONS[lane]:
        if start<=t<start+duration:
            before=_EVALUATORS[lane](start-1/FPS)
            weight=ramp(t,start,start+duration)
            old={a['id']:a for a in before['actors']}
            for a in result['actors']:
                if a['id'] in old:
                    a['points']=blend(old[a['id']]['points'],a['points'],weight)
            result['camera']={k:mix(before['camera'][k],result['camera'][k],weight) for k in ('x','z','width')}
            break
    if t<.28 and lane!='discipline':
        opening=_EVALUATORS[lane](0)
        cam=opening['camera'];top=250+378*LANES.index(lane)
        base={k:(cam['x']+(v[0]-540)/100,.82+(189-(v[1]-top))/100) for k,v in _OPENING[lane].items()}
        zero_hero=next(a for a in opening['actors'] if a['id']=='hero')
        hero=next(a for a in result['actors'] if a['id']=='hero')
        dx=hero['points']['hip'][0]-zero_hero['points']['hip'][0]
        initial=shift(base,dx)
        hero['points']=blend(initial,hero['points'],ramp(t,0,.28))
        # Preserve an initially planted foot while the body transfers weight.
        for side in ('l','r'):
            key='foot_'+side
            if base[key][1]<.055 and t<.12:
                hero['points'][key]=mixp(base[key],hero['points'][key],ramp(t,.07,.12))
    return result

def _discipline_corridor_shift(result,t):
    """Keep the whole action station together after the measured faster run."""
    dx=(REFERENCE_RUN_SPEED-2.)*min(t,17.5)
    for a in result['actors']:a['points']=shift(a['points'],dx)
    result['camera']['x']+=dx
    for state in result['props'].values():
        state['x']+=dx
        for key in ('grip','load_tip'):
            if key in state:state[key]=add(state[key],(dx,0.))
    for event in result['events'].values():
        if isinstance(event,dict):
            for key in ('fulcrum','axis','grip','load_tip','load_tip_center','point'):
                if key in event:event[key]=add(event[key],(dx,0.))
    result['corridor_offset_x']=dx
    return result

def pose_at(lane_id,t):
    """Evaluate the complete lane at seconds t, inclusive first / exclusive end.
    Only output JSON-compatible values; no persistent simulation/scene state."""
    if isinstance(lane_id,int):lane=LANES[lane_id]
    else:
        lane=str(lane_id).lower()
        lane={'mania':'obsession','purpose':'motivation'}.get(lane,lane)
    if lane not in LANES:raise ValueError(f'Unknown lane {lane_id!r}')
    t=clamp(float(t),0.,DURATION-1/FPS)
    result=_smooth_transition(lane,t,_EVALUATORS[lane](t))
    if lane=='discipline':result=_discipline_corridor_shift(result,t)
    exit_x=ANCHORS[lane]['exit']+(DISCIPLINE_APPROACH_OFFSET if lane=='discipline' else 0.)
    result.update(lane=lane,t=t,frame=round(t*FPS),exit_x=exit_x)
    return result

if __name__=='__main__':
    import json,sys
    print(json.dumps(pose_at(sys.argv[1] if len(sys.argv)>1 else 'discipline',float(sys.argv[2]) if len(sys.argv)>2 else 23.),indent=2))
