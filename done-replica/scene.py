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
sys.path.insert(0,str(Path(__file__).resolve().parent))
from canvas import Canvas
from native_fx import NativeFXCanvas as BlenderCanvas
from motion import _draw_actor
FPS=30
COUNT=1104
# Neutral linear-light exposure curve measured from reference sky over all frames.
_FLASH_SPANS=[[86,[0,0.0757,0.0353,0.0155,0]],[171,[0,0.1241,0.0641,0.027,0.0111,0]],[341,[0,0.65,0.5889,0.4091,0.2678,0.1634,0.1063,0.0572,0.0304,0.0184,0.0086,0]],[479,[0,0.0073,0.0139,0.0205,0.0235,0.0265,0.027,0.027,0.027,0.0256,0.024,0.0254,0.0254,0.0206,0.0206,0.0208,0.0203,0.0203,0.019,0.0167,0.0167,0.0175,0.0172,0.0168,0.0155,0.0155,0.0153,0.0144,0.0143,0.0132,0.0128,0.0118,0.0118,0.011,0.2879,0.1795,0.1131,0.0696,0.0398,0.0237,0.0145,0.0124,0.0116,0.0113,0.0104,0.0103,0.0094,0.0085,0.0085,0.0085,0.0077,0.0075,0.0074,0]],[682,[0,0.0304,0.0202,0.0117,0]],[858,[0,0.082,0]],[937,[0,0.0362,0.146,0.1161,0.0961,0.0744,0.0562,0.0497,0.0356,0.027,0.0239,0.0174,0.0153,0.0103,0.0087,0.0087,0.0087,0.0087,0.0087,0.008,0.008,0.0078,0.0077,0]]]
FLASH_ALPHA={start+i:alpha for start,values in _FLASH_SPANS for i,alpha in enumerate(values) if alpha>0}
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
CAM=[(0,(1,452,640)),(.5,(.98,449,649)),(1,(.96,449,657)),(1.5,(.95,450,655)),(2,(.94,451,649)),(2.5,(.93,453,640)),(3,(.97,456,634)),(3.5,(1.05,504,627)),(4,(1.03,490,629)),(4.5,(.92,451,638)),(5,(.91,422,644)),(5.5,(.85,418,628)),(6,(1.04,478,629)),(6.5,(1.15,517,636)),(7,(1.08,503,650)),(7.5,(.91,488,694)),(8,(.87,478,681)),(8.5,(.80,448,619)),(9,(.66,388,678)),(9.5,(.49,386,834)),(10,(.45,398,1030)),(10.5,(.45,422,1010)),(11,(.52,454,805)),(11.5,(.62,470,645)),(12,(.68,481,644)),(12.5,(.88,506,659)),(13,(.92,518,658)),(13.5,(.91,514,664)),(14,(.91,510,676)),(14.5,(.88,490,739)),(15,(.80,466,867)),(15.5,(.75,440,1002)),(16,(.85,420,766)),(16.5,(.67,425,614)),(17,(.52,429,614)),(17.5,(.69,451,626)),(18,(.81,500,657)),(18.5,(.80,498,674)),(19,(.75,500,684)),(19.5,(.78,501,689)),(20,(.80,478,733)),(20.5,(.63,430,900)),(21,(.49,400,1020)),(21.5,(.40,370,925)),(22,(.33,346,864)),(22.5,(.34,342,859)),(23,(.43,365,821)),(23.5,(.70,478,685)),(24,(.86,480,655)),(24.5,(.77,475,690)),(25,(.72,474,702)),(25.5,(.71,463,695)),(26,(.72,424,865)),(26.5,(.53,395,1008)),(27,(.44,379,1032)),(27.5,(.46,385,985)),(28,(.62,410,811)),(28.5,(.72,437,666)),(29,(.46,450,695)),(29.5,(.32,368,718)),(30,(.37,380,737)),(30.5,(.44,377,735)),(31,(.47,379,735)),(31.5,(.47,380,737)),(32,(.25,363,774)),(32.5,(.16,319,846)),(33,(.12,304,881)),(33.33,(.103,298,891)),(33.7,(.083,290,866)),(34.2,(.065,284,841)),(35,(.049,284,816)),(36,(.045,283,810)),(36.8,(.044,283,808))]
def curve_keys(t,seq):
    """Shape-preserving cubic interpolation: no stop at every sample or overshoot."""
    if t<=seq[0][0]:return seq[0][1]
    if t>=seq[-1][0]:return seq[-1][1]
    i=next(k for k in range(len(seq)-1) if seq[k][0]<=t<=seq[k+1][0])
    a,p=seq[i];b,q=seq[i+1];h=b-a;u=(t-a)/h
    vals=[]
    for j,(v,w) in enumerate(zip(p,q)):
        d=(w-v)/h
        d0=(v-seq[i-1][1][j])/(a-seq[i-1][0]) if i else d
        d1=(seq[i+2][1][j]-w)/(seq[i+2][0]-b) if i+2<len(seq) else d
        m0=0 if d0*d<=0 else 2*d0*d/(d0+d)
        m1=0 if d1*d<=0 else 2*d1*d/(d1+d)
        vals.append((2*u**3-3*u*u+1)*v+(u**3-2*u*u+u)*h*m0+(-2*u**3+3*u*u)*w+(u**3-u*u)*h*m1)
    return tuple(vals)
# Corrections from source-coordinate measurements. The foreground camera is
# allowed to leave the entire launch pad below frame during high-altitude shots.
_CAM_FIX={9.5:(.49,383,840),10:(.45,387,965),10.5:(.42,392,1105),
          11:(.52,435,887),11.5:(.62,468,630),14.5:(.87,493,735),
          15:(.80,465,845),15.5:(.75,440,1000),16:(.85,421,855),
          16.5:(.67,421,642),17:(.52,427,615),17.5:(.69,451,628),
          20.5:(.61,421,1010),21:(.55,423,1390),21.5:(.50,410,1510),
          22:(.42,340,1440),22.5:(.30,270,1080),23:(.27,279,810),
          23.5:(.60,358,699),24:(.86,475,652),25.5:(.71,465,700),
          26:(.57,410,848),26.5:(.57,398,1395),27:(.49,374,1500),
          27.5:(.46,383,1360),28:(.62,392,887),28.5:(.72,438,674),
          29:(.46,410,710),29.5:(.32,368,718),30:(.37,375,736),
          30.5:(.44,378,735),31:(.47,379,735),31.5:(.47,379,736),
          32:(.25,363,775),32.5:(.16,319,850),33:(.12,305,879),
          33.33:(.103,298,888),33.7:(.083,290,866),34.2:(.065,284,841),
          35:(.049,284,816),36:(.045,283,810)}
CAM=[(t,_CAM_FIX.get(t,p)) for t,p in CAM]
# Source porthole/body-band fit, high-confidence visible samples only.
_MEASURED_CAMERA={0.5:(0.9975,449.9,649.07),1:(0.9475,448,650.37),1.5:(0.96,450.48,659.04),2:(0.935,449.53,647.69),2.5:(0.935,451.53,641.69),3:(0.9725,456.95,639.72),4:(1.085,497.23,633.79),4.5:(1.01,462.38,641.74),5:(0.9225,423.06,651.02),5.5:(0.91,416.58,638.34),6:(1.01,464.38,631.74),7.5:(0.9475,486,684.37),8:(0.885,475.63,696.99),8.5:(0.8475,460.2,626.97),11.5:(0.66,471.08,644.84),12:(0.6975,472.5,644.87),12.5:(0.8975,506.11,661.66),14.5:(0.86,492.68,711.64),15:(0.8225,471.25,839.62),15.5:(0.7975,452.31,974.27),16:(0.8225,425.25,845.62),16.5:(0.7475,420.4,617.57),17:(0.5725,425.75,614.12),17.5:(0.6475,442.61,616.16),18:(0.835,493.73,652.29),18.5:(0.8725,501.15,676.32),19:(0.86,502.68,693.64),19.5:(0.835,503.73,690.29),20:(0.8225,489.25,701.62),23:(0.2975,279.31,777.26),23.5:(0.585,358.23,700.79),24:(0.8725,475.15,650.32),24.5:(0.7725,471.36,678.91),25:(0.7475,468.4,705.57),25.5:(0.7475,466.4,705.57),28.5:(0.7475,440.4,667.57),29:(0.5725,407.75,696.12),29.5:(0.3725,370.15,715.32),30:(0.4225,374.06,738.01),30.5:(0.46,377.48,734.04),31:(0.485,378.43,739.39),32:(0.3725,364.15,761.32)}
CAM=[(t,_MEASURED_CAMERA.get(t,p)) for t,p in CAM]
# F482-F512: measured contiguous white silhouette of the fixed right rocket.
# Fit against F0 body span (223px at 270x480) and nozzle/floor offset.
# Extra anchors eliminate the delayed camera return in the #4 crash.
_R06D_CAMERA={482:(.8251,421,793.45),485:(.8251,417,717.45),
 486:(.8251,417,697.45),489:(.8117,417,641.10),
 491:(.7892,417,622.52),494:(.7578,419,617.70),
 497:(.7220,421,616.77),500:(.6861,423,615.84),
 505:(.6323,424,616.44),510:(.5830,425,617.16),512:(.5740,425,616.92)}
CAM=sorted(dict(CAM+[(f/30,p) for f,p in _R06D_CAMERA.items()]).items())
def camera(t): return curve_keys(t,CAM)
# screen in 540x960 at a given moment to unzoomed launch-site world coordinates
def world(t,x,y):
    z,fx,fy=camera(t);return ((x-fx)/z+452,(y-fy)/z+640)
def projection(t,x,y):
    z,fx,fy=camera(t);return ((x-452)*z+fx,(y-640)*z+fy)
