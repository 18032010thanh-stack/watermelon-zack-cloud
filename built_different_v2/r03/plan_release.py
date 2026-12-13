"""R03 final release planner. No render without real evidence and exact source.
All ranges are half-open. Asset approval is separately checked by collect_bundles.
"""
import argparse,json,hashlib,math,pathlib
p=argparse.ArgumentParser();p.add_argument("--release",default="built_different_v2/r03/full_release.json");p.add_argument("--out",default="render_matrix.json");p.add_argument("--parallel",type=int,default=20);p.add_argument("--budget",type=int,default=1800);a=p.parse_args()
m=json.loads(pathlib.Path(a.release).read_text());root=pathlib.Path(".")
spec=json.loads((root/"built_different_v2/production_spec.json").read_text())
assert m["visual_qa"]=="PASS" and m["motion_qa"]=="PASS","Actual visual and motion gates must pass"
assert m["music_source_verified"] is True and m["music_sha256"]=="4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa"
assert (m["width"],m["height"],m["fps"],m["samples"],m["frames"])==(1440,2560,30,24,1800)
common=["built_different_v2/production_spec.json","built_different_v2/models.py","from_code_to_mars/native_scene_core.py","built_different_v2/r03/render_scene.py","built_different_v2/r03/stickman.py","built_different_v2/r03/launch_vfx.py"]
car_module="built_different_v2/r03/approved_vehicle.py"
for f in common+[car_module]:
    assert m["source_hashes"][f]==hashlib.sha256((root/f).read_bytes()).hexdigest(),f
groups={"BD01":"roadster","BD04":"roadster","BD05":"roadster","BD10":"modern","BD14":"roadster"}
kinds={"roadster":{"Roadster"},"modern":{"Model S","Model 3","Cybertruck"}}
assert set(m["asset_bundles"])==set.union(*kinds.values())
for kind,d in m["asset_bundles"].items():
    assert all(d[k]=="PASS" for k in ("visual_qa","provenance_qa","rights_qa","wheel_qa","import_qa")),kind
    assert int(d["artifact_id"])>0 and d["evidence_artifacts"]
identity={"sources":m["source_hashes"],"assets":{k:v["sha256"] for k,v in m["asset_bundles"].items()},"width":1440,"height":2560,"fps":30,"samples":24}
revision="R03-"+hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:20]
assert m["approved_revision"]==revision,("Revision identity mismatch",revision)
assert [f for s,x,y,*_ in spec["scenes"] for f in range(x,y)]==list(range(1800))
assert set(m["scenes"])=={s[0] for s in spec["scenes"]}
done=set()
for d in m.get("completed_ranges",[]):
    assert d["revision"]==revision and d["verified"] is True
    for frame in range(d["start"],d["end"]):
        assert frame not in done and 0<=frame<1800
        done.add(frame)
jobs=[]
for scene,start,end,*_ in spec["scenes"]:
    d=m["scenes"][scene];group=groups.get(scene,"none")
    assert d["visual_qa"]=="PASS" and d["motion_qa"]=="PASS"
    assert int(d["benchmark_artifact_id"])>0 and int(d["benchmark_run_id"])>0
    assert d["motion_evidence_artifacts"],scene
    assert d["benchmark_width"]==1440 and d["benchmark_height"]==2560 and d["benchmark_samples"]==24
    required=common+([car_module] if group!="none" else [])
    for f in required:
        old=d["benchmark_source_hashes"][f]
        current=m["source_hashes"][f]
        if old==current:continue
        # Only the exact added Cybertruck stationary branch is irrelevant to
        # Roadster-only shots. Reconstruct the earlier source bytes to prove
        # no other adapter changes were hidden under a waiver.
        if f==car_module and group=="roadster":
            src=(root/f).read_text()
            i=src.index("        self.stage_origin=self.root.location.copy()")
            j=src.index("        # Car tracking views",i)
            k=src.index("        # Cybertruck's imported tire tread")
            l=src.index("        # Positive travelled stage distance",k)
            reconstructed=src[:i]+src[j:k]+src[l:]
            assert hashlib.sha256(reconstructed.encode()).hexdigest()==old,(scene,"non-equivalent Roadster source")
            continue
        raise AssertionError((scene,f,"benchmark source mismatch"))
    if group!="none":
        assert d["benchmark_bundle_hashes"]=={k:m["asset_bundles"][k]["sha256"] for k in kinds[group]}
    measurements=[float(x) for x in d["measured_seconds"]]
    assert measurements and min(measurements)>0
    rate=max(measurements)*1.23
    setup=max(0,float(d["setup_seconds"]))+60
    n=max(1,min(end-start,math.floor(max(rate,a.budget-setup-180)/rate)))
    pos=start
    while pos<end:
        if pos in done:pos+=1;continue
        stop=pos+1
        while stop<end and stop-pos<n and stop not in done:stop+=1
        jobs.append({"scene":scene,"start":pos,"end":stop,"key":f"{scene}_{pos:04d}_{stop-1:04d}","asset_group":group,"estimated_seconds":math.ceil(setup+(stop-pos)*rate+180)})
        pos=stop
assert len(jobs)<=256,("Matrix job limit exceeded",len(jobs))
assigned=[f for j in jobs for f in range(j["start"],j["end"])]
assert len(assigned)==len(set(assigned)) and set(assigned)==set(range(1800))-done
jobs.sort(key=lambda x:(-x["estimated_seconds"],x["start"]))
loads=[0]*a.parallel
for j in jobs:loads[min(range(len(loads)),key=loads.__getitem__)]+=j["estimated_seconds"]
o={"revision":revision,"matrix":{"include":jobs},"remaining_frames":len(assigned),"completed_frames":len(done),"estimated_runner_seconds":sum(x["estimated_seconds"] for x in jobs),"idealized_wall_seconds":max(loads),"parallel_limit":a.parallel,"note":"Measured conservative scheduling estimates; actual GitHub capacity and render time may vary."}
pathlib.Path(a.out).write_text(json.dumps(o,indent=2)+"\n")
print(json.dumps({k:v for k,v in o.items() if k!="matrix"},indent=2))
