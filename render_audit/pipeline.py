"""B09 cloud pilot orchestration. No Blender imports in plan/merge."""
import argparse, hashlib, json, os, re, shutil, struct, subprocess, sys, tempfile, time, zipfile, zlib
from pathlib import Path

REPO = '18032010thanh-stack/watermelon-zack-cloud'
BASE_RUN = 48049415583
BASE_SHA = '2caf8da8c6326f8d44781443d65594aecf2738d5'
AUTHOR = '709befbdfc002d8065014fffa1e86fe174f5b930'
SOURCE = 'rc1-native-pilot/ep02_b09_selected_motion.py'
BASE_BLOB = '4b871a7961973d038f92f1b092025b17e8ee705b'
N, FPS, WIDTH, HEIGHT = 38, 24, 540, 960
SOURCES = {'city_zip':'5e2ae8ad59d1ef7560e064e398b361d84495f201235e14299304801e581271eb','city':'343f04b51ff2d01c46dc9eab9b1773e885ac18041074a64ebf563d5bbeff95f9','bake':'b91e27e74dcd7a9ed8923f4d62aec34a40e06967da7258d3809c9b8a929e8fa5','camera':'351618c991ee59fc2b0bef213cc681a9145ad5b584a4f3160a4ae92479c12ba4'}
BASE_ARTIFACTS = {16162751814:(1,10),16161463915:(11,20),16163546498:(21,29),16163222650:(30,38)}
BASE_NAMES = {a:f'ep02-b09-selected-{i}' for i,a in enumerate(BASE_ARTIFACTS,1)}
WEIGHTS = [36.0]*N  # uniform planning prior; old per-range weights confounded by runner CPU

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for x in iter(lambda:f.read(1024*1024),b''):h.update(x)
    return h.hexdigest()

def key(data):return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def write(p,data):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(data,indent=2,sort_keys=True));t.replace(p)

def load(p):return json.loads(Path(p).read_text())

def run(cmd,**kw):return subprocess.run(cmd,check=True,**kw)

def capture(cmd):return subprocess.check_output(cmd,text=True).strip()

def gh(path):return json.loads(capture(['gh','api',path]))

def fetch_zip(a,dst):
    with open(dst,'wb') as f:run(['gh','api',f'repos/{REPO}/actions/artifacts/{a}/zip'],stdout=f)

def png_valid(p):
    """Validate PNG dimensions, complete chunks and CRCs; FFmpeg decodes at merge."""
    try:
        b=Path(p).read_bytes()
        if b[:8]!=b'\x89PNG\r\n\x1a\n':return False
        pos=8;first=True;idat=False
        while pos+12<=len(b):
            n=struct.unpack_from('>I',b,pos)[0];end=pos+12+n
            if end>len(b):return False
            kind=b[pos+4:pos+8];data=b[pos+8:pos+8+n]
            if zlib.crc32(kind+data)&0xffffffff!=struct.unpack_from('>I',b,pos+8+n)[0]:return False
            if first and (kind!=b'IHDR' or n!=13 or struct.unpack_from('>II',data)!=(WIDTH,HEIGHT)):return False
            first=False;idat |= kind==b'IDAT'
            if kind==b'IEND':return n==0 and end==len(b) and idat
            pos=end
    except (OSError,ValueError,struct.error):pass
    return False

def ranges(nums):
    out=[]
    for n in sorted(set(nums)):
        if out and n==out[-1][1]+1:out[-1][1]=n
        else:out.append([n,n])
    return out

def partition(nums,k,weights=WEIGHTS):
    """Exact minimax contiguous partition of missing-frame list, small DP; gaps are separate launches."""
    nums=sorted(set(nums));n=len(nums)
    if not n:return []
    k=min(k,n);inf=float('inf');dp=[[inf]*(n+1) for _ in range(k+1)];prev=[[0]*(n+1) for _ in range(k+1)];dp[0][0]=0
    for q in range(1,k+1):
        for j in range(q,n+1):
            w=0; launches=1
            for i in range(j-1,q-2,-1):
                w+=weights[nums[i]-1]
                if i+1<j and nums[i]+1!=nums[i+1]:launches+=1
                val=max(dp[q-1][i],w+90*launches)
                if val<dp[q][j]:dp[q][j]=val;prev[q][j]=i
    groups=[];j=n
    for q in range(k,0,-1):i=prev[q][j];groups.append(nums[i:j]);j=i
    return list(reversed(groups))

