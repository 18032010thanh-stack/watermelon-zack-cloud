"""R06 two-shot cinematic 2.5D director, independent native geometry.
Proof A: frames 174..338, symbolic first loss / actor in foreground.
Proof B: frames 841..1020, final launch at original beat frame 882.
Coordinates are original art, not traced source pixels.
"""
from planar import *
import story as legacy
from native_fx import *
from functools import lru_cache
GROUND=842
T=294
ROCKET_LENGTH=442.
HERO_SCALE=1.51
A_SCALE=.61
LAUNCH=882
A_RANGE=(174,339)
B_RANGE=(841,1021)
# Explicit cubic Hermite keys. Velocity is continuous through path changes.
def hermite_track(keys,t):
    if t<=keys[0][0]:return tuple(keys[0][1])
    if t>=keys[-1][0]:return tuple(keys[-1][1])
    j=next(i for i in range(len(keys)-1) if keys[i][0]<=t<keys[i+1][0])
    ta,a=keys[j];tb,b=keys[j+1];dt=tb-ta;u=(t-ta)/dt
    m0=tuple((keys[min(j+1,len(keys)-1)][1][k]-keys[max(j-1,0)][1][k])/(keys[min(j+1,len(keys)-1)][0]-keys[max(j-1,0)][0]) for k in range(len(a)))
    m1=tuple((keys[min(j+2,len(keys)-1)][1][k]-keys[j][1][k])/(keys[min(j+2,len(keys)-1)][0]-keys[j][0]) for k in range(len(a)))
    return tuple((2*u**3-3*u*u+1)*x+(u**3-2*u*u+u)*dt*v+(-2*u**3+3*u*u)*y+(u**3-u*u)*dt*w for x,y,v,w in zip(a,b,m0,m1))
PATH_A=[
(118,(255,GROUND-ROCKET_LENGTH*A_SCALE/2-12)),(146,(257,582)),(174,(285,445)),(203,(365,260)),(226,(459,240)),(249,(550,348)),(270,(551,505)),(294,(455,685)),(302,(427,745))]
CAM_A=[
(174,(330,515,.98)),(203,(393,425,1.00)),(226,(467,404,.99)),(249,(517,480,1.02)),(270,(500,594,1.07)),(286,(432,650,1.13)),(294,(412,654,1.17)),(308,(412,654,1.17)),(338,(405,654,1.17))]
@lru_cache(maxsize=1000)
def failure_state(f):
    if f<118 or f>=T:return None
    x,y=hermite_track(PATH_A,f)
    prev=hermite_track(PATH_A,max(118,f-.25));nex=hermite_track(PATH_A,f+.25)
    vx,vy=nex[0]-prev[0],nex[1]-prev[1]
    angle=math.atan2(vx,-vy) if abs(vx)+abs(vy)>1e-7 else 0.
    nozzle=transform((0,ROCKET_LENGTH/2),x,y,A_SCALE,angle)
    tip=transform((0,-ROCKET_LENGTH/2),x,y,A_SCALE,angle)
    return dict(center=(x,y),nozzle=nozzle,tip=tip,angle=angle,scale=A_SCALE,thrust=max(0.,1.-smooth((f-264)/17)),near_ground=f<135)
IMPACT=failure_state(T-1)["tip"]
@lru_cache(maxsize=1000)
def hero_state(f):
    age=max(0,(f-LAUNCH)/30.);t=max(0,age-.18)
    lift=46*t*t+5.5*t*t*t
    x=392+5.8*t*t
    y=GROUND-18-lift
    a=math.atan2(11.6*t,max(1,92*t+16.5*t*t))*.62*smooth(t/.85)
    center=transform((0,-ROCKET_LENGTH/2),x,y,HERO_SCALE,a)
    tip=transform((0,-ROCKET_LENGTH),x,y,HERO_SCALE,a)
    return dict(center=center,nozzle=(x,y),tip=tip,angle=a,scale=HERO_SCALE,thrust=(1.18*smooth((f-LAUNCH+1)/5)) if f>=LAUNCH else 0.,near_ground=lift<135)
def camera_a(f):
    x,y,z=hermite_track(CAM_A,f)
    # Transfer attention before impact; retain foreground actor and loss point.
    age=(f-T)/30
    if 0<=age<.32:
        q=math.exp(-age*13);x+=4.6*q*sin(age*63);y+=3.1*q*sin(age*79)
    return View(x,y,z)
