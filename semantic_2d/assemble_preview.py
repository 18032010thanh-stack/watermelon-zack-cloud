"""Assemble only complete matching R04 preview ranges. Silent motion QA."""
import pathlib,json,hashlib,subprocess,os
from fractions import Fraction
entries=[]
for m in pathlib.Path("collected").rglob("preview_manifest.json"):
    d=json.loads(m.read_text());assert d["status"]=="SAMPLED_MOTION_TECHNICAL_PASS_NOT_VISUAL_APPROVAL"
    assert d["source_revision"]==os.environ["GITHUB_SHA"]
    a=d["records"][0];assert a["fps"]==10
    v=m.parent/a["file"];assert hashlib.sha256(v.read_bytes()).hexdigest()==a["sha256"]
    assert a["frames"]==list(range(d["start"],d["end"],3))
    entries.append((d,v.resolve()))
entries.sort(key=lambda x:x[0]["start"])
assert [f for d,v in entries for f in d["records"][0]["frames"]]==list(range(0,1800,3))
lst=pathlib.Path("preview_concat.txt");lst.write_text("".join("file '"+str(v)+"'\nduration "+f"{(d['end']-d['start'])/30:.9f}\n" for d,v in entries))
out=pathlib.Path("SEMANTIC_2D_R04_60S_PREVIEW.mp4")
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(lst),"-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",str(out)],check=True)
r=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_streams","-show_entries","stream=width,height,avg_frame_rate,time_base:frame=best_effort_timestamp","-of","json",str(out)]))
s=r["streams"][0];assert (s["width"],s["height"],s["avg_frame_rate"])==(360,640,"10/1")
assert [int(f["best_effort_timestamp"])*Fraction(s["time_base"]) for f in r["frames"]]==[Fraction(i,10) for i in range(600)]
subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(out),"-f","null","-"],check=True)
pathlib.Path("preview_receipt.json").write_text(json.dumps({"status":"60S_SAMPLE_TECHNICAL_PASS_NOT_FINAL","source_revision":os.environ["GITHUB_SHA"],"frames":600,"fps":10,"duration":60,"sha256":hashlib.sha256(out.read_bytes()).hexdigest()},indent=2)+"\n")
