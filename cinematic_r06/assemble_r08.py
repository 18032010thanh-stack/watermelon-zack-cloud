"""Assemble only exact matching complete proof shots, no copyrighted music."""
import pathlib,json,hashlib,subprocess,os
from fractions import Fraction
from collections import defaultdict
groups=defaultdict(list);out=pathlib.Path("proofs");out.mkdir(exist_ok=True)
for p in pathlib.Path("collected").rglob("motion_manifest.json"):
    m=json.loads(p.read_text());assert m["status"]=="R08_MOTION_SHARD_TECHNICAL_PASS_NOT_VISUAL_APPROVAL" and m["source_revision"]==os.environ["GITHUB_SHA"]
    v=p.parent/m["video"];assert hashlib.sha256(v.read_bytes()).hexdigest()==m["sha256"]
    assert [q["frame"] for q in m["frames"]]==list(range(m["start"],m["end"]))
    groups[m["shot"]].append((m,v.resolve()))
assert set(groups)=={"A","B"}
receipts=[]
for shot,start,end in [("A",174,365),("B",841,1021)]:
    items=sorted(groups[shot],key=lambda x:x[0]["start"])
    assert [f for m,v in items for f in range(m["start"],m["end"])]==list(range(start,end))
    cat=out/(shot+".concat.txt")
    cat.write_text("".join("file '"+str(v)+"'\nduration "+f"{(m['end']-m['start'])/30:.9f}\n" for m,v in items))
    v=out/f"R08_TEST_{shot}_30FPS.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(cat),"-c:v","copy","-an","-video_track_timescale","90000","-movflags","+faststart",str(v)],check=True)
    q=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_streams","-show_entries","stream=width,height,avg_frame_rate,time_base:frame=best_effort_timestamp","-of","json",str(v)]))
    s=q["streams"][0];assert (s["width"],s["height"],s["avg_frame_rate"])==(720,1280,"30/1")
    assert [int(f["best_effort_timestamp"])*Fraction(s["time_base"]) for f in q["frames"]]==[Fraction(i,30) for i in range(end-start)]
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(v),"-f","null","-"],check=True)
    receipts.append({"shot":shot,"start":start,"end":end,"frame_count":end-start,"duration":(end-start)/30,"file":v.name,"sha256":hashlib.sha256(v.read_bytes()).hexdigest()})
(out/"proof_receipt.json").write_text(json.dumps({"status":"R08_TWO_COMPLETE_PROOFS_AWAIT_VISUAL_REVIEW_NOT_FINAL","source_revision":os.environ["GITHUB_SHA"],"proofs":receipts},indent=2)+"\n")
