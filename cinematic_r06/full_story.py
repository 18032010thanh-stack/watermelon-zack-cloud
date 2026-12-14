"""Continuous 60-second R07 cinematic integration of the R06B proof method.
All artwork is authored planar Blender geometry, native procedural materials
and glyph outlines. No image inputs. First loss is a symbolic dramatic montage.
The second and third failures use distinct staging/engine states, not invented
ground fireballs. Preserve the source-tested control-room and high-five rigs.
"""
from planar import *
import director as d
import story as legacy
from native_fx import *
from functools import lru_cache
G=d.GROUND
AUDIT=False
TIMELINE=[
("SETUP",0,118),("FLIGHT01",118,294),("LOSS01",294,339),
("REPAIR01",339,365),("FLIGHT02",365,530),("REPAIR02",530,561),
("FLIGHT03",561,745),("REPAIR03",745,782),("CONSOLE",782,841),
("HERO_REVEAL",841,882),("HERO_ASCENT",882,1021),("HERO_SKY",1021,1115),
("SEPARATION",1115,1336),("ORBIT",1336,1558),("PAYOFF",1558,1800)]
assert [f for _,a,b in TIMELINE for f in range(a,b)]==list(range(1800))

def make_state(x,y,angle=0.,scale=1.,thrust=0.,part="full",near_ground=False):
    h={"full":442.,"lower":306.,"upper":136.}[part]
    return {"nozzle":(x,y),"center":transform((0,-h/2),x,y,scale,angle),"tip":transform((0,-h),x,y,scale,angle),"scale":scale,"angle":angle,"thrust":thrust,"near_ground":near_ground,"part":part}
# Create the complete authored rocket once, then cut its semantic triangles at
# the shared stage boundary. The same painted body is used on the ground and
# in space, so it doesn't change into an unrelated asset at separation.
def clip_y(poly,bound,keep_greater):
    res=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        va=a[1]>=bound-1e-7 if keep_greater else a[1]<=bound+1e-7
        vb=b[1]>=bound-1e-7 if keep_greater else b[1]<=bound+1e-7
        if va:res.append(a)
        if va!=vb and abs(b[1]-a[1])>1e-8:
            t=(bound-a[1])/(b[1]-a[1]);res.append((lerp(a[0],b[0],t),bound,mix(a[2],b[2],t)))
    return res
@lru_cache(maxsize=12)
def shell_template(glyph,number,part):
    pic=Picture(View());batch=d.paint_rocket(pic,glyph,make_state(0,0),number,mirror=False)
    polygons=[]
    for face in batch.faces:
        poly=[(batch.v[i][0],-batch.v[i][1],batch.c[i]) for i in face]
        if part=="lower":poly=clip_y(poly,-306,True)
        elif part=="upper":poly=clip_y(poly,-306,False)
        if len(poly)>=3:
            polygons.append(tuple((x,y+(306 if part=="upper" else 0),col) for x,y,col in poly))
    return tuple(polygons)
def airframe(pic,glyph,state,number,part="full",mirror=True,layer=66):
    if AUDIT:return
    b=pic.batch("R07 / Flight "+str(number)+" / "+part+" painted semantic shell",layer)
    x,y=state["nozzle"];angle=state["angle"];s=state["scale"]
    for p in shell_template(glyph,number,part):
        b.poly([transform((xx,yy),x,y,s,angle) for xx,yy,c in p],[c for xx,yy,c in p])
    if part=="upper":
        b.poly([transform(p,x,y,s,angle) for p in [(-10,-4),(10,-4),(12,0),(-12,0)]],rgba((81,95,115)))
    if mirror:pic.reflect(b,G,.59)
def title(pic,glyph,label,detail,attempt,alpha=1.,brand=True):
    if alpha<=.001:return
    b=pic.batch("Editorial / stable restrained titles",111)
    if brand:pic.text(b,glyph,"THE FOURTH ATTEMPT",(360,51),15,(181,188,201),track=2.7,maxwidth=435,alpha=alpha)
    pic.text(b,glyph,label,(360,88),25,WHITE,track=1.9,maxwidth=590,alpha=alpha)
    if detail:pic.text(b,glyph,detail,(360,121),12,(180,188,201),track=1.4,maxwidth=550,alpha=alpha)
    for i in range(4):
        p=pic.view.world((315+i*30,149));z=pic.view.zoom
        col=RED if i<attempt-1 or (i==attempt-1 and label.startswith("FAILED")) else (105,200,148) if label=="ORBIT ACHIEVED" and i==3 else AMBER if i==attempt-1 else (53,60,75)
        b.circle(*p,4/z,4/z,col,alpha,n=18)