def world_path(seq):
    return [(t,(*world(t,x,y),ang)) for t,x,y,ang in seq]
# Rocket geometry measured in the initial scene. Each flight is authored as
# world-space keyframes, not independent image-frame objects.
# Measured screen nozzle anchors (540x960 design plane), times aligned to
# source frames and visible flash peaks. Interpolate continuously, then map
# the anchors into the same world coordinate system as the launch site.
FLIGHTS=[
 dict(n=1,start=.20,end=2.90,boom=2.90,height=69,width=19,paint="red",
  path=[(.20,168,629,0),(.5,175,565,-.02),(1,180,483,-.02),(1.5,166,437,-.40),(2,144,435,-1.48),(2.5,123,538,-2.50),(2.9,110,609,-3.0)]),
 dict(n=2,start=4.20,end=5.733333,boom=5.733333,height=88,width=22,paint="metal",
  path=[(4.20,186,634,0),(4.5,185,616,.14),(4.8,211,492,.65),(5,253,449,1.50),(5.25,280,432,2.00),(5.5,300,516,2.75),(5.733333,313,626,3.05)]),
 dict(n=3,start=7.07,end=11.40,boom=11.40,height=120,width=30,paint="green",
  path=[(7.07,198,632,0),(7.5,224,535,.02),(8,242,332,-.32),(8.3333333,180,406,-1.08),(8.5,134,542,-1.65),(8.72,147,613,1.0),(9,327,501,.91),(9.5,337,350,-.48),(10,258,290,-.60),(10.5,234,291,.19),(11,231,269,2.28),(11.22,210,436,2.95),(11.40,111,614,3.10)]),
 dict(n=4,start=14.32,end=17.10,boom=17.10,height=165,width=40,paint="blue",
  path=[(14.32,252,664,0),(14.5,254,668,.03),(440/30,252,619,.08),(450/30,264,504,.12),(460/30,270,454,.10),(470/30,252,500,-.02),(480/30,156,290,-.72),(486/30,138,156,-1.20),(491/30,128,130,-1.57),(497/30,124,234,-2.18),(505/30,128,410,-2.55),(512/30,140,570,-3.00),(513/30,122,591,-3.10)]),
 dict(n=5,start=19.90,end=22.80,boom=22.80,height=282,width=43,paint="redwhite",
  path=[(19.90,264,670,0),(20,263,676,0),(20.5,269,407,.06),(21,278,352,.17),(21.35,302,370,.99),(21.5,302,470,1.58),(21.8,291,575,2.30),(22,337,583,3.10),(22.5,326,657,1.21),(22.80,377,705,2.50)]),
 dict(n=6,start=25.67,end=28.50,boom=None,height=397,width=53,paint="white",
  path=[(25.67,269,686,0),(26,255,458,.12),(26.5,279,339,.06),(26.8,290,257,.24),(27,273,362,-2.95),(27.25,264,229,3.05),(27.5,262,377,0),(28,254,552,.03),(28.5,242,667,0)]),
 dict(n=7,start=31.0,end=34.35,boom=None,height=940,width=100,paint="stack",
  path=[(31,210,580,0),(31.5,210,580,0),(31.7,212,576,0),(32,225,555,0),(32.5,247,469,0),(33,260,379,0),(33.5,265,300,0),(34,268,260,0),(34.35,268,225,0)])
]
for _d in FLIGHTS:
    _d["path"]=[(q,(x,y,a)) for q,x,y,a in _d["path"]]
def flight(d,t):
    sx,sy,a=curve_keys(t,d["path"]);x,y=world(t,sx,sy)
    return x,y,a
CAPSULE_PATH=[(34.35,(268,187,-.12)),(34.65,(262,180,-.55)),(35,(251,178,-.92)),(35.5,(232,166,-1.10)),(36,(197,156,-1.38)),(36.8,(172,163,-1.55))]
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
    def cloud(self,x,y,r,col,l=0,op=.5,seed=0):
        a,b=self.p(x,y)
        self.c.emit("glow",l,op,x=a,y=b,radius=max(1,2*r*self.z),color=col,cloud_fx=True,cloud_seed=float(seed))
    def text(self,x,y,s,size,col="#f7f7fa",l=40,op=1,fixed=False,angle=0):
        a,b=self.p(x,y);self.c.emit("text",l,op,x=a,y=b,text=str(s),size=size*(2 if fixed else 2*self.z),color=col,anchor="center",stroke=None,stroke_width=0,angle=angle,label=False)
# static city profile, deterministic seeded windows
rng=random.Random(5415)
CITY=[]
for depth,(n,lo,hi,palette) in enumerate([(50,35,170,("#0c1420","#141824")),(49,45,240,("#111823","#1c2129"))]):
    x=-150
    for k in range(n):
        w=rng.randrange(10,27);h=rng.uniform(lo,hi)*(1.10 if k%7==0 else .86)
        wins=[]
        for yy in range(4,int(h-3),4):
            for xx in range(2,w-1,3):
                if rng.random()<.31:wins.append((xx,yy,rng.uniform(.24,.82)))
        CITY.append((depth,x,w,h,rng.choice(palette),wins));x+=w+rng.randrange(0,6)
MOON_CRATERS=[(-13,-5,8),(-6,9,11),(7,-9,6),(11,8,6),(-4,-14,4),(1,0,4),(-11,16,3)]
def backdrop(c,t,z,fx,fy):
    b=Brush(c)
    # Distant skyline is a separate parallax layer, not dragged vertically by the launchpad.
    horizon=curve_keys(t,[(0,(486,)),(7,(490,)),(9,(517,)),(11.5,(486,)),(14,(486,)),(15.5,(510,)),(17.5,(485,)),(20,(493,)),(21.8,(527,)),(24,(488,)),(26,(521,)),(28,(513,)),(29.5,(491,)),(31.4,(490,)),(32,(516,)),(33.5,(585,)),(35,(603,)),(36.8,(603,))])[0]
    for i in range(48):
        y=i*H/48;f=clamp(y/max(horizon,1))
        col=color("#020715","#32243d",f*f)
        if y>horizon:col=color("#171f28","#050912",clamp((y-horizon)/(H-horizon)))
        b.rect(-10,y,560,H/48+1,col,-100)
    # Moon is deep background, with independent slight camera parallax.
    mx=150;my=165
    b.glow(mx,my,65,"#b7c1cf",-99,.11)
    b.ellipse(mx,my,25,25,"#c1c5c2",-98)
    for i in range(12):
        r=24-i*1.65;b.ellipse(mx-2-i*.12,my-2-i*.15,r,r,color("#c1c5c2","#f6f3df",i/12),-97+i*.001)
    for x,y,r in MOON_CRATERS:
        b.ellipse(mx+x,my+y,r,r*.72,"#9b9e9d",-96,.20)
        b.ellipse(mx+x+1,my+y+1,r*.72,r*.5,"#dbd9ce",-95,.16)
    # city stays recognizable across the pullback; roof heights scale less than foreground
    cz=.98-.43*smooth((t-31.8)/2.8)
    for depth,x,w,h,col,wins in CITY:
        xx=(x-270)*cz+270+(fx-452)*(.10 if depth==0 else .17)
        base=horizon+depth*3;top=base-h*cz*(1-.25*smooth((t-31.8)/2.8))
        layer=-90+depth*2
        b.rect(xx,top,w*cz+1,h*cz,col,layer)
        if int(x)%6==0:b.line([(xx+w*.5*cz,top),(xx+w*.5*cz,top-10*cz)],"#242b33",.55,layer+.05)
        for wx,wy,a in wins:
            b.rect(xx+wx*cz,base-wy*cz,max(.5,.74*cz),max(.7,1.04*cz),"#b7b59c",layer+.1,a*.64)
    # distant industrial perimeter, shoreline and light pools
    b.rect(-20,horizon,580,max(0,min(H,fy)-horizon),"#0c131f",-80)
    # dark blue atmospheric haze above the distant perimeter
    for i in range(8):
        b.rect(-10,horizon+i*6,560,7,"#465168",-79,.18*(1-i/8))
    if fy<H:
        b.rect(-10,fy-3,560,H-fy+10,"#080d15",-78)
        for i in range(14):
            f=i/13; yy=mix(fy,H,f)
            b.rect(-10,yy,560,(H-fy)/13+2,color("#141b23","#050911",f),-77)
    # Low perimeter lamps have a small local halo, not hard-edged triangles.
    for x in (-32,130,355,548):
        y=horizon-5;b.glow(x,y,20,"#d8c99e",-74,.10)
        for i in range(3):b.ellipse(x-4+4*i,y,1.0,1.0,"#fff3ca",-73,.8)
    # Taller floodlight masts follow site projection, with soft layered beams.
    for wx,wy in [(-15,166),(565,180),(-310,120),(825,160)]:
        px,py=projection(t,wx,wy)
        if -120<px<660 and -80<py<min(850,fy):
            length=235*z;spread=96*z
            for k in range(7):
                u=k/7;w=spread*(1-u*.73);op=.009+.006*u
                b.poly([(px-8*z,py),(px+8*z,py),(px+w,py+length),(px-w,py+length)],"#8394c5",-72+k*.001,op)
            for i in range(4):
                b.glow(px+(i-1.5)*6*z,py,16*z,"#cfd7e5",-71,.20)
                b.ellipse(px+(i-1.5)*6*z,py,2.0*z,2.0*z,"#fff5dc",-70,.95)
    # far truss, red aviation lights and stadium floodlights
    for i,(sx,ht) in enumerate([(-7,700),(519,620),(780,670),(-335,700)]):
        q=Brush(c,z,fx,fy)
        tower(q,sx,640,ht,39,False,True,t)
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
        b.line([(x,y),(x+w,yt),(x+w,y),(x,yt)],dark,1.65 if foreground else 1.3,l,.86)
        if foreground:
            b.line([(x+14,y),(x+w+11,yt)],"#6e777f",1.0,l+.07,.75)
            b.line([(x+w+11,y),(x+w+11,yt)],"#555d66",1.2,l+.08,.9)
            for m in range(4):
                ry=y-m*(y-yt)/4
                b.line([(x+w,ry),(x+w+7,ry-4)],"#90969a",.72,l+.16,.9)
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
        angle=curve_keys(t,[(0,(-1.48,)),(10.9,(-1.48,)),(11.9,(-.04,)),(12.8,(-.07,)),(13.3,(-1.05,)),(14.2,(-1.42,)),(17.5,(-1.45,)),(18.2,(-.04,)),(19.2,(-.06,)),(19.7,(-1.36,)),(23.7,(-1.36,)),(24.2,(-.04,)),(25.1,(-.10,)),(25.5,(-1.36,)),(28.4,(-1.36,)),(29.2,(-.03,)),(36.8,(-.03,))])[0]
        pivot=(x+w*.72,top+10);length=76 if h<600 else 180
        end=(pivot[0]+length*math.cos(angle),pivot[1]+length*math.sin(angle))
        b.line([pivot,end],"#a78b32",6 if h<600 else 4,l+.6)
        b.line([(pivot[0]+1,pivot[1]),(end[0]+1,end[1])],"#e0cd7a",1.35,l+.7)
        b.ellipse(end[0],end[1],4.2,7,"#2a3035",l+.72,1,"#515254",.7)
        hook_x=end[0] if angle>-.7 else pivot[0]+9
        hook_y=(top+50 if angle<-.7 else end[1]+43+13*math.sin(t*2))
        b.line([(hook_x,end[1]+4),(hook_x,hook_y)],"#91989d",1.25,l+.74)
        b.line([(hook_x,hook_y),(hook_x-3,hook_y+7),(hook_x-9,hook_y+6),(hook_x-12,hook_y+1)],"#bcc0c2",1.8,l+.75)
    elif far:
        b.glow(x+w*.5,top+12,36,"#dd3c32",l+.2,.3)
        b.ellipse(x+w*.5,top+12,2.2,2.2,"#ff7162",l+.3,.85)
