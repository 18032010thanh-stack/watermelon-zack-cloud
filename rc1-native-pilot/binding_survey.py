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
# Anonymous geometry-only clearance survey on previously measured native tracks.
# Probe generic enlarged envelopes and camera viewing sectors. No story/timing/pose data.
sites=[("A",(316.8978576660156,-223.12142944335938),(1,0),6),("B",(367.49951171875,-193.49993896484375),(0,-1),14)]
results={}
def ray(a,b):
    a,b=Vector(a),Vector(b);v=b-a
    if v.length<.05:return None
    hit,p,n,idx,o,m=scene.ray_cast(dg,a,v.normalized(),distance=v.length-.01)
    return o.name if hit else None
for label,(x,y),(dx,dy),length in sites:
    rows=[]
    for step in range(length*2+1):
        xx=x+dx*step*.5;yy=y+dy*step*.5
        g=ground(xx,yy)
        if g is None:
            rows.append(dict(step=step*.5,unsupported=True));continue
        z=g[0]
        for radius,height in ((2.5,7.5),(4.0,12.0)):
            # Probe sparse cross-sections, vertical columns and camera lines;
            # not an exact posed mesh collision test.
            blockers=set();support_fail=0
            for u in (-radius,0,radius):
                for v in (-radius,0,radius):
                    px=xx+dx*v+dy*u;py=yy+dy*v-dx*u
                    h=ground(px,py)
                    if h is None or abs(h[0]-z)>.35:support_fail+=1
                    name=ray((px,py,z+.35),(px,py,z+height))
                    if name:blockers.add(name)
            for h in (.5,height*.25,height*.5,height*.75,height):
                for angle in (0,45,90,135):
                    a=math.radians(angle);ox=radius*math.cos(a);oy=radius*math.sin(a)
                    name=ray((xx-ox,yy-oy,z+h),(xx+ox,yy+oy,z+h))
                    if name:blockers.add(name)
            cameras=[]
            for az in (35,55,70,110,-35,-55,-70,-110):
                for el in (12,22):
                    a=math.radians(az);e=math.radians(el);distance=height*3.5
                    cx=xx+distance*math.cos(e)*(dy*math.sin(a)+dx*math.cos(a))
                    cy=yy+distance*math.cos(e)*(-dx*math.sin(a)+dy*math.cos(a))
                    cz=z+height*.5+distance*math.sin(e)
                    hits=[]
                    for hz in (.15,height*.25,height*.5,height*.9):
                        for side in (-radius*.5,0,radius*.5):
                            name=ray((cx,cy,cz),(xx+dy*side,yy-dx*side,z+hz))
                            if name:hits.append(name)
                    cameras.append(dict(az=az,el=el,blocked_rays=len(hits),blockers=sorted(set(hits))))
            rows.append(dict(step=step*.5,center=[xx,yy,z],radius=radius,height=height,support_fail=support_fail,body_ray_blockers=sorted(blockers),cameras=cameras))
    results[label]=rows
assert len(scene.objects)==initial_count and sha(native_path)==native_hash
report=dict(scope="anonymous sparse native ray probes only; no story, posed body contact, actual production camera or visual approval",native_sha256=native_hash,native_objects=initial_count,results=results)
(out/"BINDING_SURVEY.json").write_text(json.dumps(report,indent=2))
print(json.dumps({k:len(v) for k,v in results.items()}))
