"""Validate and encode a single completed native Blender render shard.
The final assembler reuses verified chunks only; no source audio or images in repo.
"""
import argparse, hashlib, json, os, pathlib, subprocess, struct
p=argparse.ArgumentParser();p.add_argument("--scene",required=True);p.add_argument("--start",type=int,required=True);p.add_argument("--end",type=int,required=True)
p.add_argument("--revision",required=True);p.add_argument("--dir",default="preview");p.add_argument("--out",default="publish");a=p.parse_args()
src=pathlib.Path(a.dir);out=pathlib.Path(a.out);out.mkdir(exist_ok=True,parents=True)
receipt=src/"receipt.json"
r=json.loads(receipt.read_text());frames=r["frames"]
assert r["status"]=="R03_NATIVE_CANDIDATE_NOT_FINAL" and r["scene"]==a.scene and r["samples"]==24 and r["fps"]==30
assert [x["frame"] for x in frames]==list(range(a.start,a.end)),"Incomplete/duplicate shard frames"
hashes=[]
for x in frames:
    fn=src/x["file"];data=fn.read_bytes()
    assert data[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",data[16:24])==(1440,2560)
    hashes.append({"frame":x["frame"],"sha256":hashlib.sha256(data).hexdigest(),"render_seconds":x["render_seconds"]})
chunk=out/f"{a.scene}_{a.start:04d}_{a.end-1:04d}.mp4"
pattern=str(src/(a.scene+"_%04d.png"))
subprocess.run(["ffmpeg","-v","error","-y","-framerate","30","-start_number",str(a.start),"-i",pattern,"-frames:v",str(a.end-a.start),"-an","-c:v","libx264","-preset","medium","-crf","13","-pix_fmt","yuv420p","-profile:v","high","-bf","0","-video_track_timescale","90000","-g","60","-keyint_min","60","-sc_threshold","0","-movflags","+faststart",str(chunk)],check=True)
info=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(chunk)]))["streams"][0]
assert (info["width"],info["height"],info["r_frame_rate"],int(info["nb_read_frames"]))==(1440,2560,"30/1",a.end-a.start)
subprocess.run(["ffmpeg","-v","error","-i",str(chunk),"-f","null","-"],check=True)
d={"status":"TECHNICAL_SHARD_PASS","revision":a.revision,"scene":a.scene,"start":a.start,"end":a.end,"count":len(frames),"width":1440,"height":2560,"fps":30,"attempt":int(os.environ.get("GITHUB_RUN_ATTEMPT","1")),"video":chunk.name,"sha256":hashlib.sha256(chunk.read_bytes()).hexdigest(),"frames":hashes}
(out/"shard_manifest.json").write_text(json.dumps(d,indent=2)+"\n")
print(json.dumps({k:v for k,v in d.items() if k!="frames"},indent=2))
