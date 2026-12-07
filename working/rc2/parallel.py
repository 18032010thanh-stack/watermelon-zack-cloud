"""RC2 orchestration only: use frozen author rendering and post scripts.
Run production on GitHub Actions; tests never invoke Blender.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, shutil, subprocess, tempfile, time, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

RUNTIME_SHA = 'a4d19eb3c84326e248d1d2cbbcac8feee635d2f30e4c423b3c4108d855730eb9'
BLENDER_SHA = '84098912789dc450e95697c4184fb8a90acbe5111c2ba4aede3fecb57806a168'
RUNTIME = dict(run_id=47613298456, artifact='zack-blender-optimized-rc1', file='ZACK_BLENDER_OPTIMIZED_V1.0-rc1.zip', sha256=RUNTIME_SHA)
RENDERER = 'engine/zack-3d-short/scripts/render_frames.py'
POST = 'engine/blender-render-farm/scripts/post.py'

def require(ok, message):
    if not ok: raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def write_json(path, data):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

def read_json(path): return json.loads(Path(path).read_text(encoding='utf-8'))

def ident(s): return isinstance(s,str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,100}',s) is not None and s not in ('.','..')

def valid_sha(s): return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s) is not None

def positive_int(x): return type(x) is int and x>0

def safe_rel(s):
    return isinstance(s,str) and bool(s) and not s.startswith('/') and '\\' not in s and all(x not in ('','..','.') for x in s.split('/'))

def refcheck(r, file=False):
    require(positive_int(r.get('run_id')) and ident(r.get('artifact')),f'Bad artifact reference: {r}')
    if file: require(safe_rel(r.get('file')) and valid_sha(r.get('sha256')),'Missing file/hash binding')

def identity(p, scene):
    return dict(scene_sha256=p['scenes'][scene]['sha256'],runtime_sha256=RUNTIME_SHA,
                blender_archive_sha256=BLENDER_SHA,renderer=RENDERER,post=POST,
                width=p['width'],height=p['width']*16//9//2*2,samples=p['samples'],fps=30)

def input_binding(p):
    # Output resolution/samples may increase from approved preview; the story state may not change.
    return digest({'scenes':{k:v['sha256'] for k,v in p['scenes'].items()},'timeline':[{k:v for k,v in shot.items() if k!='seconds_per_frame'} for shot in p['timeline']],'audio_sha256':p['audio']['sha256'],'captions_sha256':(p['audio'].get('captions') or {}).get('sha256')})

def mapping_for(p):
    m=[];weights={}
    for s in p['timeline']:
        sid=s['scene'];a,b,n=s['first'],s['last'],s['count']
        require(sid in p['scenes'] and all(positive_int(v) for v in (a,b,n)) and a<=b,'Bad shot range')
        weight=s['seconds_per_frame'];require(isinstance(weight,(int,float)) and not isinstance(weight,bool) and math.isfinite(weight) and weight>0,'Provide measured or explicitly estimated seconds_per_frame')
        require(isinstance(s.get('label',''),str) and len(s.get('label',''))<=48,'Invalid label')
        # Nearest native frame; any retime is explicit in the plan and reviewed on preview.
        for i in range(n):
            f=round(a+(b-a)*i/max(1,n-1));key=(sid,f)
            m.append((sid,f,s.get('label','')));weights[key]=max(weights.get(key,0),float(weight))
    require(bool(m),'Empty timeline')
    return m,weights

def make_plan(p):
    require(p.get('version')==1 and ident(p.get('project')),'Bad plan version/project')
    require(p.get('stage') in ('preview','final'),'Stage must be preview/final')
    require(p.get('width') in (360,540,1080) and positive_int(p.get('samples')),'Unsupported resolution/samples')
    require(p['stage']!='final' or p['width']==1080,'Final is native 1080x1920')
    for k,r in p['scenes'].items(): require(ident(k),'Bad scene id');refcheck(r,True)
    refcheck(p['audio'],True)
    if p['audio'].get('captions') is not None:
        c=p['audio']['captions'];require(safe_rel(c.get('file')) and valid_sha(c.get('sha256')),'Bad caption reference')
    mp=p.get('max_parallel',10);target=p.get('target_job_seconds',600);setup=p.get('setup_seconds',90)
    require(positive_int(mp) and 1<=mp<=64,'max_parallel must be 1..64 (actual runner quota may be lower)')
    require(isinstance(target,(int,float)) and isinstance(setup,(int,float)) and 0<=setup<target<=3300,'Bad job time budget')
    m,w=mapping_for(p)
    if p['stage']=='final':
        a=p.get('approval',{})
        refcheck(a.get('preview',{}))
        require(a.get('decision')=='VISUAL_PASS' and a.get('input_binding')==input_binding(p) and valid_sha(a.get('preview_manifest_sha256')) and str(a.get('reviewer','')).strip() and str(a.get('notes','')).strip(), 'Final requires actual, matching preview approval; do not invent it')
    # Explicit reuse requires exact manifest digest and identity. Artifacts are rechecked at assembly.
    reused=set();seen_refs=set()
    for r in p.get('reuse',[]):
        refcheck(r);require(valid_sha(r.get('manifest_sha256')) and r['scene'] in p['scenes'],'Reuse must bind prior manifest')
        require(r.get('identity')==identity(p,r['scene']),'Incompatible reuse identity')
        ref=(r['run_id'],r['artifact']);require(ref not in seen_refs,'Duplicate reuse artifact');seen_refs.add(ref)
        fs=r['frames'];require(isinstance(fs,list) and fs and all(positive_int(x) for x in fs) and len(set(fs))==len(fs),'Bad reused frames')
        keys={(r['scene'],f) for f in fs};require(keys<=set(w) and not reused&keys,'Reuse outside requested frames or overlap');reused|=keys
    jobs=[]
    # Longest-processing-time balancing within each baked scene. No frame count rule.
    for scene in sorted(p['scenes']):
        items=sorted([(f,t) for (sid,f),t in w.items() if sid==scene and (sid,f) not in reused],key=lambda x:(-x[1],x[0]))
        if not items: continue
        n=min(len(items),max(1,math.ceil(sum(t for _,t in items)/(target-setup))))
        bins=[{'frames':[],'cost':0.0} for _ in range(n)]
        for f,t in items:
            b=min(bins,key=lambda b:b['cost']);b['frames'].append(f);b['cost']+=t
        for i,b in enumerate(bins,1):
            if b['frames']: jobs.append(dict(id=f'{scene}-{i:03d}',scene=scene,frames=sorted(b['frames']),predicted_seconds=round(b['cost']+setup,2)))
    require(len(jobs)<=256,'More than 256 matrix jobs: increase target duration or split plan explicitly')
    require(all(j['predicted_seconds']<=3500 for j in jobs),'Predicted job exceeds 60m budget; split or change target')
    scheduled={(j['scene'],f) for j in jobs for f in j['frames']}
    require(not scheduled&reused and scheduled|reused==set(w) and sum(len(j['frames']) for j in jobs)==len(scheduled),'Plan coverage mismatch')
    # Queue simulation is theoretical; no quota or measured speedup claim.
    lanes=[0.0]*mp
    for j in sorted(jobs,key=lambda x:-x['predicted_seconds']):
        i=min(range(mp),key=lanes.__getitem__);lanes[i]+=j['predicted_seconds']
    return dict(matrix={'include':jobs},max_parallel=mp,has_render=bool(jobs),mapping=[list(x) for x in m],
                unique_frames=len(w),render_frames=len(scheduled),reuse_frames=len(reused),output_frames=len(m),
                estimated_parallel_seconds=round(max(lanes),2),estimated_runner_seconds=round(sum(j['predicted_seconds'] for j in jobs),2),estimate_note='Planning estimate only, excludes actual queue and assembly',input_binding=input_binding(p),plan_sha256=digest(p))

def gh(*args): return subprocess.check_output(['gh','api',*args])

def list_artifacts(run):
    repo=os.environ['GITHUB_REPOSITORY'];out=gh('--paginate',f'repos/{repo}/actions/runs/{run}/artifacts?per_page=100','--jq','.artifacts[] | @json')
    rows=[json.loads(x) for x in out.splitlines() if x.strip()];names={}
    for row in rows:
        if row['expired']: continue
        require(row['name'] not in names,'Duplicate live artifact name: '+row['name']);names[row['name']]=row
    return names

def safe_extract(archive,dst):
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None,'Corrupt ZIP')
        for name in z.namelist():
            q=PurePosixPath(name)
            require(not q.is_absolute() and '..' not in q.parts and '\\' not in name,'Unsafe ZIP member')
        z.extractall(dst)

def fetch(row,dst):
    dest=Path(dst);require(not dest.exists(),f'Destination exists: {dest}')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        archive=Path(tmp)/'artifact.zip'
        with archive.open('wb') as f:subprocess.run(['gh','api',f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts/{row['id']}/zip"],stdout=f,check=True)
        if row.get('digest'):require('sha256:'+sha(archive)==row['digest'],'Artifact ZIP digest mismatch')
        safe_extract(archive,Path(tmp)/'data');shutil.move(str(Path(tmp)/'data'),dest)

def resolve_refs(refs):
    by_run={}
    for r in refs:
        if r['run_id'] not in by_run:by_run[r['run_id']]=list_artifacts(r['run_id'])
        require(r['artifact'] in by_run[r['run_id']],f"Unavailable artifact {r['run_id']}/{r['artifact']}")
    return by_run

def checked_file(root, ref):
    path=Path(root)/ref['file'];require(path.is_file() and sha(path)==ref['sha256'],'Input SHA mismatch: '+str(path));return path

def verify_approval(p):
    if p['stage']!='final':return
    a=p['approval'];ref=a['preview'];rows=resolve_refs([ref])
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)/'preview';fetch(rows[ref['run_id']][ref['artifact']],folder)
        mf=folder/'manifest.json';require(sha(mf)==a['preview_manifest_sha256'],'Preview manifest hash mismatch')
        m=read_json(mf);require(m.get('stage')=='preview' and m.get('input_binding')==input_binding(p) and m.get('status')=='TECHNICAL_PASS_VISUAL_AUDIO_QA_PENDING','Preview input binding mismatch')

def render_job(p,j):
    require(j in make_plan(p)['matrix']['include'],'Shard not in bound plan')
    from PIL import Image
    t0=time.monotonic();out=Path('evidence');out.mkdir(exist_ok=True);(out/'post').mkdir(exist_ok=True)
    scene=p['scenes'][j['scene']];rows=resolve_refs([RUNTIME,scene]);work=Path('scratch');work.mkdir(exist_ok=True)
    fetch(rows[RUNTIME['run_id']][RUNTIME['artifact']],work/'runtime');fetch(rows[scene['run_id']][scene['artifact']],work/'scene')
    archive=checked_file(work/'runtime',RUNTIME);blend=checked_file(work/'scene',scene)
    rc=work/'rc';safe_extract(archive,rc);subprocess.run(['python',str(rc/'tests/check_package.py')],check=True)
    subprocess.run(['bash','working/rc2/install_blender.sh'],check=True)
    raw=work/'raw';raw.mkdir();spec=','.join(map(str,j['frames']));setup=time.monotonic()-t0
    cmd=['/tmp/blender/blender','-b',str(blend.resolve()),'--python-exit-code','1','-P',str((rc/RENDERER).resolve()),'--',str(raw.resolve()),str(p['samples']),str(p['width']),spec]
    t=time.monotonic();render_times={}
    with (out/'render.log').open('w') as log:
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        for line in proc.stdout:
            print(line,end='',flush=True);log.write(line)
            m=re.search(r'FRAME (\d+) ([\d.]+)s',line)
            if m:render_times[m[1]]=float(m[2])
        rc_code=proc.wait()
    render_seconds=time.monotonic()-t;t=time.monotonic();entries={};size=(p['width'],identity(p,j['scene'])['height'])
    # Keep completed frames even if Blender reports a failure. Partial artifact is not a successful shard.
    for f in j['frames']:
        source=raw/f'k_{f:04d}.png'
        if not source.exists():continue
        try:
            with Image.open(source) as im:require(im.size==size,'Raw frame size mismatch');im.verify()
        except Exception as e:print(f'INVALID_RAW {f}: {e}');continue
        target=out/'post'/source.name;subprocess.run(['python',str(rc/POST),str(source),str(target)],check=True)
        with Image.open(target) as im:require(im.size==size,'Post size mismatch');im.verify()
        entries[str(f)]=sha(target)
        if p['stage']=='preview' and f in {j['frames'][0],j['frames'][len(j['frames'])//2],j['frames'][-1]}:
            (out/'qa_raw').mkdir(exist_ok=True);shutil.copy2(source,out/'qa_raw'/source.name)
    complete=rc_code==0 and set(entries)=={str(x) for x in j['frames']}
    write_json(out/'manifest.json',dict(status='COMPLETE' if complete else 'PARTIAL',scene=j['scene'],identity=identity(p,j['scene']),frames=entries,job=j['id'],plan_sha256=digest(p),timing=dict(setup_seconds=round(setup,2),render_wall_seconds=round(render_seconds,2),post_seconds=round(time.monotonic()-t,2),frame_seconds=render_times)))
    require(complete,'Incomplete shard; inspect artifact/log and retry only missing work')

def validate_pool(p, refs, plan):
    from PIL import Image
    pool={};timings=[]
    for r in refs:
        folder=Path(r['path']);mf=folder/'manifest.json';m=read_json(mf)
        if r.get('manifest_sha256'):require(sha(mf)==r['manifest_sha256'],'Reuse manifest digest mismatch')
        else:require(m['status']=='COMPLETE' and m['plan_sha256']==plan['plan_sha256'] and m['job']==r['job'],'New shard not complete or wrong revision')
        require(m['scene']==r['scene'] and m['identity']==identity(p,r['scene']),'Frame identity mismatch')
        requested=set(r['frames']);require(requested<={int(x) for x in m['frames']},'Artifact has missing native frames')
        if not r.get('manifest_sha256'):require(requested=={int(x) for x in m['frames']},'Unexpected fresh frame coverage')
        for f in requested:
            key=(r['scene'],f);require(key not in pool,'Duplicate frame ownership')
            path=folder/'post'/f'k_{f:04d}.png';require(path.is_file() and sha(path)==m['frames'][str(f)],f'Bad frame checksum {key}')
            with Image.open(path) as im:require(im.size==(p['width'],m['identity']['height']),'No upscaling allowed');im.verify()
            pool[key]=path
        timings.append({'artifact':r['artifact'],'reused':bool(r.get('manifest_sha256')),'timing':m.get('timing',{})})
    needed={(s,f) for s,f,_ in plan['mapping']};require(set(pool)==needed,f'Frame coverage mismatch: missing {sorted(needed-set(pool))[:20]}')
    return pool,timings

def assemble(p):
    from PIL import Image,ImageDraw,ImageFont
    plan=make_plan(p);run=int(os.environ['GITHUB_RUN_ID']);prefix=f'rc2-{p["project"]}-{plan["plan_sha256"][:12]}-'
    refs=[dict(r) for r in p.get('reuse',[])]+[dict(run_id=run,artifact=prefix+j['id'],scene=j['scene'],frames=j['frames'],job=j['id']) for j in plan['matrix']['include']]
    rows=resolve_refs(refs+[p['audio']]);root=Path('inputs');root.mkdir(exist_ok=True)
    for i,r in enumerate(refs):r['path']=str(root/f'shard-{i:03d}')
    with ThreadPoolExecutor(max_workers=6) as ex:list(ex.map(lambda r:fetch(rows[r['run_id']][r['artifact']],r['path']),refs))
    # All frames verified before encoder starts, never stop after the first missing frame.
    pool,timings=validate_pool(p,refs,plan)
    audio=p['audio'];fetch(rows[audio['run_id']][audio['artifact']],root/'audio');wav=checked_file(root/'audio',audio)
    duration=len(plan['mapping'])/30;probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(wav)]))
    require(abs(float(probe['format']['duration'])-duration)<.12,'Audio/timeline duration mismatch; retime in the editorial stage')
    out=Path('evidence');out.mkdir(exist_ok=True);video=out/'video_candidate.mp4';w=p['width'];h=w*16//9//2*2
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',max(12,round(32*w/1080)))
    t0=time.monotonic();cmd=['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','pipe:0','-i',str(wav),'-map','0:v:0','-map','1:a:0','-frames:v',str(len(plan['mapping'])),'-t',str(duration),'-af','apad','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(video)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i,(s,f,label) in enumerate(plan['mapping'],1):
            with Image.open(pool[s,f]) as img:im=img.convert('RGB')
            if label:ImageDraw.Draw(im).text((w//2,round(h*.962)),label,font=font,anchor='mm',fill='white',stroke_width=max(1,w//270),stroke_fill='black')
            proc.stdin.write(im.tobytes())
            if i%300==0:print('ENCODED_FRAME',i,flush=True)
        proc.stdin.close();require(proc.wait()==0,'Encoder failed')
    except BaseException:
        proc.kill();proc.wait();raise
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(video)]));v=next(x for x in info['streams'] if x['codec_type']=='video');a=next(x for x in info['streams'] if x['codec_type']=='audio')
    require((v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(w,h,'30/1',len(plan['mapping'])),'Output video mismatch');require(abs(float(a['duration'])-duration)<.12,'Output audio mismatch')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(video),'-f','null','-'],check=True)
    with (out/'loudness.txt').open('w') as f:subprocess.run(['ffmpeg','-nostdin','-v','info','-i',str(video),'-vn','-af','ebur128=peak=true','-f','null','-'],stderr=f,check=True)
    if audio.get('captions'):shutil.copy2(checked_file(root/'audio',audio['captions']),out/'captions.srt')
    write_json(out/'ffprobe.json',info);write_json(out/'plan_result.json',plan)
    write_json(out/'manifest.json',dict(status='TECHNICAL_PASS_VISUAL_AUDIO_QA_PENDING',stage=p['stage'],plan_sha256=plan['plan_sha256'],input_binding=plan['input_binding'],video_sha256=sha(video),duration_seconds=duration,resolution=[w,h],frames=len(plan['mapping']),native_unique_frames=len(pool),retimed_duplicate_frames=len(plan['mapping'])-len(pool),render_frames=plan['render_frames'],reused_frames=plan['reuse_frames'],timings=timings,assembly_seconds=round(time.monotonic()-t0,2)))

def main():
    a=argparse.ArgumentParser();a.add_argument('command',choices=['plan','render','assemble']);a.add_argument('plan');a.add_argument('--job-json');a.add_argument('--github',action='store_true');x=a.parse_args();p=read_json(x.plan);plan=make_plan(p)
    if x.command=='plan':
        print(json.dumps({k:v for k,v in plan.items() if k!='mapping'},indent=2))
        if x.github:
            resolve_refs([RUNTIME,p['audio'],*p['scenes'].values(),*p.get('reuse',[])])
            verify_approval(p)
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:
                for k,v in [('matrix',json.dumps(plan['matrix'],separators=(',',':'))),('has_render',str(plan['has_render']).lower()),('max_parallel',plan['max_parallel']),('plan_hash',plan['plan_sha256'][:12]),('project',p['project'])]:f.write(f'{k}={v}\n')
    elif x.command=='render':render_job(p,json.loads(x.job_json))
    else:assemble(p)
if __name__=='__main__':main()
