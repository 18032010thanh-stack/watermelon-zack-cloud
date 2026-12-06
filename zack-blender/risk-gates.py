"""Baseline evidence gate. Does NOT approve animation or final output."""
import hashlib, json, os, sys, zipfile, io, struct
from pathlib import Path
SHA="745c1954569c7021ddc9306c434ed2759809e0bf65d917c431389dc761fba05f"
INNER=("zack-3d-short","blender-walk-example","blender-render-farm")
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def verify_source(p):
    require(sha(p)==SHA,"ZIP hash mismatch")
    with zipfile.ZipFile(p) as z:
        require(z.testzip() is None,"ZIP CRC failure")
        for name in INNER:
            with zipfile.ZipFile(io.BytesIO(z.read("Zack-Blender-Pack/"+name+".zip"))) as inner:
                require(inner.testzip() is None,"Inner CRC: "+name)
                require(name+"/SKILL.md" in inner.namelist(),"Missing original skill: "+name)
        with zipfile.ZipFile(io.BytesIO(z.read("Zack-Blender-Pack/blender-render-farm.zip"))) as farm:
            require("blender-render-farm/scripts/pack.py" in farm.namelist(),"Original pack.py absent")
            Path(os.environ["RUNNER_TEMP"],"zack-pack.py").write_bytes(farm.read("blender-render-farm/scripts/pack.py"))
def png_size(p):
    b=p.read_bytes()[:24]
    require(b[:8]==b"\x89PNG\r\n\x1a\n" and b[12:16]==b"IHDR","Invalid PNG")
    return struct.unpack(">II",b[16:24])
def verify_baseline(root):
    require("MISSING []" in (root/"pack.log").read_text(),"Missing texture evidence")
    require(png_size(root/"kitchen.png")== (360,640),"Wrong baseline dimensions")
    g=json.loads((root/"geometry.json").read_text())
    names={"Floor","Table","Rug","ChairBack1","ChairBack2","ChairFront","FridgeBody","P_wooden_spoon","Mom_rig","Kid_rig"}
    require(names<=set(g["world_bounds_m"]),"Missing geometry measurements")
    import math
    for n in names:
        b=g["world_bounds_m"][n]
        require(len(b)==2 and all(len(v)==3 for v in b) and all(math.isfinite(x) for v in b for x in v) and all(a<=z for a,z in zip(*b)),"Invalid bounds: "+n)
    require(len(g["table_underside_samples"])==49,"Incomplete table sample")
    require(any(row[2] is not None for row in g["table_underside_samples"]),"No table hits")
    files={p.name:sha(p) for p in root.iterdir() if p.is_file() and p.name!="manifest.json"}
    (root/"manifest.json").write_text(json.dumps({"commit":os.environ["GITHUB_SHA"],"run_id":os.environ["GITHUB_RUN_ID"],"source_sha256":SHA,"stage":"baseline","status":"MACHINE_PASS_VISUAL_REVIEW_PENDING","files":files,"not_approved":["episode01_animation","episode02_animation","full_render","delivery"]},indent=2))
def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"fake.png"
        p.write_bytes(b"\x89PNG\r\n\x1a\n"+b"\x00\x00\x00\x0dIHDR"+struct.pack(">II",360,640))
        require(png_size(p)==(360,640),"PNG header test")
        p.write_bytes(b"fake")
        for fn in (lambda:png_size(p),lambda:verify_source(p),lambda:require(False,"test")):
            try:fn()
            except ValueError:pass
            else:raise AssertionError("Invalid input accepted")
    print("Risk gate self-test PASS (not Blender QA)")
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="self-test":self_test()
    elif mode=="source":verify_source(Path(sys.argv[2]))
    elif mode=="baseline":verify_baseline(Path(sys.argv[2]))
    else:raise ValueError(mode)
