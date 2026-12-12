"""EP02: newly authored episode choreography, layered over the approved V1.
No external episode code or reference video pixels. World anchors use V1 Stage.
"""
import math, random, json
from copy import deepcopy
from canvas import Canvas, TransformCanvas
import motion as m
from stage import Stage as V1Stage, _linear_keys, _smooth_keys, _mix
from props import draw_door
import temptations as art

PROGRESS=[(0,0),(51,3.05),(60,3.25),(78,3.25),(96,4.3),(204,10.7),
(217,11.45),(266,11.45),(318,14.85),(390,19.15),(402,19.45),(432,18.1),
(450,18.1),(540,23.5),(570,25.2),(612,25.2),(660,28.1),(696,30.25),
(714,30.25),(780,34.2),(850,38.35),(870,38.45),(972,38.45),(996,39.95),
(1090,45.25),(1106,45.25)]
# Only the progress injection is new: preserve the original gait body exactly.
V1_PROGRESS=m.root_progress
def progress_r02(f): return _linear_keys(f,PROGRESS)
def hermite(f,a,b,x,y,da,db):
    t=m.clamp((f-a)/(b-a));h=b-a
    return (2*t**3-3*t*t+1)*x+(t**3-2*t*t+t)*h*da+(-2*t**3+3*t*t)*y+(t**3-t*t)*h*db
def progress(f):
    # R03: remove only the scripted negative world travel and fractional
    # pause at the door. Match old positions and velocities at the joins.
    if 384<f<500:
        if f<390:return hermite(f,384,390,progress_r02(384),19.,(19.15-14.85)/72,0.)
        if f<=418:return 19.
        return hermite(f,418,500,19.,progress_r02(500),0.,.06)
    if 675<f<756:
        d1=(30.25-28.1)/36;d2=(34.2-30.25)/66
        if f<694:return hermite(f,675,694,progress_r02(675),30.,d1,0.)
        if f<=706:return 30.
        return hermite(f,706,756,30.,progress_r02(756),0.,d2)
    return progress_r02(f)
def smooth(f,a,b): return m.smooth((f-a)/max(1,b-a))
def ramp(f,a,b,c,d): return smooth(f,a,b)*(1-smooth(f,c,d))
def pk(f,keys): return _smooth_keys(f,keys)
def gait(f,s,q=None,scale=1):
    # offset cancels the original V1 frame-dependent progress. No global patch.
    return m.gait_pose(f,s,offset=(progress(f) if q is None else q)-V1_PROGRESS(f),scale=scale)
def block5(f): return smooth(f,0,20)*(1-smooth(f,68,78))
def hinge(f): return smooth(f,135,183)*(1-smooth(f,235,266))
def gap(f): return smooth(f,780,810)*(1-pk(f,[(910,0),(927,.12),(940,.32),(948,.40),(965,.93),(972,1)]))
def active(f,k):
    return not ((k==5 and f<78) or (k in (13,14) and 135<=f<266) or (k in (40,41,42) and 780<=f<972))

