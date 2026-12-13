"""B03 reference art-direction pass; original-authored screen-space vector scene.
Pilot only; no source pixels, movie textures, 3D models, Cycles or simulations.
All graphic primitives and reflections become planar Blender mesh geometry with
display RGB point attributes. Reuse the exact DONE renderer configuration.
"""
import bpy, math, sys, json, random, time, hashlib, argparse
from pathlib import Path
from math import sin,cos,pi,sqrt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"shredder/render"))
import render_mesh as base
p=argparse.ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--out",default="preview");p.add_argument("--scale",type=int,choices=[25,50,100],default=50);p.add_argument("--scene",choices=["SC%02d"%i for i in range(1,11)],required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
W,H=1440*a.scale//100,2560*a.scale//100
S=base.configure(W,H);S.render.fps=30;S.frame_start=1;S.frame_end=1800
S["reference_credit"]="Original authored FROM CODE TO MARS B03 vector production; DONE style reference"
S["limits"]="Camera-locked semantic planar geometry; no reused source image pixels"
S["reconstruction_method"]="Original vector draw commands -> colored Blender triangles"
S.display.shading.color_type="VERTEX"
S.display.shading.light="FLAT"
S.render.image_settings.compression=12
S.display.render_aa="8"
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
R=720/float(W)
FONT=None
for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"):
    if Path(f).exists(): FONT=bpy.data.fonts.load(f);break
def C(h):
    h=h.lstrip("#");return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def mix(a,b,t):return tuple(x+(y-x)*max(0,min(1,t)) for x,y in zip(a,b))
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def clamp(x):return min(1,max(0,x))
SKY_TOP=C("040815");SKY_MID=C("11152D");SKY_LOW=C("44334E")
FLOOR_TOP=C("131920");FLOOR_BOTTOM=C("04080E")
WHITE=C("F2F3F4");STEEL=C("535A66");DARKSTEEL=C("252A34");GOLD=C("A88030");RED=C("A62628")
class Draw:
    def __init__(self):self.parts=[];self.labels=[]
    def tri(self,pts,cols):
        self.parts.append((tuple(pts),tuple(cols)))
    def poly(self,pts,col):
        # convex or explicitly triangulated primitive
        for i in range(1,len(pts)-1):self.tri((pts[0],pts[i],pts[i+1]),(col,)*3)
    def grad(self,x,y,w,h,tl,tr,br,bl):
        if w<=0 or h<=0:return
        p=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
        self.tri((p[0],p[1],p[2]),(tl,tr,br));self.tri((p[0],p[2],p[3]),(tl,br,bl))
    def rect(self,x,y,w,h,col):self.grad(x,y,w,h,col,col,col,col)
    def line(self,x1,y1,x2,y2,width,col):
        dx=x2-x1;dy=y2-y1;d=math.hypot(dx,dy)
        if d<.0001:return
        nx=-dy*width/(2*d);ny=dx*width/(2*d)
        self.poly([(x1+nx,y1+ny),(x2+nx,y2+ny),(x2-nx,y2-ny),(x1-nx,y1-ny)],col)
    def disk(self,x,y,r,col,n=28):
        for i in range(n):
            t=2*pi*i/n;u=2*pi*(i+1)/n
            self.tri(((x,y),(x+r*cos(t),y+r*sin(t)),(x+r*cos(u),y+r*sin(u))),(col,)*3)
    def ellipse(self,x,y,rx,ry,col,n=32):
        for i in range(n):
            t=2*pi*i/n;u=2*pi*(i+1)/n
            self.tri(((x,y),(x+rx*cos(t),y+ry*sin(t)),(x+rx*cos(u),y+ry*sin(u))),(col,)*3)
    def soft(self,x,y,rx,ry,center,edge,n=36,seed=0):
        # Irregular feathered geometric fan, not a raster, texture or volume.
        rng=random.Random(seed);angles=[2*pi*i/n for i in range(n)]
        noise=[.86+.24*rng.random() for i in range(n)]
        rings=[(0,center),(.40,mix(center,edge,.12)),(.72,mix(center,edge,.55)),(1,edge)]
        for (r,c),(r2,c2) in zip(rings,rings[1:]):
            for i in range(n):
                j=(i+1)%n
                def xy(k,f):return (x+rx*noise[k]*cos(angles[k])*f,y+ry*noise[k]*sin(angles[k])*f)
                aa,bb,cc,dd=xy(i,r),xy(j,r),xy(j,r2),xy(i,r2)
                self.tri((aa,bb,cc),(c,c,c2));self.tri((aa,cc,dd),(c,c2,c2))
    def ring(self,x,y,r,w,col,n=40):
        for i in range(n):
            a=2*pi*i/n;b=2*pi*(i+1)/n
            self.poly([(x+r*cos(a),y+r*sin(a)),(x+r*cos(b),y+r*sin(b)),(x+(r-w)*cos(b),y+(r-w)*sin(b)),(x+(r-w)*cos(a),y+(r-w)*sin(a))],col)
    def label(self,body,x,y,size,color=WHITE,align="CENTER"):self.labels.append((body,x,y,size,color,align))
