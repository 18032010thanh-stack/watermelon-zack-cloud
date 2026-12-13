"""Fetch already-prepared candidate bundles by reviewed GitHub artifact ID.
For production, promote only evidence-approved, hash-matched entries.
For benchmark mode, preserve candidate labels. Never re-download Sketchfab
from a render shard. GitHub token is scoped to Actions read.
"""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,tempfile,zipfile
p=argparse.ArgumentParser();p.add_argument("--request",required=True);p.add_argument("--out",default="bundle_groups");p.add_argument("--mode",choices=["benchmark","release"],required=True);a=p.parse_args()
req=json.loads(pathlib.Path(a.request).read_text())
out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
repo="18032010thanh-stack/watermelon-zack-cloud"
groups={"roadster":{"Roadster"},"modern":{"Model S","Model 3","Cybertruck"}}
records=req["asset_bundles"]
assert set(records)==set.union(*groups.values())
for group,kinds in groups.items():
    target=out/group;target.mkdir(exist_ok=True)
    manifest={"status":"CANDIDATE_QA_ONLY_NOT_RELEASED" if a.mode=="benchmark" else "REVIEWED_R03_RELEASE_ASSETS","vehicles":{}}
    credits=[]
    for kind in sorted(kinds):
        rec=records[kind];aid=int(rec["artifact_id"]);rid=int(rec["run_id"]);assert aid>0 and rid>0
        meta=json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/actions/artifacts/{aid}"]))
        assert meta["id"]==aid and meta["name"]==rec["artifact_name"] and meta["workflow_run"]["id"]==rid
        assert not meta["expired"],(kind,"artifact expired")
        with tempfile.TemporaryDirectory() as tmp:
            z=pathlib.Path(tmp)/"asset.zip"
            with z.open("wb") as f:subprocess.run(["gh","api",f"repos/{repo}/actions/artifacts/{aid}/zip"],stdout=f,check=True)
            with zipfile.ZipFile(z) as arc:
                m=json.loads(arc.read("manifest.json"))
                assert set(m["vehicles"])=={kind}
                d=m["vehicles"][kind]
                assert d["status"]=="CANDIDATE_BUNDLE_QA_ONLY" and d["public_artifact_redistribution"] is True
                assert d["sha256"]==rec["sha256"] and d["download_sha256"]==rec["source_sha256"]
                name=pathlib.Path(d["blend"]).name
                assert name==d["blend"] and name.endswith(".blend")
                data=arc.read(name)
                assert hashlib.sha256(data).hexdigest()==rec["sha256"]
                (target/name).write_bytes(data)
                credits.append(arc.read("CREDITS.txt").decode())
            if a.mode=="release":
                required=["visual_qa","provenance_qa","rights_qa","wheel_qa","import_qa"]
                assert all(rec.get(k)=="PASS" for k in required),f"{kind}: unapproved release asset"
                assert rec["evidence_artifacts"] and all(int(i)>0 for i in rec["evidence_artifacts"])
                d.update({k:"PASS" for k in required})
                d["status"]="ASSET_READY";d["release_evidence_artifacts"]=rec["evidence_artifacts"]
            manifest["vehicles"][kind]=d
    (target/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    (target/"CREDITS.txt").write_text("\n\n".join(credits))
    print(group,"verified bundles:",sorted(manifest["vehicles"]))
