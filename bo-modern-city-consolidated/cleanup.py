import sys,pathlib,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from common import *
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(exist_ok=True)
sc=bpy.context.scene;before=list(sc.objects);base_stats=stat(before)
exact=["Giant Monster R6","Monster with jumpscare"]
roots=[]
for n in exact:
    o=sc.objects.get(n)
    if o is None or hierarchy(o)!="Workspace/"+n:raise RuntimeError("Wrong reserve root "+n)
    roots.append(o)
reserved={x for o in roots for x in subtree(o)}
original={o.name:{"matrix":[list(r) for r in o.matrix_world],"parent":o.parent.name if o.parent else None,"hide_render":o.hide_render,"collections":[c.name for c in o.users_collection]} for o in reserved}
external_refs=[{"object":o.name,**r} for o in before if o not in reserved for r in pointer_refs(o) if r["target"] in {x.name for x in reserved}]
# Preserve all original links: collection membership may be used by modifiers/instances.
reserve=bpy.data.collections.new("RESERVE_MONSTERS__NOT_FOR_DEFAULT_RENDER");sc.collection.children.link(reserve)
for o in reserved:
    reserve.objects.link(o);o.hide_render=True
# Do not remove helpers/unknown before contextual and reference review.
review=[]
for n in ["TempStorage","HelperGUI","Part.023"]:
    o=sc.objects.get(n)
    if o:review.append(detail(o))
# Inspect texture completeness and material users; no geometry/material merges without identical semantics.
missing=[im.name for im in bpy.data.images if im.source=="FILE" and im.users and not im.packed_file and not pathlib.Path(bpy.path.abspath(im.filepath)).is_file()]
after=list(sc.objects)
assert len(before)==len(after) and set(before)==set(after)
for o in reserved:
    a=original[o.name];assert a["parent"]==(o.parent.name if o.parent else None)
    assert all(abs(a["matrix"][i][j]-o.matrix_world[i][j])<1e-6 for i in range(4) for j in range(4))
assert all(o.hide_render for o in reserved)
dump(out/"RESERVE_ROLLBACK.json",original)
dump(out/"HELPER_REVIEW.json",review)
report={"before":base_stats,"after":stat(after),"reserved":stat(list(reserved)),"reserve_roots":exact,"external_object_refs":external_refs,"missing_external_images":missing,"helper_policy":"HOLD no deletion","merge_policy":"SKIP no demonstrated safe exact material/UV/pivot/normal equivalence or meaningful benefit","source_objects_removed":0,"source_geometry_edited":0,"collection":"Additional linked reserve index, original links retained for dependency safety; object hide_render=True on every reserved node. Restore flags/remove additional collection to reverse.","status":"WORKING_COPY_NOT_FINAL"}
dest=out/"MODERN_CITY_OPTIMIZED_WORKING.blend";bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
report["blend_bytes"]=dest.stat().st_size;dump(out/"CLEANUP_REPORT.json",report);print("CLEANUP_REPORT",json.dumps(report),flush=True)
