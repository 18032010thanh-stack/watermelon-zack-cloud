"""Original procedural planar VFX for the R06 cinematic proof.
This is artwork, not a physical explosion simulation. No image textures.
Blender point attributes provide local coordinates and a deterministic seed
for shaded, soft-edged, irregular smoke cards in the semantic 2D scene.
"""
from planar import *
import bpy
import numpy as np

def node_math(n,l,op,a,b=None):
    q=n.new("ShaderNodeMath");q.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if isinstance(v,(float,int)):q.inputs[i].default_value=v
        else:l.new(v,q.inputs[i])
    return q.outputs[0]
def attr(n,name,output):
    q=n.new("ShaderNodeAttribute");q.attribute_name=name
    return q.outputs[output]
def ramp(n,l,source,stops):
    q=n.new("ShaderNodeValToRGB");q.color_ramp.interpolation="LINEAR"
    for i,(pos,c) in enumerate(stops):
        e=q.color_ramp.elements[i] if i<2 else q.color_ramp.elements.new(pos)
        e.position=pos;e.color=tuple(lin(v/255.) for v in c)+(1,)
    l.new(source,q.inputs[0]);return q.outputs["Color"]
def fx_material(fire=False):
    name="R06 / turbulent fire artwork" if fire else "R06 / lit layered smoke artwork"
    old=bpy.data.materials.get(name)
    if old:return old
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    coord=attr(n,"FXLocal","Vector");tint=attr(n,"FXTint","Color");density=attr(n,"FXDensity","Fac")
    split=n.new("ShaderNodeSeparateXYZ");l.new(coord,split.inputs[0])
    xy=n.new("ShaderNodeCombineXYZ");l.new(split.outputs["X"],xy.inputs[0]);l.new(split.outputs["Y"],xy.inputs[1])
    rr=n.new("ShaderNodeVectorMath");rr.operation="LENGTH";l.new(xy.outputs[0],rr.inputs[0])
    noise=n.new("ShaderNodeTexNoise");noise.noise_dimensions="3D";l.new(coord,noise.inputs["Vector"]);noise.inputs["Scale"].default_value=2.35;noise.inputs["Detail"].default_value=3.5;noise.inputs["Roughness"].default_value=.66;noise.inputs["Distortion"].default_value=.30
    fine=n.new("ShaderNodeTexNoise");fine.noise_dimensions="3D";l.new(coord,fine.inputs["Vector"]);fine.inputs["Scale"].default_value=8.;fine.inputs["Detail"].default_value=2.0;fine.inputs["Roughness"].default_value=.62
    edge=node_math(n,l,"ADD",rr.outputs["Value"],node_math(n,l,"MULTIPLY",node_math(n,l,"SUBTRACT",noise.outputs["Fac"],.5),.51 if not fire else .68))
    coverage=n.new("ShaderNodeMapRange");coverage.clamp=True;coverage.interpolation_type="SMOOTHERSTEP";l.new(edge,coverage.inputs["Value"]);coverage.inputs["From Min"].default_value=.50 if fire else .66;coverage.inputs["From Max"].default_value=1.05;coverage.inputs["To Min"].default_value=1.;coverage.inputs["To Max"].default_value=0.
    alpha=node_math(n,l,"MULTIPLY",coverage.outputs[0],density)
    if fire:
        heat=node_math(n,l,"ADD",edge,node_math(n,l,"MULTIPLY",node_math(n,l,"SUBTRACT",fine.outputs["Fac"],.5),.19))
        col=ramp(n,l,heat,[(0.,(255,253,233)),(.26,(255,246,193)),(.53,(255,193,84)),(.75,(242,113,39)),(1.,(122,36,25))])
        strength=1.7
    else:
        # Native noise-based value modeling plus an asymmetric lit edge. Each
        # cloud card is planar, but it has an illuminated crest and dark folds.
        shade=node_math(n,l,"ADD",node_math(n,l,"MULTIPLY",noise.outputs["Fac"],1.16),node_math(n,l,"MULTIPLY",split.outputs["Y"],.21))
        shade=node_math(n,l,"ADD",shade,node_math(n,l,"MULTIPLY",fine.outputs["Fac"],.24))
        contrast=n.new("ShaderNodeMapRange");contrast.clamp=True;l.new(shade,contrast.inputs["Value"]);contrast.inputs["From Min"].default_value=.24;contrast.inputs["From Max"].default_value=.95;contrast.inputs["To Min"].default_value=.14;contrast.inputs["To Max"].default_value=1.0
        mixn=n.new("ShaderNodeMixRGB");mixn.blend_type="MIX";mixn.inputs[1].default_value=(.015,.019,.030,1);l.new(contrast.outputs[0],mixn.inputs[0]);l.new(tint,mixn.inputs[2]);col=mixn.outputs[0]
        alpha=node_math(n,l,"MULTIPLY",alpha,node_math(n,l,"ADD",.74,node_math(n,l,"MULTIPLY",noise.outputs["Fac"],.26)))
        strength=1.
    emission=n.new("ShaderNodeEmission");l.new(col,emission.inputs["Color"]);emission.inputs["Strength"].default_value=strength
    transparent=n.new("ShaderNodeBsdfTransparent");mixshader=n.new("ShaderNodeMixShader");l.new(alpha,mixshader.inputs[0]);l.new(transparent.outputs[0],mixshader.inputs[1]);l.new(emission.outputs[0],mixshader.inputs[2])
    out=n.new("ShaderNodeOutputMaterial");l.new(mixshader.outputs[0],out.inputs[0]);return m