def transform_parts(dst,src,fn,colfn=lambda c,p:c):
    for pts,cols in src.parts:dst.tri(tuple(fn(x,y) for x,y in pts),tuple(colfn(c,p) for c,p in zip(cols,pts)))
def floor_color(y,seam):
    return mix(FLOOR_TOP,FLOOR_BOTTOM,clamp((y-seam)/max(1,1280-seam)))
def reflection(dst,src,seam,fade=.52):
    # Paint reflections in screen-space. Subdivide long edges before nonlinear
    # fade/distortion, so a tall rocket does not look like an exact mirror copy.
    def xy(p):
        x,y=p;depth=max(0,seam-y)
        wiggle=(sin(depth*.065)*1.7+sin(depth*.017+x*.031)*2.8+sin(depth*.19)*.65)*clamp(depth/60)
        return x+wiggle,seam+depth*.93
    def shade(c,p):
        depth=max(0,seam-p[1])
        strength=fade*(.10+.90*math.exp(-depth/280))
        return mix(floor_color(seam+depth*.93,seam),c,strength)
    def subdiv(pts,cols,level=0):
        if max(y for x,y in pts)<2*seam-1500:return
        # Only visible, above-seam source elements are reflected.
        if min(y for x,y in pts)>seam:return
        k=max(range(3),key=lambda i:math.dist(pts[i],pts[(i+1)%3]))
        j=(k+1)%3;l=(k+2)%3
        if level<5 and abs(pts[k][1]-pts[j][1])>44:
            m=tuple((a+b)/2 for a,b in zip(pts[k],pts[j]));mc=mix(cols[k],cols[j],.5)
            subdiv((pts[k],m,pts[l]),(cols[k],mc,cols[l]),level+1)
            subdiv((m,pts[j],pts[l]),(mc,cols[j],cols[l]),level+1)
        else:
            dst.tri(tuple(xy(p) for p in pts),tuple(shade(c,p) for c,p in zip(cols,pts)))
    for pts,cols in src.parts:subdiv(pts,cols)

def grad_sky(y):
    if y<400:return mix(SKY_TOP,SKY_MID,clamp(y/400))
    return mix(SKY_MID,SKY_LOW,clamp((y-400)/325))
def radial(d,x,y,rx,ry,center,edge,n=64):
    # Smooth radial display-RGB interpolation, no light object or material.
    rings=[(0,center),(.22,mix(center,edge,.08)),(.52,mix(center,edge,.48)),(.82,mix(center,edge,.88)),(1,edge)]
    for (a,ca),(b,cb) in zip(rings,rings[1:]):
        for i in range(n):
            t=2*pi*i/n;u=2*pi*(i+1)/n
            p=((x+rx*a*cos(t),y+ry*a*sin(t)),(x+rx*a*cos(u),y+ry*a*sin(u)),(x+rx*b*cos(u),y+ry*b*sin(u)),(x+rx*b*cos(t),y+ry*b*sin(t)))
            d.tri((p[0],p[1],p[2]),(ca,ca,cb));d.tri((p[0],p[2],p[3]),(ca,cb,cb))
