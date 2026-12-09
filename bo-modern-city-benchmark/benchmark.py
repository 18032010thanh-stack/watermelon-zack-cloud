import bpy,sys,pathlib,json,time,statistics
from mathutils import Vector
mode,source,out=sys.argv[sys.argv.index("--")+1:];source=pathlib.Path(source).resolve();out=pathlib.Path(out).resolve()
cfg=json.loads(pathlib.Path(__file__).with_name("config.json").read_text());settings=cfg["settings"]
t=time.perf_counter();bpy.ops.wm.open_mainfile(filepath=str(source));load=time.perf_counter()-t
sc=bpy.context.scene
objs=[o for o in sc.objects if o.type=="MESH"];unique={o.data.as_pointer():o.data for o in objs}
tris={}
for ptr,m in unique.items():m.calc_loop_triangles();tris[ptr]=len(m.loop_triangles)
report={"mode":mode,"source_bytes":source.stat().st_size,"load_seconds":round(load,3),"object_count":len(sc.objects),"mesh_count":len(objs),"mesh_datablocks":len(unique),"instance_triangles":sum(tris[o.data.as_pointer()] for o in objs),"unique_triangles":sum(tris.values()),"blender":bpy.app.version_string,"settings":settings,"frames":[]}
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=settings["samples"]
elif hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_samples"):sc.eevee.taa_samples=settings["samples"]
sc.render.resolution_x=settings["width"];sc.render.resolution_y=settings["height"];sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
sc.world=bpy.data.worlds.new("Benchmark daylight");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.55,.65,.8,1);sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
rig=bpy.data.collections.new("BENCHMARK ONLY");sc.collection.children.link(rig)
sun=bpy.data.lights.new("Benchmark Sun","SUN");sun.energy=3;sun.angle=.12
light=bpy.data.objects.new("Benchmark Sun",sun);rig.objects.link(light);light.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("Benchmark Camera",bpy.data.cameras.new("Benchmark Camera"));rig.objects.link(cam);sc.camera=cam
cam.data.type="PERSP";cam.data.lens=settings["lens"];cam.data.clip_start=.1;cam.data.clip_end=10000
for i,c in enumerate(cfg["cameras"]):
    sc.frame_set(i+1);cam.location=Vector(c["camera"]);cam.rotation_euler=(Vector(c["target"])-cam.location).to_track_quat("-Z","Y").to_euler()
    image=mode+"_"+c["name"]+".png";sc.render.filepath=str(out/image);bpy.context.view_layer.update()
    t=time.perf_counter();bpy.ops.render.render(write_still=True);elapsed=time.perf_counter()-t
    report["frames"].append({"name":c["name"],"seconds":round(elapsed,3),"image":image,"first_frame":i==0})
    (out/(mode+"-report.json")).write_text(json.dumps(report,indent=2))
report["median_warm_seconds"]=statistics.median(f["seconds"] for f in report["frames"][1:]);report["total_render_seconds"]=sum(f["seconds"] for f in report["frames"])
(out/(mode+"-report.json")).write_text(json.dumps(report,indent=2));print("BENCHMARK_REPORT",json.dumps(report),flush=True)
