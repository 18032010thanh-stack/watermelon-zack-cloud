"""Second-stage diagnostic of Model S/Model 3/Cybertruck.
Only inspect exact source hashes that have already passed the first import.
Produce mesh/part data, materials, and two correction candidate renders.
Do not approve, redistribute raw geometry or change final source.
"""
import os,sys,json,argparse,pathlib,math,hashlib,time,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stickman import *
from mathutils import Matrix
p=argparse.ArgumentParser()
p.add_argument("--input",default="asset_input")
p.add_argument("--out",default="publish")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
src=pathlib.Path(a.input);dst=pathlib.Path(a.out);dst.mkdir(parents=True,exist_ok=True)
r=json.loads((src/"receipt.json").read_text())
expected={
 "model_s":"ae7a998f9ed9779ad013066a876b7b9570c65740815f7bd734d53cb5e5fba113",
 "model_3":"6b4db635cdcd2d87551f3f56da7246d7d66f96455f430c37e131a32761f9c0fa",
 "cybertruck":"e67c4f4e4abf65433e7aebe92e9bbca1ecd3d5144440ab40896b6e2513d757f1"}
assert r["status"]=="DOWNLOADED_REQUIRES_PROVENANCE_AND_IMPORT_QA"
assert r["download_sha256"]==expected[r["key"]]
f=src/r["model_path"]
assert f.resolve().is_relative_to(src.resolve())
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(f.resolve()))
imported=set(bpy.data.objects)-before;meshes=[o for o in imported if o.type=="MESH"]
assert meshes
root=empty("Diagnostic candidate")
for o in imported:
    if o.parent not in imported:
        world=o.matrix_world.copy();o.parent=root;o.matrix_world=world
    if o.type in ("LIGHT","CAMERA"):o.hide_render=True
    if o.animation_data:o.animation_data_clear()
def bbox(objects):
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    return Vector([min(v[i] for v in pts) for i in range(3)]),Vector([max(v[i] for v in pts) for i in range(3)])
mn,mx=bbox(meshes);d=mx-mn
if d.y>d.x:root.rotation_euler.z=pi/2
mn,mx=bbox(meshes);s=r["stage_length"]/(mx.x-mn.x);root.scale=(s,)*3
mn,mx=bbox(meshes);root.location=(-.5*(mn.x+mx.x),-.5*(mn.y+mx.y),-mn.z)
bpy.context.view_layer.update()
mn,mx=bbox(meshes)
# All three reviewed boards show the front in the negative-X view.
def bounds_record(o):
    lo,hi=bbox([o]);o.data.calc_loop_triangles()
    return {"name":o.name,"parent":o.parent.name if o.parent else None,
       "materials":[m.name if m else None for m in o.data.materials],
       "vertices":len(o.data.vertices),"triangles":len(o.data.loop_triangles),
       "min":[round(float(x),6) for x in lo],"max":[round(float(x),6) for x in hi],
       "center":[round(float(x),6) for x in (lo+hi)/2],
       "size":[round(float(x),6) for x in hi-lo]}
report={k:r[k] for k in ("key","kind","uid","source","author","license_url","download_sha256","stage_length")}
report.update(status="DIAGNOSTIC_ONLY",original_bbox=list(mx-mn),mesh_audit=[bounds_record(o) for o in sorted(meshes,key=lambda o:o.name)],material_audit=[])
for m in sorted({m for o in meshes for m in o.data.materials if m},key=lambda m:m.name):
    record={"name":m.name,"use_nodes":m.use_nodes,"images":[]}
    if m.use_nodes:
        for node in m.node_tree.nodes:
            if node.type=="TEX_IMAGE" and node.image:record["images"].append(node.image.name)
            if node.type=="BSDF_PRINCIPLED":
                record["base_color"]=list(node.inputs["Base Color"].default_value)
                record["metallic"]=float(node.inputs["Metallic"].default_value)
                record["roughness"]=float(node.inputs["Roughness"].default_value)
                record["base_color_linked"]=node.inputs["Base Color"].is_linked
    report["material_audit"].append(record)
# Detect whole-object wheel candidates from position/size rather than naming.
# This is evidence only: no automatic wheel rig accepted from these suggestions.
L=r["stage_length"]
tire_records=[x for x in report["mesh_audit"] if any(m and re.search(r"(^|[_ .])(tire|tyre|goma_roda|wheels?)([_ .]|$)",m,re.I) for m in x["materials"])]
report["tire_material_meshes"]=tire_records
report["wheel_zone_meshes"]=[x for x in report["mesh_audit"] if
    abs(x["center"][0])>.12*L and abs(x["center"][1])>.08*L and
    .003<x["size"][0]<.28*L and .003<x["size"][1]<.23*L and .003<x["size"][2]<.30*L]
