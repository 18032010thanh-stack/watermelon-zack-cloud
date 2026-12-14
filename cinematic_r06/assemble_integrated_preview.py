"""Assemble exact 600-frame/60s integrated motion review from native samples."""
import pathlib,json,hashlib,subprocess,os
from fractions import Fraction
items={}
for p in pathlib.Path("collected").rglob("preview_manifest.json"):
    m=json.loads(p.read_text())
    assert m["status"]=="R07_SAMPLED_SHARD_PASS_NOT_FINAL" and m["source_revision"]==os.environ["GITHUB_SHA"]
    key=(m["start"],m["end"]);assert key not in items
    a=m["records"][0];v=p.parent/a["file"]
    assert a["fps"]==10 and a["frames"]==list(range(key[0],key[1],3))
    assert hashlib.sha256(v.read_bytes()).hexdigest()==a["sha256"]
    items[key]=(m,v.resolve())
entries=[items[k] for k in sorted(items)]
assert [i for m,v in entries for i in m["records"][0]["frames"]]==list(range(0,1800,3))
cat=pathlib.Path("preview_concat.txt");cat.write_text("".join("file '"+str(v)+"'\nduration "+f"{(m['end']-m['start'])/30:.9f}\n" for m,v in entries))
out=pathlib.Path("R07_CINEMATIC_60S_SILENT_PREVIEW.mp4")
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(cat),"-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",str(out)],check=True)
q=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_streams","-show_entries","stream=width,height,avg_frame_rate,time_base:frame=best_effort_timestamp","-of","json",str(out)]))
s=q["streams"][0];assert (s["width"],s["height"],s["avg_frame_rate"])==(540,960,"10/1")
assert [int(f["best_effort_timestamp"])*Fraction(s["time_base"]) for f in q["frames"]]==[Fraction(i,10) for i in range(600)]
subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(out),"-f","null","-"],check=True)
pathlib.Path("preview_receipt.json").write_text(json.dumps({"status":"R07_COMPLETE_INTEGRATED_PREVIEW_TECHNICAL_PASS_NOT_FINAL","source_revision":os.environ["GITHUB_SHA"],"width":540,"height":960,"fps":10,"frames":600,"duration":60,"sha256":hashlib.sha256(out.read_bytes()).hexdigest()},indent=2)+"\n")
