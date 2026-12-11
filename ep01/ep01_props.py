"""EP01 procedural props. Absolute-frame states are owned by ep01_motion.

All geometry is newly authored from primitives or reused from the pinned V1
clock. No photograph, video frame, or generated image is a production plate.
The state passed to these drawing functions is the sole animation event source.
"""
from __future__ import annotations

import math
from canvas import TransformCanvas, mix
from base_props import draw_clock as _baseline_clock, rr, star, noise

INK = '#17121E'
PURPLE = '#9F77D7'
GOLD = '#E8BD48'
GOLD_LIGHT = '#FFF0A0'
GOLD_DARK = '#8C672C'


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x):
    x = clamp(x)
    return x*x*(3.0-2.0*x)


def add(a, b):
    return a[0]+b[0], a[1]+b[1]


def lerp(a, b, u):
    return a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u


def _state(state, key):
    return state.get('props', {}).get(key) or {}


def _visible(prop):
    return bool(prop) and prop.get('visible', prop.get('active', True)) and float(prop.get('opacity', 1)) > .001


def _angle(prop):
    return float(prop.get('rotation', prop.get('angle', 0)))


def _age(frame, prop):
    # Drawing never triggers animation from a guessed frame. The motion-owned
    # event is required for an impact state; missing impact remains pre-contact.
    event = prop.get('impact_frame', prop.get('break_frame'))
    if event is not None:
        return frame-float(event)
    return float(prop.get('age', -100000))


def _local(canvas, prop, layer=60):
    return TransformCanvas(canvas, *prop.get('center', (0, 0)),
                           angle=_angle(prop), scale=prop.get('scale', 1),
                           opacity=prop.get('opacity', 1), layer=prop.get('layer', layer))


def _arc(c, x, y, rx, ry, a, b, color, width=2, layer=1, opacity=1, n=20):
    pts = [(x+rx*math.cos(a+(b-a)*i/n), y+ry*math.sin(a+(b-a)*i/n)) for i in range(n+1)]
    c.line(pts, color, width, layer, opacity)


def _crown(c, x, y, scale=1, layer=0, opacity=1):
    tc = TransformCanvas(c, x, y, scale=scale, opacity=opacity, layer=layer)
    tc.polygon([(-23,8),(-29,-15),(-13,-5),(0,-23),(12,-6),(28,-16),(22,8)],
               '#E8BB3C', '#5E4522', 2.0)
    tc.line([(-22,6),(21,6)], '#FFED8B', 3, .1)
    for xx, yy in [(-28,-15),(0,-23),(28,-16)]:
        tc.circle(xx, yy, 2.6, '#FFF0A1', layer=.2)
    for xx in (-12,0,12):
        tc.circle(xx, 2, 1.7, '#B26A83', layer=.3)