class EpisodeStage(V1Stage):
    def __init__(self,f):
        super().__init__(f,progress(f))
        self._projection_back_lift=80*smooth(f,996,1070)/self.camera()["zoom"]
        z=self.camera()["zoom"]; w=smooth(f,1040,1080)
        self._projection_front_offset=(32*w/z,-17*w/z)
    def camera(self,frame=None):
        f=self.frame if frame is None else frame
        z=pk(f,[(0,1.04),(70,1.23),(102,1.05),(190,1.07),(235,1.25),(266,1.35),
        (320,1.0),(370,1.02),(402,1.2),(432,1.12),(480,1.0),(550,1.15),
        (585,1.30),(630,1.0),(685,1.08),(735,1.0),(810,.89),(870,1.02),
        (925,1.48),(960,1.61),(980,1.16),(1040,.94),(1080,.78),(1106,.78)])
        # Maintain the V1 leading figure's position, retain room to see the obstacle.
        dx=pk(f,[(0,12),(235,53),(266,75),(402,65),(585,80),(810,-10),
        (870,10),(925,132),(960,166),(996,20),(1080,23),(1106,23)])
        dy=pk(f,[(0,0),(235,40),(402,28),(585,35),(810,0),(960,80),(1080,18),(1106,18)])
        return dict(zoom=z,cx=540.,cy=1160.,dx=dx,dy=dy,shake_x=0.,shake_y=0.)
    def _draw_step(self,c,k):
        if active(self.frame,k):
            super()._draw_step(c,k)
            return
        bl,br,fr,fl=self.tread(k)
        # A genuine visible recess: dark bed below tread, side wall and rails.
        drop=54 if k==5 else 86
        deep=lambda p:m.add(p,(0,drop))
        c.polygon([bl,br,deep(fr),deep(fl)],'#0a1019',layer=-44.8)
        c.polygon([bl,fl,deep(fl),deep(bl)],'#303444',layer=-44.7)
        c.polygon([deep(bl),deep(br),deep(fr),deep(fl)],'#111824',layer=-44.6)
        c.line([deep(bl),deep(br)],'#554b64',3,layer=-44.5)
        c.line([deep(fl),deep(fr)],'#665a78',3,layer=-44.5)
        c.line([fl,deep(fl)],'#80788b',1.5,layer=-44.4)
    def _draw_landing(self,c):
        super()._draw_landing(c)
        w=smooth(self.frame,955,1090)
        if w:
            bl,br,fr,fl=self.tread(self.world_top_step)
            c.glow(bl[0]+220,bl[1]-160,510,'#eed6a2',.13*w,layer=-28)
            c.ellipse(bl[0]+190,fl[1]-35,180,17,'#efd7b0',opacity=.09*w,layer=-25)

def transform_for(f,s,first):
    if first==5: return (30*block5(f),-103*block5(f),0,(0,0))
    if first==13: return (0,0,-math.radians(77)*hinge(f),s.tread(13)[0])
    return (150*gap(f),-55*gap(f),0,(0,0))
def transform_point(p,xf):
    dx,dy,a,pivot=xf
    x,y=m.sub(p,pivot);co,si=math.cos(a),math.sin(a)
    return (pivot[0]+co*x-si*y+dx,pivot[1]+si*x+co*y+dy)
def module_canvas(c,xf):
    dx,dy,a,pivot=xf
    shift=transform_point((0,0),xf)
    return TransformCanvas(c,*shift,angle=a,layer=87)
def module_anchor(f,s,first,lane=.45,offset=(0,0)):
    return transform_point(m.add(s.foot(first,lane),offset),transform_for(f,s,first))
def ring(f,s):
    return module_anchor(f,s,40,.38,(0,-27))
def handle(f,s):
    return module_anchor(f,s,42,.1,(20,-153))
def rock(f,s):
    if f<=402:
        q=pk(f,[(369,23.7),(385,22.5),(402,21.0),(419,19.3),(432,17.3)])
        x,y=s.foot(q,.52)
        return (x,y-45-16*abs(math.sin((f-369)*.30))-75*ramp(f,385,402,402,417))
    # Same rock and same contact at F402; guide it down the near face,
    # away from the hero's planted feet. It exits by gravity, not a backward roll.
    x,y=rock(402,s);u=m.clamp((f-402)/43)
    return (x+110*u+24*math.sin(math.pi*u),y+110*u+1040*u*u)
def door_origin(s): return m.add(s.foot(32,0.05),(24,-8))
def door_close(f): return smooth(f,684,700)
def door_target(f,s):
    x,y=door_origin(s);close=door_close(f)
    # Exact point on the V1 hinged leaf, closer to its hinge so the hero
    # pushes forward rather than reaching behind his head.
    leaf=-178*math.cos(close*math.pi);skew=24*math.sin(math.pi*close)+16*(1-close)
    return (x+.69*(-91+leaf*.44),y+.69*(-205+skew*.24))
def feet(p,s,k,lane=.5):
    # Explicit integer support anchors, only for interaction clips.
    m.set_foot(p,'near',s.foot(k,lane),1)
    m.set_foot(p,'far',s.foot(k+1,lane),1)
def shape(p,hip_delta=(0,0),lean=0):
    p=deepcopy(p)
    p['hip']=m.add(p['hip'],hip_delta)
    for key in ('shoulder','neck','head'):
        p[key]=m.add(p[key],(hip_delta[0]+lean,hip_delta[1]+abs(lean)*.10))
    for side in ('near','far'):
        p[side+'_knee']=m.leg_knee(p['hip'],p[side+'_ankle'])
    return p
