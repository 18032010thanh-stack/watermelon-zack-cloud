"""Plan and encode B Workbench shards using measured production-resolution timings.
Never render a frame twice when its approved revision/checksum is already verified.
No audio handling on GitHub.
"""
import argparse, hashlib, json, math, os, pathlib, struct, subprocess
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run(args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def plan(a):
    r=json.loads(pathlib.Path(a.release).read_text())
    assert r["visual_qa"]==r["motion_qa"]=="PASS"
    assert r["width"]==1440 and r["height"]==2560 and r["fps"]==30
    assert r["music_source_sha256"]=="4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa"
    for n in ["vector_core_b02.py","scenes_b02.py","timeline_b.json"]:
        assert sha(P/n)==r["source_hashes"][n],n
    spec=json.loads((P/"timeline_b.json").read_text())
    groups={}
    for s in spec["shots"]:
        bounds=groups.setdefault(s["scene"],[s["start"],s["end"]]);bounds[1]=s["end"]
    assert [f for lo,hi in groups.values() for f in range(lo,hi)]==list(range(1800))
    done=set()
    if a.completed:
        c=json.loads(pathlib.Path(a.completed).read_text());assert c["approved_revision"]==r["approved_revision"]
        for x in c["verified_ranges"]:
            lo,hi=x;assert 0<=lo<hi<=1800
            for f in range(lo,hi):assert f not in done;done.add(f)
    jobs=[]
    for scene,(lo,hi) in groups.items():
        m=r["measurements"][scene];assert m["artifact_id"] and m["seconds_per_frame_p90"]>0
        rate=m["seconds_per_frame_p90"];setup=m["setup_seconds"]
        # Measured time and modest risk headroom; avoid excessive setup per frame.
        n=max(1,min(hi-lo,math.floor(max(rate,a.target_seconds-setup-120)/rate)))
        f=lo
        while f<hi:
            if f in done:f+=1;continue
            e=f+1
            while e<hi and e-f<n and e not in done:e+=1
            jobs.append({"scene":scene,"start":f,"end":e,"key":f"{scene}_{f:04d}_{e-1:04d}","estimated_s":round(setup+rate*(e-f)+120)})
            f=e
    assert sorted(f for j in jobs for f in range(j["start"],j["end"]))==sorted(set(range(1800))-done)
    assert 0<len(jobs)<=256
    jobs.sort(key=lambda x:(-x["estimated_s"],x["start"]))
    result={"approved_revision":r["approved_revision"],"matrix":{"include":jobs},"remaining_frames":1800-len(done),"verified_frames":len(done),"nominal_max_parallel":20,"note":"Runner availability can be lower than configured limit"}
    pathlib.Path(a.out).write_text(json.dumps(result,indent=2)+"\n")
def encode(a):
    p=pathlib.Path(a.input);d=json.loads((p/"receipt.json").read_text())
    frames=[x["frame"] for x in d["frames"]]
    assert d["engine"]=="BLENDER_WORKBENCH" and d["no_image_textures"]
    assert frames==list(range(a.start,a.end))
    for x in d["frames"]:
        f=p/x["file"];b=f.read_bytes()
        assert b[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",b[16:24])==(1440,2560)
        assert hashlib.sha256(b).hexdigest()==x["sha256"]
    out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
    v=out/f"{a.scene}_{a.start:04d}_{a.end-1:04d}.mp4"
    run(["ffmpeg","-v","error","-y","-framerate","30","-start_number",a.start,"-i",p/(a.scene+"_%04d.png"),"-frames:v",a.end-a.start,"-an","-vf","scale=iw:ih:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p","-c:v","libx264","-preset","fast","-crf","12","-g","60","-keyint_min","60","-sc_threshold","0","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-movflags","+faststart",v])
    st=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",v],capture_output=True,text=True).stdout)["streams"][0]
    assert (st["width"],st["height"],Fraction(st["avg_frame_rate"]),int(st["nb_read_frames"]))==(1440,2560,30,len(frames))
    run(["ffmpeg","-v","error","-i",v,"-f","null","-"])
    d.update({"source_revision":a.revision,"technical_gate":"PASS","video_sha256":sha(v),"visual_gate":"FINAL_REVIEW_PENDING"})
    (out/"receipt.json").write_text(json.dumps(d,indent=2)+"\n")
p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
q=sub.add_parser("plan");q.add_argument("--release",required=True);q.add_argument("--completed");q.add_argument("--target-seconds",type=int,default=1200);q.add_argument("--out",default="matrix.json")
q=sub.add_parser("encode");q.add_argument("--input",required=True);q.add_argument("--out",required=True);q.add_argument("--scene",required=True);q.add_argument("--start",type=int,required=True);q.add_argument("--end",type=int,required=True);q.add_argument("--revision",required=True)
a=p.parse_args()
if a.action=="plan":plan(a)
else:encode(a)
