"""Patch the full R03 master with ONLY new BD02 and rendered Blender text.
No AI imagery. No rerender of unrelated scenes. Verify exact frame count,
timestamps, and decoded pixel identity for all untouched original ranges.
The output remains a visual candidate until full visual/audio review.
"""
import argparse,hashlib,json,pathlib,subprocess,struct,shutil,zlib,os,re,tempfile
p=argparse.ArgumentParser()
p.add_argument("--base",required=True);p.add_argument("--base-report",required=True)
p.add_argument("--replacements",required=True);p.add_argument("--speech",required=True)
p.add_argument("--cues",default="built_different_v2/r03/dialogue_cues_r04.json")
p.add_argument("--out",default="BUILT_DIFFERENT_R04_VISUAL_CANDIDATE.mp4")
a=p.parse_args()
base=pathlib.Path(a.base).resolve();out=pathlib.Path(a.out).resolve()
rep=pathlib.Path(a.replacements);speech=pathlib.Path(a.speech)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ff(args):subprocess.run(["ffmpeg","-v","error","-y",*map(str,args)],check=True)
def probe(p):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(p)]))["streams"][0]
def check_video(p,n):
    d=probe(p)
    assert (d["width"],d["height"],d["r_frame_rate"],int(d["nb_read_frames"]))==(1440,2560,"30/1",n),(str(p),d)
def hashes(p):
    # Decoded pixel hashes, not container packet hashes, avoid false
    # differences caused by repeated H.264 headers at concat boundaries.
    result=subprocess.check_output(["ffmpeg","-v","error","-i",str(p),"-map","0:v:0","-an","-f","framemd5","-"],text=True)
    return [line.rsplit(",",1)[1].strip() for line in result.splitlines() if line and not line.startswith("#")]
report=json.loads(pathlib.Path(a.base_report).read_text())
assert report["status"]=="SILENT_MASTER_TECHNICAL_PASS_NOT_FINAL"
assert report["revision"]=="R03-CANDIDATE-7778934400c6278f287a"
assert report["frames"]==1800 and report["sha256"]==sha(base)
check_video(base,1800)
original=[(x["start"],x["end"]) for x in report["chunks"]]
assert [f for s,e in original for f in range(s,e)]==list(range(1800))
replacements={}
for f in rep.rglob("shard_manifest.json"):
    d=json.loads(f.read_text())
    assert d["scene"]=="BD02" and d["revision"]=="R04-BD02-e7d1b4a4e42e"
    assert d["status"]=="TECHNICAL_SHARD_PASS"
    s,e=d["start"],d["end"];k=(s,e)
    assert 90<=s<e<=210 and k in original
    v=f.parent/d["video"];assert sha(v)==d["sha256"]
    assert [x["frame"] for x in d["frames"]]==list(range(s,e))
    receipt=json.loads((f.parent/"typing_receipt.json").read_text())
    assert [x["frame"] for x in receipt["frames"]]==list(range(s,e))
    for q in receipt["frames"]:
        for arm in q["typing_qa"]:
            assert abs(arm["upper_length"]-.218)<1e-5 and abs(arm["forearm_length"]-.202)<1e-5 and arm["tip_error"]<1e-5
    if k not in replacements or d["attempt"]>replacements[k][0]["attempt"]:
        replacements[k]=(d,v.resolve())
assert sorted(f for s,e in replacements for f in range(s,e))==list(range(90,210))
cue_doc=json.loads(pathlib.Path(a.cues).read_text())
cues={c["scene"]:c for c in cue_doc["cues"]}
# Screen-space compositor corrections measured on actual R04 sample frames.
# Keep the original Blender-rendered glyphs and per-frame reveal intact.
placement_offsets={"BD02":(-176,-16),"BD03":(0,32)}
layers={};layer_offsets={};selected={}
for f in speech.rglob("dialogue_receipt.json"):
    d=json.loads(f.read_text());scene=d["scene"]
    assert d["status"]=="BLENDER_TRANSPARENT_SPEECH_LAYER_QA_ONLY" and d["cue"]==cues[scene]
    attempt=1
    for part in f.parts:
        if "ATTEMPT_" in part:
            attempt=int(part.rsplit("ATTEMPT_",1)[1]);break
    if scene not in selected or attempt>selected[scene][0]:
        selected[scene]=(attempt,f,d)
