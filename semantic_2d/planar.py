"""Editable 2D semantic geometry, built directly in Blender.
No reference pixels, raster-to-mesh conversion, image textures or 3D models.
Screen/world convention: x right, y down. z is draw order only.
"""
import bpy, math, random, hashlib
from math import sin,cos,pi,sqrt
from pathlib import Path
W,H=720,1280
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def ease(x):x=clamp(x);return 1-(1-x)**3
def lerp(a,b,t):return a+(b-a)*t
def mix(a,b,t):return tuple(lerp(x,y,t) for x,y in zip(a,b))
def xy(a,b,t):return (lerp(a[0],b[0],t),lerp(a[1],b[1],t))
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def rot(p,a):return (p[0]*cos(a)-p[1]*sin(a),p[0]*sin(a)+p[1]*cos(a))
def transform(p,x,y,s=1.,a=0.):
    q=rot((p[0]*s,p[1]*s),a);return (x+q[0],y+q[1])
def rgba(c,alpha=1.):
    return tuple(v/255. for v in c[:3])+(clamp(alpha*(c[3] if len(c)==4 else 1)),)
def lin(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def cv(c):return tuple(lin(v) for v in c[:3])+(c[3],)
WHITE=(232,231,232);FAR=(166,172,185);RED=(192,46,57);AMBER=(230,176,65);INK=(17,20,28)
class Batch:
    def __init__(self,name,z):
        self.name=name;self.z=z;self.v=[];self.c=[];self.faces=[];self.material=[];self.counter=0
    def poly(self,points,colors):
        if len(points)<3:return
        if isinstance(colors[0],(float,int)):colors=[colors]*len(points)
        assert len(colors)==len(points)
        k=len(self.v);self.counter+=1;z=self.z*5+.0015*self.counter
        self.v.extend((float(x),-float(y),z) for x,y in points);self.c.extend(colors)
        for i in range(1,len(points)-1):
            self.faces.append((k,k+i,k+i+1))
            self.material.append(int(min(colors[j][3] for j in (0,i,i+1))<.999))
    def quad(self,x,y,w,h,top,bottom=None,alpha=1):
        c=rgba(top,alpha);d=rgba(bottom or top,alpha)
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[c,c,d,d])
    def circle(self,x,y,rx,ry,c,alpha=1,n=32):
        self.poly([(x+rx*cos(i*2*pi/n),y+ry*sin(i*2*pi/n)) for i in range(n)],rgba(c,alpha))
    def radial(self,x,y,rx,ry,c,alpha=.5,rings=4,n=24):
        # True vertex-alpha soft discs, with a smooth outer edge. No bitmap.
        last=None
        for j in range(rings+1):
            q=j/rings
            pts=[(x+q*rx*cos(i*2*pi/n),y+q*ry*sin(i*2*pi/n)) for i in range(n)]
            a=alpha*(1-q*q)**2
            if j:
                for i in range(n):
                    k=(i+1)%n
                    if j==1:self.poly([(x,y),pts[k],pts[i]],[rgba(c,prev),rgba(c,a),rgba(c,a)])
                    else:self.poly([last[i],last[k],pts[k],pts[i]],[rgba(c,prev),rgba(c,prev),rgba(c,a),rgba(c,a)])
            last=pts;prev=a
    def line(self,a,b,w,c,alpha=1,caps=True):
        dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
        if l<1e-6:
            if caps:self.circle(*a,w/2,w/2,c,alpha,12)
            return
        ux,uy=-dy*w/(2*l),dx*w/(2*l)
        self.poly([(a[0]+ux,a[1]+uy),(b[0]+ux,b[1]+uy),(b[0]-ux,b[1]-uy),(a[0]-ux,a[1]-uy)],rgba(c,alpha))
        if caps:
            self.circle(*a,w/2,w/2,c,alpha,12);self.circle(*b,w/2,w/2,c,alpha,12)
    def stroke(self,points,w,c,alpha=1):
        for a,b in zip(points,points[1:]):self.line(a,b,w,c,alpha)
    def mirror(self,ground,name,z,gain=.44):
        q=Batch(name,z)
        # Subdivide long source triangles in horizontal strips. Each strip
        # receives a smoothly warped planar reflection and distance falloff.
        # This prevents rigid upside-down duplication of the entire tower.
        def clip(poly,y,keep_above):
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                inside=lambda p:p[1]>=y-1e-7 if keep_above else p[1]<=y+1e-7
                aa,bb=inside(a),inside(b)
                if aa:out.append(a)
                if aa!=bb and abs(b[1]-a[1])>1e-7:
                    t=(y-a[1])/(b[1]-a[1])
                    out.append((lerp(a[0],b[0],t),y,mix(a[2],b[2],t)))
            return out
        for face in self.faces:
            poly=[(self.v[i][0],-self.v[i][1],self.c[i]) for i in face]
            lo=min(p[1] for p in poly);hi=min(ground,max(p[1] for p in poly))
            if hi<lo:continue
            count=max(1,math.ceil((hi-lo)/24))
            for j in range(count):
                low=lerp(lo,hi,j/count);high=lerp(lo,hi,(j+1)/count)
                seg=clip(clip(poly,low,True),high,False)
                if len(seg)<3:continue
                pts=[];colors=[]
                for x,y,col in seg:
                    d=max(0,ground-y)
                    amp=min(5.5,d*.045)
                    warp=amp*(.67*sin(d*.085+x*.012)+.33*sin(d*.19+x*.018))
                    pts.append((x+warp,ground+d*.985))
                    a=col[3]*gain*math.exp(-d/455)
                    colors.append((col[0]*.78,col[1]*.81,col[2]*.88,a))
                q.poly(pts,colors)
        return q
    def build(self,collection,mats):
        import numpy as np
        if not self.faces:return None
        m=bpy.data.meshes.new(self.name+" planar mesh")
        v=np.asarray(self.v,dtype=np.float32);f=np.asarray(self.faces,dtype=np.int32);n=len(f)
        m.vertices.add(len(v));m.vertices.foreach_set("co",v.ravel())
        m.loops.add(n*3);m.loops.foreach_set("vertex_index",f.ravel())
        m.polygons.add(n);m.polygons.foreach_set("loop_start",np.arange(n,dtype=np.int32)*3);m.polygons.foreach_set("loop_total",np.full(n,3,dtype=np.int32))
        for mat in mats:m.materials.append(mat)
        m.polygons.foreach_set("material_index",np.asarray(self.material,dtype=np.int32))
        a=m.color_attributes.new(name="RGBA",type="FLOAT_COLOR",domain="POINT")
        a.data.foreach_set("color",np.asarray([cv(c) for c in self.c],dtype=np.float32).ravel())
        m.color_attributes.active_color=a;m.update()
        o=bpy.data.objects.new(self.name,m);collection.objects.link(o)
        o["semantic_object"]=self.name;o["geometry"]="XY planar polygons; depth for layering"
        return o
