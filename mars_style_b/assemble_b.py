"""Check and assemble original-style B preview or final segment artifacts.

Does not render anything. Run privately for soundtrack mux; source audio is
never committed or uploaded to a public workflow. Mixed revisions are forbidden unless an explicit scene-level replacement selection is supplied.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path
from fractions import Fraction
p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--revision");p.add_argument("--selection",help="JSON mapping of scene to exact revision")
p.add_argument("--mode",choices=["preview","final"],default="preview")
p.add_argument("--music");p.add_argument("--out",required=True);a=p.parse_args()
root=Path(a.root);out=Path(a.out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
fps=10 if a.mode=="preview" else 30
step=30//fps;target=list(range(0,1800,step))
expected_size=(360,640) if a.mode=="preview" else (1440,2560)
def sha(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run(args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def probe(path):
    j=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",path],capture_output=True,text=True).stdout)
    v=j["streams"][0];return v
BOUNDS={"SC01":(0,222),"SC02":(222,443),"SC03":(443,554),"SC04":(554,665),"SC05":(665,882),"SC06":(882,1108),"SC07":(1108,1329),"SC08":(1329,1551),"SC09":(1551,1662),"SC10":(1662,1800)}
assert bool(a.revision)!=bool(a.selection),"Specify one revision or an explicit scene selection"
selection=json.loads(Path(a.selection).read_text()) if a.selection else {k:a.revision for k in BOUNDS}
assert set(selection)==set(BOUNDS)
assert all(isinstance(v,str) and len(v)==40 and all(ch in "0123456789abcdef" for ch in v) for v in selection.values())
segments=[]
provenance=[]
for pth in root.rglob("receipt.json"):
    j=json.loads(pth.read_text());files=list(pth.parent.glob("*.mp4"))
    if not files:continue
    assert len(files)==1 and j["technical_gate"]=="PASS"
    scene=j["scene"];assert scene in BOUNDS
    if j["source_revision"]!=selection[scene]:
        if a.selection:continue
        raise ValueError((str(pth),"mixed revision"))
    provenance.append({"scene":scene,"revision":j["source_revision"],"receipt":str(pth)})
    assert j["engine"]=="BLENDER_WORKBENCH" and j["no_image_textures"]
    frames=[x["frame"] for x in j["frames"]]
    assert frames and frames==list(range(frames[0],frames[-1]+step,step))
    assert all(BOUNDS[scene][0]<=f<BOUNDS[scene][1] for f in frames),(scene,"frame outside scene")
    video=files[0].resolve()
    if j.get("video_sha256"):assert sha(video)==j["video_sha256"]
    st=probe(video)
    assert (st["width"],st["height"])==expected_size
    assert Fraction(st["avg_frame_rate"])==fps
    assert int(st["nb_read_frames"])==len(frames)
    run(["ffmpeg","-v","error","-i",video,"-f","null","-"])
    segments.append((frames,video,sha(video)))
segments.sort(key=lambda x:x[0][0])
assert [f for s,_,_ in segments for f in s]==target,"Missing or duplicate frame samples"
lst=out.with_suffix(".concat.txt")
lst.write_text("".join("file '"+str(v).replace("'","'\\''")+"'\n" for _,v,_ in segments))
silent=out if not a.music else out.with_name(out.stem+"_silent.mp4")
run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-map","0:v:0","-c","copy","-an","-movflags","+faststart",silent])
if a.music:
    music=Path(a.music)
    assert sha(music)=="4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa","Wrong music source"
    # Retain exact 0–60s source excerpt. No speed adjustment; audio is private.
    run(["ffmpeg","-v","error","-y","-i",silent,"-ss","0","-i",music,"-map","0:v:0","-map","1:a:0","-t","60","-c:v","copy","-af","volume=-8dB","-c:a","aac","-b:a","320k","-movflags","+faststart",out])
st=probe(out)
assert (st["width"],st["height"],int(st["nb_read_frames"]))==(*expected_size,len(target))
assert Fraction(st["avg_frame_rate"])==fps and abs(float(st["duration"])-60)<.04
run(["ffmpeg","-v","error","-i",out,"-f","null","-"])
report={"status":"TECHNICAL_ASSEMBLY_PASS_NOT_FINAL","mode":a.mode,"source_revision":a.revision,"scene_revision_selection":selection,"selected_receipts":provenance,"fps":fps,"frame_count":len(target),"duration":float(st["duration"]),"width":st["width"],"height":st["height"],"sha256":sha(out),"private_music_muxed":bool(a.music),"music_gain_db":-8 if a.music else None,"segments":[{"start":s[0],"last":s[-1],"count":len(s),"sha256":h} for s,v,h in segments],"pending":"Continuous human visual and listening review; final release requires all three QA rounds."}
out.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
