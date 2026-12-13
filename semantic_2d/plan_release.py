"""Plan measured-cost native semantic rendering. Gate full release on real review."""
import argparse,hashlib,json,math,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument("--release",required=True);p.add_argument("--out",default="render_matrix.json");p.add_argument("--completed");p.add_argument("--parallel",type=int,default=20);p.add_argument("--budget",type=int,default=1500);a=p.parse_args()
base=pathlib.Path(__file__).resolve().parent
s=json.loads((base/"production_spec.json").read_text());r=json.loads(pathlib.Path(a.release).read_text())
assert r["status"]=="SEMANTIC_RELEASE_APPROVED" and r["visual_qa"]==r["motion_qa"]=="PASS"
assert r["width"]==1440 and r["height"]==2560 and r["fps"]==30 and r["frames"]==1800 and r["music_source_verified"]
assert r["native_artifacts"] and r["motion_artifacts"]
assert r["samples"]>=12
for n,h in r["source_blobs"].items():
    assert subprocess.check_output(["git","hash-object",str(base.parent/n)],text=True).strip()==h,n
assert all("semantic_2d/"+n in r["source_blobs"] for n in ("planar.py","story.py","render.py","production_spec.json","encode_shard.py","assemble.py"))
done=set()
if a.completed:
    d=json.loads(pathlib.Path(a.completed).read_text());assert d["revision"]==r["revision"]
    for st,en in d["ranges"]:
        assert 0<=st<en<=1800 and not done.intersection(range(st,en));done.update(range(st,en))
jobs=[]
for q in s["timeline"]:
    st,en=q["start"],q["end"];rate=float(r["seconds_per_frame"][q["id"]]);setup=float(r["setup_seconds"])
    assert rate>0 and setup>=0
    chunk=max(1,min(150,int((a.budget-setup-100)/rate)))
    f=st
    while f<en:
        if f in done:f+=1;continue
        e=f+1
        while e<en and e-f<chunk and e not in done:e+=1
        jobs.append({"scene":q["id"],"start":f,"end":e,"key":f"{f:06d}_{e-1:06d}","seconds":round(setup+(e-f)*rate+100)})
        f=e
assigned=[f for j in jobs for f in range(j["start"],j["end"])]
assert sorted(assigned)==sorted(set(range(1800))-done) and len(jobs)<=256
jobs.sort(key=lambda x:(-x["seconds"],x["start"]))
o={"matrix":{"include":jobs},"revision":r["revision"],"samples":r["samples"],"remaining_frames":len(assigned),"completed_frames":len(done),"parallel":a.parallel,"estimated_runner_seconds":sum(x["seconds"] for x in jobs)}
pathlib.Path(a.out).write_text(json.dumps(o,indent=2)+"\n");print({k:v for k,v in o.items() if k!="matrix"})
