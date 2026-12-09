"""Read-only anonymous native furniture support survey; no production input."""
import bpy, os, sys, json, math, hashlib
from pathlib import Path
from collections import defaultdict
from mathutils import Vector
assert os.environ.get("GITHUB_ACTIONS") == "true"
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
path=Path(bpy.data.filepath)
def digest():
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
expected="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9"
assert digest()==expected
scene=bpy.context.scene
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
count=len(scene.objects)
root=bpy.data.objects["parkBench_A.001"]
parts=[o for o in [root,*root.children_recursive] if o.type=="MESH"]
assert parts, "no native mesh children"
names={o.name for o in parts}
corners=[o.matrix_world @ Vector(v) for o in parts for v in o.bound_box]
lo=[min(v[k] for v in corners) for k in range(3)]
hi=[max(v[k] for v in corners) for k in range(3)]
def down(x,y):
    hit,p,n,i,o,m=scene.ray_cast(dg,(x,y,hi[2]+8),(0,0,-1),distance=hi[2]-lo[2]+18)
    if not hit:return None
    name=o.original.name if hasattr(o,"original") else o.name
    return dict(x=x,y=y,z=float(p.z),normal_z=float(n.z),object=name)
step=.15
bench=[];floor=[];other=[]
for ix in range(math.ceil((hi[0]-lo[0]+8)/step)+1):
    x=round(lo[0]-4+ix*step,4)
    for iy in range(math.ceil((hi[1]-lo[1]+8)/step)+1):
        y=round(lo[1]-4+iy*step,4)
        h=down(x,y)
        if not h or h["normal_z"]<.85:continue
        if h["object"] in names:bench.append(h)
        elif h["object"].lower().startswith(("road_","sidewalk","crosswalk")):floor.append(h)
        else:other.append(h)
levels=defaultdict(list)
for h in bench:levels[round(h["z"]/.05)*.05].append(h)
summary=[]
for z,rows in sorted(levels.items()):
    summary.append(dict(z=round(z,3),samples=len(rows),sampled_area=len(rows)*step**2,xy_min=[min(r[k] for r in rows) for k in ("x","y")],xy_max=[max(r[k] for r in rows) for k in ("x","y")],objects=sorted({r["object"] for r in rows})))
assert len(scene.objects)==count and digest()==expected
(out/"SEAT_SUPPORT_RECEIPT.json").write_text(json.dumps(dict(status="SURVEY_ONLY",native_sha256=expected,object_count=count,root=root.name,parts=sorted(names),bounds=[lo,hi],grid_step=step,surface_levels=summary,bench_hits=bench,ground_hits=floor,other_hits=other,limits="top-down samples only; no posed contact or animation approval"),indent=2))
print(json.dumps(summary,indent=2))
assert bench and floor,"missing bench or recognized ground samples"
