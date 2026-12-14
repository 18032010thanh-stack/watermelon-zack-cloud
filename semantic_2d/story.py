"""Directed 60-second original Falcon 1 story, authored entirely as 2D objects.
Reference: observed DONE frame board; WILLFORGE EP03 dialogue grammar.
The events are symbolic editorial compression, not literal historical footage.
"""
from planar import *
G=842
ROCKET_X=393
BASE=832
# Stable, deliberately muted reference palette; tiny city lights, not neon.
STEEL=(87,93,104);DARKSTEEL=(43,48,61);DECK=(37,39,45);GOLD=(187,142,54)
SMOKE=(188,192,204);SKY=(7,9,19)
def srect(pic,b,x,y,w,h,c,bottom=None,alpha=1.):
    p=pic.view.world((x,y));q=pic.view.world((x+w,y+h));b.quad(*p,q[0]-p[0],q[1]-p[1],c,bottom,alpha)
def screen_radial(pic,b,x,y,rx,ry,c,alpha):
    p=pic.view.world((x,y));z=pic.view.zoom;b.radial(*p,rx/z,ry/z,c,alpha)
def screen_poly(pic,b,pts,cols):b.poly([pic.view.world(p) for p in pts],cols)
def moon(b,x,y,r):
    b.radial(x,y,r*2.3,r*2.3,(168,177,203),.10)
    b.circle(x,y,r,r,(182,186,190),n=64)
    # Shaded crescent-like limb and overlapping low-contrast crater patches.
    b.circle(x-2,y-2,r*.88,r*.88,(214,215,210),n=56)
    rng=random.Random(300)
    for i in range(34):
        a=rng.random()*2*pi;d=sqrt(rng.random())*r*.74;rr=rng.uniform(.8,4.4)
        b.radial(x+cos(a)*d,y+sin(a)*d,rr,rr*.75,(117,126,139),rng.uniform(.10,.29),3,14)