class Glyphs:
    def __init__(self,font):
        self.font=bpy.data.fonts.load(str(font),check_existing=True);self.cache={}
        v,_,_=self.shape("H")
        lo=min(y for x,y in v);hi=max(y for x,y in v)
        self.cap=hi-lo;self.h_center=(hi+lo)/2
        assert self.cap>0
    def shape(self,ch):
        if ch in self.cache:return self.cache[ch]
        if ch==" ":return ([],[],.23)
        cu=bpy.data.curves.new("Glyph metric "+ch,"FONT");cu.body=ch;cu.font=self.font;cu.size=1;cu.align_x="LEFT";cu.align_y="BOTTOM_BASELINE";cu.extrude=0;cu.resolution_u=12
        o=bpy.data.objects.new("Glyph metric "+ch,cu);bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);m=ev.to_mesh();m.calc_loop_triangles()
        v=[(v.co.x,v.co.y) for v in m.vertices];f=[tuple(t.vertices) for t in m.loop_triangles]
        assert v and f,ch
        lo=min(x for x,y in v);hi=max(x for x,y in v);bottom=min(y for x,y in v);top=max(y for x,y in v)
        # Preserve native baseline for punctuation and all glyphs.
        result=([(x-lo,-y) for x,y in v],f,hi-lo)
        ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(cu)
        self.cache[ch]=result;return result
    def text(self,b,text,cx,cy,height,c=WHITE,emphasis="",track=1.5,maxwidth=600,alpha=1.,reveal=1.,angle=0.):
        if not text or alpha<=0:return
        specs=[self.shape(ch) if ch!=" " else ([],[],.23) for ch in text]
        size=height/self.cap
        # For H the cached width was used for cap metric; use real glyph bounds here.
        widths=[(max(x for x,y in v)-min(x for x,y in v))*size if v else .26*size for v,f,w in specs]
        full=sum(widths)+track*(len(text)-1);stretch=min(1.,maxwidth/max(1,full))
        total=full*stretch;cursor=-total/2;visible=math.ceil(len(text)*clamp(reveal))
        mark=text.find(emphasis) if emphasis else -1
        for i,(v,faces,_) in enumerate(specs):
            color=RED if mark>=0 and mark<=i<mark+len(emphasis) else c
            if i<visible and faces:
                pp=[transform((cursor+x*size*stretch,(y-self.h_center)*size),cx,cy,1,angle) for x,y in v]
                for f in faces:b.poly([pp[j] for j in f],rgba(color,alpha))
            cursor+=(widths[i]+track)*stretch
        return total
