"""Normalize the three inspected Tesla candidates, using actual vertices
rather than transformed local bounding-box corners.
Preserve UVs and textures. Split only known paired wheel meshes along the
verified symmetry plane, keeping all other source geometry intact.
Candidate bundles are not final approval.
"""
import os,sys,argparse,pathlib,json,hashlib,math
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import bpy,S,Vector
from mathutils import Matrix
import numpy as np
import bmesh
p=argparse.ArgumentParser();p.add_argument("--input",default="asset_input");p.add_argument("--out",default="bundle")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
src=pathlib.Path(a.input);dst=pathlib.Path(a.out);dst.mkdir(parents=True,exist_ok=True)
r=json.loads((src/"receipt.json").read_text())
configs={
 "model_s":{"sha":"ae7a998f9ed9779ad013066a876b7b9570c65740815f7bd734d53cb5e5fba113","author":"oriolfrancin99","count":69,"inspection":16687908345,"front":["Cylinder008_croma roda_0","Cylinder008_goma roda_0","Object004_croma roda_0","Object004_goma roda_0"],"rear":["Cylinder042_croma roda_0","Cylinder042_goma roda_0"],"tread":["Cylinder008_goma roda_0","Object004_goma roda_0","Cylinder042_goma roda_0"]},
 "model_3":{"sha":"6b4db635cdcd2d87551f3f56da7246d7d66f96455f430c37e131a32761f9c0fa","author":"dannzjs","inspection":16688261332,"front":["Object_350","Object_352","Object_356","Object_358","Object_360","Object_362"],"rear":["Object_21","Object_93","Object_99","Object_37","Object_364","Object_366"],"tread":["Object_358","Object_99"]},
 "cybertruck":{"sha":"e67c4f4e4abf65433e7aebe92e9bbca1ecd3d5144440ab40896b6e2513d757f1","author":"jnanbr07","inspection":16688435078,"front":["Object_119","Object_121","Object_123"],"rear":["Object_126","Object_128","Object_130"],"tread":["Object_119","Object_121","Object_123","Object_126","Object_128","Object_130"]}
}
c=configs[r["key"]];assert r["status"]=="DOWNLOADED_REQUIRES_PROVENANCE_AND_IMPORT_QA" and r["download_sha256"]==c["sha"] and r["author"]==c["author"]
assert r["license_url"] in ("http://creativecommons.org/licenses/by/4.0/","https://creativecommons.org/licenses/by/4.0/")
path=src/r["model_path"];assert path.resolve().is_relative_to(src.resolve())
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
imported=set(bpy.data.objects)-before
meshes=[o for o in imported if o.type=="MESH" and len(o.data.vertices)>0]
byname={o.name:o for o in meshes};wheel_set=set(c["front"]+c["rear"])
assert wheel_set<=set(byname)
bpy.context.view_layer.update()
def coords(o,m=None):
    a=np.empty(len(o.data.vertices)*3,dtype=np.float32);o.data.vertices.foreach_get("co",a);a=a.reshape((-1,3)).astype(np.float64)
    # Measure vertices referenced by actual faces, not unused accessor data.
    if len(o.data.loops):
        idx=np.empty(len(o.data.loops),dtype=np.int32);o.data.loops.foreach_get("vertex_index",idx);a=a[np.unique(idx)]
    if m is None:m=o.matrix_world
    M=np.array(m,dtype=np.float64)
    return a@M[:3,:3].T+M[:3,3]
def bounds(arrays):
    return np.min([v.min(axis=0) for v in arrays],axis=0),np.max([v.max(axis=0) for v in arrays],axis=0)
