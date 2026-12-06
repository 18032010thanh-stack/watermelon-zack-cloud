"""Import the untouched export into Blender. No layout, geometry, or material edits."""
import bpy,sys,json,pathlib,time,collections
from mathutils import Vector
src,out=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
src=src.resolve();out=out.resolve()
start=time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
props=bpy.ops.import_scene.gltf.get_rna_type().properties.keys()
opts={"filepath":str(src)}
if "merge_vertices" in props: opts["merge_vertices"]=False
if "import_pack_images" in props: opts["import_pack_images"]=True
if "import_scene_as_collection" in props: opts["import_scene_as_collection"]=True
print("IMPORT_BEGIN",flush=True)
result=bpy.ops.import_scene.gltf(**opts)
if "FINISHED" not in result: raise RuntimeError(str(result))
sc=bpy.context.scene
mesh_objs=[o for o in sc.objects if o.type=="MESH"]
if not mesh_objs: raise RuntimeError("No meshes imported")
bpy.context.view_layer.update()
unique={o.data.as_pointer():o.data for o in mesh_objs}
tris={}
for ptr,data in unique.items():
    data.calc_loop_triangles()
    tris[ptr]=len(data.loop_triangles)
images=[i for i in bpy.data.images if i.users and i.source not in ("VIEWER","GENERATED")]
missing=[i.name for i in images if not i.has_data and not i.packed_file]
bpy.ops.file.pack_all()
unpacked=[i.name for i in images if not i.packed_file and not i.packed_files]
lo=[float("inf")]*3;hi=[-float("inf")]*3
for o in mesh_objs:
    for pt in o.bound_box:
        v=o.matrix_world@Vector(pt)
        for k in range(3):
            lo[k]=min(lo[k],v[k]);hi[k]=max(hi[k],v[k])
report={"status":"IMPORTED_PENDING_VISUAL_QA","source_mesh_nodes":14022,"objects":len(sc.objects),"mesh_objects":len(mesh_objs),"mesh_datablocks":len(unique),"materials":len(bpy.data.materials),"image_datablocks":len(images),"packed_images":len(images)-len(unpacked),"missing_images":missing,"unpacked_images":unpacked,"unique_triangles":sum(tris.values()),"instance_triangles":sum(tris[o.data.as_pointer()] for o in mesh_objs),"world_bounds_min":lo,"world_bounds_max":hi,"object_types":dict(collections.Counter(o.type for o in sc.objects)),"import_seconds":round(time.monotonic()-start,2),"blender_version":bpy.app.version_string,"intentional_source_object_deletions":0,"source_transform_changes":0,"source_material_edits":0}
# Save before adding QA cameras/lights. Keep partial evidence even if counts differ.
sc.render.engine="BLENDER_EEVEE"
sc.render.fps=24
sc.unit_settings.system="METRIC"
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Modern_City_Original.blend"),compress=True)
report["blend_bytes"]=(out/"Modern_City_Original.blend").stat().st_size
report["mesh_object_count_match"]=(len(mesh_objs)==14022)
if len(mesh_objs)!=14022 or missing or unpacked: report["status"]="HOLD_IMPORT_COUNT_OR_TEXTURE_CHECK"
(out/"import-report.json").write_text(json.dumps(report,indent=2))
print("IMPORT_REPORT",json.dumps(report),flush=True)
