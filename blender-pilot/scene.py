"""B01: independent Cycles scene-local pilot. Render only on CI."""
import bpy,sys,json,math,random,time
from pathlib import Path
from mathutils import Vector,Quaternion
args=sys.argv[sys.argv.index("--")+1:]
data=Path(args[0]); out=Path(args[1]); mode=args[2]
d=json.loads(data.read_text()); ep=d["episode"]; out.mkdir(parents=True,exist_ok=True)
rng=random.Random(942)
ranges=[(1,105),(106,186),(187,255)]
def material(name,color,rough=.3):
    m=bpy.data.materials.new(name); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    return m
def sphere(name,loc,r,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,radius=r,location=loc)
    o=bpy.context.object;o.name=name;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def light(name,loc,target,energy,color,size):
    bpy.ops.object.light_add(type="AREA",location=loc)
    o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.color=color;o.data.shape="DISK";o.data.size=size
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
def camera_key(cam,frame,loc,target):
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert(data_path="location",frame=frame);cam.keyframe_insert(data_path="rotation_euler",frame=frame)
def base(stage):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=8;s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.08
    s.cycles.max_bounces=5;s.cycles.volume_bounces=1
    s.render.resolution_x=540;s.render.resolution_y=960;s.render.resolution_percentage=100;s.render.fps=30
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB";s.view_settings.view_transform="AgX"
    s.world=bpy.data.worlds.new("Deep environment");s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.028,.045,.085,1) if ep=="watermelon" else (.042,.026,.018,1);bg.inputs[1].default_value=.45
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.lens=45;cam.data.clip_start=.03;cam.data.clip_end=200;s.camera=cam
    light("Large soft key",(5,-5,9),(0,0,0),1150,(1,.88,.73),5)
    light("Cool edge",(-6,2,4),(0,0,0),1450,(.38,.63,1),4)
    light("Warm rear",(2,5,-4),(0,0,0),1100,(1,.4,.17) if ep=="coffee" else (.22,.6,1),3)
    s.frame_start,s.frame_end=ranges[stage];return s,cam
def molecule(s,cam):
    colors={"C":(.045,.075,.105),"O":(.67,.025,.018),"H":(.82,.86,.92)}
    mats={e:material(e,c,.28 if e!="H" else .35) for e,c in colors.items()}
    a=d["atoms"]; focus=max((v for v in a if v["element"]==d["focus"]),key=lambda v:v["xyz_angstrom"][2]);origin=Vector(focus["xyz_angstrom"])
    points=[Vector(v["xyz_angstrom"])-origin for v in a];radii=[v["vdw_angstrom"]*.85 for v in a]
    meshes={}
    for e in mats:
        obj=sphere("prototype_"+e,(0,0,0),1,mats[e]);meshes[e]=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
        meshes[e].use_fake_user=True
    occupied=[]
    def insert(loc,rot,label):
        positions=[loc+rot@p for p in points]
        if any((p-q).length<.94*(r+rr) for p,r in zip(positions,radii) for q,rr in occupied):return False
        for i,(pos,r,v) in enumerate(zip(positions,radii,a)):
            obj=bpy.data.objects.new(label+"_"+str(v["id"]),meshes[v["element"]]);s.collection.objects.link(obj);obj.location=pos;obj.scale=(r,)*3
        occupied.extend(zip(positions,radii));return True
    insert(Vector((0,0,0)),Quaternion((1,0,0,0)),"focal")
    target_count=20 if ep=="watermelon" else 70
    groups=1
    for j in range(2400):
        if groups>=target_count:break
        pos=Vector((rng.uniform(-12,12),rng.uniform(-15,15),rng.uniform(-15,2)))
        axis=Vector((rng.random()-.5,rng.random()-.5,rng.random()-.5)).normalized()
        if insert(pos,Quaternion(axis,rng.uniform(0,math.tau)),"neighbor"+str(groups)):groups+=1
    assert groups>=5
    print("PACKING",groups,"whole molecules, illustrative non-MD")
    # Follow the same focal atom without hiding or removing atoms.
    camera_key(cam,1,(6,-8,28),(0,0,-1.3))
    camera_key(cam,55,(3,-4,14),(0,0,0))
    camera_key(cam,105,(0,0,4.1),(0,0,0))
    cam.data.dof.use_dof=True;cam.data.dof.focus_distance=14;cam.data.dof.aperture_fstop=7
    for f,dist in [(1,29),(55,15),(105,4.1)]:
        cam.data.dof.focus_distance=dist;cam.data.dof.keyframe_insert(data_path="focus_distance",frame=f)
    return {"groups":groups,"focal_atom_id":focus["id"],"representation":"space filling, whole molecules"}
