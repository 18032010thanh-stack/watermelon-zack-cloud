"""Shared native Blender geometry, materials, atmosphere and camera primitives. Extracted from SC06; requires independent shot-level validation."""
import bpy, math, random, os, sys, argparse, json, time
from mathutils import Vector
from math import sin, cos, pi
class Config:
    scale=50
    samples=16
a=Config()
random.seed(913)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine="CYCLES"
S.cycles.device="CPU"
S.cycles.samples=a.samples
S.cycles.use_denoising=True
S.cycles.max_bounces=6
S.cycles.volume_bounces=1
S.render.resolution_x=1440
S.render.resolution_y=2560
S.render.resolution_percentage=a.scale
S.render.fps=30
S.frame_start=0
S.frame_end=1799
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
white=mat("Warm porcelain / stickmen",(.85,.86,.89),.05,.33)
shell=mat("Rocket painted alloy",(.78,.80,.84),.37,.23)
black=mat("Charcoal rubber",(.025,.032,.043),.2,.42)
steel=mat("Weathered structural steel",(.16,.19,.23),.75,.33)
floor=mat("Glossy black wet apron",(.026,.031,.047),.45,.15)
dark=mat("Distant charcoal architecture",(.023,.028,.046),.15,.7)
amber=mat("Safety amber",(.9,.43,.035),.2,.4)
red=mat("Signal red",(.6,.018,.025),.1,.4)
lit=mat("Warm lit windows",(.75,.48,.19),0,.55,1.5)
coldlit=mat("Cold windows",(.21,.36,.62),0,.6,.45)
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
    w.node_tree.nodes.get("Background").inputs[1].default_value=.25
    m=bpy.data.materials.new("Skyline navy violet sky");m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    tc=t.nodes.new("ShaderNodeTexCoord");sep=t.nodes.new("ShaderNodeSeparateXYZ");t.links.new(tc.outputs["Generated"],sep.inputs[0])
    ramp=t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=0
    ramp.color_ramp.elements[0].color=(.13,.075,.13,1)
    ramp.color_ramp.elements[1].position=.65
    ramp.color_ramp.elements[1].color=(.004,.008,.023,1)
    ramp.color_ramp.elements.new(.22).color=(.035,.045,.093,1)
    t.links.new(sep.outputs["Z"],ramp.inputs[0])
    e=t.nodes.new("ShaderNodeEmission");e.inputs[1].default_value=.75;t.links.new(ramp.outputs[0],e.inputs[0])
    out=t.nodes.new("ShaderNodeOutputMaterial");t.links.new(e.outputs[0],out.inputs[0])
    cube("Huge gradient backdrop",(0,60,30),(130,.08,70),m)
    moon=mat("Moon soft emission",(.72,.77,.86),0,.85,1.7)
    n=moon.node_tree.nodes;l=moon.node_tree.links
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=9
    ramp=n.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=(.24,.28,.34,1);ramp.color_ramp.elements[1].color=(.78,.80,.75,1)
    l.new(noise.outputs["Fac"],ramp.inputs[0]);l.new(ramp.outputs[0],n.get("Principled BSDF").inputs["Emission Color"])
    sphere("Textured moon",(-6.8,35,16),.79,moon)
def city():
    # Real building silhouettes with aggregated geometry for tiny windows.
    vs=[];fs=[];mi=[]
    def window(x,y,z,w,h,idx):
        k=len(vs);vs.extend([(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)])
        fs.append((k,k+1,k+2,k+3));mi.append(idx)
    for layer in range(3):
        y=13+layer*7
        for i in range(52):
            x=(i-25.5)*.75+random.uniform(-.25,.25)
            w=random.uniform(.48,.94);h=random.uniform(1.4,4.9)+layer*.3
            cube("Skyline L%d.%02d"%(layer,i),(x,y,h/2),(w,1.4,h),dark)
            for j in range(int(h/.25)):
                for k in range(2):
                    if random.random()<.44:window(x+(k-.5)*w*.43,y-.705,.17+j*.25,w*.12,.075,0 if random.random()<.36 else 1)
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
    head=sphere(name+" head",(0,0,1.59),.15,white)
    head.parent=root
    parts=[(hip,neck,.043),(hip,(-.13,0,.4),.035),((-.13,0,.4),(-.17,-.065,.07),.033),(hip,(.16,.03,.41),.035),((.16,.03,.41),(.2,-.01,.07),.033)]
    if pose=="watch":
        parts += [(shoulder,(-.25,0,1.03),.031),((-.25,0,1.03),(-.32,-.05,.85),.029),(shoulder,(.28,0,1.13),.031),((.28,0,1.13),(.48,-.03,1.33),.029)]
    else:
        parts += [(shoulder,(-.25,0,1.09),.031),((-.25,0,1.09),(-.42,-.08,1.24),.029),(shoulder,(.26,0,1.05),.031),((.26,0,1.05),(.33,-.05,.87),.029)]
    for i,(aa,bb,r) in enumerate(parts):
        o=rod(name+" limb %02d"%i,aa,bb,r,white);o.parent=root
        if i>0:
            o=sphere(name+" joint",bb,r*1.12,white,segments=12);o.parent=root
    for x in (-.17,.2):
        o=cube(name+" foot",(x,-.075,.045),(.11,.19,.07),white,.035);o.parent=root
    return root
