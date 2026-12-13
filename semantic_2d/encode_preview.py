"""Encode the exact R04 sampled timeline plus contiguous motion tests.
Every encoded frame comes from the verified native Blender render receipt.
No interpolation, no reference-pixel imagery, no public music.
"""
import argparse,json,pathlib,hashlib,subprocess,os
p=argparse.ArgumentParser()
p.add_argument("--src",required=True);p.add_argument("--out",required=True)
p.add_argument("--start",type=int,required=True);p.add_argument("--end",type=int,required=True)
p.add_argument("--proof",required=True)
a=p.parse_args();src=pathlib.Path(a.src).resolve();out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
assert a.start%3==a.end%3==0 and 0<=a.start<a.end<=1800
ranges=[tuple(map(int,q.split("-"))) for q in a.proof.split(",") if q]
sample=list(range(a.start,a.end,3))
expected=set(sample)
for s,e in ranges:
    assert a.start<=s<=e<a.end
    expected.update(range(s,e+1))
r=json.loads((src/"render_receipt.json").read_text())
assert r["status"]=="SEMANTIC_2D_TECHNICAL_PREVIEW_NOT_FINAL" and not r["reference_pixels_used"] and not r["qms_used"] and r["no_image_textures"] and r["engine"]=="CYCLES"
assert (r["width"],r["height"],r["fps"])==(360,640,30)
assert [f["frame"] for f in r["frames"]]==sorted(expected)
for f in r["frames"]:
    assert hashlib.sha256((src/f["file"]).read_bytes()).hexdigest()==f["sha256"]
def encode(ids,rate,name):
    seq=out.parent/("seq_"+name);seq.mkdir(exist_ok=True)
    for i,f in enumerate(ids):
        target=seq/f"{i:06d}.png";target.unlink(missing_ok=True);target.symlink_to(src/f"{f:06d}.png")
    dest=out/(name+".mp4")
    subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(rate),"-start_number","0","-i",str(seq/"%06d.png"),"-frames:v",str(len(ids)),"-an","-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p","-bf","0","-g","60","-sc_threshold","0","-video_track_timescale","90000","-movflags","+faststart",str(dest)],check=True)
    q=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames","-of","json",str(dest)]))["streams"][0]
    assert (q["width"],q["height"],q["avg_frame_rate"],int(q["nb_read_frames"]))==(360,640,f"{rate}/1",len(ids)),q
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(dest),"-f","null","-"],check=True)
    return {"file":dest.name,"sha256":hashlib.sha256(dest.read_bytes()).hexdigest(),"fps":rate,"frames":ids}
records=[encode(sample,10,"TIMELINE_SAMPLE_10FPS")]
for s,e in ranges:records.append(encode(list(range(s,e+1)),30,f"PROOF_{s:04d}_{e:04d}_30FPS"))
(out/"preview_manifest.json").write_text(json.dumps({"status":"SAMPLED_MOTION_TECHNICAL_PASS_NOT_VISUAL_APPROVAL","source_revision":r["source_revision"],"start":a.start,"end":a.end,"records":records,"native_geometry_receipt_sha256":hashlib.sha256((src/"render_receipt.json").read_bytes()).hexdigest()},indent=2)+"\n")
(out/"render_receipt.json").write_bytes((src/"render_receipt.json").read_bytes())