def make_identity(threads):
    # Whole segment invalidation: safe default with temporal effects and shadow dependencies.
    return {'schema':1,'repo':REPO,'author':AUTHOR,'source_sha256':digest(SOURCE),'props_tree':capture(['git','rev-parse','HEAD:bo-scene-props']), 'motion_sha256':digest('rc1-native-pilot/checkpoint_data/b08_b09_motion.json'),'inputs':SOURCES,'profile':{'engine':'BLENDER_EEVEE','blender':'5.0.1','backend':'opengl','software':True,'llvmpipe_threads':threads,'width':WIDTH,'height':HEIGHT,'fps':FPS,'samples':16,'blur':0,'dof':-1,'look':'night','quality':'preview','persistent':False,'runner':'ubuntu-latest'},'adapter_sha256':digest('render_audit/render_entry.py'),'setup_sha256':digest('render_audit/setup.sh')}

def validate_receipt(root,receipt,render_key,expected=None):
    require(receipt.get('render_key')==render_key,'render key mismatch')
    accepted={}
    for name,h in receipt.get('files',{}).items():
        require(re.fullmatch(r'\d{4}\.png',name),'invalid frame name');n=int(name[:4]);p=Path(root)/name
        require(1<=n<=N and (expected is None or n in expected),'frame out of range')
        require(png_valid(p) and digest(p)==h,f'invalid frame {name}');accepted[n]=p
    return accepted

def add_frames(dst,frames):
    dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    for n,p in frames.items():
        q=dst/f'{n:04d}.png'
        if q.exists():require(digest(q)==digest(p),'conflicting duplicate frame')
        else:shutil.copyfile(p,q)

def import_artifact(a,plan,dst,legacy=False,expected_run=None):
    """Never execute archive content; extract only named receipts and frames."""
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);fetch_zip(a,d/'a.zip')
        meta=gh(f'repos/{REPO}/actions/artifacts/{a}')
        require(not meta['expired'] and meta['digest']=='sha256:'+digest(d/'a.zip'),'archive digest mismatch')
        if expected_run is not None:require(meta['workflow_run']['id']==expected_run,'artifact run provenance mismatch')
        if legacy:require(meta['name']==BASE_NAMES[a] and meta['workflow_run']['head_sha']==BASE_SHA,'legacy artifact provenance mismatch')
        with zipfile.ZipFile(d/'a.zip') as z:
            names=set(z.namelist());require(len(names)==len(z.namelist()),'duplicate archive entries');recname='RUNTIME_RECEIPT.json' if legacy else 'receipt.json'
            require(recname in names,f'artifact {a}: receipt missing');r=json.loads(z.read(recname))
            if legacy:
                lo,hi=BASE_ARTIFACTS[a];require(r.get('status')=='TECHNICAL_RENDER_COMPLETE' and r.get('shard')==[lo,hi],'legacy range/status')
                require(r.get('native_sha256')==SOURCES['city'] and r.get('native_objects')==20401 and r.get('resolution')==[WIDTH,HEIGHT] and r.get('samples')==16,'legacy profile')
                comparison=json.loads(z.read('COMPARISON_RECEIPT.json'))
                require(comparison['source_bake_sha256']==SOURCES['bake'],'legacy reference bake mismatch')
                require(hashlib.sha256(z.read('sample_bake.json')).hexdigest()==r['bake_sha256'],'legacy generated bake mismatch')
                identity={k:r[k] for k in ('case','variant','source_frames','input_sha256','bake_sha256','native_sha256','resolution','samples')}
                identity['camera_path_sha256']=hashlib.sha256(z.read('CAMERA_PATH.json')).hexdigest()
                require('legacy_receipt_identity' not in plan or plan['legacy_receipt_identity']==identity,'cross-shard legacy identity mismatch')
                plan['legacy_receipt_identity']=identity
                plan.setdefault('source_artifacts',[]).append({'id':a,'archive_sha256':digest(d/'a.zip'),'range':[lo,hi]})
                require(set(r['files'])=={f'{i:04d}.png' for i in range(lo,hi+1)},'legacy coverage')
                r={'render_key':plan['key'],'files':r['files']}
            require({n for n in names if n.startswith('frames/') and n.endswith('.png')}=={'frames/'+n for n in r.get('files',{})},'archive coverage mismatch')
            for name in r.get('files',{}):
                require(re.fullmatch(r'\d{4}\.png',name),'unsafe frame name');entry='frames/'+name;require(entry in names,'missing frame');(d/name).write_bytes(z.read(entry))
            found=validate_receipt(d,r,plan['key']);add_frames(dst,found)
            return len(found)