def crate(b,x,y,w,h,paint,l=15):
    d=8
    b.poly([(x,y),(x+d,y-d),(x+w+d,y-d),(x+w,y)],color(paint,"#c5bca6",.23),l,1,"#151719",1)
    b.poly([(x+w,y),(x+w+d,y-d),(x+w+d,y+h-d),(x+w,y+h)],color(paint,"#0b0d10",.3),l+.02,1,"#151719",1)
    b.rect(x,y,w,h,paint,l+.04,1,"#151719",1)
    b.line([(x+3,y+4),(x+w-3,y+4)],color(paint,"#e1d4b9",.25),.8,l+.05)
def heavy_crane(b,t):
    u=smooth((t-28.15)/.9)
    base=500;ht=1220*u
    if ht<12:return
    x=-145;w=72;top=base-ht
    tower(b,x,base,ht,w,False,False,t)
    # Tall rear gantry, not a duplicate of the foreground scaffold.
    pivot=(x+w*.5,top-56);end=(pivot[0]+465,pivot[1]+9)
    b.line([pivot,end],"#555a62",5,-68.5,.8)
    mast=(pivot[0],pivot[1]-78)
    b.line([pivot,mast,end],"#62656b",2,-68.4,.85)
    b.line([mast,(pivot[0]-150,pivot[1]),pivot],"#41454b",2,-68.4,.8)
    b.rect(pivot[0]-150,pivot[1]-22,55,31,"#363a40",-68.3,.9)
    b.line([(pivot[0]+190,pivot[1]+9),(pivot[0]+190,pivot[1]+85+40*math.sin(t))],"#969b9d",1.5,-68.1,.9)
    b.glow(mast[0],mast[1],20,"#d3483e",-68.1,.15)
    b.ellipse(mast[0],mast[1],2,2,"#f06a5b",-68,.9)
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
    if t>=28.15:
        heavy_crane(b,t)
    striped(b,49,469,165,14,13)
    b.rect(184,483,29,73,"#2b3037",12,1,"#181d22",1)
    b.poly([(213,483),(222,473),(222,548),(213,556)],"#20252e",12.1)
    b.poly([(91,623),(164,615),(251,621),(231,650),(80,650)],"#555a60",12,1,"#24282e",1)
    striped(b,81,645,156,10,12.5)
    b.line([(-300,690),(1000,690)],"#65583e",4,-6,.8)
    b.line([(-300,700),(1000,700)],"#544c3e",1.3,-6,.7)
    b.ellipse(452,623,94,20,"#232a31",12,1,"#131820",1)
    b.rect(374,630,156,9,"#20242c",12.06)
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
def rocket(b,x,y,h,w,angle,paint,n=None,l=22,flame=0,t=0,gear=None,nose_lift=0.):
    """All parts live in rocket-local space; base anchor is nozzle exit."""
    ca,sa=math.cos(angle),math.sin(angle)
    def pt(u,v):return (x+u*ca-v*sa,y+u*sa+v*ca)
    def poly(pts,col,layer=l,op=1,stroke=None,width=1):b.poly([pt(*p) for p in pts],col,layer,op,stroke,width)
    def line(pts,col,width=1,layer=l,op=1):b.line([pt(*p) for p in pts],col,width,layer,op)
    hw=w/2;nh=h*.24;bottom=-h*.05;shoulder=-h+nh
    if paint in ("green","blue"):nh=h*.20;shoulder=-h+nh
    if paint=="booster":nh=h*.025;shoulder=-h+nh
    # Fins and bell have separate silhouettes
    fin="#b31727" if paint not in ("blue","green","metal","white","booster") else {"blue":"#a4b3be","green":"#81947d","metal":"#889299","white":"#2e343b","booster":"#b7b8b8"}[paint]
    for side in (() if paint=="booster" or (paint=="white" and n==6) else (-1,1)):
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
    def rad(v):return hw*max(0,1-(v/nh)**2)**.76
    nosecol="#c92431" if paint in ("green","redwhite") else "#ebebed"
    if paint=="blue":nosecol="#c28155"
    for j in range(18 if nose_lift is not None else 0):
        a=j/18;b0=(j+1)/18
        r0=rad(a*nh);r1=rad(b0*nh)
        v0=shoulder-a*nh-nose_lift;v1=shoulder-b0*nh-nose_lift
        for i in range(12):
            k0=-1+2*i/12;k1=-1+2*(i+1)/12
            light=.30+.70*math.exp(-((k0+.2)/.8)**2)
            poly([(k0*r0,v0),(k1*r0,v0),(k1*r1,v1),(k0*r1,v1)],color("#777b82",nosecol,light),l+.23)
    line([(-hw,shoulder),(hw,shoulder)],"#41454a",.8,l+.3)
    if paint in ("white","redwhite","stack","perfection","booster"):
        for i,(v,hh,col) in enumerate(([(shoulder+h*.025,h*.020,"#3f454a"),(-h*.33,h*.008,"#787e82"),(-h*.16,h*.008,"#777c81")] if paint=="booster" else ([(shoulder+h*.02,h*.06,"#25292e"),(-h*.12,h*.012,"#47494d")] if paint=="white" and n==6 else [(shoulder+h*.05,h*.05,"#181c22"),(shoulder+h*.105,h*.009,"#af2334"),(-h*.27,h*.009,"#a92838")]))):
            poly([(-hw,v),(hw,v),(hw,v+hh),(-hw,v+hh)],col,l+.33)
        if h>130 and paint!="booster" and nose_lift is not None:
            px,py=pt(0,shoulder-nh*.22-nose_lift if paint=="white" and n==6 else shoulder+h*.19)
            b.ellipse(px,py,w*.17,w*.17,"#252c38",l+.4,1,"#777f87",.85)
            b.ellipse(px-1,py-1,w*.135,w*.135,"#465362",l+.41,1,"#cdd1d4",.65)
            b.line([(px-w*.08,py+w*.06),(px+w*.07,py-w*.07)],"#81929f",.65,l+.42)
    if nose_lift is None or nose_lift>0:
        poly([(-hw,shoulder),(hw,shoulder),(hw,shoulder+max(2,h*.016)),(-hw,shoulder+max(2,h*.016))],"#2c3339",l+.38)
    if paint=="blue":
        v=-h*.61
        poly([(-hw,v),(hw,v),(hw,v+h*.20),(-hw,v+h*.20)],"#9b5c37",l+.34)
        line([(-hw,v),(hw,v)],"#d5a072",1.1,l+.35)
    if paint=="red":
        v=-h*.40;poly([(-hw,v),(hw,v),(hw,v+h*.20),(-hw,v+h*.20)],"#b4b6b5",l+.35)
    if n:
        px,py=pt(0,-h*.45)
        b.text(px,py,n,max(9,w*(1.22 if n==7 else .86 if n in (5,6) else .48)),"#151a22" if paint!="blue" else "#ecedef",l+.5,angle=angle)
    if paint=="white" and n==6 and (gear if gear is not None else (flame<.2 or 27.82<=t<28.50)):
        # Landing struts stay deployed during powered touchdown; hoisting
        # explicitly retracts them instead of changing identity.
        for side in (-1,1):
            line([(side*hw*.75,-h*.25),(side*hw*1.43,-h*.035),(side*hw*1.72,0)],"#33383e",3.0,l+.48)
            line([(side*hw*.75,-h*.25),(side*hw*1.43,-h*.035)],"#a8adb0",1.0,l+.49)
    if flame>0:
        length=({1:34,2:46,3:78,4:125,5:185,6:340,7:225}.get(n,30+h*.34))*flame*(1+.07*math.sin(t*81))
        # Broad luminous exhaust envelope, with turbulent shoulders and bright
        # layered core instead of a needle-shaped polygon.
        bx,by=pt(0,length*.14)
        width=hw*(1.30 if n in (4,5,6,7) else .92)
        f0=1+.07*math.sin(t*62)
        b.glow(bx,by,min(100,28+w*1.08),"#ffb65a",l+.56,.36*flame)
        for j,(factor,col,op) in enumerate([(1.18,"#d76f31",.68),(.98,"#ff9f41",.94),(.78,"#ffd281",.99),(.49,"#fff3bd",1),(.25,"#fffef4",1)]):
            rr=width*factor*f0
            pts=[(-rr*.76,-2),(-rr*.88,length*.14),(-rr*.72,length*.35),(-rr*.52,length*.55),(-rr*.24,length*.77),(0,length*(1-.10*j)),(rr*.22,length*.77),(rr*.48,length*.55),(rr*.73,length*.35),(rr*.90,length*.14),(rr*.76,-2)]
            poly(pts,col,l+.6+j*.025,op)
        for j in range(3):
            u=.15+.18*j;px,py=pt(math.sin(t*80+j)*width*.14,length*u)
            b.glow(px,py,max(width*.95,5),"#fff7d7",l+.76,.40*flame)
    return pt(0,shoulder if nose_lift is None else -h-nose_lift)
