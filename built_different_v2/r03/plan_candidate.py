"""R03 production-candidate planner, not a final-release approval.
Validate the actual benchmark artifacts against checked-out baseline code and
asset hashes. Use measured times, preserve quality, and require exact coverage.
The candidate renderer is separately frozen; final visual/audio QA is pending.
"""
import argparse,hashlib,io,json,math,os,pathlib,struct,subprocess,zipfile
p=argparse.ArgumentParser()
p.add_argument("--request",default="built_different_v2/r03/production_candidate.json")
p.add_argument("--out",default="render_matrix.json")
p.add_argument("--parallel",type=int,default=20)
p.add_argument("--budget",type=int,default=1800)
p.add_argument("--evidence-dir",help="Optional local copies of exact artifact ZIPs")
a=p.parse_args()
root=pathlib.Path(".")
req=json.loads(pathlib.Path(a.request).read_text())
assert req["status"]=="GO_FULL_PRODUCTION_CANDIDATE_NOT_FINAL"
assert req["preproduction_review"]=="14_SCENES_VISUALLY_REVIEWED_5_CONTIGUOUS_MOTION_CLIPS_REVIEWED"
assert req["final_approved"] is False
assert (req["width"],req["height"],req["fps"],req["samples"],req["frames"])==(1440,2560,30,24,1800)
assert req["music_sha256"]=="4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa"
spec=json.loads((root/"built_different_v2/production_spec.json").read_text())
assert [f for s,x,y,*_ in spec["scenes"] for f in range(x,y)]==list(range(1800))
common=["built_different_v2/production_spec.json","built_different_v2/models.py","from_code_to_mars/native_scene_core.py","built_different_v2/r03/render_scene.py","built_different_v2/r03/stickman.py","built_different_v2/r03/launch_vfx.py"]
adapter="built_different_v2/r03/approved_vehicle.py"
entry="built_different_v2/r03/render_scene_production.py"
extra=["built_different_v2/r03/collect_bundles.py","built_different_v2/r03/encode_shard.py","built_different_v2/r03/assemble_verified.py"]
hashes={f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in common+[adapter,entry]+extra}
assert all(hashes[f]==h for f,h in req["baseline_hashes"].items())
assert set(req["baseline_hashes"])==set(common+[adapter])
assert subprocess.check_output(["git","hash-object",entry],text=True).strip()==req["production_entry_blob"]
compile((root/entry).read_text(),entry,"exec")
bundle_request=json.loads((root/"built_different_v2/r03/vehicle_benchmark_request.json").read_text())
assert req["asset_bundles"]==bundle_request["asset_bundles"]
groups={"BD01":"roadster","BD04":"roadster","BD05":"roadster","BD10":"modern","BD14":"roadster"}
kinds={"roadster":{"Roadster"},"modern":{"Model S","Model 3","Cybertruck"}}
assert set(req["asset_bundles"])==set.union(*kinds.values())
repo="18032010thanh-stack/watermelon-zack-cloud"
def get_artifact(rec):
    aid=int(rec["artifact_id"]);rid=int(rec["run_id"])
    if a.evidence_dir:
        data=(pathlib.Path(a.evidence_dir)/f"github-actions-artifact-{aid}.zip").read_bytes()
    else:
        meta=json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/actions/artifacts/{aid}"]))
        assert meta["id"]==aid and meta["workflow_run"]["id"]==rid and not meta["expired"]
        assert meta["name"]==rec["artifact_name"],(aid,"artifact name")
        data=subprocess.check_output(["gh","api",f"repos/{repo}/actions/artifacts/{aid}/zip"])
    return zipfile.ZipFile(io.BytesIO(data))
def verify_source(d,scene):
    group=groups.get(scene,"none")
    for f in common+([adapter] if group!="none" else []):
        old=d["source_hashes"][f]
        if hashes[f]==old:continue
        if f==adapter and group=="roadster":
            # Only the exact added stationary Cybertruck branch differs.
            src=(root/f).read_text()
            i=src.index("        self.stage_origin=self.root.location.copy()")
            j=src.index("        # Car tracking views",i)
            k=src.index("        # Cybertruck's imported tire tread")
            l=src.index("        # Positive travelled stage distance",k)
            assert hashlib.sha256((src[:i]+src[j:k]+src[l:]).encode()).hexdigest()==old
        else:raise AssertionError((scene,f,"benchmark source mismatch"))
    if group!="none":
        assert d["bundle_hashes"]=={k:req["asset_bundles"][k]["sha256"] for k in kinds[group]}
