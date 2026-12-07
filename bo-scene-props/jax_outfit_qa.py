"""Actual author assets, separate preview renders, one warm Blender process."""
import sys,pathlib,json,time,math
import bpy
from mathutils import Vector
def run(engine,out):
    engine=pathlib.Path(engine).resolve();out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    sys.path[:0]=[str(engine/"blender"),str(engine/"bounce/render"),str(engine/"bounce/core"),str(pathlib.Path(__file__).parent)]
    import rbx_import,small_props,proplib
    from jax_outfit import import_jax,set_shirt,DONORS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    small_props.register()
    sc=bpy.context.scene
    try:sc.render.engine="BLENDER_EEVEE_NEXT"
    except TypeError:sc.render.engine="BLENDER_EEVEE"
    if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    w=bpy.data.worlds.new("Wardrobe");w.use_nodes=True;sc.world=w
    w.node_tree.nodes.get("Background").inputs[0].default_value=(.25,.3,.4,1)
    w.node_tree.nodes.get("Background").inputs[1].default_value=.65
    for pos,energy,size in [((3,6,7),700,5),((-5,2,5),350,4),((0,-4,6),400,4)]:
        d=bpy.data.lights.new("wardrobe light","AREA");d.energy=energy;d.size=size
        o=bpy.data.objects.new("wardrobe light",d);sc.collection.objects.link(o);o.location=pos
        o.rotation_euler=(Vector((0,0,3))-o.location).to_track_quat("-Z","Y").to_euler()
    cam=bpy.data.objects.new("Wardrobe Camera",bpy.data.cameras.new("Wardrobe Camera"));sc.collection.objects.link(cam);sc.camera=cam
    cam.data.type="ORTHO"
    def render(name,focus=(0,0,2.8),offset=(3,14,2),scale=7.2):
        focus=Vector(focus);cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=scale
        sc.render.filepath=str(out/(name+".png"));t=time.perf_counter();bpy.context.view_layer.update();bpy.ops.render.render(write_still=True);return round(time.perf_counter()-t,3)
    root=engine/"assets/avatars_classic"
    rig=import_jax(root);rows=[]
    for i,donor in enumerate(DONORS,1):
        set_shirt(rig,root,donor)
        name=f"{i:02d}_JAX_top_{donor}_red_pants"
        rows.append(dict(file=name+".png",shirt=donor,pants="red",hair="jax unchanged",render_seconds=render(name)))
    set_shirt(rig,root,"jax")
    head=rig["parts"]["Head"]
    # Existing Red option 04 explicitly selected; single option 06 only provisional.
    for kind,z,scale,index in [("bo_four_lamp_hat",.5062100172,1,4),("bo_headlamp",.5562100172,1.15,6)]:
        prop=proplib.build(kind,parent=head);prop.location=(0,0,z);prop.scale=(scale,scale,1)
        bpy.context.view_layer.update()
        name=f"JAX_{kind}_option_{index:02d}"
        rows.append(dict(file=name+".png",prop=kind,source_option=index,head_local_z=z,xy_scale=scale,status="candidate on JAX; visual fit pending",render_seconds=render(name,head.matrix_world.translation,(6,12,3),3.8)))
        for o in list(prop.children_recursive):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(prop,do_unlink=True)
    for o in list(rig["collection"].objects):bpy.data.objects.remove(o,do_unlink=True)
    red=rbx_import.import_avatar(str(root/"red"),"Red")
    small_props.remove_bo_beanie(red,"Red")
    name="Red_support_original_clothes"
    rows.append(dict(file=name+".png",avatar="red",clothes="original",beanie="removed",hair="original",render_seconds=render(name)))
    (out/"JAX_WARDROBE.json").write_text(json.dumps({"source":"pinned author's avatars_classic","main":"jax","pants":"red","uv_match":True,"samples":rows},indent=2))
    print("JAX WARDROBE:",json.dumps(rows))
if __name__=="__main__":
    run(*sys.argv[sys.argv.index("--")+1:])
