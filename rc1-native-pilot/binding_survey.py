"""Read-only native surface/placement query for anonymous cast layouts.
No production story, scene modification, or lighting changes.
"""
import os,sys,json,math,hashlib
from pathlib import Path
from collections import Counter
import bpy
from mathutils import Vector
assert os.environ.get("GITHUB_ACTIONS")=="true"
out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
native_path=Path(bpy.data.filepath)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()
native_hash=sha(native_path)
assert native_hash=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9"
initial_count=len(scene.objects)
counts=Counter()
cache={}
def ground(x,y):
    key=(round(x,4),round(y,4))
    if key not in cache:
        hit,p,n,i,o,m=scene.ray_cast(dg,(x,y,15),(0,0,-1),distance=22)
        name=o.name if hit else "NO_HIT"
        counts[name]+=1
        valid=hit and n.z>=.8 and name.lower().startswith(("road_","sidewalk","crosswalk"))
        cache[key]=(float(p.z),name) if valid else None
    return cache[key]
def floor(x,y):
    hits=[ground(x+dx,y+dy) for dx,dy in ((0,0),(.5,0),(-.5,0),(0,.5),(0,-.5))]
    if any(h is None for h in hits):return None
    if max(h[0] for h in hits)-min(h[0] for h in hits)>.35:return None
    return hits[0]
def clear(p,q):
    p,q=Vector(p),Vector(q);v=q-p
    if v.length<.05:return True
    return not scene.ray_cast(dg,p,v.normalized(),distance=max(.001,v.length-.15))[0]
def track(x,y,dx,dy,length):
    pts=[]
    for i in range(round(length*2)+1):
        u,v=x+dx*i*.5,y+dy*i*.5
        h=floor(u,v)
        if h is None:return None
        pts.append([u,v,h[0],h[1]])
    if max(p[2] for p in pts)-min(p[2] for p in pts)>.35:return None
    for a,b in zip(pts,pts[1:]):
        for z in (.65,2.6,4.2):
            for side in (-.65,0,.65):
                if not clear((a[0]-dy*side,a[1]+dx*side,a[2]+z),(b[0]-dy*side,b[1]+dx*side,b[2]+z)):return None
    return pts
def pairs(cx,cy,offsets,length):
    results=[]
    for ox,oy in offsets:
        x,y=cx+ox,cy+oy
        for dx,dy in ((0,1),(0,-1),(1,0),(-1,0)):
            a=track(x,y,dx,dy,length)
            if not a:continue
            for lateral,along in ((4,0),(-4,0),(0,-4),(0,4),(4,-2),(-4,-2)):
                b=track(x-dy*lateral+dx*along,y+dx*lateral+dy*along,dx,dy,length)
                if not b:continue
                if abs(a[0][2]-b[0][2])>.35:continue
                results.append(dict(anchor=a[0][:3],direction=[dx,dy],offset=[lateral,along],track_a=a,track_b=b))
                if len(results)>=12:return results
    return results
# Known tested reference anchor, not location-root center.
j02=pairs(824.49951171875,-359.4998779296875,[(0,0),(2,0),(-2,0),(0,2),(0,-2),(4,0),(-4,0),(0,4),(0,-4)],7)
park=scene.objects.get("Park_Benches")
assert park is not None,"P01 native root absent"
pc=Vector((312.74249267578125,-198.71444702148438,0))
grid=sorted([(x,y) for x in range(-24,25,4) for y in range(-24,25,4)],key=lambda p:p[0]*p[0]+p[1]*p[1])
p01=pairs(pc.x,pc.y,grid,5)
# Locate real nearby lens geometry without asserting its illumination or light pool.
jc=Vector((285.49951171875,-285.4999694824219,1.75))
lens=[]
for o in scene.objects:
    if not o.name.lower().startswith("lantern_glass"):continue
    p=o.matrix_world.translation
    d=(p-jc).xy.length
    if d<=100:lens.append((d,o))
lamp_candidates=[]
for d,o in sorted(lens,key=lambda t:t[0])[:10]:
    p=o.matrix_world.translation
    sites=[]
    for radius in (1,2,4,6):
        for k in range(8):
            a=k*math.pi/4;x=p.x+radius*math.cos(a);y=p.y+radius*math.sin(a)
            h=floor(x,y)
            if h and clear((p.x,p.y,p.z),(x,y,h[0]+2.6)):
                sites.append(dict(anchor=[x,y,h[0]],surface=h[1],radius=radius))
    lamp_candidates.append(dict(lens=o.name,location=list(p),distance_from_anchor=d,clear_support=sites))
assert len(scene.objects)==initial_count and sha(native_path)==native_hash
report=dict(scope="read-only native support and geometry; no visual approval or light-pool proof",native_sha256=native_hash,native_objects=initial_count,j02_pairs=j02,p01_pairs=p01,j06_lens_candidates=lamp_candidates,surface_counts=counts)
(out/"BINDING_SURVEY.json").write_text(json.dumps(report,indent=2))
print(json.dumps(dict(j02=len(j02),p01=len(p01),j06_lenses=len(lamp_candidates),surface_queries=len(cache))))
