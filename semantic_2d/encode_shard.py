"""Encode one validated native semantic 2D Blender shard, no music.
Only matching, exact continuous frame coverage can be assembled later.
"""
import argparse, pathlib, subprocess, json, hashlib, os
p=argparse.ArgumentParser();p.add_argument("--start",type=int,required=True);p.add_argument("--end",type=int,required=True)
p.add_argument("--revision",required=True);p.add_argument("--src",default="preview");p.add_argument("--out",default="publish");a=p.parse_args()
src=pathlib.Path(a.src);out=pathlib.Path(a.out);out.mkdir(exist_ok=True,parents=True)
r=json.loads((src/"render_receipt.json").read_text())
release_path=pathlib.Path(__file__).with_name("full-release.json")
release=json.loads(release_path.read_text())
assert release["revision"]==a.revision and r["samples"]==release["samples"]
assert r["source_revision"]==os.environ["GITHUB_SHA"]
assert r["font_sha256"]=="a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"
assert r["status"]=="SEMANTIC_2D_TECHNICAL_PREVIEW_NOT_FINAL" and r["no_image_textures"] and not r["reference_pixels_used"] and not r["qms_used"]
assert r["engine"]=="CYCLES" and r["fps"]==30 and (r["width"],r["height"])==(1440,2560)
assert [f["frame"] for f in r["frames"]]==list(range(a.start,a.end))
for f in r["frames"]:
    p=src/f"{f['frame']:06d}.png";assert hashlib.sha256(p.read_bytes()).hexdigest()==f["sha256"]
chunk=out/f"S2D_{a.start:06d}_{a.end-1:06d}.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-framerate","30","-start_number",str(a.start),"-i",str(src/"%06d.png"),"-frames:v",str(a.end-a.start),"-vf","scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p","-an","-c:v","libx264","-preset","fast","-crf","12","-threads","4","-bf","0","-g","60","-keyint_min","60","-sc_threshold","0","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-video_track_timescale","90000","-movflags","+faststart",str(chunk)],check=True)
j=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(chunk)]))["streams"][0]
assert (j["width"],j["height"],j["avg_frame_rate"],int(j["nb_read_frames"]))==(1440,2560,"30/1",a.end-a.start)
subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(chunk),"-f","null","-"],check=True)
m={"status":"SEMANTIC_SHARD_TECHNICAL_PASS","revision":a.revision,"start":a.start,"end":a.end,"fps":30,"width":1440,"height":2560,"video":chunk.name,"sha256":hashlib.sha256(chunk.read_bytes()).hexdigest(),"frames":r["frames"],"source_revision":r["source_revision"],"samples":r["samples"],"attempt":int(__import__("os").environ.get("GITHUB_RUN_ATTEMPT","1"))}
(out/"shard_manifest.json").write_text(json.dumps(m,indent=2)+"\n")
print("SEMANTIC_SHARD_TECHNICAL_PASS",a.start,a.end)