def say(pic,glyph,text,emphasis,anchor,f,start,end):
    if not start<=f<end:return
    b=pic.batch("Speech / fixed full-width Anton line",110)
    sx,sy=pic.view.screen(anchor);cx=clamp(sx,128,592);cy=clamp(sy-40,190,1130)
    alpha=min(smooth((f-start+1)/3),smooth((end-f)/3.6))
    pic.text(b,glyph,text,(cx,cy),23.33,(215,212,210),emphasis,2,220,alpha,clamp((f-start+1)/5.4))

def stage(pic,f,hero=False,boost=0.):
    if AUDIT:return
    d.stage(pic,hero,f)
    v=pic.view
    left,top,right,bottom=v.bounds
    # Additional grounded practical lighting and machinery, with a clear
    # foreground/middle distance. Use perspective as painted silhouettes.
    lamps=pic.batch("Industrial / floodlight towers and cabling",55)
    beams=pic.batch("Industrial / volumetric-looking planar light cones",27)
    floors=pic.batch("Apron / practical light pools",51)
    for i,x in enumerate((38,646)):
        if x<left-170 or x>right+170:continue
        yy=G-340-i*20
        lamps.line((x,G-3),(x,yy),3.0,(63,77,95),1,False)
        lamps.line((x+2,G-3),(x+2,yy),.9,(114,126,140),.7,False)
        lamps.quad(x-19,yy-8,38,10,(49,60,78),(31,37,49))
        for j in range(4):
            px=x-13.5+j*9
            lamps.radial(px,yy-2,10,8,(208,222,244),.45,5,22)
            lamps.circle(px,yy-2,2.2,2,(248,244,226),n=18)
        lamps.radial(x,yy-1,41,28,(160,185,222),.14,6,36)
        beams.poly([(x-14,yy+3),(x+14,yy+3),(x+115,G-9),(x-115,G-9)],[rgba((179,191,214),.045),rgba((179,191,214),.045),rgba((171,184,204),0),rgba((171,184,204),0)])
        floors.radial(x,G+18,82,53,(163,182,216),.13,6,34)
    pic.reflect(lamps,G,.33)
    # Cart, cable reel, portable cases, pipe banks. Distinct silhouettes and
    # metal gradients replace the homogeneous rows of boxes.
    b=pic.batch("Industrial / cart and pipe equipment detail",58)
    for x,y,w,h,col in [(190,G-5,42,18,(94,102,112)),(585,G-4,58,23,(69,84,98))]:
        b.quad(x,y-h,w,h,mix(col,(180,186,192),.18),mix(col,(21,28,40),.42))
        b.line((x+4,y-h-1),(x+w-4,y-h-1),1.4,(155,165,179))
        for xx in (x+7,x+w-7):
            b.circle(xx,y-1,4.8,4.8,(20,25,34),n=22)
            b.circle(xx,y-1,1.9,1.9,(116,126,142),n=16)
        b.line((x+w-3,y-h),(x+w+4,y-h-17),2.2,(101,112,128))
        b.line((x+w-3,y-h-17),(x+w+9,y-h-17),2.2,(101,112,128))
    for i in range(3):
        x=480+i*9
        b.line((x,G-13),(x,G-45),6.4,(75,89,104),1,False)
        b.line((x-1,G-13),(x-1,G-45),1.3,(135,146,159),.77,False)
        b.line((x-3,G-41),(x+3,G-41),2,(163,114,55),1,False)
    for j in range(4):
        x=144+j*13
        b.quad(x,G-15-j%2*3,10,10,(116,83,45),(54,44,32))
        b.line((x+1,G-14-j%2*3),(x+1,G-6-j%2*3),.8,(181,131,68))
    pic.reflect(b,G,.44)
    # Floor reflections fade down the page and are broken up by a broad
    # soft surface gradient. Preserve source object's actual geometry.
    if bottom>G+12:
        damp=pic.batch("Apron / deep reflection attenuation",49.7)
        damp.quad(left-5,G+10,right-left+10,bottom-G-10,(5,8,15),(2,4,9),alpha=.13)
    if boost>.001:
        glow=pic.batch("Industrial / wide warm atmospheric response",61.5)
        glow.radial(392,G-72,310,170,(255,192,99),.20*boost,7,40)
        glow.radial(392,G+20,270,90,(255,211,130),.20*boost,7,40)

