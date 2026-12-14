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
    noise=n.new("ShaderNodeTexNoise");noise.noise_dimensions="3D";l.new(coord,noise.inputs["Vector"]);noise.inputs["Scale"].default_value=2.05;noise.inputs["Detail"].default_value=2.8;noise.inputs["Roughness"].default_value=.58;noise.inputs["Distortion"].default_value=.42
    fine=n.new("ShaderNodeTexNoise");fine.noise_dimensions="3D";l.new(coord,fine.inputs["Vector"]);fine.inputs["Scale"].default_value=8.;fine.inputs["Detail"].default_value=2.0;fine.inputs["Roughness"].default_value=.62
    edge=node_math(n,l,"ADD",rr.outputs["Value"],node_math(n,l,"MULTIPLY",node_math(n,l,"SUBTRACT",noise.outputs["Fac"],.5),.72 if not fire else .76))
    coverage=n.new("ShaderNodeMapRange");coverage.clamp=True;coverage.interpolation_type="SMOOTHERSTEP";l.new(edge,coverage.inputs["Value"]);coverage.inputs["From Min"].default_value=.43 if fire else .49;coverage.inputs["From Max"].default_value=1.13;coverage.inputs["To Min"].default_value=1.;coverage.inputs["To Max"].default_value=0.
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

def reflected_cards(pic,src,ground,gain=.30):
    # Exact semantic cloud cards reflected across the wet apron; compress
    # and dim vertically rather than duplicating a screen image.
    dst=puffs(pic,"Reflection / "+src.name,43.0,src.fire)
    for x,y,rx,ry,col,a,seed,angle in src.cards:
        d=max(0,ground-y)
        if d<4:continue
        yy=ground+d*.91;rr=min(ry*.78,max(2,d*.76))
        dst.add(x+sin(d*.062+x*.012)*min(4,d*.022),yy,rx,rr,tuple(k*.76 for k in col),a*gain*math.exp(-d/440),seed+.13,-angle)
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
        width=(15.5 if hero else 5.7)+(15.5 if hero else 5.1)*sqrt(max(0,age))
        width*=.88+.23*sin(k*.16+age*.65)+.10*sin(k*.61)
        # Old arcs become soft wisps instead of a permanently opaque tube.
        # The successful launch preserves a much denser, widening column.
        lifetime=7.8 if hero else 3.9
        opacity=(.82 if hero else .73)*math.exp(-age/lifetime)*min(1,thrust+.20)
        if not hero:opacity*=1-.64*smooth((f-294)/45)
        samples.append((px,py,width,opacity,k,age,a))
    for q,w in zip(samples,samples[1:]):
        if not q or not w:continue
        dx,dy=w[0]-q[0],w[1]-q[1];length=math.hypot(dx,dy)
        if length<.15:continue
        nx,ny=-dy/length,dx/length
        def point(t,a):return (t[0]+nx*t[2]*a,min(ground-1,t[1]+ny*t[2]*a))
        color=(202,209,221) if hero else (164,175,190)
        for u,v,a1,a2 in ((-1,-.46,0,.78),(-.46,0,.78,1),(0,.46,1,.78),(.46,1,.78,0)):
            ribbon.poly([point(q,u),point(w,u),point(w,v),point(q,v)],[rgba(color,q[3]*a1*.40),rgba(color,w[3]*a1*.40),rgba(color,w[3]*a2*.40),rgba(color,q[3]*a2*.40)])
    # Space puffs according to distance, not frame count, to avoid overdraw on hold.
    prev=None
    for q in samples:
        if q is None:prev=None;continue
        x,y,r,alpha,k,age,angle=q
        if prev is not None and dist(prev,(x,y))<max(3,r*.49):continue
        prev=(x,y)
        c=mix((226,229,232) if hero else (202,209,218),(132,143,165),clamp(age/6.))
        # Orient the broad painted curls along the actual exhaust path.
        turbulent=.94+.25*sin(k*.37+age*.93)
        smoky.add(x+sin(k*.32+age*.7)*r*.23,y,r*1.19*turbulent,r*1.65,c,alpha*.82,k*.077+age*.20,angle)
        if hero or k%3==0:
            smoky.add(x+sin(k*.8+age*.51)*r*.47,y+cos(k*.7)*r*.22,r*.79,r*1.18,(217,222,231) if hero else (189,198,212),alpha*.43,k*.11+7+age*.19,angle)
    pic.reflect(ribbon,ground,.25)
    reflected_cards(pic,smoky,ground,.22)
