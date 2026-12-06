"""Authorized Sketchfab API probe, never log tokens or signed download URLs."""
import sys,json,pathlib,urllib.request,urllib.error,zipfile,io,hashlib,os,urllib.parse
token=pathlib.Path(sys.argv[1]).read_text().strip()
out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True)
status={"auth":"NOT_VERIFIED","models":[]}
def write():
    (out/"api_status.json").write_text(json.dumps(status,indent=2))
def call(path,scheme=None):
    h={"User-Agent":"BO-Town-Asset-QA/1.0","Accept":"application/json"}
    if scheme:h["Authorization"]=scheme+" "+token
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.sketchfab.com/v3/"+path,headers=h),timeout=40) as r:
            return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,None
    except Exception as e:return type(e).__name__,None
scheme=None
for s in ("Token","Bearer"):
    code,data=call("me",s)
    status["auth_"+s]=code
    if code==200:scheme=s;break
status["auth"]="VERIFIED" if scheme else "FAILED";write()
if not scheme:sys.exit(2)
sources=[]
for item in json.loads((pathlib.Path(__file__).parent/"candidates.json").read_text()):
    uid=item["uid"];cid=item["code"];author=item["author"]
    rec=dict(item,id=uid)
    status["models"].append(rec)
    code,m=call("models/"+uid)
    rec["metadata_http"]=code
    if code!=200:rec["status"]="HOLD_METADATA";write();continue
    lic=m.get("license") or {};licurl=lic.get("url","");rec["license"]=licurl
    rec["source"]="https://sketchfab.com/3d-models/"+uid
    rec["name"]=m.get("name") or rec["name"]
    rec["author"]=m.get("user",{}).get("displayName") or author
    rec["downloadable"]=m.get("isDownloadable")
    tags=[str(x.get("name","") if isinstance(x,dict) else x).lower() for x in m.get("tags",[])]
    if m.get("isNoAI") or "noai" in tags:
        rec["status"]="HOLD_RESTRICTED_USE";write();continue
    if not ("creativecommons.org/licenses/by/" in licurl or "creativecommons.org/publicdomain/zero/" in licurl):
        rec["status"]="HOLD_LICENSE";write();continue
    rec["source_triangles"]=m.get("faceCount")
    if isinstance(rec["source_triangles"],(int,float)) and rec["source_triangles"]>30000:
        rec["status"]="REJECT_COST_METADATA";write();continue
    code,d=call("models/"+uid+"/download",scheme)
    rec["download_http"]=code
    if code!=200:rec["status"]="HOLD_DOWNLOAD";write();continue
    obj=d.get("gltf") or d.get("glb")
    if not obj or not obj.get("url"):rec["status"]="HOLD_FORMAT";write();continue
    try:
        # Signed archive URLs go directly to provider CDN without forwarding auth.
        with urllib.request.urlopen(obj["url"],timeout=120) as response:
            raw=response.read(120_000_001)
        if len(raw)>120_000_000:raise ValueError("archive limit")
        rec["archive_bytes"]=len(raw);rec["sha256"]=hashlib.sha256(raw).hexdigest()
        if zipfile.is_zipfile(io.BytesIO(raw)):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                files=z.namelist()
                rec["format"]="glTF ZIP"
                rec["gltf_count"]=sum(x.lower().endswith(".gltf") for x in files)
                rec["texture_count"]=sum(x.lower().endswith((".png",".jpg",".jpeg",".ktx2",".webp")) for x in files)
                if not rec["gltf_count"]:raise ValueError("no glTF")
                if sum(i.file_size for i in z.infolist())>450_000_000:raise ValueError("expanded archive limit")
                if z.testzip():raise ValueError("ZIP CRC failure")
        elif raw[:4]==b"glTF":rec["format"]="GLB"
        else:raise ValueError("unknown archive")
        folder=(out/"downloads"/cid).resolve()
        folder.mkdir(parents=True,exist_ok=True)
        if rec["format"]=="glTF ZIP":
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for entry in z.infolist():
                    target=(folder/entry.filename).resolve()
                    if not target.is_relative_to(folder):raise ValueError("unsafe ZIP path")
                z.extractall(folder)
            gltfs=sorted(folder.rglob("*.gltf"))
            if len(gltfs)!=1:raise ValueError("ambiguous glTF scenes")
            model=gltfs[0]
            g=json.loads(model.read_text())
            for entry in g.get("buffers",[])+g.get("images",[]):
                u=entry.get("uri","")
                if u and not u.startswith("data:"):
                    target=(model.parent/urllib.parse.unquote(u)).resolve()
                    if not target.is_relative_to(folder) or not target.is_file():raise ValueError("missing or unsafe dependency")
        else:
            model=folder/"model.glb"
            model.write_bytes(raw)
        rec["file"]=str(model)
        rec["status"]="DOWNLOADED_VERIFIED_PENDING_RENDER"
        sources.append(dict(rec))
    except Exception as e:rec["status"]="HOLD_ARCHIVE";rec["error_type"]=type(e).__name__
    write()
(out/"source_manifest.json").write_text(json.dumps([{k:v for k,v in x.items() if k!="file"} for x in sources],indent=2))
(out/"prepared.json").write_text(json.dumps(sources,indent=2))
print("API probe:",status["auth"],"downloaded",len(sources),"of",len(status["models"]))
if not sources:sys.exit(3)
