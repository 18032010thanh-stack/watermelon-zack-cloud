"""Final independent technical QA. A technical pass never implies visual approval."""
import argparse,hashlib,json,pathlib,subprocess,math
p=argparse.ArgumentParser();p.add_argument("video");p.add_argument("--silent");p.add_argument("--out",default="FINAL_TECHNICAL_QA.json");a=p.parse_args()
v=pathlib.Path(a.video)
def ffprobe(path,args):
    return json.loads(subprocess.check_output(["ffprobe","-v","error",*args,"-of","json",str(path)]))
s=ffprobe(v,["-count_frames","-show_streams","-show_format"])
vid=next(x for x in s["streams"] if x["codec_type"]=="video")
aud=next(x for x in s["streams"] if x["codec_type"]=="audio")
assert (vid["width"],vid["height"],vid["r_frame_rate"],int(vid["nb_read_frames"]))==(1440,2560,"30/1",1800)
assert abs(float(s["format"]["duration"])-60)<=.04
frames=ffprobe(v,["-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time,pkt_duration_time"])["frames"]
pts=[float(f["best_effort_timestamp_time"]) for f in frames]
assert len(pts)==1800
assert max(abs(t-i/30) for i,t in enumerate(pts))<.001
assert aud["codec_name"]=="aac" and int(aud["channels"])==2
assert abs(float(aud["duration"])-60)<.06
subprocess.run(["ffmpeg","-v","error","-i",str(v),"-f","null","-"],check=True)
def packets(path):
    return [x["data_hash"] for x in ffprobe(path,["-select_streams","v:0","-show_packets","-show_data_hash","sha256","-show_entries","packet=data_hash"])["packets"]]
identity=None
if a.silent:
    identity=packets(v)==packets(pathlib.Path(a.silent));assert identity,"Video packet content changed during audio mux"
report={"status":"TECHNICAL_QA_PASS","file":v.name,"sha256":hashlib.sha256(v.read_bytes()).hexdigest(),"video":{"width":1440,"height":2560,"fps":30,"decoded_frames":1800,"duration":float(vid["duration"]),"max_pts_error_seconds":max(abs(t-i/30) for i,t in enumerate(pts)),"video_packets_same_as_silent_master":identity},"audio":{"codec":"aac","channels":2,"duration":float(aud["duration"])},"remaining_human_review":["continuous visual playback","reference style and visual quality","continuous listening, beat and foley","historical labels and trademark editorial context"],"final_approved":False}
pathlib.Path(a.out).write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