class Puffs:
    """A set of independent shaded planar cards. Shape comes from native
    procedural shader; cards have no bitmap, geometry is editable."""
    def __init__(self,name,z,fire=False):
        self.name=name;self.z=z;self.fire=fire;self.cards=[]
    def add(self,x,y,rx,ry,color,alpha,seed,angle=0.):
        if rx>0 and ry>0 and alpha>.005:self.cards.append((x,y,rx,ry,color,clamp(alpha),seed,angle))
    def build(self,collection,mats):
        if not self.cards:return None
        vs=[];faces=[];local=[];tints=[];density=[]
        for i,(x,y,rx,ry,col,a,seed,angle) in enumerate(self.cards):
            k=len(vs)
            for u,v in [(-1.18,-1.18),(1.18,-1.18),(1.18,1.18),(-1.18,1.18)]:
                xx,yy=transform((rx*u,ry*v),x,y,1,angle)
                vs.append((xx,-yy,self.z*5+i*.013))
                local.append((u,-v,float(seed)));tints.append(tuple(lin(c/255.) for c in col)+(1.,));density.append(a)
            faces.append((k,k+1,k+2,k+3))
        mesh=bpy.data.meshes.new(self.name+" procedural planar cards");mesh.from_pydata(vs,[],faces);mesh.update()
        a=mesh.attributes.new(name="FXLocal",type="FLOAT_VECTOR",domain="POINT");a.data.foreach_set("vector",np.asarray(local,dtype=np.float32).ravel())
        a=mesh.color_attributes.new(name="FXTint",type="FLOAT_COLOR",domain="POINT");a.data.foreach_set("color",np.asarray(tints,dtype=np.float32).ravel())
        a=mesh.attributes.new(name="FXDensity",type="FLOAT",domain="POINT");a.data.foreach_set("value",np.asarray(density,dtype=np.float32))
        mesh.materials.append(fx_material(self.fire))
        obj=bpy.data.objects.new(self.name,mesh);collection.objects.link(obj);obj["semantic_object"]=self.name;obj["method"]="2D procedural shader, no image input";return obj
def puffs(pic,name,z,fire=False):
    b=Puffs(name,z+.014*len(pic.groups),fire);pic.groups.append(b);return b
def soft_glow(pic,name,z,x,y,rx,ry,col,alpha):
    b=pic.batch(name,z);b.radial(x,y,rx,ry,col,alpha,8,48);return b

def plume(pic,f,state_at,start,hero=False,ground=842):
    # The entire visible history is reconstructed from exact animated nozzle
    # positions. The same world coordinates are retained under camera moves.
    smoky=puffs(pic,"Exhaust / aged shaded cloud cards",58)
    ribbon=pic.batch("Exhaust / connected density core",57)
    samples=[]
    for k in range(start,f+1):
        state=state_at(k)
        if not state or state["thrust"]<=.01:
            samples.append(None);continue
        x,y=state["nozzle"];a=state["angle"];age=(f-k)/30.
        if age>9.5:samples.append(None);continue
        thrust=state["thrust"]
        offset=7+min(14,age*2)
        px=x-sin(a)*offset+age*1.4+sin(k*.17)*min(7,age*2.2)
        py=min(ground-4,y+cos(a)*offset+age*1.7)
        width=(13 if hero else 6.3)+(8.5 if hero else 3.6)*sqrt(max(0,age))
        width*=.94+.09*sin(k*.21)
        opacity=(.79 if hero else .67)*max(0,1-age/11.)*min(1,thrust+.20)
        samples.append((px,py,width,opacity,k,age,a))
    for q,w in zip(samples,samples[1:]):
        if not q or not w:continue
        dx,dy=w[0]-q[0],w[1]-q[1];length=math.hypot(dx,dy)
        if length<.15:continue
        nx,ny=-dy/length,dx/length
        def point(t,a):return (t[0]+nx*t[2]*a,min(ground-1,t[1]+ny*t[2]*a))
        color=(183,193,208) if hero else (155,166,182)
        for u,v,a1,a2 in ((-1,-.46,0,.78),(-.46,0,.78,1),(0,.46,1,.78),(.46,1,.78,0)):
            ribbon.poly([point(q,u),point(w,u),point(w,v),point(q,v)],[rgba(color,q[3]*a1),rgba(color,w[3]*a1),rgba(color,w[3]*a2),rgba(color,q[3]*a2)])
    # Space puffs according to distance, not frame count, to avoid overdraw on hold.
    prev=None
    for q in samples:
        if q is None:prev=None;continue
        x,y,r,alpha,k,age,angle=q
        if prev is not None and dist(prev,(x,y))<max(4,r*.60):continue
        prev=(x,y)
        c=mix((226,229,232) if hero else (202,209,218),(132,143,165),clamp(age/6.))
        smoky.add(x,y,r*1.15,r*1.9,c,alpha*.96,k*.077+age*.20,angle)
        if hero:smoky.add(x+sin(k*.8)*r*.34,y,r*.72,r*1.35,(209,216,228),alpha*.49,k*.11+7+age*.19,angle)
