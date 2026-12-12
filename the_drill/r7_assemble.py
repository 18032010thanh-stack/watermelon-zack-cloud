"""Validate all native R7 shards; assemble one complete 41.8s candidate with event audio."""
import pathlib,json,subprocess,hashlib,os
from fractions import Fraction
P=pathlib.Path
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args):subprocess.run([str(a) for a in args],check=True)
root=P('shards');out=P('output/final');out.mkdir(parents=True,exist_ok=True)
rs=[]
for f in root.rglob('composition_receipt.json'):
    d=json.loads(f.read_text());p=f.parent;v=p/'part.mp4'
    assert d['mode']=='full' and d['no_images'] and d['commit']==os.environ['GITHUB_SHA']
    assert d['max_bone_error']<.08 and d['max_camera_error']<.08
    assert sha(v)==d['video_sha256'];rs.append((d,p,v.resolve()))
rs.sort(key=lambda x:x[0]['frames'][0]);assert len(rs)==12
assert [n for d,_,_ in rs for n in d['frames']]==list(range(2508))
lst=out/'concat.txt';lst.write_text(''.join("file '"+str(v)+"'\n"+f"duration {len(d['frames'])/60:.12f}\n" for d,_,v in rs))
run(['.r7env/bin/python','the_drill/r7_audio.py','--events','output/motion/events.json','--out','output/audio'])
v=out/'THE_DRILL_KAY_R7_CANDIDATE_1080P60.mp4'
run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',lst,'-i','output/audio/mix.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-af','acompressor=threshold=0.12:ratio=2.8:attack=6:release=90,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000','-c:a','aac','-b:a','256k','-t','41.8','-movflags','+faststart',v])
run(['ffmpeg','-v','error','-xerror','-i',v,'-f','null','-'])
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(v)]))
vs,au=probe['streams'];assert vs['width']==1080 and vs['height']==1920 and vs['r_frame_rate']=='60/1' and int(vs['nb_frames'])==2508
assert abs(float(vs['duration'])-41.8)<.001 and abs(float(au['duration'])-41.8)<.05 and au['channels']==2
frames=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp','-show_frames','-of','json',str(v)]))['frames'];tb=Fraction(vs['time_base'])
assert len(frames)==2508 and all(abs(Fraction(f['best_effort_timestamp'])*tb-Fraction(j,60))<=tb for j,f in enumerate(frames))
(out/'probe.json').write_text(json.dumps(probe,indent=2))
import shutil
qa=out/'qa';qa.mkdir(exist_ok=True)
for d,p,_ in rs:
    for f in (p/'qa').glob('*.png'):shutil.copyfile(f,qa/f.name)
for n in ('motion_qa.json','events.json','motion.json'):shutil.copyfile(P('output/motion')/n,out/n)
shutil.copyfile('output/audio/audio_receipt.json',out/'audio_receipt.json')
report={'commit':os.environ['GITHUB_SHA'],'run':os.environ['GITHUB_RUN_ID'],'frames':2508,'fps':60,'duration':41.8,'width':1080,'height':1920,'sha256':sha(v),'bytes':v.stat().st_size,'technical':'PASS','visual':'candidate, independent playback/quality review required','shards':[{'first':d['frames'][0],'last':d['frames'][-1],'video_sha256':d['video_sha256']} for d,_,_ in rs]}
(out/'receipt.json').write_text(json.dumps(report,indent=2));lst.unlink();print(json.dumps(report))
