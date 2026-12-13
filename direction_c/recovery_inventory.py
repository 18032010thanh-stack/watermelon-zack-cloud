"""Inventory exact R06 shards, deduplicate attempts and plan only missing ranges."""
import argparse,hashlib,json,math,pathlib,re,shutil,subprocess,sys
p=argparse.ArgumentParser()
p.add_argument("--root",required=True);p.add_argument("--out",required=True)
p.add_argument("--revision",required=True);p.add_argument("--sources",nargs="+",required=True)
p.add_argument("--plan",action="store_true")
a=p.parse_args()
root=pathlib.Path(a.root);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
entries={}
for m in sorted(root.rglob("shard_manifest.json")):
    try:
        d=json.loads(m.read_text());assert d["status"]=="C_SHARD_TECHNICAL_PASS"
        assert d["revision"]==a.revision and d["source_revision"] in a.sources
        start,end=d["start"],d["end"]
        assert isinstance(start,int) and isinstance(end,int) and 0<=start<end<=1800
        assert (d["width"],d["height"],d["fps"])==(1440,2560,30)
        assert [f["frame"] for f in d["frames"]]==list(range(start,end))
        assert d["video"]==f"C_{start:06d}_{end-1:06d}.mp4"
        v=m.parent/d["video"];assert v.is_file()
        assert hashlib.sha256(v.read_bytes()).hexdigest()==d["sha256"]
        n=max([int(x) for x in re.findall(r"ATTEMPT_(\d+)",str(m))]+[0])
        key=(start,end)
        if key not in entries or n>entries[key][0]:entries[key]=(n,m,v)
    except (AssertionError,KeyError,ValueError,TypeError,OSError) as exc:
        print("REJECT",m,str(exc),flush=True)
ranges=[];seen=set()
# The original 17 shards and all planned recoveries use nonoverlapping intervals.
for (s,e),(_,m,v) in sorted(entries.items()):
    if seen.intersection(range(s,e)):
        raise SystemExit("Overlapping verified intervals; stop rather than guess which to reuse.")
    seen.update(range(s,e));ranges.append([s,e])
    d=out/f"{s:06d}_{e-1:06d}";d.mkdir(exist_ok=True)
    shutil.copy2(m,d/"shard_manifest.json");shutil.copy2(v,d/v.name)
completed=out/"completed.json"
completed.write_text(json.dumps({"revision":a.revision,"ranges":ranges},indent=2))
print("REUSED_FRAMES",len(seen),"RANGES",ranges,flush=True)
if a.plan:
    subprocess.run([sys.executable,"direction_c/plan_full.py","--release","direction_c/full-release.json","--completed",str(completed),"--out","recovery_matrix.json","--runners","6","--job-budget","900"],check=True)
    plan=json.loads(pathlib.Path("recovery_matrix.json").read_text())
    jobs=plan["matrix"]["include"];groups=[[] for _ in range(min(6,len(jobs)))];loads=[0]*len(groups)
    for j in jobs:
        idx=min(range(len(groups)),key=loads.__getitem__)
        groups[idx].append(j);loads[idx]+=j["seconds"]
    matrix={"include":[{"group":str(i),"ranges":json.dumps(g,separators=(",",":"))} for i,g in enumerate(groups)]}
    pathlib.Path("recovery_groups.json").write_text(json.dumps(matrix,indent=2))
    import os
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        f.write("matrix="+json.dumps(matrix,separators=(",",":"))+"\n")
        f.write("has_missing="+("yes" if jobs else "no")+"\n")
    print("RECOVERY_GROUPS",len(groups),"MISSING",plan["remaining_frames"],"ESTIMATED_LOADS",loads,flush=True)