def draw_trophy(c, frame, prop, no_fx=False):
    """Classic handled cup, with touch point at local (-52,-12)."""
    age = _age(frame, prop)
    tc = _local(c, prop, 63)
    if age < 0:
        # Outer handles remain clearly separate from the central bowl.
        for side in (-1, 1):
            tc.line([(side*41,-30),(side*60,-30),(side*62,-10),
                     (side*54,9),(side*35,18)], INK, 10, 0)
            tc.line([(side*41,-30),(side*60,-30),(side*62,-10),
                     (side*54,9),(side*35,18)], '#D4A240', 6, .1)
            tc.line([(side*44,-27),(side*56,-27),(side*58,-12)], '#FFE9A0', 1.7, .2)
            tc.line([(side*60,-16),(side*52,-12)], '#DAB04F', 6, .25)
        tc.polygon([(-44,-37),(44,-37),(39,-4),(28,20),(14,30),
                    (8,43),(-8,43),(-14,30),(-28,20),(-39,-4)], GOLD, INK, 2.8, 1)
        tc.polygon([(-43,-35),(-23,-35),(-20,1),(-10,27),(-8,42),(-14,29),(-29,18),(-38,-3)],
                   '#AD7A29', layer=1.1)
        tc.polygon([(9,-34),(24,-34),(18,6),(9,25),(2,29)], '#FFE58A', layer=1.15)
        tc.ellipse(0,-37,44,7, '#FFE88A', INK, 2.3, 2)
        tc.ellipse(0,-38,34,3, '#B07A28', layer=2.1)
        tc.line([(0,41),(0,62)], '#D7A83C', 11, 1.1)
        tc.line([(-2,43),(-2,60)], '#F6DA80', 3, 1.2)
        rr(tc, -28,60,56,14,4,'#D7AB4E', INK, 2.2,2)
        rr(tc,-35,73,70,12,3,'#6D4C2D', INK, 2.2,2.1)
        tc.rect(-13,63,26,8, '#F7DEA0', '#B4873D', .8, 2.3)
        star(tc, 0,-2,13, '#FFEAAF',2.3,.8)
        if not no_fx:
            pulse=.5+.5*math.sin(frame*.16)
            tc.glow(0,-14,90,'#F5CE66',.13+.05*pulse,-2)
            for j in range(3):
                a=frame*.031+j*2.094
                star(tc,math.cos(a)*68,-12+math.sin(a)*46,3.0,'#FFEFB0',3,.65)
    else:
        # The false reward dissolves into purple fragments from its real mesh
        # positions. It does not disappear before the reaching hand touches it.
        seeds=[(-42,-27,8),(-23,-9,11),(0,-20,12),(23,-13,10),(42,-25,8),
               (-24,19,10),(0,29,9),(22,21,9),(0,53,7),(-21,75,8),(20,75,8)]
        alpha=clamp((34-age)/15)
        for i,(xx,yy,size) in enumerate(seeds):
            vx=(xx/30)+(noise(i+109)-.5)*5
            vy=-2.5-noise(i+147)*3
            dx=xx+vx*age
            dy=yy+vy*age-.028*age*age
            pp=TransformCanvas(tc,dx,dy,angle=(i*.7+age*(.025+noise(i+33)*.055)),
                               scale=max(.12,1-age/42),opacity=alpha,layer=3+i*.001)
            pp.polygon([(-size,-size*.6),(size*.7,-size),(size,size*.4),(-size*.4,size)],
                       mix('#E1BB62','#8052AA',ease(age/5)), '#3C284E',.8)
            if not no_fx and age>3:
                pp.glow(0,0,size*2.4,'#9762BC',.08)
        if not no_fx and age<10:
            _arc(tc,0,0,30+age*4,24+age*3,0,math.tau,'#C5A2E3',1.5,5,clamp((10-age)/10)*.45)


def _mirror_frame(c, layer=0):
    """Rounded freestanding mirror frame with separate depth face and feet."""
    rr(c,-102,-149,204,294,14,'#392C4C',INK,3.5,layer)
    rr(c,-96,-145,192,286,12,'#AA8AB6','#D2B7DA',1.4,layer+.1)
    rr(c,-88,-137,176,270,8,'#4A4667','#291D3B',2.3,layer+.2)
    c.line([(-91,-133),(-91,132)],'#E2C1DB',2,layer+.3)
    c.line([(93,-130),(93,130)],'#5F4B71',3,layer+.3)
    for side in (-1,1):
        c.line([(side*74,144),(side*83,174),(side*105,174)],'#6D597A',6,layer)
        c.line([(side*83,173),(side*104,173)],'#C3ADC7',1.5,layer+.1)


