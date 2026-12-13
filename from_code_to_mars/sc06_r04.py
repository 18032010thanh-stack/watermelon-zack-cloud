"""Native Blender SC06 style/animation gate. No video textures or QMS2.
All models are procedural original geometry, editable in Blender.
Run via GitHub Actions only. Not a final scene approval.
"""
import bpy, math, random, os, sys, argparse, json, time
from mathutils import Vector
from math import sin, cos, pi
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
p=argparse.ArgumentParser()
p.add_argument("--out",default="preview")
p.add_argument("--frames",default="886,920,980,1050")
p.add_argument("--scale",type=int,default=50)
p.add_argument("--samples",type=int,default=16)
p.add_argument("--no-blend",action="store_true")
a=p.parse_args(args)
os.makedirs(a.out,exist_ok=True)
random.seed(913)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine="CYCLES"
S.cycles.device="CPU"
S.cycles.samples=a.samples
S.cycles.use_denoising=True
S.cycles.max_bounces=6
S.cycles.volume_bounces=1
# Preserve resolution and nominal samples; use adaptive termination.
S.cycles.use_adaptive_sampling=True
S.cycles.adaptive_threshold=.035
S.render.use_persistent_data=True
S.render.resolution_x=1440
S.render.resolution_y=2560
S.render.resolution_percentage=a.scale
S.render.fps=30
S.frame_start=882
S.frame_end=1107
S.render.image_settings.file_format="PNG"
S.render.image_settings.color_mode="RGB"
S.render.film_transparent=False
S.view_settings.view_transform="AgX"
S.view_settings.look="AgX - Medium High Contrast"
S.view_settings.exposure=0.0
def mat(name,c,metal=0,rough=.5,em=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    n=m.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value=(*c,1)
    n.inputs["Metallic"].default_value=metal
    n.inputs["Roughness"].default_value=rough
    if em:
        n.inputs["Emission Color"].default_value=(*c,1)
        n.inputs["Emission Strength"].default_value=em
    return m
white=mat("White matte stickmen",(.94,.96,.99),0,.52,0.18)
shell=mat("Rocket white painted alloy",(.92,.94,.98),.045,.32)
black=mat("Charcoal rubber",(.025,.032,.043),.2,.42)
steel=mat("Weathered structural steel",(.16,.19,.23),.75,.33)
floor=mat("Glossy black wet apron",(.013,.016,.026),.30,.045)
dark=mat("Distant charcoal architecture",(.013,.017,.027),.03,.82)
amber=mat("Safety amber",(.9,.43,.035),.2,.4)
red=mat("Signal red",(.6,.018,.025),.1,.4)
lit=mat("Warm lit windows",(.69,.44,.19),0,.6,.80)
coldlit=mat("Cold windows",(.18,.27,.39),0,.65,.18)
textmat=mat("Text luminous white",(.92,.94,.99),0,.4,2)
flame=mat("Hot exhaust core",(1,.35,.035),0,.2,12)
inner=mat("White hot exhaust",(1,.84,.38),0,.3,20)
def attach(o,m):
    if m:o.data.materials.append(m)
    return o
def cube(n,loc,d,m,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=n;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    attach(o,m)
    if bevel:
        b=o.modifiers.new("Edge highlights","BEVEL");b.width=bevel;b.segments=2
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def sphere(n,loc,r,m,scale=(1,1,1),segments=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=12,radius=r,location=loc)
    o=bpy.context.object;o.name=n;o.scale=scale;attach(o,m)
    for f in o.data.polygons:f.use_smooth=True
    return o
def cyl(n,loc,r,d,m,verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=loc)
    o=bpy.context.object;o.name=n;attach(o,m)
    for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
    return o
def rod(n,aa,bb,r,m,verts=12):
    aa,bb=Vector(aa),Vector(bb); v=bb-aa
    o=cyl(n,(aa+bb)/2,r,v.length,m,verts)
    o.rotation_mode="QUATERNION";o.rotation_quaternion=v.to_track_quat("Z","Y")
    return o
def lathe(n,profile,m,sides=64):
    verts=[(r*cos(2*pi*i/sides),r*sin(2*pi*i/sides),z) for z,r in profile for i in range(sides)]
    faces=[(j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i) for j in range(len(profile)-1) for i in range(sides)]
    faces += [tuple(reversed(range(sides))),tuple(range((len(profile)-1)*sides,len(profile)*sides))]
    me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(n,me);S.collection.objects.link(o);attach(o,m)
    for f in me.polygons:f.use_smooth=len(f.vertices)==4
    return o
def empty(n,loc=(0,0,0)):
    o=bpy.data.objects.new(n,None);S.collection.objects.link(o);o.location=loc;return o
def point(n,loc,energy,col,radius=1):
    d=bpy.data.lights.new(n,"POINT");d.energy=energy;d.color=col;d.shadow_soft_size=radius
    o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=loc;return o
def area(n,loc,target,energy,color,size):
    d=bpy.data.lights.new(n,"AREA");d.energy=energy;d.color=color;d.shape="DISK";d.size=size
    o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    return o
def worldtext(n,body,loc,size,material=textmat):
    c=bpy.data.curves.new(n,"FONT");c.body=body;c.align_x="CENTER";c.align_y="CENTER";c.size=size;c.extrude=.001
    o=bpy.data.objects.new(n,c);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(pi/2,0,0);attach(o,material);return o
def sky():
    w=bpy.data.worlds.new("Night ambience");S.world=w;w.use_nodes=True
    w.node_tree.nodes.get("Background").inputs[0].default_value=(.035,.045,.08,1)
    w.node_tree.nodes.get("Background").inputs[1].default_value=.40
    m=bpy.data.materials.new("Skyline navy violet sky");m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    tc=t.nodes.new("ShaderNodeTexCoord");sep=t.nodes.new("ShaderNodeSeparateXYZ");t.links.new(tc.outputs["Generated"],sep.inputs[0])
    ramp=t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=0
    ramp.color_ramp.elements[0].color=(.067,.037,.075,1)
    ramp.color_ramp.elements[1].position=.65
    ramp.color_ramp.elements[1].color=(.004,.008,.023,1)
    ramp.color_ramp.elements.new(.22).color=(.016,.023,.055,1)
    t.links.new(sep.outputs["Z"],ramp.inputs[0])
    e=t.nodes.new("ShaderNodeEmission");e.inputs[1].default_value=.65;t.links.new(ramp.outputs[0],e.inputs[0])
    out=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(e.outputs[0],out.inputs[0])
    cube("Huge gradient backdrop",(0,60,30),(130,.08,70),m)
    moon=mat("Moon soft emission",(.72,.77,.86),0,.85,1.7)
    n=moon.node_tree.nodes;l=moon.node_tree.links
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=9
    ramp=n.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=(.24,.28,.34,1);ramp.color_ramp.elements[1].color=(.78,.80,.75,1)
    l.new(noise.outputs["Fac"],ramp.inputs[0]);l.new(ramp.outputs[0],n.get("Principled BSDF").inputs["Emission Color"])
    sphere("Textured moon",(-3.65,35,11.4),.63,moon)
def city():
    # Real building silhouettes with aggregated geometry for tiny windows.
    vs=[];fs=[];mi=[]
    def window(x,y,z,w,h,idx):
        k=len(vs);vs.extend([(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)])
        fs.append((k,k+1,k+2,k+3));mi.append(idx)
    for layer in range(3):
        y=18+layer*7
        for i in range(84):
            x=(i-41.5)*.43+random.uniform(-.15,.15)
            w=random.uniform(.28,.60);h=random.uniform(.9,3.05)+layer*.12
            cube("Skyline L%d.%02d"%(layer,i),(x,y,h/2),(w,1.4,h),dark)
            for j in range(int(h/.18)):
                for k in range(2):
                    if random.random()<.32:window(x+(k-.5)*w*.43,y-.705,.12+j*.18,w*.08,.035,0 if random.random()<.33 else 1)
    m=bpy.data.meshes.new("Window mesh");m.from_pydata(vs,[],fs);m.update()
    o=bpy.data.objects.new("Thousands of city windows",m);S.collection.objects.link(o)
    o.data.materials.append(lit);o.data.materials.append(coldlit)
    for f,idx in zip(m.polygons,mi):f.material_index=idx
def tower(x,y,h):
    zstep=1.35;w=1.22
    for dx in (-w/2,w/2):
        for dy in (-w/2,w/2):
            rod("Tower upright",(x+dx,y+dy,.18),(x+dx,y+dy,h),.045,steel)
    for z in [i*zstep+.2 for i in range(int(h/zstep))]:
        for dy in (-w/2,w/2):
            rod("Cross rail",(x-w/2,y+dy,z),(x+w/2,y+dy,z),.025,steel)
            rod("X brace",(x-w/2,y+dy,z),(x+w/2,y+dy,min(h,z+zstep)),.022,steel)
            rod("X brace",(x+w/2,y+dy,z),(x-w/2,y+dy,min(h,z+zstep)),.022,steel)
        for dx in (-w/2,w/2):
            rod("Side brace",(x+dx,y-w/2,z),(x+dx,y+w/2,min(h,z+zstep)),.023,steel)
        if int(z/zstep)%2==0:
            cube("Platform",(x,y,z+.03),(1.55,1.55,.075),amber,.015)
    cube("Tower footing",(x,y,.12),(2,2,.24),steel,.04)
    for i in range(3):
        z=2.8+i*2.75
        cube("Access gantry",(x+1.3,y,z),(2.5,.48,.12),steel,.02)
        rod("Gantry rail",(x,y-.28,z+.42),(x+2.45,y-.28,z+.42),.022,amber)
    sphere("Tower warning beacon",(x,y,h+.12),.085,mat("Beacon emission",(.8,.015,.01),0,.3,4))
def human(name,loc,pose="watch",size=1):
    root=empty(name,loc);root.scale=(size,)*3
    # Joint endpoints in local space; each rod remains independently editable.
    hip=(0,0,.82);shoulder=(0,0,1.24);neck=(0,0,1.42)
    head=sphere(name+" head",(0,0,1.59),.13,white)
    head.parent=root
    parts=[(hip,neck,.043),(hip,(-.13,0,.4),.035),((-.13,0,.4),(-.17,-.065,.07),.033),(hip,(.16,.03,.41),.035),((.16,.03,.41),(.2,-.01,.07),.033)]
    if pose=="watch":
        parts += [(shoulder,(-.25,0,1.03),.031),((-.25,0,1.03),(-.32,-.05,.85),.029),(shoulder,(.28,0,1.13),.031),((.28,0,1.13),(.48,-.03,1.33),.029)]
    else:
        parts += [(shoulder,(-.25,0,1.09),.031),((-.25,0,1.09),(-.42,-.08,1.24),.029),(shoulder,(.26,0,1.05),.031),((.26,0,1.05),(.33,-.05,.87),.029)]
    for i,(aa,bb,r) in enumerate(parts):
        o=rod(name+" limb %02d"%i,aa,bb,r*.76,white);o.parent=root
        if i>0:
            o=sphere(name+" joint",bb,r*.77,white,segments=12);o.parent=root
    for x in (-.17,.2):
        o=cube(name+" foot",(x,-.075,.045),(.085,.15,.05),white,.021);o.parent=root
    return root
sky();city()
cube("Reflective launch apron",(0,0,-.12),(220,220,.24),floor)
tower(-3.0,.65,10.2)
# Practical ground equipment, markings and lights.
cube("Launch slab",(.0,.1,.13),(4.8,3,.26),steel,.045)
for i in range(14):
    cube("Hazard stripe",(-2.12+i*.32,-1.42,.272),(.16,.23,.022),amber)
for x in (-5.4,5.4):
    rod("Light mast",(x,2,0),(x,2,5.2),.045,steel)
    for j in range(3):
        cube("Floodlight housing",(x+(j-1)*.23,2,5.18),(.19,.17,.13),steel,.025)
        cube("Floodlight diffuser",(x+(j-1)*.23,1.90,5.18),(.13,.02,.075),lit)
    area("Practical floodlight",(x,1.8,5.1),(0,-1,.5),600,(.6,.72,1),3)
for i,x in enumerate((-4.7,-4.1,3.8,4.5)):
    cube("Industrial control cabinet",(x,.5,.43),(.52,.65,.86),steel,.04)
    cube("Control status panel",(x,.165,.57),(.22,.025,.21),amber,.015)
    sphere("Status LED",(x,.14,.75),.035,lit,segments=12)
    if i%2==0:cube("Equipment base",(x,.5,.09),(.68,.8,.15),black,.02)
h1=human("Elon", (2.8,-1.8,.04))
h2=human("Engineer", (3.9,-.7,.04),"work",.93)
h3=human("Engineer", (-4.7,-1.3,.04),"work",.91)
worldtext("Elon label","ELON MUSK",(2.8,-1.84,2.1),.19)
# Falcon 1 silhouette, intentionally stylized, not a CAD model.
rocket=empty("Falcon 1 independent assembly",(0,0,.5))
def rchild(o):o.parent=rocket;return o
rchild(lathe("First-stage fuselage",[(0,.40),(.14,.45),(.65,.45),(6.30,.45),(6.43,.40)],shell))
rchild(cyl("Lower dark skirt",(0,0,.27),.452,.24,black))
for z in (1.35,5.88,6.32):
    rchild(cyl("Body seam",(0,0,z),.454,.035,steel))
rchild(lathe("Payload fairing",[(6.43,.40),(6.63,.43),(7.02,.43),(7.42,.33),(7.80,.17),(8.05,.02),(8.09,0)],shell))
rchild(lathe("Merlin bell stylized",[(-.32,.25),(-.2,.21),(.0,.12),(.13,.12)],steel))
rchild(worldtext("Rocket marking","FALCON 1",(0,-.456,4.55),.17,black))
rchild(worldtext("Fourth flight","04",(0,-.457,3.89),.32,black))
# Warm luminous exhaust meshes, independent visual effect.
outer=rchild(lathe("Exhaust envelope",[(-3.15,0),(-2.85,.07),(-2.25,.12),(-1.75,.22),(-1.1,.27),(-.65,.29),(-.3,.20)],flame))
core=rchild(lathe("Exhaust white core",[(-1.85,0),(-1.5,.06),(-.85,.13),(-.3,.13)],inner))
firelight=point("Engine dynamic illumination",(0,0,.8),0,(1,.30,.06),1.1)
def smoke_material():
    m=bpy.data.materials.new("Soft procedural ash volume");m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    tc=t.nodes.new("ShaderNodeTexCoord");v=t.nodes.new("ShaderNodeVectorMath");v.operation="DISTANCE";v.inputs[1].default_value=(.5,.5,.5);t.links.new(tc.outputs["Generated"],v.inputs[0])
    ramp=t.nodes.new("ShaderNodeMapRange");ramp.inputs["From Min"].default_value=.18;ramp.inputs["From Max"].default_value=.50;ramp.inputs["To Min"].default_value=1.75;ramp.inputs["To Max"].default_value=0;t.links.new(v.outputs["Value"],ramp.inputs["Value"])
    n=t.nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=5.0;n.inputs["Detail"].default_value=3;t.links.new(tc.outputs["Generated"],n.inputs["Vector"])
    mul=t.nodes.new("ShaderNodeMath");mul.operation="MULTIPLY";t.links.new(ramp.outputs[0],mul.inputs[0]);t.links.new(n.outputs["Fac"],mul.inputs[1])
    vol=t.nodes.new("ShaderNodeVolumePrincipled");vol.inputs["Color"].default_value=(.53,.56,.61,1);t.links.new(mul.outputs[0],vol.inputs["Density"]);vol.inputs["Anisotropy"].default_value=.18
    out=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(vol.outputs[0],out.inputs["Volume"])
    return m
smoke=smoke_material()
puffs=[]
for i in range(12):
    o=sphere("Ground vapor %02d"%i,(0,0,-30),1,smoke,segments=16);puffs.append(o)
# R03: one continuous, bounded procedural volume replaces thirty overlapping
# airborne volumes. A soft radial falloff and anisotropic noise avoid beads.
trailmat=bpy.data.materials.new("Continuous tapered vapor trail");trailmat.use_nodes=True
tr=trailmat.node_tree;tr.nodes.clear()
tc=tr.nodes.new("ShaderNodeTexCoord")
sep=tr.nodes.new("ShaderNodeSeparateXYZ");tr.links.new(tc.outputs["Generated"],sep.inputs[0])
xy=tr.nodes.new("ShaderNodeCombineXYZ");tr.links.new(sep.outputs["X"],xy.inputs["X"]);tr.links.new(sep.outputs["Y"],xy.inputs["Y"])
dist=tr.nodes.new("ShaderNodeVectorMath");dist.operation="DISTANCE";dist.inputs[1].default_value=(.5,.5,0);tr.links.new(xy.outputs[0],dist.inputs[0])
fade=tr.nodes.new("ShaderNodeMapRange");fade.inputs["From Min"].default_value=.09;fade.inputs["From Max"].default_value=.49;fade.inputs["To Min"].default_value=1.6;fade.inputs["To Max"].default_value=0;tr.links.new(dist.outputs["Value"],fade.inputs["Value"])
stretch=tr.nodes.new("ShaderNodeVectorMath");stretch.operation="MULTIPLY";stretch.inputs[1].default_value=(4,4,28);tr.links.new(tc.outputs["Generated"],stretch.inputs[0])
noise=tr.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=1.4;noise.inputs["Detail"].default_value=2.3;tr.links.new(stretch.outputs[0],noise.inputs["Vector"])
mult=tr.nodes.new("ShaderNodeMath");mult.operation="MULTIPLY";tr.links.new(fade.outputs[0],mult.inputs[0]);tr.links.new(noise.outputs["Fac"],mult.inputs[1])
pv=tr.nodes.new("ShaderNodeVolumePrincipled");pv.inputs["Color"].default_value=(.63,.65,.68,1);pv.inputs["Anisotropy"].default_value=.12;tr.links.new(mult.outputs[0],pv.inputs["Density"])
out=tr.nodes.new("ShaderNodeOutputMaterial");tr.links.new(pv.outputs[0],out.inputs["Volume"])
trail=lathe("Continuous smoke trail",[(0,.52),(.06,.68),(.15,.63),(.30,.52),(.43,.54),(.57,.39),(.72,.35),(.84,.26),(.95,.20),(1,.19)],trailmat,32)
area("Cool moon key",(-7,-5,13),(0,0,3),1300,(.48,.61,1),8)
area("Neutral rim",(4,6,12),(0,0,4),1600,(.72,.81,1),6)
area("Warm industrial fill",(-4,-2,4),(0,0,1),150,(1,.59,.26),3)
# Directional moon fill follows all altitudes without a camera-mounted lamp.
sun_data=bpy.data.lights.new("Cool moon direction","SUN");sun_data.energy=.65;sun_data.color=(.72,.82,1);sun_data.angle=.15
sun_obj=bpy.data.objects.new("Cool moon direction",sun_data);S.collection.objects.link(sun_obj);sun_obj.rotation_euler=(Vector((.35,.65,-1))).to_track_quat("-Z","Y").to_euler()
camdata=bpy.data.cameras.new("Launch tracking camera");cam=bpy.data.objects.new("Launch tracking camera",camdata);S.collection.objects.link(cam);S.camera=cam
camdata.type="ORTHO";camdata.ortho_scale=19.8
title=worldtext("Date caption","2008  /  FLIGHT 04",(0,0,0),.36);title.parent=cam;title.location=(0,7.25,-10);title.rotation_euler=(0,0,0)
sub=worldtext("Mission status","THE FOURTH ATTEMPT",(0,0,0),.22);sub.parent=cam;sub.location=(0,6.64,-10);sub.rotation_euler=(0,0,0)
def clamp(x):return min(1,max(0,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
# Independent native orbital environment: no source footage or AI texture.
earth_m=mat("Procedural Earth ocean",(.025,.13,.32),0,.6)
nt=earth_m.node_tree;n=nt.nodes;l=nt.links;pr=n.get("Principled BSDF")
coord=n.new("ShaderNodeTexCoord");noise=n.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value=3.6;noise.inputs["Detail"].default_value=5.5
l.new(coord.outputs["Generated"],noise.inputs["Vector"])
ramp=n.new("ShaderNodeValToRGB")
for e in list(ramp.color_ramp.elements)[2:]:ramp.color_ramp.elements.remove(e)
ramp.color_ramp.elements[0].position=.23;ramp.color_ramp.elements[0].color=(.005,.025,.12,1)
ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(.57,.55,.34,1)
for pos,col in [(.49,(.015,.17,.44,1)),(.52,(.08,.24,.11,1)),(.65,(.19,.33,.12,1))]:ramp.color_ramp.elements.new(pos).color=col
l.new(noise.outputs["Fac"],ramp.inputs[0])
cloud=n.new("ShaderNodeTexNoise");cloud.inputs["Scale"].default_value=7.0;cloud.inputs["Detail"].default_value=5.0
l.new(coord.outputs["Generated"],cloud.inputs["Vector"])
mask=n.new("ShaderNodeMapRange");mask.inputs["From Min"].default_value=.52;mask.inputs["From Max"].default_value=.73;mask.inputs["To Max"].default_value=.93;l.new(cloud.outputs["Fac"],mask.inputs["Value"])
mix=n.new("ShaderNodeMixRGB");mix.inputs[2].default_value=(.81,.86,.93,1);l.new(mask.outputs[0],mix.inputs[0]);l.new(ramp.outputs[0],mix.inputs[1]);l.new(mix.outputs[0],pr.inputs["Base Color"])
earth=sphere("Earth — stylized orbital curvature",(200,6,-4.1),7.5,earth_m,segments=128)
orb=empty("Falcon 1 orbital upper-stage")
for o in [lathe("Upper-stage hull",[(0,.24),(.12,.28),(1.53,.28),(1.69,.24),(1.90,.06),(1.96,0)],shell),cyl("Upper stage separation band",(0,0,.45),.284,.055,black),lathe("Kestrel nozzle",[(-.28,.18),(-.1,.11),(.1,.07)],steel)]:o.parent=orb
orb_bg=mat("Deep navy orbital background",(.002,.004,.013),0,.9,1)
cube("Orbital backdrop",(200,40,0),(55,.06,55),orb_bg)
star_m=mat("Faint white stars",(.60,.72,.90),0,.8,1.8)
for i in range(80):
    sphere("Orbit star",(200+random.uniform(-16,16),34,random.uniform(-20,20)),random.uniform(.009,.026),star_m,segments=8)
area("Orbital sun fill",(191,-8,9),(200,5,-2),2500,(.88,.94,1),8)
area("Orbital stage rim",(206,-6,4),(200,-7,4),400,(.58,.72,1),4)
def state(frame):
    S.frame_set(frame)
    t=(frame-882)/30
    q=max(0,t-.30)
    height=.48+.82*q*q
    rocket.location.z=height
    rocket.location.x=.065*sin(t*.7)*q
    rocket.rotation_euler.y=.012*sin(t*.7)*q
    on=t>=0
    for o in (outer,core):
        o.hide_render=not on;o.scale=(1+.06*sin(t*17),1+.04*cos(t*20),.65+.32*ease(t)+.04*sin(t*22))
    firelight.data.energy=(4000+650*sin(t*23)) if on else 0
    firelight.location=rocket.location+Vector((0,0,-.65))
    for i,o in enumerate(puffs):
        age=t-i*.08
        if age<=0:o.hide_render=True;continue
        o.hide_render=False
        drift=.25+min(4.0,age*.98)
        o.location=(cos(i*2.399)*drift,sin(i*2.399)*drift*.50,.30+min(.90,age*.16))
        r=.47+.22*min(4,age)
        o.scale=(r*1.48,r,r*.58)
    trail.hide_render=height<1.25
    trail.location=(rocket.location.x*.20,0,.28)
    trail.scale=(1+.025*sin(t*2),1,max(.1,height-.52))
    follow=.95*max(0,height-1.2)
    cam.location=(.25,-36,8.4+follow)
    target=Vector((0,0,6.2+follow))
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    camdata.ortho_scale=18.8+4.0*ease(t/6)
    sub.data.body="LIFTOFF" if t>=.4 else "THE FOURTH ATTEMPT"
    if t>4.3:sub.data.body="ON THE WAY TO ORBIT"
    if frame>=1042:
        u=clamp((frame-1042)/(1107-1042))
        orb.location=(197.3+1.7*u,-7.5,4.0+.6*u);orb.rotation_euler.y=.78
        earth.rotation_euler.z=.14*u
        cam.location=(200,-29,3.0)
        cam.rotation_euler=(Vector((200,0,1.2))-cam.location).to_track_quat("-Z","Y").to_euler()
        camdata.ortho_scale=20.8-1.3*ease(u)
        sub.data.body="ORBIT ACHIEVED"
    else:
        orb.location=(200,-7.5,4.0)
    # Scale-independent safe area for the portrait crop.
    title.location.y=camdata.ortho_scale*.365
    title.data.size=camdata.ortho_scale*.031
    sub.location.y=camdata.ortho_scale*.326
    sub.data.size=camdata.ortho_scale*.019
    bpy.context.view_layer.update()
# Save editable scene plus render the exact requested risk frames.
# Insert keyframes on principal animated objects for useful independent editing.
for f in ([] if a.no_blend else sorted(set(range(882,1108,3))|{1041,1042,1107})):
    state(f)
    for o in [rocket,outer,core,firelight,cam,trail,earth,orb]+puffs:
        o.keyframe_insert("location",frame=f);o.keyframe_insert("rotation_euler",frame=f);o.keyframe_insert("scale",frame=f)
        o.keyframe_insert("hide_render",frame=f)
    firelight.data.keyframe_insert("energy",frame=f)
    camdata.keyframe_insert("ortho_scale",frame=f)
state(882)
if not a.no_blend:bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.out,"SC06_R04.blend")))
results=[]
for frame in map(int,a.frames.split(",")):
    state(frame)
    fn=os.path.join(a.out,"SC06_%04d.png"%frame)
    S.render.filepath=os.path.abspath(fn)
    st=time.monotonic();bpy.ops.render.render(write_still=True)
    results.append({"frame":frame,"file":os.path.basename(fn),"render_seconds":round(time.monotonic()-st,2),"bytes":os.path.getsize(fn)})
with open(os.path.join(a.out,"render_receipt.json"),"w") as f:
    json.dump({"status":"PILOT_NOT_FINAL","engine":S.render.engine,"version":bpy.app.version_string,"fps":30,"scale":a.scale,"samples":a.samples,"frames":results},f,indent=2)
