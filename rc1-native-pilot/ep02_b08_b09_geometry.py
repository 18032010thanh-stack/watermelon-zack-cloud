"""Survey candidate shadow paths against frozen city; no illumination or restore claims."""
import os,sys,json,zlib,base64,hashlib,math,itertools
from pathlib import Path
import bpy
from mathutils import Vector
assert os.environ.get("GITHUB_ACTIONS")=="true"
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
case=sys.argv[sys.argv.index("--")+2]
inputs={
"b08":("2c265c040867b2038d8146a0bba36dc6d416643c1de8774800bdff75ae3669b6","eNrtlMtqxDAMRf9Fa2ew/JKdXxnKIFsOfdAW4gx0GPLvdbaFWbWrYi4cIdtoIQ6+Q+FWYYasIyhon9e11Et7ZuNDP7WFHeesEcUJsdc61WxsiJWtiRK8JWGKKRK6xbgcCzq3pExLluqT6yOXld9rgxmTVrCtXN56c4dX/jpKhyU6kUdCBTcN84QWT9ZjJAVyu5T6sb207Sown7Ua+Zm+LjWF2GtANZkD9oDz/c5j6gihIx3PtP5/eNoVrFUeyhSGTEOhX7gl/NAtNz6q4dTfeLbv3x90frk="),
"b09":("f145c95e38f4af6668f88221f3f47d2c0d8fa26b1ef49c8e04e2b33465ab3e4b","eNrtl9tqwzAMht/F106RZcuHvMoYRY1d2p1JWmgpfffJW9eLQS/GGOuYEfyRZCc39v+hHNTAU1G9WkBSWk3P23Eo82nFSF66ITL7BOQ44hITFV6yH7i4RYKBI4HNKecCARiAKJOhlEyWumS7CCCfXI78WCbVYwCtNiMP91Ic1FhyfexUbwPMHDqLWu1B9R06mjmDQeq8nw/labOeNlvZfQP6b0VndIeouxAlJanR1A55kUgiKenOAjRp0uQH5faoBTjTOgtMPqjjwyfqmDfq/HnoXBsChXgVfaYexTsEa4Z0Ph7nRILg0CbJXO01+W9SHboqDy9lvORP65s/f8nDMqU4GWOiFQejGNX4UG0cTzbGJIvW2pONnZFVR1K6UN9MVAkATa5Bqs/ueHdp9CbbTNbiS1FvVObzz5yndqNafPNGHY+vIFsv5Q==")}
expected,b64=inputs[case];raw=zlib.decompress(base64.b64decode(b64));assert hashlib.sha256(raw).hexdigest()==expected
d=json.loads(raw);n=d["frames"];assert n=={"b08":190,"b09":270}[case]
h=hashlib.sha256()
with open(bpy.data.filepath,"rb") as f:
    for b in iter(lambda:f.read(1<<20),b""):h.update(b)
assert h.hexdigest()=="343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9"
tracks={k:[(v["x"],v["y0"]+dy/100) for dy in v["dy_centistud"]] for k,v in d["tracks"].items()}
assert all(len(v)==n for v in tracks.values())
scene=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
cache={}
def floor(x,y):
    key=(round(x,4),round(y,4))
    if key not in cache:
        hit,p,norm,idx,o,m=scene.ray_cast(dg,(x,y,18),(0,0,-1),distance=25)
        cache[key]=float(p.z) if hit and norm.z>=.8 and o.name.lower().startswith(("road_","sidewalk","crosswalk")) else None
    return cache[key]
def ray(a,b):
    v=Vector(b)-Vector(a)
    return v.length<.12 or not scene.ray_cast(dg,a,v.normalized(),distance=v.length-.12)[0]
def envelope(points,r,h):
    xx=points[0][0];ys=[p[1] for p in points];steps=max(1,math.ceil((max(ys)-min(ys))*4))
    seq=sorted(set(ys+[min(ys)+i*(max(ys)-min(ys))/steps for i in range(steps+1)]))
    last=None
    for yy in seq:
        g=floor(xx,yy);hs=[floor(xx+dx,yy+dy) for dx in (-r,0,r) for dy in (-r,0,r)]
        if g is None or any(z is None for z in hs):return False,"support"
        if max(hs+[g])-min(hs+[g])>.35:return False,"slope"
        for dx in (-r,0,r):
            if not ray((xx+dx,yy,g+.15),(xx+dx,yy,g+h)):return False,"body"
            if last is not None:
                py,pg=last
                for z in (.6,h*.5,h*.9):
                    if not ray((xx+dx,py,pg+z),(xx+dx,yy,g+z)):return False,"sweep"
        last=(yy,g)
    return True,"proxy_clear"
