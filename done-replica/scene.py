"""DONE IS BETTER THAN PERFECT — authored 2.5D Blender illustration.
Source frame coordinates are calibrated against the supplied video by hand.
No reference pixels, textures, downloaded models or AI-generated images.
Uses the pinned EP01 Canvas, BlenderCanvas and actor drawing routine.
"""
from __future__ import annotations
import argparse, math, random, sys, json, hashlib, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"discipline-stair"))
from canvas import Canvas
from render import BlenderCanvas
from motion import _draw_actor
FPS=30
COUNT=1104
W,H=540,960
def clamp(x,a=0,b=1): return max(a,min(b,x))
def smooth(x): x=clamp(x);return x*x*(3-2*x)
def mix(a,b,t): return a+(b-a)*t
def lerp(a,b,t): return tuple(mix(x,y,t) for x,y in zip(a,b))
def keys(t,seq,ease=False):
    if t<=seq[0][0]: return seq[0][1]
    for (a,p),(b,q) in zip(seq,seq[1:]):
        if t<=b:
            u=clamp((t-a)/(b-a));u=smooth(u) if ease else u
            return lerp(p,q,u)
    return seq[-1][1]
def color(a,b,t):
    if isinstance(a,str): a=tuple(int(a[i:i+2],16)/255 for i in (1,3,5))
    if isinstance(b,str): b=tuple(int(b[i:i+2],16)/255 for i in (1,3,5))
    return lerp(a,b,clamp(t))
# (time, zoom, pad-floor screen x/y): same world rig, varying camera framing.
# World x is centered on the fixed base of the perfectionist rocket.
CAM=[(0,(1,452,640)),(1,(1,452,640)),(2.2,(.96,452,635)),
 (3.15,(.95,448,640)),(3.75,(.98,449,646)),(5,(1,452,635)),
 (5.8,(.97,463,620)),(6.3,(1,464,629)),(7.1,(.95,467,628)),
 (8.1,(.84,446,640)),(9.0,(.76,442,644)),(10,(.61,408,660)),
 (10.8,(.52,377,730)),(11.3,(.48,378,755)),(12,(.92,460,635)),
 (13.1,(.97,505,669)),(14,(.9,456,641)),(14.9,(.76,441,685)),
 (15.8,(.67,435,729)),(16.5,(.63,432,735)),(17.4,(.9,452,646)),
 (18,(.97,455,642)),(19.4,(.95,455,640)),(20.6,(.82,438,674)),
 (21.1,(.68,435,716)),(22.0,(.48,392,749)),(23.2,(.43,378,731)),
 (24,(.91,452,642)),(25.4,(.92,452,639)),(26.0,(.73,420,712)),
 (26.8,(.51,378,767)),(27.7,(.47,381,760)),(28.5,(.85,450,637)),
 (29.4,(.64,421,723)),(30.3,(.51,384,749)),(31.3,(.52,382,743)),
 (32.5,(.43,361,784)),(33.0,(.33,327,805)),(33.7,(.23,300,805)),
 (34.6,(.16,288,799)),(35.5,(.13,284,802)),(36.8,(.11,282,802))]
def camera(t): return keys(t,CAM,True)
# screen in 540x960 at a given moment to unzoomed launch-site world coordinates
def world(t,x,y):
    z,fx,fy=camera(t);return ((x-fx)/z+452,(y-fy)/z+640)
def projection(t,x,y):
    z,fx,fy=camera(t);return ((x-452)*z+fx,(y-640)*z+fy)
def world_path(seq):
    return [(t,(*world(t,x,y),ang)) for t,x,y,ang in seq]