def glow(d,x,y,r,center,edge,n=48):radial(d,x,y,r,r,center,edge,n)
def noise2(x,y,seed=0):
    def h(ix,iy):
        q=sin(ix*127.1+iy*311.7+seed*74.7)*43758.5453
        return q-math.floor(q)
    ix=math.floor(x);iy=math.floor(y);u=ease(x-ix);v=ease(y-iy)
    a=h(ix,iy)*(1-u)+h(ix+1,iy)*u;b=h(ix,iy+1)*(1-u)+h(ix+1,iy+1)*u
    return a*(1-v)+b*v
def fbm(x,y,seed=0):
    return sum(noise2(x*2**i,y*2**i,seed+i)*.5**(i+1) for i in range(5))/.96875
def painted_disc(d,x,y,r,painter,rings=20,sides=96):
    # A painted 2D circular gradient mesh, never a sphere or texture.
    prev=[(x,y)]*sides;prev_col=[painter(0,0)]*sides
    for j in range(1,rings+1):
        rr=j/rings
        pts=[(x+r*rr*cos(i*2*pi/sides),y+r*rr*sin(i*2*pi/sides)) for i in range(sides)]
        cols=[painter(rr*cos(i*2*pi/sides),rr*sin(i*2*pi/sides)) for i in range(sides)]
        for i in range(sides):
            k=(i+1)%sides
            d.tri((prev[i],pts[k],pts[i]),(prev_col[i],cols[k],cols[i]))
            if j>1:d.tri((prev[i],prev[k],pts[k]),(prev_col[i],prev_col[k],cols[k]))
        prev=pts;prev_col=cols