class View:
    def __init__(self,x=360,y=640,zoom=1.):
        self.x=x;self.y=y;self.zoom=zoom
    def world(self,p):return (self.x+(p[0]-W/2)/self.zoom,self.y+(p[1]-H/2)/self.zoom)
    def screen(self,p):return ((p[0]-self.x)*self.zoom+W/2,(p[1]-self.y)*self.zoom+H/2)
    @property
    def bounds(self):
        return self.world((0,0))+self.world((W,H))
class Picture:
    def __init__(self,view):
        self.view=view;self.groups=[];self.audit={"contacts":[],"limbs":[]}
    def batch(self,n,z):
        b=Batch(n,z+.015*len(self.groups));self.groups.append(b);return b
    def reflect(self,b,ground=842,gain=.46):
        self.groups.append(b.mirror(ground,"Reflection / "+b.name,40+b.z*.08,gain))
    def text(self,b,glyph,text,p,height,c=WHITE,emphasis="",track=1.3,maxwidth=500,alpha=1.,reveal=1.):
        x,y=self.view.world(p);z=self.view.zoom
        return glyph.text(b,text,x,y,height/z,c,emphasis,track/z,maxwidth/z,alpha,reveal)
def ik(a,target,l1,l2,pole):
    dx,dy=target[0]-a[0],target[1]-a[1];d=math.hypot(dx,dy)
    if d<1e-6:dx,dy,d=1.,0.,1.
    reach=clamp(d,abs(l1-l2)+.00001,l1+l2-.00001)
    ux,uy=dx/d,dy/d;along=(l1*l1-l2*l2+reach*reach)/(2*reach)
    h=sqrt(max(0,l1*l1-along*along))
    elbow=(a[0]+ux*along-pole*uy*h,a[1]+uy*along+pole*ux*h)
    end=(a[0]+ux*reach,a[1]+uy*reach)
    return elbow,end,dist(end,target)
def walk_feet(x0,x1,u,steps=4,ground=842,scale=1.):
    """Each planted foot stays fixed in world space for its stance interval."""
    u=clamp(u);n=min(steps-1,int(u*steps));q=clamp(u*steps-n);step=(x1-x0)/steps
    placed=[x0-6,x0+6]
    for k in range(n):placed[k%2]=x0+(k+1.25)*step
    side=n%2;placed[side]=lerp(placed[side],x0+min(steps,n+1.25)*step,smooth(q))
    return [(placed[i],ground-4.65*scale-(10*scale*sin(pi*q)**2 if i==side else 0)) for i in range(2)]