# Rocket geometry measured in the initial scene. Each flight is authored as
# world-space keyframes, not independent image-frame objects.
FLIGHTS=[
 dict(n=1,start=0.15,end=3.1,boom=3.10,height=69,width=19,base=(168,629),paint="red",
 path=[(.15,168,629,0),(.7,171,570,-.15),(1.1,168,501,.12),(1.55,132,454,-.7),(2.05,85,479,-1.8),(2.5,44,557,-2.6),(3.10,45,628,-3.0)]),
 dict(n=2,start=4.0,end=5.95,boom=5.95,height=88,width=24,base=(170,629),paint="metal",
 path=[(4,168,629,0),(4.45,172,562,.22),(4.85,231,468,.72),(5.15,281,424,1.5),(5.50,325,503,2.45),(5.95,310,620,3.1)]),
 dict(n=3,start=7.0,end=11.55,boom=11.55,height=123,width=32,base=(168,629),paint="green",
 path=[(7,169,629,0),(7.5,175,517,.04),(8,165,396,.2),(8.5,105,375,-1.65),(9,200,519,1.3),(9.5,275,419,.8),(10,209,358,-.3),(10.5,223,260,-.15),(11.05,240,120,-.04),(11.55,166,739,3.0)]),
 dict(n=4,start=14.45,end=17.05,boom=17.05,height=190,width=43,base=(168,629),paint="blue",
 path=[(14.45,169,635,0),(14.85,193,555,.08),(15.35,205,379,.15),(15.75,206,255,-.25),(16.2,153,231,-1.75),(16.65,115,462,-2.9),(17.05,122,631,3.0)]),
 dict(n=5,start=20.4,end=23.0,boom=23.0,height=248,width=48,base=(168,629),paint="redwhite",
 path=[(20.4,169,630,0),(20.8,184,551,.06),(21.25,231,395,.1),(21.8,241,239,.20),(22.15,272,208,1.1),(22.55,319,375,2.3),(23.0,330,711,3.1)]),
 dict(n=6,start=25.95,end=28.40,boom=None,height=296,width=47,base=(168,629),paint="white",
 path=[(25.95,169,632,0),(26.3,207,511,0),(26.8,251,320,.05),(27.15,257,150,-.16),(27.55,228,154,-.4),(27.9,202,389,.03),(28.40,168,623,0)]),
 dict(n=7,start=31.4,end=36.8,boom=None,height=657,width=58,base=(168,629),paint="stack",
 path=[(31.4,169,632,0),(31.9,169,610,0),(32.5,183,493,0),(33.0,255,286,0),(33.5,271,127,0),(34.2,272,49,0),(35.0,270,51,-.02),(35.7,268,80,-.25),(36.3,231,168,-1.45),(36.8,170,170,-1.55)])
]
for d in FLIGHTS:d["world_path"]=world_path(d["path"])
def flight(d,t): return keys(t,d["world_path"],False)
class Brush:
    """Half-size design coordinates mapped through original Canvas."""
    def __init__(self,canvas,z=1,fx=452,fy=640):
        self.c=canvas
        self.z=z;self.fx=fx;self.fy=fy
    def p(self,x,y):return (2*((x-452)*self.z+self.fx),2*((y-640)*self.z+self.fy))
    def poly(self,pts,col,l=0,op=1,stroke=None,width=1):
        self.c.emit("poly",l,op,points=[self.p(*p) for p in pts],color=col)
        if stroke:self.line(pts+[pts[0]],stroke,width,l+.02,op)
    def rect(self,x,y,w,h,col,l=0,op=1,stroke=None,width=1):
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],col,l,op,stroke,width)
    def line(self,pts,col,w=1,l=0,op=1):
        self.c.emit("line",l,op,points=[self.p(*p) for p in pts],color=col,width=max(.4,2*w*self.z))
    def ellipse(self,x,y,rx,ry,col,l=0,op=1,stroke=None,width=1):
        pts=[(x+math.cos(i*math.tau/32)*rx,y+math.sin(i*math.tau/32)*ry) for i in range(32)]
        self.poly(pts,col,l,op,stroke,width)
    def glow(self,x,y,r,col,l=0,op=.3):
        a,b=self.p(x,y);self.c.emit("glow",l,op,x=a,y=b,radius=max(1,2*r*self.z),color=col)
    def text(self,x,y,s,size,col="#f7f7fa",l=40,op=1,fixed=False,angle=0):
        a,b=self.p(x,y);self.c.emit("text",l,op,x=a,y=b,text=str(s),size=size*(2 if fixed else 2*self.z),color=col,anchor="center",stroke=None,stroke_width=0,angle=angle,label=False)
# static city profile, deterministic seeded windows
rng=random.Random(5415)
CITY=[]
for depth,(n,lo,hi,palette) in enumerate([(50,35,170,("#0c1420","#141824")),(49,45,240,("#111823","#1c2129"))]):
    x=-150
    for k in range(n):
        w=rng.randrange(10,27);h=rng.uniform(lo,hi)*(1.08 if k%7==0 else .7)
        wins=[]
        for yy in range(7,int(h-5),7):
            for xx in range(3,w-1,5):
                if rng.random()<.18:wins.append((xx,yy,rng.uniform(.25,.75)))
        CITY.append((depth,x,w,h,rng.choice(palette),wins));x+=w+rng.randrange(0,6)