def skyline(d,frame,zoom,shift):
    # A designed skyline with varied rooflines rather than repeated narrow bars.
    rng=random.Random(713)
    base_y=705+shift*.67
    for k in range(3):
        y=base_y+k*5;xx=-175
        while xx<880:
            width=rng.uniform(8,23) if k<2 else rng.uniform(13,32)
            height=rng.uniform(42,165)+(rng.random()**5)*118
            x=360+(xx-360)*(1-(1-zoom)*(.14+k*.10))
            col=mix([C("1C2031"),C("151B29"),C("111822")][k],C("343648"),rng.random()*.14)
            d.rect(x,y-height,width,height,col)
            d.rect(x+width*.76,y-height,width*.24,height,mix(col,C("070C17"),.45))
            if rng.random()<.48:
                topw=width*rng.uniform(.35,.80);topheight=rng.uniform(4,20)
                d.rect(x+width*.5-topw*.5,y-height-topheight,topw,topheight,col)
                if rng.random()<.18:d.line(x+width*.50,y-height-topheight,x+width*.5,y-height-topheight-13,.65,C("4B4B52"))
            if rng.random()<.12:
                d.disk(x+width*.5,y-height-1.1,.75,C("994D4F"),10)
            grid=3.2 if k==0 else 3.6
            for row in range(int((height-4)//4.8)):
                for q in range(max(1,int((width-2)//grid))):
                    if rng.random()<.37:
                        wcol=mix(col,C("C9A975") if rng.random()<.74 else C("8E9EBB"),rng.uniform(.19,.47))
                        d.rect(x+1.4+q*grid,y-height+4+row*4.8,.65+rng.random()*.48,1.0+rng.random()*.7,wcol)
            xx+=width*rng.uniform(.65,.96)
    # Layered haze/road strip below skyline; smooth gradient at horizon.
    d.grad(0,base_y,720,max(1,1280-base_y),C("30303D"),C("30303D"),C("090D15"),C("090D15"))
    d.rect(0,base_y+7,720,2,C("46444D"))
    d.rect(0,base_y+11,720,30,C("202631"))
    d.line(0,base_y+40,720,base_y+40,.8,C("3E414A"))
    for i in range(18):
        x=i*43;d.line(x,base_y+11,x,base_y+41,.8,C("171D27"))
    # staggered lamps and distant construction silhouettes
    for x,h in [(34,29),(147,38),(267,25),(399,42),(543,31),(687,39)]:
        yy=base_y-h
        d.line(x,yy,x,base_y+20,1.0,C("57555B"))
        radial(d,x,yy,16,12,C("8D806A"),C("252633"),28)
        d.disk(x,yy,1.8,C("FFDFB1"),18)
def sky(d,frame,zoom,shift):
    d.grad(0,0,720,400,SKY_TOP,SKY_TOP,SKY_MID,SKY_MID)
    d.grad(0,400,720,360,SKY_MID,SKY_MID,SKY_LOW,SKY_LOW)
    d.grad(0,760,720,520,SKY_LOW,SKY_LOW,C("0B1018"),C("0B1018"))
    rng=random.Random(34)
    for i in range(140):
        x=rng.uniform(0,720);y=rng.uniform(10,450)
        d.disk(x,y,rng.uniform(.22,.55),mix(grad_sky(y),C("B0BBCF"),rng.uniform(.14,.36)),8)
    # Moon texture is painted via deterministic RGB triangles, no photo.
    mx,my=198,224
    radial(d,mx,my,88,82,C("373943"),grad_sky(my),72)
    def lunar(u,v):
        dist=math.hypot(u,v)
        n=fbm(u*3.1+7,v*3.1+1,44);fine=fbm(u*12+2,v*12,52)
        tone=clamp(.54+.37*n+.17*fine-.17*dist*dist-.09*(u+v))
        return mix(C("777B80"),C("F7F2DF"),tone)
    painted_disc(d,mx,my,30,lunar,18,100)
    skyline(d,frame,zoom,shift)

def platform(d,x,y,w):
    d.rect(x,y,w,9,C("31343C"))
    for i in range(int(w//18)):
        xx=x+18*i
        d.poly([(xx,y),(xx+9,y),(xx+2,y+9),(xx-7,y+9)],GOLD)
    d.rect(x,y+9,w,2,C("10151D"))
def tower(d,x,base,h):
    top=base-h;w=82
    steel_hi=C("717885");steel_lo=C("353F4F");edge=C("0A101A")
    def beam(ax,ay,bx,by,th=2.6):
        d.line(ax,ay,bx,by,th+1.3,edge);d.line(ax,ay,bx,by,th,steel_lo)
        d.line(ax-.6,ay,bx-.6,by,max(.55,th*.27),steel_hi)
    # main front and rear edges, ladder, paired truss bars
    for xx in (x,x+w):
        beam(xx,top,xx,base,3.5);beam(xx+6,top+5,xx+6,base-1,1.4)
    levels=[top+i*h/9 for i in range(10)]
    for i,(lo,hi) in enumerate(zip(levels,levels[1:])):
        beam(x,lo,x+w,lo,2.5);beam(x,lo,x+w,hi,1.7);beam(x+w,lo,x,hi,1.7)
        beam(x,hi,x+w,hi,2.1)
        if i in (1,3,5,7,8):
            d.poly([(x-9,hi),(x+w+5,hi),(x+w+18,hi+8),(x-1,hi+8)],C("756242"))
            d.rect(x-9,hi-1,w+15,3,C("A9935D"))
            for j in range(6):
                xx=x-4+j*(w+7)/5;beam(xx,hi-20,xx,hi,1.05)
            beam(x-4,hi-20,x+w+4,hi-20,1.2)
            if i>=7:
                for j in range(6):
                    xx=x-9+j*15;d.poly([(xx,hi),(xx+6,hi),(xx+12,hi+8),(xx+6,hi+8)],C("C09D37"))
        for xx in (x+4,x+w-4):d.disk(xx,lo+4,.95,C("9496A0"),10)
    # Ladder with real paired rails and individual rungs, plus crane cables.
    lx=x+w*.78
    beam(lx,top+12,lx,base-4,1.3);beam(lx+12,top+12,lx+12,base-4,1.3)
    for yy in range(int(top+15),int(base-3),12):beam(lx,yy,lx+12,yy,.8)
    arm_y=top-11
    beam(x+16,arm_y,x+16,arm_y-56,3.2);beam(x+16,arm_y-56,x+w+87,arm_y,1.7)
    d.line(x+16,arm_y,x+w+87,arm_y,3.3,C("B09443"))
    d.rect(x+12,arm_y-36,8,24,C("AA8A31"))
    beam(x+w+81,arm_y,x+w+81,arm_y+66,1.0)
    d.poly([(x+w+78,arm_y+64),(x+w+84,arm_y+64),(x+w+82,arm_y+73),(x+w+77,arm_y+71)],C("AC904B"))
    platform(d,x-15,base-5,w+32)
    for yy in (top+h*.22,top+h*.66):
        d.disk(x+3,yy,3.4,C("F1D5A2"),20)

def box_prop(d,x,y,w,h,color):
    d.grad(x,y,w,h,mix(color,WHITE,.19),color,mix(color,C("080B12"),.23),color)
    d.poly([(x,y),(x+8,y-6),(x+w+7,y-6),(x+w,y)],mix(color,WHITE,.10))
    d.poly([(x+w,y),(x+w+7,y-6),(x+w+7,y+h-6),(x+w,y+h)],mix(color,C("050609"),.44))
def stick(d,x,base,h,pose="watch",phase=0):
    # Flat white silhouettes, no separated joints. Pose interpolation with
    # fixed-length two-link arm segments and planted foot targets.
    sway=.017*sin(phase*.085);lean={"ready":-.025,"watch":.04,"cheer":.0}.get(pose,0)+sway
    hip=(x,base-h*.45);shoulder=(x+h*lean,base-h*.75);neck=(shoulder[0]+h*.006,base-h*.835)
    head=(neck[0]+h*.018,base-h*.916)
    edge=C("080D15")
    def limb(points,w,col=WHITE):
        for a,b in zip(points,points[1:]):
            d.line(*a,*b,w+2.1,edge);d.disk(*b,(w+2.1)/2,edge,20)
        for a,b in zip(points,points[1:]):
            d.line(*a,*b,w,col);d.disk(*b,w/2,col,20)
    def arm(target,side):
        # Analytic elbow for the same upper/lower limb lengths in every pose.
        ax,ay=shoulder;bx,by=target;dx=bx-ax;dy=by-ay;dd=max(.001,math.hypot(dx,dy))
        upper=h*.171;lower=h*.174;reach=min(dd,upper+lower-.004*h)
        bx=ax+dx/dd*reach;by=ay+dy/dd*reach
        k=(upper*upper-lower*lower+reach*reach)/(2*reach);off=sqrt(max(0,upper*upper-k*k))
        ux,uy=dx/dd,dy/dd
        elbow=(ax+k*ux-side*off*uy,ay+k*uy+side*off*ux)
        return [shoulder,elbow,(bx,by)]
    fl=(x-h*.11,base-3);fr=(x+h*.15,base-3)
    limb([hip,(x-h*.075,base-h*.235),fl,(fl[0]+h*.056,base-3)],h*.033)
    limb([hip,(x+h*.11,base-h*.24),fr,(fr[0]+h*.051,base-3)],h*.034)
    limb([hip,(x+h*lean*.5,base-h*.59),neck],h*.041)
    if pose=="cheer":
        left=(x-h*.21,base-h*(1.03+.025*sin(phase*.2)));right=(x+h*.26,base-h*(1.00+.025*cos(phase*.2)))
    elif pose=="watch":
        left=(x-h*.15,base-h*.47);right=(x+h*(.24+.035*sin(phase*.10)),base-h*(.77+.08*cos(phase*.07)))
    else:
        left=(x-h*.18,base-h*.46);right=(x+h*.17,base-h*.46)
    limb(arm(left,-1),h*.031,C("D8DDE2"));limb(arm(right,1),h*.033,WHITE)
    d.disk(*head,h*.083+1.15,edge,52)
    d.disk(*head,h*.083,WHITE,52)
    d.ellipse(head[0]-h*.020,head[1]-h*.022,h*.036,h*.029,C("FFFFFF"),28)

def rocket(d,x,base,h,number="4"):
    # Detailed hand-authored Falcon 1-inspired silhouette. Painted cylindrical
    # gradient is purely planar. Keep actual slim, finless vehicle silhouette.
    w=h*.098;tip=base-h;noseh=h*.205;top=tip+noseh;bot=base-13
    stops=[(0,C("565F6C")),(.08,C("929DAA")),(.22,C("D3D7DB")),(.42,C("FFFFFF")),(.61,C("EAEDF0")),(.81,C("B9C0C9")),(1,C("687481"))]
    d.rect(x-w/2-1,top,w+2,bot-top,C("141924"))
    for (u,ca),(v,cb) in zip(stops,stops[1:]):
        xx=x-w/2+u*w;ww=(v-u)*w
        d.grad(xx,top,ww,bot-top,ca,cb,mix(cb,C("949CA8"),.08),mix(ca,C("949CA8"),.08))
    for j in range(36):
        q=j/36;qq=(j+1)/36
        rr=.5*w*sin(q*pi/2)**.72;rr2=.5*w*sin(qq*pi/2)**.72
        yy=tip+noseh*q;zz=tip+noseh*qq
        for (u,ca),(v,cb) in zip(stops,stops[1:]):
            aa=(x+(2*u-1)*rr,yy);bb=(x+(2*v-1)*rr,yy);cc=(x+(2*v-1)*rr2,zz);dd=(x+(2*u-1)*rr2,zz)
            d.tri((aa,bb,cc),(ca,cb,cb));d.tri((aa,cc,dd),(ca,cb,ca))
    for yy,th in [(top+5,1.7),(base-h*.43,1.25),(base-h*.19,1.0)]:
        d.rect(x-w/2,yy,w,th,C("76818E"))
        d.rect(x-w*.36,yy-1,w*.68,.7,C("F7F8F8"))
    band=top+h*.04
    d.grad(x-w/2,band,w,h*.055,C("141921"),C("242B35"),C("11151D"),C("1D2330"))
    d.rect(x-w/2,band+h*.055+3,w,2.2,C("A73939"))
    d.grad(x-w/2,base-h*.075,w,h*.04,C("212B34"),C("525B64"),C("212B35"),C("19212B"))
    # Small access cover, rivets, conduit and engine bell.
    d.rect(x-w*.13,base-h*.30,w*.26,h*.022,C("9AA2AD"))
    d.rect(x-w*.105,base-h*.297,w*.21,h*.016,C("D3D9DD"))
    for i in range(6):d.disk(x+w*.35,top+35+i*(bot-top-45)/6,.72,C("747F89"),10)
    d.poly([(x-w*.18,bot),(x+w*.18,bot),(x+w*.25,base),(x-w*.25,base)],C("7D8790"))
    d.grad(x-w*.19,bot+2,w*.38,max(1,base-bot-3),C("555E69"),C("BBC0C8"),C("858D96"),C("333C46"))

def project_point(x,y,seam,zoom,shift):
    return (360+(x-360)*zoom,seam+(y-754)*zoom+shift)
def pill(d,txt,x,y,width,size=18):
    c=C("090D16");h=size*1.65
    d.rect(x-width/2,y-h/2,width,h,c)
    d.label(txt,x,y+size*.12,size,WHITE)
def mesh_obj(d):
    # Batched mesh, same POINT FLOAT_COLOR as the verified QMS renderer.
    vertices=[];faces=[];colors=[]
    for k,(pts,cols) in enumerate(d.parts):
        z=k*.0006
        idx=len(vertices)
        vertices.extend((x/R,(1280-y)/R,z) for x,y in pts)
        faces.append((idx,idx+2,idx+1))
        colors.extend((*c,1) for c in cols)
    me=bpy.data.meshes.new("Authored RGB planar surface")
    me.from_pydata(vertices,[],faces);me.update()
    col=me.color_attributes.new(name="Display_RGB",type="FLOAT_COLOR",domain="POINT")
    col.data.foreach_set("color",[v for c in colors for v in c]);me.color_attributes.active_color=col
    ob=bpy.data.objects.new("Original vector scene geometry",me);S.collection.objects.link(ob)
    return ob,max(1,len(d.parts)*.0006+1)
def textmesh(body,x,y,size,color,align,z):
    c=bpy.data.curves.new("Editorial type","FONT");c.body=body;c.align_x=align;c.align_y="CENTER";c.size=size/R;c.resolution_u=8
    if FONT:c.font=FONT
    o=bpy.data.objects.new("HUD "+body,c);S.collection.objects.link(o);o.location=(x/R,(1280-y)/R,z)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.convert(target="MESH");m=bpy.context.object
    attr=m.data.color_attributes.new(name="Display_RGB",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",list((*color,1))*len(m.data.vertices));m.data.color_attributes.active_color=attr
    m.select_set(False);return m
