"""Small authorized Poly Haven API requests; download glTF and its dependencies."""
import json, pathlib, urllib.request, urllib.parse, hashlib, shutil, time, sys
base=pathlib.Path(sys.argv[1]);base.mkdir(parents=True,exist_ok=True)
manifest=json.loads((pathlib.Path(__file__).parent/"manifest.json").read_text())
headers={"User-Agent":"BO-Town-Asset-QA/1.0","Referer":"https://github.com/18032010thanh-stack/watermelon-zack-cloud"}
def get(url):
    req=urllib.request.Request(url,headers=headers)
    return urllib.request.urlopen(req,timeout=120)
def save(obj,target):
    url=obj["url"];target.parent.mkdir(parents=True,exist_ok=True)
    assert urllib.parse.urlsplit(url).scheme=="https"
    with get(url) as r,target.open("wb") as f: shutil.copyfileobj(r,f)
    if obj.get("md5"):
        h=hashlib.md5()
        with target.open("rb") as f:
            for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
        assert h.hexdigest()==obj["md5"],"MD5 mismatch: "+str(target)
    for rel,dep in obj.get("include",{}).items():
        p=(target.parent/rel).resolve()
        if not p.is_relative_to(base.resolve()): raise ValueError("unsafe path "+rel)
        save(dep,p)
for item in manifest["external"][int(sys.argv[2]):int(sys.argv[3])]:
    mid=item["id"];folder=base/mid;folder.mkdir(exist_ok=True)
    try:
        with get("https://api.polyhaven.com/files/"+mid) as r: data=json.load(r)
        (folder/"files.json").write_text(json.dumps(data,indent=2))
        opts=data["gltf"];res=next(k for k in ("1k","2k","4k") if k in opts)
        obj=opts[res]["gltf"];save(obj,folder/"model.gltf")
        # glTF references are resolved against local file; refuse missing dependencies.
        g=json.loads((folder/"model.gltf").read_text())
        for entry in g.get("buffers",[])+g.get("images",[]):
            u=entry.get("uri","")
            if u and not u.startswith("data:"):
                p=(folder/urllib.parse.unquote(u)).resolve()
                if not p.is_relative_to(folder.resolve()) or not p.is_file(): raise FileNotFoundError(u)
        (folder/"source.json").write_text(json.dumps({"url":"https://polyhaven.com/a/"+mid,"license":"CC0","resolution":res,"source":obj["url"]},indent=2))
    except Exception as e:
        (folder/"download_error.txt").write_text(str(e));print(mid,e)
        (folder/"model.gltf").unlink(missing_ok=True)