MOON_CRATERS=[(-13,-5,8),(-6,9,11),(7,-9,6),(11,8,6),(-4,-14,4),(1,0,4),(-11,16,3)]
def backdrop(c,t,z,fx,fy):
    b=Brush(c); ground=fy-151*z
    horizon=clamp(ground,250,610)
    for i in range(48):
        y=i*H/48;f=clamp(y/max(horizon,1))
        col=color("#030912","#383044",f*f)
        if y>horizon:col=color("#171f28","#050912",clamp((y-horizon)/(H-horizon)))
        b.rect(-10,y,560,H/48+1,col,-100)
    # Moon is deep background, with independent slight camera parallax.
    mx=150+(fx-452)*.06;my=165-(1-z)*12
    b.glow(mx,my,72,"#b7c1cf",-99,.18)
    b.ellipse(mx,my,25,25,"#c1c5c2",-98)
    for i in range(12):
        r=24-i*1.65;b.ellipse(mx-2-i*.12,my-2-i*.15,r,r,color("#c1c5c2","#f6f3df",i/12),-97+i*.001)
    for x,y,r in MOON_CRATERS:
        b.ellipse(mx+x,my+y,r,r*.72,"#9b9e9d",-96,.20)
        b.ellipse(mx+x+1,my+y+1,r*.72,r*.5,"#dbd9ce",-95,.16)
    # city stays recognizable across the pullback; roof heights scale less than foreground
    cz=.64+.36*z
    for depth,x,w,h,col,wins in CITY:
        xx=(x-270)*cz+270+(fx-452)*(.10 if depth==0 else .17)
        base=horizon+depth*3;top=base-h*cz
        layer=-90+depth*2
        b.rect(xx,top,w*cz+1,h*cz,col,layer)
        if int(x)%6==0:b.line([(xx+w*.5*cz,top),(xx+w*.5*cz,top-10*cz)],"#242b33",.55,layer+.05)
        for wx,wy,a in wins:
            b.rect(xx+wx*cz,base-wy*cz,max(.6,.95*cz),max(.8,1.2*cz),"#b7b59c",layer+.1,a*.39)
    # distant industrial perimeter, shoreline and light pools
    b.rect(-20,horizon,580,max(0,fy-horizon),"#181e27",-80)
    b.rect(-10,fy-3,560,H-fy+10,"#080d15",-79)
    for i in range(14):
        f=i/13; yy=mix(fy,H,f)
        b.rect(-10,yy,560,(H-fy)/13+2,color("#151b24","#050911",f),-78)
    # far truss, red aviation lights and stadium floodlights
    for i,(sx,ht) in enumerate([(-40,620),(532,620),(780,670),(-335,700)]):
        q=Brush(c,z,fx,fy)
        tower(q,sx,640,ht,28,False,True,t)
    for x,y in [(34,361),(119,418),(291,417),(522,159)]:
        px,py=projection(t,x,y)
        if -30<px<570 and 0<py<fy:
            b.glow(px,py,33,"#d3b984",-67,.16);b.ellipse(px,py,3.4,3.4,"#fff2bd",-66,.85)
def striped(b,x,y,w,h,l=14):
    b.rect(x,y,w,h,"#26292c",l,1,"#10141a",.75)
    for k in range(-1,int(w/20)+1):
        a=x+20*k
        pts=[(max(x,a),y+h),(max(x,min(x+w,a+11)),y+h),(max(x,min(x+w,a+23)),y),(max(x,min(x+w,a+12)),y)]
        if max(p[0] for p in pts)>min(p[0] for p in pts):b.poly(pts,"#bd9d42",l+.1)
def tower(b,x,bottom,h,w,foreground=True,far=False,t=0):
    col="#777f85" if foreground else "#333e4a";dark="#353b42" if foreground else "#182432"
    l=11 if foreground else -69
    top=bottom-h
    for k in range(max(1,int(h/58))):
        y=bottom-k*58;yt=max(top,y-58)
        b.line([(x,y),(x+w,yt),(x+w,y),(x,yt)],dark,1.3,l, .8)
        b.line([(x,y),(x+w,y)],col,1.1,l+.1,.8)
        if foreground:b.line([(x+w,y),(x+w+12,y-8)],"#a2a6a5",1,l+.2)
    b.line([(x,bottom),(x,top),(x+w,top),(x+w,bottom)],col,1.9,l+.25)
    b.line([(x+12,bottom),(x+12,top+15)],dark,1.2,l+.15)
    if foreground:
        for y in (bottom-135,bottom-255,bottom-385):
            if y<top:continue
            b.poly([(x-2,y),(x+w,y),(x+w+20,y+23),(x+12,y+23)],"#584c33",l+.4,1,"#292923",1)
            b.line([(x-2,y),(x+w,y)],"#9a8a61",1,l+.5)
        # moving crane jib and suspended hook
        angle=-.22+.15*math.sin(t*1.3)
        end=(x+w+44*math.cos(angle),top-12+44*math.sin(angle))
        b.line([(x+w,top+1),(x+w,top-12),end],"#a18a38",4,l+.6)
        b.line([(x+w,top-12),end],"#dad19a",1,l+.7)
        hx,hy=end;length=32+13*math.sin(t*1.1)
        b.line([(hx,hy),(hx,hy+length),(hx-4,hy+length+4),(hx-8,hy+length)],"#909396",1.4,l+.7)
    elif far:
        b.glow(x+w*.5,top+12,36,"#dd3c32",l+.2,.3)
        b.ellipse(x+w*.5,top+12,2.2,2.2,"#ff7162",l+.3,.85)
def crate(b,x,y,w,h,paint,l=15):
    d=8
    b.poly([(x,y),(x+d,y-d),(x+w+d,y-d),(x+w,y)],color(paint,"#c5bca6",.23),l,1,"#151719",1)
    b.poly([(x+w,y),(x+w+d,y-d),(x+w+d,y+h-d),(x+w,y+h)],color(paint,"#0b0d10",.3),l+.02,1,"#151719",1)
    b.rect(x,y,w,h,paint,l+.04,1,"#151719",1)
    b.line([(x+3,y+4),(x+w-3,y+4)],color(paint,"#e1d4b9",.25),.8,l+.05)
