"""Frozen input checks and frame-range accounting. Use Python 3.12 on the runner."""
from plan import *
import os,subprocess as sp,sys,time,datetime,shutil
def git(*args):return sp.check_output(['git',*args],text=True).strip()
def signature():
 trees={n:git('rev-parse','HEAD:'+n) for n in ('ep01_gravity','r01_newspaper')}
 assert trees==json.loads((base.parent/'roblox_master_v2/r02_request.json').read_text())['source_trees']
 for name in ['adapter.py','bake.py','plan.py','edit.txt','mouth.json','render.sh','audio_receipt.json']:
    trees[name]=sha(base/name)
 return hashlib.sha256(json.dumps(trees,sort_keys=True).encode()).hexdigest()
def ranges(q,cap):
 n=q['end']-q['start'];parts=(n+cap-1)//cap
 for j in range(parts):
    lo=j*n//parts;hi=(j+1)*n//parts
    yield dict(id=q['id'],first=lo+1,last=hi,key=q['id']+'_%04d'%(lo+1),start=q['start']+lo,end=q['start']+hi)
def schedule(limits):
 jobs=[a for q in shots for a in ranges(q,limits[q['set']])]
 assert [i for r in jobs for i in range(r['start'],r['end'])]==list(range(14400)) and len(jobs)<=256
 return jobs
def run(*cmd):return sp.run(list(map(str,cmd)),check=True)
def capture(*cmd):return sp.check_output(list(map(str,cmd)),text=True)
def stream(file):
 return json.loads(capture('ffprobe','-v','error','-count_frames','-show_streams','-of','json',file))['streams']
def check(s,n):
 assert s['codec_name']=='h264' and (s['width'],s['height'])==(1080,1920) and s['avg_frame_rate']=='30/1' and int(s['nb_read_frames'])==n and abs(float(s['duration'])-n/30)<.001,s
def read(path):return json.loads(path.read_text())
def batch():
 return read(base/'dispatch.json')
def verify_bake(name):
 expected=read(base/'bake_lock.json')[name]
 actual=sha(pathlib.Path('generated')/(name+'.json'))
 if expected!=actual:raise ValueError((name,'bake mismatch before render',expected,actual))
def recovery_parts(job):
 if job != dict(id='RC050',first=1,last=150,key='RC050_0001',start=7350,end=7500):
    raise ValueError(('unexpected original range',job))
 return [dict(job,key='RC050_REC%02d'%i,first=1+i*50,last=(i+1)*50,
              start=7350+i*50,end=7350+(i+1)*50) for i in range(3)]
def render(key):
 req=batch();ident=signature();assert req['identity']==ident
 jobs=schedule(req['limits'])
 if key.startswith('RC050_REC'):
    jobs=recovery_parts(next(j for j in jobs if j['key']=='RC050_0001'))
 job=next(j for j in jobs if j['key']==key)
 name=job['id'];a=job['first'];b=job['last'];n=b-a+1
 root=pathlib.Path('proof')/name;dst=pathlib.Path('media')/key;dst.mkdir(parents=True,exist_ok=True)
 f=dst/'part.mp4'
 started=time.time()
 run('bash','rewind/render.sh',name,','.join(map(str,range(a,b+1))))
 r=read(root/'r01_render_receipt.json');frames=[json.loads(l) for l in (root/'frame_receipts.jsonl').read_text().splitlines()]
 assert r['frames_rendered']==list(range(a,b+1))==[l['frame'] for l in frames]
 assert r['samples']==24 and r['resolution']==[1080,1920] and r['blender_version'].startswith('5.0.1') and r['render_profile']=='shadow_budget_1_6'
 assert r['bake_sha256']==read(base/'bake_lock.json')[name]
 assert all(sha(root/('%04d.png'%l['frame']))==l['png_sha256'] for l in frames)
 run('ffmpeg','-v','error','-framerate',30,'-start_number',a,'-i',root/'%04d.png','-frames:v',n,'-c:v','libx264','-preset','fast','-crf',14,'-pix_fmt','yuv420p','-video_track_timescale',90000,'-bf',0,f)
 check(stream(f)[0],n)
 for item in root.glob('*.json*'):shutil.copy2(item,dst)
 write(dst/'part.json',dict(**job,identity=ident,sha256=sha(f),commit=git('rev-parse','HEAD'),wall=time.time()-started,run=os.environ['GITHUB_RUN_ID'],attempt=os.environ['GITHUB_RUN_ATTEMPT'],png=[x['png_sha256'] for x in frames],time=[x['render_seconds'] for x in frames]))