def actor(pic,name,x,ground=842,pose="stand",phase=0.,face=1,feet=None,hands=None,amount=1.,scale=1.,seat=None):
    """Fixed-length 2-link planar IK, authored contacts and rounded silhouette."""
    b=pic.batch(name,70)
    l1,l2=26*scale,25*scale;u1,u2=19*scale,18*scale
    hip=(x,ground-53*scale);lean=0.
    if pose=="sit":hip=(x,seat if seat is not None else ground-44*scale);lean=5*face*scale
    if pose=="sad":hip=(x,ground-43*scale);lean=6*face*scale
    if pose=="work":hip=(x,ground-49*scale);lean=5*face*scale
    if pose=="repair":hip=(x,ground-(44-10*clamp(amount))*scale);lean=(9+3*clamp(amount))*face*scale
    if pose=="brace":hip=(x,ground-40*scale);lean=-7*face*scale
    if feet is None:
        feet=[(x-11*scale,ground-4.65*scale),(x+12*scale,ground-4.65*scale)] if pose!="sit" else [(x+20*face*scale,ground-4.65*scale),(x+28*face*scale,ground-4.65*scale)]
    # Lower pelvis if a planted foot would otherwise be out of reach.
    hy=max([hip[1]]+[p[1]-sqrt(max(1,(l1+l2-.1)**2-(p[0]-x)**2)) for p in feet])
    hip=(x,hy);shoulder=(x+lean,hy-42*scale);head=(shoulder[0]+face*(4 if pose=="sad" else 0)*scale,shoulder[1]-16*scale+(2*amount*sin(phase) if pose=="sit" else 0))
    if hands is None:
        if pose=="cheer":hands=[(shoulder[0]-26*scale,shoulder[1]-24*scale*amount),(shoulder[0]+26*scale,shoulder[1]-24*scale*amount)]
        elif pose=="brace":hands=[(shoulder[0]-20*scale,shoulder[1]-16*scale),(shoulder[0]+18*scale,shoulder[1]-11*scale)]
        elif pose=="sad":hands=[(shoulder[0]-9*scale,shoulder[1]+33*scale),(shoulder[0]+15*scale,shoulder[1]+29*scale)]
        elif pose=="work":hands=[(shoulder[0]+face*29*scale,shoulder[1]+11*scale),(shoulder[0]+face*25*scale,shoulder[1]+19*scale)]
        else:hands=[(shoulder[0]-13*scale,shoulder[1]+30*scale),(shoulder[0]+15*scale,shoulder[1]+31*scale)]
    # Continuous black contour and white strokes measured against the source.
    def ink(points,w,col):
        b.stroke(points,(w+2.1)*scale,(8,11,17));b.stroke(points,w*scale,col)
    # Back limbs first and a slightly dimmer ink for readability.
    for i in range(2):
        col=FAR if i==0 else WHITE
        knee,ankle,error=ik(hip,feet[i],l1,l2,-face)
        assert error<.15,(name,"foot",error,hip,feet[i])
        ink([hip,knee,ankle,(ankle[0]+face*9*scale,ankle[1]+1*scale)],5.2,col)
        pic.audit["limbs"].append({"actor":name,"leg":i,"lengths":[dist(hip,knee),dist(knee,ankle)],"target_error":error})
    for i in range(2):
        col=FAR if i==0 else WHITE
        pole=1 if hands[i][0]>=shoulder[0] else -1
        elbow,hand,error=ik(shoulder,hands[i],u1,u2,pole)
        if hands is not None:pic.audit["contacts"].append({"actor":name,"hand":i,"target":list(hands[i]),"actual":list(hand),"error":error})
        assert error<.2,(name,"hand",error,shoulder,hands[i])
        ink([shoulder,elbow,hand],5.1,col)
        pic.audit["limbs"].append({"actor":name,"arm":i,"lengths":[dist(shoulder,elbow),dist(elbow,hand)]})
    ink([hip,(lerp(hip[0],shoulder[0],.45),lerp(hip[1],shoulder[1],.45)),shoulder,(head[0],head[1]+8*scale)],5.9,WHITE)
    b.circle(*head,11.8*scale,12*scale,(8,11,17),n=40)
    b.circle(*head,10.6*scale,10.8*scale,WHITE,n=40)
    pic.reflect(b,ground,.72)
    return {"head":head,"shoulder":shoulder,"hip":hip,"hands":hands,"feet":feet}