def environment(b,t):
    # concrete site retaining wall with joints and railings
    for i in range(-2,9):
        x=i*95
        b.rect(x,499,94,56,"#252b35",-10,1,"#171d27",1)
        b.line([(x+1,501),(x+92,501)],"#3d4350",.9,-9)
    for y in (489,502):b.line([(-300,y),(1000,y)],"#383e4a",1.4,-8)
    for x in range(-280,1000,35):b.line([(x,480),(x,502)],"#3e444b",1,-8)
    # ground pad lines and left pad
    b.rect(-300,639,1300,6,"#3d3a31",-6)
    b.rect(-300,646,1300,3,"#6c5a35",-6.1,.75)
    tower(b,35,634,514,65,True,False,t)
    striped(b,49,469,165,14,13)
    b.rect(184,483,29,73,"#2b3037",12,1,"#181d22",1)
    b.poly([(213,483),(222,473),(222,548),(213,556)],"#20252e",12.1)
    b.poly([(91,623),(164,615),(251,621),(231,650),(80,650)],"#555a60",12,1,"#24282e",1)
    striped(b,81,645,156,10,12.5)
    b.ellipse(452,623,94,20,"#232a31",12,1,"#131820",1)
    b.ellipse(452,618,89,17,"#42464c",12.1,1,"#62615b",1)
    for i in range(14):
        a=i*math.tau/14;cx=452+89*math.cos(a);cy=618+17*math.sin(a)
        b.line([(cx-5,cy-1),(cx+5,cy+1)],"#b8a54d",2.1,12.2)
    # crates, tires, materials, rolling work bench, fuel canisters
    crate(b,13,594,62,33,"#586557")
    crate(b,-27,566,46,25,"#875442")
    crate(b,189,611,42,21,"#6b6e57")
    crate(b,218,610,45,21,"#912b27")
    crate(b,239,634,26,23,"#8a2927")
    crate(b,292,571,36,52,"#343d44")
    for yy in (580,592,604):b.line([(294,yy),(326,yy)],"#1b2127",1.0,16)
    for xx in (298,322):b.ellipse(xx,626,3,3,"#161a20",16)
    b.text(251,644,"TNT",5,"#e8d2bb",17)
    for x in (10,72,91):
        b.ellipse(x,618,18,6,"#080b10",16);b.ellipse(x,618,11,3,"#343a3d",16.1)
    b.poly([(-10,583),(39,579),(53,584),(40,593),(-10,604)],"#b68a50",15.5,1,"#3e3327",1)
    for x,y,col in [(35,565,"#4e6670"),(5,552,"#9d4935")]:
        b.rect(x-12,y,24,38,col,15,1,"#2b3337",1);b.ellipse(x,y,12,3,color(col,"#b4b7ad",.2),15.1,1,"#20252a",.7)