def assemble():
 req=batch();ident=signature();assert req['identity']==ident
 jobs=schedule(req['limits']);files=[];seen=set();rows=[];bakes=read(base/'bake_lock.json')
 for j in jobs:
    where=pathlib.Path('media')/j['key'];f=where/'part.mp4';r=read(where/'part.json');meta=read(where/'r01_render_receipt.json')
    assert meta['bake_sha256']==bakes[j['id']] and all(r[k]==v for k,v in j.items())
    assert r['identity']==ident and r['sha256']==sha(f)
    assert len(r['png'])==j['end']-j['start']
    seen.update(r['png']);rows.append(r)
    files.append("file '"+str(f.resolve())+"'\nduration %.9f"%((j['end']-j['start'])/30))
 assert len(seen)==14400,('identical PNGs',14400-len(seen))
 pathlib.Path('concat.txt').write_text('\n'.join(files)+'\n')
 dst=pathlib.Path('delivery');dst.mkdir(exist_ok=True);f=dst/'REWIND_CLOCK_CANDIDATE_1080P30.mp4'
 wav=pathlib.Path('sound/mix.flac');assert sha(wav)==read(base/'audio_receipt.json')['files']['mix']
 run('ffmpeg','-v','error','-f','concat','-safe',0,'-i','concat.txt','-i',wav,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-ar',48000,'-movflags','+faststart',f)
 v,a=stream(f);check(v,14400)
 assert a['codec_name']=='aac' and a['sample_rate']=='48000' and abs(float(a['duration'])-480)<.001
 run('ffmpeg','-xerror','-nostats','-loglevel','error','-i',f,'-map','0','-f','null','-')
 # Inspect actual decoded video, including cuts. Generate a review sheet without changing the master.
 selection='+'.join('eq(n\\,%s)'%((q['start']+q['end'])//2) for q in shots)
 run('ffmpeg','-v','error','-i',f,'-vf','select='+selection+',scale=216:384,tile=13x7:padding=3:margin=3','-frames:v',1,'-q:v',2,dst/'CONTACT_SHEET.jpg')
 with open(dst/'markers.log','w') as log:sp.run(['ffmpeg','-nostats','-i',str(f),'-vf','blackdetect=d=0.12:pix_th=0.04,freezedetect=n=-55dB:d=0.45','-af','ebur128=peak=true','-f','null','-'],check=True,stderr=log)
 write(dst/'assembly.json',dict(frames=len(seen),video=v,audio=a,identity=ident,sha256=sha(f),parts=rows,run=os.environ['GITHUB_RUN_ID'],review='PENDING'))
 shutil.copy2(base/'NOTICE.md',dst)
 # Preserve a small downloadable evidence bundle even if the master is large.
 review=pathlib.Path('audit');review.mkdir(exist_ok=True)
 for item in dst.iterdir():
    if item.suffix!='.mp4':shutil.copy2(item,review)
 shutil.copy2(base/'bake_report.json',review)
 shutil.copy2(base/'bake_lock.json',review)
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='plan':
    req=batch();assert req['identity']==signature()
    jobs=schedule(req['limits']);print(json.dumps({'include':[dict(key=j['key']) for j in sorted(jobs,key=lambda a:a['start']-a['end'])]},separators=(',',':')))
 elif mode=='assemble':assemble()
 elif mode=='verify':verify_bake(sys.argv[2])
 elif mode=='render':render(sys.argv[2])
