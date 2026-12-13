"""R06 selective candidate plan and lossless shard assembly.

This workflow accepts only actual command-diff evidence and explicit visual
candidate approval for the same scene/shader. Original R05B artifacts remain
immutable. Audio is muxed privately after downloading the silent candidate.
"""
import hashlib, io, json, os, re, struct, subprocess, sys, zipfile
from pathlib import Path

BASE_RUN=49109879518
BASE_HEAD="e3074db47c1c36eedca92efe9a4eecc00ec9264e"
BASE_SOURCE="33bb2e213236f51eb169067f0ed67e19015bbd8ce4621e2810d983622bad58ab"
REPO=os.environ["GITHUB_REPOSITORY"]
RUN=os.environ["GITHUB_RUN_ID"]
HEAD=os.environ["GITHUB_SHA"]
def sha(data):return hashlib.sha256(data).hexdigest()
def gh(path):return subprocess.check_output(["gh","api",f"repos/{REPO}/{path}"])
def api(path):return json.loads(gh(path))
def artifacts(run):return api(f"actions/runs/{run}/artifacts?per_page=100")["artifacts"]
def download(artifact):
    assert not artifact["expired"]
    data=gh(f'actions/artifacts/{artifact["id"]}/zip')
    assert sha(data)==artifact["digest"].removeprefix("sha256:"),artifact["id"]
    z=zipfile.ZipFile(io.BytesIO(data));assert z.testzip() is None
    return z
def combined_source():
    return sha(Path("done-replica/scene.py").read_bytes()+b"\0"+Path("done-replica/native_fx.py").read_bytes())
def load_plan():
    approval=json.loads(Path("done-replica/RENDER_PATCH_APPROVED.json").read_text())
    source=combined_source()
    assert approval["combined_source_sha256"]==source
    assert approval["still_review"]==approval["motion_review"]=="PASS_FOR_PATCH_CANDIDATE"
    assert approval["visual_acceptance"]=="PENDING_FULL_VIDEO_REVIEW"
    qa=api(f'actions/runs/{approval["risk_run_id"]}')
    assert qa["conclusion"]=="success" and qa["head_sha"]==approval["reviewed_commit"]
    candidates=[a for a in artifacts(qa["id"]) if a["id"]==approval["command_diff_artifact_id"]]
    assert len(candidates)==1
    art=candidates[0]
    assert art["name"].startswith("done-r06-command-diff-attempt")
    assert art["digest"]=="sha256:"+approval["command_diff_zip_sha256"]
    with download(art) as z: report=json.loads(z.read("command_diff.json"))
    assert report["status"]=="COMMAND_STATE_REGRESSION_PASS_NOT_VISUAL_ACCEPTANCE"
    assert (report["baseline_commit"],report["baseline_run_id"],report["baseline_source_sha256"],report["combined_source_sha256"])==(BASE_HEAD,BASE_RUN,BASE_SOURCE,source)
    rows=report["frame_hashes"];assert [r["frame"] for r in rows]==list(range(1104))
    for r in rows:
        assert re.fullmatch(r"[0-9a-f]{64}",r["r05b"]) and re.fullmatch(r"[0-9a-f]{64}",r["r06"])
        assert r["changed"]==(r["r05b"]!=r["r06"])
    changed=[r["frame"] for r in rows if r["changed"]]
    assert len(changed)==report["changed_frames"]
    matrix=[];reuse=[]
    for i in range(24):
        a=i*46;e=a+46;n=f"{i:02d}"
        if any(r["changed"] for r in rows[a:e]):matrix.append(dict(id=n,start=a,end=e))
        else:reuse.append(n)
    assert reuse==report["reuse_shards"] and [r["id"] for r in matrix]==report["rerender_shards"]
    assert matrix,"No altered shards; use existing full candidate"
    base=api(f"actions/runs/{BASE_RUN}")
    assert base["head_sha"]==BASE_HEAD and base["status"]=="completed"
    return source,matrix,reuse,report
def select_shards(run,prefix):
    picked={}
    for a in artifacts(run):
        m=re.fullmatch(re.escape(prefix)+r"(\d\d)-attempt(\d+)",a["name"])
        if not m or a["expired"]:continue
        n,k=m[1],int(m[2])
        if n not in picked or k>picked[n][0]:picked[n]=(k,a)
    return picked
def run(args):return subprocess.check_output(args,stderr=subprocess.STDOUT)
def framehash(path):
    data=run(["ffmpeg","-v","error","-xerror","-threads","4","-i",str(path),"-map","0:v:0","-an","-pix_fmt","yuv420p","-c:v","rawvideo","-threads","2","-f","framehash","-hash","sha256","-"]).decode()
    return [l.rsplit(",",1)[-1].strip() for l in data.splitlines() if l.strip() and not l.startswith("#")]
