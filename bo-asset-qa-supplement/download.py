"""Small authorized Poly Haven API requests; download glTF and its dependencies."""
import json, pathlib, urllib.request, urllib.parse, hashlib, shutil, time, sys
base=pathlib.Path(sys.argv[1]);base.mkdir(parents=True,exist_ok=True)
manifest=json.loads((pathlib.Path(__file__).parent/"sources.json").read_text())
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

import zipfile,re,subprocess
group=sys.argv[2]
items=manifest[group]
def direct(url,p):
    p.parent.mkdir(parents=True,exist_ok=True)
    with get(url) as r,p.open("wb") as f: shutil.copyfileobj(r,f)
    return hashlib.sha256(p.read_bytes()).hexdigest()
def archive(url,folder):
    z=folder/"source.zip";folder.mkdir(parents=True,exist_ok=True);direct(url,z)
    with zipfile.ZipFile(z) as a:
        entries=a.infolist()
        if sum(i.file_size for i in entries)>600_000_000: raise ValueError("archive too large")
        for i in entries:
            p=(folder/i.filename).resolve()
            if not p.is_relative_to(folder.resolve()): raise ValueError("unsafe archive path")
        a.extractall(folder)
    z.unlink()
if group.startswith("houses-") and group not in ("houses-direct","houses-direct-retry"):
    is_k=group=="houses-kenney"
    source="https://kenney.nl/assets/city-kit-suburban" if is_k else "https://opengameart.org/content/lowpoly-buildings-pack"
    url="https://opengameart.org/sites/default/files/kenney_city-kit-suburban_2.0.zip" if is_k else "https://opengameart.org/sites/default/files/ultimate_textured_building_pack_by_quaternius.zip"
    folder=base/"pack"
    try:
        archive(url,folder)
        allowed={".glb",".gltf"} if is_k else {".fbx",".obj",".glb",".gltf"}
        files=sorted((p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in allowed),key=lambda p:({".glb":0,".gltf":1,".fbx":2,".obj":3}[p.suffix.lower()],str(p)))
        chosen=[];seen=set()
        for p in files:
            stem=p.stem.lower()
            if not re.search(r"house|building|residential",stem): continue
            if re.search(r"roof|wall|window|door|floor|corner|fence|garage|chimney|foundation|lod[123]|preview|texture|_alt|[-_]variant",stem): continue
            if is_k and stem not in {"building-type-b","building-type-c","building-type-d","building-type-e","building-type-f"}:continue
            key=stem if is_k else re.sub(r"[-_ ](?:color|colour|variant|alt|red|blue|green|yellow|brown|white)$","",stem)
            if key in seen:continue
            seen.add(key);chosen.append(p)
            if len(chosen)==(6 if is_k else 4):break
        if not chosen:raise ValueError("No distinct complete house candidates identified; inspect file list")
        (folder/"inventory.json").write_text(json.dumps([str(p.relative_to(folder)) for p in files],indent=2))
        for i,p in enumerate(chosen):
            items.append(dict(code="K%02d"%(i+2) if is_k else "Q%02d"%(i+1),id=p.stem,name=p.stem,source=source,license="CC0",file=str(p.resolve()),unit="source units; scale pending",archive_url=url))
    except Exception as e:
        items.append(dict(code="K00" if is_k else "Q00",id="pack_unavailable",name=group,source=source,license="CC0",error=str(e)))
        (folder/"download_error.txt").write_text(str(e))
else:
    for item in items:
        mid=item["id"];folder=base/mid;folder.mkdir(exist_ok=True)
        try:
            if item.get("url"):
                p=folder/"model.glb";sha=direct(item["url"],p)
                with p.open("rb") as f:
                    if f.read(4)!=b"glTF":raise ValueError("Not a GLB file")
                if item["code"]=="H01":
                    converted=folder/"uncompressed.glb"
                    subprocess.run(["npx","--yes","@gltf-transform/cli@4.2.1","copy",str(p),str(converted)],check=True,timeout=240)
                    import struct
                    raw=converted.read_bytes()
                    n,kind=struct.unpack_from("<II",raw,12)
                    g=json.loads(raw[20:20+n])
                    if "EXT_meshopt_compression" in g.get("extensionsUsed",[]):raise ValueError("Meshopt still present after copy")
                    item["decoded_sha256"]=hashlib.sha256(raw).hexdigest()
                    if "KHR_texture_basisu" in g.get("extensionsUsed",[]):
                        decoded=folder/"decoded_textures.glb"
                        subprocess.run(["npx","--yes","@gltf-transform/cli@4.5.1","ktxdecompress",str(converted),str(decoded)],check=True,timeout=360)
                        raw=decoded.read_bytes()
                        n,kind=struct.unpack_from("<II",raw,12)
                        g=json.loads(raw[20:20+n])
                        if any(e in g.get("extensionsUsed",[]) for e in ("EXT_meshopt_compression","KHR_texture_basisu")):raise ValueError("Unsupported compression still present")
                        if any(i.get("mimeType")=="image/ktx2" for i in g.get("images",[])):raise ValueError("KTX2 image still present")
                        item["texture_decoded_sha256"]=hashlib.sha256(raw).hexdigest()
                        converted=decoded
                    p=converted
                item.update(file=str(p.resolve()),sha256=sha,unit="metres (source import)")
            else:
                with get("https://api.polyhaven.com/files/"+mid) as r:data=json.load(r)
                opts=data["gltf"];res=next(k for k in ("1k","2k","4k") if k in opts)
                obj=opts[res]["gltf"];p=folder/"model.gltf";save(obj,p)
                g=json.loads(p.read_text())
                for entry in g.get("buffers",[])+g.get("images",[]):
                    u=entry.get("uri","")
                    if u and not u.startswith("data:"):
                        dep=(folder/urllib.parse.unquote(u)).resolve()
                        if not dep.is_relative_to(folder.resolve()) or not dep.is_file():raise FileNotFoundError(u)
                item.update(file=str(p.resolve()),resolution=res,download_url=obj["url"],unit="metres (source import)")
            (folder/"source.json").write_text(json.dumps(item,indent=2))
        except Exception as e:
            item["error"]=str(e)
            (folder/"download_error.txt").write_text(str(e))
(base.parent/"prepared.json").write_text(json.dumps(items,indent=2))
print(json.dumps(items,indent=2))
