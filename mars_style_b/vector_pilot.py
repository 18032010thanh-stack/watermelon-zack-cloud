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
p=argparse.ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--out",default="preview");p.add_argument("--scale",type=int,choices=[50,100],default=50)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
W,H=1440*a.scale//100,2560*a.scale//100
S=base.configure(W,H);S.render.fps=30;S.frame_start=1;S.frame_end=1800
S["reference_credit"]="Original authored FROM CODE TO MARS B vector pilot; DONE style reference"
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
    def label(self,body,x,y,size,color=WHITE,align="CENTER"):self.labels.append((body,x,y,size,color,align))
def transform_parts(dst,src,fn,colfn=lambda c,p:c):
    for pts,cols in src.parts:dst.tri(tuple(fn(x,y) for x,y in pts),tuple(colfn(c,p) for c,p in zip(cols,pts)))
def floor_color(y,seam):
    return mix(FLOOR_TOP,FLOOR_BOTTOM,clamp((y-seam)/max(1,1280-seam)))
def reflection(dst,src,seam,fade=.45):
    def xy(x,y):
        d=max(0,seam-y)
        return x+1.1*sin(y*.058)*min(1,d/55),seam+d
    def shade(c,p):
        d=max(0,seam-p[1]);return mix(floor_color(seam+d,seam),c,fade*(1-.65*clamp(d/580)))
    transform_parts(dst,src,xy,shade)
def grad_sky(y):
    return mix(SKY_TOP,SKY_MID,clamp(y/400)) if y<400 else mix(SKY_MID,SKY_LOW,clamp((y-400)/220))
