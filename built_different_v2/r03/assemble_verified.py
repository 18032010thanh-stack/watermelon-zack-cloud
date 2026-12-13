"""R03 stream-copy assembly of exact verified ranges, with retry deduplication.
No frame synthesis, interpolation, or visual quality reduction.
"""
import argparse,hashlib,json,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--revision",required=True);p.add_argument("--out",default="BUILT_DIFFERENT_R03_SILENT_MASTER.mp4");p.add_argument("--frames",type=int,default=1800);a=p.parse_args()
out=pathlib.Path(a.out).resolve();root=pathlib.Path(a.root)
chosen={};ignored=[]
for m in sorted(root.rglob("shard_manifest.json")):
    d=json.loads(m.read_text())
    assert d["status"]=="TECHNICAL_SHARD_PASS" and d["revision"]==a.revision
    assert (d["width"],d["height"],d["fps"])==(1440,2560,30)
    key=(d["start"],d["end"]);assert 0<=key[0]<key[1]<=a.frames
    assert d["count"]==key[1]-key[0]
    assert [f["frame"] for f in d["frames"]]==list(range(*key))
    v=m.parent/d["video"];assert v.is_file() and hashlib.sha256(v.read_bytes()).hexdigest()==d["sha256"]
    item=(d,v.resolve())
    if key in chosen:
        prior=chosen[key]
        # Only choose a later valid attempt for an identical interval and
        # exact source identity. Different intervals must never overlap.
        assert prior[0]["scene"]==d["scene"]
        if int(d.get("attempt",1))<=int(prior[0].get("attempt",1)):
            ignored.append(str(v));continue
        ignored.append(str(prior[1]))
    chosen[key]=item
entries=[chosen[k] for k in sorted(chosen)]
assert [f for d,v in entries for f in range(d["start"],d["end"])]==list(range(a.frames)),"Missing or overlapping verified intervals"
cat=out.parent/"verified_chunks.txt"
def escaped(path):return str(path).replace("'","'\\''")
cat.write_text("".join("file '"+escaped(v)+"'\nduration "+format((d["end"]-d["start"])/30,".9f")+"\n" for d,v in entries))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(cat),"-map","0:v:0","-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",str(out)],check=True)
probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(out)]))["streams"][0]
assert (probe["width"],probe["height"],probe["r_frame_rate"],int(probe["nb_read_frames"]))==(1440,2560,"30/1",a.frames)
assert abs(float(probe["duration"])-a.frames/30)<.005
timestamps=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","json",str(out)]))["frames"]
pts=[float(f["best_effort_timestamp_time"]) for f in timestamps];assert len(pts)==a.frames
max_error=max(abs(t-i/30) for i,t in enumerate(pts));assert max_error<.001,max_error
subprocess.run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"],check=True)
report={"status":"SILENT_MASTER_TECHNICAL_PASS_NOT_FINAL","revision":a.revision,"frames":a.frames,"fps":30,"duration":float(probe["duration"]),"width":1440,"height":2560,"max_pts_error_seconds":max_error,"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"duplicate_attempts_ignored":ignored,"chunks":[{"start":d["start"],"end":d["end"],"sha256":d["sha256"]} for d,v in entries],"remaining_gates":["continuous full-rate visual review","private music mux","continuous audio and sync review"]}
out.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="chunks"},indent=2))