def first_camera(f):
    if f>=174:return d.camera_a(f)
    # Continuous handoff to the already reviewed proof at frame174.
    return View(*d.hermite_track([(0,(358,640,1.03)),(96,(355,640,1.03)),(118,(355,627,1.03)),(146,(340,572,1.02)),(174,(330,515,.98)),(203,(393,425,1.))],f))
def first_controller(pic,f):
    if AUDIT:return
    cab=pic.batch("Elon / launch controller pedestal",69)
    gy=881
    cab.quad(365,gy-100,31,91,(71,82,96),(29,39,52))
    cab.quad(360,gy-105,41,7,(100,115,129),(58,69,81))
    cab.quad(368,gy-91,24,16,(14,24,30))
    cab.circle(383,gy-102,2.8,2.8,(208,72,58) if f<103 else (115,213,146),n=24)
    cab.line((370,gy-9),(391,gy-9),3.3,(104,117,131))
    pic.reflect(cab,gy,.49)
def first_trail_state(f):
    s=d.failure_state(f)
    if s is not None and f>=270:return dict(s,thrust=max(s["thrust"],.12*(1-.56*smooth((f-270)/24))))
    return s
def first_scene(f,glyph):
    pic=Picture(first_camera(f));age=(f-d.T)/30
    stage(pic,f,False,burst_light(age) if f>=d.T else .1 if f>=118 else 0)
    start_control=len(pic.groups);first_controller(pic,f)
    d.depth_shift(pic.groups[start_control:],-(pic.view.x-360)*.13)
    if f<118:
        state=d.failure_state(118)
        airframe(pic,glyph,state,1)
        # A foreground operator checks a real pad-mounted control pedestal
        # before the launch. Fixed-length arms contact actual drawn buttons.
        x=lerp(447,415,smooth(f/73));s=1.40;gy=881
        st=len(pic.groups)
        feet=walk_feet(447,415,smooth(f/73),3,gy,s)
        settle=smooth((f-73)/13)
        restfeet=[(x-12*s,gy-4.65*s),(x+15*s,gy-4.65*s)]
        feet=[xy(p,q,settle) for p,q in zip(feet,restfeet)]
        hip=max([gy-53*s]+[p[1]-sqrt(max(1,(50.9*s)**2-(p[0]-x)**2)) for p in feet])
        sh=(x,hip-42*s)
        reach=smooth((f-80)/10)*(1-smooth((f-106)/12))
        hands=[xy((sh[0]-16*s,sh[1]+31*s),(378,gy-103),reach),xy((sh[0]+13*s,sh[1]+31*s),(388,gy-101.8+1.4*smooth((f-98)/7)),reach)]
        pose=actor(pic,"Elon / actual launch control",x,ground=gy,pose="stand",face=-1,scale=s,feet=feet,hands=hands)
        d.actor_pose(pic,"Technical crew / observation",563,G,1.,-1,0)
        d.depth_shift(pic.groups[st:],-(pic.view.x-360)*.13)
        title(pic,glyph,"THREE FAILURES. ONE BREAKTHROUGH." if f<78 else "FLIGHT 01","2006 - 2008" if f<78 else "MARCH 2006",1)
    else:
        state=d.failure_state(f)
        if not AUDIT:
            plume(pic,f,first_trail_state,118,False)
            if f>=d.T:
                # Source comparison: the old arc is too dominant after impact.
                # Fade only the historical trail, not the fresh blast smoke.
                k=1-.72*smooth((f-d.T-8)/35)
                for g in pic.groups:
                    if "Exhaust /" not in g.name:continue
                    if isinstance(g,Puffs):g.cards=[(x,y,rx,ry,c,a*k,seed,ang) for x,y,rx,ry,c,a,seed,ang in g.cards]
                    elif isinstance(g,Batch):g.c=[(c[0],c[1],c[2],c[3]*k) for c in g.c]
            if state:exhaust(pic,state,f,False);airframe(pic,glyph,state,1,layer=63)
            if f>=d.T:
                explosion(pic,f,d.T,d.IMPACT);d.fragments(pic,f,d.T,d.failure_state(d.T-1),d.IMPACT)
        head=d.crew(pic,f,"A")
        if not AUDIT:light_receivers(pic,d.IMPACT,burst_light(age))
        d.titles(pic,glyph,f,"A",head)
    pic.audit["event"]={"scene":"FLIGHT01","frame":f,"impact_frame":d.T,"rocket":None if f>=d.T else d.failure_state(max(118,f))}
    return pic

