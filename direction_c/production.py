"""Render original code-authored planar artwork via inherited Blender Workbench.
No source reference pixels, source videos, downloaded pictures, or music enter this pipeline.
"""
import argparse, pathlib, os, subprocess, time, json, hashlib, sys
import numpy as np
from PIL import Image
from canvas import render
ROOT=pathlib.Path(__file__).resolve().parents[1]
def run(args,**kw):return subprocess.run([str(a) for a in args],check=True,**kw)
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--width",type=int,default=720);p.add_argument("--out",default="preview");p.add_argument("--tol",type=int,default=1)
    a=p.parse_args();ids=list(map(int,a.frames.split(",")));assert ids==sorted(set(ids)) and all(0<=i<1800 for i in ids)
    w=a.width;h=w*16//9;assert w in (360,720,1440)
    out=pathlib.Path(a.out).resolve();out.mkdir(exist_ok=True,parents=True)
    work=pathlib.Path(os.environ.get("RUNNER_TEMP","/tmp"))/"direction_c";work.mkdir(exist_ok=True)
    cache=work/"cache";cache.mkdir(exist_ok=True)
    binary=work/"region_bake"
    run(["g++","-O3","-std=c++17",ROOT/"shredder/tools/region_bake.cpp","-lz","-o",binary])
    refs={};times={}
    for f in ids:
        st=time.perf_counter()
        im=render(f,w)
        assert im.size==(w,h) and im.mode=="RGB"
        path=work/f"canvas_{f:06d}.png";im.save(path,compress_level=1);refs[f]=path
        run([binary,w,h,a.tol,cache,f,1],input=im.tobytes())
        times[f]=time.perf_counter()-st
    env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE="1",MESA_GL_VERSION_OVERRIDE="4.5",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
    st=time.perf_counter()
    run(["xvfb-run","-a","-s","-screen 0 1600x2560x24","blender","-b","--threads","4","--python-exit-code","1","--python",ROOT/"direction_c/renderer.py","--","--cache",cache,"--out",out,"--frames",a.frames],env=env)
    elapsed=time.perf_counter()-st
    rr=json.loads((out/"render_receipt.json").read_text())
    assert rr["no_image_textures"] and rr["engine"]=="BLENDER_WORKBENCH" and rr["fps"]==30
    assert [x["frame"] for x in rr["frames"]]==ids
    for record in rr["frames"]:
        f=record["frame"];png=out/f"{f:06d}.png"
        assert hashfile(png)==record["sha256"]
        aa=np.asarray(Image.open(refs[f]).convert("RGB"),dtype=np.int16);bb=np.asarray(Image.open(png).convert("RGB"),dtype=np.int16)
        assert aa.shape==bb.shape==(h,w,3)
        diff=np.abs(aa-bb);mae=float(diff.mean());mx=int(diff.max())
        assert mx<=4 and mae<=1.5,(f,mx,mae)
        record.update({"canvas_seconds":round(times[f],3),"canvas_to_blender_mae":mae,"canvas_to_blender_max_abs":mx})
    rr.update({"status":"DIRECTION_C_TECHNICAL_PREVIEW_PASS_NOT_FINAL","original_canvas":True,"reference_pixels_used":False,"render_wall_seconds":elapsed,"source_revision":os.environ.get("GITHUB_SHA","unknown"),"visual_qa":"PENDING","width":w,"height":h})
    (out/"render_receipt.json").write_text(json.dumps(rr,indent=2)+"\n")
    print("DIRECTION_C_PREVIEW_PASS",len(ids),"frames",flush=True)
if __name__=="__main__":main()
