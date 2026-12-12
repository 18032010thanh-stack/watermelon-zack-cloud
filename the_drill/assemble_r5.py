"""Assemble all contiguous production shards and independently check video/audio."""
import pathlib,json,subprocess,hashlib,os
p=pathlib.Path('shards');o=pathlib.Path('output/final');o.mkdir(parents=True,exist_ok=True)
rs=[]
for f in p.rglob('receipt.json'):
    r=json.loads(f.read_text());assert r['no_images'] and r['mode']=='final';rs.append((r,f.parent))
rs.sort(key=lambda t:t[0]['start']);assert len(rs)==12,len(rs)
assert [n for r,_ in rs for n in r['frames']]==list(range(2508))
assert all(r['commit']==(os.environ['GITHUB_SHA'] if r['start'] in (1254,1463,1672,2090,2299) else '891260dc33dc2dfac8dbd7c600262c6922975a50') for r,_ in rs)
ls=o/'concat.txt';ls.write_text(''.join("file '"+str((d/'part.mp4').resolve())+"'\n"+f"duration {len(r['frames'])/60:.12f}\n" for r,d in rs))
v=o/'THE_DRILL_KAY_V5_FINAL_1080P60.mp4'
subprocess.run(['python3','the_drill/audio.py','output/score.wav'],check=True)
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(ls),'-i','output/score.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-af','acompressor=threshold=0.075:ratio=4:attack=5:release=85,loudnorm=I=-13.5:TP=-1.5:LRA=6,aresample=48000,aformat=channel_layouts=stereo','-c:a','aac','-b:a','256k','-t','41.8','-movflags','+faststart',str(v)],check=True)
subprocess.run(['ffmpeg','-v','error','-i',str(v),'-f','null','-'],check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(v)]))
vs,au=probe['streams'];assert vs['width']==1080 and vs['height']==1920 and vs['r_frame_rate']=='60/1' and int(vs['nb_frames'])==2508
assert abs(float(vs['duration'])-41.8)<.001 and abs(float(au['duration'])-41.8)<.05
(o/'probe.json').write_text(json.dumps(probe,indent=2))
from fractions import Fraction
frames=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp','-show_frames','-of','json',str(v)]))['frames']
tb=Fraction(vs['time_base'])
assert len(frames)==2508 and all(abs(Fraction(f['best_effort_timestamp'])*tb-Fraction(j,60))<=tb for j,f in enumerate(frames))
import shutil
qa=o/'qa';qa.mkdir(exist_ok=True)
for r,d in rs:
    for f in (d/'qa').glob('*.png'):shutil.copyfile(f,qa/f.name)
records=[m for r,_ in rs for m in r['motion']]
assert [r['frame'] for r in records]==list(range(2508))
(o/'motion_tracks.json').write_text(json.dumps(records,separators=(',',':')))
report={'commit':os.environ['GITHUB_SHA'],'reused_commit':'891260dc33dc2dfac8dbd7c600262c6922975a50','reused_frames':1463,'rerendered_frames':1045,'reused_ranges':[[0,1253],[1881,2089]],'original_render_run':48999261284,'frames':2508,'fps':60,'duration':41.8,'width':1080,'height':1920,'audio':'original score and Foley, compressed and loudness-mastered with peak protection','sha256':hashlib.sha256(v.read_bytes()).hexdigest(),'bytes':v.stat().st_size,'technical':'PASS','visual':'requires post-render inspection','shards':[{'start':r['start'],'end':r['end'],'count':len(r['frames'])} for r,_ in rs]}
(o/'receipt.json').write_text(json.dumps(report,indent=2))
ls.unlink();print(json.dumps(report))