report["corrections"]=[]
# Cybertruck visibly floats because original bounds include detached geometry.
# Align the render candidate using its actual tire geometry if that evidence is
# internally plausible. Hide only meshes lying entirely well below that plane.
if r["key"]=="cybertruck" and tire_records:
    ground=min(x["min"][2] for x in tire_records)
    height=max(x["max"][2] for x in tire_records)-ground
    if ground>.15 and .25<height<1.4:
        excluded=[]
        for x in report["mesh_audit"]:
            if x["max"][2]<ground-.05:
                o=bpy.data.objects.get(x["name"]);o.hide_render=True
                excluded.append(x["name"])
        root.location.z-=ground
        report["corrections"].append({"type":"candidate_ground_from_tire_material","ground_offset":ground,"excluded_below_plane":excluded,"review_required":True})
# Model S has almost white materials after import. Use semantic material names
# from actual receipt; preserve all linked textures on other assets.
if r["key"]=="model_s":
    replacements={
        "carrosseria":((.40,.012,.025,1),.45,.22),
        "vidre":((.025,.04,.065,1),.30,.15),
        "contornvidre":((.012,.016,.023,1),.08,.42),
        "goma_roda":((.012,.013,.016,1),0,.76),
        "croma_roda":((.34,.40,.48,1),.72,.28),
        "mirall":((.44,.48,.54,1),.82,.12),
        "maneta":((.18,.21,.25,1),.60,.27)}
    for name,(color,metal,rough) in replacements.items():
        m=bpy.data.materials.get(name)
        if not m:continue
        m.use_nodes=True;n=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if n is None:continue
        for k in ("Base Color","Metallic","Roughness"):
            for l in list(n.inputs[k].links):m.node_tree.links.remove(l)
        n.inputs["Base Color"].default_value=color;n.inputs["Metallic"].default_value=metal;n.inputs["Roughness"].default_value=rough
        report["corrections"].append({"type":"candidate_material_override","name":name,"base_color":color,"metallic":metal,"roughness":rough})
# A continuous background without a visible backdrop edge.
S.world=bpy.data.worlds.new("Neutral vehicle audit world");S.world.use_nodes=True
S.world.node_tree.nodes.get("Background").inputs[0].default_value=(.025,.032,.055,1)
S.world.node_tree.nodes.get("Background").inputs[1].default_value=.4
cube("Wide dark studio floor",(0,0,-.10),(160,160,.2),floor)
floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.16
area("Paint softbox",(-4,-5,5),(0,0,.5),900,(.84,.91,1),6)
area("Rim",(3,4,4),(0,0,.65),700,(.62,.77,1),4)
area("Warm accent",(4,-2,3),(0,0,.6),360,(1,.75,.5),3)
for o in S.objects:
    if o.type=="LIGHT" and o.data.type=="AREA":
        if hasattr(o,"visible_glossy"):o.visible_glossy=False
S.render.resolution_x=1440;S.render.resolution_y=2560;S.render.resolution_percentage=50
S.cycles.samples=16;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.035
camd=bpy.data.cameras.new("Vehicle diagnostic lens");cam=bpy.data.objects.new("Vehicle diagnostic lens",camd);S.collection.objects.link(cam);S.camera=cam
camd.type="ORTHO";camd.ortho_scale=max(7.3,L*2.05)
target=Vector((0,0,.7))
report["views"]=[]
for label,loc in [("corrected_front_quarter",(-6,-8,2.8)),("corrected_side",(0,-10,2.5))]:
    cam.location=loc;cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    p=dst/(label+".png");S.render.filepath=str(p.resolve())
    t=time.monotonic();bpy.ops.render.render(write_still=True)
    report["views"].append({"file":p.name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"seconds":round(time.monotonic()-t,3)})
report["approved"]=False
(dst/"receipt.json").write_text(json.dumps(report,indent=2)+"\n")
(dst/"CREDITS.txt").write_text(f'{r["title"]} by {r["author"]}\n{r["source"]}\n{r["license_url"]}\nDiagnostic normalization and candidate material/ground changes, not final release.\n')
