"""Pinned EP01 QMS2 baker/Blender renderer; new supplied reference only.
Source and actual images remain encrypted in public GitHub artifacts.
"""
import argparse, base64, hashlib, io, json, math, os, pathlib, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from shredder.render import runner as old
M=json.loads((ROOT/"prison_reconstruction/manifest.json").read_text())
W,H,FPS=1080,1920,60
N=W*H*3
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return hashlib.file_digest(Path(p).open("rb"),"sha256").hexdigest()
def run(args,**kw):return subprocess.run([str(x) for x in args],check=True,**kw)
def save(p,x):Path(p).write_text(json.dumps(x,indent=2))
def oaep():return padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None)
def acquire(work,first,private,pub,wrapped):
    info=json.loads(Path(wrapped).read_text())
    assert info["run_id"]==os.environ["GITHUB_RUN_ID"] and info["attempt"]==os.environ["GITHUB_RUN_ATTEMPT"]
    assert info["first"]==first and info["public_sha256"]==fsha(pub)
    k=serialization.load_pem_private_key(Path(private).read_bytes(),password=None).decrypt(base64.b64decode(info["wrapped_key"]),oaep())
    cipher=b""
    for r in M["parts"]:
        b=(ROOT/r["path"]).read_bytes();assert len(b)==r["bytes"] and sha(b)==r["sha256"],r["path"];cipher+=b
    assert sha(cipher)==M["ciphertext_sha256"]
    data=AESGCM(k).decrypt(cipher[:12],cipher[12:],M["aad"].encode())
    assert len(data)==M["source_bytes"] and sha(data)==M["source_sha256"]
    src=work/"source.mp4";src.write_bytes(data);os.chmod(src,0o600)
    return src
