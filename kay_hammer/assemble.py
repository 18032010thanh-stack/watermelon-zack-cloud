"""Assemble only a complete, ordered 2508-frame production render; never self-approve quality."""
from pathlib import Path
import json, hashlib, subprocess, os, wave
N=2508; FPS=60; W=1080; H=1920
def run(args):
    return subprocess.run(args,check=True,capture_output=True,text=True).stdout
def probe(p):
    return json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
root=Path('kay_shards');out=Path('output');out.mkdir(exist_ok=True)
records=[];allrisks=[];covered=[];lines=[]
expected=os.environ.get('RENDER_SOURCE_SHA',os.environ.get('GITHUB_SHA'))
for f in sorted(root.glob('*/receipt.json')):
    r=json.loads(f.read_text());frames=r['frames']
    assert frames==list(range(frames[0],frames[-1]+1)),f
    p=f.parent/'part.mp4';v=next(s for s in probe(p)['streams'] if s['codec_type']=='video')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(W,H,'60/1',len(frames)),(f,v)
    assert r['commit']==expected,(f,'wrong source revision',r['commit'],expected)
    records.append((frames[0],frames,p,r));allrisks.extend(r.get('collision_risks',[]))
for start,frames,p,r in sorted(records):
    covered+=frames;lines.append("file '"+str(p.resolve())+"'");lines.append('duration '+format(len(frames)/FPS,'.15f'))
assert covered==list(range(N)),('missing, duplicated, or unordered frames',len(covered))
# Full render collision checks block the candidate if any unexpected intersection remains.
assert not allrisks,allrisks[:30]
concat=out/'concat.txt';concat.write_text('\n'.join(lines)+'\n')
silent=out/'KAY_HAMMER_CANDIDATE_SILENT.mp4'
subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy','-movflags','+faststart',str(silent)],check=True)
audio=out/'hammer_original.wav'
assert audio.exists()
with wave.open(str(audio)) as f:assert f.getnframes()==2006400 and f.getframerate()==48000
candidate=out/'KAY_HAMMER_CANDIDATE.mp4'
subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(silent),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(candidate)],check=True)
p=probe(candidate);v=next(s for s in p['streams'] if s['codec_type']=='video');a=next(s for s in p['streams'] if s['codec_type']=='audio')
assert (int(v['nb_frames']),v['width'],v['height'],v['r_frame_rate'])==(N,W,H,'60/1')
assert abs(float(a['duration'])-N/FPS)<.05
assert v['avg_frame_rate']=='60/1',v['avg_frame_rate']
pts=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(candidate)]))['frames']
assert len(pts)==N,len(pts)
max_pts_error=max(abs(float(frame['best_effort_timestamp_time'])-i/FPS) for i,frame in enumerate(pts))
assert max_pts_error<.00008,max_pts_error
subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(candidate),'-f','null','-'],check=True)
report={'technical_validation':'PASS','artistic_validation':'PENDING_REVIEW','source':expected,'max_cfr_time_error':max_pts_error,'frames':N,'fps':FPS,'duration':N/FPS,'sha256':sha(candidate),'shards':[{'first':f[0],'last':f[1][-1],'sha256':sha(f[2])} for f in sorted(records)],'collision_risks':allrisks}
(out/'assembly_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
silent.unlink();concat.unlink()
