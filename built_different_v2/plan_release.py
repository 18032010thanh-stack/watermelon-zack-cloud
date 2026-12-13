"""BUILT DIFFERENT V2 release planner; refuses unapproved or mixed source.
Input benchmark rates must come from measured 1440x2560, 24-sample candidates.
"""
import argparse,json,hashlib,math,pathlib
p=argparse.ArgumentParser()
p.add_argument("--release",default="built_different_v2/full_release.json")
p.add_argument("--out",default="render_matrix.json")
p.add_argument("--budget",type=int,default=1200)
p.add_argument("--parallel",type=int,default=20)
a=p.parse_args()
root=pathlib.Path(".")
spec=json.loads((root/"built_different_v2/production_spec.json").read_text())
m=json.loads(pathlib.Path(a.release).read_text())
assert m["visual_qa"]=="PASS" and m["motion_qa"]=="PASS","Visual and motion approval required"
assert m["music_source_verified"] is True and m["width"]==1440 and m["height"]==2560 and m["samples"]==24
required=["built_different_v2/production_spec.json","built_different_v2/models.py","built_different_v2/render_scene.py","from_code_to_mars/native_scene_core.py"]
for f in required:
    assert m["source_hashes"][f]==hashlib.sha256((root/f).read_bytes()).hexdigest(),f
done=set()
for d in m.get("completed_ranges",[]):
    assert d["revision"]==m["approved_revision"] and d["verified"] is True
    for frame in range(d["start"],d["end"]):
        assert frame not in done
        done.add(frame)
expected=[f for s,x,y,*_ in spec["scenes"] for f in range(x,y)]
assert expected==list(range(1800))
jobs=[]
for scene,st,en,*_ in spec["scenes"]:
    data=m["scenes"][scene]
    assert data["artifact_id"]>0
    rate=float(data["seconds_per_frame_conservative"]);setup=float(data["setup_seconds"])
    assert rate>0 and setup>=0
    n=max(1,min(en-st,math.floor(max(rate,a.budget-setup-120)/rate)))
    pos=st
    while pos<en:
        if pos in done:pos+=1;continue
        end=pos+1
        while end<en and end-pos<n and end not in done:end+=1
        jobs.append({"scene":scene,"start":pos,"end":end,"key":f"{scene}_{pos:04d}_{end-1:04d}","estimated_seconds":math.ceil(setup+(end-pos)*rate+120)})
        pos=end
assert len(jobs)<=256,"Use larger budget or explicit waves; do not exceed GitHub matrix limit"
assigned=[i for j in jobs for i in range(j["start"],j["end"])]
assert len(assigned)==len(set(assigned)) and set(assigned)==set(expected)-done
jobs.sort(key=lambda x:(-x["estimated_seconds"],x["start"]))
loads=[0]*a.parallel
for j in jobs:loads[min(range(len(loads)),key=loads.__getitem__)]+=j["estimated_seconds"]
out={"matrix":{"include":jobs},"revision":m["approved_revision"],"remaining_frames":len(assigned),"verified_completed_frames":len(done),"estimated_runner_seconds":sum(x["estimated_seconds"] for x in jobs),"idealized_wall_seconds":max(loads),"parallel_limit":a.parallel,"note":"Measured estimate, not guaranteed runner availability or completion time."}
pathlib.Path(a.out).write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({k:v for k,v in out.items() if k!="matrix"},indent=2))
