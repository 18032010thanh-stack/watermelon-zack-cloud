"""Recover existing verified GitHub render artifacts with bounded API usage.
No rendering, no token persistence, no concurrent request burst. Respect the
server's Retry-After and rate-limit reset; stop after bounded retries.
"""
import argparse,concurrent.futures,email.utils,hashlib,io,json,os,pathlib,re,threading,time,urllib.error,urllib.parse,urllib.request,zipfile
p=argparse.ArgumentParser()
p.add_argument("--run",required=True,type=int)
p.add_argument("--kind",required=True,choices=["base","replacement","speech"])
p.add_argument("--out",required=True)
a=p.parse_args()
repo="18032010thanh-stack/watermelon-zack-cloud"
api=f"https://api.github.com/repos/{repo}"
token=os.environ.get("GH_TOKEN")
assert token,"Actions read token required"
configs={
 "base":(49164556329,212,r"BUILT_R03_CANDIDATE_SHARD_BD\d\d_\d{4}_\d{4}_ATTEMPT_1"),
 "replacement":(49166889967,15,r"BUILT_R04_BD02_SHARD_BD02_\d{4}_\d{4}_ATTEMPT_1"),
 "speech":(49167980457,5,r"BUILT_R04_SPEECH_BD\d\d_ATTEMPT_1"),
}
run,expected,pattern=configs[a.kind]
assert a.run==run
out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
api_opener=urllib.request.build_opener(NoRedirect())
lock=threading.Lock()
next_request=0.0
blocked_until=0.0
def throttle():
    global next_request
    while True:
        with lock:
            now=time.monotonic()
            target=max(next_request,blocked_until)
            if now>=target:
                next_request=now+.60
                return
            delay=target-now
        time.sleep(min(delay,2.0))
def cooldown(seconds):
    global blocked_until
    if seconds>600:
        raise RuntimeError("GitHub requested more than ten minutes of cooldown; stop rather than bypass its rate limit")
    with lock:blocked_until=max(blocked_until,time.monotonic()+seconds)
def retry_after(headers,default):
    value=headers.get("Retry-After")
    if value:
        try:return max(default,float(value))
        except ValueError:
            try:return max(default,email.utils.parsedate_to_datetime(value).timestamp()-time.time())
            except Exception:pass
    if headers.get("X-RateLimit-Remaining")=="0":
        try:return max(default,float(headers.get("X-RateLimit-Reset"))-time.time()+2)
        except (TypeError,ValueError):pass
    return default
def fetch(path,is_zip=False):
    assert path.startswith("/") and not path.startswith("//")
    headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"verified-render-recovery/1.0"}
    for attempt in range(4):
        throttle()
        try:
            try:
                response=api_opener.open(urllib.request.Request(api+path,headers=headers),timeout=90)
            except urllib.error.HTTPError as e:
                if e.code in (301,302,303,307,308) and is_zip:
                    loc=e.headers.get("Location","")
                    u=urllib.parse.urlparse(loc)
                    assert u.scheme=="https" and u.hostname and not u.username and not u.password
                    # Follow only the server-supplied signed download URL.
                    # Never forward the GitHub Authorization header to it.
                    response=urllib.request.urlopen(urllib.request.Request(loc,headers={"User-Agent":"verified-render-recovery/1.0"}),timeout=120)
                else:raise
            with response:
                payload=response.read(256*1024*1024+1)
                assert len(payload)<=256*1024*1024,"Unexpected oversized artifact"
                return payload
        except urllib.error.HTTPError as e:
            msg=e.read(8192).decode("utf-8","replace").lower()
            throttled=e.code==429 or (e.code==403 and ("rate limit" in msg or e.headers.get("Retry-After") or e.headers.get("X-RateLimit-Remaining")=="0"))
            if throttled:
                wait=retry_after(e.headers,60*(2**attempt))
                print("GitHub API rate limit; honoring cooldown",round(wait,1),"seconds",flush=True)
                cooldown(wait)
                if attempt==3:raise RuntimeError("GitHub rate-limit retries exhausted") from None
            elif e.code>=500:
                if attempt==3:raise RuntimeError(f"GitHub server error HTTP {e.code}") from None
                time.sleep(3*(attempt+1))
            else:
                raise RuntimeError(f"Artifact request rejected HTTP {e.code}; no bypass attempted") from None
        except (urllib.error.URLError,TimeoutError) as e:
            if attempt==3:raise RuntimeError("Artifact transfer failed after bounded network retries") from None
            time.sleep(3*(attempt+1))
    raise RuntimeError("Artifact request failed")
items=[]
for page in range(1,6):
    d=json.loads(fetch(f"/actions/runs/{run}/artifacts?per_page=100&page={page}"))
    items.extend(x for x in d["artifacts"] if re.fullmatch(pattern,x["name"]))
    if page*100>=d["total_count"]:break
assert len(items)==expected,(a.kind,"expected",expected,"found",len(items))
assert len({x["name"] for x in items})==expected
assert all(not x["expired"] for x in items)
def recover(item):
    target=out/item["name"];target.mkdir(exist_ok=True)
    data=fetch(f"/actions/artifacts/{item['id']}/zip",True)
    if item.get("digest"):
        assert item["digest"]=="sha256:"+hashlib.sha256(data).hexdigest(),("artifact archive hash",item["id"])
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        assert len(names)==len(set(names))
        if a.kind=="speech":
            d=json.loads(z.read("dialogue_receipt.json"))
            assert d["status"]=="BLENDER_TRANSPARENT_SPEECH_LAYER_QA_ONLY"
            assert d["scene"] in ("BD02","BD03","BD07","BD11","BD13")
            files={"dialogue_receipt.json"}
            for f in d["frames"]:
                name=f["file"]
                assert re.fullmatch(r"speech_\d{4}\.png",name)
                payload=z.read(name)
                assert hashlib.sha256(payload).hexdigest()==f["sha256"]
                files.add(name)
        else:
            d=json.loads(z.read("shard_manifest.json"))
            assert d["status"]=="TECHNICAL_SHARD_PASS"
            assert d["revision"]==("R03-CANDIDATE-7778934400c6278f287a" if a.kind=="base" else "R04-BD02-e7d1b4a4e42e")
            name=d["video"]
            assert re.fullmatch(r"BD\d\d_\d{4}_\d{4}\.mp4",name)
            assert hashlib.sha256(z.read(name)).hexdigest()==d["sha256"]
            files={"shard_manifest.json",name}
            if a.kind=="replacement":files.add("typing_receipt.json")
        for name in files:
            assert pathlib.PurePosixPath(name).name==name
            (target/name).write_bytes(z.read(name))
    return item["id"]
print(f"Recovering {expected} {a.kind} artifacts with 3 workers and paced API starts",flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    tasks=[pool.submit(recover,x) for x in sorted(items,key=lambda x:x["name"])]
    for i,f in enumerate(concurrent.futures.as_completed(tasks),1):
        aid=f.result()
        if i==1 or i%10==0 or i==expected:print(f"Verified {i}/{expected}; latest artifact {aid}",flush=True)
print("RECOVERY_PASS",a.kind,expected,flush=True)