def city(pic):
    v=pic.view;left,top,right,bottom=v.bounds
    sky=pic.batch("Atmosphere / hand-authored gradients",0)
    bands=[(0,(5,7,16)),(.34,(10,14,29)),(.64,(25,26,48)),(.82,(36,30,48)),(1,(11,14,24))]
    for (a,c),(b,d) in zip(bands,bands[1:]):srect(pic,sky,0,H*a,W,H*(b-a),c,d)
    m=pic.batch("Moon / native planar shading",3)
    moon(m,558+(v.x-360)*.8,254+(v.y-640)*.72,34)
    # Three individually authored depth bands; building widths/heights deterministic.
    for depth in range(3):
        b=pic.batch("City / "+("far","middle","near")[depth],9+depth*3)
        rng=random.Random(402+depth);x=-1500;par=.70-depth*.22
        base=G-187+depth*13+(v.y-640)*par*.45
        while x<2100:
            w=rng.uniform(15,43);h=rng.uniform(68,250)*(1+.14*depth)
            x0=x+(v.x-360)*par;y=base-h
            roof=rng.randrange(4);col=(13+depth*3+rng.randrange(6),16+depth*3+rng.randrange(6),27+depth*3+rng.randrange(8))
            if x0+w>left-30 and x0<right+30:
                b.quad(x0,y,w,h,col,mix(col,(6,9,16),.65))
                b.quad(x0+w*.77,y,w*.23,h,mix(col,(5,7,14),.60))
                if roof==1:b.quad(x0+w*.15,y-8,w*.58,8,mix(col,(5,7,14),.35))
                if roof==2:
                    b.line((x0+w*.52,y),(x0+w*.52,y-12),.8,col)
                    b.circle(x0+w*.52,y-12,1,1,(120,43,40),.8,10)
                # Tiny warm/cool windows, irregular occupancy, not a uniform grid.
                for ix in range(int((w-6)//4.7)):
                    for iy in range(int((h-10)//5.0)):
                        if rng.random()<.43:
                            color=rng.choice([(91,98,112),(129,109,68),(109,119,138),(48,54,68)])
                            b.quad(x0+3+ix*4.7,y+5+iy*5,0.65+rng.random()*.65,1.25,color,alpha=.60+depth*.11)
            else:
                # No need to generate invisible windows; each building shape is deterministic.
                for ix in range(int((w-6)//4.7)):
                    for iy in range(int((h-10)//5.0)):
                        if rng.random()<.43:rng.choice([0,1,2,3]);rng.random()
            x+=w+rng.uniform(1,6)
    road=pic.batch("Distant ground and haze",22)
    road.quad(left,G-161,right-left,161,(19,22,33),(9,12,19))
    for dy in (134,106,78,43):road.line((left,G-dy),(right,G-dy),1.,(63,66,80),.36,False)
    road.radial(360,G-157,510,37,(100,107,135),.11,4,48)
    for x in range(-700,1501,120):
        if left-80<x<right+80:
            road.line((x,G-92),(x,G-45),1.8,(55,58,70),.9)
            road.line((x-5,G-92),(x+6,G-92),2,(105,110,127),.9)
            road.radial(x,G-90,9,9,(199,209,234),.47)
    floor=pic.batch("Reflective wet apron / gradient",30)
    if bottom>G:
        floor.quad(left-1,G,right-left+2,max(1,bottom-G+1),(16,18,25),(4,6,12))
        floor.line((left,G+.3),(right,G+.3),1.5,(81,83,91),.45,False)
        for dy in (30,107,235,440):
            floor.line((left,G+dy),(right,G+dy),.8,(38,43,54),.5*math.exp(-dy/380),False)
        for x in range(-600,1501,120):
            floor.radial(x,G+38,11,70,(106,118,149),.12,3,14)
def hazard(b,x,y,w,h):
    b.quad(x,y,w,h,(32,34,38))
    for i in range(int(w//12)+1):
        a=x+i*12
        pts=[(max(x,a),y+h),(min(x+w,a+6),y+h),(min(x+w,a+12),y),(min(x+w,a+6),y)]
        if a<x+w:b.poly(pts,rgba(GOLD,.95))
    b.line((x,y),(x+w,y),.9,(108,113,119),.8,False)
def gantry(pic,retract=0.):
    b=pic.batch("Launch tower / beams, platforms, access arm",55)
    x=125;y=G-12;top=216;w=92
    # Thin lattice, double beam edges, diagonal bracing, catwalks.
    for xx in (x-w/2,x+w/2):
        b.line((xx,y),(xx,top),3,STEEL,1,False)
        b.line((xx-1,y),(xx-1,top),.7,(147,153,160),.7,False)
    for i in range(9):
        ya=lerp(top,y,i/9);yb=lerp(top,y,(i+1)/9)
        b.line((x-w/2,ya),(x+w/2,ya),2.2,STEEL,1,False)
        b.line((x-w/2,ya),(x+w/2,yb),1.6,(83,90,104),1,False)
        b.line((x+w/2,ya),(x-w/2,yb),1.4,(57,63,77),1,False)
        if i in (2,5,8):
            b.quad(x-w/2-7,ya-3,w+14,7,DECK,(13,17,24))
            hazard(b,x-w/2-7,ya+2,w+14,4)
    b.line((x-w/2,top),(x+w/2+65,top),2.6,STEEL,1,False)
    b.line((x-w/2,top),(x,top-35),1.5,STEEL)
    b.line((x,top-35),(x+w/2+65,top),1.5,STEEL)
    b.line((x,top),(x,top-57),2,AMBER)
    b.circle(x,top-57,2.8,2.8,(240,188,69))
    # Physical access arm retracts toward the fixed tower.
    end=lerp(ROCKET_X-24,x+w/2+10,smooth(retract));ay=472
    b.line((x+w/2,ay),(end,ay),4.0,STEEL,1,False)
    b.line((x+w/2,ay+27),(end,ay),1.4,STEEL,1,False)
    b.quad(end-5,ay-4,9,8,GOLD)
    b.line((end,ay),(end,ay+24),1.2,STEEL)
    b.quad(x-46,y-12,92,12,(51,54,64),(19,22,30))
    hazard(b,x-46,y-7,92,7)
    # Independent narrow crane boom and work platform; all painted flat.
    b.line((x-28,top+5),(x+58,top-54),3,(95,102,117))
    b.line((x+58,top-54),(x+134,top+4),2,(71,79,94))
    b.quad(x+39,top-54,22,8,(139,112,53),(84,67,40))
    b.line((x+54,top-46),(x+54,top+32),1.7,(135,141,152))
    b.stroke([(x+54,top+32),(x+54,top+39),(x+48,top+42),(x+45,top+36)],2.7,(158,164,173))
    pic.reflect(b,G,.63)
    return b
def crate(b,x,y,w,h,c):
    b.quad(x,y-h,w,h,mix(c,(150,150,151),.15),c)
    b.poly([(x,y-h),(x+6,y-h-5),(x+w+6,y-h-5),(x+w,y-h)],rgba(mix(c,(220,217,205),.22)))
    b.poly([(x+w,y-h),(x+w+6,y-h-5),(x+w+6,y-5),(x+w,y)],rgba(mix(c,(0,0,0),.35)))
    for xx in (x+4,x+w-5):b.line((xx,y-h+3),(xx,y-3),.9,(22,25,34),.8,False)
    b.quad(x+w*.37,y-h*.65,w*.26,3,(149,151,152),alpha=.65)
def equipment(pic,retract=0.,blink=0.):
    b=pic.batch("Apron / safety platform and work equipment",56)
    b.quad(335,G-13,116,12,(61,65,75),(21,23,29))
    hazard(b,335,G-12,116,9)
    b.quad(363,G-28,60,14,(82,87,99),(38,42,52))
    crate(b,148,G-3,36,28,(79,61,38));crate(b,189,G-3,28,20,(67,76,89))
    crate(b,477,G-3,29,24,(98,57,34));crate(b,518,G-3,32,32,(47,62,73))
    # Separate fuel/service cabinet and cables. Screen is actual geometry.
    b.quad(460,G-64,31,59,(89,70,43),(49,38,26))
    b.quad(465,G-56,20,12,(12,20,22))
    for i in range(3):b.circle(469+i*6,G-50,1.3,1.3,(87,168,122) if (i+blink)%3!=0 else GOLD)
    # Test station with moving controls and a visible mechanical fixture.
    b.quad(294,G-96,46,86,(58,63,73),(21,25,34))
    b.quad(299,G-100,47,6,(98,104,116),(43,48,60))
    b.quad(302,G-91,30,14,(12,19,24))
    b.circle(313,G-83,2.2,2.2,(101,177,129) if blink%4 else GOLD)
    b.line((299,G-103),(311,G-103),3,(127,132,144))
    # Foreground machinery, separate from the skyline and pad.
    b.quad(16,G-53,52,48,(61,72,82),(25,33,44))
    b.circle(40,G-52,24,5,(93,107,119))
    b.quad(69,G-34,34,29,(78,66,39),(40,35,27))
    b.stroke([(42,G-10),(54,G-8),(71,G-16),(90,G-18),(115,G-12),(145,G-16)],3,(61,67,80))
    b.stroke([(489,G-65),(501,G-65),(503,G-38),(521,G-38)],4,(94,98,108))
    for xx in (492,500,509):b.line((xx,G-7),(xx,G-17),2,(83,92,106))
    # Thin side support at far right, like the source framing.
    for xx in (693,716):b.line((xx,G-5),(xx,286),2.7,(44,51,67),1,False)
    for yy in range(286,G-20,64):
        b.line((693,yy),(716,yy+64),1.7,(43,50,63),1,False)
        b.line((716,yy),(693,yy+64),1.1,(33,40,53),1,False)
    b.stroke([(475,G-9),(487,G-4),(507,G-5),(515,G-20)],2.4,(37,40,47))
    for xx in (101,620):
        b.line((xx,G-5),(xx,G-167),2.8,STEEL)
        b.line((xx-13,G-167),(xx+13,G-167),4,STEEL)
        for i in range(3):b.circle(xx-9+i*9,G-168,1.9,1.9,(215,220,225))
    pic.reflect(b,G,.60)
    l=pic.batch("Practical floodlights / soft light",62)
    for xx in (101,620):
        l.radial(xx,G-167,32,23,(180,197,228),.22)
        l.poly([(xx-10,G-164),(xx+10,G-164),(xx+61,G-3),(xx-61,G-3)],[rgba((153,169,203),.039),rgba((153,169,203),.039),rgba((153,169,203),0),rgba((153,169,203),0)])
        l.radial(xx,G+24,21,90,(115,135,172),.11)
def rocket(pic,glyph,x,y,scale=1.,angle=0.,part="full",number=1,name="Falcon 1",mirror=True):
    b=pic.batch(name+" / "+part+" semantic components",66)
    def p(q):return transform(q,x,y,scale,angle)
    def P(pts,c,alpha=1):b.poly([p(t) for t in pts],rgba(c,alpha))
    def R(x0,y0,w,h,c):P([(x0,y0),(x0+w,y0),(x0+w,y0+h),(x0,y0+h)],c)
    def cylinder(y0,y1,r=22):
        # Cross-section painted as bands, not a modeled cylinder.
        edges=[-1,-.83,-.57,-.26,.08,.4,.71,1]
        colors=[(135,142,156),(188,194,202),(226,228,229),(239,239,236),(224,226,228),(187,193,202),(126,135,151),(83,93,110)]
        count=max(1,math.ceil((y1-y0)/25))
        for j in range(count):
            lo=lerp(y0,y1,j/count);hi=lerp(y0,y1,(j+1)/count)
            for i in range(len(edges)-1):
                a,bb=edges[i]*r,edges[i+1]*r;c,d=rgba(colors[i]),rgba(colors[i+1])
                b.poly([p((a,lo)),p((bb,lo)),p((bb,hi)),p((a,hi))],[c,d,d,c])
        for xx in (-r,r):b.line(p((xx,y0)),p((xx,y1)),1.15*scale,(18,23,32),1,False)
    def lower():
        cylinder(-300,-18)
        R(-22,-300,44,12,(33,39,50))
        R(-22,-287,44,3,(167,176,185))
        R(-22,-35,44,5,(70,79,95))
        P([(-20,-18),(20,-18),(13,-6),(-13,-6)],(91,99,113))
        P([(-10,-9),(10,-9),(15,0),(-15,0)],(46,50,60))
        for yy in (-270,-230,-100,-43):
            for xx in (-18,18):R(xx,yy,2.3,3.5,(127,137,153))
        # Visible longitudinal panel line, serial and painted band.
        R(16,-284,.8,242,(115,123,137))
        q=p((0,-185));glyph.text(b,"FALCON 1",*q,7.4*scale,(54,64,78),track=.5*scale,maxwidth=40*scale,angle=angle)
        q=p((0,-122));glyph.text(b,str(number),*q,26*scale,(47,53,67),track=.4*scale,angle=angle)
    def upper(offset):
        def U(a,b0,w,h,c):R(a,b0+offset,w,h,c)
        cylinder(offset-99,offset-12)
        # Native curved nose profile, longitudinal highlight bands.
        for i in range(8):
            a=-1+2*i/8;bb=-1+2*(i+1)/8
            xx=22*a;xx2=22*bb
            top=lambda z:offset-99-43*sqrt(max(0,1-z*z))
            col=(int(220-100*abs(a+.24)),int(224-91*abs(a+.24)),int(230-76*abs(a+.24)))
            P([(xx,offset-99),(xx2,offset-99),(xx2,top(bb)),(xx,top(a))],col)
        outline=[p((22*(-1+2*i/24),offset-99-43*sqrt(max(0,1-(-1+2*i/24)**2)))) for i in range(25)]
        for a,z in zip(outline,outline[1:]):b.line(a,z,1.15*scale,(18,23,32),1,False)
        U(-22,-96,44,4,(185,55,62))
        U(-22,-15,44,4,(37,42,52))
        P([(-11,offset-12),(11,offset-12),(14,offset),(-14,offset)],(66,72,84))
    if part in ("full","lower"):lower()
    if part in ("full","upper"):upper(-300 if part=="full" else 0)
    if mirror:pic.reflect(b,G,.74)
    return b
def flight(f,n):
    """Launch states are analytic trajectories; independent stage state changes.
    Returns world nozzle/base anchor, angle, throttle, and optional upper stage.
    """
    st={1:118,2:339,3:561,4:882}[n]
    a={1:110,2:111,3:110,4:233}[n];u=(f-st)/a
    if f<st:return None
    if n==1:
        if u<1:
            q=clamp(u);return (ROCKET_X+70*q*q,BASE-320*ease(q),.17*q,1.,None)
        q=(f-228)/71
        if q>=1:return None
        return (ROCKET_X+70+141*smooth(q),BASE-320*(1-smooth(q))-100*smooth(q),.17+.91*smooth(q),max(0,1-q*4),None)
    if n==2:
        if f<420:
            q=clamp((f-st)/81);return (ROCKET_X+20*q*q,BASE-475*ease(q),.07*q,1.,None)
        q=clamp((f-420)/110);base=BASE-475
        if f>=530:return None
        return (ROCKET_X+20-55*q,base+175*q*q,-.25*q,0.,(ROCKET_X+20+72*q,base-300-120*ease(q),.06+.48*q,max(0,1-(f-450)/30)))
    if n==3:
        if f<671:
            q=clamp(u);return (ROCKET_X+15*q*q,BASE-540*ease(q),.045*q,1.,None)
        q=clamp((f-671)/74)
        if f>=745:return None
        # Stage recontact represented symbolically by brief opening and closure.
        gap=34*sin(pi*clamp(q/.62)) if q<.62 else 0
        base=BASE-540+90*q
        return (ROCKET_X+15-12*q,base,.05+.10*q,0.,(ROCKET_X+15+9*q,base-300-gap,.05-.19*q,0.))
    q=clamp(u);return (ROCKET_X+26*q*q,BASE-835*smooth(q),.045*q,1.17,None)
def nozzle_flame(pic,x,y,ang,strength,frame,scale=1.,clip=True):
    if strength<=.001:return
    b=pic.batch("Engine / hot inner core and tapered exhaust",64)
    def p(q):
        xx,yy=transform(q,x,y,scale,ang)
        return (xx,min(G-1,yy)) if clip else (xx,yy)
    pulse=.94+.06*sin(frame*1.8);length=(52+15*sin(frame*.67))*strength
    for width,height,c,a in ((22,length*1.4,(231,101,22),.77),(15,length,(255,179,45),1),(8,length*.72,(255,245,197),1)):
        b.poly([p((-width,0)),p((width,0)),p((width*.52,height*.43)),p((0,height*pulse)),p((-width*.52,height*.43))],rgba(c,a))
    if clip:pic.reflect(b,G,.35)
    l=pic.batch("Engine / localized light",68);q=p((0,8));l.radial(*q,36*scale,43*scale,(255,171,64),.26*strength)
def trails(pic,f,n,residual=False):
    # Continuous vapor ribbon connects every valid historical nozzle sample.
    # A tapered cross-section with vertex alpha makes a soft continuous trail
    # rather than isolated dots. Irregular puffs add volume, not a texture.
    st={1:118,2:339,3:561,4:882}[n];oldest=max(st,f-255)
    b=pic.batch(("Residual " if residual else "")+"Exhaust / connected curved plume "+str(n),59 if residual else 61)
    pts=[]
    for old in range(oldest,f+1,1):
        state=flight(old,n)
        if not state:
            pts.append(None);continue
        x,y,a,throttle,upper=state
        if upper and upper[3]>.01:x,y,a,throttle=upper
        if throttle<.05:
            pts.append(None);continue
        age=(f-old)/30
        drift=sin(old*.31+age*.71)*min(8,age*1.9)+age*1.8
        scale=.63 if residual else 1.
        px=x+drift;py=min(G-10,y+8+age*3.1)
        opacity=(.48 if not residual else .29)*max(0,1-age/9.2)*min(1,throttle+.18)
        width=(6.2+min(20,age*3.4))*(.87+.13*sin(old*.26))*scale*(1.38 if n==4 else 1.)
        pts.append((px,py,width,opacity,old))
    for i,(a,z) in enumerate(zip(pts,pts[1:])):
        if not a or not z:continue
        dx,dy=z[0]-a[0],z[1]-a[1];ll=math.hypot(dx,dy)
        if ll<.0001:continue
        nx,ny=-dy/ll,dx/ll
        def p(q,k):return (q[0]+nx*q[2]*k,min(G-2,q[1]+ny*q[2]*k))
        for k,kk,alpha,beta in [(-1.,-.48,0.,.58),(-.48,0.,.58,1.),(0.,.48,1.,.58),(.48,1.,.58,0.)]:
            col=(201,206,217)
            b.poly([p(a,k),p(z,k),p(z,kk),p(a,kk)],[rgba(col,a[3]*alpha),rgba(col,z[3]*alpha),rgba(col,z[3]*beta),rgba(col,a[3]*beta)])
    for q in pts[::6]:
        if not q:continue
        x,y,width,alpha,old=q
        b.radial(x+sin(old*1.1)*width*.27,y,width*1.3,width*1.65,(187,194,207),alpha*.53,3,20)
    age=max(0,(f-st)/30)
    if age<4.2:
        q=smooth((f-st)/22);fade=max(0,1-age/4.2)
        for i in range(19):
            x=ROCKET_X+(i-9)*14*q+sin(i*3.9)*8
            y=G-8-(sin(i*1.7)**2)*24*q
            b.radial(x,y,(16+21*q)*(1.3 if n==4 else 1),(11+18*q)*(1.22 if n==4 else 1),(179,184,195) if n==4 else (164,170,181),(.35 if n==4 else .28)*q*fade,4,20)
    r=pic.batch("Smoke light / wet floor "+str(n),44)
    r.radial(ROCKET_X,G+24,74,35,(157,165,180),.14*max(0,1-age/6.))
def flash(pic,x,y,q):
    b=pic.batch("Symbolic loss flash / particles",63)
    b.radial(x,y,76*q+14,62*q+12,(236,106,36),.55*q,5,30)
    b.radial(x,y,27*q+7,22*q+6,(255,232,166),.87*q,4,24)
    for i in range(14):
        a=i*2.399;d=q*(10+5*i)
        p=(x+cos(a)*d,y+sin(a)*d*.7)
        b.radial(*p,2.5+q*5,2+q*4,(234,146,68),q*.25,3,12)
    if y<G:pic.reflect(b,G,.30)
def speech(pic,glyph,text,emphasis,anchor,f,start,end):
    if not start<=f<end:return
    p=pic.view.screen(anchor)
    cx=clamp(p[0],126,594);cy=clamp(p[1]-31,168,1010)
    alpha=min(smooth((f-start+1)/3),smooth((end-f)/3.6));reveal=clamp((f-start+1)/5.4)
    b=pic.batch("Speech / stable screen-space glyph reveal",109)
    # Screen position is based on nominal actor anchor, not bobbing head.
    pic.text(b,glyph,text,(cx,cy),23.33,(215,212,210),emphasis,2.,220,alpha,reveal)
def hud(pic,glyph,f,n,status,detail):
    b=pic.batch("Editorial titles / Anton typography",110)
    # Small signature and compact timeline marks. No large opaque banner.
    if status!="THE FOURTH ATTEMPT":pic.text(b,glyph,"THE FOURTH ATTEMPT",(360,64),18,(190,194,204),track=3,maxwidth=460)
    pic.text(b,glyph,status,(360,111),27,WHITE,track=2.0,maxwidth=570)
    if detail:pic.text(b,glyph,detail,(360,148),13,(166,173,187),track=1.5,maxwidth=570)
    for i in range(4):
        x=310+i*33;y=181
        p=pic.view.world((x,y));z=pic.view.zoom
        failed=(i< n-1) or (i==n-1 and status.startswith("FAILED"))
        col=RED if failed else (87,180,128) if f>=1336 and i==3 else GOLD if i==n-1 else (56,61,76)
        b.circle(*p,4.6/z,4.6/z,col,n=20)
        if failed:
            b.line((p[0]-2.3/z,p[1]-2.3/z),(p[0]+2.3/z,p[1]+2.3/z),.9/z,(240,218,216))
            b.line((p[0]+2.3/z,p[1]-2.3/z),(p[0]-2.3/z,p[1]+2.3/z),.9/z,(240,218,216))
def control_room(f,glyph):
    # Deliberate side-on 2D shot: no perspective workstation geometry.
    q=smooth((f-782)/59);pic=Picture(View(365,682,1.63+.08*q))
    b=pic.batch("Control room / wall gradient",0)
    b.quad(0,0,W,H,(9,11,22),(18,21,31))
    b.quad(34,250,652,575,(21,25,37),(12,15,22))
    for x in (54,232,410,588):b.line((x,260),(x,825),2,(37,43,55),.65,False)
    # Broad window with actual distant flat silhouettes.
    win=pic.batch("Control room / night window",10);win.quad(64,291,592,243,(6,10,24),(24,27,48))
    rng=random.Random(407)
    for i in range(45):
        x=68+i*13;h=rng.uniform(22,87);win.quad(x,529-h,12,h,(12,17,29),(9,13,22))
        for j in range(int(h/9)):
            if rng.random()<.4:win.quad(x+4,525-j*9,1.8,2.2,(91,75,46),alpha=.7)
    win.quad(61,532,598,7,(80,84,93),(31,37,47))
    floor=pic.batch("Control room / polished floor",30);floor.quad(0,G,W,H-G,(19,22,30),(4,6,12))
    floor.line((0,G),(W,G),1.4,(74,79,91),.7,False)
    desk=pic.batch("Control desk / CRT / keyboard / chair",56)
    # At this close-up scale the character is larger, but limbs retain proportions.
    scale=1.52;x=258;hipy=G-44*scale
    seat=hipy+5
    desk.quad(219,seat,76,8,(70,74,82),(32,35,42))
    desk.line((228,seat+8),(228,G-3),5,(76,82,94))
    desk.line((285,seat+8),(285,G-3),5,(76,82,94))
    desk.line((224,seat-46),(224,seat+2),6,(65,70,81))
    desk.quad(299,G-117,230,9,(95,100,112),(37,42,51))
    for xx in (307,516):desk.line((xx,G-108),(xx,G-5),6,(76,83,96))
    # CRT screen front and side are drawn flat, with a shaded casing.
    desk.quad(393,G-233,104,116,(110,117,123),(55,61,74))
    desk.poly([(497,G-233),(512,G-220),(512,G-117),(497,G-117)],rgba((51,58,71)))
    desk.quad(402,G-224,85,94,(9,18,22),(14,29,31))
    for i in range(8):
        w=36+14*sin(i*2.1+f*.045)
        desk.quad(411,G-212+i*9,w,2,(77,166,131),alpha=.72)
    desk.quad(403,G-137,83,3,(110,143,129),alpha=.6)
    # Native cursor and a readable state change on the CRT; no image texture.
    desk.quad(411,G-140,32+29*q,1.8,(84,153,125),alpha=.75)
    if int((f-782)/6)%2==0:desk.quad(447+27*q,G-140,4,2.7,(163,223,175))
    desk.circle(490,G-126,2,2,(106,179,120))
    # Visible keyboard and distinct two keys touched by the two wrists.
    desk.quad(300,G-125,86,8,(74,79,90),(37,42,50))
    p1=.5+.5*cos((f-782)*2*pi*2.5/30);p2=1-p1
    for i in range(10):
        press=(p1,p2)[i] if i<2 else 0
        desk.quad(303+i*8,G-128+press,5.7,3.2,(140,147,158))
    pic.reflect(desk,G,.37)
    # Shoulder=(x+7.6, G-44s-42s); arm reach 56.24. Wrist targets near keyboard.
    hands=[(305.85,G-128+p1-3.6*scale-2.2*(1-p1)),(313.85,G-128+p2-3.6*scale-2.2*(1-p2))]
    pic.audit["typing_key_gaps"]=[2.2*(1-p1),2.2*(1-p2)]
    pose=actor(pic,"Elon / seated fixed-length typing rig",x,pose="sit",phase=f*.45,face=1,hands=hands,scale=scale,seat=hipy)
    glow=pic.batch("Monitor soft emission",64);glow.radial(414,G-177,112,89,(83,157,139),.085)
    anchor=(258,G-44*scale-70*scale)
    # Pure screen-space translation of the verified native glyph layout.
    # Guarantee clearance above the actual animated head for the entire cue.
    if 793<=f<836:
        text_y=clamp(pic.view.screen(anchor)[1]-31,168,1010)
        head_top=pic.view.screen(pose["head"])[1]-12*scale*pic.view.zoom
        pic.audit["speech_clearance_px"]=head_top-(text_y+13)
        assert pic.audit["speech_clearance_px"]>=10
    speech(pic,glyph,"ONE MORE TRY.","MORE TRY.",anchor,f,793,836)
    hud(pic,glyph,f,4,"FLIGHT 04 / PREPARATION","SEPTEMBER 2008")
    return pic
def space(f,glyph):
    pic=Picture(View());b=pic.batch("Space / dark gradient",0)
    b.quad(0,0,W,H,(3,6,14),(12,20,37))
    rng=random.Random(19)
    for i in range(85):
        x=rng.uniform(15,705);y=rng.uniform(185,960);r=rng.uniform(.35,1.15)
        b.circle(x,y,r,r,(154,174,202),rng.uniform(.2,.67),10)
    # Planet artwork as planar radial and band geometry, no 3D sphere.
    earth=pic.batch("Earth / painted curved limb",12)
    cx,cy,rr=360,1965,1120
    earth.radial(cx,cy,rr+44,rr+44,(84,152,228),.16,5,96)
    earth.circle(cx,cy,rr,rr,(13,30,55),n=128)
    # Native radial painted gradients, smooth limb with subtle directional light.
    for i in range(13):
        q=i/13;ra=rr*(1-.053*i)
        earth.circle(cx-24*q,cy+12*q,ra,ra,(int(15+14*q),int(33+26*q),int(63+28*q)),n=128)
    for i in range(10):
        ra=rr-i*2.1;points=[(cx+ra*cos(k*pi/96),cy-ra*sin(k*pi/96)) for k in range(97)]
        for a,z in zip(points,points[1:]):earth.line(a,z,2.1,(67,121,181),.38*(1-i/11),False)
    for i in range(8):
        # Thin arcs hug the disk, subtle ocean/atmospheric gradients.
        ra=rr-i*7;pts=[]
        for k in range(71):
            x=-40+k*800/70;pts.append((x,cy-sqrt(max(0,ra*ra-(x-cx)**2))))
        for a,z in zip(pts,pts[1:]):earth.line(a,z,6.5,(62-i*3,120-i*5,182-i*6),.47,False)
    # Hand-authored irregular continental silhouettes inside the visible limb.
    for i,(x,y,w,h) in enumerate([(120,990,144,70),(275,1085,125,82),(504,991,176,75),(575,1180,110,66)]):
        pts=[(x+w*cos(k*pi/36)*(1+.13*sin(k*1.35+i)+.06*cos(k*2.5)),y+h*sin(k*pi/36)*(1+.12*cos(k*.97))) for k in range(72)]
        center=(x,y)
        for a,z in zip(pts,pts[1:]+pts[:1]):earth.poly([center,a,z],[rgba((45,70,74),.68),rgba((35,59,66),.72),rgba((35,59,66),.72)])
        for j in range(16):earth.radial(x+rng.uniform(-w*.7,w*.7),y+rng.uniform(-h*.6,h*.6),rng.uniform(9,28),rng.uniform(5,16),(60,83,76),.10,3,16)
    for i in range(38):
        x=rng.uniform(-90,760);y=rng.uniform(950,1250)
        earth.radial(x,y,rng.uniform(18,71),rng.uniform(3,12),(155,181,199),rng.uniform(.055,.16),3,24)
    if f<1336:
        q=smooth((f-1115)/221);x=330+46*q;y=564-116*q
        # Lower/upper are independent flat objects, joined at first then separated.
        rocket(pic,glyph,x-65*q,y+264+100*q,.88,-.28*q,"lower",4,"First stage",False)
        rocket(pic,glyph,x+58*q,y-35*q,.90,.22*q,"upper",4,"Second stage",False)
        if q>.2:nozzle_flame(pic,x+58*q,y-35*q,.22*q,smooth((q-.2)/.15),f,.90,False)
        hud(pic,glyph,f,4,"STAGE SEPARATION","FLIGHT 04")
    else:
        q=smooth((f-1336)/222);x=146+359*q
        def oy(v):return 1965-sqrt(max(1,1420**2-(v-360)**2))
        orbit=pic.batch("Orbital path / curved around the planet",22)
        for i in range(0,80,3):
            a=80+i*560/80;z=a+13
            orbit.line((a,oy(a)),(z,oy(z)),1.1,(137,173,210),.56,False)
        y=oy(x);ang=pi/2+math.atan2(x-360,sqrt(max(1,1420**2-(x-360)**2)))
        # Tangent-oriented upper stage, never a 3D model.
        rocket(pic,glyph,x,y,.88,ang,"upper",4,"Orbital upper stage",False)
        hud(pic,glyph,f,4,"ORBIT ACHIEVED","28 SEPTEMBER 2008")
    return pic
def picture(f,glyph):
    assert 0<=f<1800
    if 782<=f<841:return control_room(f,glyph)
    if 1115<=f<1558:return space(f,glyph)
    n=1 if f<339 else 2 if f<561 else 3 if f<782 else 4
    reset=(312,339) if 312<=f<339 else (530,561) if 530<=f<561 else (745,782) if 745<=f<782 else None
    loss_hold=299<=f<312
    state=flight(298,1) if loss_hold else flight(f,n)
    flight_on=state is not None and ((118<=f<782) or (882<=f<1115))
    if f>=1558:flight_on=False;state=None
    # Use actual moving orthographic camera. Track altitude with gradual zoom-out.
    lift=max(0,BASE-state[1]) if flight_on else 0
    if flight_on and state[4]:lift=max(lift,BASE-state[4][1]-300)
    zoom=1-.34*smooth(lift/660)
    cy=640-.79*max(0,lift-100)
    cx=360+(state[0]-ROCKET_X)*.22 if flight_on else 360
    rs=1.
    if n==1 and 228<=f<312:
        rs=lerp(1.,.57,smooth((f-228)/71))
    if flight_on:
        # Camera must fit each semantic body's transformed nose and sides.
        x,y,a,throttle,upper=state
        boxes=[(x,y,rs,a,442 if not upper else 300)]
        if upper:boxes.append((upper[0],upper[1],1.,upper[2],142))
        ps=[transform((dx,dy),xx,yy,ss,ang) for xx,yy,ss,ang,hh in boxes for dx in (-25,25) for dy in (-hh,7)]
        lo=min(p[0] for p in ps);hi=max(p[0] for p in ps)
        top=min(p[1] for p in ps);bottom=max(p[1] for p in ps)
        zoom=min(zoom,630/max(1,hi-lo))
        cx=clamp(cx,hi-(W/2-42)/zoom,lo+(W/2-42)/zoom) if hi-(W/2-42)/zoom<=lo+(W/2-42)/zoom else (lo+hi)/2
        cy=min(cy,top+(H/2-210)/zoom)
    if reset:
        # Deliberate close cut to the actual repair task. A steady camera
        # keeps hands, component and speech large enough to read.
        cx=289;cy=712;zoom=1.89
    if f>=1558:
        q=smooth((f-1558)/240);zoom=1+.30*q;cy=640+65*q;cx=360+29*q
    pic=Picture(View(cx,cy,zoom));city(pic)
    water=pic.batch("Water surface / soft horizontal breakup",50)
    left,top,right,bottom=pic.view.bounds
    if bottom>G:
        water.quad(left,G+1,right-left,max(1,bottom-G),(7,10,18),(2,4,9),alpha=.13)
        for j in range(18):
            yy=G+7+j*22
            water.line((left,yy),(right,yy),.75,(40,43,52),.18*math.exp(-j/20),False)
    retract=smooth((f-841)/38) if 841<=f<882 else 1 if flight_on or f>=1558 else 0
    gantry(pic,retract);equipment(pic,retract,int(f/6))
    # Acting follows events: approach, brace, inspect/replace, prepare, celebrate.
    s=1.30
    if f<118:
        u=smooth(f/82);feet=walk_feet(222,256,u,4,G,s);root=lerp(222,256,u)
        # Move to the real control lever; hand targets constrained by the same fixed arm length.
        pose="work" if f>80 else "stand"
        hands=[(295,G-101),(306,G-103)] if f>95 else None
        elon=actor(pic,"Elon / approach and inspect",root,pose=pose,face=1,feet=feet,hands=hands,scale=s)
    elif reset:
        q=clamp((f-reset[0])/max(1,reset[1]-reset[0]-1))
        # Three visibly distinct stages: collect spare, lift into test cradle,
        # release component, operate test switch. All attachment points explicit.
        x=256
        move=smooth(q/.64);release=smooth((q-.73)/.22)
        p=xy((281,G-64),(307,G-107),move)
        angle=lerp(-.50,0.,move)
        h1=xy(transform((-9,1),*p,1,angle),(288,G-101),release)
        h2=xy(transform((8,0),*p,1,angle),(306,G-86),release)
        elon=actor(pic,"Elon / replace failed component",x,pose="repair",face=1,hands=[h1,h2],scale=s,amount=1-move)
        prop=pic.batch("Repair / replaceable module and actual cradle",76)
        def pt(v):return transform(v,*p,1.,angle)
        prop.poly([pt(v) for v in [(-12,-7),(12,-7),(12,7),(-12,7)]],rgba((53,62,76)))
        prop.poly([pt(v) for v in [(-11,-6),(11,-6),(11,-3),(-11,-3)]],rgba((192,200,207)))
        prop.line(pt((-10,4)),pt((10,4)),3.2,(121,136,151))
        for dx in (-8,8):prop.circle(*pt((dx,-1)),1.6,1.6,(223,222,213))
        prop.line((294,G-111),(294,G-102),2.7,(111,117,131))
        prop.line((319,G-111),(319,G-102),2.7,(111,117,131))
        prop.circle(314,G-83,2.4,2.4,RED if q<.87 else (104,183,124))
        prop.quad(305,G-79,16,2,(188,55,62) if q<.87 else (106,196,129))
        # Spare tray is fixed at the pickup location; the part leaves it visibly.
        prop.quad(267,G-58,29,3,(78,92,108),(35,42,53))
        pic.audit["repair_state"]="LIFT" if q<.64 else "SEAT" if q<.85 else "TEST"
        pic.reflect(prop,G,.58)
    elif 228<=f<312 or 450<=f<530 or 671<=f<745:
        elon=actor(pic,"Elon / failed attempt reaction",255,pose="brace" if (f<252 or 688<=f<718) else "sad",face=1,scale=s)
    elif f>=1558:
        amount=smooth((f-1558)/18)
        q=smooth((f-1558)/22)
        x=333+22*q;other=425-12*q
        sh1=(x,G-95*s);sh2=(other,G-95*s);meet=((x+other)/2,G-112*s)
        u=smooth((f-1568)/15)*(1-smooth((f-1594)/16))
        h1=xy((sh1[0]+15*s,sh1[1]+29*s),meet,u)
        h2=xy((sh2[0]-15*s,sh2[1]+29*s),meet,u)
        # Keep the original common contact during the high-five; afterwards
        # a short asymmetric wave and a relaxed stance replace the frozen cheer.
        settle=smooth((f-1660)/35)
        wave=smooth((f-1600)/10)*(1-smooth((f-1647)/13))*sin((f-1600)*.25)
        outer1=(sh1[0]-25*s*amount,sh1[1]-22*s*amount+25*s*(1-amount)+4*s*wave)
        outer2=(sh2[0]+23*s*amount,sh2[1]-20*s*amount+26*s*(1-amount)-5*s*wave)
        outer1=xy(outer1,(sh1[0]-13*s,sh1[1]+28*s),settle)
        outer2=xy(outer2,(sh2[0]+13*s,sh2[1]+28*s),settle)
        elon=actor(pic,"Elon / high-five",x,face=1,hands=[outer1,h1],feet=walk_feet(333,355,q,2,G,s),scale=s)
        tech=actor(pic,"Engineer / high-five",other,face=-1,hands=[h2,outer2],feet=walk_feet(425,413,q,2,G,s),scale=s)
        pic.audit["high_five_gap"]=dist(h1,h2)
    else:
        elon=actor(pic,"Elon / pad crew",256,pose="work" if 841<=f<882 else "stand",face=1,scale=s)
    if f<1558:
        actor(pic,"Engineer / service cabinet",537,pose="work",face=-1,scale=1.16)
    actor(pic,"Technician / support crew",626,pose="cheer" if 1558<=f<1695 else "stand",face=-1,scale=1.04,amount=smooth((f-1558)/20)*(1-smooth((f-1660)/35)))
    if n>1 and f<={2:365,3:587,4:913}.get(n,0):trails(pic,f,n-1,True)
    if reset:trails(pic,f,n,True)
    if flight_on:
        x,y,a,throttle,upper=state
        trails(pic,f,n)
        if upper:
            rocket(pic,glyph,x,y,1,a,"lower",n,"Falcon 1 first stage")
            ux,uy,ua,ut=upper
            rocket(pic,glyph,ux,uy,1,ua,"upper",n,"Falcon 1 second stage")
            nozzle_flame(pic,ux,uy,ua,ut,f)
        elif not loss_hold:
            nozzle_flame(pic,x,y,a,throttle,f,rs)
            rocket(pic,glyph,x,y,rs,a,"full",n)
    elif f<1558 and not (312<=f<339 or 530<=f<561 or 745<=f<782):
        rocket(pic,glyph,ROCKET_X,BASE,1,0,"full",n)
    if 294<=f<312:
        # Symbolic visible loss, tied to the last actual airframe position.
        # Hold the tracking camera for the loss beat before cutting to repair.
        lx,ly,la,_,_=flight(298,1)
        px,py=transform((0,-185),lx,ly,.57,la)
        q=clamp((f-294)/17)
        flash(pic,px,py,sin(pi*q)*.89)
        debris=pic.batch("Flight 01 / dissipating loss fragments",79)
        if f>=298:
            t=(f-298)/13
            for i in range(9):
                ang=i*2.399;dx=cos(ang)*(22+49*t);dy=sin(ang)*(16+43*t)+26*t*t
                xx=px+dx;yy=py+dy
                rr=3.7*(1-.63*t)
                debris.line((xx-rr,yy-rr*.5),(xx+rr,yy+rr*.5),2.2,(173,180,190),1-t)
            for i in range(7):
                a=i*2.399;rad=15+24*t
                debris.radial(px+cos(a)*rad,py+sin(a)*rad,24+16*t,19+19*t,(135,140,153),.25*(1-t),3,20)
    if 693<=f<718 and state and state[4]:
        ux,uy,_,_=state[4];q=sin(pi*(f-693)/25);flash(pic,ux,uy+3,q*.42)
    if 882<=f<906:
        q=1-smooth((f-882)/24);flash(pic,ROCKET_X,G-10,q*.66)
    status="THREE FAILURES. ONE BREAKTHROUGH.";detail="2006 - 2008"
    if 118<=f<228:status="FLIGHT 01";detail="MARCH 2006"
    elif 228<=f<339:status="FAILED 01";detail="LOST AFTER LIFTOFF"
    elif 339<=f<450:status="FLIGHT 02";detail="MARCH 2007"
    elif 450<=f<561:status="FAILED 02";detail="ORBIT NOT REACHED"
    elif 561<=f<671:status="FLIGHT 03";detail="AUGUST 2008"
    elif 671<=f<782:status="FAILED 03";detail="STAGE SEPARATION"
    elif 841<=f<882:status="FLIGHT 04";detail="ONE MORE ATTEMPT"
    elif 882<=f<1115:status="LIFTOFF";detail="28 SEPTEMBER 2008 / FLIGHT 04"
    elif 1558<=f<1668:status="ORBIT ACHIEVED";detail="THREE FAILURES. ONE SUCCESS."
    elif 1668<=f<1773:status="ONE MORE TRY";detail="CHANGED EVERYTHING"
    elif f>=1773:status="THE FOURTH ATTEMPT";detail="2006 - 2008"
    if 315<=f<338:speech(pic,glyph,"TRY AGAIN.","AGAIN.",(256,G-150),f,315,338)
    if 745<=f<779:speech(pic,glyph,"NOT DONE YET.","YET.",(256,G-150),f,745,779)
    if 841<=f<880:speech(pic,glyph,"LET'S GO.","GO.",(256,G-150),f,841,880)
    if 1600<=f<1650:speech(pic,glyph,"WE DID IT!","DID IT!",(355,G-150),f,1600,1650)
    hud(pic,glyph,f,n,status,detail)
    if f>=1780:
        fade=pic.batch("Editorial fade out",120)
        srect(pic,fade,0,0,W,H,(0,0,0),alpha=smooth((f-1780)/19))
    return pic