def atom(s,cam):
    nucleus_mat=material("Nuclear anchor",(.95,.24,.075),.28)
    sphere("nucleus marker enlarged for legibility",(0,0,0),.09,nucleus_mat)
    m=bpy.data.materials.new("Schematic radial density");m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear();nodes=nt.nodes;links=nt.links
    o=nodes.new("ShaderNodeOutputMaterial");v=nodes.new("ShaderNodeVolumePrincipled")
    t=nodes.new("ShaderNodeTexCoord");dist=nodes.new("ShaderNodeVectorMath");dist.operation="DISTANCE";dist.inputs[1].default_value=(.5,.5,.5)
    links.new(t.outputs["Generated"],dist.inputs[0])
    # Smooth radial envelope; no hard shell, no fake orbit, no claim of computed density.
    ramp=nodes.new("ShaderNodeValToRGB");ramp.color_ramp.interpolation="EASE"
    r=ramp.color_ramp;r.elements.remove(r.elements[1]);r.elements[0].position=0;r.elements[0].color=(1,1,1,1)
    for p,c in [(.12,.65),(.28,.19),(.43,.015),(.50,0)]:r.elements.new(p).color=(c,c,c,1)
    links.new(dist.outputs["Value"],ramp.inputs[0])
    dens=nodes.new("ShaderNodeMath");dens.operation="MULTIPLY";dens.inputs[1].default_value=1.7
    links.new(ramp.outputs["Color"],dens.inputs[0]);links.new(dens.outputs[0],v.inputs["Density"])
    em=nodes.new("ShaderNodeMath");em.operation="MULTIPLY";em.inputs[1].default_value=.16
    links.new(ramp.outputs["Color"],em.inputs[0]);links.new(em.outputs[0],v.inputs["Emission Strength"])
    v.inputs["Color"].default_value=(.30,.55,.94,1);v.inputs["Emission Color"].default_value=(.14,.38,.9,1)
    links.new(v.outputs["Volume"],o.inputs["Volume"])
    sphere("Volume boundary; no surface shader",(0,0,0),4.1,m)
    camera_key(cam,106,(0,0,13),(0,0,0));camera_key(cam,152,(.8,-.45,10),(0,0,0));camera_key(cam,186,(0,0,1.05),(0,0,0))
    return {"representation":"schematic radial electron density, not orbital calculation"}
def nucleus(s,cam):
    mats=[material("Proton",(.91,.19,.055),.32),material("Neutron",(.27,.52,.88),.34)]
    total=d["protons"]+d["neutrons"];pts=[]
    for x in range(-2,3):
        for y in range(-2,3):
            for z in range(-2,3):
                if (x+y+z)%2==0:pts.append(Vector((x,y,z))*.88)
    pts.sort(key=lambda v:(v.length,v.z,v.y,v.x));pts=pts[:total]
    center=sum(pts,Vector())/total
    types=[0]*d["protons"]+[1]*d["neutrons"];rng.shuffle(types)
    for i,(p,t) in enumerate(zip(pts,types)):sphere(("p" if t==0 else "n")+str(i),p-center,.67,mats[t])
    assert types.count(0)==d["protons"] and types.count(1)==d["neutrons"]
    camera_key(cam,187,(0,0,12),(0,0,0));camera_key(cam,225,(2,-2,10),(0,0,0));camera_key(cam,255,(3,-3,9),(0,0,0))
    return {"protons":d["protons"],"neutrons":d["neutrons"],"representation":"schematic nucleon positions, not to scale"}
reports=[]
for stage,build in enumerate([molecule,atom,nucleus]):
    s,cam=base(stage);meta=build(s,cam);first,last=ranges[stage]
    s.frame_set(first);s.render.filepath=str(out/"frames"/"f_")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/("stage_%d.blend"%stage)))
    # High-resolution still, then motion. Smoke mode is explicitly independent.
    s.render.resolution_x=1080;s.render.resolution_y=1920;s.cycles.samples=24;s.cycles.adaptive_threshold=.045
    f=(first+last)//2;s.frame_set(f);s.render.filepath=str(out/("still_%d_%03d.png"%(stage,f)))
    begin=time.monotonic();bpy.ops.render.render(write_still=True);elapsed=time.monotonic()-begin
    reports.append({"stage":stage,"frames":[first,last],"still_frame":f,"still_seconds":elapsed,**meta})
    (out/"report.json").write_text(json.dumps(reports,indent=2))
    if mode=="motion":
        s.render.resolution_x=540;s.render.resolution_y=960;s.cycles.samples=8;s.cycles.adaptive_threshold=.08
        s.render.filepath=str(out/"frames"/"f_");(out/"frames").mkdir(exist_ok=True)
        bpy.ops.render.render(animation=True)
print("PILOT COMPLETE",ep,mode)