def hands(p,t1,t2):
    m.set_arm(p,'near',t1,-1)
    m.set_arm(p,'far',t2,1)
    return p
def reach(p,target,limit=155):
    # Avoid overstretch: move shoulders toward a reachable grip, then solve.
    dx,dy=m.sub(target,p['shoulder']);d=math.hypot(dx,dy)
    if d>limit:
        delta=(dx*(d-limit)/d,dy*(d-limit)/d)
        for k in ('shoulder','neck','head'):p[k]=m.add(p[k],delta)
    return p
def brace(f,s,p,k,w,lean,drop,t1,t2):
    b=shape(p,(-8,drop),lean)
    feet(b,s,k)
    reach(b,t1)
    hands(b,t1,t2)
    p=m.blend_pose(p,b,w)
    # Both anchored at full weight. Transition uses original pose blend.
    return p
def tread_contact(s,k,lane=.43,along=.65):
    # Same point of the same physical V1 tread, even during camera travel.
    bl,br,fr,fl=s.tread(k)
    return m.mix(m.mix(bl,fl,lane),m.mix(br,fr,lane),along)
def gait_contacts(s,q,projected=True):
    k=math.floor(q);u=q-k
    t=m.smooth(m.clamp((u-.12)/.76))
    foot=(lambda x:tread_contact(s,x)) if projected else (lambda x:s.foot(x))
    a=foot(k);b=foot(k+2);planted=foot(k+1)
    mobile=m.add(m.mix(a,b,t),(0,-52*math.sin(math.pi*t)))
    near,far=(mobile,planted) if k%2==0 else (planted,mobile)
    return {'near':near,'far':far}
def adjust_feet(p,targets,weight):
    # Preserve the V1 swing silhouette and straightness of the planted leg.
    for side in ('near','far'):
        delta=m.mul(m.sub(targets[side],p[side+'_foot']),weight)
        for key in ('foot','ankle','toe'):
            p[side+'_'+key]=m.add(p[side+'_'+key],delta)
        p[side+'_knee']=m.add(p[side+'_knee'],m.mul(delta,.51))
    return p
def forward_target(p,target,limit=151):
    # A new interaction must not stretch the original arms or reach backwards.
    sh=p['shoulder'];dx,dy=m.sub(target,sh);dx=max(5.,dx)
    d=math.hypot(dx,dy)
    if d>limit:dx*=limit/d;dy*=limit/d
    return m.add(sh,(dx,dy))
