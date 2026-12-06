"""A/B: same sampled density, camera and nucleus; point instances versus fog."""
import bpy,sys,time,json,numpy as np
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]);pts=np.load(out/"points.npy")
def render(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=16;s.cycles.use_denoising=True
    s.cycles.volume_bounces=0;s.cycles.max_bounces=3
    s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
    s.view_settings.view_transform="AgX";s.world=bpy.data.worlds.new("Deep");s.world.use_nodes=True
    s.world.node_tree.nodes["Background"].inputs[0].default_value=(.008,.012,.025,1)
    bpy.ops.object.camera_add(location=(0,-11,0));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.lens=45;s.camera=cam
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.13,location=(0,0,0));o=bpy.context.object;o.name="Enlarged nucleus marker"
    m=bpy.data.materials.new("Nucleus marker");m.use_nodes=True;p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(1,.19,.04,1);p.inputs["Emission Color"].default_value=(1,.12,.025,1);p.inputs["Emission Strength"].default_value=1.5;o.data.materials.append(m)
    for loc,power,col in [((3,-4,5),550,(1,.77,.55)),((-3,2,-4),700,(.25,.5,1))]:
        bpy.ops.object.light_add(type="AREA",location=loc);l=bpy.context.object;l.data.energy=power;l.data.color=col;l.data.size=3;l.rotation_euler=(-l.location).to_track_quat("-Z","Y").to_euler()
    mesh=bpy.data.meshes.new("Sampled density");mesh.from_pydata(pts.tolist(),[],[]);mesh.update()
    obj=bpy.data.objects.new("Density samples",mesh);s.collection.objects.link(obj)
    g=bpy.data.node_groups.new("Density "+kind,"GeometryNodeTree");g.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry");g.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n=g.nodes;link=g.links.new;inp=n.new("NodeGroupInput");end=n.new("NodeGroupOutput")
    mat=bpy.data.materials.new(kind);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();output=nt.nodes.new("ShaderNodeOutputMaterial")
    setmat=n.new("GeometryNodeSetMaterial");setmat.inputs["Material"].default_value=mat
    if kind=="points":
        sh=nt.nodes.new("ShaderNodeEmission");sh.inputs["Color"].default_value=(.19,.55,1,1);sh.inputs["Strength"].default_value=1.6;nt.links.new(sh.outputs[0],output.inputs["Surface"])
        ico=n.new("GeometryNodeMeshIcoSphere");ico.inputs["Radius"].default_value=.012;ico.inputs["Subdivisions"].default_value=1
        link(ico.outputs["Mesh"],setmat.inputs["Geometry"]);inst=n.new("GeometryNodeInstanceOnPoints");link(inp.outputs["Geometry"],inst.inputs["Points"]);link(setmat.outputs["Geometry"],inst.inputs["Instance"]);link(inst.outputs["Instances"],end.inputs["Geometry"])
    else:
        sh=nt.nodes.new("ShaderNodeVolumePrincipled");sh.inputs["Color"].default_value=(.22,.52,1,1);sh.inputs["Density"].default_value=.12;sh.inputs["Density Attribute"].default_value="density";nt.links.new(sh.outputs[0],output.inputs["Volume"])
        fog=n.new("GeometryNodePointsToVolume");fog.resolution_mode="VOXEL_SIZE";fog.inputs["Voxel Size"].default_value=.08;fog.inputs["Radius"].default_value=.10;fog.inputs["Density"].default_value=.06
        link(inp.outputs["Geometry"],fog.inputs["Points"]);link(fog.outputs["Volume"],setmat.inputs["Geometry"]);link(setmat.outputs["Geometry"],end.inputs["Geometry"])
    mod=obj.modifiers.new("Density representation","NODES");mod.node_group=g
    s.render.filepath=str(out/(kind+".png"));bpy.ops.wm.save_as_mainfile(filepath=str(out/(kind+".blend")))
    begin=time.monotonic();bpy.ops.render.render(write_still=True)
    print("STILL",kind,time.monotonic()-begin,flush=True)
for kind in ("points","fog"):render(kind)