def camera_b(f):
    state=hero_state(f)
    lift=GROUND-18-state["nozzle"][1]
    # Native body occupies ~56% of the initial frame. Fit the whole active
    # column and ground-cloud history as the accelerating rocket climbs.
    z0=lerp(1.045,1.105,smooth((f-841)/41))
    z=z0/(1+(lift/2150.)**1.4*3.05)**.74
    z=min(z,823/(ROCKET_LENGTH*HERO_SCALE+lift+8))
    gy=lerp(993,1034,smooth(lift/1450))
    x=360+(state["nozzle"][0]-392)*.48
    y=GROUND-(gy-H/2)/z
    return View(x,y,z)
def depth_shift(groups,dx,dy=0.):
    # Explicit near-plane projection. Reflections are transformed with their
    # source group; sky and fixed screen typography do not move.
    for b in groups:
        if isinstance(b,Batch):b.v=[(x+dx,y-dy,z) for x,y,z in b.v]
        elif isinstance(b,Puffs):b.cards=[(x+dx,y+dy,rx,ry,c,a,s,ang) for x,y,rx,ry,c,a,s,ang in b.cards]
def stage(pic,hero=False,f=0):
    legacy.city(pic)
    v=pic.view;left,top,right,bottom=v.bounds
    # Additional native gradients above old skyline. Richer violet atmosphere,
    # varied city profiles, small practical lights, horizon haze.
    haze=pic.batch("Industrial / distant luminous atmospheric haze",24)
    haze.radial(365+(v.x-360)*.38,GROUND-158+(v.y-640)*.18,600,205,(109,98,142),.135,8,50)
    haze.radial(565+(v.x-360)*.40,GROUND-162,240,71,(177,151,131),.07,6,32)
    # Visible long industrial sheds with doors, subtle painted metal panels.
    distant=pic.batch("Industrial / distant sheds and loading docks",25)
    for i,(xx,ww,hh) in enumerate([(-240,270,78),(36,133,53),(555,155,64),(726,205,90)]):
        xx+=(v.x-360)*.24;yy=GROUND-106
        distant.quad(xx,yy-hh,ww,hh,(35,40,52),(16,20,29))
        distant.poly([(xx-6,yy-hh),(xx+ww*.16,yy-hh-16),(xx+ww*.85,yy-hh-16),(xx+ww+5,yy-hh)],rgba((53,57,70)))
        for j in range(int(ww//33)):
            px=xx+8+j*33;distant.quad(px,yy-31,22,26,(16,20,28),(28,32,39))
            for k in range(4):distant.line((px+1,yy-29+k*6),(px+21,yy-29+k*6),.55,(62,66,76),.75,False)
            distant.quad(px+1,yy-40,7,2,(129,117,88),alpha=.62)
    # Perspective linework on wet apron, sparse enough not to distract.
    apron=pic.batch("Apron / perspective paving, surface seams",33)
    if bottom>GROUND:
        vp=(360,GROUND-133)
        for x in range(-1300,1700,145):
            end=(x,GROUND+670)
            p=xy(vp,end,(GROUND-vp[1])/(end[1]-vp[1]))
            apron.line(p,end,.58,(43,51,67),.12,False)
        for d in (18,41,76,134,225,367,585):
            apron.line((left-50,GROUND+d),(right+50,GROUND+d),.7,(45,52,69),.16,False)
        apron.radial(394,GROUND+98,265,125,(90,102,124),.10,7,44)
    legacy.gantry(pic,smooth((f-855)/22) if hero else 1.)
    legacy.equipment(pic,1.,int(f/5))
    detail=pic.batch("Industrial / steel catwalk steps, cables, platform",57)
    # Stairs and diagonal truss subdivisions create actual readable silhouettes.
    for level in range(6):
        ya=GROUND-52-level*87;xa=84;xb=166
        detail.line((xa,ya),(xb,ya-55),1.3,(123,132,146),.87,False)
        detail.line((xa,ya-12),(xb,ya-67),1.0,(95,106,121),.82,False)
        for i in range(9):
            t=i/8;x=lerp(xa,xb,t);y=lerp(ya,ya-55,t)
            detail.line((x-2,y),(x+7,y),1.8,(118,128,144),.88,False)
    for i in range(5):
        x=188+i*12;y=GROUND-7-(i%2)*3
        detail.quad(x,y-22,10,22,(82,60,40),(34,28,23))
        detail.line((x+2,y-20),(x+2,y-2),.7,(144,111,68),.7,False)
    # Foreground work light posts and pipes, separate depth.
    fore0=len(pic.groups)
    near=pic.batch("Industrial / foreground frame",68)
    # Side frame rather than a hard full-screen border.
    for x in (-75,755):
        near.line((x,GROUND+42),(x,GROUND-470),3.3,(64,77,95),.82,False)
        near.line((x-28,GROUND-470),(x+28,GROUND-470),3.1,(86,99,115),.9,False)
        near.radial(x,GROUND-467,32,24,(202,217,238),.27,6,32)
    depth_shift(pic.groups[fore0:],-(v.x-360)*.12)
    # Keep atmosphere and reflections restrained in the darkest foreground.
    floorveil=pic.batch("Apron / dark soft foreground water",54)
    if bottom>GROUND+10:floorveil.quad(left,GROUND+10,right-left,bottom-GROUND-10,(9,12,21),(3,5,12),alpha=.105)

def paint_rocket(pic,glyph,state,number,layer=63,mirror=True,name="Falcon 1"):
    """Curved planar metal shading, separate sections, dark seams. All
    component contours exist as semantic geometry, not extruded 3D models."""
    x,y=state["nozzle"];s=state["scale"];angle=state["angle"]
    batch=pic.batch(name+" / shaded planar airframe",layer)
    def tr(p):return transform(p,x,y,s,angle)
    def poly(ps,c,a=1):batch.poly([tr(p) for p in ps],rgba(c,a))
    def rect(x0,y0,w,h,c):poly([(x0,y0),(x0+w,y0),(x0+w,y0+h),(x0,y0+h)],c)
    def ln(a,b,w,c,alpha=1):batch.line(tr(a),tr(b),w*s,c,alpha,False)
    # Body profile is deliberately slender. Shared section boundaries support
    # independently movable stage and visible visual-fragment artwork.
    profile=[(-442,0),(-440,3.7),(-436,7.1),(-430,10.3),(-423,13.1),(-415,15.5),(-406,17.4),(-395,18.6),(-382,19.1),(-317,19.1),(-303,20.2),(-31,20.2),(-15,17.7),(-9,12.0),(0,13.2)]
    shade=[(-1.,(79,91,110)),(-.91,(135,147,164)),(-.73,(194,203,215)),(-.43,(232,236,238)),(-.16,(247,247,242)),(.08,(237,239,239)),(.37,(211,218,225)),(.69,(162,177,195)),(.91,(105,122,145)),(1.,(62,75,96))]
    def metal(u,h):
        i=next((j for j in range(len(shade)-1) if shade[j][0]<=u<=shade[j+1][0]),len(shade)-2)
        a,c=shade[i];b,d=shade[i+1]
        col=mix(c,d,(u-a)/(b-a))
        # Slight light falloff near nose, and natural longitudinal tones.
        factor=.96+.04*sin((h+442)*.012+1)
        return tuple(clamp(k*factor,0,255) for k in col)
    # Draw each strip as independent native gradient mesh. Subdivide long
    # vertical sections so reflection and lighting can vary along the body.
    for (ya,ra),(yb,rb) in zip(profile,profile[1:]):
        steps=max(1,math.ceil((yb-ya)/23))
        for j in range(steps):
            t0=j/steps;t1=(j+1)/steps;h0=lerp(ya,yb,t0);h1=lerp(ya,yb,t1);r0=lerp(ra,rb,t0);r1=lerp(ra,rb,t1)
            for (u,_),(v,__) in zip(shade,shade[1:]):
                batch.poly([tr((r0*u,h0)),tr((r0*v,h0)),tr((r1*v,h1)),tr((r1*u,h1))],[rgba(metal(u,h0)),rgba(metal(v,h0)),rgba(metal(v,h1)),rgba(metal(u,h1))])
    for sign in (-1,1):
        for (ya,ra),(yb,rb) in zip(profile,profile[1:]):ln((ra*sign,ya),(rb*sign,yb),.88,(23,30,43),.87)
    # Engineering seams and paint rings, not fictional fins or extra boosters.
    rect(-19.2,-321,38.4,12,(35,41,54))
    rect(-19.4,-308,38.8,2.6,(184,192,203))
    rect(-19.2,-374,38.4,3.4,(159,55,61))
    rect(-20.2,-31,40.4,3,(86,99,118))
    for yy in (-365,-290,-242,-194,-145,-89,-48):
        ln((-19.2,yy),(19.2,yy),.55,(98,113,132),.58)
    ln((15.7,-292),(15.7,-38),.62,(106,121,143),.9)
    ln((-15.9,-294),(-15.9,-36),.58,(248,248,246),.45)
    # Adapter, engine skirt and independently painted access panels.
    poly([(-17.6,-15),(17.6,-15),(12.1,-7),(-12.1,-7)],(86,98,119))
    poly([(-11.8,-8),(11.8,-8),(14,0),(-14,0)],(49,58,74))
    rect(-10.4,-4.4,20.8,2.4,(167,170,174))
    rect(-7.1,-102,13.8,14.6,(173,182,193));ln((-7.1,-102),(6.7,-102),.72,(75,89,110))
    for yy in (-99,-90):ln((-6,yy),(-4.5,yy),.95,(91,107,128))
    for yy in (-281,-204,-127,-58):
        for xx in (-17.8,17.1):rect(xx,yy,.9,2.8,(99,113,135))
    q=tr((0,-235));glyph.text(batch,"FALCON 1",*q,7.2*s,(51,62,77),track=.43*s,maxwidth=35*s,angle=angle)
    q=tr((0,-169));glyph.text(batch,str(number),*q,29*s,(49,56,69),track=.45*s,angle=angle)
    if mirror:pic.reflect(batch,GROUND,.68)
    return batch

def fragments(pic,f,T,state,impact):
    # Same painted panel sections turn into original jagged 2D artwork.
    age=(f-T)/30.
    if not 0<=age<1.40:return
    b=pic.batch("Blast / identifiable torn airframe pieces",67.5);rng=random.Random(613)
    x,y=state["nozzle"];s=state["scale"];angle=state["angle"]
    for j in range(16):
        h=-426+j*26;side=-1 if j%2 else 1
        center=transform((side*8,h+12),x,y,s,angle)
        # Distinct pieces of original painted shell artwork. The large bent
        # panels read as metal instead of identical white confetti dots.
        a=rng.uniform(-pi,pi);spread=ease(age/.74);d=rng.uniform(36,128)
        px=lerp(center[0],impact[0],smooth(age/.18)*.47)+cos(a)*d*spread
        py=lerp(center[1],impact[1],smooth(age/.18)*.44)+sin(a)*d*.67*spread
        if j%3==0:
            settle=smooth((age-.23)/.64);py=lerp(py,GROUND-5-j%4,settle)
        py=min(GROUND-3,py)
        sc=s*(1-.23*smooth(age/1.35));rotang=angle+side*age*(1.25+rng.random()*2.9)
        if j%4==0:
            shape=[(-10,-22),(8,-17),(12,7),(5,20),(-10,12),(-8,-2)]
        elif j%4==1:
            shape=[(-18,-9),(14,-11),(19,-3),(12,11),(-12,8)]
        elif j%4==2:
            shape=[(-9,-15),(8,-12),(11,4),(-2,13),(-10,6)]
        else:
            shape=[(-5,-10),(8,-8),(7,8),(-7,10)]
        p=[transform(v,px,py,sc,rotang) for v in shape]
        col=(195,201,207) if j%4 else (112,128,150)
        opacity=1-smooth((age-1.01)/.39)
        b.poly(p,rgba(col,opacity))
        for v,w in zip(p,p[1:]+p[:1]):b.line(v,w,1.65*sc,(28,34,45),opacity,False)
        b.line(p[0],p[1],1.25*sc,(254,232,195),opacity*.85,False)
        if j%3==0:b.line(p[2],p[3],2.5*sc,(167,65,40),opacity,False)
    pic.reflect(b,GROUND,.29)

def actor_pose(pic,name,x,ground,scale,face,reaction=0.,wave=0.,rim=0.):
    # Reuse original validated lengths, solver and contour drawing conventions.
    # Smooth pose offsets drive the same two-link IK, not a 3D skeleton.
    b=pic.batch(name,70)
    q=clamp(reaction);s=scale
    hip=(x,ground-(53-14*q)*s)
    sh=(x-face*9*q*s,hip[1]-42*s)
    head=(sh[0]-face*3*q*s,sh[1]-(16-3*q)*s)
    feet=[(x-12*s,ground-4.65*s),(x+15*s,ground-4.65*s)]
    hand_rel=[(-13*s,31*s),(16*s,31*s)]
    if face<0:hand_rel=[(-16*s,31*s),(13*s,31*s)]
    protect=[(-20*s,-13*s),(19*s,-14*s)]
    hands=[(sh[0]+lerp(rel[0],pr[0],q),sh[1]+lerp(rel[1],pr[1],q)) for rel,pr in zip(hand_rel,protect)]
    if wave:
        hands[1]=xy(hands[1],(sh[0]+22*s*face,sh[1]-10*s),wave)
    # The straight leg target must remain reachable for every pelvis offset.
    hip=(x,max([hip[1]]+[p[1]-sqrt(max(1,(50.9*s)**2-(p[0]-x)**2)) for p in feet]))
    sh=(x-face*9*q*s,hip[1]-42*s);head=(sh[0]-face*3*q*s,sh[1]-(16-3*q)*s)
    # Hands are shoulder-relative. At extreme poses they remain inside reach.
    def ink(ps,w,col):
        # A narrow amber edge on the blast-facing side, under the dark outline.
        if rim>.01:b.stroke([(xx-face*.95*s,yy-.24*s) for xx,yy in ps],(w+3.15)*s,(255,194,113),clamp(rim*.78))
        b.stroke(ps,(w+2.1)*s,(8,11,17));b.stroke(ps,w*s,col)
    for i,foot in enumerate(feet):
        knee,ankle,err=ik(hip,foot,26*s,25*s,-face);assert err<.15
        ink([hip,knee,ankle,(ankle[0]+face*9*s,ankle[1]+s)],5.2,FAR if i==0 else WHITE)
        pic.audit["limbs"].append({"actor":name,"leg":i,"lengths":[dist(hip,knee),dist(knee,ankle)]})
    for i,target in enumerate(hands):
        elbow,hand,err=ik(sh,target,19*s,18*s,1 if target[0]>=sh[0] else -1)
        assert err<.15,(name,"arm",err,sh,target)
        ink([sh,elbow,hand],5.1,FAR if i==0 else WHITE)
        pic.audit["contacts"].append({"actor":name,"hand":i,"target":target,"actual":hand,"error":err})
        pic.audit["limbs"].append({"actor":name,"arm":i,"lengths":[dist(sh,elbow),dist(elbow,hand)]})
    ink([hip,sh,(head[0],head[1]+8*s)],5.9,WHITE)
    if rim>.01:b.circle(head[0]-face*1.12*s,head[1]-.18*s,12.3*s,12.4*s,(255,207,133),clamp(rim*.88),40)
    b.circle(*head,11.8*s,12*s,(8,11,17),n=40);b.circle(*head,10.6*s,10.8*s,WHITE,n=40)
    pic.reflect(b,ground,.68)
    return head
def crew(pic,f,kind):
    # Shared projection for the actor and its corresponding floor reflection.
    v=pic.view;st=len(pic.groups)
    if kind=="A":
        age=(f-T)/30
        recoil=smooth((f-(T-6))/10)*(1-smooth((f-(T+19))/22))
        delayed=smooth((f-(T-3))/13)*(1-smooth((f-(T+25))/16))
        head=actor_pose(pic,"Elon / foreground reaction",415,881,1.40,-1,recoil,rim=burst_light(age))
        actor_pose(pic,"Technical crew / secondary reaction",563,GROUND,1.00,-1,delayed,rim=burst_light(age)*.52)
    else:
        q=smooth((f-LAUNCH)/12)*(1-smooth((f-LAUNCH-22)/22))
        head=actor_pose(pic,"Elon / launch foreground",248,GROUND+23,1.16,1,q*.44,smooth((f-LAUNCH+16)/18)*(1-smooth((f-LAUNCH-2)/10)))
        actor_pose(pic,"Technical crew / launch observation",575,GROUND+12,1.02,-1,q*.56)
    dx=-(v.x-360)*.13
    depth_shift(pic.groups[st:],dx)
    return (head[0]+dx,head[1])
def titles(pic,glyph,f,kind,head):
    b=pic.batch("Editorial / unobtrusive fixed-screen title",111)
    # Keep the hero art in the dominant value range; compact typography.
    # Titles yield to the actual body and blast. Use a brief readable label,
    # then let the visual action fill the composition rather than colliding
    # with a persistent HUD.
    if kind=="A":
        alpha=1-smooth((f-246)/20)
        if f>=T+19:alpha=smooth((f-(T+19))/10)
    else:
        alpha=1-smooth((f-900)/22)
    if alpha>.002:
        pic.text(b,glyph,"THE FOURTH ATTEMPT",(360,49),15,(178,185,199),track=2.7,maxwidth=435,alpha=alpha)
        if kind=="A":
            pic.text(b,glyph,"FLIGHT 01" if f<T else "FAILED 01",(360,86),25,WHITE,track=2.,maxwidth=460,alpha=alpha)
            if f>=T+19:pic.text(b,glyph,"LOST AFTER LIFTOFF",(360,116),12,(170,176,189),track=1.4,maxwidth=420,alpha=alpha)
        else:
            pic.text(b,glyph,"FLIGHT 04" if f<LAUNCH else "LIFTOFF",(360,86),26,WHITE,track=2.,maxwidth=460,alpha=alpha)
            pic.text(b,glyph,"28 SEPTEMBER 2008",(360,118),12,(170,176,189),track=1.4,alpha=alpha)
        for i in range(4):
            p=pic.view.world((315+i*30,146));z=pic.view.zoom
            col=RED if (kind=="B" and i<3) or (kind=="A" and i==0 and f>=T) else AMBER if i==(3 if kind=="B" else 0) else (53,60,75)
            b.circle(*p,4/z,4/z,col,alpha,n=18)
    if kind=="A" and 319<=f<339:
        s=pic.view.screen(head);cx=clamp(s[0],115,605);cy=max(183,s[1]-40)
        alpha=min(smooth((f-318)/3),smooth((339-f)/4))
        pic.text(b,glyph,"TRY AGAIN.",(cx,cy),23.33,(215,212,210),"AGAIN.",2.,220,alpha,clamp((f-318)/5.4))
def picture(f,glyph):
    kind="A" if A_RANGE[0]<=f<A_RANGE[1] else "B" if B_RANGE[0]<=f<B_RANGE[1] else None
    assert kind,(f,"proof frames only")
    pic=Picture(camera_a(f) if kind=="A" else camera_b(f))
    stage(pic,kind=="B",f)
    if kind=="A":
        state=failure_state(f)
        plume(pic,f,failure_state,118,False)
        if state:
            exhaust(pic,state,f,False)
            paint_rocket(pic,glyph,state,1,63,True,"Flight 01 / active airframe")
        if f>=T:
            explosion(pic,f,T,IMPACT)
            fragments(pic,f,T,failure_state(T-1),IMPACT)
        head=crew(pic,f,"A")
        light_receivers(pic,IMPACT,burst_light((f-T)/30))
        pic.audit["event"]={"shot":"A","impact_frame":T,"impact":IMPACT,"blast_age":(f-T)/30,"foreground_head":head,"rocket":state}
    else:
        state=hero_state(f)
        plume(pic,f,hero_state,LAUNCH,True)
        ground_cloud(pic,f,LAUNCH,392,GROUND,True)
        exhaust(pic,state,f,True)
        paint_rocket(pic,glyph,state,4,66,True,"Flight 04 / hero airframe")
        head=crew(pic,f,"B")
        power=.72*state["thrust"]*max(.12,1-(GROUND-18-state["nozzle"][1])/520)
        light_receivers(pic,(392,GROUND-12),power)
        pic.audit["event"]={"shot":"B","ignition_frame":LAUNCH,"rocket":state,"hero_projected_height":ROCKET_LENGTH*state["scale"]*pic.view.zoom,"ground_cloud_age":(f-LAUNCH)/30,"foreground_head":head}
    titles(pic,glyph,f,kind,head)
    return pic