def gap(a,b):return min(math.dist(p,q) for p,q in zip(a,b))
scales={"red":1.8,"dad":1.1} if case=="b08" else {"red":1.8,"resident":1.1,"helper":1.1,"dad":1.1}
# Repair failed owner routes first; test intact formations before shadow offsets.
# B08 uses the already surveyed ROAD076 chase area, not the failed bus-stop lane.
original_tracks={k:list(v) for k,v in tracks.items()}
if case=="b08":
    base=tracks["red"][0]
    tracks={k:[(x+363.49951-base[0],y-207.49994-base[1]) for x,y in v] for k,v in tracks.items()}
owner_candidates={}
for name,ps in tracks.items():
    candidates=[]
    for dx,dy in itertools.product((0,-2,2,-4,4,-6,6,-8,8),(0,-2,2,-4,4,-6,6)):
        qs=[(x+dx,y+dy) for x,y in ps]
        ok,reason=envelope(qs,1.5,5.4)
        if ok:
            candidates.append((abs(dx)+abs(dy),dx,dy,qs))
    owner_candidates[name]=sorted(candidates,key=lambda c:c[:3])
owner_solution=None
def choose_owners(keys,chosen,cost):
    global owner_solution
    if owner_solution is not None and cost>=owner_solution[0]:return
    if not keys:
        owner_solution=(cost,list(chosen));return
    k=keys[0]
    for c in owner_candidates[k]:
        if all(gap(c[3],other[3])>=3.5 for _,other in chosen):
            choose_owners(keys[1:],chosen+[(k,c)],cost+c[0])
choose_owners(sorted(tracks,key=lambda k:len(owner_candidates[k])),[],0)
owner_restage={}
if owner_solution is not None:
    tracks={k:c[3] for k,c in owner_solution[1]}
    owner_restage={k:{"delta":[tracks[k][0][0]-original_tracks[k][0][0],tracks[k][0][1]-original_tracks[k][0][1]],"points":[[x,y,floor(x,y)] for x,y in tracks[k]]} for k in tracks}

owner_checks={k:dict(zip(("ok","reason"),envelope(v,1.5,5.4))) for k,v in tracks.items()}
options={};counts={}
for owner,scale in scales.items():
    rad=2.5 if scale<1.5 else 4.0
    cand=[];reasons={}
    for dx,dy in itertools.product((0,-3,3,-5,5,-7,7,-9,9),(4,6,8,10,12,14,-4,-6,-8)):
        ps=[(x+dx,y+dy) for x,y in tracks[owner]]
        if any(gap(ps,q)<rad+1.65 for q in tracks.values()):reason="actor_gap"
        else:
            ok,reason=envelope(ps,rad,5.4*scale)
            if ok:cand.append(dict(offset=[dx,dy],radius=rad,track=ps,score=abs(dx)*2+abs(dy-6)))
        reasons[reason]=reasons.get(reason,0)+1
    options[owner]=sorted(cand,key=lambda x:x["score"]);counts[owner]=reasons
best=None;tried=0
def search(keys,chosen,score):
    global best,tried
    if best is not None and score>=best[0]:return
    if not keys:
        best=(score,list(chosen));return
    k=keys[0]
    for c in options[k]:
        tried+=1
        if all(gap(c["track"],v["track"])>=c["radius"]+v["radius"]+.15 for _,v in chosen):
            search(keys[1:],chosen+[(k,c)],score+c["score"])
search(sorted(options,key=lambda k:len(options[k])),[],0)
selected={} if best is None else {k:{"offset":v["offset"],"radius":v["radius"],"min_owner_gap":gap(v["track"],tracks[k]),"points":[[x,y,floor(x,y)] for x,y in v["track"]]} for k,v in best[1]}
light={}
if case=="b09":
    origins=((372.9338073730469,-256.41790771484375,4.106303691864014),(367.914794921875,-256.4075012207031,4.0716400146484375))
    for k,ps in tracks.items():
        rows=[]
        for i,(x,y) in enumerate(ps):
            g=floor(x,y)
            if g is not None:rows.append([i+1,*[sum(ray(o,(x,y,g+z)) for z in (1.,2.5,4.5)) for o in origins]])
        light[k]=rows
report=dict(case=case,frames=n,source_sha256=d["source_sha256"],native_sha256=h.hexdigest(),owner_checks=owner_checks,owner_pair_gaps={a+"|"+b:gap(tracks[a],tracks[b]) for a,b in itertools.combinations(tracks,2)},trial_counts=counts,combinations_tried=tried,selected=selected,light_los=light,owner_restage=owner_restage,owner_candidate_counts={k:len(v) for k,v in owner_candidates.items()},status="CANDIDATE_ONLY" if best and all(v["ok"] for v in owner_checks.values()) else "OWNER_OR_SHADOW_BLOCKED",scope="proxy geometry only; no posed mesh, animation, photometry or production approval")
(out/"GEOMETRY_RECEIPT.json").write_text(json.dumps(report,indent=2))
print(report["status"],counts)