# Pose states: positions of joints, calibrated to reference 540px sample.
# Origin at feet. Knees and feet are authored independently; no uniform sliding.
POSES={
"inspect":dict(hip=(0,-46),shoulder=(5,-91),head=(8,-108),neck=(6,-99),near_knee=(14,-23),far_knee=(-12,-26),near_ankle=(4,-3),far_ankle=(-12,-3),near_toe=(11,0),far_toe=(-5,0),near_elbow=(19,-73),far_elbow=(-7,-75),near_hand=(34,-72),far_hand=(15,-66)),
"stand":dict(hip=(0,-51),shoulder=(0,-99),head=(0,-119),neck=(0,-108),near_knee=(4,-26),far_knee=(-4,-26),near_ankle=(7,-3),far_ankle=(-5,-3),near_toe=(12,0),far_toe=(0,0),near_elbow=(8,-78),far_elbow=(-8,-77),near_hand=(22,-69),far_hand=(-3,-55)),
"work":dict(hip=(4,-47),shoulder=(-8,-84),head=(-17,-101),neck=(-11,-92),near_knee=(23,-27),far_knee=(-5,-24),near_ankle=(6,-3),far_ankle=(-11,-3),near_toe=(14,0),far_toe=(-4,0),near_elbow=(5,-59),far_elbow=(-19,-59),near_hand=(-12,-49),far_hand=(-34,-49)),
"crouch":dict(hip=(0,-35),shoulder=(-19,-72),head=(-28,-86),neck=(-23,-79),near_knee=(27,-20),far_knee=(-13,-15),near_ankle=(7,-3),far_ankle=(-17,-3),near_toe=(14,0),far_toe=(-10,0),near_elbow=(-4,-45),far_elbow=(-27,-45),near_hand=(-20,-32),far_hand=(-41,-33)),
"recoil":dict(hip=(4,-44),shoulder=(15,-84),head=(19,-103),neck=(17,-93),near_knee=(-17,-21),far_knee=(22,-25),near_ankle=(-2,-3),far_ankle=(35,-3),near_toe=(5,0),far_toe=(42,0),near_elbow=(37,-65),far_elbow=(-6,-73),near_hand=(48,-86),far_hand=(-14,-99)),
"climb":dict(hip=(0,-47),shoulder=(-3,-94),head=(-3,-113),neck=(-3,-103),near_knee=(21,-32),far_knee=(-11,-18),near_ankle=(1,-23),far_ankle=(-9,-3),near_toe=(-7,-22),far_toe=(-17,0),near_elbow=(-19,-96),far_elbow=(11,-119),near_hand=(-31,-115),far_hand=(-9,-139)),
"ride":dict(hip=(0,-31),shoulder=(-5,-70),head=(-10,-89),neck=(-7,-79),near_knee=(18,-14),far_knee=(-20,-17),near_ankle=(8,1),far_ankle=(-10,1),near_toe=(16,3),far_toe=(-17,3),near_elbow=(16,-52),far_elbow=(-23,-51),near_hand=(8,-33),far_hand=(-15,-31)),
"fall":dict(hip=(0,-44),shoulder=(16,-82),head=(23,-101),neck=(20,-92),near_knee=(-27,-39),far_knee=(16,-9),near_ankle=(-45,-19),far_ankle=(25,1),near_toe=(-39,-15),far_toe=(32,4),near_elbow=(38,-63),far_elbow=(-4,-104),near_hand=(56,-79),far_hand=(-18,-119)),
"hang":dict(hip=(0,-44),shoulder=(0,-88),head=(0,-106),neck=(0,-96),near_knee=(7,-23),far_knee=(-8,-23),near_ankle=(11,-3),far_ankle=(-12,-3),near_toe=(17,0),far_toe=(-6,0),near_elbow=(14,-109),far_elbow=(-14,-109),near_hand=(21,-134),far_hand=(-21,-134))
}
POSES["prone"]={k:(v[0],v[1]) for k,v in POSES["stand"].items()}
POSES["prone"].update(hip=(-21,-10),shoulder=(20,-12),head=(40,-14),neck=(30,-14),near_knee=(-45,-18),far_knee=(-42,-4),near_ankle=(-67,-3),far_ankle=(-62,1),near_toe=(-75,0),far_toe=(-69,2),near_elbow=(35,3),far_elbow=(12,-2),near_hand=(55,1),far_hand=(27,4))
POSES["check"]={k:tuple(v) for k,v in POSES["inspect"].items()}
POSES["check"].update(near_hand=(28,-58),far_hand=(30,-65),near_elbow=(13,-69),far_elbow=(4,-70))
POSES["reach"]={k:tuple(v) for k,v in POSES["stand"].items()}
POSES["reach"].update(near_elbow=(-13,-91),near_hand=(-29,-103),far_elbow=(12,-84),far_hand=(15,-113))
POSES["cover"]=dict(hip=(2,-42),shoulder=(-14,-72),head=(-29,-97),neck=(-20,-83),near_knee=(-19,-24),far_knee=(-2,-23),near_ankle=(-1,-4),far_ankle=(-10,-5),near_toe=(9,-1),far_toe=(-1,-1),near_elbow=(-10,-64),far_elbow=(-22,-75),near_hand=(-29,-96),far_hand=(-40,-100))
POSES["raise"]=dict(hip=(8,-60),shoulder=(18,-102),head=(18,-124),neck=(18,-113),near_knee=(-7,-31),far_knee=(2,-30),near_ankle=(-1,-3),far_ankle=(-4,-3),near_toe=(8,0),far_toe=(5,0),near_elbow=(4,-109),far_elbow=(7,-104),near_hand=(-8,-119),far_hand=(-12,-116))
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
PERF=[(0,(337,641),"inspect"),(1.4,(346,641),"work"),(2.8,(345,641),"stand"),(3.2,(354,641),"recoil"),(4,(350,641),"crouch"),(5.3,(353,641),"stand"),(6,(366,641),"recoil"),(6.9,(349,641),"stand"),(8.5,(350,641),"work"),(10.5,(351,641),"stand"),(11.6,(365,641),"recoil"),(12.4,(350,641),"crouch"),(13.6,(350,641),"stand"),(15.3,(350,641),"work"),(17.2,(356,641),"recoil"),(18.3,(350,641),"stand"),(19.5,(352,641),"crouch"),(20.9,(350,641),"stand"),(23.2,(357,641),"recoil"),(24.4,(350,641),"work"),(25.8,(350,641),"stand"),(27.6,(354,641),"crouch"),(29.5,(350,641),"work"),(31.4,(350,641),"stand"),(32.3,(353,641),"recoil"),(36.8,(350,641),"stand")]
# Engine state is the sole emission authority. The same intervals govern
# flame and the birth of smoke. Each interval owns an independent trail;
# a coast/ejection/reentry gap can never generate a connecting ribbon.
ENGINE_INTERVALS={
    3:((7.07,8.15),(8.86,11.40)),
    4:((14.32,17.10),),
    5:((19.90,21.35),),
    6:((25.67,26.77),(27.82,28.47)),
}
def emission_intervals(d):
    return ENGINE_INTERVALS.get(d["n"],((d["start"],d["end"]),))
def engine_level(d,t):
    for a,e in emission_intervals(d):
        if a<=t<e:
            # Preserve the first ignition ramp; coast/relight and landing
            # use a short ramp at the physically distinct second ignition.
            f=smooth((t-a)/.12)
            if d["n"]==6 and e==28.47:f*=1-smooth((t-28.40)/.07)
            return f
    return 0.
def emission_history(d,t):
    return [(a,min(t,e),e) for a,e in emission_intervals(d) if a<t]
def smoke(b,d,t):
    if t<d["start"]:return
    if d["n"]==7:
        final_plume(b,d,t);return
    for a,end,e in emission_history(d,t):
        smoke_segment(b,d,t,a,end,e)