def probe(path):
    return json.loads(run(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",str(path)]))
def verify_segment(n,attempt,art,expected_head,expected_source,expected_run,dest):
    a=int(n)*46;e=a+46
    with download(art) as z:
        r=json.loads(z.read("receipt.json"));v=z.read("segment.mp4")
        assert (r["sha"],r["source_sha256"],str(r["run_id"]),int(r["run_attempt"]),r["shard"],r["start"],r["end"],r["status"])==(expected_head,expected_source,str(expected_run),attempt,n,a,e,"TECHNICAL_PASS")
        assert (r["width"],r["height"],r["fps"],r["samples"])==(1440,2560,30,32)
        assert r["segment_sha256"]==sha(v) and r["segment_bytes"]==len(v)
        assert [x["frame"] for x in r["frames"]]==list(range(a,e))
        for f in (a,a+23,e-1):
            name=f"frame_{f:06d}.png";p=z.read(name)
            assert p[:8]==bytes.fromhex("89504e470d0a1a0a") and struct.unpack(">II",p[16:24])==(1440,2560)
            assert sha(p)==r["frames"][f-a]["sha256"]
            (Path("delivery/stills")/name).write_bytes(p)
    dest.write_bytes(v)
    p=probe(dest)["streams"][0]
    assert (p["width"],p["height"],p["avg_frame_rate"],int(p["nb_read_frames"]))==(1440,2560,"30/1",46)
    hashes=framehash(dest);assert len(hashes)==46
    r.update(artifact_id=art["id"],artifact_digest=art["digest"],disposition="REUSED_R05B" if str(expected_run)==str(BASE_RUN) else "RENDERED_R06")
    print("VERIFIED_SHARD",n,r["disposition"],flush=True)
    return r,hashes
def assemble():
    source,matrix,reuse,report=load_plan()
    original=select_shards(BASE_RUN,"done-full-shard-")
    corrected=select_shards(RUN,"done-r06-patch-shard-")
    assert set(original)=={f"{i:02d}" for i in range(24)}
    assert set(corrected)=={r["id"] for r in matrix}
    seg=Path("segments");seg.mkdir(exist_ok=True)
    Path("delivery/stills").mkdir(parents=True,exist_ok=True)
    receipts=[];expected_hashes=[];lines=[]
    for i in range(24):
        n=f"{i:02d}";dest=seg/f"{n}.mp4"
        if n in reuse:
            attempt,art=original[n];head=BASE_HEAD;src=BASE_SOURCE;rid=BASE_RUN
        else:
            attempt,art=corrected[n];head=HEAD;src=source;rid=RUN
        r,h=verify_segment(n,attempt,art,head,src,rid,dest)
        receipts.append(r);expected_hashes.extend(h);lines.append(f"file '{dest.resolve()}'\nduration {46/30:.12f}\n")
    assert [x["frame"] for r in receipts for x in r["frames"]]==list(range(1104))
    listing=seg/"list.txt";listing.write_text("".join(lines))
    out=Path("delivery/DONE_R06_PATCH_CANDIDATE_SILENT.mp4")
    run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),"-map","0:v:0","-c:v","copy","-bsf:v","setts=pts=round(PTS/3000)*3000:dts=round(DTS/3000)*3000:duration=3000","-video_track_timescale","90000","-movflags","+faststart",str(out)])
    p=probe(out);v=p["streams"][0]
    assert (v["width"],v["height"],v["avg_frame_rate"],v["r_frame_rate"],int(v["nb_read_frames"]),int(v["duration_ts"]),v["time_base"])==(1440,2560,"30/1","30/1",1104,3312000,"1/90000")
    pts=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp","-of","json",str(out)]))["frames"]
    assert [int(r["best_effort_timestamp"]) for r in pts]==list(range(0,3312000,3000))
    assert framehash(out)==expected_hashes,"Decoded output differs from selected original/replacement shards"
    (Path("delivery")/"assembly_receipt.json").write_text(json.dumps(dict(status="TECHNICAL_PASS_NOT_VISUAL_ACCEPTANCE",source=source,baseline=BASE_SOURCE,reused_shards=reuse,rerendered_shards=[r["id"] for r in matrix],frame_count=1104,sha256=sha(out.read_bytes()),decoded_frame_hashes=expected_hashes,probe=p,receipts=receipts,audio="PRIVATE_MUX_REQUIRED"),indent=2))
    print("R06_PATCH_ASSEMBLY_TECHNICAL_PASS",flush=True)
if __name__=="__main__":
    if sys.argv[1]=="plan":
        source,matrix,reuse,report=load_plan()
        with open(os.environ["GITHUB_OUTPUT"],"a") as out:
            out.write("matrix="+json.dumps({"include":matrix},separators=(",",":"))+"\nsource_hash="+source+"\n")
        print("R06_SELECTIVE_PLAN",json.dumps(dict(render=matrix,reuse=reuse,changed_frames=report["changed_frames"])),flush=True)
    elif sys.argv[1]=="assemble":assemble()
    else:raise ValueError("Expected plan or assemble")