lo,hi=bounds([coords(o) for o in meshes]);d=hi-lo
R=Matrix.Rotation(math.pi/2 if d[1]>d[0] else 0,4,"Z")
# The four-view inspections identify the nose on -X after axis normalization.
arrays={n:coords(o,R@o.matrix_world) for n,o in byname.items()}
lo,hi=bounds(list(arrays.values()));q=r["stage_length"]/(hi[0]-lo[0])
tire_arrays=[arrays[n] for n in c["tread"]]
wheel_lo,wheel_hi=bounds(tire_arrays)
# Ground from actual tire vertices, not an inflated transformed local AABB.
ground=wheel_lo[2]
translation=np.array([-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-ground])*q
N=Matrix.Translation(Vector(translation.tolist()))@Matrix.Scale(q,4)@R
col=bpy.data.collections.new("R03_"+r["key"]);S.collection.children.link(col)
objects={};groups={"FL":[],"FR":[],"RL":[],"RR":[]};treads={k:[] for k in groups}
def make_copy(o,name,sign=None):
    new=bpy.data.objects.new(name,o.data.copy());col.objects.link(new)
    new.data.transform(N@o.matrix_world);new["source_mesh_name"]=o.name
    if sign is not None:
        # Split the existing left/right wheel islands. Do not cut across
        # a connected tyre or rim surface; fail if it intersects the midplane.
        bm=bmesh.new();bm.from_mesh(new.data)
        loose=[v for v in bm.verts if not v.link_faces]
        if loose:bmesh.ops.delete(bm,geom=loose,context="VERTS")
        for f in bm.faces:
            yy=[v.co.y for v in f.verts]
            assert not(min(yy)<-.002 and max(yy)>.002),(o.name,"wheel crosses centerline")
        remove=[v for v in bm.verts if v.co.y*sign<0]
        if remove:bmesh.ops.delete(bm,geom=remove,context="VERTS")
        if not bm.verts:
            bm.free();bpy.data.objects.remove(new,do_unlink=True);return None
        bm.normal_update();bm.to_mesh(new.data);bm.free()
    new.data.update();return new
for n,o in sorted(byname.items()):
    if n in wheel_set:
        axle="F" if n in c["front"] else "R"
        for sg,side in [(-1,"L"),(1,"R")]:
            ob=make_copy(o,n+"_"+side,sg)
            if ob:
                groups[axle+side].append(ob)
                if n in c["tread"]:treads[axle+side].append(ob)
    else:
        objects[n]=make_copy(o,n)
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
wheel_names=[];wheel_radii=[];wheel_report=[]
for tag,parts in groups.items():
    assert parts and treads[tag],(tag,"no actual wheel")
    lo,hi=bounds([coords(o) for o in treads[tag]])
    center=(lo+hi)/2;radius=float((hi[2]-lo[2])/2)
    # Cybertruck source has oversized truck tires compared with sedans.
    # Keep its source silhouette for candidate review; do not apply sedan limits.
    # The shape, roundness and ground-contact gates remain mandatory.
    upper=.57 if r["key"]=="cybertruck" else .49
    print("Wheel candidate measurement",r["key"],tag,"radius",radius,"min",lo.tolist(),"max",hi.tolist(),flush=True)
    assert .22<radius<upper,(tag,radius)
    assert abs(center[1])>.5 and abs(center[0])>.65
    assert abs(lo[2])<.035,(tag,"ground contact",float(lo[2]))
    horizontal_radius=float((hi[0]-lo[0])/2)
    if r["key"]=="cybertruck" and abs(horizontal_radius-radius)>.012:
        # Correct nonuniform source wheel X scale around its axle center,
        # preserving height, contact plane, body and source UVs.
        factor=radius/horizontal_radius
        assert .80<factor<1.20,(tag,"source distortion too severe",factor)
        fix=Matrix.Translation(Vector(center.tolist()))@Matrix.Diagonal((factor,1.0,1.0,1.0))@Matrix.Translation(Vector((-center).tolist()))
        for ob in parts:ob.data.transform(fix);ob.data.update()
        lo,hi=bounds([coords(o) for o in treads[tag]])
        print("Corrected elliptical wheel",tag,factor,lo.tolist(),hi.tolist(),flush=True)
    assert abs((hi[0]-lo[0])/2-radius)<.035,(tag,"roundness",lo.tolist(),hi.tolist())
    pivot=bpy.data.objects.new("R03_"+r["key"]+"_WheelPivot_"+tag,None);col.objects.link(pivot)
    pivot.location=Vector(center.tolist());pivot.empty_display_size=.12
    bpy.context.view_layer.update()
    for ob in parts:
        mw=ob.matrix_world.copy();ob.parent=pivot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_world=mw
    wheel_names.append(pivot.name);wheel_radii.append(radius)
    wheel_report.append({"tag":tag,"center":center.tolist(),"radius":radius,"contact_error":float(lo[2]),"parts":[o.name for o in parts]})
    pivot.rotation_euler.y=-.5/radius;bpy.context.view_layer.update()
    assert (pivot.matrix_world.translation-Vector(center.tolist())).length<.0001
    pivot.rotation_euler.y=0
