"""Verify every native proof frame and encode one contiguous low-resolution 560x720 review shard."""
import argparse,json,pathlib,hashlib,subprocess,os
from fractions import Fraction
p=argparse.ArgumentParser();p.add_argument("--src",required=True);p.add_argument("--out",required=True);p.add_argument("--shot",required=True);p.add_argument("--start",type=int,required=True);p.add_argument("--end",type=int,required=True);a=p.parse_args()
src=pathlib.Path(a.src);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
r=json.loads((src/"render_receipt.json").read_text())
assert r["status"]=="THE_BRIDGE_NATIVE_CANDIDATE_NOT_FINAL" and r["source_revision"]==os.environ["GITHUB_SHA"] and not r["procedural_smoke_shader"] and not r["reference_pixels_used"] and not r["qms_used"]
assert (r["width"],r["height"],r["fps"])==(405,720,30)
assert [f["frame"] for f in r["frames"]]==list(range(a.start,a.end))
for f in r["frames"]:assert hashlib.sha256((src/f["file"]).read_bytes()).hexdigest()==f["sha256"]
v=out/f"{a.shot}_{a.start:04d}_{a.end-1:04d}.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-framerate","30","-start_number",str(a.start),"-i",str(src/"%06d.png"),"-frames:v",str(a.end-a.start),"-an","-vf","pad=560:720:77:0:color=black,setsar=1","-c:v","libx264","-preset","fast","-crf","23","-pix_fmt","yuv420p","-threads","4","-bf","0","-g","60","-keyint_min","60","-sc_threshold","0","-video_track_timescale","90000","-movflags","+faststart",str(v)],check=True)
probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_streams","-show_entries","stream=width,height,avg_frame_rate,time_base:frame=best_effort_timestamp","-of","json",str(v)]))
s=probe["streams"][0];assert (s["width"],s["height"],s["avg_frame_rate"])==(560,720,"30/1")
assert [int(f["best_effort_timestamp"])*Fraction(s["time_base"]) for f in probe["frames"]]==[Fraction(i,30) for i in range(a.end-a.start)]
subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(v),"-f","null","-"],check=True)
m={"status":"THE_BRIDGE_MOTION_TECHNICAL_PASS_NOT_VISUAL_APPROVAL","shot":a.shot,"start":a.start,"end":a.end,"source_revision":r["source_revision"],"video":v.name,"sha256":hashlib.sha256(v.read_bytes()).hexdigest(),"frames":r["frames"]}
(out/"motion_manifest.json").write_text(json.dumps(m,indent=2)+"\n")
