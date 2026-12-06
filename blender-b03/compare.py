"""B03: render calibrated mass-enclosing isosurfaces, not physical shells."""
import bpy,sys,numpy as np,math,time
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[sys.argv.index("--")+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=32;s.cycles.use_denoising=True;s.cycles.transparent_max_bounces=16;s.cycles.max_bounces=6
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100;s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("Dark");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.012,.023,.045,1)
bpy.ops.object.camera_add(location=(3,-13,2));cam=bpy.context.object;cam.rotation_euler=(-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.lens=44;s.camera=cam
for loc,power,col in [((4,-5,6),800,(.75,.88,1)),((-4,3,-2),1000,(.25,.5,1))]:
    bpy.ops.object.light_add(type="AREA",location=loc);l=bpy.context.object;l.data.energy=power;l.data.color=col;l.data.size=4;l.rotation_euler=(-l.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.mesh.primitive_uv_sphere_add(radius=.13)
o=bpy.context.object;m=bpy.data.materials.new("Enlarged nucleus marker");m.use_nodes=True;p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(.9,.2,.045,1);p.inputs["Emission Color"].default_value=(.9,.1,.025,1);p.inputs["Emission Strength"].default_value=.7;o.data.materials.append(m)
for f,col,opacity in [(55,(.35,.68,1),.24),(90,(.16,.46,.95),.14),(98,(.12,.3,.65),.08)]:
    arr=np.load(out/("iso_%02d.npz"%f));mesh=bpy.data.meshes.new("iso mesh");mesh.from_pydata(arr["vertices"].tolist(),[],arr["faces"].tolist());mesh.update()
    obj=bpy.data.objects.new("Mass enclosing iso %d percent"%f,mesh);s.collection.objects.link(obj)
    for poly in mesh.polygons:poly.use_smooth=True
    mat=bpy.data.materials.new("Density contour %d"%f);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
    output=nt.nodes.new("ShaderNodeOutputMaterial");trans=nt.nodes.new("ShaderNodeBsdfTransparent");p=nt.nodes.new("ShaderNodeBsdfPrincipled");p.inputs["Base Color"].default_value=(*col,1);p.inputs["Roughness"].default_value=.34;p.inputs["Metallic"].default_value=.05
    mix=nt.nodes.new("ShaderNodeMixShader");mix.inputs[0].default_value=opacity;nt.links.new(trans.outputs[0],mix.inputs[1]);nt.links.new(p.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],output.inputs["Surface"]);mesh.materials.append(mat)
s.render.filepath=str(out/"iso.png");bpy.ops.wm.save_as_mainfile(filepath=str(out/"iso.blend"))
start=time.monotonic();bpy.ops.render.render(write_still=True);print("STILL ISO",time.monotonic()-start,flush=True)
