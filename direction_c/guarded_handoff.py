"""One guarded handoff, only after a real alternate runner passes R06 image QA.
Never cancel another project, cancel a running render, or render concurrently.
"""
import argparse,json,os,sys,time,urllib.request
REPO="18032010thanh-stack/watermelon-zack-cloud"
OLD=49164655961
OLD_SHA="84ff145a409f7c831f695fb20ac6cce03ef51406"
BRANCH="elon-falcon1-direction-c-20261214"
p=argparse.ArgumentParser()
p.add_argument("phase",choices=["check","commit"])
a=p.parse_args()
assert os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]=="refs/heads/"+BRANCH
assert int(os.environ["GITHUB_RUN_ID"])!=OLD
def api(path,method="GET"):
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+path,
        data=b"" if method=="POST" else None,method=method,
        headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req,timeout=20) as response:
        raw=response.read()
        return json.loads(raw) if raw else None
def state():
    run=api(f"/actions/runs/{OLD}")
    assert run["head_sha"]==OLD_SHA and run["head_branch"]==BRANCH
    jobs=api(f"/actions/runs/{OLD}/jobs?filter=latest&per_page=100")["jobs"]
    renders=[j for j in jobs if j["name"].startswith("render (")]
    queued=(run["status"]=="queued" and len(renders)==17 and all(j["status"]=="queued" and not j.get("runner_name") for j in renders))
    recover=(run["status"]=="completed" and run["conclusion"]!="success")
    print("ORIGINAL_STATUS",run["status"],run["conclusion"],"queued_render",sum(j["status"]=="queued" for j in renders),flush=True)
    return run,queued,recover
def output(key,value):
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write(f"{key}={value}\n")
run,queued,recover=state()
if a.phase=="check":
    output("candidate","yes" if queued or recover else "no")
    sys.exit(0)
# This phase is called only after the verified native-resolution probe succeeds.
if not (queued or recover):
    output("go","no");output("has_old","no")
    print("Original has progressed or succeeded; preserve it.")
    sys.exit(0)
if queued:
    # Re-read state immediately before requesting cancellation.
    run,queued,recover=state()
    if not queued and not recover:
        output("go","no");output("has_old","no");sys.exit(0)
    if queued:
        api(f"/actions/runs/{OLD}/cancel","POST")
        for _ in range(18):
            time.sleep(5)
            run,_,recover=state()
            if run["status"]=="completed":break
        if run["status"]!="completed":
            raise SystemExit("Original has not stopped. Refuse to render overlapping frames.")
if run["status"]!="completed" or run["conclusion"]=="success":
    output("go","no");output("has_old","no");sys.exit(0)
items=api(f"/actions/runs/{OLD}/artifacts?per_page=100")["artifacts"]
count=sum(not x["expired"] and x["name"].startswith("C_FULL_SHARD_") for x in items)
output("go","yes");output("has_old","yes" if count else "no")
print("SAFE_HANDOFF_OR_TERMINAL_RECOVERY",count,"old shards")
