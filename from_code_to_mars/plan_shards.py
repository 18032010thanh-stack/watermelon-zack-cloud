"""Budget-aware deterministic shard planner. No render or GitHub mutation.
Inputs must come from approved, measured production-resolution benchmarks.
Each shard stays within one scene and never re-renders verified completed ranges.
"""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--spec",default="from_code_to_mars/production_spec.json")
p.add_argument("--measurements",required=True,help="JSON with width,height,approved_revision and scenes:{SCxx:{seconds_per_frame_p90,setup_seconds,source}}")
p.add_argument("--completed",help="Optional JSON of verified [start,end) ranges from matching revision")
p.add_argument("--out",default="render_matrix.json")
p.add_argument("--budget-seconds",type=int,default=1200)
p.add_argument("--runners",type=int,default=20)
a=p.parse_args()
spec=json.loads(Path(a.spec).read_text())
m=json.loads(Path(a.measurements).read_text())
assert (m["width"],m["height"])==(spec["width"],spec["height"]),"Require actual final-resolution measurements"
assert m.get("approved_revision"),"Explicit approved source revision required"
assert m.get("visual_qa")=="PASS" and m.get("motion_qa")=="PASS", "Release blocked until image and motion QA pass"
assert m.get("samples")==24, "Final benchmark must use the approved nominal samples"
assert a.runners>=1 and a.budget_seconds>=120
done=set()
if a.completed:
    old=json.loads(Path(a.completed).read_text())
    assert old["approved_revision"]==m["approved_revision"],"Never reuse a different revision"
    for s,e in old["verified_ranges"]:
        assert 0<=s<e<=spec["frames"]
        for f in range(s,e):
            assert f not in done,"Duplicate verified frame"
            done.add(f)
jobs=[];expected=set();total=0
for scene,start,end,*_ in spec["scenes"]:
    assert 0<=start<end<=spec["frames"]
    for f in range(start,end):
        assert f not in expected,"Overlapping scene"
        expected.add(f)
    info=m["scenes"][scene]
    rate=float(info["seconds_per_frame_p90"]);setup=float(info["setup_seconds"])
    assert rate>0 and setup>=0 and info.get("source")
    # reserve a fixed safety allowance for encode, upload and variance.
    budget=max(rate,a.budget_seconds-setup-120)
    n=max(1,min(end-start,math.floor(budget/rate)))
    script=("office_scenes.py" if scene in ("SC01","SC02","SC03") else "sc06_r04.py" if scene=="SC06" else "industry_scenes.py")
    pos=start
    while pos<end:
        if pos in done:
            pos+=1;continue
        stop=pos+1
        while stop<end and stop-pos<n and stop not in done:stop+=1
        est=setup+(stop-pos)*rate+120
        jobs.append({"scene":scene,"start":pos,"end":stop,"script":script,"estimated_seconds":round(est),"revision":m["approved_revision"],"key":f"{scene}_{pos:04d}_{stop-1:04d}"})
        total+=est;pos=stop
assert expected==set(range(spec["frames"])),"Timeline must cover all frames exactly once"
assigned=[f for job in jobs for f in range(job["start"],job["end"])]
assert len(assigned)==len(set(assigned)) and set(assigned)==expected-done
# Longest-first reduces the tail from expensive FX; keep GitHub matrix <=256 jobs.
jobs.sort(key=lambda j:(-j["estimated_seconds"],j["start"]))
if len(jobs)>256:
    raise SystemExit("Matrix exceeds 256 jobs: increase budget or separate into independently verified waves")
# Simulate scheduling on the chosen cap, not a guarantee of available hosted runners.
loads=[0]*a.runners
for job in jobs:
    k=min(range(a.runners),key=loads.__getitem__);loads[k]+=job["estimated_seconds"]
out={"approved_revision":m["approved_revision"],"max_parallel":a.runners,"matrix":{"include":jobs},"verified_completed_frames":len(done),"remaining_frames":len(assigned),"estimated_runner_seconds":round(total),"idealized_makespan_seconds":max(loads),"note":"Estimates from benchmark; GitHub availability, cache, retries and visual QA may change wall-clock time."}
Path(a.out).write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({k:v for k,v in out.items() if k!="matrix"},indent=2))