def rocket(b,x,y,h,w,angle,paint,n=None,l=22,flame=0,t=0):
    """All parts live in rocket-local space; base anchor is nozzle exit."""
    ca,sa=math.cos(angle),math.sin(angle)
    def pt(u,v):return (x+u*ca-v*sa,y+u*sa+v*ca)
    def poly(pts,col,layer=l,op=1,stroke=None,width=1):b.poly([pt(*p) for p in pts],col,layer,op,stroke,width)
    def line(pts,col,width=1,layer=l,op=1):b.line([pt(*p) for p in pts],col,width,layer,op)
    hw=w/2;nh=h*.24;bottom=-h*.05;shoulder=-h+nh
    if paint in ("green","blue"):nh=h*.20;shoulder=-h+nh
    # Fins and bell have separate silhouettes
    fin="#b31727" if paint not in ("blue","green","metal","white") else {"blue":"#a4b3be","green":"#81947d","metal":"#889299","white":"#2e343b"}[paint]
    for side in (-1,1):
        poly([(side*hw,-h*.20),(side*(hw+w*.78),-h*.11),(side*(hw+w*.78),-h*.035),(side*hw,-h*.02)],fin,l,1,"#171b21",1)
        line([(side*hw,-h*.20),(side*(hw+w*.78),-h*.11)],color(fin,"#f0c8ba",.16),.8,l+.02)
    poly([(-hw*.34,bottom),(-hw*.5,-h*.004),(-hw*.62,0),(hw*.62,0),(hw*.5,-h*.004),(hw*.34,bottom)],"#c2c4c6",l+.1,1,"#323740",.8)
    poly([(-hw,shoulder),(-hw,bottom),(hw,bottom),(hw,shoulder)],"#e5e5e6",l+.2,1,"#30343b",1)
    # Curved-cylinder highlights using strips, not a flat rectangle
    for i in range(24):
        u0=-hw+i*w/24;u1=u0+w/24+.10;u=(u0+u1)/w
        light=clamp(.27+.73*math.exp(-((u+.16)/.66)**2))
        base="#ebebed"
        if paint=="green":base="#728d74"
        elif paint=="blue":base="#5376a8"
        elif paint=="red":base="#be3338"
        elif paint=="metal":base="#b7b9b8"
        col=color("#555c63",base,light)
        poly([(u0,shoulder),(u1,shoulder),(u1,bottom),(u0,bottom)],col,l+.22)
    # pointed ogive with curved side and independently shaded strips
    def rad(v):return hw*math.sqrt(max(0,1-(v/nh)**2))
    nosecol="#c92431" if paint in ("green","redwhite") else "#ebebed"
    if paint=="blue":nosecol="#c28155"
    for j in range(18):
        a=j/18;b0=(j+1)/18
        r0=rad(a*nh);r1=rad(b0*nh)
        v0=shoulder-a*nh;v1=shoulder-b0*nh
        for i in range(12):
            k0=-1+2*i/12;k1=-1+2*(i+1)/12
            light=.30+.70*math.exp(-((k0+.2)/.8)**2)
            poly([(k0*r0,v0),(k1*r0,v0),(k1*r1,v1),(k0*r1,v1)],color("#777b82",nosecol,light),l+.23)
    line([(-hw,shoulder),(hw,shoulder)],"#41454a",.8,l+.3)
    if paint in ("white","redwhite","stack","perfection"):
        for i,(v,hh,col) in enumerate([(shoulder+h*.05,h*.05,"#181c22"),(shoulder+h*.105,h*.009,"#af2334"),(-h*.27,h*.009,"#a92838")]):
            poly([(-hw,v),(hw,v),(hw,v+hh),(-hw,v+hh)],col,l+.33)
        if h>130:
            px,py=pt(0,shoulder+h*.19)
            b.ellipse(px,py,w*.17,w*.17,"#252c38",l+.4,1,"#777f87",.85)
            b.ellipse(px-1,py-1,w*.135,w*.135,"#465362",l+.41,1,"#cdd1d4",.65)
            b.line([(px-w*.08,py+w*.06),(px+w*.07,py-w*.07)],"#81929f",.65,l+.42)
    if paint=="blue":
        v=-h*.61
        poly([(-hw,v),(hw,v),(hw,v+h*.20),(-hw,v+h*.20)],"#9b5c37",l+.34)
        line([(-hw,v),(hw,v)],"#d5a072",1.1,l+.35)
    if paint=="red":
        v=-h*.40;poly([(-hw,v),(hw,v),(hw,v+h*.20),(-hw,v+h*.20)],"#b4b6b5",l+.35)
    if n and n>=4:
        px,py=pt(0,-h*.45)
        b.text(px,py,n,max(13,w*.50),"#151a22" if paint!="blue" else "#ecedef",l+.5,angle=angle)
    if flame>0:
        length=(28+h*.18)*flame*(1+.12*math.sin(t*81))
        tip=pt(0,length)
        bx,by=pt(0,4)
        b.glow(bx,by,min(90,24+w*.8),"#ff9c37",l-.3,.32*flame)
        poly([(-hw*.40,-1),(-hw*.61,length*.22),(-hw*.25,length*.73),(0,length),(hw*.26,length*.72),(hw*.61,length*.18),(hw*.40,-1)],"#ff883b",l+.6,.96)
        poly([(-hw*.24,-1),(-hw*.29,length*.25),(0,length*.84),(hw*.28,length*.26),(hw*.24,-1)],"#ffe9ae",l+.7,.98)
        poly([(-hw*.12,-2),(0,length*.58),(hw*.12,-2)],"#fffef0",l+.8)
    return pt(0,-h)
# Pose states: positions of joints, calibrated to reference 540px sample.
# Origin at feet. Knees and feet are authored independently; no uniform sliding.
POSES={
"stand":dict(hip=(0,-51),shoulder=(0,-99),head=(0,-119),neck=(0,-108),near_knee=(4,-26),far_knee=(-4,-26),near_ankle=(7,-3),far_ankle=(-5,-3),near_toe=(12,0),far_toe=(0,0),near_elbow=(8,-78),far_elbow=(-8,-77),near_hand=(22,-69),far_hand=(-3,-55)),
"work":dict(hip=(4,-47),shoulder=(-8,-84),head=(-17,-101),neck=(-11,-92),near_knee=(23,-27),far_knee=(-5,-24),near_ankle=(6,-3),far_ankle=(-11,-3),near_toe=(14,0),far_toe=(-4,0),near_elbow=(5,-59),far_elbow=(-19,-59),near_hand=(-12,-49),far_hand=(-34,-49)),
"crouch":dict(hip=(0,-35),shoulder=(-19,-72),head=(-28,-86),neck=(-23,-79),near_knee=(27,-20),far_knee=(-13,-15),near_ankle=(7,-3),far_ankle=(-17,-3),near_toe=(14,0),far_toe=(-10,0),near_elbow=(-4,-45),far_elbow=(-27,-45),near_hand=(-20,-32),far_hand=(-41,-33)),
"recoil":dict(hip=(4,-44),shoulder=(15,-84),head=(19,-103),neck=(17,-93),near_knee=(-17,-21),far_knee=(22,-25),near_ankle=(-2,-3),far_ankle=(35,-3),near_toe=(5,0),far_toe=(42,0),near_elbow=(37,-65),far_elbow=(-6,-73),near_hand=(48,-86),far_hand=(-14,-99)),
"climb":dict(hip=(0,-47),shoulder=(-3,-94),head=(-3,-113),neck=(-3,-103),near_knee=(21,-32),far_knee=(-11,-18),near_ankle=(1,-23),far_ankle=(-9,-3),near_toe=(-7,-22),far_toe=(-17,0),near_elbow=(-19,-96),far_elbow=(11,-119),near_hand=(-31,-115),far_hand=(-9,-139)),
"ride":dict(hip=(0,-31),shoulder=(-5,-70),head=(-10,-89),neck=(-7,-79),near_knee=(18,-14),far_knee=(-20,-17),near_ankle=(8,1),far_ankle=(-10,1),near_toe=(16,3),far_toe=(-17,3),near_elbow=(16,-52),far_elbow=(-23,-51),near_hand=(8,-33),far_hand=(-15,-31)),
"fall":dict(hip=(0,-44),shoulder=(16,-82),head=(23,-101),neck=(20,-92),near_knee=(-27,-39),far_knee=(16,-9),near_ankle=(-45,-19),far_ankle=(25,1),near_toe=(-39,-15),far_toe=(32,4),near_elbow=(38,-63),far_elbow=(-4,-104),near_hand=(56,-79),far_hand=(-18,-119)),
"hang":dict(hip=(0,-44),shoulder=(0,-88),head=(0,-106),neck=(0,-96),near_knee=(7,-23),far_knee=(-8,-23),near_ankle=(11,-3),far_ankle=(-12,-3),near_toe=(17,0),far_toe=(-6,0),near_elbow=(14,-109),far_elbow=(-14,-109),near_hand=(21,-134),far_hand=(-21,-134))
}
def pose_at(t,seq):
    # seq=(time,(x,y),pose), smooth local blend while following position
    a=seq[0];b=seq[0]
    for q in seq[1:]:
        b=q
        if t<=q[0]:break
        a=q
    u=smooth((t-a[0])/max(.0001,b[0]-a[0]))
    if t>=seq[-1][0]:a=b=seq[-1];u=0
    pos=lerp(a[1],b[1],u)
    p={k:lerp(POSES[a[2]][k],POSES[b[2]][k],u) for k in POSES["stand"]}
    return pos,p