bpy.context.view_layer.update()
all_meshes=[o for o in col.all_objects if o.type=="MESH"]
lo,hi=bounds([coords(o) for o in all_meshes])
size=hi-lo
assert abs(size[0]-r["stage_length"])<.015
assert 1.55<size[1]<2.7 and 1.0<size[2]<2.4,(r["key"],size.tolist(),"actual geometry")
assert lo[2]>-.07,(r["key"],lo.tolist(),"geometry below ground")
# Materials: source's Model S body uses 'metalic', not 'carrosseria' alone.
# Cybertruck Bodyl texture is excessively dark; give stainless shell readable
# brushed neutral steel while retaining original normal and roughness textures.
changes=[]
def tune(name,color=None,metal=None,rough=None,coat=None):
    m=bpy.data.materials.get(name)
    if not m:return
    m.use_nodes=True
    node=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
    if node is None:return
    for key,value in [("Base Color",color),("Metallic",metal),("Roughness",rough),("Coat Weight",coat)]:
        if value is None or key not in node.inputs:continue
        for link in list(node.inputs[key].links):m.node_tree.links.remove(link)
        node.inputs[key].default_value=value
    changes.append({"material":name,"color":color,"metallic":metal,"roughness":rough,"coat":coat})
if r["key"]=="model_s":
    for name in ["metalic","metalic_0","metalic_2","metalic_3","metalic_4","carrosseria"]:
        tune(name,(.39,.013,.025,1),.46,.235,.27)
    tune("metalic_1",(.017,.023,.032,1),.4,.25)
    tune("vidre",(.018,.031,.048,1),.28,.14)
    tune("contornvidre",(.012,.016,.022,1),0,.42)
    tune("goma_roda",(.012,.014,.017,1),0,.77)
    tune("croma_roda",(.42,.46,.51,1),.75,.27)
    tune("mirall",(.46,.49,.54,1),.85,.15)
    tune("maneta",(.25,.28,.32,1),.63,.22)
elif r["key"]=="cybertruck":
    tune("Bodyl",(.46,.50,.53,1),.78,.29)
    tune("Glass",(.016,.027,.041,1),.33,.14)
    tune("Glass_3",(.012,.02,.029,1),.33,.14)
# Retain source appearance and textures of Model 3.
bpy.ops.file.pack_all()
for o in all_meshes:
    for m in o.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=="TEX_IMAGE" and n.image and n.image.source=="FILE":
                    assert n.image.packed_file or n.image.packed_files,"Missing texture"
blend=dst/(r["key"]+".blend");bpy.data.libraries.write(str(blend.resolve()),{col},fake_user=True,compress=True)
entry={"kind":r["kind"],"status":"CANDIDATE_BUNDLE_QA_ONLY","visual_qa":"GEOMETRY_REVIEWED_INTEGRATED_REVIEW_PENDING",
"import_qa":"PASS","wheel_qa":"GEOMETRY_AND_PIVOT_PASS_MOTION_PENDING",
"provenance_qa":"PASS_SOURCE_SCREENING","rights_qa":"PASS_CC_BY_4_0_DECLARED","public_artifact_redistribution":True,
"rights_note":"Authorized Sketchfab download, matching inspected source hash and current declared CC BY 4.0; description screening found no explicit rip declaration. No independent guarantee of third-party trademark or copyright rights. Candidate pending visual and release provenance review.",
"source":r["source"],"author":r["author"],"license":r["license_url"],"download_sha256":r["download_sha256"],"source_inspection_artifact":c["inspection"],
"front_axis":"-X","up_axis":"Z","collection":col.name,"blend":blend.name,"sha256":hashlib.sha256(blend.read_bytes()).hexdigest(),
"wheel_names":wheel_names,"wheel_radii":wheel_radii,"wheel_report":wheel_report,"normalized_bbox":size.tolist(),
"mesh_count":len(all_meshes),"material_changes":changes,"changes":"Exact vertex bounds, uniform normalization, split left/right wheel islands, four independent wheel pivots, reviewed material adjustments, packed source textures."}
(dst/"manifest.json").write_text(json.dumps({"status":"CANDIDATE_QA_ONLY_NOT_RELEASED","vehicles":{r["kind"]:entry}},indent=2)+"\n")
(dst/"CREDITS.txt").write_text(f'{r["title"]} by {r["author"]}\n{r["source"]}\n{r["license_url"]}\n{entry["changes"]}\nIndependent editorial illustration; no Tesla endorsement.\n')
print(json.dumps({k:entry[k] for k in ("kind","normalized_bbox","wheel_radii","sha256")}))
