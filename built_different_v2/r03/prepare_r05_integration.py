"""Integrate verified corrected BD02 and verified native R05 glyphs.
No Blender scene render here. Keep all unaffected source chunks byte-for-byte.
Default is plan-only; --execute requires complete, nonoverlapping coverage.
Dramatized speech is not historical quotation. Silent candidate, not final.
"""
import argparse,hashlib,json,pathlib,subprocess,shutil,math,sys
from fractions import Fraction
from PIL import Image
from compose_r07_speech import Layer
HERE=pathlib.Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def command(args):return subprocess.run(list(map(str,args)),check=True)
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(path)]))["streams"][0]
def gather(root,revision,replacement):
    chosen={}
    for m in sorted(pathlib.Path(root).rglob("shard_manifest.json")):
        d=load(m)
        assert d["status"]=="TECHNICAL_SHARD_PASS" and d["revision"]==revision,(m,d.get("revision"))
        start,end=d["start"],d["end"];assert 0<=start<end<=1800
        assert (d["width"],d["height"],d["fps"],d["count"])==(1440,2560,30,end-start)
        assert [f["frame"] for f in d["frames"]]==list(range(start,end))
        path=m.parent/d["video"];assert path.is_file() and digest(path)==d["sha256"]
        if replacement:
            assert d["scene"]=="BD02" and 90<=start<end<=210
            q=load(m.parent/"typing_receipt.json")
            assert [f["frame"] for f in q["frames"]]==list(range(start,end))
            assert q["scene"]=="BD02" and (q["width"],q["height"],q["fps"])==(1440,2560,30)
        elif d["scene"]=="BD02":
            # Exclude outdated seated geometry in the locked R03 candidate.
            assert 90<=start<end<=210
            continue
        key=(start,end)
        if key not in chosen or d.get("attempt",1)>chosen[key][0].get("attempt",1):
            chosen[key]=(d,path.resolve())
    return list(chosen.values())
def encode(path,d,layer,dest):
    """Decode just the affected H264 interval, composite rendered glyph pixels,
    and encode it using the locked R03 profile. No frame interpolation."""
    start,end=d["start"],d["end"]
    vf=probe(path)
    assert (int(vf["width"]),int(vf["height"]),vf["avg_frame_rate"],int(vf["nb_read_frames"]))==(1440,2560,"30/1",end-start)
    decoder=subprocess.Popen(["ffmpeg","-v","error","-i",str(path),"-map","0:v:0","-pix_fmt","rgb24","-f","rawvideo","-"],stdout=subprocess.PIPE)
    encoder=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1440x2560","-r","30","-i","-","-frames:v",str(end-start),"-an","-c:v","libx264","-preset","medium","-crf","13","-pix_fmt","yuv420p","-profile:v","high","-bf","0","-video_track_timescale","90000","-g","60","-keyint_min","60","-sc_threshold","0","-movflags","+faststart",str(dest)],stdin=subprocess.PIPE)
    try:
        for f in range(start,end):
            size=1440*2560*3
            data=decoder.stdout.read(size)
            assert len(data)==size,(f,len(data))
            im=Image.frombytes("RGB",(1440,2560),data)
            encoder.stdin.write(layer.apply(im,f).tobytes())
        assert not decoder.stdout.read(1),"Unexpected extra frame"
        encoder.stdin.close()
        assert decoder.wait()==0 and encoder.wait()==0
    except BaseException:
        decoder.kill();encoder.kill();decoder.wait();encoder.wait()
        raise
    q=probe(dest)
    assert (q["width"],q["height"],q["r_frame_rate"],int(q["nb_read_frames"]))==(1440,2560,"30/1",end-start)
    command(["ffmpeg","-v","error","-i",dest,"-f","null","-"])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--original",required=True);p.add_argument("--original-revision",required=True)
    p.add_argument("--replacement",required=True);p.add_argument("--replacement-revision",default="R04-BD02-e7d1b4a4e42e")
    p.add_argument("--speech",required=True);p.add_argument("--out",required=True);p.add_argument("--execute",action="store_true")
    a=p.parse_args();out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    spec=HERE/"speech_r07_cues.json";layout=load(HERE/"speech_r07_layout.json")
    assert layout["base_spec_sha256"]==digest(spec)
    layer=Layer(spec,a.speech)
    for cue in layer.s["cues"]:
        if cue["id"] in layout["center_overrides"]:cue["center"]=layout["center_overrides"][cue["id"]]
    entries=gather(a.original,a.original_revision,False)+gather(a.replacement,a.replacement_revision,True)
    entries.sort(key=lambda x:x[0]["start"])
    seen=set();plan=[]
    for d,v in entries:
        s,e=d["start"],d["end"];fs=set(range(s,e));assert not seen.intersection(fs),"overlapping intervals";seen.update(fs)
        affected=[f for f in range(s,e) if layer.cue(f)]
        plan.append({"start":s,"end":e,"scene":d["scene"],"source":str(v),"source_sha256":d["sha256"],"source_revision":d["revision"],"affected_frames":affected,"action":"COMPOSITE_NATIVE_SPEECH" if affected else "KEEP_SOURCE_BYTES"})
    missing=sorted(set(range(1800))-seen)
    report={"status":"R05_INTEGRATION_PLAN_NOT_FINAL","verified_frames":len(seen),"missing_frames":missing,"affected_frames":sum(len(p["affected_frames"]) for p in plan),"layout_sha256":digest(HERE/"speech_r07_layout.json"),"spec_sha256":digest(spec),"ranges":plan}
    (out/"integration_plan.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Verified",len(seen),"Missing",len(missing),"Affected",report["affected_frames"],"shards",len(entries),flush=True)
    if not a.execute:return
    assert not missing,"Do not assemble incomplete candidate"
    assert sorted(seen)==list(range(1800))
    published=[]
    for (d,v),item in zip(entries,plan):
        if item["action"]=="COMPOSITE_NATIVE_SPEECH":
            dest=out/f"R05_{d['scene']}_{d['start']:04d}_{d['end']-1:04d}.mp4"
            encode(v,d,layer,dest)
        else:
            dest=v
            assert digest(dest)==d["sha256"]
        published.append((d,dest,digest(dest)))
    cat=out/"concat.txt"
    cat.write_text("".join("file '"+str(v).replace("'","'\\''")+"'\nduration "+format((d["end"]-d["start"])/30,".9f")+"\n" for d,v,_ in published))
    master=out/"BUILT_DIFFERENT_R05_SILENT_CANDIDATE.mp4"
    command(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",cat,"-map","0:v:0","-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",master])
    info=probe(master)
    assert (info["width"],info["height"],info["r_frame_rate"],int(info["nb_read_frames"]))==(1440,2560,"30/1",1800)
    pts=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","json",str(master)]))["frames"]
    assert len(pts)==1800 and max(abs(float(x["best_effort_timestamp_time"])-i/30) for i,x in enumerate(pts))<.001
    command(["ffmpeg","-v","error","-i",master,"-f","null","-"])
    report.update(status="R05_SILENT_CANDIDATE_TECHNICAL_PASS_NOT_FINAL",master_sha256=digest(master),duration=60,frames=1800,remaining=["full visual playback QA","private original Fearless Funk mux","audio review"],published=[{"start":d["start"],"end":d["end"],"sha256":h} for d,v,h in published])
    (out/"integration_receipt.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
