"""C01 macro continuous-cut proof: six geometrical cuts, two subjects, Cycles CPU."""
import bpy,sys,json,math,time
from pathlib import Path
from mathutils import Vector
import bmesh
a=sys.argv[sys.argv.index("--")+1:];ep=a[0];ledger=json.loads(Path(a[1]).read_text());out=Path(a[2]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=8;s.cycles.use_denoising=True;s.cycles.adaptive_threshold=.08;s.cycles.max_bounces=6;s.cycles.transmission_bounces=4
s.render.resolution_x=540;s.render.resolution_y=960;s.render.resolution_percentage=100;s.render.fps=30;s.frame_start=1;s.frame_end=90;s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("Studio");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.16,.13,.105,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.45
def mat(name,c,r=.35):
    m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(*c,1);p.inputs["Roughness"].default_value=r;return m,p
def cube(name,loc,dim,material=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material:o.data.materials.append(material)
    return o
def sphere(name,r=1.6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=r);o=bpy.context.object;o.name=name
    for p in o.data.polygons:p.use_smooth=True
    return o
def key(o,f,loc):
    o.location=loc;o.keyframe_insert(data_path="location",frame=f)
def show(o,f,visible):
    o.hide_render=not visible;o.keyframe_insert(data_path="hide_render",frame=f)
def volume(o):
    b=bmesh.new();b.from_mesh(o.data);v=abs(b.calc_volume(signed=True));closed=all(e.is_manifold for e in b.edges);b.free();assert closed,(o.name,"nonmanifold");return v
def bounds(o):
    return [min(v.co[i] for v in o.data.vertices) for i in range(3)],[max(v.co[i] for v in o.data.vertices) for i in range(3)]
def clip(obj,lo,hi,name):
    o=obj.copy();o.animation_data_clear();o.data=obj.data.copy();s.collection.objects.link(o);o.name=name;o.location=(0,0,0)
    center=[(x+y)/2 for x,y in zip(lo,hi)];dim=[y-x for x,y in zip(lo,hi)]
    cutter=cube("temporary clip",center,dim)
    mod=o.modifiers.new("exact retained volume","BOOLEAN");mod.operation="INTERSECT";mod.solver="EXACT";mod.object=cutter
    bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    assert len(o.data.polygons)>0,name
    # Flat cut faces, smooth curved outer skin.
    for p in o.data.polygons:
        p.use_smooth=not any(all(abs(o.data.vertices[i].co[j]-b)<1e-5 for i in p.vertices) for j in range(3) for b in (lo[j],hi[j]))
    return o
water,p=mat("Watermelon continuous rind and flesh",(.65,.045,.032),.29)
nt=water.node_tree;n=nt.nodes;l=nt.links.new;tex=n.new("ShaderNodeTexCoord");vec=n.new("ShaderNodeVectorMath");vec.operation="LENGTH";l(tex.outputs["Object"],vec.inputs[0]);ramp=n.new("ShaderNodeValToRGB");r=ramp.color_ramp;r.elements[0].position=0;r.elements[0].color=(.72,.035,.027,1);r.elements[1].position=1;r.elements[1].color=(.035,.18,.018,1)
for pos,c in [(.84,(.78,.075,.055)),(.90,(.91,.8,.49)),(.945,(.68,.77,.38)),(.965,(.12,.35,.045)),(.99,(.045,.23,.015))]:r.elements.new(pos).color=(*c,1)
div=n.new("ShaderNodeMath");div.operation="DIVIDE";div.inputs[1].default_value=1.6;l(vec.outputs["Value"],div.inputs[0]);l(div.outputs[0],ramp.inputs[0])
# Skin stripes vary along local coordinates, preserved when fragments move.
wave=n.new("ShaderNodeTexWave");wave.wave_type="BANDS";wave.bands_direction="X";wave.inputs["Scale"].default_value=3.8;wave.inputs["Distortion"].default_value=6;wave.inputs["Detail Scale"].default_value=1.8;l(tex.outputs["Object"],wave.inputs["Vector"])
stripe=n.new("ShaderNodeValToRGB");stripe.color_ramp.elements[0].position=.36;stripe.color_ramp.elements[0].color=(.025,.12,.008,1);stripe.color_ramp.elements[1].position=.62;stripe.color_ramp.elements[1].color=(.25,.48,.06,1);l(wave.outputs["Color"],stripe.inputs[0])
outer=n.new("ShaderNodeMath");outer.operation="GREATER_THAN";outer.inputs[1].default_value=.965;l(div.outputs[0],outer.inputs[0]);mix=n.new("ShaderNodeMixRGB");l(outer.outputs[0],mix.inputs[0]);l(ramp.outputs[0],mix.inputs[1]);l(stripe.outputs[0],mix.inputs[2]);l(mix.outputs[0],p.inputs["Base Color"])
noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=35;noise.inputs["Detail"].default_value=3;l(tex.outputs["Object"],noise.inputs["Vector"]);bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.18;bump.inputs["Distance"].default_value=.025;l(noise.outputs["Fac"],bump.inputs["Height"]);l(bump.outputs[0],p.inputs["Normal"]);p.inputs["Coat Weight"].default_value=.22
coffee,p=mat("Coffee amber liquid",(.20,.065,.015),.13);p.inputs["Transmission Weight"].default_value=.65;p.inputs["IOR"].default_value=1.333;p.inputs["Coat Weight"].default_value=.20
v=coffee.node_tree.nodes.new("ShaderNodeVolumeAbsorption");v.inputs["Color"].default_value=(.45,.15,.027,1);v.inputs["Density"].default_value=.45;coffee.node_tree.links.new(v.outputs[0],coffee.node_tree.nodes["Material Output"].inputs["Volume"])
steel,p=mat("Brushed stainless",(.64,.68,.72),.25);p.inputs["Metallic"].default_value=.94
handle,_=mat("Dark knife handle",(.035,.022,.016),.38)
wood,p=mat("Warm wooden board",(.38,.19,.08),.52);nt=wood.node_tree;n=nt.nodes;l=nt.links.new;tex=n.new("ShaderNodeTexCoord");mapping=n.new("ShaderNodeVectorMath");mapping.operation="MULTIPLY";mapping.inputs[1].default_value=(.4,22,2);l(tex.outputs["Object"],mapping.inputs[0]);noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=3;l(mapping.outputs[0],noise.inputs["Vector"]);r=n.new("ShaderNodeValToRGB");r.color_ramp.elements[0].color=(.13,.06,.025,1);r.color_ramp.elements[1].color=(.58,.31,.13,1);l(noise.outputs["Fac"],r.inputs[0]);l(r.outputs[0],p.inputs["Base Color"])
floor= cube("Board" if ep=="watermelon" else "Dark ceramic surface",(0,0,-.12),(200,200,.24),wood if ep=="watermelon" else mat("Ceramic",(.045,.064,.078),.26)[0])
def light(loc,power,col,size):
    bpy.ops.object.light_add(type="AREA",location=loc);o=bpy.context.object;o.data.energy=power;o.data.color=col;o.data.size=size;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat("-Z","Y").to_euler()
light((1,-4,8),1400,(1,.85,.68),5);light((-5,3,5),1750,(.63,.79,1),4);light((5,4,6),1000,(1,.94,.84),3)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.lens=47;cam.data.clip_start=.001
direction=Vector((5,-8,4.8)).normalized()
def camera(f,center,extent):
    cam.location=Vector(center)+direction*(max(extent)*2.65);cam.rotation_euler=(Vector(center)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert(data_path="location",frame=f);cam.keyframe_insert(data_path="rotation_euler",frame=f)
def blade_for(e,center,extent,plane,begin,split,end):
    axis=e["axis"];normal=Vector([int(i==axis) for i in range(3)]);sweep=Vector((0,0,1)) if axis!=2 else Vector((0,1,0));long=normal.cross(sweep).normalized()
    size=max(extent);loc=Vector(center);loc[axis]=plane
    # blade local X spans long axis, local Y is sweep, local Z normal.
    from mathutils import Matrix
    rot=Matrix((long,sweep,normal)).transposed().to_quaternion()
    mesh=bpy.data.meshes.new("Blade");L=size*1.9;H=size*.48;T=max(.008,size*.012)
    poly=[(-L*.55,0),(-L*.55,H),(L*.45,H*.78),(L*.58,0)]
    verts=[(x,y,z) for z in (-T/2,T/2) for x,y in poly];faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new("Blade cut "+str(e["n"]),mesh);s.collection.objects.link(o);o.rotation_mode="QUATERNION";o.rotation_quaternion=rot;o.data.materials.append(steel)
    # local direction of blade sweep remains in plane.
    if axis==2:base=loc-sweep*size*.57
    else:base=loc+sweep*size*.65
    dest=loc-sweep*size*.56 if axis!=2 else loc+sweep*size*.65
    show(o,1,False);show(o,begin,True);key(o,begin,base);key(o,split,dest);key(o,split+2,dest);key(o,end,base+sweep*size*.8);show(o,end,False)
    return o
# Watermelon geometry uses exact intersections in source sphere space.
# Coffee hemisphere mesh uses a cap and rounded morph; it is not a fluid solver.
def halfdrop(name,r,axis,side):
    N=64;K=32;verts=[];targets=[];faces=[];axisvec=Vector([int(i==axis)*side for i in range(3)]);u=axisvec.cross(Vector((0,0,1)) if axis!=2 else Vector((0,1,0))).normalized();v=axisvec.cross(u)
    rr=r*2**(-1/3)
    rings=[]
    for j in range(K+1):
        t=j/K
        if t<=.5:ang=t*math.pi;z=r*math.cos(ang);rad=r*math.sin(ang)
        else:z=0;rad=r*(2-2*t)
        ring=[]
        for k in range(1 if j in (0,K) else N):
            th=2*math.pi*k/N;w=u*math.cos(th)+v*math.sin(th)
            ring.append(len(verts));verts.append(tuple(axisvec*z+w*rad))
            targets.append(tuple(axisvec*(rr*math.cos(math.pi*t))+w*(rr*math.sin(math.pi*t))))
        rings.append(ring)
    for j in range(K):
        a,b=rings[j],rings[j+1]
        for k in range(N):
            q=(k+1)%N
            if j==0:faces.append((a[0],b[k],b[q]))
            elif j==K-1:faces.append((a[k],b[0],a[q]))
            else:faces.append((a[k],b[k],b[q],a[q]))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(name,mesh);s.collection.objects.link(o);o.data.materials.append(coffee)
    for p in mesh.polygons:p.use_smooth=True
    o.shape_key_add(name="cut hemisphere");m=o.shape_key_add(name="surface tension schematic")
    for i,co in enumerate(targets):m.data[i].co=co
    return o,m
report=[];root=sphere("Whole watermelon" if ep=="watermelon" else "Whole coffee droplet");root.data.materials.append(water if ep=="watermelon" else coffee)
lo=[-1.6]*3;hi=[1.6]*3;offset=Vector((0,0,1.6));key(root,1,offset);show(root,1,True);parent=root;prev_center=Vector((0,0,1.6));radius=1.6
camera(1,prev_center,[3.2]*3)
for e in ledger["events"]:
    n=e["n"];axis=e["axis"];side=1 if e["keepSide"] else -1
    begin=e["startFrame"]+1;split=e["splitFrame"]+1;end=e["endFrame"]+1
    if ep=="watermelon":
        middle=(lo[axis]+hi[axis])/2;al=lo.copy();ah=hi.copy();bl=lo.copy();bh=hi.copy()
        if side>0:al[axis]=middle;bh[axis]=middle
        else:ah[axis]=middle;bl[axis]=middle
        # Clip the original source sphere by nested boxes; all retained/discarded meshes share exact same source coordinates.
        kept=clip(root,al,ah,"Kept %02d"%n);discard=clip(root,bl,bh,"Discarded %02d"%n)
        vp=volume(parent);vk=volume(kept);vd=volume(discard);assert abs(vk+vd-vp)/vp<.006,(n,vp,vk,vd)
        plo,phi=bounds(parent);kl,kh=bounds(kept)
        extent=[h-l for l,h in zip(plo,phi)];center=Vector([(l+h)/2 for l,h in zip(plo,phi)])+offset;plane=middle+offset[axis]
        nextoff=offset.copy();nextoff.z=-kl[2];newcenter=Vector([(l+h)/2 for l,h in zip(kl,kh)])+nextoff
        newextent=[h-l for l,h in zip(kl,kh)]
        dlo,dhi=bounds(discard);dmove=Vector([(-side if j==axis else 0)*max(extent)*1.4 for j in range(3)])
        if axis==2:dmove=Vector((max(extent)*1.5,0,0))
        dmove.z=max(dmove.z,-dlo[2]-offset.z)
        for ob in (kept,discard):
            show(ob,1,False);show(ob,split,True);key(ob,split,offset)
        key(kept,end,nextoff);key(discard,end,offset+dmove)
        lo,hi=al,ah;offset=nextoff;record={"parent_mesh_volume":vp,"kept_mesh_volume":vk,"discarded_mesh_volume":vd}
    else:
        extent=[2*radius]*3;center=prev_center.copy();plane=center[axis];kept,kshape=halfdrop("Kept liquid %02d"%n,radius,axis,side);discard,dshape=halfdrop("Discard liquid %02d"%n,radius,axis,-side)
        nr=radius*2**(-1/3);newcenter=center.copy();newcenter.z=nr;newextent=[2*nr]*3
        dmove=Vector([(-side if j==axis else 0)*radius*2.4 for j in range(3)])
        if axis==2:dmove=Vector((radius*2.4,0,0))
        dmove.z=nr-center.z
        for ob,shape,target in [(kept,kshape,newcenter),(discard,dshape,center+dmove)]:
            show(ob,1,False);show(ob,split,True);key(ob,split,center);key(ob,end,target);shape.value=0;shape.keyframe_insert(data_path="value",frame=split);shape.value=1;shape.keyframe_insert(data_path="value",frame=end)
        record={"analytic_parent_volume":4*math.pi*radius**3/3,"analytic_rounded_child_volume":4*math.pi*nr**3/3,"representation":"hemisphere-to-sphere display morph, not fluid simulation"}
        radius=nr
    show(parent,split,False);show(discard,end,False)
    blade_for(e,center,extent,plane,begin,split,end)
    camera(begin,center,extent);camera(split,center,extent);camera(end,newcenter,newextent)
    prev_center=newcenter;parent=kept;report.append({"cut":n,"axis":axis,"keep_side":side,"split_frame":split,"end_frame":end,**record})
camera(90,prev_center,newextent)
(out/"geometry-report.json").write_text(json.dumps(report,indent=2))
# Save before full rendering and emit three stills for immediate visual review.
s.render.filepath=str(out/"frames"/"f_");bpy.ops.wm.save_as_mainfile(filepath=str(out/"c01.blend"))
s.render.resolution_x=1080;s.render.resolution_y=1920;s.cycles.samples=24
for f in (3,ledger["events"][0]["splitFrame"]+2,86):
    s.frame_set(f);s.render.filepath=str(out/("still_%03d.png"%f));t=time.monotonic();bpy.ops.render.render(write_still=True);print("STILL",ep,f,time.monotonic()-t,flush=True)