def _hero_r03(f,s):
    p=gait(f,s)
    if 384<=f<=500:
        w=ramp(f,384,390,480,500)
        adjust_feet(p,gait_contacts(s,progress(f)),w)
    if 675<=f<=756:
        w=ramp(f,675,684,744,756)
        adjust_feet(p,gait_contacts(s,progress(f)),w)
    if 51<=f<=95:
        a=module_anchor(f,s,5,.50,(-16,-16))
        b=module_anchor(f,s,5,.15,(-10,-9))
        p=brace(f,s,p,3,ramp(f,51,68,78,95),20,47,a,b)
    if 205<=f<=285:
        a=module_anchor(f,s,13,.5,(28,-55))
        b=module_anchor(f,s,13,.18,(24,-65))
        p=brace(f,s,p,11,ramp(f,205,235,266,285),36,20,a,b)
    if 389<=f<=443:
        # The preferred F360..388 gait runs into a stable split stance:
        # far foot remains on 19, near foot stays on 20. No step back.
        w=ramp(f,389,402,416,443)
        b=shape(p,(9*w,29*w),18*w)
        # Rock reaches forearm at F402, then is deflected down the near wall.
        aim=rock(min(f,406),s)
        t1=forward_target(b,m.add(aim,(-43,-9)))
        t2=forward_target(b,m.add(aim,(-36,-31)))
        hands(b,t1,t2)
        p=m.blend_pose(p,b,w)
        # Shape modifies only the torso/limbs; original stance contacts remain.
    if 550<=f<=636:
        t1=m.add(p['shoulder'],(112,62));t2=m.add(t1,(-19,15))
        b=shape(p,(-16,24),-25);feet(b,s,25)
        t1=m.add(b['shoulder'],(120,49));t2=m.add(t1,(-30,14))
        if f>=605:
            t=smooth(f,605,612);t1=m.mix(t1,m.add(b['shoulder'],(-5,40)),t);t2=m.mix(t2,m.add(b['shoulder'],(15,58)),t)
        hands(b,t1,t2)
        p=m.blend_pose(p,b,ramp(f,550,570,612,636))
    if 675<=f<=713:
        # Walk into the interaction, finish forward step, stand on 30/31.
        # Never assign a different pair of feet when blending the upper body.
        w=ramp(f,675,684,700,713);b=deepcopy(p)
        for key in ('shoulder','neck','head'):b[key]=m.add(b[key],(8*w,0))
        a=forward_target(b,door_target(f,s))
        m.set_arm(b,'near',a,-1)
        p=m.blend_pose(p,b,w)
    if 870<=f<=994:
        b=shape(p,(-21,33),-58);feet(b,s,38)
        if f<889: a=m.mix(m.add(b['shoulder'],(-10,26)),m.add(b['shoulder'],(111,-18)),smooth(f,870,889))
        elif f<910: a=m.add(b['shoulder'],(105,62))
        else:
            pull=math.sin(math.pi*smooth(f,910,927))*.2 + pk(f,[(910,0),(921,0),(927,1),(937,.25),(948,1),(960,.8),(972,1),(978,0)])
            a=m.add(b['shoulder'],(128-60*pull,30+38*pull))
        hands(b,a,m.add(a,(-28,14)))
        p=m.blend_pose(p,b,ramp(f,870,882,978,994))
    if 770<=f<=882:
        # Preserve phase/speed of V1 locomotion. Lock planted feet to tread
        # geometry; the swing from step 38 toward missing step 40 is withheld.
        q=min(progress(f),38.)
        w=ramp(f,770,780,878,882)
        proj=1-smooth(f,833,844)
        normal=gait_contacts(s,q,False);actual=gait_contacts(s,q,True)
        contacts={side:m.mix(normal[side],actual[side],proj) for side in normal}
        adjust_feet(p,contacts,w)
    if f>=1078:
        b=gait(1090,s,q=45.25)
        feet(b,s,46)
        p=m.blend_pose(p,b,smooth(f,1078,1090))
    return p

def hero(f,s):
    return art.gaze_pose(f,_hero_r03(f,s))

ENEMY=[(0,6.2),(20,6.2),(78,8.0),(135,14.8),(183,15.5),(266,17.2),
(318,23.1),(369,23.7),(432,25.8),(540,28.3),(570,29.1),(605,29.1),
(660,33.6),(735,37.5),(780,43.2),(810,43.5),(972,43.5),(990,44.5),(1106,47.2)]
def antagonist(f,s):
    q=_linear_keys(f,ENEMY);p=gait(f,s,q=q,scale=.96)
    p=m.move_pose(p,(-15,-61))
    if 0<=f<=32:
        a=module_anchor(f,s,5,.05,(30,-12))
        b=deepcopy(p);reach(b,a);m.set_arm(b,'near',a,1)
        p=m.blend_pose(p,b,1-smooth(f,20,32))
    if 135<=f<=198:
        a=module_anchor(f,s,14,.1,(0,-36));b=deepcopy(p);reach(b,a);m.set_arm(b,'far',a,1)
        p=m.blend_pose(p,b,ramp(f,135,150,183,198))
    if 351<=f<=380:
        a=m.add(rock(f,s), (35,-15)) if f>=369 else m.add(s.foot(23.7), (35,-60))
        b=deepcopy(p);reach(b,a);m.set_arm(b,'near',a,1)
        p=m.blend_pose(p,b,ramp(f,351,369,369,380))
    if 540<=f<=621:
        b=shape(p,(7,19),-25);a=m.add(b['shoulder'],(-116,66));hands(b,a,m.add(a,(25,12)))
        p=m.blend_pose(p,b,ramp(f,540,550,605,621))
    if 780<=f<=990:
        b=shape(p,(10,24),-25);a=handle(f,s);reach(b,a);hands(b,a,m.add(a,(15,0)))
        p=m.blend_pose(p,b,ramp(f,780,810,972,990))
    return p

