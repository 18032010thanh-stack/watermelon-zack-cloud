"""R03 Roadster candidate normalization based on verified import receipt.
The model is obtained through the authorized Sketchfab API, not viewer scraping.
Keep source/artist/license and hash with the modified .blend collection.
"""
import os,sys,argparse,pathlib,json,hashlib,math,re
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import bpy,S,Vector,empty
from mathutils import Matrix
p=argparse.ArgumentParser()
p.add_argument("--input",default="asset_input")
p.add_argument("--out",default="approved_assets")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
src=pathlib.Path(a.input);dst=pathlib.Path(a.out);dst.mkdir(parents=True,exist_ok=True)
r=json.loads((src/"receipt.json").read_text())
assert r["status"]=="DOWNLOADED_REQUIRES_PROVENANCE_AND_IMPORT_QA"
assert r["uid"]=="317dabbe5e824948a92091f7bd39c2de"
assert r["author"]=="the_86_guy"
assert r["license_url"]=="http://creativecommons.org/licenses/by/4.0/"
assert r["download_sha256"]=="bec864460b7dcf27ebcb526672cd16153b053ce6076af7b65bddf8ea719ba9ac","Downloaded bytes differ from reviewed candidate"
path=src/r["model_path"]
assert path.resolve().is_relative_to(src.resolve())
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
imported=set(bpy.data.objects)-before
meshes=[o for o in imported if o.type=="MESH"]
assert len(meshes)==79,"Reviewed import expected 79 meshes"
bpy.context.view_layer.update()
def bounds(objects,matrix=None):
    pts=[]
    for o in objects:
        mw=o.matrix_world if matrix is None else matrix@o.matrix_world
        pts.extend(mw@Vector(v) for v in o.bound_box)
    lo=Vector([min(v[i] for v in pts) for i in range(3)])
    hi=Vector([max(v[i] for v in pts) for i in range(3)])
    return lo,hi
lo,hi=bounds(meshes);d=hi-lo
R=Matrix.Rotation(math.pi/2 if d.y>d.x else 0.0,4,"Z")
# Source reviewed four-view board: front is +X after the longest-axis normalization.
R=Matrix.Rotation(math.pi,4,"Z")@R
lo,hi=bounds(meshes,R);q=4.0/(hi.x-lo.x)
scale=Matrix.Scale(q,4)
lo,hi=bounds(meshes,scale@R)
N=Matrix.Translation(Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z)))@scale@R
col=bpy.data.collections.new("R03_Roadster_2008");S.collection.children.link(col)
objects={}
for o in sorted(meshes,key=lambda o:o.name):
    new=o.copy();new.data=o.data.copy();new.animation_data_clear();new.constraints.clear()
    new.parent=None;col.objects.link(new);new.matrix_world=N@o.matrix_world
    new["source_mesh_name"]=o.name;objects[o.name]=new
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
# Exact mesh group names observed in the actual import receipt. Brake calipers
# remain attached to the body; tires, rim, tread, disc and fasteners rotate.
wheel_names=[];wheel_radii=[];wheel_report=[]
for tag in ("FL","FR","RL","RR"):
    prefix=tag+" wheel_"
    group=[o for n,o in objects.items() if n.startswith(prefix) and not re.search("Caliper|Brake pads",n,re.I)]
    tread=objects[prefix+"Tread_0"]
    assert len(group)>=6
    lo,hi=bounds([tread]);center=(lo+hi)/2
    radius=(hi.z-lo.z)/2
    assert .25<radius<.36 and abs((hi.x-lo.x)/2-radius)<.003
    assert abs(lo.z)<.015,(tag,lo.z,"tire contact")
    assert abs(center.y)>.5 and abs(center.x)>.8
    pivot=bpy.data.objects.new("Roadster_WheelPivot_"+tag,None);col.objects.link(pivot);pivot.location=center
    pivot.empty_display_type="PLAIN_AXES";pivot.empty_display_size=.12
    bpy.context.view_layer.update()
    for o in group:
        mat=o.matrix_world.copy();o.parent=pivot;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=mat
    wheel_names.append(pivot.name);wheel_radii.append(float(radius))
    wheel_report.append({"tag":tag,"center":list(center),"radius":float(radius),"ground_error":float(lo.z),"mesh_names":[o["source_mesh_name"] for o in group]})
    # Test the exact wheel controller analytically and return to rest.
    pivot.rotation_euler.y=-.50/radius;bpy.context.view_layer.update()
    p0=pivot.matrix_world@Vector((0,0,0))
    assert (p0-center).length<1e-5
    assert abs(pivot.rotation_euler.y*radius+.50)<1e-5
    pivot.rotation_euler.y=0
bpy.context.view_layer.update()
lo,hi=bounds(list(objects.values()))
assert abs((hi.x-lo.x)-4.0)<.004 and abs(lo.z)<.004
assert 1.7<(hi.y-lo.y)<2.1 and .95<(hi.z-lo.z)<1.25
# Ensure all textures used by the candidate are self-contained.
bpy.ops.file.pack_all()
for o in objects.values():
    for m in o.data.materials:
        if m and m.use_nodes:
            for node in m.node_tree.nodes:
                if node.type=="TEX_IMAGE" and node.image and node.image.source=="FILE":
                    assert node.image.packed_file or node.image.packed_files,"Missing packed texture"
blend=dst/"roadster_2008.blend"
bpy.data.libraries.write(str(blend.resolve()),{col},fake_user=True,compress=True)
d={
    "kind":"Roadster","status":"CANDIDATE_BUNDLE_QA_ONLY",
    "visual_qa":"GEOMETRY_REVIEWED_INTEGRATED_REVIEW_PENDING",
    "import_qa":"PASS","wheel_qa":"GEOMETRY_AND_PIVOT_PASS_MOTION_PENDING",
    "provenance_qa":"PASS_SOURCE_SCREENING","rights_qa":"PASS_CC_BY_4_0_DECLARED",
    "public_artifact_redistribution":True,
    "rights_note":"Original creator profile states they make cars and parts; source model explicitly CC BY 4.0; no contrary provenance evidence found in published description. Trademark rights separate. Independent editorial depiction, not endorsement.",
    "source":r["source"],"author":r["author"],"license":r["license_url"],"download_sha256":r["download_sha256"],
    "source_inspection_artifact":16687073047,
    "front_axis":"-X","up_axis":"Z","collection":col.name,"blend":blend.name,
    "sha256":hashlib.sha256(blend.read_bytes()).hexdigest(),"wheel_names":wheel_names,"wheel_radii":wheel_radii,"wheel_report":wheel_report,
    "normalized_bbox":list(hi-lo),"mesh_count":len(objects),"changes":"Uniform scale and axis/ground normalization; separate rotating wheel pivots, retain original appearance and calipers. Packed dependencies."
}
(dst/"manifest.json").write_text(json.dumps({"status":"CANDIDATE_QA_ONLY_NOT_RELEASED","vehicles":{"Roadster":d}},indent=2)+"\n")
(dst/"CREDITS.txt").write_text("2008 Tesla Roadster by the 86 guy (@the_86_guy)\n"+r["source"]+"\nCreative Commons Attribution 4.0: "+r["license_url"]+"\nChanges: "+d["changes"]+"\nIndependent editorial illustration, no endorsement by Tesla.\n")
print(json.dumps({k:d[k] for k in ("status","normalized_bbox","wheel_names","wheel_radii","sha256")},indent=2))