def smoke_segment(b,d,t,begin,end,cutoff):
    after=max(0,t-cutoff)
    lifetime=1.9 if d["n"] in (1,2) else (1.60 if d["n"]==6 else 1.75 if d["n"]==5 else 1.35)
    if after>lifetime:return
    start=max(begin,end-3.8)
    if end<=start:return
    q=Brush(b.c);count=max(2,min(210,math.ceil((end-start)/.018)))
    samples=[]
    for i in range(count+1):
        at=mix(start,end,i/count);wx,wy,a=flight(d,at);age=t-at
        distance=7 if d["n"]!=4 else 48
        wx+=math.sin(at*6+age*.7)*age*1.1-math.sin(a)*distance
        wy+=age*2+math.cos(a)*distance
        sx,sy=projection(t,wx,wy)
        r=clamp((6+d["width"]*.10+age*6.2)*b.z,2.1,27)
        if d["n"]>=3:
            # Previously emitted smoke expands and loses its hard core.
            # Bound the footprint in screen space; never fill an entire sky.
            sx+=math.sin(at*3.3+age*.9)*min(9,age*2.5)
            sy-=min(12,age*3.4)
            r=min(41 if d["n"]==6 else 32,r*(1+.63*smooth(age/.9)+.48*smooth(after/.55)))
        if samples and math.hypot(sx-samples[-1][0],sy-samples[-1][1])<max(1.4,r*.32):continue
        samples.append((sx,sy,r,age,at))
    fade=1-smooth(after/lifetime);dense=[]
    # Adaptive sub-sampling maintains spatial continuity even during a
    # very fast fall or camera reframe. Preserve the original centerline.
    for a,c in zip(samples,samples[1:]):
        distance=math.hypot(c[0]-a[0],c[1]-a[1])
        n=max(1,min(22,math.ceil(distance/max(1.8,min(a[2],c[2])*.40))))
        dense.extend(lerp(a,c,i/n) for i in range(n))
    if samples:dense.append(samples[-1])
    if not dense:return
    # A single filled continuous silhouette anchors the trail, with varying
    # width and soft billow material on top, so it is neither a rigid ribbon
    # nor a series of disconnected bright dots.
    edges=[]
    for i,(x,y,r,age,at) in enumerate(dense):
        a=dense[max(0,i-1)];c=dense[min(len(dense)-1,i+1)]
        dx=c[0]-a[0];dy=c[1]-a[1];dn=max(.0001,math.hypot(dx,dy))
        r*=.82+.16*math.sin(at*21+age*3)+.07*math.sin(at*47)
        edges.append((x,y,-dy/dn*r,dx/dn*r,age,at))
    for a,c in zip(edges,edges[1:]):
        x,y,nx,ny,age,at=a;u,v,mx,my,ag2,at2=c
        op=fade*clamp(1-(age+ag2)*.5/5.8)
        if d["n"]==4:op*=1-.86*smooth(((age+ag2)*.5-1.0)/1.55)
        trail_gain=1 if d["n"] in (1,2) else .43*(1-.89*smooth((age+ag2)*.5/1.35))*(1-.85*smooth(after/.8))
        q.poly([(x+nx,y+ny),(u+mx,v+my),(u-mx,v-my),(x-nx,y-ny)],"#97999f",18.58,.36*op*trail_gain)
        q.poly([(x+nx*.64,y+ny*.64),(u+mx*.64,v+my*.64),(u-mx*.64,v-my*.64),(x-nx*.64,y-ny*.64)],"#b5b6bb",18.59,.34*op*trail_gain)
    stride=max(1,math.ceil(len(dense)/105));last=None
    for i in range(0,len(dense),stride):
        x,y,r,age,at=dense[i]
        if x<-3*r or x>540+3*r or y<-3*r or y>960+3*r:continue
        if last and math.hypot(x-last[0],y-last[1])<max(2.0,r*.60):continue
        last=(x,y)
        op=fade*clamp(1-age/5.5)
        if d["n"]==4:op*=1-.82*smooth((age-1.0)/1.55)
        r*=1.35+.15*math.sin(at*32)
        if d["n"]>=3:
            # The broad older plume is soft and translucent; the opaque
            # fresh core is limited to the nozzle-adjacent short segment.
            aged=smooth(age/1.15);after_f=smooth(after/.75)
            q.cloud(x,y,r*(1.05+.35*aged),"#b4b5bd",18.70,.36*op,at*75+d["n"]*93+19)
            q.cloud(x+r*.13*math.sin(at*17),y-r*.10,r*.83,"#dedddb",18.72,.67*op*(1-.60*aged)*(1-.38*after_f),at*75+d["n"]*93)
        else:q.cloud(x,y,r,"#c7c7c8",18.72,.76*op,at*75+d["n"]*93)
    # A broad, localized ignition wash; scale with nozzle rather than
    # creating a cloud across the whole sky.
    age=t-begin
    if 0<=age<=1.5 and t<cutoff:
        x0,y0,_=flight(d,begin);f=1-smooth(age/1.5)
        intensity=smooth(age/.09)
        for j in range(9):
            r=(9+min(age,.9)*15+j*.4)*(1+.12*math.sin(j*3))
            x=x0+math.sin(j*5.9)*(12+age*52);y=y0+5+math.sin(j*1.7)*r*.28
            b.cloud(x,y,r*1.55,"#c5c1b9",20,.65*f*intensity,j+93*d["n"])
            if age<.35:b.glow(x,y,r*1.4,"#ffb86a",20.1,.16*f)
def final_plume(b,d,t):
    if t<31.0:return
    q=Brush(b.c)
    sx,sy,a=curve_keys(min(t,d["end"]),d["path"])
    base=projection(t,168,629)
    if t>=34.35:
        sx,sy=268,187;base=curve_keys(t,[(34.35,(270,828)),(35,(269,832)),(36.8,(268,836))])
    height=max(0,base[1]-sy)
    # In the source, launch steam fills the platform in the close shot, then
    # shrinks with the launch site during the massive pullback.
    wide=1-smooth((t-32.1)/2.4)
    if height>3:
        count=max(12,min(132,int(height/4.5)))
        rtop=mix(5.3,10.5,wide);rbottom=mix(15.8,24,wide)
        for i in range(count+1):
            u=i/count;yy=mix(sy,base[1],u)
            xx=mix(sx,base[0],u)+math.sin(u*22+t*.8)*(1+u*2)
            r=mix(rtop,rbottom,u**1.6)*(1+.07*math.sin(u*63))
            # Contiguous shaded smoke column; native cloud shader makes
            # stable, textured overlapping lobes at adjacent positions.
            q.cloud(xx,yy,r*1.18,"#d7d7da",18.65,.87,i*3.77+71)
            if i%4==0:q.cloud(xx+r*.18*math.sin(u*36),yy,r*.94,"#e7e5e2",18.7,.48,i*3.77+95)
    f=smooth((t-31.13)/.36);fade=.62+.38*wide
    cloud_y=mix(min(base[1],sy+62),base[1],smooth((t-31.65)/.65))
    spread=mix(54,215,wide);r0=mix(14,37,wide)
    for j in range(17):
        u=(j-8)/8;xx=base[0]+u*spread
        r=r0*(.72+.30*math.sin(j*2.4)**2)
        yy=cloud_y-r*.44+math.sin(j*1.4)*r*.31
        q.cloud(xx,yy,r*1.44,"#c6c5c2",20,.73*f*fade,j*17+82)
        if j%2==0:q.cloud(xx-r*.18,yy-r*.25,r*1.02,"#e5e1da",20.1,.58*f*fade,j*17+214)
def explosion(b,x,y,t,hit,power=1):
    age=t-hit
    if not 0<=age<=3.65:return
    rnd=random.Random(int(hit*100)+511)
    # Short, intense, wide white-yellow contact light.
    if age<.40:
        e=1-smooth(age/.40)
        b.glow(x,y,110*power,"#fff4d5",24.55,.95*e)
        b.glow(x,y,49*power,"#ffffff",24.65,.98*e)
        for j in range(6):
            f=1-j/6
            b.ellipse(x,y+7,(65+age*150)*power*(.45+.55*f),(8+age*9)*power*(.4+.6*f),"#ffedb7",24.57+j*.0001,.075*e)
    if age<.45:
        r=(18+age*210)*power
        b.ellipse(x,y+3,r,r*.13,"#f0c778",26.1,.16*(1-age/.45),stroke="#fff1cf",width=1.7)
    # Keep the post-impact smoke in localized, rising billows. The previous
    # rapidly growing 17 overlapping radial glows covered the entire sky.
    for j in range(11):
        a=rnd.uniform(0,math.tau);v=rnd.uniform(20,54)*power
        xx=x+math.cos(a)*(rnd.uniform(4,25)+v*min(age,1.6))
        yy=y+math.sin(a)*(rnd.uniform(4,18)+v*min(age,1.5))-49*age-12*age*age
        r=(13+min(age,1.8)*21+rnd.uniform(0,14))*power
        fade=clamp(1-age/3.65)**1.25
        b.cloud(xx,yy,r*1.38,"#a5a4aa",23,.44*fade,j*13+hit*30)
        if age<.78:
            fire=1-smooth(age/.80)
            b.cloud(xx,yy,r*1.26,"#f99b51",24,.97*fire,j*13+51+hit*30)
            b.glow(xx-r*.15,yy-r*.12,r*.91,"#ffe1a3",24.2,.96*fire)
            b.glow(xx-r*.21,yy-r*.16,r*.55,"#fffef1",24.3,.98*fire)
    for j in range(19):
        a=rnd.uniform(-math.pi,0);v=rnd.uniform(80,245)*power
        xx=x+math.cos(a)*v*(age+.06);yy=y+math.sin(a)*v*(age+.06)+155*age*age
        if yy>640:yy=640
        u=age*rnd.uniform(-7,7);w=rnd.uniform(4,15);h=rnd.uniform(2,6)
        pts=[(xx+px*math.cos(u)-py*math.sin(u),yy+px*math.sin(u)+py*math.cos(u)) for px,py in [(-w,-h),(w,-h),(w,h),(-w,h)]]
        b.poly(pts,rnd.choice(["#9e7751","#9e9b91","#4d585d","#952f30"]),26,clamp(1-age/2.8),"#1c1e20",.8)
    if age<.42:
        for j in range(19):
            a=rnd.uniform(0,math.tau);r=age*165+rnd.uniform(10,40)
            b.line([(x+math.cos(a)*r,y+math.sin(a)*r),(x+math.cos(a)*(r+rnd.uniform(16,61)),y+math.sin(a)*(r+rnd.uniform(16,61)))],"#fff4c3",.85,59,clamp(1-age/.42))