def exhaust(pic,state,f,hero=False,ground=842):
    strength=state["thrust"]
    if strength<=.001:return
    x,y=state["nozzle"];a=state["angle"];s=state["scale"]
    # Soft-edged continuous gradient mesh, not stacked rigid triangles.
    # Cross-section changes with animated turbulence, white core burns out
    # gradually into a broad yellow-orange tail.
    b=pic.batch("Engine / continuous soft luminous flame",65)
    length=(113 if hero else 63)*s*min(1.26,strength)*(.96+.06*sin(f*.67)+.035*sin(f*1.8))
    width=(14.8 if hero else 11.8)*s
    def pt(u,v):
        xx,yy=transform((u,v),x,y,1,a)
        return xx,min(ground-1,yy) if state.get("near_ground",False) else yy
    zones=[(-1,0,(235,93,30)),(-.74,.54,(247,143,39)),(-.44,.93,(255,208,93)),(-.18,1,(255,246,199)),(0,1,(255,253,237)),(.18,1,(255,246,199)),(.44,.93,(255,208,93)),(.74,.54,(247,143,39)),(1,0,(235,93,30))]
    def cross(q,u):
        r=width*(.77+.67*sin(pi*q))*(1-q)**.69*(.98+.15*sin(q*19-f*.36)+.075*sin(q*38+f*.21))
        off=width*.22*sin(q*17-f*.4)*q
        return pt(off+r*u,length*q)
    def color(q,c,alpha):
        return rgba(mix(c,(232,110,43),smooth((q-.32)/.68)*.78),alpha*(1-q**2.4))
    for i in range(22):
        q=i/22;w=(i+1)/22
        for (u,aa,ca),(v,bb,cb) in zip(zones,zones[1:]):
            b.poly([cross(q,u),cross(q,v),cross(w,v),cross(w,u)],[color(q,ca,aa),color(q,cb,bb),color(w,cb,bb),color(w,ca,aa)])
    glow=pic.batch("Engine / broad optical halo",64)
    q=pt(0,length*.20)
    glow.radial(*q,77*s,95*s,(255,153,45),.38 if hero else .29,8,44)
    glow.radial(*q,38*s,58*s,(255,221,129),.48,7,40)
    hot=puffs(pic,"Engine / turbulent hot core accents",65.25,True)
    for i in range(3):
        t=.18+i*.19;xx,yy=pt(sin(f*.7+i)*width*.13,length*t)
        hot.add(xx,yy,width*(.51-i*.09),length*(.19-i*.023),(255,235,161),.33*(1-i*.22),i*.71+f*.09,a)
    if state.get("near_ground",False):
        pic.reflect(b,ground,.43)
def ground_cloud(pic,f,start,x,ground=842,hero=False):
    if f<start:return
    age=(f-start)/30.;q=smooth(age/.85)
    if q<.001:return
    rng=random.Random(405+int(hero));width=(362 if hero else 122)*smooth(age/1.45)
    opacity=clamp(1-max(0,age-5.0)/4)
    cloud=puffs(pic,"Ground cloud / backlit turbulent masses",59)
    foreground=puffs(pic,"Ground cloud / low foreground veil",74)
    # A broad, nonuniform cloud bank, with independent seeded curl motion.
    for i in range(36 if hero else 16):
        side=-1 if i%2 else 1;u=rng.uniform(.06,1.)
        xx=x+side*(14+width*u)+sin(age*.7+i)*9*q
        rr=(rng.uniform(32,73) if hero else rng.uniform(15,30))*(.31+.86*q)
        yy=ground-rng.uniform(5,60)*(1+.47*q)-rr*.22
        # Strong underside lighting near the engine, gray shaded outskirts.
        hot=max(0,1-abs(xx-x)/(width+35))*.8*max(.16,1-age/4.2)
        color=mix((191,201,214),(255,247,222),hot)
        cloud.add(xx,yy,rr*1.42,rr*.96,color,opacity*(.64+.28*rng.random())*q,i*.51+age*.22,rng.uniform(-.28,.28))
        if i%3==0:
            foreground.add(xx,ground-5-rr*.16,rr*1.5,rr*.45,(155,165,181),opacity*q*.18,i*.31+age*.18)
    reflected_cards(pic,cloud,ground,.23)
    soft_glow(pic,"Exhaust / apron light",51,x,ground+21,max(20,width*.84),76 if hero else 28,(255,200,112),.44*q*max(.10,1-age/3.5))
