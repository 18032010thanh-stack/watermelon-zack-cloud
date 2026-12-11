"""R9 continuous source-guided Red choreography.
664/970 retained head observations from the private reference at 20 Hz.
Other joints use measured visible R7 keys and authored transitions.
No source pixels are used in rendering.
"""
import math,base64,zlib,json
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def observations():
    raw=zlib.decompress(base64.b64decode((Path(__file__).resolve().parents[1]/'reference'/'RED_HEAD_TRACK_20FPS.b64').read_text().strip()))
    assert len(raw)==2910
    return [None if raw[i]==255 else (raw[i]*4.,raw[i+1]*2.,float(raw[i+2])) for i in range(0,len(raw),3)]

def observed(f):
    track=observations()
    j=max(0,min(969,int(f//3)))
    l=next((i for i in range(j,max(-1,j-4),-1) if track[i] is not None),None)
    r=next((i for i in range(min(j+1,970),min(970,j+5)) if track[i] is not None),None)
    if l is not None and r is not None and r-l<=4:
        u=(f-l*3)/((r-l)*3)
        return tuple(a+(b-a)*u for a,b in zip(track[l],track[r])),1.
    nearby=[i for i in (l,r) if i is not None]
    if not nearby:return None,0.
    i=min(nearby,key=lambda i:abs(f-i*3))
    return track[i],max(0.,1-abs(f-i*3)/9.)

def corrected(p,cam,f,m,weight=1.):
    s,confidence=observed(f)
    if s is None or confidence<=0. or weight<=0.:return p
    scale=1080/cam['width']
    target=(cam['x']+(s[0]-540)/scale,cam['z']+(189-s[1])/scale)
    w=weight*confidence
    dx=m.clamp(target[0]-p['head'][0],-.40,.40)*w
    dz=m.clamp(target[1]-p['head'][1],-.32,.32)*w
    q={}
    for k,v in p.items():
        wx,wz=(.65,0.) if k.startswith('foot_') else (.85,.18) if k.startswith('knee_') else (1.,.35) if k=='hip' else (1.,1.)
        q[k]=(v[0]+dx*wx,v[1]+dz*wz)
    return q

def keys_pose(keys,f,m):
    if f<=keys[0][0]:return keys[0][1]
    if f>=keys[-1][0]:return keys[-1][1]
    a,b=next((a,b) for a,b in zip(keys,keys[1:]) if a[0]<=f<b[0])
    u=(f-a[0])/(b[0]-a[0])
    return m.blend(a[1],b[1],m.ease(u) if b[0]-a[0]>8 else u)

def action_pose(actions,f,m):
    if f<actions[0][0]:return actions[0][3](actions[0][0]),actions[0][2]
    for i,(a,b,burst,fn) in enumerate(actions):
        if i+1<len(actions):
            na,nb,nbs,nfn=actions[i+1]
            if a<=f<min(b,na):return fn(f),burst
            if na<b and na<=f<b:
                return m.blend(fn(f),nfn(f),m.ramp(f,na,b)),nbs
            if b<=f<na:return m.blend(fn(b),nfn(na),m.ramp(f,b,na)),burst
        elif a<=f<=b:return fn(f),burst
    a,b,burst,fn=actions[-1]
    return fn(b),burst

def first_pixels(f,m):
    low=lambda at:m._red_sample('first',at)
    over=lambda at:{k:(573.69-(v[0]-550)*.90,111.82+(v[1]-120)*.90) for k,v in m._red_sample('second',at).items()}
    # Authored early poses guided by the source 3–5s frames.
    ready=low(552);approach=low(510);contact=low(529)
    early=[(180,ready),(195,approach),(210,low(524)),(225,contact),
           (240,contact),(246,low(542)),(255,approach),(276,contact),
           (282,low(534)),(285,low(542)),(302,approach)]
    if f<302:return keys_pose(early,f,m),242 if f<276 else 283
    entries=[(330,'low'),(380,'low'),(450,'over'),(538,'low'),(619,'over')]
    actions=[]
    for burst,kind in entries:
        if kind=='low':
            actions.append((burst-28,burst+20,burst,lambda frame,burst=burst:low(frame-burst+538)))
        else:
            actions.append((burst-37,burst+35,burst,lambda frame,burst=burst:over(frame-burst+1777)))
    p,burst=action_pose(actions,f,m)
    if f>=654:p=m.blend(p,approach,m.ramp(f,654,671))
    return p,burst

# First two impulse keys were traced. Subsequent dates are reconstructed
# from a ~216-frame recurrence in the observed head trajectories.
SECOND_EVENTS=[(1777,'second'),(1873,'second_low'),(1993,'second'),
               (2089,'second_low'),(2209,'second'),(2305,'second_low'),
               (2425,'second'),(2503,'second'),(2602,'second_low'),
               (2718,'second'),(2819,'second_low'),(2884,'second')]
def second_pixels(f,m):
    actions=[]
    for burst,section in SECOND_EVENTS:
        rf=1777 if section=='second' else 1873
        keys=m._red_ram_data()[section]['keyposes']
        a=burst+keys[0]['frame']-rf;b=burst+keys[-1]['frame']-rf
        actions.append((a,b,burst,lambda f,section=section,rf=rf,burst=burst:m._red_sample(section,f-burst+rf)))
    return action_pose(actions,f,m)

@lru_cache(maxsize=1)
def mania_keys():
    data=json.loads((Path(__file__).resolve().parents[1]/'reference'/'RED_MANIA_KEYPOSES.json').read_text())
    return data['keyposes']

def mania_shape(f,cam,m):
    keys=mania_keys()
    pts=keys_pose([(v['frame'],v['points']) for v in keys],f,m)
    scale=1080/cam['width']
    return {k:(cam['x']+(v[0]-540)/scale,cam['z']+(189-v[1])/scale) for k,v in pts.items()}

def mania_radius(f,cam,m):
    keys=mania_keys()
    if f<=keys[0]['frame']:r=keys[0]['head_radius_px']
    elif f>=keys[-1]['frame']:r=keys[-1]['head_radius_px']
    else:
        a,b=next((a,b) for a,b in zip(keys,keys[1:]) if a['frame']<=f<b['frame'])
        r=m.mix(a['head_radius_px'],b['head_radius_px'],(f-a['frame'])/(b['frame']-a['frame']))
    return r/(1080/cam['width'])

def performance(t,m):
    f=round(t*60.);cam1=dict(m._red_ram_data()['first']['camera'])
    event={};facing=1;close=False;transient=False
    if f<150:
        x=2.32*t;p=m.run(x,t,2.32,phase=.04,period_override=33/60);cam=m.camera(x+1.075)
        p=corrected(p,cam,f,m,.7)
    elif f<671:
        px,burst=first_pixels(max(180.,f),m);p=m._red_world(px,'first');cam=cam1
        if f<180:
            q=m.run(2.32*2.5,t,2.32,phase=.04,period_override=33/60)
            u=m.ramp(f,150,180);p=m.blend(q,p,u);c0=m.camera(2.32*2.5+1.075)
            cam={k:m.mix(c0[k],cam1[k],u) for k in c0}
        close=f>=175
        # Preserve exact measured 8.90s contact/recoil poses.
        w=.82*(1-m.ramp(f,498,510)) if f<510 else 0. if f<=558 else .82*m.ramp(f,558,570)
        p=corrected(p,cam,f,m,w*m.ramp(f,150,180))
        age=(f-burst)/60.;transient=0<=age<.22
        event={'type':'body_ram','facing':1,'point':m._red_world({'p':(579,150)},'first')['p'],
               'contact_frame':burst-4,'burst_frame':burst,'age_s':age,'active':0<=age<.32,'strength':1.}
    elif f<840:
        # Source-matched transition keys include the arm reversal and a
        # real close-to-wide camera transition. No forward run blend until
        # after the measured transformation and breakup are complete.
        x=9.+3.39*max(0.,t-12.6)
        zoom=m.ramp(f,750,825)
        cx=m.mix(cam1['x'],x+.80,zoom)
        cam=m.camera(cx,m.mix(cam1['width'],10.8,zoom),m.mix(cam1['z'],.82,zoom))
        p=mania_shape(f,cam,m)
        if f<680:
            prior=m._red_world(first_pixels(670,m)[0],'first')
            prior=corrected(prior,cam1,670,m,.82)
            p=m.blend(prior,p,m.ramp(f,671,680))
        if f>=810:
            q=m.run(x,t,3.39,phase=.03,energy=1.1,period_override=33/60)
            p=m.blend(p,corrected(q,cam,f,m,.65),m.ramp(f,820,840))
        age=(f-690)/60.
        event={'type':'body_ram','facing':1,'point':m._red_world({'p':(579,150)},'first')['p'],
               'contact_frame':690,'burst_frame':690,'age_s':age,'active':0<=age<.34,'strength':1.35}
        close=f<795
    elif f<1483:
        x=9.+(50.1-9.)*(t-12.6)/(1483/60-12.6)
        p=m.run(x,t,3.39,phase=.03,energy=1.1,period_override=33/60)
        leap=.43*math.sin(math.pi*m.clamp((t-15.1)/.72)) if 15.1<t<15.82 else 0.
        p=m.shift(p,dz=leap);zoom=m.ramp(f,750,825)
        cam=m.camera(m.mix(cam1['x'],x+.8,zoom),m.mix(cam1['width'],10.8,zoom),m.mix(cam1['z'],.82,zoom))
        cam['width']=m.mix(cam['width'],8.4,m.ramp(f,1450,1483))
        p=corrected(p,cam,f,m,.65)
    elif f<1692:
        x=m.mix(50.1,51.4,m.ramp(t,1483/60,25.6));x=m.mix(x,50.8,m.ramp(t,26.6,28.0))
        facing=-1 if t>=26.35 else 1;q=m.standing(x,t,facing=facing,stance=.34,lean=.07)
        if t<25.6:p=m.blend(m.run(x,t,3.39,phase=.03,energy=1.1,period_override=33/60),q,m.ramp(t,1483/60,25.6))
        elif t>=27.2:p=m.blend(q,m.run(x,t,1.2,facing=-1,period_override=42/60),m.ramp(t,27.2,27.4)*(1-m.ramp(t,27.8,28.1)))
        else:p=q
        cx=m.mix(50.9,50.1,m.ramp(t,1483/60,25.6));cx=m.mix(cx,49.70,m.ramp(t,25.6,28.2))
        cam=m.camera(cx,m.mix(8.4,7.5,m.ramp(t,26.7,28.2)),m.mix(.82,.99,m.ramp(t,25.6,28.2)))
        p=corrected(p,cam,f,m,.85)
    else:
        facing=-1;close=True;px,burst=second_pixels(f,m);p=m._red_world(px,'second')
        c=m._red_ram_data()['second']['camera'];zoom=m.ramp(f,1710,1740)
        cam=m.camera(m.mix(49.70,c['x'],zoom),m.mix(7.5,c['width'],zoom),m.mix(.99,c['z'],zoom))
        if f<1740:p=m.blend(m.standing(50.8,t,facing=-1,stance=.35,lean=.06),p,m.ramp(f,1692,1740))
        w=.9
        for a,b in [(1740,1812),(1854,1905)]:
            w*=max(1-m.ramp(f,a-8,a),m.ramp(f,b,b+8))
        p=corrected(p,cam,f,m,w);age=(f-burst)/60.
        event={'type':'body_ram','facing':-1,'point':(49.72,1.47),'contact_frame':burst,'burst_frame':burst,
               'age_s':age,'active':0<=age<.32,'strength':1. if f<2452 else .68}
    return p,cam,event,facing,close,transient

def evaluate(t,legacy,m):
    f=round(t*60.);r=legacy(t);p,cam,event,facing,close,transient=performance(t,m)
    color=m.COLORS['obsession'];mania=685<=f<2452
    others=[a for a in r['actors'] if a['id']!='hero' and not a['id'].startswith('red_afterimage_') and a['id']!='trapped_victim']
    if 2.5<=t<3.5:
        x=4.35+2.2*t
        if abs(x-cam['x'])<cam['width']*.7:others.append(m.actor('departing_gray',m.run(x,t,2.2,phase=.13),m.COLORS['npc'],depth=-.64))
    if 14.0<=t<16.7:
        x=18.7;v=m.prone_victim(x,t);v['hand_r']=(x+.83,.63+.06*math.sin(t*5));v['elbow_r']=(x+.57,.19)
        others.append(m.actor('ignored_victim',v,m.COLORS['npc'],depth=-.65))
    if t>=25.05:
        u=.5+.5*math.sin((t-25.05)*math.tau/1.78)
        v=m.standing(47.48+.15*u,t,stance=.34,lean=.11+.21*u,hip_z=.88-.24*u);s=v['shoulder']
        v=m.hands(v,(min(48.18,s[0]+.55),s[1]+.07-.12*u),(min(48.28,s[0]+.61),s[1]+.12),-1)
        others.append(m.actor('trapped_victim',v,m.COLORS['npc'],depth=-.65))
    r['camera']=cam;r['events'].pop('ram',None)
    if event:r['events']['ram']=event
    first=r['props']['pile_first'];first.update(visible=t>=2.12,drop=2.7*(1-m.ramp(t,2.12,2.82)),destruction=m.ramp(t,11.5,12.72),flight_age=max(0.,t-11.5))
    second=r['props']['pile_second'];second.update(visible=t>=25.05,destruction=0.,drop=2.8*(1-m.ramp(t,25.05,25.62)))
    for prop in (first,second):
        prop.pop('impact_dx',None);prop.pop('impact_turn',None)
    if event.get('active'):
        age=event['age_s'];v=math.sin(age*math.pi*12)*math.exp(-age*14)*.036
        target=first if facing==1 else second;target['impact_dx']=facing*v;target['impact_turn']=v*.13
    r['props']['ignored_slab']=m.prop(18.15,.28,.11,visible=14.0<=t<17.0,scale=(.9,1.,1.))
    style={'radius':.035,'outline_inner_ratio':.73,'head_inner_ratio':.90,'outline_fill':'070507','neck_bridge':True} if close else {'neck_bridge':True}
    if 671<=f<840:
        style['head_radius']=mania_radius(f,cam,m)
        style['radius']=.036 if f<795 else .045
        style['outline_inner_ratio']=.73
        style['head_inner_ratio']=.90
        style['outline_fill']='070507'
    if f>=2452:style['damage_marks']=True
    if event.get('active') and event['age_s']<.22:
        for i,(lag,peak) in enumerate(((2,.20),(5,.11))):
            previous=performance(max(0.,t-lag/60),m)[0]
            distance=math.hypot(p['head'][0]-previous['head'][0],p['head'][1]-previous['head'][1])
            opacity=peak*(1-m.ramp(event['age_s'],.09,.22))*m.ramp(distance,.065,.26)
            if opacity>=.015:others.append(m.actor('red_afterimage_'+str(i),previous,color,facing,depth=-.54-i*.025,opacity=opacity,radius=.027,afterimage=True,neck_bridge=True))
    white_flash=f in (685,686)
    others.append(m.actor('hero',p,'070507' if white_flash else color,facing,outline=(mania or transient) and not white_flash,**style));r['actors']=others
    return r