def reflect(c,commands,floor):
    if floor>=1920:return
    sorted_cmds=sorted(enumerate(commands),key=lambda q:(q[1]["layer"],q[0]))
    for j,q in sorted_cmds:
        if q["kind"]=="text" or q["layer"]<0 or q["layer"]>=60:continue
        if 18<=q["layer"]<21 and q["kind"]!="glow":continue
        if q.get("cloud_fx") and q["layer"]>=23 and q["y"]<floor-360:continue
        p=dict(q);p["layer"]=-45+(q["layer"]+20)*.01+j*.0000001
        p["opacity"]=q["opacity"]*(.31 if q["layer"]>=21 else .25)
        if q["kind"] in ("poly","line"):
            pts=q["points"]
            if min(y for x,y in pts)>floor+12:continue
            p["points"]=[(x+math.sin(y*.046)*1.8+math.sin(y*.014)*1.6,2*floor-y+math.sin(x*.039+y*.010)*2.2) for x,y in pts]
        elif q["kind"]=="glow":
            p["y"]=2*floor-q["y"];p["opacity"]*=.39
            if p.get("cloud_fx"):
                p["cloud_seed"]=p.get("cloud_seed",0)+.7
        c.commands.append(p)
    # Wet floor darkens with distance, reflected details do not remain as
    # crisp or bright as the directly viewed objects.
    for i in range(24):
        y=floor+(1920-floor)*i/24
        c.emit("poly",-42,.12+.42*(i/24),points=[(-10,y),(1090,y),(1090,y+(1920-floor)/24+1),(-10,y+(1920-floor)/24+1)],color="#050910")
# New director: explicit screen-derived poses where characters are visible.
# positions are foot contacts. Actor identity is never replaced by a new drawing.
ACT_SCREEN=[
 (0,(281,653),"work"),(.5,(291,658),"stand"),(1,(296,671),"stand"),(1.5,(294,674),"reach"),
 (2,(303,656),"reach"),(2.5,(300,644),"cover"),(2.90,(307,647),"cover"),(3.0666667,(330,648),"raise"),
 (3.5,(235,629),"stand"),(4,(219,631),"work"),(4.5,(293,652),"stand"),
 (5,(279,657),"reach"),(5.5,(268,650),"crouch"),(5.7333333,(275,642),"cover"),(6,(300,642),"recoil"),
 (6.5,(195,650),"work"),(7,(226,655),"crouch"),(7.5,(343,700),"stand"),
 (8,(344,713),"stand"),(8.5,(321,647),"recoil"),(9,(263,680),"crouch"),
 (9.5,(284,840),"stand"),(10,(336,959),"stand"),(10.5,(363,1140),"stand"),
 (11,(391,898),"recoil"),(11.5,(406,647),"prone"),(12,(393,660),"prone"),
 (12.5,(288,651),"work"),(13,(290,667),"crouch"),(13.5,(213,600),"climb"),
 (14,(258,527),"ride"),(14.32,(252,495),"ride"),
 (16,(244,353),"fall"),(16.5,(322,625),"prone"),(17,(331,625),"prone"),
 (17.5,(344,630),"prone"),(18,(354,650),"stand"),(18.5,(220,555),"climb"),
 (19,(206,564),"climb"),(19.5,(262,475),"ride"),(19.90,(263,400),"ride"),
 (21.35,(417,429),"fall"),(21.6,(299,463),"hang"),(22,(274,451),"hang"),
 (22.5,(249,390),"hang"),(23,(249,391),"hang"),(23.5,(259,447),"hang"),
 (24,(291,650),"work"),(24.5,(249,679),"climb"),(25,(208,527),"climb"),
 (25.5,(262,435),"climb"),(25.67,(269,372),"ride"),(28.5,(242,323),"ride"),
 (29,(254,410),"climb"),(29.5,(220,452),"climb"),(30,(219,144),"ride")]
def actor_world(t,seq):
    pts=[(q,world(q,*p),pose) for q,p,pose in seq]
    return pose_at(t,pts)
def parachute(b,t):
    # (canopy center x, base y, halfwidth, actor feet x/y) fitted to reference.
    q=Brush(b.c)
    seq=[(21.57,(306,288,7,307,458)),(650/30,(408,285,31,409,418)),
         (655/30,(350,294,51,349,436)),(665/30,(273,294,44,262,412)),
         (685/30,(245,282,32,245,365)),(700/30,(263,270,56,252,420)),
         (707/30,(271,293,72,265,510)),(714/30,(266,343,116,280,700)),
         (717/30,(300,525,99,280,694)),(24,(333,652,84,282,668)),
         (24.22,(333,650,53,280,667)),(24.4,(334,650,24,282,666))]
    x,y,r,ax,ay=curve_keys(t,seq)
    squash=1-smooth((t-23.86)/.14)
    for j in range(11):
        a=-1+2*j/11;aa=-1+2*(j+1)/11
        pts=[(x+a*r,y),(x+a*r,y-r*.62*math.sqrt(max(0,1-a*a))*squash)]
        for k in range(1,6):
            u=mix(a,aa,k/5);pts.append((x+u*r,y-r*.62*math.sqrt(max(0,1-u*u))*squash))
        pts.append((x+aa*r,y))
        if t>=23.86:
            # As suspension loses tension the fabric folds onto the pad.
            pts=[(x+a*r,y+math.sin(a*math.pi)*7),(x+a*r,y-15*(1-abs(a))),(x+aa*r,y-15*(1-abs(aa))),(x+aa*r,y+math.sin(aa*math.pi)*7)]
        q.poly(pts,color("#932832","#d83239",.65+.25*math.cos(a*1.2)) if j%2==0 else color("#b7b9bd","#f4f4f2",.7+.25*math.cos(a*1.2)),28,1-smooth((t-24.22)/.18))
    if t<23.92:
        scale=max(.3,min(.94,b.z))
        hand_y=ay-134*scale
        for u in (-1,-.55,.55,1):q.line([(x+u*r,y),(ax+u*21*scale,hand_y)],"#b3b7bd",.5,28.1,.65)
    return world(t,ax,ay)
def stack(b,t,x,y,a,flame=0):
    # Reference #7 is a flat topped booster supporting the pre-existing #6,
    # not two conical rockets with their noses touching.
    top=rocket(b,x,y,635,100,a,"booster",7,l=22,flame=flame,t=t)
    ca,sa=math.cos(a),math.sin(a)
    # Dark interstage assembly, independently shaded.
    b.poly([(top[0]-31*ca,top[1]-31*sa),(top[0]+31*ca,top[1]+31*sa),
            (top[0]+21*ca+18*sa,top[1]+21*sa-18*ca),(top[0]-21*ca+18*sa,top[1]-21*sa-18*ca)],"#35383e",22.8)
    return rocket(b,*top,305,48,a,"white",6,l=23,t=t,gear=False)

# Measured design-plane anchors from F855-F903. A persistent landed #6
# is independent of the two silver booster components. Time is frame-based
# so the short crane moves are not shifted by decimal seconds.
def frame_track(frame,seq):
    return curve_keys(frame,[(f,tuple(p)) for f,p in seq])
def assembly6_7_state(frame):
    if frame<855 or frame>=930:return None
    if frame<858:phase="LANDED_6"
    elif frame<870:phase="LOWER_7_HOIST"
    elif frame<888:phase="UPPER_7_HOIST"
    elif frame<891:phase="JOINED_7_STANDING_6"
    elif frame<900:phase="HOIST_6"
    else:phase="DOCKED"
    return dict(phase=phase,capsules=1,lower_visible=frame>=858,
                upper_visible=frame>=870,joined=frame>=888,
                capsule_docked=frame>=900)
def silver_section(b,x,y,h,w,lower):
    # Separate meshes, steel highlights, panel rings and lifting cap.
    # Geometry matches the booster silhouette, not a scaled complete rocket.
    hw=w/2;l=22.0;top=y-h
    b.rect(x-hw,top,w,h,"#c6c9cc",l,1,"#424950",.8)
    for k in range(24):
        u=k/24;v=(k+.5)/24
        light=.28+.72*math.exp(-((v-.43)/.34)**2)
        b.rect(x-hw+u*w,top,w/24+.07,h,color("#555c63","#ebebed",light),l+.02)
    for y0 in (top+h*.07,top+h*.32,top+h*.64,y-h*.06):
        b.line([(x-hw,y0),(x+hw,y0)],"#777e84",.55,l+.04,.75)
    b.ellipse(x,top,hw,max(1,w*.10),"#73797e",l+.06,1,"#40474c",.65)
    if lower:
        b.text(x,top+h*.48,"7",max(9,w*.98),"#151a22",l+.13)
        b.poly([(x-hw*.62,y),(x+hw*.62,y),(x+hw*.44,y+3),(x-hw*.44,y+3)],"#444b52",l+.07)
    else:
        b.poly([(x-hw,top),(x-hw*.72,top-w*.26),(x+hw*.72,top-w*.26),(x+hw,top)],"#3d444b",l+.07)
    return (x,top)