def plan_cmd(a):
    require(os.getenv('GITHUB_ACTIONS')=='true','GitHub Actions only');require(a.workers in range(1,17),'workers 1..16');require(a.threads == 0,'keep benchmarked default threads; experimental settings belong in separate workflows');require(not(a.legacy and a.resume),'choose legacy or resume')
    identity=make_identity(a.threads);identity.update({'legacy_import':True} if a.legacy else {});p={'identity':identity,'key':key(identity),'fps':FPS,'width':WIDTH,'height':HEIGHT,'count':N,'legacy':a.legacy};root=Path('plan');root.mkdir(exist_ok=True);dst=root/'frames';dst.mkdir(exist_ok=True)
    if a.legacy:
        require(a.threads==0,'legacy uses default threads');require(capture(['git','rev-parse','HEAD:'+SOURCE])==BASE_BLOB,'legacy script drift');require(identity['props_tree']==capture(['git','rev-parse',BASE_SHA+':bo-scene-props']),'legacy props drift');require(identity['motion_sha256']==hashlib.sha256(subprocess.check_output(['git','show',BASE_SHA+':rc1-native-pilot/checkpoint_data/b08_b09_motion.json'])).hexdigest(),'legacy motion drift')
        r=gh(f'repos/{REPO}/actions/runs/{BASE_RUN}');require(r['head_sha']==BASE_SHA and r['conclusion']=='success','legacy provenance');
        for aid in BASE_ARTIFACTS:import_artifact(aid,p,dst,True,BASE_RUN)
    elif a.resume:
        r=gh(f'repos/{REPO}/actions/runs/{a.resume}');require(r['path'].split('@')[0]=='.github/workflows/render-audit-b09.yml','resume from compatible workflow only');require(r['status']=='completed','resume only completed/cancelled runs')
        # paginated artifact list, only our content-key namespace
        page=1
        while True:
            rows=gh(f'repos/{REPO}/actions/runs/{a.resume}/artifacts?per_page=100&page={page}')['artifacts']
            for x in rows:
                if x['expired']:continue
                if x['name'].startswith(('b09-worker-'+p['key']+'-','b09-verified-'+p['key']+'-')):import_artifact(x['id'],p,dst,False,a.resume)
            if len(rows)<100:break
            page+=1
    done={int(x.stem) for x in dst.glob('*.png')};missing=set(range(1,N+1))-done
    if a.legacy:require(not missing,'legacy assembly must be complete; do not mix with a new runtime')
    groups=partition(missing,a.workers);p['shards']=[{'part':i,'ranges':ranges(g),'predicted_seconds':round(sum(WEIGHTS[n-1] for n in g)+90*len(ranges(g)))} for i,g in enumerate(groups,1)]
    p['reused']=sorted(done);p['missing']=sorted(missing);write(root/'manifest.json',p);write(root/'receipt.json',{'render_key':p['key'],'files':{f'{n:04d}.png':digest(dst/f'{n:04d}.png') for n in done}})
    matrix={'include':[{'part':s['part']} for s in p['shards']] or [{'part':0}]}
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f"matrix={json.dumps(matrix,separators=(',',':'))}\nrender_key={p['key']}\nneeded={'true' if groups else 'false'}\n")
    print(json.dumps({'reused':len(done),'missing':len(missing),'shards':p['shards']}))