def create_material(name,transparent):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    v=n.new("ShaderNodeVertexColor");v.layer_name="RGBA"
    e=n.new("ShaderNodeEmission");e.inputs["Strength"].default_value=1;l.new(v.outputs["Color"],e.inputs["Color"])
    o=n.new("ShaderNodeOutputMaterial")
    if transparent:
        t=n.new("ShaderNodeBsdfTransparent");q=n.new("ShaderNodeMixShader")
        l.new(v.outputs["Alpha"],q.inputs[0]);l.new(t.outputs[0],q.inputs[1]);l.new(e.outputs[0],q.inputs[2]);l.new(q.outputs[0],o.inputs["Surface"])
    else:l.new(e.outputs[0],o.inputs["Surface"])
    return m
class Renderer:
    def __init__(self,width,font,samples=12):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s=bpy.context.scene;self.s.render.engine="CYCLES";self.s.cycles.device="CPU"
        self.s.cycles.samples=samples;self.s.cycles.use_adaptive_sampling=True;self.s.cycles.adaptive_threshold=.025
        self.s.cycles.max_bounces=1;self.s.cycles.diffuse_bounces=0;self.s.cycles.glossy_bounces=0;self.s.cycles.transmission_bounces=0;self.s.cycles.transparent_max_bounces=96
        self.s.cycles.use_denoising=False
        self.s.render.resolution_x=width;self.s.render.resolution_y=width*16//9;self.s.render.resolution_percentage=100
        self.s.render.fps=30;self.s.frame_start=0;self.s.frame_end=1799
        self.s.render.image_settings.file_format="PNG";self.s.render.image_settings.color_mode="RGB";self.s.render.image_settings.compression=15;self.s.render.dither_intensity=0
        self.s.view_settings.view_transform="Standard";self.s.view_settings.look="None";self.s.view_settings.exposure=0;self.s.view_settings.gamma=1
        self.s.world=bpy.data.worlds.new("Black world");self.s.world.color=(0,0,0)
        self.s.render.use_persistent_data=True
        camd=bpy.data.cameras.new("Orthographic 2D story camera");camd.type="ORTHO";camd.clip_end=2500;camd.clip_start=.01
        cam=bpy.data.objects.new(camd.name,camd);self.s.collection.objects.link(cam);self.s.camera=cam;self.cam=cam
        self.collection=bpy.data.collections.new("Editable semantic planar artwork");self.s.collection.children.link(self.collection)
        self.mats=[create_material("Planar display ink",False),create_material("Planar translucent ink",True)]
        self.glyph=Glyphs(font)
        self.s["method"]="Semantic 2D meshes and native font outlines; no source pixel baking; camera Z depth for order only."
    def install(self,pic,frame):
        for o in list(self.collection.objects):
            m=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(m)
        for g in pic.groups:g.build(self.collection,self.mats)
        self.cam.location=(pic.view.x,-pic.view.y,700);self.cam.rotation_euler=(0,0,0);self.cam.data.ortho_scale=H/pic.view.zoom
        self.s.frame_set(frame);bpy.context.view_layer.update()
        assert all(o.type=="MESH" for o in self.collection.objects)
        assert not any(n.type=="TEX_IMAGE" for m in self.mats for n in m.node_tree.nodes)
        return {"objects":len(self.collection.objects),"triangles":sum(len(o.data.polygons) for o in self.collection.objects)}