def repair_scene(f,glyph,start,end,attempt):
    q=clamp((f-start)/max(1,end-start-1))
    pic=Picture(View(289,712,1.80));stage(pic,f)
    move=smooth(q/.64);release=smooth((q-.73)/.22);x=256
    p=xy((281,G-64),(307,G-107),move);angle=lerp(-.50,0.,move)
    h1=xy(transform((-9,1),*p,1,angle),(288,G-101),release)
    h2=xy(transform((8,0),*p,1,angle),(306,G-86),release)
    actor(pic,"Elon / component lift seat test",x,pose="repair",face=1,hands=[h1,h2],scale=1.30,amount=1-move)
    b=pic.batch("Repair / distinct replacement component",76)
    def pt(v):return transform(v,*p,1.,angle)
    b.poly([pt(v) for v in [(-12,-7),(12,-7),(12,7),(-12,7)]],rgba((53,62,76)))
    b.poly([pt(v) for v in [(-11,-6),(11,-6),(11,-3),(-11,-3)]],rgba((192,200,207)))
    b.line(pt((-10,4)),pt((10,4)),3.2,(121,136,151))
    for dx in (-8,8):b.circle(*pt((dx,-1)),1.6,1.6,(223,222,213))
    b.line((294,G-111),(294,G-102),2.7,(111,117,131));b.line((319,G-111),(319,G-102),2.7,(111,117,131))
    b.circle(314,G-83,2.4,2.4,RED if q<.87 else (104,183,124))
    b.quad(305,G-79,16,2,(188,55,62) if q<.87 else (106,196,129))
    b.quad(267,G-58,29,3,(78,92,108),(35,42,53))
    pic.reflect(b,G,.58)
    if not AUDIT:
        # A muted residual atmosphere remains after the first failure. The
        # repair close-up is deliberately not another explosion.
        puffs(pic,"Repair / residual distant dust",58).add(437,G-58,110,45,(116,123,140),.16*(1-q),13+q)
    title(pic,glyph,"FAILED "+str(attempt).zfill(2),"REBUILDING",attempt)
    say(pic,glyph,"TRY AGAIN." if attempt<3 else "NOT DONE YET.","AGAIN." if attempt<3 else "YET.",(248,G-146),f,start+3,end-1)
    pic.audit["event"]={"scene":"REPAIR","attempt":attempt,"part_state":"LIFT" if q<.64 else "SEAT" if q<.85 else "TEST"}
    return pic

def phase2(f):return 339+(f-365)*(530-339)/(530-365)
def secondary_state(f,n):
    if n==2:
        if not 365<=f<530:return []
        g=phase2(f)
    else:
        if not 561<=f<745:return []
        g=f
    v=legacy.flight(g,n)
    if not v:return []
    x,y,a,throttle,upper=v
    if not upper:return [make_state(x,y,a,1.,throttle,"full",y>G-140)]
    ux,uy,ua,ut=upper
    # Match the shared split boundary of the painted source geometry.
    return [make_state(x,y,a,1.,throttle,"lower"),make_state(ux,uy-6,ua,1.,ut,"upper")]
@lru_cache(maxsize=600)
def secondary_exhaust(f,n):
    st=secondary_state(f,n)
    return max(st,key=lambda q:q["thrust"]) if st else None
def camera_fit(st,n,f):
    pts=[]
    for state in st:
        h={"full":442.,"upper":136.,"lower":306.}[state["part"]]
        pts += [transform((x,y),*state["nozzle"],state["scale"],state["angle"]) for x in (-23,23) for y in (-h,0)]
    lo=min(p[0] for p in pts);hi=max(p[0] for p in pts);top=min(p[1] for p in pts);bottom=max(p[1] for p in pts)
    lift=max(0,G-max(q["nozzle"][1] for q in st))
    zoom=min(1.04-.34*smooth(lift/630),612/max(1,hi-lo),930/max(1,bottom-top))
    y=min(641-.7*max(0,lift-100),top+425/zoom)
    x=lerp(360,(lo+hi)/2,.48)
    if hi-(W/2-38)/zoom<=lo+(W/2-38)/zoom:x=clamp(x,hi-(W/2-38)/zoom,lo+(W/2-38)/zoom)
    return View(x,y,zoom)