def actor(b,pos,p,name,flip=1,clip=False,scale=1,rotation=0):
    x,y=pos
    ca,sa=math.cos(rotation),math.sin(rotation)
    def transform(q):
        u=q[0]*flip*scale;v=q[1]*scale
        return (2*(x+u*ca-v*sa),2*(y+u*sa+v*ca))
    pose={k:transform(v) for k,v in p.items()}
    # Exact original EP01 drawing function; caller supplies new task poses.
    ac=Canvas({"zoom":b.z,"cx":0,"cy":0,"dx":2*(b.fx-452*b.z),"dy":2*(b.fy-640*b.z)})
    _draw_actor(ac,pose,"hero",layer=31,opacity=1,scale=.72*scale)
    b.c.commands.extend(ac.commands)
    hx,hy=p["head"];lx=x+hx*flip*scale;ly=y+hy*scale-30
    if rotation:ly=y-130*scale
    if clip:
        # the perfectionist holds a checklist rather than changing vehicle state
        hnd=p["near_hand"];cx=x+hnd[0]*flip*scale;cy=y+hnd[1]*scale
        b.poly([(cx-5,cy-12),(cx+11,cy-9),(cx+8,cy+12),(cx-8,cy+9)],"#e0d4b7",35,1,"#6b6557",1)
        for j in range(4):b.line([(cx-2,cy-7+j*4),(cx+6,cy-5+j*4)],"#9a9886",.6,35.2)
    return (lx,ly,name)
ACT=[
(0,(281,653),"work"),(.55,(280,653),"stand"),(1.5,(279,653),"stand"),(2.7,(276,653),"crouch"),(3.12,(290,653),"recoil"),(3.6,(273,653),"work"),(4.5,(278,653),"stand"),(5.55,(278,653),"recoil"),(6,(293,653),"crouch"),(6.7,(245,653),"work"),(7.2,(271,653),"stand"),(8.2,(275,653),"recoil"),(9,(271,653),"crouch"),(10,(275,653),"stand"),(11.6,(311,653),"fall"),(12.2,(259,653),"crouch"),(13.1,(243,653),"work"),(13.9,(170,495),"climb"),(14.4,(168,436),"ride"),(17.1,(303,653),"fall"),(17.6,(284,653),"crouch"),(18.2,(252,653),"work"),(19.1,(168,427),"climb"),(20.4,(168,381),"ride"),(23.9,(269,650),"hang"),(24.2,(250,653),"work"),(25.7,(168,333),"climb"),(25.95,(168,333),"ride"),(28.4,(168,333),"ride"),(29.1,(168,333),"climb"),(30.0,(168,-28),"ride"),(31.4,(168,-28),"ride")]
PERF=[(0,(345,641),"stand"),(1.4,(346,641),"work"),(2.8,(345,641),"stand"),(3.2,(354,641),"recoil"),(4,(350,641),"crouch"),(5.3,(353,641),"stand"),(6,(366,641),"recoil"),(6.9,(349,641),"stand"),(8.5,(350,641),"work"),(10.5,(351,641),"stand"),(11.6,(365,641),"recoil"),(12.4,(350,641),"crouch"),(13.6,(350,641),"stand"),(15.3,(350,641),"work"),(17.2,(356,641),"recoil"),(18.3,(350,641),"stand"),(19.5,(352,641),"crouch"),(20.9,(350,641),"stand"),(23.2,(357,641),"recoil"),(24.4,(350,641),"work"),(25.8,(350,641),"stand"),(27.6,(354,641),"crouch"),(29.5,(350,641),"work"),(31.4,(350,641),"stand"),(32.3,(353,641),"recoil"),(36.8,(350,641),"stand")]
def smoke(b,d,t):
    if t<d["start"]:return
    # Keep the original plume trajectory in world space. Trail expands, thins and
    # drifts with age, not a single rigid grey polygon attached to the rocket.
    end=min(t,d["end"])
    step=.105 if d["n"]<7 else .075
    max_age=7 if d["n"]<7 else 15
    start=max(d["start"],t-max_age)
    for i in range(int(max(0,end-start)/step)+1):
        s=start+i*step;x,y,a=flight(d,s);age=t-s
        r=(6+d["width"]*.12+age*4)*(1+.15*math.sin(s*16))
        drift=math.sin(s*5+age*.4)*age*2
        op=clamp(.55*(1-age/max_age),0,.55)
        if d["n"]==7:
            r=14+age*4.4;op=max(.25,.8-age*.06);drift=math.sin(s*2)*3
        b.glow(x+drift,y+9+age*6,r*2.05,"#9a9ba0",19,op)
        b.glow(x+drift+math.sin(s*11)*r*.35,y+9+age*6,r*1.20,"#c4c1be",19.1,op*.48)
    # Ground wash when ignition occurs.
    age=t-d["start"]
    if 0<=age<=1.4:
        for j in range(12):
            r=(14+age*15)*(1+j*.03);x=168+math.sin(j*5.9)*(20+age*93)
            b.glow(x,632-math.sin(j)*r*.3,r*1.9,"#b7b3ac",20,.38*(1-age/1.5))