def _mirror_picture(c, frame, opacity=1):
    # The success illusion has a tiny summit staircase and its own crown. It
    # cannot be confused with the live actor standing in front of the mirror.
    rr(c,-86,-135,172,266,7,'#34394F',layer=1,opacity=opacity)
    for i in range(8):
        y=-134+i*33
        c.rect(-85,y,170,34,mix('#6A6681','#292D43',i/7),layer=1.01+i*.001,opacity=opacity)
    c.glow(18,-76,88,'#FFE8A8',.10*opacity,1.1)
    for i in range(4):
        x=-79+i*35;y=115-i*14
        c.polygon([(x,y),(x+35,y-2),(x+35,132),(x,132)],'#5D6071','#8F91A4',1,1.2,opacity)
        c.line([(x,y),(x+35,y-2)],'#D4CBB8',1.5,1.3,opacity)
    # Same round head and yellow near/far limbs as Motivation, calmly at summit.
    hip=(18,47);shoulder=(22,-13);head=(24,-50)
    c.line([hip,(0,78),(-3,96)],'#B68E38',10,1.4,opacity)
    c.line([hip,(36,70),(40,82)],'#EFCC64',10,1.5,opacity)
    c.line([shoulder,(-4,8),(-22,-8)],'#B68E38',9,1.4,opacity)
    c.line([shoulder,(47,6),(60,-17)],'#EFCC64',9,1.5,opacity)
    c.line([hip,shoulder,(24,-29)],'#F5D36D',11,1.6,opacity)
    c.circle(*head,17,'#F7DB80','#352A29',1.6,1.7,opacity)
    _crown(c,24,-67,.62,1.8,opacity)
    # A controlled sheen reads as glass; its low opacity preserves the reflection.
    c.polygon([(-77,-126),(-47,-126),(54,124),(22,124)],'#CCDCF0',layer=2,opacity=.13*opacity)
    c.line([(-72,-124),(30,123)],'#F3F0F5',1.3,2.1,.28*opacity)
    for j,(x,y) in enumerate([(-49,-70),(54,-108),(61,58)]):
        star(c,x,y,2.2+(.7 if j==1 else 0),'#F2DFAA',2.2,.65*opacity)


def _mirror_shards(c, frame, prop, age):
    tc=_local(c,prop,57)
    center=prop.get('center',(0,0));point=prop.get('hit_point',add(center,(-78,0)))
    hit=(point[0]-center[0],point[1]-center[1])
    # Radial triangulation covers the exact pre-contact glass rectangle at age0.
    edge=[(-86,-135),(-15,-135),(86,-135),(86,-20),(86,131),(10,131),(-86,131),(-86,35),(-86,-55)]
    colors=['#9BA5BD','#737E99','#B6BED0','#74859F','#CBD1DD','#929BB1','#7E8DAA','#C2CBDA','#8D94AA']
    for i in range(len(edge)):
        vertices=[hit,edge[i],edge[(i+1)%len(edge)]]
        cx=sum(p[0] for p in vertices)/3;cy=sum(p[1] for p in vertices)/3
        # Momentum comes from the punch (rightwards) with radial separation.
        vx=3.1+(cx-hit[0])*.022+noise(i+13)*1.7
        vy=(cy-hit[1])*.019-3.0-noise(i+19)*1.8
        dt=max(0,age)
        # Gravity starts immediately; fragments carry their original centroid.
        x=cx+vx*dt;y=cy+vy*dt+.43*dt*dt
        ang=(noise(i+91)-.5)*dt*.12
        depthscale=.5+.5*abs(math.cos(dt*(.025+noise(i+5)*.055)))
        local=[((px-cx)*depthscale,py-cy) for px,py in vertices]
        shard=TransformCanvas(tc,x,y,angle=ang,layer=2+i*.003)
        shard.polygon(local,colors[i], '#D4DFE8',1.1,opacity=clamp((62-dt)/12))
        if i%3==0:
            shard.line([local[0],local[1]],'#EDF4F7',1.4,.02,clamp((62-dt)/12))
    # Frame rails split at the same activation; each gets its own heavier motion.
    rails=[((-98,-146),(98,-146)),((-99,-143),(-99,142)),
           ((99,-143),(99,142)),((-98,142),(98,142))]
    for i,(a,b) in enumerate(rails):
        midpoint=lerp(a,b,.5);dt=max(0,age)
        vx=1.3+noise(i+71)*2.4;vy=-1.2-noise(i+17)*2.1
        rail=TransformCanvas(tc,midpoint[0]+vx*dt,midpoint[1]+vy*dt+.38*dt*dt,
                             angle=(noise(i+14)-.5)*dt*.055,layer=1+i*.004,
                             opacity=clamp((65-dt)/12))
        pts=[(a[0]-midpoint[0],a[1]-midpoint[1]),(b[0]-midpoint[0],b[1]-midpoint[1])]
        rail.line(pts,'#33253E',11)
        rail.line(pts,'#AF91B8',7,.1)
        rail.line(pts,'#D5BEDB',1.6,.2)