def secondary_scene(f,glyph,n):
    states=secondary_state(f,n);assert states,(n,f)
    pic=Picture(camera_fit(states,n,f));start=365 if n==2 else 561;age=(f-start)/30
    stage(pic,f,False,.15*(1-smooth(age/1.8)))
    if not AUDIT:
        plume(pic,f,lambda k:secondary_exhaust(k,n),start,False)
        ground_cloud(pic,f,start,393,G,False)
        for state in states:
            airframe(pic,glyph,state,n,state["part"])
            exhaust(pic,state,f,False)
        if n==3 and 692<=f<721 and len(states)==2:
            # Symbolic short stage-interaction flare. No fabricated ground blast.
            x,y=states[1]["nozzle"];q=sin(pi*(f-692)/29)
            soft_glow(pic,"Stage joint / brief flare",68,x,y,53*q+9,46*q+9,(255,175,64),q*.82)
            puffs(pic,"Stage joint / hot accent",68.2,True).add(x,y,19*q+3,14*q+3,(255,228,161),q,13+f*.04)
    fail=f>=(465 if n==2 else 689)
    reaction=smooth((f-(465 if n==2 else 689))/12)*(1-smooth((f-(500 if n==2 else 725))/19))
    d.actor_pose(pic,"Elon / observation and delayed loss response",249,G+20,1.16,1,reaction*.74)
    d.actor_pose(pic,"Technical crew / response",572,G+7,1.03,-1,reaction*.45)
    title(pic,glyph,"FAILED "+str(n).zfill(2) if fail else "FLIGHT "+str(n).zfill(2),("ORBIT NOT REACHED" if n==2 else "STAGE SEPARATION") if fail else ("MARCH 2007" if n==2 else "AUGUST 2008"),n,1-.7*smooth(age/1.2) if not fail else 1.)
    pic.audit["event"]={"scene":"FLIGHT0"+str(n),"rocket_parts":states,"failed":fail}
    return pic

def hero_camera(f):
    base=d.camera_b(f)
    if f<=1020:return base
    state=d.hero_state(f);q=smooth((f-1020)/65)
    # After revealing the full ground-to-rocket column, lift camera into the
    # sky. Keep a readable rocket silhouette instead of shrinking indefinitely.
    x,y=state["center"]
    return View(lerp(base.x,x-14,q),lerp(base.y,y+290,q),lerp(base.zoom,.59,q))
def hero_scene(f,glyph):
    state=d.hero_state(f);pic=Picture(hero_camera(f))
    lift=G-18-state["nozzle"][1];power=.83*state["thrust"]*max(.07,1-lift/640)
    if pic.view.bounds[3]>G-460:
        stage(pic,f,True,power)
    elif not AUDIT:
        # Atmosphere continues into the upper sky. No unnecessary off-screen
        # city meshes or giant floor reflection once camera is above the pad.
        b=pic.batch("Atmosphere / upper sky gradient",0)
        l,t,r,bt=pic.view.bounds;b.quad(l-5,t-5,r-l+10,bt-t+10,(4,7,18),(13,18,34))
        legacy.moon(pic.batch("Sky / distant moon",3),pic.view.x-280,pic.view.y+280,30)
        rng=random.Random(93)
        for i in range(38):
            xx=l+rng.random()*(r-l);yy=t+rng.random()*(bt-t)
            b.circle(xx,yy,.7,.7,(131,153,186),.33,n=8)
    if not AUDIT:
        plume(pic,f,d.hero_state,d.LAUNCH,True)
        ground_cloud(pic,f,d.LAUNCH,392,G,True)
        # Make the older lower plume broader without adding isolated beads.
        for b in pic.groups:
            if isinstance(b,Puffs) and b.name.startswith("Exhaust / aged"):
                b.cards=[(x,y,rx*(1.13+.28*smooth((y-state["nozzle"][1])/700)),ry,c,a,seed,ang) for x,y,rx,ry,c,a,seed,ang in b.cards]
        exhaust(pic,state,f,True);airframe(pic,glyph,state,4,mirror=pic.view.bounds[3]>G)
    head=d.crew(pic,f,"B")
    if not AUDIT:light_receivers(pic,(392,G-12),power)
    d.titles(pic,glyph,f,"B",head)
    pic.audit["event"]={"scene":"HERO","rocket":state,"ignition_frame":882,"hero_projected_height":442*state["scale"]*pic.view.zoom}
    return pic

