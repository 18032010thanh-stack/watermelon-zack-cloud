"""Fetch explicitly selected Sketchfab candidates using user authorization.
No paid downloads, no raw URLs, no credentials persisted or printed.
Authentication is scoped to api.sketchfab.com; the returned archive URL is
used without forwarding Authorization. A download is NOT visual/rights approval.
"""
import argparse,hashlib,json,os,pathlib,re,sys,urllib.request,urllib.error,urllib.parse,zipfile
p=argparse.ArgumentParser()
p.add_argument("--key",required=True);p.add_argument("--out",default="asset_input")
p.add_argument("--token-file",help="Private local input; never commit")
a=p.parse_args()
candidates=json.loads(pathlib.Path(__file__).with_name("asset_candidates.json").read_text())
c=next(x for x in candidates["cars"] if x["key"]==a.key)
out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
report={k:c[k] for k in ("key","kind","uid","source","listed_author","stage_length","provenance")}
report.update(status="CANDIDATE_UNVERIFIED",raw_redistribution_approved=False)
def finish(status,reason=None):
    report["status"]=status
    if reason:report["reason"]=reason
    (out/"receipt.json").write_text(json.dumps(report,indent=2)+"\n")
    print(status)
def request(url,token=None,limit=4*1024*1024):
    u=urllib.parse.urlsplit(url)
    assert u.scheme=="https" and u.hostname=="api.sketchfab.com" and not u.username
    h={"User-Agent":"BuiltDifferentAssetQA/1.0","Accept":"application/json"}
    if token:h["Authorization"]="Token "+token
    # Never forward an auth header through a redirect.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(urllib.request.Request(url,headers=h),timeout=30) as f:
        v=f.read(limit+1)
    if len(v)>limit:raise ValueError("API response exceeded size limit")
    return json.loads(v)
try:
    token=(pathlib.Path(a.token_file).read_text().strip() if a.token_file else os.environ.get("SKETCHFAB_API_TOKEN","").strip())
    if not token:
        finish("BLOCKED_SECRET_NOT_CONFIGURED","Set GitHub Actions secret SKETCHFAB_API_TOKEN or run with a private token file.")
        sys.exit(0)
    if not re.fullmatch(r"[A-Za-z0-9._~-]{16,256}",token):
        finish("BLOCKED_TOKEN_FORMAT");sys.exit(0)
    uid=c["uid"];assert re.fullmatch(r"[a-f0-9]{32}",uid)
    meta=request("https://api.sketchfab.com/v3/models/"+uid,token)
    lic=meta.get("license") or {}
    if isinstance(lic,str):lic={"url":lic}
    url=lic.get("url","") or lic.get("uri","")
    slug=(lic.get("slug") or "").lower()
    # Match explicit commercial, editable licenses; no noncommercial/no derivatives.
    allowed=bool(re.fullmatch(r"https?://(www\.)?creativecommons\.org/(licenses/by/[234]\.0|publicdomain/zero/1\.0)/?",url))
    report.update(title=meta.get("name"),author=(meta.get("user") or {}).get("username"),license=lic,license_url=url,triangles=meta.get("faceCount"))
    if not allowed:
        finish("BLOCKED_LICENSE_UNVERIFIED","Only explicit CC BY or CC0 URLs accepted.");sys.exit(0)
    if not meta.get("isDownloadable"):
        finish("BLOCKED_NOT_DOWNLOADABLE");sys.exit(0)
    desc=(meta.get("description") or "").lower()
    if re.search(r"\b(ripped from|extracted from|game rip|forza rip)\b",desc):
        finish("BLOCKED_SUSPECT_PROVENANCE");sys.exit(0)
    dl=request("https://api.sketchfab.com/v3/models/"+uid+"/download",token)
    entry=dl.get("glb") or dl.get("gltf")
    if not entry:
        finish("BLOCKED_FORMAT_UNAVAILABLE");sys.exit(0)
    signed=entry.get("url","")
    # No Authorization on the archive transfer. Keep signed links out of logs.
    parsed=urllib.parse.urlsplit(signed)
    assert parsed.scheme=="https" and parsed.hostname and not parsed.username
    host=parsed.hostname.lower()
    assert host.endswith(".amazonaws.com") or host.endswith(".sketchfab.com") or host.endswith(".sketchfabusercontent.com") or host.endswith(".cloudfront.net"),"Unrecognized asset CDN"
    cap=300*1024*1024
    if int(entry.get("size",0) or 0)>cap:
        finish("BLOCKED_ARCHIVE_TOO_LARGE");sys.exit(0)
    archive=out/"model.download";sha=hashlib.sha256();count=0
    with urllib.request.urlopen(urllib.request.Request(signed,headers={"User-Agent":"BuiltDifferentAssetQA/1.0"}),timeout=60) as f,archive.open("wb") as dst:
        while True:
            data=f.read(1024*1024)
            if not data:break
            count+=len(data)
            if count>cap:raise ValueError("Archive exceeded size limit")
            sha.update(data);dst.write(data)
    report.update(download_sha256=sha.hexdigest(),download_bytes=count)
    extract=out/"model";extract.mkdir(exist_ok=True)
    with archive.open("rb") as f:magic=f.read(4)
    if magic==b"glTF":
        model=extract/"scene.glb";archive.rename(model)
    elif zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            if sum(x.file_size for x in z.infolist())>1024*1024*1024:raise ValueError("Uncompressed archive too large")
            for i in z.infolist():
                dest=(extract/i.filename).resolve()
                if not dest.is_relative_to(extract.resolve()) or ((i.external_attr>>16)&0o170000)==0o120000:raise ValueError("Unsafe archive member")
            z.extractall(extract)
        models=list(extract.rglob("*.glb")) or list(extract.rglob("*.gltf"))
        if len(models)!=1:raise ValueError("Expected exactly one scene file")
        model=models[0];archive.unlink()
    else:raise ValueError("Unsupported archive")
    if model.suffix.lower()==".gltf":
        gltf=json.loads(model.read_text())
        for item in gltf.get("buffers",[])+gltf.get("images",[]):
            uri=item.get("uri")
            if uri and not uri.startswith("data:"):
                u=urllib.parse.urlsplit(uri)
                if u.scheme or u.netloc or not (model.parent/urllib.parse.unquote(u.path)).resolve().is_relative_to(extract.resolve()):
                    raise ValueError("External or unsafe glTF resource")
    report["model_path"]=str(model.relative_to(out))
    finish("DOWNLOADED_REQUIRES_PROVENANCE_AND_IMPORT_QA")
except urllib.error.HTTPError as e:
    # Never log URLs or response bodies containing credentials.
    finish("BLOCKED_HTTP_"+str(e.code),"Check authorization/download permissions. Do not retry indefinitely.")
except (urllib.error.URLError,TimeoutError,ConnectionError):
    finish("BLOCKED_NETWORK")
except Exception as e:
    finish("BLOCKED_VALIDATION",type(e).__name__)