def draw_module(c,s,f,first,count):
    xf=transform_for(f,s,first);mc=module_canvas(c,xf)
    for k in range(first,first+count):
        bl,br,fr,fl=s.tread(k)
        mc.polygon([fl,fr,m.add(fr,(0,48)),m.add(fl,(0,48))],'#252833','#10151f',1.8,layer=-45.1)
        V1Stage._draw_step(s,mc,k)
    if first==13:
        x,y=s.tread(13)[0];c.circle(x,y,9,'#9c9197','#26252f',2,layer=45)
    if first==40:
        x,y=ring(f,s);c.circle(x,y,10,'#343747','#a8a1b6',3,layer=45)
        c.circle(x,y,5,'#101520',layer=45.1)
        a=module_anchor(f,s,42,.1,(20,-9));b=handle(f,s)
        c.line([a,b],'#272b39',8,layer=45.0);c.line([a,b],'#8a8294',4,layer=45.1)
        c.line([m.add(b,(-15,0)),m.add(b,(23,0))],'#b5a3c9',9,layer=45.2)
def draw_rock(c,f,s):
    if not 351<=f<=445:return
    x,y=rock(max(369,f),s);ang=-(max(369,f)-369)*.105
    pts=[(math.cos(ang+i*math.tau/9)*r,math.sin(ang+i*math.tau/9)*r) for i,r in enumerate([47,54,46,52,50,47,53,49,51])]
    pts=[(x+a,y+b) for a,b in pts]
    c.ellipse(x+3,y+47,40,10,'#0a0c12',opacity=.48,layer=40)
    c.polygon(pts,'#4d4c58','#131720',3,layer=48)
    for i in range(0,9,2):
        c.polygon([(x-9,y-12),pts[i],pts[(i+1)%9]],['#6b6876','#3d3e4c','#77737f'][i%3],layer=48.1)
    c.line([pts[0],(x-9,y-12),pts[4]],'#272b39',1.4,layer=48.2)
def cable(c,a,b,tension=0,layer=66):
    dx,dy=m.sub(b,a);d=math.hypot(dx,dy)
    sag=min(48,d*.19)*(1-tension)
    pts=[(a[0]+dx*i/22,a[1]+dy*i/22+sag*4*(i/22)*(1-i/22)) for i in range(23)]
    c.line(pts,'#271c39',7,layer=layer)
    c.line(pts,'#b49bcf',3.3,layer=layer+.1)
    c.line(pts,'#e5d2f5',.9,layer=layer+.2,opacity=.7)
def hook(c,at,angle=0):
    x,y=at;pts=[m.rotate(m.add(at,p),angle,at) for p in [(-8,0),(-2,6),(6,5),(9,-2),(6,-8)]]
    c.line(pts,'#171722',8,layer=68)
    c.line(pts,'#c9c1d1',4,layer=68.1)
def draw_cable(c,f,s,h,e):
    if 550<=f<570:
        a=e['near_hand']; dest=hero(570,s)['near_hand'];t=smooth(f,550,570)
        b=m.add(m.mix(a,dest,t),(0,-38*math.sin(math.pi*t)))
        cable(c,a,b,.6);hook(c,b,110*t)
    elif 570<=f<612:
        a=h['near_hand'];b=e['near_hand']
        if f>605:b=m.mix(b,m.add(h['shoulder'],(-12,44)),smooth(f,605,612))
        cable(c,a,b,ramp(f,570,585,605,612));hook(c,a)
    elif 612<=f<889 or 978<=f<=1090:
        x,y=m.add(h['shoulder'],(-17,43));op=1-smooth(f,870,889) if f<889 else smooth(f,978,986)
        for i in range(3):
            c.ellipse(x-3+i*3,y+i*4,16+i*2,28,'#44344d','#c8addf',2.3,layer=64+i*.01,opacity=op)
        hook(c,(x+17,y+21))
    elif 889<=f<901:
        a=h['near_hand'];target=ring(f,s);t=smooth(f,889,901)
        b=m.add(m.mix(a,target,t),(0,-70*math.sin(math.pi*t)))
        cable(c,a,b,.3);hook(c,b,200*t)
    elif 901<=f<978:
        a=h['near_hand'];b=ring(f,s)
        cable(c,a,b,smooth(f,901,910));hook(c,b)
