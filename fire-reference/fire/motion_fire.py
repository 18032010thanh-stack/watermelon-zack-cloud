"""Independent, deterministic 2.5D performance for FIRE REFERENCE.

All points are (world X, world Z), metres, with floor Z=0. No bpy import.
This is a procedural joint rig with analytic two-link IK, not a claim to
possess the reference author's animation files. Evaluation is stateless.
"""
import math

FPS = 60
DURATION = 48.5
LANES = ('madness', 'obsession', 'discipline', 'motivation')
COLORS = {'madness':'BCEE09', 'obsession':'FD3F49', 'discipline':'3481FA',
          'motivation':'FDC325', 'npc':'A59DA2', 'purpose':'FFF8E4'}
JOINTS = ('hip','shoulder','head','elbow_l','hand_l','elbow_r','hand_r',
          'knee_l','foot_l','knee_r','foot_r')
ANCHORS = {
 'madness': {'slab':(30.95,.20), 'exit':55.8},
 'obsession': {'pile_first':(7.2,0), 'pile_second':(49.4,0), 'exit':49.3},
 'discipline': {'slab':(39.08,.22), 'fulcrum':(37.8,.40), 'exit':68.3},
 'motivation': {'seat':(10.6,.52), 'slab':(13.5,.22), 'beam':(15.6,2.05), 'exit':17.6},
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

def run(x,t,speed=2.0,facing=1,phase=0.,load=False,energy=1.,cycle=None):
    cadence=2.25 if not load else 1.95
    cadence*=.75+.25*energy
    period=1./cadence
    cyc=(t*cadence+phase if cycle is None else cycle)%1.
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
    return {'hip':(s[0]+.37,s[1]+.02),
            'shoulder':(s[0]-.30,s[1]-.19),
            'head':(s[0]-.57,s[1]-.63+sway),
            'elbow_l':(s[0]-.61,s[1]-.89+sway),'hand_l':(s[0]-.57,s[1]-1.06+sway),
            'elbow_r':(s[0]-.44,s[1]-.83+sway),'hand_r':(s[0]-.40,s[1]-.99+sway),
            'knee_l':(s[0]+.57,s[1]-.24),'foot_l':(s[0]+.57+sway,s[1]-.63),
            'knee_r':(s[0]+.47,s[1]-.31),'foot_r':(s[0]+.49+sway,s[1]-.70)}

def camera(x,width=10.8,z=.82): return {'x':x,'z':z,'width':width}
def prop(x,z=0.,angle=0.,visible=True,**extra):
    d={'x':x,'z':z,'angle':angle,'visible':visible};d.update(extra);return d

def _npc_runs(t,cam,lane,until=15.):
    if t>until:return []
    # Independent IDs/phase/speeds; no randomized process seed or reset at shard.
    actors=[]
    for i,(offset,speed) in enumerate([(-4.42,2.05),(-3.08,2.28),(-1.96,2.16),(2.77,2.02),(4.33,2.19)]):
        x=offset+speed*t
        if abs(x-cam['x'])<cam['width']*.65:
            actors.append(actor(f'npc_{lane}_{i}',run(x,t,speed,phase=.17*i+.11*lane),COLORS['npc'],depth=-.65+i*.004))
    return actors

def _madness(t):
    color=COLORS['madness']; props={};events={};injured=t>=21.3
    if t<15.25:
        x=2.05*t;p=run(x,t,2.05,phase=.27)
        jump=.50*math.sin(math.pi*clamp((t-5.60)/.86)) if 5.6<t<6.46 else 0
        p=shift(p,dz=jump)
        cam=camera(x+1.065)
    elif t<16.25:
        x=31.2625;u=ramp(t,15.25,16.10)
        p=blend(run(x,15.25,2.05,phase=.27),crawl(32.05,t),u)
        # Right foot remains pinned throughout the fall.
        p['foot_r']=(31.51533333333333,.035)
        cam=camera(mix(x+.8,32.4,ramp(t,15.25,16.10)),mix(10.8,7.2,ramp(t,15.25,16.10)))
    elif t<21.75:
        x=32.05+.22*math.sin((t-16.25)*2.8)
        pull=ramp(t,20.75,21.32)
        p=crawl(x+.45*pull,t)
        free_foot=p['foot_r']
        p['foot_r']=mixp((31.51533333333333,.035),free_foot,ramp(t,21.30,21.55))
        p['knee_r']=ik(p['hip'],p['foot_r'],.44,.44,1)
        cam=camera(32.5,7.2)
        events['injury_jerk']=20.95<t<21.50
    elif t<40.75:
        x=32.50+(56.50-32.50)*clamp((t-21.75)/19.)
        p=crawl(x,t);cam=camera(x+.80,mix(7.2,10.0,ramp(t,21.75,23.0)))
    else:
        x=56.50
        p=blend(crawl(x,t),seated(x+.40,t,ground=True),ramp(t,40.75,41.8))
        cam=camera(x+.65,9.0,z=.93)
    props['slab']=prop(30.95,mix(3.4,.20,ramp(t,15.25,15.63)),angle=-.06,visible=t>=15.25)
    hero=actor('hero',p,color,injured=injured,pinned_leg=('r' if 15.25<=t<21.3 else None))
    rank='2ND' if t>=2413/60 else ''
    return {'actors':_npc_runs(t,cam,0)+[hero],'camera':cam,'props':props,'events':events,
            'labels':{'title':'MADNESS','rank':rank,'saved':None,'color':color}}

def _obsession(t):
    color=COLORS['obsession'];mania=685/60<=t<2452/60;events={};facing=1
    if t<2.5:
        x=2.32*t;p=run(x,t,2.32,phase=.04);cam=camera(x+1.075)
    elif t<5.0:
        x=5.8;p=blend(run(x,2.5,2.32,phase=.04),standing(x,t,stance=.36),ramp(t,2.5,3.15))
        p=hands(p,(x+.21,1.30),(x+.35,1.41),-1)
        cam=camera(mix(x+.8,6.55,ramp(t,2.5,4)),mix(10.8,7.4,ramp(t,2.5,4)))
    elif t<12.6:
        x=5.8;p,hit=punch(x,t,start=5.,power=1.2 if mania else .75,target=(6.62,1.28))
        events['punch']=hit;cam=camera(6.55,7.4)
    elif t<24.716666667:
        u=(t-12.6)/(24.716666667-12.6);x=mix(7.0,50.1,u)
        p=run(x,t,3.56,phase=.03,energy=1.25);cam=camera(x+.80,10.8)
    elif t<26.5:
        x=mix(50.1,51.4,ramp(t,24.716666667,25.6))
        p=blend(run(x,t,2,phase=.03),standing(x,t),ramp(t,24.716666667,25.6));cam=camera(50.1,8.4,z=.91)
    elif t<28.2:
        facing=-1;x=mix(51.4,50.8,ramp(t,26.5,27.8))
        p=blend(standing(x,t),run(x,t,1.3,facing=-1),ramp(t,26.5,26.85)*(1-ramp(t,27.6,28.2)))
        cam=camera(49.70,7.5,z=.99)
    else:
        facing=-1;x=50.8
        p,hit=punch(x,t,start=28.2,facing=-1,power=1 if mania else .56,target=(50.02,1.27))
        events['punch']=hit;cam=camera(49.70,7.5,z=.99)
        if t>47.7:
            q=standing(x,t,facing=-1,stance=.36)
            q=hands(q,(x-.11,1.86),(x+.10,1.89),-1)
            p=blend(p,q,ramp(t,47.7,48.25))
    props={
        'pile_first':prop(7.2,visible=t<13.0,destruction=ramp(t,11.84,12.95)),
        'pile_second':prop(49.4,visible=t>=25.05,destruction=0.,drop=mix(3.,0.,ramp(t,25.05,25.65))),
    }
    if t>=25.0:
        victim=standing(48.0,t,stance=.24)
        victim=hands(victim,(48.57,1.22),(48.64,1.40),-1)
        npcs=[actor('trapped_victim',victim,COLORS['npc'],depth=-.65)]
    else:npcs=_npc_runs(t,cam,1,until=2.5)
    hero=actor('hero',p,color,facing,outline=mania)
    return {'actors':npcs+[hero],'camera':cam,'props':props,'events':events,
            'labels':{'title':'MANIA' if mania else 'OBSESSION','rank':'1ST' if t>=1483/60 else '',
                      'saved':None,'color':color,'flash':685<=round(t*60)<687}}

def _discipline(t):
    color=COLORS['discipline'];events={};victim=None
    fulcrum=(37.8,.40);angle=mix(-.45,.20,ramp(t,21.8,22.65))
    angle=mix(angle,-.45,ramp(t,23.75,24.05))
    # Authoritative geometric lever contacts: left grip and right load tip.
    # Imported bar has .13m thickness: its lower surface rests on the fixed
    # fulcrum, and its upper load surface meets the slab underside.
    normal=(-math.sin(angle),math.cos(angle))
    axis=add(fulcrum,(normal[0]*.065,normal[1]*.065))
    grip=(axis[0]-1.48*math.cos(angle),axis[1]-1.48*math.sin(angle))
    tip_center=(axis[0]+.62*math.cos(angle),axis[1]+.62*math.sin(angle))
    tip=add(tip_center,(normal[0]*.065,normal[1]*.065))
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
        x=2*t;p=run(x,t,2,phase=.06);cam=camera(x+.715)
    elif t<19.8:
        x=mix(35.,36.25,ramp(t,17.5,18.55))
        p=blend(run(x,t,1.0,phase=.06),standing(x,t,stance=.27,lean=.08),ramp(t,17.5,18.55))
        cam=camera(mix(x+.45,37.8,ramp(t,17.5,19.0)),9.2)
    elif t<21.25:
        x=36.35;u=ramp(t,19.8,20.50);v=ramp(t,20.50,21.25)
        p=standing(x,t,stance=.43,lean=-.10+.20*v,hip_z=.90-.74*u+.69*v)
        end_center=(37.8-.065*math.sin(-.45)-.43*math.cos(-.45),.40+.065*math.cos(-.45)-.43*math.sin(-.45))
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
                                  'load_tip_center':tip_center,'bar_half_thickness':.065,'clearance':clearance}
    elif t<24.30:
        x=36.45;u=ramp(t,24.05,24.30)
        start_center=(37.8-.065*math.sin(-.45)-.43*math.cos(-.45),.40+.065*math.cos(-.45)-.43*math.sin(-.45))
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
        p=hands(p,mixp((x+.28,1.05),(s[0]-.35,s[1]+.15),v),
                mixp((x+.56,1.12),(s[0]+.48,s[1]-.18),v),-1)
        cam=camera(40.7,8.4)
    elif t<46.2:
        x=40.3+1.64*(min(t,44.866666667)-27.75)
        x+=1.05*ramp(t,44.866666667,46.2)
        p=run(x,t,1.64,phase=.06,load=True)
        if t>44.866666667:p=blend(p,standing(x,t,stance=.28,lean=.07),ramp(t,44.866666667,46.2))
        s=p['shoulder'];p=hands(p,(s[0]-.35,s[1]+.15),(s[0]+.48,s[1]-.18),-1)
        cam=camera(x+.45,9.7 if t<44 else 9.0,z=.90)
    else:
        x=40.3+1.64*(44.866666667-27.75)+1.05
        p=standing(x,t,stance=.28,lean=.07)
        s=p['shoulder'];p=hands(p,(s[0]-.35,s[1]+.15),(s[0]+.48,s[1]-.18),-1)
        u=ramp(t,47.3,48.48)
        q={'hip':(x,.40),'shoulder':(x+.04,.98),'head':(x+.07,1.22),
           'knee_l':(x-.02,.06),'foot_l':(x-.49,.035),'knee_r':(x+.44,.42),'foot_r':(x+.14,.04),
           'elbow_l':(x-.18,.74),'hand_l':(x+.22,.63),'elbow_r':(x+.25,.73),'hand_r':(x+.48,.59)}
        p=blend(p,q,u);cam=camera(x+.70,8.7,z=.96)
    if t>=17.70:
        vx=40.05+.72*ramp(t,22.55,23.70)
        victim=prone_victim(vx,t)
        if 25.5<=t<27.75:
            vv=standing(40.65,t,hip_z=.78)
            victim=blend(victim,vv,ramp(t,25.5,26.50))
            victim=blend(victim,carry_pose(p,t),ramp(t,26.50,27.75))
        elif 27.75<=t<47.3:victim=carry_pose(p,t)
        elif t>=47.3:
            final=seated(x+.43,t,ground=True)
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
           'beam':prop(15.6,mix(3.6,2.05,ramp(t,38.6,39.18)),.16,visible=t>=38.6)}
    if t<3.2:
        x=2.1*t;p=run(x,t,2.1,phase=.27,energy=1.1);cam=camera(x+1.025)
    elif t<9.8:
        # Integrated deceleration: same cadence envelope as forward velocity.
        u=clamp((t-3.2)/6.6);x=6.72+4.12*(1-(1-u)**3.36)
        speed=4.12*3.36/6.6*(1-u)**2.36
        dt=t-3.2;cycle=3.2*2.30625+.27+2.25*(1.025*dt-.09375*dt*dt/6.6)
        p=run(x,t,speed,phase=.27,energy=1.1-.75*u,cycle=cycle)
        q=standing(x,t,stance=.22,lean=.30,hip_z=.83)
        p=blend(p,q,ramp(t,7.1,9.3))
        p=blend(p,seated(10.6,t),ramp(t,9.2,9.8))
        color=hex_mix(color,COLORS['npc'],ramp(t,5.4,9.8))
        cam=camera(mix(x+.8,11.7,ramp(t,7.5,9.8)),10.8)
    elif t<16.2:
        x=10.6;p=seated(x,t)
        if t>=14.8:
            p['head']=add(p['head'],(.05*ramp(t,14.8,15.5),.025))
        color=hex_mix(COLORS['npc'],color,ramp(t,15.1,16.2));cam=camera(11.7,10.8)
    elif t<18.6:
        x=mix(10.6,12.12,ramp(t,16.6,18.6))
        p=blend(seated(10.6,t),standing(10.6,t),ramp(t,16.2,16.85))
        p=blend(p,run(x,t,.95,phase=.27,energy=.6),ramp(t,16.85,17.15)*(1-ramp(t,18.1,18.6)))
        if t>18.1:p=blend(p,standing(x,t,stance=.42,lean=.25,hip_z=.67),ramp(t,18.1,18.6))
        cam=camera(mix(11.7,13.1,ramp(t,16.2,18.6)),mix(10.8,8.7,ramp(t,16.2,18.6)))
    elif t<36.7:
        x=12.12
        # Slowly changing attempts: reach/brace, strain, exhaustion, renewed effort.
        effort=.025*math.sin(t*3.1)+.010*math.sin(t*7.7)
        fatigue=ramp(t,20,32)
        hip_z=.33-.06*fatigue+effort+.50*lift
        p=standing(x,t,stance=.52,lean=.36-.14*lift,hip_z=hip_z)
        # The left slab edge is an explicit common target for both hands.
        edge=(slab_x-.90*math.cos(slab_angle),slab_z-.90*math.sin(slab_angle))
        edge2=add(edge,(.15*math.cos(slab_angle),.15*math.sin(slab_angle)))
        p=hands(p,edge,edge2,1)
        cam=camera(13.2,mix(8.7,7.5,ramp(t,33.2,33.9)),z=.88)
        events['lift_contacts']={'grip_left':edge,'grip_right':edge2,'clearance':-1.8*math.sin(slab_angle)}
    elif t<38.6:
        x=mix(12.12,15.2,ramp(t,36.7,38.6));p=run(x,t,1.35,phase=.27,energy=.7)
        p=hands(p,(x+.23,1.21),(x+.72,1.35),-1)
        cam=camera(mix(13.2,15.7,ramp(t,36.7,38.6)),9.2,z=.92)
    else:
        x=15.2;u=ramp(t,38.6,39.3)
        q={'hip':(x+.08,.64),'shoulder':(x-.03,1.26),'head':(x-.04,1.51),
           'knee_l':(x-.48,.45),'foot_l':(x-.58,.045),
           'knee_r':(x+.16,.06),'foot_r':(x+.75,.04),
           'elbow_l':(x-.43,1.42),'hand_l':(x-.54,1.79),
           'elbow_r':(x+.29,1.54),'hand_r':(x+.27,1.92)}
        # Two beam anchors expressed in the same XZ transform as scene beam.
        beam=props['beam'];underside=.175/math.cos(beam['angle'])
        left=(14.66,beam['z']-underside+(14.66-beam['x'])*math.tan(beam['angle']))
        right=(15.47,beam['z']-underside+(15.47-beam['x'])*math.tan(beam['angle']))
        q=hands(q,left,right,1)
        p=blend(standing(x,t,stance=.40),q,u)
        if t>=39.12:p=hands(p,left,right,1)
        if t>=39.3:p=q
        cam=camera(15.7,9.2,z=.94)
        events['beam_contacts']={'left':left,'right':right,'kneeling':True}
    if purpose:color=COLORS['purpose']
    actors=_npc_runs(t,cam,3,until=14.8)
    if 14.8<=t<38.8:
        vx=11.85-.82*ramp(t,34.5,35.75)
        victim=mirror(prone_victim(vx,t),vx)
        if t>=36.25:
            vstand=standing(11.40,t,hip_z=.80)
            victim=blend(victim,vstand,ramp(t,36.25,37.1))
            if t>37.1:victim=run(11.40+2.72*(t-37.1),t,2.72,phase=.31,energy=.6)
        actors.append(actor('victim',victim,COLORS['npc'],depth=-.65,injured=True,pinned_leg=('both' if t<35.75 else None)))
    crossing_times=(39.38,41.38,42.38,44.38,44.88,48.13)
    if t>=37.4:
        for i,ct in enumerate(crossing_times):
            if i==0 and t<38.8:continue
            speed=2.72 if i==0 else 2.25+.08*(i%3)
            xx=17.6+(t-ct)*speed
            if abs(xx-cam['x'])<cam['width']*.65:
                actors.append(actor(f'escape_{i+1}',run(xx,t,speed,phase=.17*i),COLORS['npc'],depth=-.65+i*.005,injured=(i==0)))
    actors.append(actor('hero',p,color,glow=purpose,glow_color=COLORS['motivation']))
    count=sum(t>=ct for ct in crossing_times) if purpose else None
    return {'actors':actors,'camera':cam,'props':props,'events':events,
            'labels':{'title':'PURPOSE' if purpose else 'MOTIVATION','rank':'','saved':count if count else None,
                      'color':COLORS['motivation'],'flash':2034<=round(t*60)<=2092,
                      'flash_alpha':1. if 2034<=round(t*60)<=2092 else 1-ramp(t,2093/60,2114/60) if 2093<=round(t*60)<=2114 else 0.}}

_EVALUATORS={'madness':_madness,'obsession':_obsession,'discipline':_discipline,'motivation':_motivation}
_TRANSITIONS={
 'madness':((15.25,.18),(16.25,.15),(21.75,.22),(40.75,.24)),
 'obsession':((2.5,.28),(5.,.20),(12.6,.22),(1483/60,.35),(26.5,.24),(28.2,.23),(2452/60,.22)),
 'discipline':((17.5,.22),(19.8,.20),(21.25,.12),(24.30,.28),(25.5,.23),(27.75,.28),(44.,.35),(46.2,.20)),
 'motivation':((3.2,.15),(16.2,.12),(18.6,.30),(36.7,.45),(38.6,.22)),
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
    if t<.28:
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
    result.update(lane=lane,t=t,frame=round(t*FPS),exit_x=ANCHORS[lane]['exit'])
    return result

if __name__=='__main__':
    import json,sys
    print(json.dumps(pose_at(sys.argv[1] if len(sys.argv)>1 else 'discipline',float(sys.argv[2]) if len(sys.argv)>2 else 23.),indent=2))