def space_scene(f,glyph):
    # Preserve the established flat Earth composition, replace both stage
    # artworks and the old triangle exhaust with the R06B family.
    pic=legacy.space(f,glyph)
    if AUDIT:return pic
    pic.groups=[g for g in pic.groups if not (g.name.startswith(("First stage","Second stage","Orbital upper stage","Engine /","Editorial titles")))]
    # Additional shaded cloud bands are confined below the visible limb.
    cloud=puffs(pic,"Earth / original softly painted cloud detail",14.2)
    rng=random.Random(71)
    for i in range(26):
        x=rng.uniform(-30,750);y=rng.uniform(990,1270)
        cloud.add(x,y,rng.uniform(25,66),rng.uniform(4,12),(171,194,213),rng.uniform(.12,.27),i*.37)
    if f<1336:
        q=smooth((f-1115)/221);x=330+46*q;y=564-116*q
        lower=make_state(x-65*q,y+264+100*q,.28*-q,.88,0,"lower")
        upper=make_state(x+58*q,y-5.28-35*q,.22*q,.90,smooth((q-.2)/.15) if q>.2 else 0.,"upper")
        airframe(pic,glyph,lower,4,"lower",False);airframe(pic,glyph,upper,4,"upper",False)
        if upper["thrust"]>0:exhaust(pic,dict(upper,scale=.55),f,False)
        title(pic,glyph,"STAGE SEPARATION","FLIGHT 04",4)
    else:
        q=smooth((f-1336)/222);x=146+359*q;y=1965-sqrt(max(1,1420**2-(x-360)**2))
        a=pi/2+math.atan2(x-360,sqrt(max(1,1420**2-(x-360)**2)))
        state=make_state(x,y,a,.88,0,"upper")
        airframe(pic,glyph,state,4,"upper",False)
        title(pic,glyph,"ORBIT ACHIEVED","28 SEPTEMBER 2008",4)
    pic.audit["event"]={"scene":"SPACE","orbit":f>=1336}
    return pic
def ending_scene(f,glyph):
    pic=legacy.picture(f,glyph)
    if not AUDIT:
        # Preserve the proven high-five, reflection and title poses. Replace
        # the older pad/environment with the same cinematic setting as flight.
        keep=[g for g in pic.groups if any(k in g.name for k in ("Elon /","Engineer /","Technician /","Reflection / Elon","Reflection / Engineer","Reflection / Technician","Speech /","Editorial titles","Editorial fade"))]
        original=pic.groups;pic.groups=[];stage(pic,f);pic.groups.extend(keep)
        # No rocket remains on the launch pad; only fading atmospheric light.
        puffs(pic,"Apron / fading residual atmosphere",59).add(398,G-50,220,35,(111,124,143),.11*(1-smooth((f-1558)/120)),17+f*.013)
    pic.audit["event"]={"scene":"PAYOFF"}
    return pic

def picture(f,glyph):
    assert 0<=f<1800
    if f<339:return first_scene(f,glyph)
    if f<365:return repair_scene(f,glyph,339,365,1)
    if f<530:return secondary_scene(f,glyph,2)
    if f<561:return repair_scene(f,glyph,530,561,2)
    if f<745:return secondary_scene(f,glyph,3)
    if f<782:return repair_scene(f,glyph,745,782,3)
    if f<841:
        pic=legacy.control_room(f,glyph);pic.audit["event"]={"scene":"CONSOLE"};return pic
    if f<1115:return hero_scene(f,glyph)
    if f<1558:return space_scene(f,glyph)
    return ending_scene(f,glyph)

def cull(pic):
    """Remove entirely invisible cards/mesh groups only. Do not change any
    visible pixels or temporal states. Bound margin includes procedural tails."""
    l,t,r,b=pic.view.bounds;pad=4/pic.view.zoom;keep=[]
    for g in pic.groups:
        if isinstance(g,Puffs):
            g.cards=[(x,y,rx,ry,c,a,seed,ang) for x,y,rx,ry,c,a,seed,ang in g.cards if x+1.72*max(rx,ry)>=l-pad and x-1.72*max(rx,ry)<=r+pad and y+1.72*max(rx,ry)>=t-pad and y-1.72*max(rx,ry)<=b+pad]
            if g.cards:keep.append(g)
        elif isinstance(g,Batch) and g.v:
            xx=[p[0] for p in g.v];yy=[-p[1] for p in g.v]
            if max(xx)>=l-pad and min(xx)<=r+pad and max(yy)>=t-pad and min(yy)<=b+pad:keep.append(g)
    pic.groups=keep
    return pic
