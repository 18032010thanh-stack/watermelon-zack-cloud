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
# Delta survey: anonymous 4-person staging and 3-person longer travel footprints.
# Local +Y is forward; local +X is the right-hand side of the layout.
def world(x,y,dx,dy,u,v):
    return x+dy*u+dx*v,y-dx*u+dy*v

def formation(x,y,dx,dy,spec):
    paths=[]
    for u,v,length in spec:
        px,py=world(x,y,dx,dy,u,v)
        p=track(px,py,dx,dy,length)
        if p is None:return None
        paths.append(p)
    if max(p[0][2] for p in paths)-min(p[0][2] for p in paths)>.35:return None
    return paths

directions=((0,1),(0,-1),(1,0),(-1,0))
lamp_names=("lantern_glass.013","lantern_glass.027","lantern_glass.009","lantern_glass.023","lantern_glass.020")
lamp_layout=[(-4,0,0),(0,0,6),(5,5,5),(9,5,5)]
lamp_results=[]
lamp_attempts=0
for name in lamp_names:
    obj=scene.objects.get(name)
    if obj is None:continue
    p=obj.matrix_world.translation
    per_lamp=0
    for radius in (4,6,8,10):
        if per_lamp>=4:break
        for k in range(8):
            if per_lamp>=4:break
            a=k*math.pi/4
            x,y=p.x+radius*math.cos(a),p.y+radius*math.sin(a)
            for dx,dy in directions:
                lamp_attempts+=1
                tracks=formation(x,y,dx,dy,lamp_layout)
                if tracks is None:continue
                q=tracks[1][0]
                qend=tracks[1][-1]
                # Geometry only: require lens-to-body line of sight at both ends.
                if not clear(tuple(p),(q[0],q[1],q[2]+2.6)):continue
                if not clear(tuple(p),(qend[0],qend[1],qend[2]+2.6)):continue
                lamp_results.append(dict(lens=name,lens_location=list(p),origin=[x,y,q[2]],direction=[dx,dy],radius=radius,tracks=tracks,scope="support and lens line of sight only"))
                per_lamp+=1
                if per_lamp>=4:break
# Reuse R4 route, then nearby translations. Preserve exact 14/6/6-stud path lengths.
route_layout=[(0,0,14),(4,6,6),(8,6,6)]
route_results=[]
route_attempts=0
offsets=sorted([(x,y) for x in range(-24,25,2) for y in range(-24,25,2)],key=lambda t:t[0]*t[0]+t[1]*t[1])
for ox,oy in offsets:
    if len(route_results)>=12:break
    x=377.49951171875+ox;y=-193.49993896484375+oy
    for dx,dy in directions:
        route_attempts+=1
        tracks=formation(x,y,dx,dy,route_layout)
        if tracks is None:continue
        route_results.append(dict(origin=tracks[0][0][:3],direction=[dx,dy],offset=[ox,oy],tracks=tracks))
        if len(route_results)>=12:break
assert len(scene.objects)==initial_count and sha(native_path)==native_hash
report=dict(scope="anonymous native support and corridor survey only; no production camera, light-pool, or visual approval",native_sha256=native_hash,native_objects=initial_count,lamp_formation_spec=lamp_layout,route_formation_spec=route_layout,lamp_formations=lamp_results,route_formations=route_results,lamp_attempts=lamp_attempts,route_attempts=route_attempts,surface_counts=dict(counts))
(out/"BINDING_SURVEY.json").write_text(json.dumps(report,indent=2))
print(json.dumps(dict(lamp_formations=len(lamp_results),route_formations=len(route_results),lamp_attempts=lamp_attempts,route_attempts=route_attempts,surface_queries=len(cache))))
