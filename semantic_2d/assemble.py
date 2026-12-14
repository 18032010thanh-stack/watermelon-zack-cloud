"""Assemble exact matching verified ranges. Refuse gaps and mixed revisions."""
import argparse, pathlib, subprocess, json, hashlib, os
from fractions import Fraction
p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--revision",required=True);p.add_argument("--out",default="SEMANTIC_2D_SILENT_MASTER.mp4");a=p.parse_args()
release=json.loads(pathlib.Path(__file__).with_name("full-release.json").read_text())
assert release["revision"]==a.revision
entries=[];chosen={};sources=set()
for m in pathlib.Path(a.root).rglob("shard_manifest.json"):
    d=json.loads(m.read_text())
    assert d["status"]=="SEMANTIC_SHARD_TECHNICAL_PASS" and d["revision"]==a.revision
    assert (d["width"],d["height"],d["fps"])==(1440,2560,30)
    assert d["samples"]==release["samples"]
    sources.add(d["source_revision"])
    if os.environ.get("GITHUB_SHA"):assert d["source_revision"]==os.environ["GITHUB_SHA"]
    v=m.parent/d["video"];assert hashlib.sha256(v.read_bytes()).hexdigest()==d["sha256"]
    assert [f["frame"] for f in d["frames"]]==list(range(d["start"],d["end"]))
    key=(d["start"],d["end"])
    old=chosen.get(key)
    if old is None or d.get("attempt",1)>old[0].get("attempt",1):chosen[key]=(d,v.resolve())
assert len(sources)==1,"Mixed render commits"
entries=list(chosen.values())
entries.sort(key=lambda z:z[0]["start"])
assert [f for d,v in entries for f in range(d["start"],d["end"])]==list(range(1800)),"Incomplete or duplicate frame range"
out=pathlib.Path(a.out).resolve();lst=out.with_suffix(".concat.txt")
lst.write_text("".join("file '"+str(v).replace("'","'\\''")+"'\n"+f"duration {(d['end']-d['start'])/30:.9f}\n" for d,v in entries))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(lst),"-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",str(out)],check=True)
r=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_streams","-show_entries","stream=width,height,time_base,avg_frame_rate:frame=best_effort_timestamp","-of","json",str(out)]))
s=r["streams"][0];tb=Fraction(s["time_base"]);assert (s["width"],s["height"],s["avg_frame_rate"])==(1440,2560,"30/1")
pts=[int(f["best_effort_timestamp"])*tb for f in r["frames"]];assert pts==[Fraction(i,30) for i in range(1800)]
subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(out),"-f","null","-"],check=True)
m={"status":"SEMANTIC_2D_SILENT_MASTER_TECHNICAL_PASS_NOT_FINAL","revision":a.revision,"source_revision":next(iter(sources)),"samples":release["samples"],"frames":1800,"fps":30,"duration":60,"width":1440,"height":2560,"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"shards":[{"start":d["start"],"end":d["end"],"sha256":d["sha256"]} for d,v in entries],"remaining":["private music mux","full playback and audiovisual QA"]}
out.with_suffix(".json").write_text(json.dumps(m,indent=2)+"\n")
print(json.dumps(m,indent=2))
