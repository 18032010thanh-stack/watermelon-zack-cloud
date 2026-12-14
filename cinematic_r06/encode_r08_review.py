"""R08 E review shards: verify exact native 720p samples and 30fps proof frames. No release approval implied."""
import argparse,pathlib,json,hashlib,subprocess,os
from fractions import Fraction
p=argparse.ArgumentParser();p.add_argument("--src",required=True);p.add_argument("--out",required=True);p.add_argument("--start",type=int,required=True);p.add_argument("--end",type=int,required=True);p.add_argument("--proof",default="");a=p.parse_args()
src=pathlib.Path(a.src).resolve();out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
assert a.start%3==a.end%3==0 and 0<=a.start<a.end<=1800
sample=list(range(a.start,a.end,3));extra=[]
for spec in a.proof.split(","):
    if spec:
        x,y=map(int,spec.split("-"));assert a.start<=x<y<=a.end;extra.append((x,y))
wanted=sorted(set(sample).union(*(set(range(x,y)) for x,y in extra)))
r=json.loads((src/"render_receipt.json").read_text());assert r["status"]=="R08_NATIVE_DIRECTED_CANDIDATE_NOT_FINAL" and r["source_revision"]==os.environ["GITHUB_SHA"] and not r["reference_pixels_used"] and not r["qms_used"] and r["procedural_smoke_shader"] and r["no_image_textures"] and r["samples"]==14
assert (r["width"],r["height"],r["fps"])==(720,1280,30)
assert [f["frame"] for f in r["frames"]]==wanted
for f in r["frames"]:assert hashlib.sha256((src/f["file"]).read_bytes()).hexdigest()==f["sha256"]
def encode(ids,fps,name):
    seq=out.parent/("seq_"+name);seq.mkdir(exist_ok=True)
    for i,fr in enumerate(ids):
        p=seq/f"{i:06d}.png";p.unlink(missing_ok=True);p.symlink_to(src/f"{fr:06d}.png")
    v=out/(name+".mp4")
    subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(fps),"-i",str(seq/"%06d.png"),"-frames:v",str(len(ids)),"-c:v","libx264","-preset","fast","-crf","15","-pix_fmt","yuv420p","-threads","4","-bf","0","-g","60","-sc_threshold","0","-video_track_timescale","90000","-an","-movflags","+faststart",str(v)],check=True)
    q=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_streams","-show_entries","stream=width,height,avg_frame_rate,time_base:frame=best_effort_timestamp","-of","json",str(v)]))
    st=q["streams"][0];assert (st["width"],st["height"],st["avg_frame_rate"])==(720,1280,str(fps)+"/1")
    assert [int(f["best_effort_timestamp"])*Fraction(st["time_base"]) for f in q["frames"]]==[Fraction(i,fps) for i in range(len(ids))]
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(v),"-f","null","-"],check=True)
    return {"file":v.name,"sha256":hashlib.sha256(v.read_bytes()).hexdigest(),"fps":fps,"frames":ids}
records=[encode(sample,10,"R08_SAMPLE")]
for x,y in extra:records.append(encode(list(range(x,y)),30,"R08_PROOF_"+str(x)+"_"+str(y-1)))
(out/"preview_manifest.json").write_text(json.dumps({"status":"R08_SAMPLED_SHARD_PASS_NOT_FINAL","source_revision":r["source_revision"],"width":720,"height":1280,"samples":14,"start":a.start,"end":a.end,"records":records},indent=2)+"\n")
(out/"render_receipt.json").write_bytes((src/"render_receipt.json").read_bytes())