def burst_light(age):
    if age<0:return 0.
    return .98*math.exp(-age*2.8)+.22*math.exp(-age*.9)
def explosion(pic,f,T,impact,ground=842):
    """Illustrative visual loss effect: authored flash, body fragments, layered
    smoke, lit ground and sparse foreground veil. No physical blast model."""
    age=(f-T)/30.
    if age<0:return
    x,y=impact;power=burst_light(age)
    if age<.83:
        q=ease(age/.24)
        # Broad photographic-style glow and overlapping fire masses behind
        # the actor. Keep the hot white center readable through early smoke.
        glow=pic.batch("Blast / amber atmospheric bloom",62)
        glow.radial(x,y,148+60*q,92+50*q,(255,170,62),.69*power,9,56)
        glow.radial(x,y,88+28*q,58+32*q,(255,240,181),.93*power,8,48)
        flames=puffs(pic,"Blast / bright irregular expanding lobes",68.0,True)
        firehold=clamp(1-age/.77)
        for i in range(9):
            a=i*2.399;rr=(29+36*q)*(1+.18*sin(i*5.1))
            xx=x+cos(a)*(9+49*q);yy=y+sin(a)*(5+34*q)-7*q
            flames.add(xx,yy,rr,rr*.75,(255,215,124),firehold,i*.79+age*.73,a*.2)
        if age<.29:
            core=pic.batch("Blast / sustained white-hot center",68.6)
            a=1-smooth((age-.09)/.20)
            core.radial(x,y,71+20*q,48+16*q,(255,252,234),.98*a,8,48)
            for i in range(5):
                theta=i*2.399;dx=cos(theta)*37*q;dy=sin(theta)*23*q
                core.radial(x+dx,y+dy,34+12*q,27+7*q,(255,248,205),.85*a,6,32)
    # Distinct persistent smoke masses with darker centers, not orange circles.
    q=smooth(age/.68);fade=clamp(1-age/3.2)
    cloud=puffs(pic,"Blast / hot smoke cooling into layered ash",66)
    fore=puffs(pic,"Blast / partial near-ground smoke occlusion",78)
    rng=random.Random(814)
    for i in range(31):
        a=rng.uniform(0,2*pi);u=rng.uniform(.18,1)
        rr=rng.uniform(29,59)*(0.34+.94*q)
        xx=x+cos(a)*(17+152*q)*u+age*6
        yy=y+sin(a)*(12+78*q)*u-age*(11+17*u)
        yy=min(ground-4,yy)
        hot=clamp(power*1.35*(1-u*.53))
        col=mix((127,125,134),(249,170,94),hot)
        cloud.add(xx,yy,rr*1.38,rr*.99,col,.87*fade*smooth((age+.015)/.32),i*.59+age*.30,rng.uniform(-.22,.22))
        if i%3==0 and age>.32:
            fore.add(xx,ground+19-rng.uniform(0,17),rr*1.65,rr*.57,(133,134,148),.43*fade*smooth((age-.32)/.31),i*.29+age*.21)
    reflected_cards(pic,cloud,ground,.31)
    # Light streaks are illustrative 2D VFX and fade rapidly.
    sparks=pic.batch("Blast / short glowing spark streaks",67)
    rng=random.Random(957)
    for i in range(48):
        a=rng.uniform(-pi,pi);r=rng.uniform(38,205)*ease((age+.035)/.48)
        if age>rng.uniform(.22,.87):continue
        xx=x+cos(a)*r;yy=y+sin(a)*r*.75+age*age*20
        le=rng.uniform(13,38)*(1-.72*clamp(age/.85))
        col=(255,231,159) if i%4 else (255,251,223)
        sparks.line((xx-cos(a)*le,yy-sin(a)*le),(xx,yy),rng.uniform(.7,1.8),col,clamp(1-age/.9),False)
    light=pic.batch("Blast / stretched wet apron reflection",52)
    light.radial(x,ground+43,178+46*q,98+40*q,(248,176,82),.64*power,9,56)
    light.radial(x,ground+21,103,45,(255,246,198),.88*power,8,48)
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