assert set(selected)==set(cues)
for scene,(attempt,f,d) in selected.items():
    c=cues[scene]
    assert [x["frame"] for x in d["frames"]]==list(range(c["start"],c["end"]))
    for item in d["frames"]:
        i=item["frame"];png=f.parent/item["file"];b=png.read_bytes()
        assert i not in layers and hashlib.sha256(b).hexdigest()==item["sha256"]
        assert b[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",b[16:24])==(1440,2560) and b[25]==6
        dx,dy=placement_offsets.get(scene,(0,0))
        left=item["left_x"]+dx/1440
        bottom=item["text_bottom_y"]-dy/2560
        assert left>=.04 and left+item["width_fraction"]<=.96,(scene,i,"text horizontal safety")
        assert bottom>=item["anchor_top_y"]+.006 and bottom<.80,(scene,i,"text vertical safety")
        layers[i]=png.resolve();layer_offsets[i]=(dx,dy)
# Only split at existing verified keyframe-aligned shard boundaries.
# Merge consecutive untouched ranges to avoid processing hundreds of files.
ranges=[]
for s,e in original:
    replace=(s,e) in replacements
    overlay=any(i in layers for i in range(s,e))
    if not replace and not overlay and ranges and not ranges[-1][2] and not ranges[-1][3]:
        ps,pe,_,_=ranges[-1];assert pe==s;ranges[-1]=(ps,e,False,False)
    else:ranges.append((s,e,replace,overlay))
assert [f for s,e,_,_ in ranges for f in range(s,e)]==list(range(1800))
# Transparent blank is only an empty RGBA buffer, not a rendered object or image asset.
def blank_png(p):
    def chunk(k,v):return struct.pack(">I",len(v))+k+v+struct.pack(">I",zlib.crc32(k+v)&0xffffffff)
    w,h=1440,2560
    p.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0"*((w*4+1)*h),9))+chunk(b"IEND",b""))
with tempfile.TemporaryDirectory(prefix="r04-patch-") as tmp:
    root=pathlib.Path(tmp);split=root/"base";split.mkdir()
    times=",".join(f"{s/30:.9f}" for s,_,_,_ in ranges[1:])
    ff(["-i",base,"-map","0:v:0","-c","copy","-an","-f","segment","-segment_times",times,
        "-segment_time_delta","0.0005","-reset_timestamps","1","-segment_format","mp4",split/"part_%04d.mp4"])
    parts=sorted(split.glob("part_*.mp4"));assert len(parts)==len(ranges),(len(parts),len(ranges))
    blank=root/"blank.png";blank_png(blank)
    chosen=[];unchanged=set();records=[]
    for i,((s,e,replace,overlay),piece) in enumerate(zip(ranges,parts)):
        check_video(piece,e-s)
        src=replacements[(s,e)][1] if replace else piece
        if replace:check_video(src,e-s)
        dst=src
        if overlay:
            seq=root/f"alpha_{i:04d}";seq.mkdir()
            for f in range(s,e):
                (seq/f"alpha_{f:04d}.png").symlink_to(layers.get(f,blank))
            dst=root/f"patched_{i:04d}.mp4"
            offsets={layer_offsets[f] for f in range(s,e) if f in layer_offsets}
            assert len(offsets)==1
            dx,dy=offsets.pop()
            ff(["-threads","4","-i",src,"-framerate","30","-start_number",str(s),"-i",seq/"alpha_%04d.png",
                "-filter_complex_threads","2","-filter_complex",f"[0:v][1:v]overlay={dx}:{dy}:format=yuv420:alpha=straight,format=yuv420p[out]",
                "-map","[out]","-frames:v",str(e-s),"-an","-c:v","libx264","-threads","4","-preset","medium",
                "-crf","10","-profile:v","high","-pix_fmt","yuv420p","-bf","0","-g","60","-keyint_min","60",
                "-sc_threshold","0","-video_track_timescale","90000","-movflags","+faststart",dst])
            shutil.rmtree(seq)
        elif not replace:unchanged.update(range(s,e))
        check_video(dst,e-s);chosen.append((s,e,dst))
        records.append({"start":s,"end":e,"seated_replacement":replace,"speech_composited":overlay,"sha256":sha(dst)})
    cat=root/"concat.txt"
    cat.write_text("".join("file '"+str(v).replace("'","'\\''")+"'\nduration "+f"{(e-s)/30:.9f}"+"\n" for s,e,v in chosen))
    ff(["-f","concat","-safe","0","-i",cat,"-map","0:v:0","-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",out])
    check_video(out,1800)
    pts=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","json",str(out)]))["frames"]
    assert len(pts)==1800
    maxerr=max(abs(float(f["best_effort_timestamp_time"])-i/30) for i,f in enumerate(pts))
    assert maxerr<.001
    old=hashes(base);new=hashes(out)
    assert len(old)==len(new)==1800
    mismatched=[i for i in unchanged if old[i]!=new[i]]
    assert not mismatched,("Untouched decoded frames changed",mismatched[:20])
    result={"status":"R04_PATCHED_VISUAL_CANDIDATE_NOT_FINAL","base_revision":report["revision"],
            "base_sha256":report["sha256"],"sha256":sha(out),"frames":1800,"fps":30,"width":1440,"height":2560,
            "max_pts_error_seconds":maxerr,"replaced_bd02_frames":120,"speech_frames":len(layers),
            "unchanged_decoded_frames_verified":len(unchanged),"ranges":records,
            "composition_note":"Only speech-bearing intervals receive a high-quality CRF10 encode. Unchanged intervals are copied and decoded-frame hashes are compared.",
            "speech_placement_offsets_px":placement_offsets,
            "remaining_gates":["review new BD02 and speech against the reference","continuous final visual review","private music mux and audio QA"]}
    out.with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="ranges"},indent=2))