def decode(path,first,count):
    return subprocess.Popen(["ffmpeg","-nostdin","-v","error","-threads","2","-ss",str(first//FPS),"-i",str(path),"-map","0:v:0","-an","-filter_threads","1","-vf",f"select=between(n\\,{first%FPS}\\,{first%FPS+count-1})","-frames:v",str(count),"-fps_mode","passthrough","-pix_fmt","rgb24","-f","rawvideo","-threads","1","-"],stdout=subprocess.PIPE)
def readframe(p):
    b=p.stdout.read(N)
    if len(b)!=N:raise RuntimeError("incomplete RGB frame")
    return np.frombuffer(b,np.uint8).reshape(H,W,3)
def metric(a,b):
    d=a.astype(np.int16)-b.astype(np.int16)
    mse=float(np.mean(d.astype(np.float32)**2));mae=float(np.mean(np.abs(d)))
    return {"mae":mae,"mse":mse,"psnr":10*math.log10(65025/mse) if mse else 99.0,"max":int(np.max(np.abs(d)))}
def aggregate(rows):
    mse=sum(x["mse"] for x in rows)/len(rows)
    return {"frames":len(rows),"mean_mae":sum(x["mae"] for x in rows)/len(rows),"min_psnr":min(x["psnr"] for x in rows),"global_psnr":10*math.log10(65025/mse) if mse else 99.0,"max_mae":max(x["mae"] for x in rows)}
def refs(src,ids,png):
    out=[]
    for f in ids:
        p=decode(src,f,1)
        try:
            a=readframe(p);b=np.asarray(Image.open(png/f"{f:06d}.png").convert("RGB"));out.append({"frame":f,**metric(a,b)})
        finally:
            p.stdout.close();assert p.wait()==0
    return out
def render(cache,png,ids,log):
    if not ids:return []
    cmd=["xvfb-run","-a","-s","-screen 0 1280x1920x24","blender","-b","-t","4","--python-exit-code","1","--python",ROOT/"shredder/render/render_mesh.py","--","--cache",cache,"--out",png,"--frames",",".join(map(str,ids))]
    env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE="1",MESA_GL_VERSION_OVERRIDE="4.5")
    with log.open("w") as f:run(cmd,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=3000)
    r=json.loads((png/"render_receipt.json").read_text())
    assert r["blender"].startswith("5.0.1") and r["no_image_textures"] and r["engine"]=="BLENDER_WORKBENCH"
    assert [x["frame"] for x in r["frames"]]==ids
    for x in r["frames"]:assert fsha(png/f"{x['frame']:06d}.png")==x["sha256"]
    return r["frames"]
def compare_all(src,png,first,count):
    p=decode(src,first,count);rows=[]
    try:
        for f in range(first,first+count):
            a=readframe(p);b=np.asarray(Image.open(png/f"{f:06d}.png").convert("RGB"))
            rows.append({"frame":f,**metric(a,b)})
        assert p.stdout.read(1)==b""
    finally:
        p.stdout.close();assert p.wait()==0
    return rows
def compare_encoded(src,movie,first,count):
    a=decode(src,first,count);b=decode(movie,0,count);rows=[]
    try:
        for f in range(first,first+count):rows.append({"frame":f,**metric(readframe(a),readframe(b))})
        assert a.stdout.read(1)==b"" and b.stdout.read(1)==b""
    finally:
        a.stdout.close();b.stdout.close();assert a.wait()==0 and b.wait()==0
    return rows
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--first",type=int,required=True);p.add_argument("--private",required=True);p.add_argument("--public",required=True);p.add_argument("--wrapped",required=True);p.add_argument("--output",required=True)
    a=p.parse_args();first=a.first;count=300;last=first+count-1;assert first in range(0,2100,300)
    output=Path(a.output).resolve();output.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    with tempfile.TemporaryDirectory(prefix="prison-native-") as td:
        w=Path(td);cache=w/"cache";cache.mkdir();png=w/"frames";png.mkdir();logs=w/"logs";logs.mkdir();delivery=w/"delivery";delivery.mkdir()
        src=acquire(w,first,a.private,a.public,a.wrapped)
        info=old.probe(src,count=False)
        assert (info["width"],info["height"],info["fps"],info["frames"])==(1080,1920,60,2100),info
        binary=w/"region_bake";run(["g++","-O3","-std=c++17",ROOT/"shredder/tools/region_bake.cpp","-lz","-o",binary])
        # Bake contiguous frame geometry; render and inspect two risk frames before main batch.
        old.bake_range(src,binary,cache,first,count,1,logs)
        cache_info=old.verify_cache(cache,list(range(first,last+1)),{})
        risk=[first,min(first+180,last)]
        receipts=render(cache,png,risk,logs/"gate.log")
        gate=refs(src,risk,png)
        print("ROUND1_GATE",json.dumps(gate),flush=True)
        if min(x["psnr"] for x in gate)<43 or max(x["mae"] for x in gate)>1.6:
            # Deterministic targeted recovery: exact-color geometry, not a blind retry.
            for f in risk:old.bake_range(src,binary,cache,f,1,0,logs)
            receipts=render(cache,png,risk,logs/"gate_exact.log");gate=refs(src,risk,png)
        assert min(x["psnr"] for x in gate)>=43 and max(x["mae"] for x in gate)<=1.6,gate
        # Only render frames not already produced in the gate.
        remaining=[x for x in range(first,last+1) if x not in risk]
        receipts+=render(cache,png,remaining,logs/"render.log")
        rows=compare_all(src,png,first,count)
        bad=[x["frame"] for x in rows if x["psnr"]<43 or x["mae"]>1.6]
        if bad:
            for f in bad:old.bake_range(src,binary,cache,f,1,0,logs)
            new=render(cache,png,bad,logs/"targeted_recovery.log")
            receipts=[x for x in receipts if x["frame"] not in bad]+new
            rows=compare_all(src,png,first,count)
        assert min(x["psnr"] for x in rows)>=43 and max(x["mae"] for x in rows)<=1.6
        assert sorted(x["frame"] for x in receipts)==list(range(first,last+1))
        print("ROUND2_ALL_PNG",json.dumps(aggregate(rows)),flush=True)
        # High-fidelity compatibility video: encode actual Blender renders, not source frames.
        movie=delivery/f"shard_{first:04d}_{last:04d}.mp4"
        for crf in (8,4,0):
            run(["ffmpeg","-nostdin","-v","error","-y","-threads","2","-framerate","60","-start_number",first,"-i",png/"%06d.png","-frames:v",count,"-an","-filter_threads","1","-vf","scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p","-c:v","libx264","-threads","4","-preset","fast","-crf",crf,"-g","120","-keyint_min","120","-sc_threshold","0","-video_track_timescale","15360","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-movflags","+faststart",movie],timeout=400)
            encrows=compare_encoded(src,movie,first,count);enc=aggregate(encrows)
            if enc["global_psnr"]>=40 and enc["min_psnr"]>=36:break
        assert enc["global_psnr"]>=40 and enc["min_psnr"]>=36,enc
        media=old.probe(movie)
        assert (media["width"],media["height"],media["fps"],media["frames"])==(W,H,FPS,count)
        pts=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","frame=best_effort_timestamp","-of","json",movie],capture_output=True,text=True,timeout=90).stdout)
        assert [int(x["best_effort_timestamp"]) for x in pts["frames"]]==[256*k for k in range(count)]
        print("ROUND3_ENCODED",json.dumps(enc),flush=True)
        keep=sorted(set(risk+[first+60,first+120,first+240,last]))
        for f in keep:shutil.copyfile(png/f"{f:06d}.png",delivery/f"qa_{f:04d}.png")
        summary={"run_id":os.environ["GITHUB_RUN_ID"],"attempt":os.environ["GITHUB_RUN_ATTEMPT"],"head_sha":os.environ["GITHUB_SHA"],"source_sha256":M["source_sha256"],"first":first,"last":last,"frames":count,"fps":60,"size":[1080,1920],"geometry_tolerance":1,"baker":"EP01 QMS2","renderer":"EP01 Blender 5.0.1 Workbench, no image textures","method_limit":"Camera-locked per-frame geometric reconstruction; not independent rigged 3D animation","gate":gate,"all_blender_frames":aggregate(rows),"encoded_frames":enc,"crf":crf,"recovered_frames":bad,"video_sha256":fsha(movie),"video_bytes":movie.stat().st_size,"pts_verified":True,"audio":"source AAC to be muxed after ordered local assembly","wall_seconds":round(time.monotonic()-started,2),"technical_qa":"PASS"}
        save(delivery/"summary.json",summary);save(delivery/"frame_metrics.json",{"blender":rows,"encoded":encrows,"receipts":receipts})
        # Encrypt all images, rendered video and detailed metadata before uploading.
        bundle=w/"bundle.zip"
        with zipfile.ZipFile(bundle,"w",compression=zipfile.ZIP_STORED) as z:
            for f in sorted(delivery.iterdir()):z.write(f,f.name)
        k=AESGCM.generate_key(bit_length=256);nonce=os.urandom(12);aad=f"KAY_PRISON_OUTPUT:{summary['run_id']}:{first}".encode()
        cipher=nonce+AESGCM(k).encrypt(nonce,bundle.read_bytes(),aad)
        ret=serialization.load_pem_public_key((ROOT/"prison_reconstruction/return_public.pem").read_bytes())
        (output/"render_bundle.enc").write_bytes(cipher)
        save(output/"return.json",{"wrapped_key":base64.b64encode(ret.encrypt(k,oaep())).decode(),"aad":aad.decode(),"cipher_sha256":sha(cipher),"plain_sha256":fsha(bundle)})
        save(output/"summary.json",summary)
        print("SHARD_COMPLETE",json.dumps(summary),flush=True)
if __name__=="__main__":main()
