"""B01 original-authored screen-space vector scene.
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
S["reference_credit"]="Original authored FROM CODE TO MARS B02 vector production; DONE style reference"
S["limits"]="Camera-locked semantic planar geometry; no reused source image pixels"
S["reconstruction_method"]="Original vector draw commands -> colored Blender triangles"
S.display.shading.color_type="VERTEX"
S.display.shading.light="FLAT"
S.render.image_settings.compression=12
S.display.render_aa="FXAA"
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
SKY_TOP=C("070A16");SKY_MID=C("101125");SKY_LOW=C("2C253E")
FLOOR_TOP=C("171C25");FLOOR_BOTTOM=C("080B12")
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
def reflection(dst,src,seam,fade=.45):
    def xy(x,y):
        d=max(0,seam-y)
        return x+2.0*sin(y*.038)*min(1,d/45)+.7*sin(y*.115)*min(1,d/65),seam+d
    def shade(c,p):
        d=max(0,seam-p[1]);return mix(floor_color(seam+d,seam),c,fade*(1-.57*clamp(d/580)))
    transform_parts(dst,src,xy,shade)
def grad_sky(y):
    return mix(SKY_TOP,SKY_MID,clamp(y/400)) if y<400 else mix(SKY_MID,SKY_LOW,clamp((y-400)/220))
def glow(d,x,y,r,center,edge,n=48):
    for i in range(n):
        a=2*pi*i/n;b=2*pi*(i+1)/n
        d.tri(((x,y),(x+r*cos(a),y+r*sin(a)),(x+r*cos(b),y+r*sin(b))),(center,edge,edge))
def skyline(d,frame,zoom,shift):
    rng=random.Random(713)
    base_y=639+shift*.53
    for k in range(3):
        y=base_y+5*k
        for j in range(105):
            x=-190+j*10.8+rng.uniform(-2.5,2.5)
            w=rng.uniform(6,15);h=rng.uniform(42,155)+rng.random()**6*115
            x=360+(x-360)*(1-(1-zoom)*(.17+k*.12))
            c=[C("191A27"),C("151923"),C("10151F")][k]
            d.rect(x,y-h,w,h,c)
            d.rect(x+w*.83,y-h,w*.17,h,mix(c,SKY_TOP,.4))
            if rng.random()<.24:d.line(x+w*.7,y-h,x+w*.7,y-h-10,.65,C("303340"))
            for z in range(int(h//5.1)):
                for q in range(max(1,int(w//3.4))):
                    if rng.random()<.31:
                        cc=mix(c,C("A58F67"),rng.uniform(.22,.51))
                        d.rect(x+1+q*3.0,y-h+3+z*5.1,.70,1.18,cc)
    # Dark paved distance between skyline and foreground, with separate levels.
    d.grad(0,base_y,720,1280-base_y,C("1E222D"),C("1E222D"),C("090D15"),C("090D15"))
    d.rect(0,base_y,720,7,C("30323D"))
    d.rect(0,base_y+7,720,29,C("1C202A"))
    d.line(0,base_y+20,720,base_y+20,.7,C("444650"))
    for i in range(25):
        x=i*30;d.line(x,base_y+1,x,base_y+7,.65,C("12151E"))
    for x in (53,161,302,442,588,698):
        y=base_y-31
        d.line(x,y,x,base_y+14,.8,C("41434C"))
        glow(d,x,y,14,C("827968"),C("1C2029"),36)
        d.disk(x,y,1.6,C("E4CCA0"),18)
def sky(d,frame,zoom,shift):
    d.grad(0,0,720,440,SKY_TOP,SKY_TOP,SKY_MID,SKY_MID)
    d.grad(0,440,720,380,SKY_MID,SKY_MID,SKY_LOW,SKY_LOW)
    d.grad(0,820,720,460,SKY_LOW,SKY_LOW,SKY_TOP,SKY_TOP)
    rng=random.Random(34)
    for i in range(130):
        x=rng.uniform(0,720);y=rng.uniform(15,400)
        d.disk(x,y,rng.uniform(.20,.48),mix(grad_sky(y),C("79849C"),rng.uniform(.15,.35)),8)
    mx,my=187,181
    glow(d,mx,my,66,C("242939"),grad_sky(my),64)
    glow(d,mx,my,36,C("A1A19D"),C("242939"),64)
    d.disk(mx,my,25,C("C7C7BD"),96)
    for i in range(47):
        x=rng.uniform(-21,21);y=rng.uniform(-21,21);rad=rng.uniform(.8,4.1)
        if math.hypot(x,y)+rad<23.7:
            d.ellipse(mx+x,my+y,rad,rad*.8,mix(C("C7C7BD"),C("7E8389"),rng.uniform(.10,.34)),20)
    skyline(d,frame,zoom,shift)
def platform(d,x,y,w):
    d.rect(x,y,w,9,C("31343C"))
    for i in range(int(w//18)):
        xx=x+18*i
        d.poly([(xx,y),(xx+9,y),(xx+2,y+9),(xx-7,y+9)],GOLD)
    d.rect(x,y+9,w,2,C("10151D"))
def tower(d,x,base,h):
    top=base-h;w=73
    for xx in (x,x+w):
        d.line(xx,top,xx,base,4,C("212630"));d.line(xx,top,xx,base,2.0,STEEL)
    for k in range(24):
        yy=top+6+k*(h-12)/24
        d.line(x+w*.83,yy,x+w,yy+3,.9,C("8D8F93"))
    levels=[top+i*h/7 for i in range(8)]
    for i,(lo,hi) in enumerate(zip(levels,levels[1:])):
        d.line(x,lo,x+w,lo,2.2,STEEL)
        d.line(x,lo,x+w,hi,1.8,mix(STEEL,DARKSTEEL,.2))
        d.line(x+w,lo,x,hi,1.8,mix(STEEL,DARKSTEEL,.35))
        if i in (1,3,5):
            d.poly([(x-5,hi),(x+w+4,hi),(x+w+15,hi+7),(x+4,hi+7)],C("66522D"))
            d.line(x-5,hi,x+w+4,hi,1.2,C("AC9360"))
            d.line(x,hi-12,x+w,hi-12,1.4,STEEL)
            for j in range(4):
                xx=x+j*w/3;d.line(xx,hi-12,xx,hi,.7,STEEL)
    d.line(x+13,top-11,x+w+75,top-11,3.0,GOLD)
    d.line(x+13,top-11,x+13,top-52,3.0,GOLD)
    d.line(x+13,top-52,x+w+75,top-11,1.4,STEEL)
    d.line(x+w+75,top-11,x+w+75,top+34,1.4,STEEL)
    d.line(x+w+75,top+34,x+w+70,top+43,2.0,GOLD)
    platform(d,x-12,base-4,w+24)
def box_prop(d,x,y,w,h,color):
    d.grad(x,y,w,h,mix(color,WHITE,.19),color,mix(color,C("080B12"),.23),color)
    d.poly([(x,y),(x+8,y-6),(x+w+7,y-6),(x+w,y)],mix(color,WHITE,.10))
    d.poly([(x+w,y),(x+w+7,y-6),(x+w+7,y+h-6),(x+w,y+h)],mix(color,C("050609"),.44))
def stick(d,x,base,h,pose):
    # Screen-space articulated points; slim limbs and small hands, no ball joints.
    pts={"hip":(0,-.46),"shoulder":(0,-.76),"neck":(0,-.84)}
    if pose=="watch":
        l=[(0,-.76),(-.13,-.61),(-.16,-.45)]
        r=[(0,-.76),(.15,-.66),(.30,-.76)]
    elif pose=="ready":
        l=[(0,-.76),(-.14,-.62),(-.18,-.45)]
        r=[(0,-.76),(.14,-.57),(.17,-.45)]
    else:
        l=[(0,-.76),(-.13,-.88),(-.18,-1.04)]
        r=[(0,-.76),(.15,-.89),(.20,-1.02)]
    def point(q):return (x+h*q[0],base+h*q[1])
    def seg(a,b,width):
        aa,bb=point(a),point(b);d.line(*aa,*bb,width+1.3,C("10141D"));d.disk(*bb,(width+1.3)/2,C("10141D"),18);d.line(*aa,*bb,width,WHITE);d.disk(*bb,width/2,WHITE,18)
    line=h*.030
    seg(pts["hip"],pts["neck"],line*1.15)
    for leg in [[(0,-.46),(-.10,-.24),(-.13,-.025)],[(0,-.46),(.11,-.24),(.16,-.025)]]:
        seg(leg[0],leg[1],line);seg(leg[1],leg[2],line)
        aa=point(leg[-1]);d.line(aa[0]-h*.014,base-1,aa[0]+h*.06,base-1,line*.80,WHITE)
    for arm in (l,r):
        seg(arm[0],arm[1],line*.90);seg(arm[1],arm[2],line*.88)
    d.disk(x,base-.92*h,h*.072+.75,C("10141D"),40);d.disk(x,base-.92*h,h*.072,WHITE,40)
def rocket(d,x,base,h,number="4"):
    # 2D gradient strips create the reference's rounded impression, not a model.
    w=h*.092;tip=base-h;noseh=h*.22;bodytop=tip+noseh;bodybot=base-12
    stops=[(0,C("8A9099")),(.17,C("BEC4CD")),(.42,C("F7F8F9")),(.70,C("E1E3E5")),(1,C("A1A7AE"))]
    for (u,ca),(v,cb) in zip(stops,stops[1:]):
        xx=x-w/2+u*w;ww=(v-u)*w
        d.grad(xx,bodytop,ww,bodybot-bodytop,ca,cb,cb,ca)
    # Curved pointed nose: loft colored screen strips over sampled silhouette.
    for j in range(20):
        q=j/20;qq=(j+1)/20
        rr=.5*w*(sin(q*pi/2)**.75);rr2=.5*w*(sin(qq*pi/2)**.75)
        y=tip+noseh*q;yy=tip+noseh*qq
        for (u,ca),(v,cb) in zip(stops,stops[1:]):
            aa=(x+(2*u-1)*rr,y);bb=(x+(2*v-1)*rr,y);cc=(x+(2*v-1)*rr2,yy);dd=(x+(2*u-1)*rr2,yy)
            d.tri((aa,bb,cc),(ca,cb,cb));d.tri((aa,cc,dd),(ca,cb,ca))
    for y,col,t in [(bodytop+8,C("272C35"),8),(bodytop+21,RED,2),(base-h*.35,C("767D87"),2)]:
        d.rect(x-w/2,y,w,t,col)
    # Falcon 1 interpretation: narrow finless launch vehicle, restrained panel band.
    # Keep the reference's painted gradients but not its fictional portholes or fins.
    d.rect(x-w/2,base-h*.09,w,4,C("272D36"))
    d.poly([(x-w*.18,base-12),(x+w*.18,base-12),(x+w*.23,base),(x-w*.23,base)],C("9CA1A7"))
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
        z=k*.002
        idx=len(vertices)
        vertices.extend((x/R,(1280-y)/R,z) for x,y in pts)
        faces.append((idx,idx+2,idx+1))
        colors.extend((*c,1) for c in cols)
    me=bpy.data.meshes.new("Authored RGB planar surface")
    me.from_pydata(vertices,[],faces);me.update()
    col=me.color_attributes.new(name="Display_RGB",type="FLOAT_COLOR",domain="POINT")
    col.data.foreach_set("color",[v for c in colors for v in c]);me.color_attributes.active_color=col
    ob=bpy.data.objects.new("Original vector scene geometry",me);S.collection.objects.link(ob)
    return ob,max(1,len(d.parts)*.002+1)
def textmesh(body,x,y,size,color,align,z):
    c=bpy.data.curves.new("Editorial type","FONT");c.body=body;c.align_x=align;c.align_y="CENTER";c.size=size/R;c.resolution_u=8
    if FONT:c.font=FONT
    o=bpy.data.objects.new("HUD "+body,c);S.collection.objects.link(o);o.location=(x/R,(1280-y)/R,z)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.convert(target="MESH");m=bpy.context.object
    attr=m.data.color_attributes.new(name="Display_RGB",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",list((*color,1))*len(m.data.vertices));m.data.color_attributes.active_color=attr
    m.select_set(False);return m