def explosion(b,x,y,t,hit,power=1):
    age=t-hit
    if not 0<=age<=2.4:return
    rnd=random.Random(int(hit*100)+511)
    if age<.13:b.glow(x,y,260*power,"#ffe7aa",60,.78*(1-age/.14))
    for j in range(15):
        a=rnd.uniform(0,math.tau);v=rnd.uniform(25,100)*power
        xx=x+math.cos(a)*v*age;yy=y+math.sin(a)*v*age-28*age
        r=(12+age*31+rnd.uniform(0,22))*power
        fade=clamp(1-age/2.4)
        b.glow(xx,yy,r*1.6,"#87858b",23,.36*fade)
        if age<.70:
            b.glow(xx,yy,r*1.3,"#f99045",24,.74*(1-age/.7))
            b.glow(xx,yy,r*.80,"#fff1a6",24.1,.81*(1-age/.65))
    for j in range(14):
        a=rnd.uniform(-math.pi,0);v=rnd.uniform(80,245)*power
        xx=x+math.cos(a)*v*age;yy=y+math.sin(a)*v*age+155*age*age
        if yy>640:yy=640
        u=age*rnd.uniform(-7,7);w=rnd.uniform(4,15);h=rnd.uniform(2,6)
        pts=[(xx+px*math.cos(u)-py*math.sin(u),yy+px*math.sin(u)+py*math.cos(u)) for px,py in [(-w,-h),(w,-h),(w,h),(-w,h)]]
        b.poly(pts,rnd.choice(["#9e7751","#9e9b91","#4d585d","#952f30"]),26,clamp(1-age/2.4), "#1c1e20",.8)
    if age<.32:
        for j in range(12):
            a=rnd.uniform(0,math.tau);r=age*200+rnd.uniform(10,35)
            b.line([(x+math.cos(a)*r,y+math.sin(a)*r),(x+math.cos(a)*(r+42),y+math.sin(a)*(r+42))],"#fff4c3",.8,59,clamp(1-age/.32))
def reflect(c,commands,floor):
    # Reflections are derived from the authored geometry, not from source pixels.
    # World-to-screen already happened in Canvas/Brush, so the reflection plane
    # remains stable through camera zoom.
    for j,q in enumerate(commands):
        if q["kind"]=="text":continue
        p=dict(q);p["layer"]=-45+j*.00008;p["opacity"]=q["opacity"]*.45
        if q["kind"] in ("poly","line"):
            pts=q["points"]
            if min(y for x,y in pts)>floor+12:continue
            p["points"]=[(x+math.sin(y*.027)*1.5,2*floor-y+math.sin(x*.028)*1.7) for x,y in pts]
        elif q["kind"]=="glow":
            p["y"]=2*floor-q["y"];p["opacity"]*=.48
        c.commands.append(p)
