"""Plan measured-cost full-resolution shards, never mix revisions.
Release inputs must be reviewed after actual style and motion tests.
"""
import argparse,hashlib,json,math,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument("--release",required=True);p.add_argument("--out",default="render_matrix.json");p.add_argument("--completed");p.add_argument("--runners",type=int,default=20);p.add_argument("--job-budget",type=int,default=900);a=p.parse_args()
base=pathlib.Path(__file__).resolve().parent
s=json.loads((base/"production_spec.json").read_text());m=json.loads(pathlib.Path(a.release).read_text())
assert m["status"]=="C_RELEASE_APPROVED" and m["visual_qa"]==m["motion_qa"]=="PASS"
assert m["width"]==1440 and m["height"]==2560 and m["music_source_verified"]
for name,expected in m["source_blobs"].items():
    path=base.parent/name
    assert subprocess.check_output(["git","hash-object",str(path)],text=True).strip()==expected,name
assert all(k in m["source_blobs"] for k in ["direction_c/canvas.py","direction_c/renderer.py","direction_c/production.py","direction_c/production_spec.json","shredder/tools/region_bake.cpp","shredder/render/render_mesh.py"])
done=set()
if a.completed:
    d=json.loads(pathlib.Path(a.completed).read_text());assert d["revision"]==m["revision"]
    for start,end in d["ranges"]:
        assert 0<=start<end<=1800 and not done.intersection(range(start,end))
        done.update(range(start,end))
allf=[f for x in s["timeline"] for f in range(x["start"],x["end"])];assert allf==list(range(1800))
jobs=[]
for segment in s["timeline"]:
    start,end=segment["start"],segment["end"]
    rate=float(m["seconds_per_frame"][segment["id"]]);setup=float(m["setup_seconds"])
    assert rate>0 and setup>=0
    n=max(1,min(180,math.floor((a.job_budget-setup-90)/rate)))
    i=start
    while i<end:
        if i in done:i+=1;continue
        j=i+1
        while j<end and j-i<n and j not in done:j+=1
        jobs.append({"start":i,"end":j,"key":f"{i:06d}_{j-1:06d}","seconds":round(setup+(j-i)*rate+90)})
        i=j
assigned=[f for j in jobs for f in range(j["start"],j["end"])]
assert sorted(assigned)==sorted(set(range(1800))-done) and len(jobs)<=256
jobs.sort(key=lambda x:(-x["seconds"],x["start"]))
loads=[0]*a.runners
for j in jobs:loads[min(range(len(loads)),key=loads.__getitem__)]+=j["seconds"]
out={"matrix":{"include":jobs},"max_parallel":a.runners,"revision":m["revision"],"remaining_frames":len(assigned),"completed_frames":len(done),"idealized_wall_seconds":max(loads),"estimated_runner_seconds":sum(loads)}
pathlib.Path(a.out).write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({k:v for k,v in out.items() if k!="matrix"},indent=2))
