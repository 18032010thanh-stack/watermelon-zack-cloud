import bpy,sys,pathlib,json,time,collections
from mathutils import Vector
mode,variants,out=sys.argv[sys.argv.index("--")+1:]
variants=pathlib.Path(variants).resolve();out=pathlib.Path(out).resolve()
cfg=json.loads(pathlib.Path(__file__).with_name("config.json").read_text());xmin,xmax,ymin,ymax=cfg[mode]["region"]
sc=bpy.context.scene
def chain(o):
    a=[]
    while o is not None:a.append(o);o=o.parent
    return a[::-1]
def root_of(o):
    p=chain(o);names=[x.name for x in p]
    if names[:2]!=["Workspace","City_Template"]:return None
    if len(p)>=4 and names[2] in ("CityTemplateBuildings","Vehicles"):return p[3]
    if len(p)>=5 and names[2]=="Streets_Sidewalks":return p[4]
    return None
def bounds(os):
    lo=[float("inf")]*3;hi=[-float("inf")]*3
    for o in os:
        for pt in o.bound_box:
            v=o.matrix_world@Vector(pt)
            for k in range(3):lo[k]=min(lo[k],v[k]);hi[k]=max(hi[k],v[k])
    return lo,hi
groups=collections.defaultdict(list)
for o in sc.objects:
    if o.type=="MESH":
        r=root_of(o)
        if r is not None:groups[r.name].append(o)
removed=[];kept=[];ids=set()
for name,os in groups.items():
    lo,hi=bounds(os);row={"root":name,"min":lo,"max":hi,"mesh_objects":len(os)}
    outside=hi[0]<xmin or lo[0]>xmax or hi[1]<ymin or lo[1]>ymax
    if outside:
        r=sc.objects.get(name);ids.add(r);ids.update(r.children_recursive);removed.append(row)
    else:kept.append(row)
before=len(sc.objects)
if ids:bpy.data.batch_remove(ids=list(ids))
if hasattr(bpy.data,"orphans_purge"):bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
report={"mode":mode,"region":cfg[mode]["region"],"groups_removed":removed,"groups_kept":kept,"removed_objects":before-len(sc.objects),"remaining_objects":len(sc.objects),"source_changed":False,"unmatched_groups_policy":"Keep non-city, terrain and unmatched roots."}
dest=variants/(mode+".blend")
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
report["blend_bytes"]=dest.stat().st_size
(out/(mode+"-prune.json")).write_text(json.dumps(report,indent=2));print("PRUNE_REPORT",mode,report["removed_objects"],report["remaining_objects"],report["blend_bytes"],flush=True)