def check_png(data,w,h,sha):
    assert data[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",data[16:24])==(w,h)
    assert hashlib.sha256(data).hexdigest()==sha
by_scene={x[0]:x for x in spec["scenes"]}
assert set(req["benchmarks"])==set(by_scene)
rates={};setup={};evidence={}
for scene,rec in sorted(req["benchmarks"].items()):
    with get_artifact(rec) as z:
        d=json.loads(z.read("receipt.json"))
        assert d["scene"]==scene and d["mode"]=="benchmark" and d["technical_gate"]=="PASS"
        assert (d["width"],d["height"],d["fps"],d["samples"])==(1440,2560,30,24)
        verify_source(d,scene)
        fs=d["frames"]
        assert [f["frame"] for f in fs]==rec["frames"]
        assert all(by_scene[scene][1]<=f["frame"]<by_scene[scene][2] for f in fs)
        for f in fs:check_png(z.read(f["file"]),1440,2560,f["sha256"])
        measured=[float(f["render_seconds"]) for f in fs]
        assert measured and min(measured)>0
        rates[scene]=max(measured)*1.23
        setup[scene]=float(d["setup_seconds"])+60
        evidence[scene]={"benchmark_artifact_id":rec["artifact_id"],"frames":rec["frames"],"measured_seconds":measured,"setup_seconds":d["setup_seconds"],"source_revision":d["source_revision"],"review":rec["review"]}
assert set(req["motion"])=={"BD05","BD08","BD09","BD10","BD11"}
for scene,rec in sorted(req["motion"].items()):
    with get_artifact(rec) as z:
        d=json.loads(z.read("receipt.json"))
        assert d["scene"]==scene and d["mode"]=="motion" and d["technical_gate"]=="PASS"
        assert (d["width"],d["height"],d["fps"],d["samples"])==(360,640,30,8)
        verify_source(d,scene)
        f=d["frames"];assert len(f)==30 and [x["frame"] for x in f]==list(range(f[0]["frame"],f[0]["frame"]+30))
        for x in [f[0],f[15],f[-1]]:check_png(z.read(x["file"]),360,640,x["sha256"])
        assert len([n for n in z.namelist() if n.endswith(".mp4")])==1
        evidence[scene]["motion_artifact_id"]=rec["artifact_id"]
identity={"sources":hashes,"assets":{k:v["sha256"] for k,v in req["asset_bundles"].items()},"width":1440,"height":2560,"fps":30,"samples":24}
revision="R03-CANDIDATE-"+hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:20]
# The early-risk intervals are actual production shards, not a duplicate
# low-resolution render. Keep the matrix ordered so the high-risk intervals
# are eligible for the first runners. All ranges are disjoint.
risk_frames={"BD01":45,"BD04":465,"BD05":610,"BD06":809,"BD08":900,"BD09":1235,"BD10":1305,"BD11":1450,"BD13":1680}
jobs=[]
for scene,start,end,*_ in spec["scenes"]:
    rate=rates[scene];cost=setup[scene]+180
    count=max(1,min(end-start,math.floor(max(rate,a.budget-cost)/rate)))
    group=groups.get(scene,"none")
    rf=risk_frames.get(scene)
    def append(st,en,risk=False):
        if st>=en:return
        jobs.append({"scene":scene,"start":st,"end":en,"key":f"{scene}_{st:04d}_{en-1:04d}","asset_group":group,"early_risk":risk,"estimated_seconds":math.ceil(cost+(en-st)*rate)})
    def fill(st,en):
        while st<en:
            stop=min(en,st+count);append(st,stop);st=stop
    if rf is not None:
        rs=max(start,min(end-count,rf-count//2));re=min(end,rs+count)
        fill(start,rs);append(rs,re,True);fill(re,end)
    else:fill(start,end)
assert len(jobs)<=256,("Matrix job limit exceeded",len(jobs))
assigned=[f for j in jobs for f in range(j["start"],j["end"])]
assert len(assigned)==1800 and sorted(assigned)==list(range(1800))
jobs.sort(key=lambda j:(not j["early_risk"],-j["estimated_seconds"],j["start"]))
loads=[0]*a.parallel
for j in jobs:loads[min(range(len(loads)),key=loads.__getitem__)]+=j["estimated_seconds"]
o={"status":"PRODUCTION_CANDIDATE_NOT_FINAL","revision":revision,"matrix":{"include":jobs},"remaining_frames":1800,"completed_frames":0,"parallel_limit":a.parallel,"estimated_runner_seconds":sum(j["estimated_seconds"] for j in jobs),"idealized_wall_seconds":max(loads),"source_hashes":hashes,"evidence":evidence,"note":"Current reviewed baseline, documented scoped candidate corrections; final 1800-frame playback and music QA not yet performed."}
pathlib.Path(a.out).write_text(json.dumps(o,indent=2)+"\n")
print(json.dumps({k:v for k,v in o.items() if k not in ("matrix","evidence","source_hashes")},indent=2))
print("exact frame coverage:",len(assigned),"shards:",len(jobs),"early risk shards:",sum(j["early_risk"] for j in jobs))
