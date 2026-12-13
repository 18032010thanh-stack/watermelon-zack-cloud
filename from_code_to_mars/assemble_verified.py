"""Reassemble exactly 1800 verified frames from independently rendered chunks.
Does not re-encode video. Reject mixed source revisions, corruption, overlap/gaps.
"""
import argparse, hashlib, json, pathlib, subprocess
p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--revision",required=True);p.add_argument("--out",default="MARS_SILENT_MASTER.mp4");a=p.parse_args()
root=pathlib.Path(a.root);out=pathlib.Path(a.out).resolve();entries=[]
for m in root.rglob("shard_manifest.json"):
    d=json.loads(m.read_text())
    assert d["status"]=="TECHNICAL_SHARD_PASS" and d["revision"]==a.revision
    assert d["width"]==1440 and d["height"]==2560 and d["fps"]==30
    v=m.parent/d["video"]
    assert v.is_file() and hashlib.sha256(v.read_bytes()).hexdigest()==d["sha256"]
    assert [f["frame"] for f in d["frames"]]==list(range(d["start"],d["end"]))
    entries.append((d,v.resolve()))
entries.sort(key=lambda z:z[0]["start"])
assert entries,"No verified chunks"
assert [f for d,v in entries for f in range(d["start"],d["end"])]==list(range(1800)),"Missing/overlapping/duplicate frames"
concat=out.parent/"verified_chunks.txt"
def escaped(path):return str(path).replace("'","'\\''")
concat.write_text("".join("file '"+escaped(v)+"'\n" for d,v in entries))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(concat),"-c:v","copy","-an","-movflags","+faststart",str(out)],check=True)
probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(out)]))["streams"][0]
assert (probe["width"],probe["height"],probe["r_frame_rate"],int(probe["nb_read_frames"]))==(1440,2560,"30/1",1800)
assert abs(float(probe["duration"])-60)<.04
subprocess.run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"],check=True)
report={"status":"SILENT_MASTER_TECHNICAL_PASS_NOT_FINAL","revision":a.revision,"frames":1800,"fps":30,"duration":float(probe["duration"]),"width":1440,"height":2560,"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"chunks":[{"start":d["start"],"end":d["end"],"sha256":d["sha256"]} for d,v in entries],"remaining_gates":["continuous final visual playback","private licensed music mux","audio sync/level and playback"]}
out.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