def hoist_line(b,x,top_y,end_y=20):
    # Join the cable to the visible luffing boom. The mast head and lower
    # brace share the hoist x coordinate rather than floating independently.
    pivot_x=max(25,x-112);pivot_y=max(95,end_y+55)
    tip_y=min(end_y,pivot_y-38)
    b.line([(pivot_x,pivot_y),(x,tip_y)],"#62676e",1.8,23.06,.82)
    b.line([(pivot_x,pivot_y+14),(x,tip_y),(pivot_x,pivot_y)],"#454c54",.7,23.065,.76)
    b.line([(x,tip_y),(x,top_y-6)],"#969c9f",.75,23.1,.73)
    b.line([(x-3,top_y-8),(x,top_y-4),(x+4,top_y-8)],"#bba15b",1.3,23.15,.9)
def assemble6_7(b,t,frame):
    q=Brush(b.c);z=b.z
    # #6 at touchdown, then still upright until its own hoist.
    # first key exactly matches end of previous flight. Final key
    # exactly matches stack's capsule nozzle at the canonical dock.
    booster_h=635*z;bw=100*z
    caps=frame_track(frame,[
       (855,(242,667,397*camera(28.5)[0],53*camera(28.5)[0])),
       (859,(236,654,300,41)),(864,(236,662,300,41)),
       (870,(250,684,245,34)),(876,(263,704,178,25)),
       (879,(264,710,170,24)),(882,(265,714,170,24)),
       (888,(264,720,151,22)),(890,(264,711,151,22)),
       (891,(265,601,151,22)),(894,(257,293,157,23)),
       (897,(228,282,132,21)),(900,(220,580-635*camera(30)[0],305*camera(30)[0],48*camera(30)[0]))])
    phase=assembly6_7_state(frame)
    # Lower section drops beside capsule; top section remains separate
    # until the matching seam at F888. Join geometry shares a nozzle anchor.
    if phase["joined"]:
        bx,by=frame_track(frame,[(888,(228,602)),(891,(228,604)),
                 (894,(229,612)),(897,(223,607)),(900,(220,580)),
                 (906,(216,585)),(930,(210,580))])
        # The exact same complete booster geometry used in subsequent flight.
        wx,wy=world(t,bx,by)
        joined_top=rocket(b,wx,wy,635,100,0,"booster",7,l=22,t=t)
    elif phase["lower_visible"]:
        bx,by,bh,bwidth=frame_track(frame,[
          (858,(190,-65,170,42)),(859,(190,166,168,42)),
          (864,(185,496,172,42)),(870,(207,554,163,34)),
          (876,(225,575,170,30)),(879,(226,585,174,32)),
          (882,(228,614,190,35)),(885,(229,611,174,34)),
          (888,(228,602,635*.62*camera(29.6)[0],100*camera(29.6)[0]))])
        lowtop=silver_section(q,bx,by,bh,bwidth,True)
        if phase["upper_visible"]:
            ux,uy,uh,uw=frame_track(frame,[
                 (870,(214,120,95,32)),(871,(216,166,95,32)),(874,(221,240,101,34)),(878,(226,312,104,34)),(879,(226,325,105,35)),
                 (882,(228,371,107,35)),(885,(229,425,105,34)),
                 (888,(228,602-635*.62*camera(29.6)[0],635*.38*camera(29.6)[0],100*camera(29.6)[0]))])
            silver_section(q,ux,uy,uh,uw,False);hoist_line(q,ux,uy-uh)
        else:hoist_line(q,*lowtop)
    if phase["capsule_docked"]:
        top=world(t,bx,by-635*z)
        ca=rocket(b,*top,305,48,0,"white",6,l=23,t=t,gear=False)
        # Interstage ring kept visible between the independently joined pieces.
        q.poly([(bx-bw*.31,by-booster_h),(bx+bw*.31,by-booster_h),
                (bx+bw*.21,by-booster_h-18*z),(bx-bw*.21,by-booster_h-18*z)],"#35383e",22.8)
        hoist_line(q,bx,by-booster_h-305*z,35)
        return ca
    sx,sy,h,w=caps;cx,cy=world(t,sx,sy)
    top=rocket(b,cx,cy,h/z,w/z,0,"white",6,l=23,t=t,gear=frame<891)
    if frame>=891:hoist_line(q,sx,sy-h,35)
    return top


def build4(b,t,frame,d):
    if frame<359:return None
    sx,sy=frame_track(frame,[(359,(260,365)),(360,(260,458)),
        (366,(264,462)),(372,(256,524)),(378,(256,634)),
        (384,(260,636)),(390,(260,640)),(396,(260,642)),
        (402,(256,646)),(408,(258,650)),(414,(258,654)),
        (420,(258,660)),(426,(252,664)),(430,(252,664))])
    x,y=world(t,sx,sy)
    tip=rocket(b,x,y,d["height"],d["width"],0,d["paint"],4,t=t)
    if frame<378:
        q=Brush(b.c);tx,ty=projection(t,*tip)
        # Suspended object moves independently of the fixed hoist.
        q.line([(tx,max(0,ty-138)),(tx,ty-4)],"#92989e",.68,23.1,.8)
        q.line([(tx-4,ty-7),(tx,ty-3),(tx+4,ty-7)],"#b8a05a",.9,23.15,.9)
    return tip
def build6(b,t,frame,d):
    if frame<716:return None
    sx,sy=frame_track(frame,[(716,(234,-70)),(720,(234,460)),
       (726,(244,574)),(732,(250,660)),(738,(250,682)),
       (744,(260,690)),(750,(262,700)),(756,(264,695)),
       (762,(264,694)),(768,(268,686)),(770,(269,686))])
    x,y=world(t,sx,sy)
    # The body is a flat-topped cylinder at F720-744. The separate capsule
    # then descends, retaining exactly the body already standing on the pad.
    lift=None if frame<745 else max(0,frame_track(frame,[(745,(175,)),(747,(80,)),(750,(0,))])[0]/b.z)
    tip=rocket(b,x,y,d["height"],d["width"],0,d["paint"],6,t=t,gear=True,nose_lift=lift)
    if frame<750:
        tx,ty=projection(t,*tip);q=Brush(b.c)
        q.line([(tx,max(0,ty-160)),(tx,ty-3)],"#93999e",.68,23.1,.75)
        q.line([(tx-4,ty-8),(tx,ty-3),(tx+4,ty-8)],"#bba05c",.9,23.15,.88)
    return tip
def ground_steam(b,d,t):
    # Deterministic cohort. All steam centers were born while the engine was
    # on; after engine cutoff only age/spread/opacity evolve.
    birth=28.32 if d["n"]==6 else 14.39
    last_birth=28.46 if d["n"]==6 else 14.67
    lifetime=1.1 if d["n"]==6 else .95
    if t<birth or t>=last_birth+lifetime:return
    anchor=28.47 if d["n"]==6 else 14.32
    x0,y0,_=flight(d,anchor)
    for k in range(12):
        born=mix(birth,last_birth,k/11)
        if t<born:continue
        age=t-born;fade=(1-smooth(age/lifetime))
        if fade<=0:continue
        side=-1 if k%2 else 1
        dist=(20+k%6*10)+age*85
        rr=12+(k%4)*4+age*18
        xx=x0+side*dist;yy=y0-rr*.34-age*15+math.sin(k*2.1)*6
        b.cloud(xx,yy,rr*1.6,"#c6c2bc",23.4,.62*fade,402+k)
        b.cloud(xx,yy-rr*.13,rr*.95,"#e1dcd3",23.41,.5*fade,602+k)
        if age<.22:b.glow(xx,yy,rr,"#ffd0a2",23.42,.52*(1-age/.22))

