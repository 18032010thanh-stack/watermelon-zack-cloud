import json, os, pathlib, hashlib, sys

MODE=os.environ["MODE"]
PREV={"stills":"baseline","sheet":"stills","bench":"sheet","preview":"bench","final":"preview","accept":"final"}
REQUIRED={
 "stills":["style","technical"],
 "sheet":["science","logic","clarity","aesthetics","style"],
 "bench":["logic","clarity","aesthetics","style"],
 "preview":["technical"],
 "final":["science","logic","clarity","aesthetics","style","motion_audio","technical"],
 "accept":["science","logic","clarity","aesthetics","style","motion_audio","technical"],
}
p=pathlib.Path
if MODE=="baseline":
 sys.exit(0)
review=json.loads(os.environ["REVIEW_JSON"])
run=json.loads(p("/tmp/prior-run.json").read_text())
assert run["conclusion"]=="success", "Previous run unsuccessful"
assert run["path"].split("@")[0]==".github/workflows/quality-loop.yml", "Wrong workflow"
if MODE!="stills":
 assert run["head_sha"]==os.environ["VERIFIED_SOURCE_SHA"], "Production source continuity not verified"
assert str(run["id"])==os.environ["PREVIOUS_RUN"]
assert isinstance(review.get("reviewer"),str) and review["reviewer"].strip()
assert isinstance(review.get("evidence"),str) and review["evidence"].strip()
assert isinstance(review.get("open_material_issues"),list)
assert isinstance(review.get("improvement_decision"),str) and review["improvement_decision"].strip()
review["reviewed_run"]=run["id"]
review["next_stage"]=MODE
review["candidate_commit"]=os.environ["GITHUB_SHA"]
p("out").mkdir(exist_ok=True)
p("out/review-"+MODE+".json").write_text(json.dumps(review,indent=2))
prior=json.loads(p("stage-manifest.json").read_text())
assert prior["stage"]==PREV[MODE], "Wrong preceding stage"
if MODE!="stills":
 assert prior["commit"]==run["head_sha"]
else:
 # Baseline may be from an earlier commit only if both original archives match.
 assert prior["archive_sha256"]=={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(p("..").glob("watermelon_v2_part*.zip"))}
assert review.get("verdict")=="pass", "Rejected: fix defects and restart"
assert not review["open_material_issues"], "Open material defects: fix before continuing"
for key in REQUIRED[MODE]:
 value=review.get("checks",{}).get(key,"")
 assert isinstance(value,str) and value.startswith("PASS: ") and len(value.strip())>6, "Missing evidence for "+key
if MODE in ("final","accept"):
 assert review.get("user_approved") is True, "User approval required"
if MODE=="accept":
 for name,digest in prior["sha256"].items():
  assert hashlib.sha256(p(name).read_bytes()).hexdigest()==digest, "Final evidence changed: "+name
 p("out/ACCEPTED.json").write_text(json.dumps(review,indent=2))
 print("FINAL ACCEPTANCE RECORDED; scope: opening pilot")
else:
 print("Review authorized:",MODE)