def skyline(d,frame,zoom,shift):
    rng=random.Random(713)
    for k in range(3):
        y=571+16*k
        for j in range(86):
            x=-160+j*12.7+rng.uniform(-2.5,2.5)
            w=rng.uniform(8,17);h=rng.uniform(35,131)+rng.random()**5*99
            # Distant urban silhouettes remain narrow and dark.
            x=360+(x-360)*(1-(1-zoom)*(.17+k*.10))
            y0=y+shift*(.07+k*.06)
            c=[C("1C1C2B"),C("171A25"),C("10151E")][k]
            d.rect(x,y0-h,w,h,c)
            d.rect(x+w*.80,y0-h,w*.20,h,mix(c,SKY_TOP,.4))
            if rng.random()<.23:
                d.line(x+w*.7,y0-h,x+w*.7,y0-h-11,.7,C("343641"))
            for z in range(int(h//7)):
                for q in range(2):
                    if rng.random()<.31:
                        cc=mix(c,C("9B8054"),rng.uniform(.16,.33))
                        d.rect(x+2+q*w*.42,y0-h+4+z*7,1.1,1.5,cc)
    for x in range(-30,780,90):
        y=621+shift*.20
        d.soft(x,y,9,8,C("A79774"),C("222330"),n=20,seed=x+50)
        d.disk(x,y,1.6,C("C4B08A"),12)
def sky(d,frame,zoom,shift):
    d.grad(0,0,720,400,SKY_TOP,SKY_TOP,SKY_MID,SKY_MID)
    d.grad(0,400,720,340,SKY_MID,SKY_MID,SKY_LOW,SKY_LOW)
    rng=random.Random(34)
    for i in range(100):
        x=rng.uniform(0,720);y=rng.uniform(15,380)
        d.disk(x,y,rng.uniform(.24,.65),mix(grad_sky(y),C("79849C"),rng.uniform(.17,.37)),8)
    mx,my=187,181
    d.soft(mx,my,58,58,C("3C3E48"),grad_sky(my),n=40,seed=7)
    d.soft(mx,my,25,25,C("E2DFD3"),C("AAA9A0"),n=64,seed=2)
    d.disk(mx,my,21,C("CBC8BE"),64)
    for i in range(30):
        x=rng.uniform(-19,19);y=rng.uniform(-19,19)
        if x*x+y*y<17*17:
            r=rng.uniform(1.7,5.1)
            d.ellipse(mx+x,my+y,r,r*.66,mix(C("CBC8BE"),C("888B8B"),rng.uniform(.17,.46)),16)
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
        d.line(xx,top,xx,base,3.4,STEEL);d.line(xx+2,top,xx+2,base,1.1,C("212630"))
    levels=[top+i*h/7 for i in range(8)]
    for i,(lo,hi) in enumerate(zip(levels,levels[1:])):
        d.line(x,lo,x+w,lo,2.2,STEEL)
        d.line(x,lo,x+w,hi,1.8,mix(STEEL,DARKSTEEL,.2))
        d.line(x+w,lo,x,hi,1.8,mix(STEEL,DARKSTEEL,.35))
        if i in (1,3,5):
            d.poly([(x-5,hi),(x+w+4,hi),(x+w+15,hi+7),(x+4,hi+7)],GOLD)
            d.line(x,hi-12,x+w,hi-12,1.4,STEEL)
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
        aa,bb=point(a),point(b);d.line(*aa,*bb,width,WHITE);d.disk(*bb,width/2,WHITE,14)
    line=h*.030
    seg(pts["hip"],pts["neck"],line*1.15)
    for leg in [[(0,-.46),(-.10,-.24),(-.13,-.025)],[(0,-.46),(.11,-.24),(.16,-.025)]]:
        seg(leg[0],leg[1],line);seg(leg[1],leg[2],line)
        aa=point(leg[-1]);d.line(aa[0]-h*.014,base-1,aa[0]+h*.06,base-1,line*.80,WHITE)
    for arm in (l,r):
        seg(arm[0],arm[1],line*.90);seg(arm[1],arm[2],line*.88)
    d.disk(x,base-.92*h,h*.072,WHITE,36)
def rocket(d,x,base,h,number="4"):
    # 2D gradient strips create the reference's rounded impression, not a model.
    w=h*.122;tip=base-h;noseh=h*.22;bodytop=tip+noseh;bodybot=base-12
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
    # small dark round marking, red accent panels, nozzle.
    d.disk(x,bodytop+h*.14,w*.12,C("818791"),28)
    d.disk(x,bodytop+h*.14,w*.081,C("212C3E"),28)
    d.poly([(x-w/2,base-h*.20),(x-w*.80,base-19),(x-w/2,base-19)],RED)
    d.poly([(x+w/2,base-h*.20),(x+w*.80,base-19),(x+w/2,base-19)],RED)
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
def state(f):
    for ob in list(bpy.data.objects):
        if ob.type in {"MESH","FONT"}:
            data=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
            if data.users==0:
                if isinstance(data,bpy.types.Mesh):bpy.data.meshes.remove(data)
                elif isinstance(data,bpy.types.Curve):bpy.data.curves.remove(data)
    elapsed=max(0,(f-882)/30);q=elapsed
    rise=45*q+66*q*q
    zoom=1-.51*ease(q/3.5);shift=min(525,rise*.55)*zoom;seam=754+shift
    d=Draw();sky(d,f,zoom,shift)
    d.grad(0,seam,720,max(1,1280-seam),FLOOR_TOP,FLOOR_TOP,FLOOR_BOTTOM,FLOOR_BOTTOM)
    d.line(0,seam,720,seam,1.8,C("3A3B44"))
    world=Draw()
    tower(world,164,754,477)
    platform(world,286,748,180)
    for x,y,w,h,c in [(128,729,37,22,C("726441")),(177,716,27,36,C("54595C")),(222,736,34,16,C("806746")),(457,719,27,34,RED),(488,727,30,27,C("555A5B")),(535,729,26,25,C("393D46"))]:
        box_prop(world,x,y,w,h,c)
    stick(world,532,754,108,"ready" if f<850 else ("watch" if elapsed<1.8 else "cheer"))
    stick(world,585,754,97,"watch")
    rbase=742-rise;ship=Draw();rocket(ship,378,rbase,370)
    transform_parts(world,ship,lambda x,y:(x,y))
    mapped=Draw();transform_parts(mapped,world,lambda x,y:project_point(x,y,754,zoom,shift))
    reflection(d,mapped,seam,.54)
    # Tiny ground stripe above actual mirrored plane.
    d.rect(0,seam-1,720,2,C("6A5B3A"))
    if f>=882:
        nozzle=project_point(378,rbase,754,zoom,shift)
        nx,ny=nozzle;tail=project_point(378,742,754,zoom,shift)
        if rise>9:
            # Continuous colored ribbon in projection, widening toward old ground trail.
            length=max(2,tail[1]-ny);n=30
            for j in range(n):
                u=j/n;v=(j+1)/n
                x1=nx+sin(u*8+q)*u*6*zoom;x2=nx+sin(v*8+q)*v*6*zoom
                y1=ny+u*length;y2=ny+v*length
                w1=(8+25*u)*zoom;w2=(8+25*v)*zoom
                ca=mix(C("C8CBCF"),C("555965"),u*.60)
                d.tri(((x1-w1/2,y1),(x1+w1/2,y1),(x2+w2/2,y2)),(ca,ca,mix(ca,C("565A65"),.12)))
                d.tri(((x1-w1/2,y1),(x2+w2/2,y2),(x2-w2/2,y2)),(ca,ca,ca))
        # Flame, bright tight white core with amber taper.
        l=(48+20*min(1,q))*zoom;w=20*zoom
        d.poly([(nx-w*.55,ny-1),(nx+w*.55,ny-1),(nx+w*.35,ny+l*.5),(nx,ny+l),(nx-w*.35,ny+l*.5)],C("EC792D"))
        d.poly([(nx-w*.28,ny),(nx+w*.28,ny),(nx+w*.14,ny+l*.48),(nx,ny+l*.82),(nx-w*.14,ny+l*.48)],C("FFF1A4"))
        d.poly([(nx-w*.17,ny),(nx+w*.17,ny),(nx,ny+l*.58)],C("FFFFFF"))
    transform_parts(d,mapped,lambda x,y:(x,y))
    if f>=882:
        for i in range(7):
            age=q-i*.07
            if age<0:continue
            px,py=project_point(378+(-1 if i%2 else 1)*(10+age*22+i*10),741-min(age,2)*8,754,zoom,shift)
            # soft localized puffs above apron, avoid covering character label.
            r=(13+min(age,3)*13)*zoom
            d.soft(px,py,r*1.6,r*.65,C("64636A"),C("2F3038"),n=32,seed=i+int(q*2))
    if q<1.25:
        ex,ey=project_point(532,754-132,754,zoom,shift)
        pill(d,"ELON MUSK",ex,ey,114*zoom,max(13,17*zoom))
    # Project brand original monogram and rising orbit mark; no reference watermark.
    d.line(59,113,76,95,2.5,WHITE);d.poly([(76,95),(72,102),(69,96)],WHITE)
    d.label("FCM",104,104,20,WHITE)
    d.rect(235,96,250,38,C("0B1019"))
    d.label("2008  /  FLIGHT 04",360,118,24,WHITE)
    if f<882:d.label("ONE MORE ATTEMPT",360,154,15,C("B2B6BF"))
    else:d.label("FALCON 1",360,154,16,C("D8DBDF"))
    if q>.3 and q<2:
        # Small flight-progress tick avoids a decorative, unrelated meter.
        d.rect(287,171,146,1,C("32343C"));d.rect(287,171,146*clamp(q/2),2,GOLD)
    ob,z=mesh_obj(d)
    for body,x,y,size,c,align in d.labels:textmesh(body,x,y,size,c,align,z)
    bpy.context.view_layer.update()
    return len(d.parts)
receipts=[]
for f in [int(v) for v in a.frames.split(",")]:
    S.frame_set(f+1);t=time.monotonic();tris=state(f)
    path=out/("B01_%04d.png"%f);S.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    receipts.append({"frame":f,"file":path.name,"triangles":tris,"seconds":round(time.monotonic()-t,3),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
assert not any(im.source in {"FILE","MOVIE","SEQUENCE"} for im in bpy.data.images)
(out/"receipt.json").write_text(json.dumps({"status":"STYLE_PILOT_NOT_FINAL","engine":S.render.engine,"blender":bpy.app.version_string,"width":W,"height":H,"fps":30,"frames":receipts,"no_image_textures":True,"method":"semantic planar vector triangles + display RGB + Workbench"},indent=2))