def assemble(frame):
    t=frame/FPS;z,fx,fy=camera(t)
    c=Canvas();backdrop(c,t,z,fx,fy);b=Brush(c,z,fx,fy)
    begin=len(c.commands);environment(b,t)
    rocket(b,452,611,454,65,0,"perfection",l=21,t=t)
    active=next((d for d in FLIGHTS if d["start"]<=t<d["end"]),None)
    # chronological effects; old thin trajectories are allowed to disperse.
    for d in FLIGHTS:
        smoke(b,d,t)
        if d["n"] in (4,6):ground_steam(b,d,t)
        if d["n"]==5 and 21.28<=t<22.2:
            ex,ey,_=flight(d,21.35);age=t-21.28
            for k in range(7):
                rr=9+12*age+3*math.sin(k*2.3)**2
                xx=ex+math.sin(k*2.4)*(12+age*12);yy=ey+35+math.cos(k*1.7)*14-age*18
                b.cloud(xx,yy,rr*1.8,"#c89d82",23.2,.42*(1-age/.92),k+153)
                if age<.35:b.glow(xx,yy,rr,"#ffcf98",23.3,.62*(1-age/.35))
        if d["boom"] is not None:
            x,y,_=flight(d,d["end"])
            # World explosion origin is tied to its exact source-frame contact.
            explosion(b,x,y,t,d["boom"],1.15+d["n"]*.16)
            age=t-d["boom"]
    if 360<=frame<460:
        q=Brush(c);gain=smooth((frame-360)/24)*(1-smooth((frame-427)/33))
        for k in range(8):
            cx=36+63*k;cy=262+56*math.sin(k*1.9)+.9*(frame-360)
            q.cloud(cx,cy,65+12*math.sin(k*2.7)**2,"#85858f",17.1,.26*gain,330+k)
    # Build states use original design dimensions; objects do not spontaneously
    # appear as tiny scaled rockets while a new part is being craned in.
    future=next((d for d in FLIGHTS if t<d["start"]),None)
    top=None;launch=None
    if active:
        d=active;x,y,a=flight(d,t);launch=(x,y,a)
        f=engine_level(d,t)
        if d["n"]==7:
            top=stack(b,t,x,y,a,f)
        else:
            rapid=(d["n"]==3 and 8.10<t<8.85) or (d["n"]==6 and (25.8<t<26.25 or 27.85<t<28.35))
            if rapid:
                for delay,opacity in [(2/30,.11),(1/30,.21)]:
                    gx,gy,ga=flight(d,max(d["start"],t-delay));gc=Canvas();gb=Brush(gc,z,fx,fy)
                    rocket(gb,gx,gy,d["height"],d["width"],ga,d["paint"],d["n"],l=21.5,flame=0,t=t-delay)
                    for cmd in gc.commands:
                        cmd["opacity"]*=opacity;c.commands.append(cmd)
            top=rocket(b,x,y,d["height"],d["width"],a,d["paint"],d["n"],l=22,flame=f,t=t)
    elif future:
        d=future;start={1:0,2:3.55,3:6.50,4:359/30,5:17.72,6:716/30,7:28.50}[d["n"]]
        if t>=start:
            if d["n"]==7:
                top=assemble6_7(b,t,frame)
            elif d["n"]==4:top=build4(b,t,frame,d)
            elif d["n"]==6:top=build6(b,t,frame,d)
            else:
                # The vehicle parts descend on the crane rather than uniformly
                # stretching the entire silhouette.
                u=smooth((t-start)/max(.15,min(.85,d["start"]-start-.10)))
                x,y,a=flight(d,d["start"])
                # anchor to the fixed world pad at build time
                y-=120*(1-u) if d["n"]>=4 else 0
                h=d["height"] if d["n"]!=1 else 69
                top=rocket(b,x,y,h,d["width"],0,d["paint"],d["n"],t=t)
    apos,ap=actor_world(t,ACT_SCREEN);rot=0;ascale=1;visible=True
    if 378<=frame<420:
        sx,sy=frame_track(frame,[(378,(288,654)),(390,(289,665)),(396,(289,664)),(402,(216,654)),(408,(210,542)),(414,(244,462)),(419,(256,512))])
        apos=world(t,sx,sy);ap=POSES["work"] if frame<402 else POSES["climb"]
    if 420<=frame<430 and top:
        apos=(top[0],top[1]+1);ap=POSES["ride"]
    if active and active["n"]==4 and top and t<16.0:
        apos=(top[0],top[1]+1);ap=POSES["ride"];rot=launch[2]*.65
    if 16.0<=t<16.43:
        sx,sy,rot=frame_track(frame,[(480,(232,356,-.12)),(483,(241,414,.10)),(486,(268,502,.35)),(489,(292,612,.78)),(491,(298,648,1.45)),(493,(298,658,1.55))])
        apos=world(t,sx,sy);ap=POSES["fall"]
    if 16.43<=t<17.8:
        sx,sy=frame_track(frame,[(493,(301,653)),(495,(299,653)),(505,(297,637)),(513,(328,632)),(525,(345,632)),(534,(349,644))])
        apos=world(t,sx,sy);ap=POSES["prone"];rot=0
    if (19.65<=t<21.34) or (25.45<=t<28.50) or t>=29.0:
        visible=False
    if 21.34<=t<21.57:
        sx,sy,rot=curve_keys(t,[(21.34,(403,431,0)),(21.45,(423,440,.8)),(21.57,(307,458,-.3))])
        apos=world(t,sx,sy);ap=POSES["fall"]
    if 21.57<=t<=24.4:
        apos=parachute(b,t);ap=POSES["hang"] if t<23.93 else POSES["work"];visible=True
    if 726<=frame<764:
        sx,sy=frame_track(frame,[(726,(300,660)),(732,(280,680)),(738,(226,620)),(744,(224,506)),(750,(214,488)),(756,(219,486)),(762,(236,466)),(764,(266,444))])
        apos=world(t,sx,sy);ap=POSES["work"] if frame<738 else POSES["climb"];visible=True
    if t>=29.3 and t<34.4:
        # The lower service gantry is in front of the assembled booster.
        u=smooth((t-29.3)/.5);gx=93;bottom=633;top_y=bottom-335*u;w=44
        for k in range(6):
            yy=bottom-(bottom-top_y)*k/6;yt=bottom-(bottom-top_y)*(k+1)/6
            b.line([(gx,yy),(gx+w,yt),(gx+w,yy),(gx,yt)],"#8b8980",1.4,23.5,.91)
            if k%2==1:b.poly([(gx-5,yy),(gx+w+5,yy),(gx+w+12,yy+8),(gx+2,yy+8)],"#a19265",23.6,1,"#6e6448",.7)
        b.line([(gx,bottom),(gx,top_y),(gx+w,top_y),(gx+w,bottom)],"#c1b9a4",1.5,23.7,.9)
    if t>=34.35:
        sx,sy,a=curve_keys(t,CAPSULE_PATH);q=Brush(c)
        # small capsule separates from the persistent vertical booster plume.
        rocket(q,sx,sy,18,3.0,a,"white",None,l=23,flame=.7,t=t)
        q.glow(sx,sy,26,"#f9c87a",24,.25)
    labels=[]
    if 855<=frame<867 and top:
        # Rider emerges onto the landed capsule and climbs up before the hoist.
        visible=True;apos=(top[0],top[1]+32/z);ap=POSES["climb"];ascale=.61
    elif 867<=frame<900:visible=False
    if visible:
        labels.append(actor(b,apos,ap,"ACTION TAKER",flip=1,rotation=rot,scale=ascale))
    elif t>=30.0 and t<33.6 and top:
        labels.append((top[0],top[1]-35,"ACTION TAKER"))
    if t<=6.1:
        early=[(0,(337,641),"check"),(.5,(337,646),"check"),(1,(347,656),"check"),(1.5,(360,653),"check"),(2,(365,645),"check"),(2.5,(366,639),"check"),(2.9,(372,634),"check"),(3.0666667,(373,634),"check"),(3.5,(474,630),"crouch"),(4,(469,635),"crouch"),(4.5,(420,640),"crouch"),(5,(350,652),"reach"),(5.5,(351,640),"crouch"),(5.7333333,(355,627),"recoil"),(6,(401,641),"recoil"),(6.1,(408,642),"recoil")]
        ppos,pp=actor_world(t,early)
    else:ppos,pp=pose_at(t,PERF)
    check_weight=.34*(.5+.5*math.sin(t*2.7))
    pp={k:lerp(v,POSES["check"][k],check_weight) for k,v in pp.items()}
    pp["near_hand"]=(pp["near_hand"][0]+1.5*math.sin(t*4),pp["near_hand"][1]+1.5*math.sin(t*3.2))
    labels.append(actor(b,ppos,pp,"PERFECTIONIST",flip=1,clip=True))
    reflect(c,list(c.commands[begin:]),2*fy)
    if frame in FLASH_ALPHA and frame!=859:c.overlay("#b8b4b0",FLASH_ALPHA[frame],layer=67)
    placed=[]
    for x,y,txt in labels:
        sx,sy=b.p(x,y)
        if t<.23 or z<.20 or not(-20<sx<1100 and 0<sy<1920):continue
        lb=Brush(c);xx=sx/2;yy=sy/2
        size=clamp(14.7*max(.83,z),11.8,15);width=len(txt)*size*.61+14
        xx+=(-23 if txt=="ACTION TAKER" else 23)*min(z,1)
        xx=clamp(xx,width/2+3,540-width/2-3)
        for px,py,pw in placed:
            if abs(px-xx)<(width+pw)/2+4 and abs(py-yy)<21:
                candidate=px+(width+pw)/2+4
                if candidate<=540-width/2-3:xx=candidate
                else:yy-=22
        placed.append((xx,yy,width))
        lb.rect(xx-width/2,yy-9,width,18,"#080a0f",70,.85)
        lb.text(xx,yy,txt,size,"#f4f4f5",71)
    if t>=36.35:c.overlay("#000000",smooth((t-36.35)/.45))
    return c,dict(frame=frame,t=t,camera=[z,fx,fy],active=active["n"] if active else None,assembly=assembly6_7_state(frame),engine=engine_level(active,t) if active else 0.,actors=[list(apos),list(ppos)],commands=len(c.commands))
def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    a=argparse.ArgumentParser();a.add_argument("--frames");a.add_argument("--start",type=int,default=0);a.add_argument("--end",type=int,default=COUNT);a.add_argument("--width",type=int,default=1440);a.add_argument("--samples",type=int,default=32);a.add_argument("--threads",type=int,default=4);a.add_argument("--out",required=True);ns=a.parse_args(args)
    fs=list(map(int,ns.frames.split(","))) if ns.frames else list(range(ns.start,ns.end))
    assert len(set(fs))==len(fs) and all(0<=f<COUNT for f in fs)
    out=Path(ns.out);out.mkdir(parents=True,exist_ok=True)
    renderer=BlenderCanvas(ns.width,round(ns.width*16/9),ns.samples,ns.threads)
    renderer.scene.cycles.transparent_max_bounces=128
    manifest=[]
    for f in fs:
        start=time.monotonic();c,meta=assemble(f)
        path=out/f"frame_{f:06d}.png";renderer.render(c,path,f)
        meta.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,seconds=round(time.monotonic()-start,3))
        manifest.append(meta);(out/"manifest.json").write_text(json.dumps(manifest,indent=2))
        print("FRAME_DONE",json.dumps(meta),flush=True)
        if len(manifest)%8==0:
            renderer.clear()
            for material in list(renderer.material_pool.values()):
                if material.users==0:renderer.bpy.data.materials.remove(material)
            renderer.material_pool.clear()
if __name__=="__main__":main()