def worker_cmd(a):
    require(os.getenv('GITHUB_ACTIONS')=='true','GitHub Actions only');p=load('plan/manifest.json');require(p['identity']==make_identity(p['identity']['profile']['llvmpipe_threads']),'worker identity drift')
    shard=next(s for s in p['shards'] if s['part']==a.part);expected={i for lo,hi in shard['ranges'] for i in range(lo,hi+1)};root=Path('worker-out');dst=root/'frames';dst.mkdir(parents=True,exist_ok=True)
    write(root/'receipt.json',{'render_key':p['key'],'files':{}});t0=time.monotonic();failed=[]
    for attempt in range(2):
        todo=expected-{int(x.stem) for x in dst.glob('*.png')}
        if not todo:break
        for lo,hi in ranges(todo):
            chunk=root/'attempts'/f'{attempt}-{lo}-{hi}';chunk.mkdir(parents=True,exist_ok=True)
            env=dict(os.environ,GITHUB_ACTIONS='true',B09_RENDER_KEY=p['key'],LIBGL_ALWAYS_SOFTWARE='1')
            threads=p['identity']['profile']['llvmpipe_threads']
            if threads:env['LP_NUM_THREADS']=str(threads)
            else:env.pop('LP_NUM_THREADS',None)
            cmd=['xvfb-run','-a','blender','--gpu-backend','opengl','-b','source/MODERN_CITY_OPTIMIZED_WORKING.blend','--python-exit-code','1','--python','render_audit/render_entry.py','--',str(chunk.resolve()),str(lo),str(hi)]
            started=time.monotonic()
            with open(chunk/'render.log','w') as log:rc=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
            cp=chunk/'checkpoint.json'
            if cp.exists():
                frames=validate_receipt(chunk/'frames',load(cp),p['key'],set(range(lo,hi+1)))
                # Never accept a complete range whose author attestation failed. Partial
                # receipts are usable only after the original pre-render attestation.
                orig=chunk/'RUNTIME_RECEIPT.json'
                if orig.exists():
                    att=load(orig)
                    verified=att.get('native_sha256')==SOURCES['city'] and att.get('resolution')==[WIDTH,HEIGHT] and att.get('samples')==16
                    if verified and ((rc==0 and att.get('status')=='TECHNICAL_RENDER_COMPLETE') or (rc!=0 and len(frames)<hi-lo+1 and att.get('status')=='RENDERING')):
                        add_frames(dst,frames)
            write(root/'receipt.json',{'render_key':p['key'],'files':{x.name:digest(x) for x in dst.glob('*.png')}})
            print(json.dumps({'range':[lo,hi],'attempt':attempt+1,'exit':rc,'completed':len(list(dst.glob('*.png'))),'seconds':round(time.monotonic()-started,2)}),flush=True)
            if rc:failed.append([lo,hi,rc]);print((chunk/'render.log').read_text(errors='replace')[-1500:],flush=True)
    got={int(x.stem) for x in dst.glob('*.png')};write(root/'metrics.json',{'elapsed_seconds':time.monotonic()-t0,'part':a.part,'expected':sorted(expected),'done':sorted(got),'failures':failed})
    require(got==expected,'incomplete shard; resume using receipt')

def merge_cmd(a):
    p=load('plan/manifest.json');root=Path('result');dst=root/'frames';dst.mkdir(parents=True,exist_ok=True)
    add_frames(dst,validate_receipt('plan/frames',load('plan/receipt.json'),p['key']))
    metrics=[]
    for r in Path('workers').glob('*/receipt.json'):
        add_frames(dst,validate_receipt(r.parent/'frames',load(r),p['key']))
        if (r.parent/'metrics.json').exists():metrics.append(load(r.parent/'metrics.json'))
    got={int(x.stem) for x in dst.glob('*.png')};write(root/'receipt.json',{'render_key':p['key'],'files':{x.name:digest(x) for x in dst.glob('*.png')}});write(root/'report.json',{'expected':N,'done':len(got),'missing':sorted(set(range(1,N+1))-got),'workers':metrics,'legacy':p['legacy'],'reused':len(p['reused']),'scope':'technical motion preview, not approved final'})
    require(got==set(range(1,N+1)),'missing frames; no MP4')
    run(['ffmpeg','-v','error','-xerror','-y','-framerate',str(FPS),'-start_number','1','-i',str(dst/'%04d.png'),'-frames:v',str(N),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'b09-motion.mp4')])
    v=json.loads(capture(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_read_frames','-of','json',str(root/'b09-motion.mp4')]))['streams'][0]
    require((v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(WIDTH,HEIGHT,'24/1',N),'MP4 parity failure')
    run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number','1','-i',str(dst/'%04d.png'),'-vf',"select=not(mod(n\\,4)),scale=180:320,tile=5x2",'-frames:v','1',str(root/'contact.jpg')])
    write(root/'manifest.json',{'plan':p,'receipt':load(root/'receipt.json'),'video_probe':v,'output_sha256':{n:digest(root/n) for n in ('b09-motion.mp4','contact.jpg')},'visual':'REVIEW_REQUIRED'})
    (root/'SHA256SUMS.txt').write_text(''.join(digest(x)+'  '+x.name+'\n' for x in sorted(root.iterdir()) if x.is_file() and x.name!='SHA256SUMS.txt'))
    run(['sha256sum','-c','SHA256SUMS.txt'],cwd=root)
    print('TECHNICAL PASS: 38 frames, silent diagnostic MP4')

if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);a=s.add_parser('plan');a.add_argument('--workers',type=int,default=4);a.add_argument('--threads',type=int,default=0);a.add_argument('--resume',type=int,default=0);a.add_argument('--legacy',action='store_true');a.set_defaults(func=plan_cmd);a=s.add_parser('worker');a.add_argument('--part',type=int,required=True);a.set_defaults(func=worker_cmd);a=s.add_parser('merge');a.set_defaults(func=merge_cmd);a=p.parse_args();a.func(a)