def assemble(frame):
    t=frame/FPS;z,fx,fy=camera(t)
    c=Canvas()
    backdrop(c,t,z,fx,fy);b=Brush(c,z,fx,fy)
    begin=len(c.commands)
    environment(b,t)
    # static perfectionist rocket persists across all experiments
    rocket(b,452,611,454,65,0,"perfection",l=21,t=t)
    active=None
    for d in FLIGHTS:
        if d["start"]<=t<=d["end"]:active=d
        smoke(b,d,t)
        if d["boom"] is not None:
            x,y,_=flight(d,d["end"]);explosion(b,x,y,t,d["boom"],.9+d["n"]*.10)
    # Staged construction and ignition. V6 returns; V7 incorporates the capsule.
    future=next((d for d in FLIGHTS if t<d["start"]),None)
    top=None;launch=None
    if active:
        d=active;x,y,a=flight(d,t);launch=(x,y,a)
        f=1 if t-d["start"]>.10 else clamp((t-d["start"])/.10)
        if d["n"]==7:
            top=rocket(b,x,y,470,58,a,"white",7,l=22,flame=f,t=t)
            # upper stage aligned with the booster axis
            u,v=top;top=rocket(b,u,v,182,30,a,"white",6,l=22.9,t=t)
        else:
            top=rocket(b,x,y,d["height"],d["width"],a,d["paint"],d["n"],l=22,flame=f if d["n"]!=6 or t<27.2 or t>27.85 else 0,t=t)
    elif future:
        d=future;age=d["start"]-t
        if age<2.5 or d["n"]==1:
            built=clamp((2.5-age)/.55)
            h=d["height"]*(.48+.52*built)
            if d["n"]==7:
                top=rocket(b,168,629,470,58,0,"white",7,t=t)
                top=rocket(b,*top,182,30,0,"white",6,l=22.9,t=t)
            else:top=rocket(b,168,629,h,d["width"],0,d["paint"],d["n"],t=t)
    # Actor action, parachute and rocket rider. Preserve one actor identity.
    apos,ap=pose_at(t,ACT);rot=0;ascale=1
    if active and active["n"] in (4,5,6,7) and top:
        if active["n"]!=5 or t<21.9:
            apos=(top[0],top[1]+1);ap=POSES["ride"];rot=launch[2] if launch else 0
            if active["n"]>=6:ascale=.84
    if 21.9<=t<24.0:
        p=keys(t,[(21.9,(270,245)),(22.3,(290,290)),(23.1,(304,410)),(24,(280,620))],True)
        apos=world(t,*p);ap=POSES["hang"]
        px,py=apos;yy=py-140;rr=64
        for j in range(9):
            a=math.pi+j*math.pi/9;aa=math.pi+(j+1)*math.pi/9
            b.poly([(px,yy),(px+rr*math.cos(a),yy+rr*.55*math.sin(a)),(px+rr*math.cos(aa),yy+rr*.55*math.sin(aa))],"#d12a32" if j%2==0 else "#efeff2",28)
        b.line([(px-rr,yy),(px-21,py-131)],"#c1c3c4",.8,28.1)
        b.line([(px+rr,yy),(px+21,py-131)],"#c1c3c4",.8,28.1)
    if 16.2<=t<17.4:
        p=keys(t,[(16.2,(154,182)),(16.7,(249,409)),(17.4,(312,653))],True)
        apos=world(t,*p);ap=POSES["fall"];rot=(t-16.2)*3
    labels=[actor(b,apos,ap,"ACTION TAKER",flip=1,rotation=rot,scale=ascale)]
    ppos,pp=pose_at(t,PERF);labels.append(actor(b,ppos,pp,"PERFECTIONIST",flip=1,clip=True))
    foreground=list(c.commands[begin:])
    reflect(c,foreground,2*fy)
    # labels keep reference black background and white type; no source watermark.
    for x,y,txt in labels:
        sx,sy=b.p(x,y)
        if z<.20 or not(-20<sx<1100 and 0<sy<1920):continue
        lb=Brush(c);xx=sx/2;yy=sy/2
        size=clamp(13*z,8,15);width=len(txt)*size*.58+13
        lb.rect(xx-width/2,yy-11*z,width,22*z,"#090b10",70,.83)
        lb.text(xx,yy,txt,size,"#f4f4f5",71)
    # camera flash and fade. Reference ends in a fade, not a new title.
    if t>=36.35:c.overlay("#000000",smooth((t-36.35)/.45))
    return c,dict(frame=frame,t=t,camera=[z,fx,fy],active=active["n"] if active else None,actors=[list(apos),list(ppos)],commands=len(c.commands))
def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    a=argparse.ArgumentParser();a.add_argument("--frames");a.add_argument("--start",type=int,default=0);a.add_argument("--end",type=int,default=COUNT);a.add_argument("--width",type=int,default=1440);a.add_argument("--samples",type=int,default=32);a.add_argument("--threads",type=int,default=4);a.add_argument("--out",required=True);ns=a.parse_args(args)
    fs=list(map(int,ns.frames.split(","))) if ns.frames else list(range(ns.start,ns.end))
    assert len(set(fs))==len(fs) and all(0<=f<COUNT for f in fs)
    out=Path(ns.out);out.mkdir(parents=True,exist_ok=True)
    renderer=BlenderCanvas(ns.width,round(ns.width*16/9),ns.samples,ns.threads)
    manifest=[]
    for f in fs:
        start=time.monotonic();c,meta=assemble(f)
        path=out/f"frame_{f:06d}.png";renderer.render(c,path,f)
        meta.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,seconds=round(time.monotonic()-start,3))
        manifest.append(meta);(out/"manifest.json").write_text(json.dumps(manifest,indent=2))
        print("FRAME_DONE",json.dumps(meta),flush=True)
if __name__=="__main__":main()