def draw_mirror(c,frame,prop,no_fx=False):
    age=_age(frame,prop)
    if age<0:
        tc=_local(c,prop,55)
        _mirror_frame(tc)
        _mirror_picture(tc,frame)
        if not no_fx:
            tc.glow(0,0,166,'#9772B7',.065,-1)
    else:
        _mirror_shards(c,frame,prop,age)


def draw_obstacle(c,frame,prop):
    tc=_local(c,prop,77)
    kind=prop.get('kind','stone')
    if kind in ('paper','ball','rubber'):
        tc.circle(0,0,20,'#C4BDB6',INK,2.3)
        tc.polygon([(-13,-9),(-3,-15),(8,-11),(14,2),(7,11),(-9,9)],'#E2DBCF',layer=.1)
        tc.line([(-13,-9),(-2,-3),(8,-11)],'#817B79',1.7,.2)
        tc.line([(-2,-3),(-5,9),(7,11),(10,3)],'#9B918A',1.3,.2)
    elif kind in ('wood','box','crate','plank'):
        tc.polygon([(-27,-19),(19,-19),(28,-11),(28,20),(-19,20),(-27,11)],'#8B623C',INK,2.5)
        tc.polygon([(-27,-19),(19,-19),(28,-11),(-18,-11)],'#B58C5C',INK,1.4,.1)
        tc.polygon([(19,-19),(28,-11),(28,20),(19,12)],'#5B3D2A',INK,1.4,.1)
        for yy in (-7,4,14):tc.line([(-20,yy),(18,yy)],'#5F422E',1.3,.2)
        for xx in (-14,12):
            tc.line([(xx,-12),(xx,17)],'#BC9869',5,.3)
            for yy in (-7,12):tc.circle(xx,yy,1.3,'#514236',layer=.4)
    elif kind in ('metal','can'):
        tc.ellipse(0,-18,18,6,'#B2B6C3',INK,1.6)
        tc.rect(-18,-18,36,36,'#777D90',INK,1.8,.1)
        tc.ellipse(0,18,18,6,'#60697B',INK,1.8,.2)
        tc.line([(-10,-14),(-10,15)],'#CFD2DB',3,.3)
    else:
        tc.polygon([(-24,-7),(-14,-23),(12,-20),(27,-2),(15,22),(-11,19)],'#78747F',INK,2.7)
        tc.polygon([(-23,-7),(-14,-22),(11,-19),(3,-2)],'#A39AA5',layer=.1)
        tc.polygon([(3,-2),(26,-2),(14,21),(-10,18)],'#605B68',layer=.2)
        tc.line([(-12,-15),(1,-10),(5,-1)],'#BCB5BD',1.2,.3)


def draw_alarm_clock(c,frame,prop,no_fx=False):
    tc=_local(c,prop,90)
    _baseline_clock(tc,ring=bool(prop.get('ring',False)) and not no_fx,frame=frame)
    # Short bridge gives a visible, physically located grip at y=-44 world
    # when scale=1.4. The existing post connects the bridge to the clock body.
    tc.line([(-7,-29),(-6,-33),(6,-33),(7,-29)],'#B8BCC4',2.1,.22)
    tc.line([(-5,-32),(5,-32)],'#F4F0DB',.8,.23)


def _chain_link(c,center,tangent,i,alpha=1,layer=74,scale=1):
    a=math.atan2(tangent[1],tangent[0])
    # Alternate face-on/edge-on links create a real interlocked metal chain.
    rx=10.5*scale;ry=(5.9 if i%2==0 else 2.5)*scale
    tc=TransformCanvas(c,*center,angle=a,opacity=alpha,layer=layer+i*.001)
    pts=[(rx*math.cos(k*math.tau/24),ry*math.sin(k*math.tau/24)) for k in range(25)]
    tc.line(pts,'#352744',5.2*scale)
    tc.line(pts,'#9072B5',3.1*scale,.1)
    _arc(tc,0,0,rx,ry,-math.pi*.96,-math.pi*.12,'#D3B8EC',1.1*scale,.2)


