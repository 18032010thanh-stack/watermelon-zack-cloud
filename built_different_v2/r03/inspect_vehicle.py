"""Inspect a legally downloadable candidate in Blender; no automatic approval.
The public artifact contains rendered views and attribution/metrics, not original mesh files.
"""
import os,sys,json,argparse,pathlib,math,hashlib,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stickman import *
p=argparse.ArgumentParser()
p.add_argument("--input",default="asset_input")
p.add_argument("--out",default="publish")
p.add_argument("--scale",type=int,default=50)
p.add_argument("--samples",type=int,default=16)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
src=pathlib.Path(a.input);dst=pathlib.Path(a.out);dst.mkdir(parents=True,exist_ok=True)
report=json.loads((src/"receipt.json").read_text())
if report["status"]!="DOWNLOADED_REQUIRES_PROVENANCE_AND_IMPORT_QA":
    (dst/"receipt.json").write_text(json.dumps(report,indent=2))
    print(report["status"]);sys.exit(0)
f=src/report["model_path"]
assert f.resolve().is_relative_to(src.resolve())
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(f.resolve()))
imported=set(bpy.data.objects)-before
meshes=[o for o in imported if o.type=="MESH"]
assert meshes,"No meshes imported"
root=empty("Candidate normalized vehicle")
for o in imported:
    if o.parent not in imported:
        world=o.matrix_world.copy();o.parent=root;o.matrix_world=world
# No imported camera, lights or animation can affect the QA stage.
for o in imported:
    if o.type in ("LIGHT","CAMERA"):o.hide_render=True
    if o.animation_data:o.animation_data_clear()
def bbox(objects):
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    mn=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
    mx=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
    return mn,mx
mn,mx=bbox(meshes);d=mx-mn
assert max(d.x,d.y)>1e-5
if d.y>d.x:root.rotation_euler.z=pi/2
bpy.context.view_layer.update()
mn,mx=bbox(meshes);length=mx.x-mn.x
scale=report["stage_length"]/length
root.scale=(scale,)*3
mn,mx=bbox(meshes)
root.location=(-.5*(mn.x+mx.x),-.5*(mn.y+mx.y),-mn.z)
mn,mx=bbox(meshes);d=mx-mn
assert d.z>.05 and d.y>.05
report["normalized_bbox"]=[round(float(v),5) for v in d]
report["mesh_count"]=len(meshes);report["vertices"]=sum(len(o.data.vertices) for o in meshes)
report["triangles"]=0
for o in meshes:
    o.data.calc_loop_triangles();report["triangles"]+=len(o.data.loop_triangles)
report["materials"]=sorted({m.name for o in meshes for m in o.data.materials if m})
report["wheel_name_candidates"]=[]
import re
for o in meshes:
    if re.search(r"wheel|tyre|tire|rim",o.name,re.I):
        low,high=bbox([o])
        report["wheel_name_candidates"].append({"name":o.name,"center":[round(float(v),4) for v in (low+high)*.5],"size":[round(float(v),4) for v in high-low]})
report["missing_external_images"]=[]
for im in bpy.data.images:
    if im.source=="FILE" and not im.packed_file:
        try:
            if not os.path.isfile(bpy.path.abspath(im.filepath)):report["missing_external_images"].append(im.name)
        except Exception:report["missing_external_images"].append(im.name)
sky()
cube("Wet vehicle studio floor",(0,0,-.10),(32,32,.2),floor)
floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.11
area("Large soft paint highlight",(-3,-4,5),(0,0,.6),1200,(.82,.91,1),5)
area("Rear cool paint rim",(3,4,4),(0,0,.65),1050,(.62,.75,1),4)
area("Neutral narrow highlight",(0,2,5),(0,0,.6),650,(1,.92,.83),4)
S.render.resolution_x=1440;S.render.resolution_y=2560;S.render.resolution_percentage=a.scale
S.cycles.samples=a.samples;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.035
camd=bpy.data.cameras.new("Asset review lens")
cam=bpy.data.objects.new("Asset review lens",camd);S.collection.objects.link(cam);S.camera=cam
camd.type="ORTHO";camd.ortho_scale=max(8.0,d.x*2.05)
target=Vector((0,0,d.z*.55))
# Both end views are deliberately named by axis, not assumed front/rear.
views=[("axis_negative_three_quarter",(-6,-8,2.7)),("side",(0,-11,2.5)),("axis_positive_three_quarter",(6,-8,2.7)),("axis_negative_end",(-11,0,2.5))]
report["views"]=[]
for name,loc in views:
    cam.location=loc;cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    path=dst/(name+".png");S.render.filepath=str(path.resolve())
    tick=time.monotonic();bpy.ops.render.render(write_still=True)
    report["views"].append({"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"seconds":round(time.monotonic()-tick,3)})
report["status"]="IMPORT_OK_REQUIRES_PROVENANCE_ORIENTATION_WHEELS_VISUAL_QA"
report["approved"]=False
(dst/"receipt.json").write_text(json.dumps(report,indent=2)+"\n")
(dst/"CREDITS.txt").write_text(f'{report["title"]} by {report["author"]}\n{report["source"]}\n{report["license_url"]}\nRendered candidate study in Blender; normalized scale and axis; model not redistributed.\n')