def exhaust(pic,state,f,hero=False,ground=842):
    strength=state["thrust"]
    if strength<=.001:return
    x,y=state["nozzle"];a=state["angle"];s=state["scale"]
    # Thick dynamic flame as layered smooth contour strips, all attached to
    # the animated nozzle. The outer shell cools toward a nonrigid tail.
    b=pic.batch("Engine / white core and turbulent tapered tail",65)
    length=(96 if hero else 48)*s*min(1.25,strength)*(.93+.06*sin(f*.91)+.04*sin(f*1.7))
    width=(14.5 if hero else 12.)*s
    def pt(u,v):
        xx,yy=transform((u,v),x,y,1,a)
        return xx,min(ground-1,yy) if state.get("near_ground",False) else yy
    for layer,(wid,ln,col,alpha) in enumerate([(1.68,1.20,(238,91,26),.67),(1.18,1.,(255,171,49),.96),(.83,.83,(255,222,121),1),(.51,.63,(255,250,230),1)]):
        for i in range(14):
            u=i/14;v=(i+1)/14
            def cross(q):
                wav=.87+.13*sin(q*17-f*.43+layer*.6)
                r=width*wid*(.78+.42*sin(pi*q))*(1-q)**.72*wav
                offset=sin(q*12+f*.29)*width*.12*q
                return pt(offset-r,length*ln*q),pt(offset+r,length*ln*q)
            a0,a1=cross(u);b0,b1=cross(v)
            c0=rgba(col,alpha*(1-u**3));c1=rgba(col,alpha*(1-v**3))
            b.poly([a0,a1,b1,b0],[c0,c0,c1,c1])
    glow=pic.batch("Engine / luminous falloff",64)
    q=pt(0,length*.15);glow.radial(*q,58*s,72*s,(255,166,54),.41 if hero else .28,8,40)
    if hero:
        glow.radial(*q,28*s,36*s,(255,238,155),.48,6,36)
def ground_cloud(pic,f,start,x,ground=842,hero=False):
    if f<start:return
    age=(f-start)/30.;q=smooth(age/.85)
    if q<.001:return
    rng=random.Random(405+int(hero));width=(318 if hero else 122)*smooth(age/1.65)
    opacity=clamp(1-max(0,age-5.0)/4)
    cloud=puffs(pic,"Ground cloud / backlit turbulent masses",59)
    foreground=puffs(pic,"Ground cloud / low foreground veil",74)
    # A broad, nonuniform cloud bank, with independent seeded curl motion.
    for i in range(30 if hero else 16):
        side=-1 if i%2 else 1;u=rng.uniform(.06,1.)
        xx=x+side*(14+width*u)+sin(age*.7+i)*9*q
        rr=(rng.uniform(24,52) if hero else rng.uniform(15,30))*(.37+.76*q)
        yy=ground-rng.uniform(4,45)*(1+.34*q)-rr*.22
        # Strong underside lighting near the engine, gray shaded outskirts.
        hot=max(0,1-abs(xx-x)/(width+35))*.8*max(.16,1-age/4.2)
        color=mix((172,181,196),(255,236,199),hot)
        cloud.add(xx,yy,rr*1.35,rr*.85,color,opacity*(.66+.27*rng.random())*q,i*.51+age*.19,rng.uniform(-.28,.28))
        if i%3==0:
            foreground.add(xx,ground-5-rr*.16,rr*1.5,rr*.45,(155,165,181),opacity*q*.18,i*.31+age*.18)
    soft_glow(pic,"Exhaust / apron light",51,x,ground+21,max(20,width*.78),58 if hero else 28,(255,179,74),.34*q*max(.10,1-age/3.5))
def burst_light(age):
    if age<0:return 0.
    return .98*math.exp(-age*3.5)+.17*math.exp(-age*.8)