def _chain_segment(c,points,layer=74,alpha=1,start_index=0):
    if len(points)<2:return
    lengths=[math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
    total=sum(lengths)
    if total<1:return
    n=max(1,round(total/15))
    for j in range(n+1):
        d=total*j/n;pos=0.0
        for k,length in enumerate(lengths):
            if d<=pos+length or k==len(lengths)-1:
                t=clamp((d-pos)/max(length,.0001))
                center=lerp(points[k],points[k+1],t)
                tangent=(points[k+1][0]-points[k][0],points[k+1][1]-points[k][1])
                _chain_link(c,center,tangent,j+start_index,alpha,layer)
                break
            pos+=length


def _curve_points(a,b,sag=0,count=16):
    return [(a[0]+(b[0]-a[0])*i/count,
             a[1]+(b[1]-a[1])*i/count+sag*math.sin(math.pi*i/count)) for i in range(count+1)]


def draw_chain(c,frame,prop,no_fx=False):
    a=prop.get('a',prop.get('start'))
    b=prop.get('b',prop.get('end'))
    if a is None or b is None:return
    age=_age(frame,prop)
    broken=bool(prop.get('broken',age>=0))
    bp=prop.get('break_point',lerp(a,b,.64))
    alpha=prop.get('opacity',1)
    if not broken:
        if prop.get('points'):
            points=prop['points']
        elif prop.get('gripped',False):
            points=_curve_points(a,bp,prop.get('sag',4),10)+_curve_points(bp,b,prop.get('sag',4),10)[1:]
        else:
            points=_curve_points(a,b,prop.get('sag',18),20)
        _chain_segment(c,points,74,alpha)
        # A cuff wraps the actual ankle anchor, behind and in front of the limb.
        tc=TransformCanvas(c,*b,angle=-.18,opacity=alpha,layer=84)
        _arc(tc,0,0,17,8,0,math.pi,'#80639E',4,0)
        _arc(tc,0,0,17,8,math.pi,math.tau,'#B694D6',4,.1)
        if not no_fx and prop.get('tension',0)>.7:
            _arc(c,*bp,16,12,-1.2,1.2,'#D5B5EE',1,88,.2*alpha)
    else:
        dt=max(0,age)
        a=prop.get('release_a',a);b=prop.get('release_b',b)
        # Two independently recoiling free ends; endpoints remain attached until
        # cuff release. No zero-length chain that simply vanishes at the hit.
        va=(a[0]-bp[0],a[1]-bp[1]);vb=(b[0]-bp[0],b[1]-bp[1])
        la=max(1,math.hypot(*va));lb=max(1,math.hypot(*vb))
        recoil=(1-math.exp(-dt/5))*46
        fall=.13*dt*dt
        left=(bp[0]+va[0]/la*recoil, bp[1]+va[1]/la*recoil+fall)
        right=(bp[0]+vb[0]/lb*recoil,bp[1]+vb[1]/lb*recoil+fall)
        free_a=(a[0]-dt*.8,a[1]+.17*dt*dt)
        _chain_segment(c,_curve_points(free_a,left,min(46,dt*1.5),10),74,alpha)
        free_b=(b[0]-dt*.5,b[1]+max(0,dt-5)**2*.17)
        _chain_segment(c,_curve_points(right,free_b,min(38,dt),10),76,alpha,1)
        for j in range(4):
            x=bp[0]+(-3.8+j*2.5)*dt
            y=bp[1]-(2.2+(j%2)*2)*dt+.16*dt*dt
            _chain_link(c,(x,y),(math.cos(dt*.17+j),math.sin(dt*.17+j)),j,alpha,89)
        if not no_fx and dt<7:
            for j in (-1,1):
                c.line([(bp[0]+j*11,bp[1]-8),(bp[0]+j*(21+dt*3),bp[1]-18-dt)],
                       '#DCC5F1',1.7,93,clamp((7-dt)/7)*.65)


def draw_shadow_hand(c,frame,prop,no_fx=False):
    p=prop.get('contact_point',prop.get('center'))
    if p is None:return
    support=prop.get('support_point',add(p,(0,95)))
    origin=prop.get('origin',add(p,(300,-130)))
    age=_age(frame,prop)
    alpha=prop.get('opacity',1)
    # Palm surface is exactly x=0 at its top anchor. The hero's hand can touch
    # this silhouette, while the companion has a separate lower contact.
    sx=support[0]-p[0];sy=support[1]-p[1]
    height=clamp(abs(sy)+64,110,190)
    half=height/2
    recoil=0 if age<0 else ease(age/12)*85
    x0,y0=p[0]+recoil,p[1]
    body=TransformCanvas(c,x0,y0,opacity=alpha,layer=58)
    wrist=(x0+146,y0+half*.22)
    # Retire the complete arm after the motion-owned repel event. The palm
    # breaks apart while its stem retracts to the caster and thins away; no
    # fully solid stem survives until the later state visibility cutoff.
    retire=ease(age/24) if age>0 else 0
    if retire<1:
        end=lerp(wrist,origin,retire) if retire else wrist
        stem_width=1-.65*retire
        stem_alpha=alpha*(1-retire)
        c.line([origin,lerp(origin,end,.6),end],'#3F3158',60*stem_width,56,stem_alpha)
        c.line([origin,lerp(origin,end,.6),end],'#7A5B9B',63*stem_width,55,stem_alpha*.25)
    outline=[(0,0),(7,-23),(30,-30),(43,-half*.85),(61,-half),
             (76,-half*.93),(84,-half*.45),(97,-half*.57),(110,-half*.49),
             (117,-half*.12),(145,-half*.1),(165,half*.13),(157,half*.56),
             (118,half*.77),(86,half*.93),(58,height*.68),
             (35,height*.72),(sx+16,sy+23),(sx,sy),(0,0)]
    if age<0 or age<14:
        # The intact shell fades/shrinks continuously into the already-authored
        # fragments. Keep pre-contact and exact-contact primitives unchanged.
        collapse=ease(age/14) if age>0 else 0
        shell=TransformCanvas(body,scale=1-.35*collapse,opacity=1-collapse) if collapse else body
        shell.polygon(outline,'#201A30','#8A69B5',3.0,1)
        shell.polygon([(13,1),(40,-15),(61,-half*.84),(65,-half*.47),(47,12),
                      (42,height*.31),(22,height*.40),(17,height*.23),(6,height*.16)],
                     '#4C3867',layer=1.1,opacity=.72)
        for a,b in [((47,12),(86,18)),((47,32),(102,37)),((44,53),(100,57))]:
            shell.line([a,b],'#7A5C9E',2.0,1.2,.67)
        shell.line([(0,0),(sx,sy)],'#C7ADE3',1.8,1.2,.7)
    if age>=0:
        for j in range(12):
            xx=30+noise(j+42)*120+(1.7+noise(j+12)*5)*age
            yy=-half+noise(j+22)*height*1.5+(-3+noise(j+91)*6)*age
            r=6+noise(j+56)*12
            part=TransformCanvas(body,xx,yy,angle=age*.05+j,
                                  opacity=clamp((30-age)/14),layer=2+j*.001)
            part.polygon([(-r,-r*.6),(r*.3,-r),(r,r*.2),(-r*.5,r)],'#6E4E95')
            if not no_fx:part.glow(0,0,r*2.5,'#A47BC7',.065)


def draw_props(canvas,frame,stage,state):
    """Draw actual prop geometry, retaining the shared contact/visibility state."""
    no_fx=bool(state.get('no_fx',False))
    for name,fn in [('trophy',draw_trophy),('mirror',draw_mirror),('clock',draw_alarm_clock),
                    ('chain',draw_chain),('shadow',draw_shadow_hand)]:
        prop=_state(state,name)
        if _visible(prop):fn(canvas,frame,prop,no_fx=no_fx)
    obstacles=_state(state,'obstacles')
    if isinstance(obstacles,dict):
        obstacles=list(obstacles.values()) if 'center' not in obstacles else [obstacles]
    for prop in obstacles or []:
        if _visible(prop):draw_obstacle(canvas,frame,prop)


def _actor_pose(state,name):
    actor=state.get('actors',{}).get(name,{})
    return actor.get('pose',actor)


def _impact_cues(state):
    cues=state.get('impacts',[])
    if isinstance(cues,dict):cues=list(cues.values())
    cues=list(cues)
    known={(c.get('frame',c.get('impact_frame')),c.get('kind',c.get('id'))) for c in cues}
    # Prop states are the authoritative shared event source. Derive only visual
    # accents from those states; never carry a second timeline in the renderer.
    for name in ('trophy','mirror','chain','clock','shadow'):
        p=_state(state,name)
        frame=p.get('impact_frame')
        point=p.get('impact_origin',p.get('break_point') if name=='chain' else None)
        if frame is not None and point is not None and (frame,name) not in known:
            cues.append({'frame':frame,'point':point,'kind':name})
    return cues


def draw_effects(canvas,frame,stage,state):
    """Small purposeful accents. Geometry remains legible in no-FX inspection."""
    if state.get('no_fx',False):return
    # The conjurer's own hand is visibly the origin of the spell. A thin arc
    # connects it to the prop, rather than an unexplained floating glow.
    conj=state.get('summons',state.get('magic',[]))
    if isinstance(conj,dict):conj=[conj]
    conj=list(conj) if isinstance(conj,(list,tuple)) else []
    if not conj:
        for name in ('trophy','mirror','chain','shadow'):
            prop=_state(state,name)
            if not _visible(prop):continue
            a=float(prop.get('opacity',1))
            source=prop.get('source',prop.get('origin'))
            target=prop.get('center',prop.get('b',prop.get('contact_point')))
            if source is not None and target is not None and 0<a<.9999:
                conj.append({'origin':source,'target':target,'strength':math.sin(math.pi*a)*.75})
    if isinstance(conj,(list,tuple)):
        for cue in conj:
            if not isinstance(cue,dict):continue
            origin=cue.get('origin');target=cue.get('target')
            alpha=float(cue.get('opacity',cue.get('strength',1)))
            if origin is None or alpha<=.001:continue
            canvas.glow(*origin,36,'#AA73C9',.26*alpha,81)
            canvas.circle(*origin,3.3,'#E9C7F4',layer=82,opacity=.7*alpha)
            if target is not None:
                pts=[]
                for i in range(18):
                    u=i/17;x,y=lerp(origin,target,u)
                    pts.append((x,y-16*math.sin(math.pi*u)))
                canvas.line(pts,'#A772C8',1.5,54,.28*alpha)
    for cue in _impact_cues(state):
        ef=cue.get('frame',cue.get('impact_frame'))
        if ef is None:continue
        age=frame-float(ef)
        if not 0<=age<7:continue
        p=cue.get('point',cue.get('position',cue.get('anchor')))
        if p is None:continue
        kind=cue.get('kind',cue.get('id','impact'))
        if kind in ('clock','clock_hit','clock_bong','BONG') or 'clock' in str(kind):
            # BONG uses a round sound ring and three stars. The center stays
            # empty so the actual clock/head contact is never hidden.
            _arc(canvas,p[0]+8,p[1],35+age*6,27+age*5,-1.22,1.22,'#F8DA91',1.8,111,clamp((7-age)/7)*.72)
            continue
        if kind in ('mirror','glass','mirror_break') or 'mirror' in str(kind):
            color='#DEEBF0';radius=20
        elif 'chain' in str(kind):color='#D7BDE9';radius=17
        else:color='#FFF0C6';radius=15
        strength=clamp((6-age)/6)
        # Never place a solid bright shape over the contact anchor.
        for j in range(5):
            a=-2.5+j*1.07
            begin=radius+age*2;end=begin+13+age*2
            canvas.line([(p[0]+math.cos(a)*begin,p[1]+math.sin(a)*begin),
                         (p[0]+math.cos(a)*end,p[1]+math.sin(a)*end)],
                        color,2.2,110+j*.001,strength*.74)
    clock=_state(state,'clock')
    if clock:
        age=_age(frame,clock)
        # Stars follow the head reaction after impact, rather than the flying
        # clock. Clock remains a distinct physical body falling separately.
        if 3<=age<25:
            pose=_actor_pose(state,'distraction')
            if pose.get('head'):
                hx,hy=pose['head'];alpha=clamp((25-age)/9)
                for j in range(3):
                    theta=j*math.tau/3+age*.065
                    star(canvas,hx+math.cos(theta)*42,hy-39+math.sin(theta)*11,
                         4.5,'#EFCD71',109,alpha*.8)