def draw_shortcut(c,f,s):
    if not 666<=f<=773:return
    x,y=door_origin(s);close=door_close(f)
    tc=TransformCanvas(c,x,y,scale=.69,layer=33)
    draw_door(tc,f,closed=close)
    # Replace the party opening, preserving V1 door frame and projected leaf.
    tc.rect(-91,-407,173,396,'#221a36',layer=.60)
    for i in range(6):
        yy=-370+i*54;xx=-63+i*21
        tc.polygon([(xx,yy),(xx+65,yy),(xx+58,yy+18),(xx-7,yy+18)],'#766b87',layer=.61)
        tc.line([(xx,yy),(xx+65,yy)],'#c1aecf',2,layer=.62)
    tc.line([(-55,-343),(46,-182),(46,-149)],'#c4a1df',6,layer=.64)
    tc.line([(25,-171),(46,-149),(62,-173)],'#c4a1df',6,layer=.64)
    c.text(x,y-318,'SHORTCUT',28,'#ece0f7',stroke='#0c1019',stroke_width=2,layer=150)
def spark(c,s,f,at,event,col):
    age=f-event
    if not 0<=age<=11:return
    x,y=at;fade=1-age/12
    c.glow(x,y,62+age*4,col,.22*fade,layer=55)
    for i in range(8):
        ang=i*math.tau/8+.17; r=12+age*(2+i%3)
        a=(x+math.cos(ang)*r,y+math.sin(ang)*r)
        b=(x+math.cos(ang)*(r+13*fade),y+math.sin(ang)*(r+13*fade))
        c.line([a,b],col,2.3,layer=56,opacity=fade*.7)

def assemble_canvas(f):
    s=EpisodeStage(f);c=Canvas(s.camera());s.draw(c)
    # Keep V1 palette, add restrained local lighting and foreground falloff.
    for j in range(45):
        y=1370+j*13
        c.emit('poly',-10,.22*((j+.5)/45)**1.3,points=[(-2,y),(1082,y),(1082,y+13.1),(-2,y+13.1)],color='#000208')
    for first,n in [(5,1),(13,2),(40,3)]:
        if not active(f,first):
            draw_module(c,s,f,first,n)
            x,y=module_anchor(f,s,first)
            c.glow(x,y-15,116,'#9672be',.12,layer=43)
    art.draw_comfort(c,f,s,module_anchor(f,s,5,.17,(0,0)))
    art.draw_feed(c,f,s,module_anchor(f,s,13,.23,(16,-10)),hinge(f))
    art.draw_gold(c,f,s,rock)
    art.draw_food(c,f,s)
    art.draw_portal(c,f,s,door_origin(s),door_close(f))
    art.draw_exit(c,f,s)
    art.draw_summit(c,f,s)
    h=hero(f,s);e=antagonist(f,s)
    art.draw_approval(c,f,s,h,e)
    draw_cable(c,f,s,h,e)
    # Draw the exact approved character ink, not a new rig.
    m._draw_actor(c,e,'distraction',layer=60,opacity=1-smooth(f,996,1040),label='RESISTANCE',label_offset=(0,-85))
    # Label moves only in presentation space, never changing character pose.
    av=max(ramp(f,161,181,250,266),ramp(f,449,465,540,562),ramp(f,790,810,974,995))
    dv=ramp(f,666,680,720,750)
    m._draw_actor(c,h,'hero',layer=70,label='DISCIPLINE',label_offset=(-105*av-55*dv,-82-32*av-28*dv))
    for ef,step in [(78,5),(266,13),(972,40)]:
        spark(c,s,f,s.foot(step),ef,'#f2d7af')
    spark(c,s,f,m.add(rock(402,s),(-40,-12)),402,'#ffdc8e')
    # Reuse V1 label size, clamp only labels whose head is actually on-screen.
    names=[q for q in c.commands if q['kind']=='text' and q['text'] in ('DISCIPLINE','RESISTANCE','SHORTCUT')]
    names.sort(key=lambda q:q['text']!='DISCIPLINE');placed=[]
    for q in names:
        half=len(q['text'])*q['size']*.31
        if -20<q['x']<1100 and 0<q['y']<1920:
            q['x']=max(half+16,min(1080-half-16,q['x']))
            q['y']=max(32,min(1885,q['y']))
            for dx,dy,w in placed:
                if abs(q['x']-dx)<half+w+8 and abs(q['y']-dy)<42:q['y']=max(32,dy-48)
        placed.append((q['x'],q['y'],half))
    if f>=1090:c.overlay('#000000',smooth(f,1090,1106))
    return c,{'hero_pose':h,'resistance_pose':e,'progress':progress(f)}