def explosion(pic,f,T,impact,ground=842):
    """Illustrative visual loss effect: authored flash, body fragments, layered
    smoke, lit ground and sparse foreground veil. No physical blast model."""
    age=(f-T)/30.
    if age<0:return
    x,y=impact;power=burst_light(age)
    if age<.62:
        q=ease(age/.23)
        glow=pic.batch("Blast / broad illumination behind silhouettes",62)
        glow.radial(x,y,84+75*q,66+57*q,(255,185,68),.62*power,8,48)
        glow.radial(x,y,35+36*q,29+22*q,(255,247,195),.92*power,8,48)
        flames=puffs(pic,"Blast / expanding white amber lobes",64,True)
        for i in range(8):
            a=i*2.399;rx=(20+24*q)*(1+.15*sin(i*5.1))
            xx=x+cos(a)*(8+43*q);yy=y+sin(a)*(5+30*q)-8*q
            flames.add(xx,yy,rx,rx*.82,(255,215,124),clamp(1-age/.65),i*.79+age*.73,a*.2)
        if age<.12:
            core=pic.batch("Blast / sharp hot flash",65)
            core.radial(x,y,42+30*q,31+20*q,(255,252,224),.98*(1-age/.16),7,44)
    # Distinct persistent smoke masses with darker centers, not orange circles.
    q=smooth(age/.68);fade=clamp(1-age/3.2)
    cloud=puffs(pic,"Blast / hot smoke cooling into layered ash",66)
    fore=puffs(pic,"Blast / partial near-ground smoke occlusion",78)
    rng=random.Random(814)
    for i in range(25):
        a=rng.uniform(0,2*pi);u=rng.uniform(.18,1)
        rr=rng.uniform(21,45)*(0.38+.92*q)
        xx=x+cos(a)*(16+112*q)*u+age*5
        yy=y+sin(a)*(10+54*q)*u-age*(10+14*u)
        yy=min(ground-4,yy)
        hot=clamp(power*1.35*(1-u*.53))
        col=mix((106,107,121),(242,153,78),hot)
        cloud.add(xx,yy,rr*1.3,rr*.94,col,.78*fade*smooth((age+.06)/.23),i*.59+age*.30,rng.uniform(-.22,.22))
        if i%4==0 and age>.38:
            fore.add(xx,ground+20-rng.uniform(0,14),rr*1.7,rr*.46,(117,122,139),.27*fade*smooth((age-.38)/.3),i*.29+age*.21)
    # Light streaks are illustrative 2D VFX and fade rapidly.
    sparks=pic.batch("Blast / short glowing spark streaks",67)
    rng=random.Random(957)
    for i in range(48):
        a=rng.uniform(-pi,pi);r=rng.uniform(33,154)*ease(age/.48)
        if age>rng.uniform(.22,.87):continue
        xx=x+cos(a)*r;yy=y+sin(a)*r*.75+age*age*20
        le=rng.uniform(7,25)*(1-.62*clamp(age/.85))
        col=(255,231,159) if i%4 else (255,251,223)
        sparks.line((xx-cos(a)*le,yy-sin(a)*le),(xx,yy),rng.uniform(.7,1.8),col,clamp(1-age/.9),False)
    light=pic.batch("Blast / stretched wet apron reflection",52)
    light.radial(x,ground+37,119+47*q,85+30*q,(244,168,75),.53*power,8,48)
    light.radial(x,ground+15,70,32,(255,239,179),.81*power,7,40)
    for i in range(10):
        yy=ground+6+i*8;rr=(73+sin(i*2.1)*17)*(1-i/14)
        light.line((x-rr,yy),(x+rr,yy),1.4,(255,205,127),power*.30*(1-i/12),False)
def light_receivers(pic,point,power,group_predicate=None):
    """Distance-weighted painted illumination of existing semantic geometry.
    The dark character contour stays dark; light raises metal and bright ink."""
    if power<=.001:return
    x,y=point
    for group in pic.groups:
        if not isinstance(group,Batch):continue
        if not (group_predicate(group) if group_predicate else any(k in group.name for k in ("tower","equipment","work","Apron","crew","Elon","reflection","Reflection","Crane","Platform","Industrial"))):continue
        for i,(xx,ny,z) in enumerate(group.v):
            c=group.c[i];dy=-ny-y;dx=xx-x
            w=clamp(power*.95*math.exp(-(dx*dx/(230*230)+dy*dy/(180*180))))
            if group.name.startswith("Reflection"):w*=.60
            if group.name.startswith("Elon") or "crew" in group.name:
                if max(c[:3])<.15:w*=.12
            boost=(.88,.56,.25)
            group.c[i]=tuple(clamp(c[j]+w*boost[j]*(.28+.72*c[j])) for j in range(3))+(c[3],)
