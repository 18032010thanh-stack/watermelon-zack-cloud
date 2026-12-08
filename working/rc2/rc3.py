"""RC3 candidate adapted from ZACK_RC3_ORCHESTRATION_DRAFT; RC2 and author engine unchanged."""
from __future__ import annotations
import argparse, copy, json, math, os, queue, re, signal, subprocess, tempfile, threading, time, shutil
from pathlib import Path
import parallel as rc

def atomic_json(path,data):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');os.replace(tmp,p)

def allocate_slots(episodes,budget):
    rc.require(type(budget) is int and 1<=len(episodes)<=budget<=64,'Invalid budget')
    rows=copy.deepcopy(episodes);keys=set()
    for e in rows:
        rc.require(rc.ident(e['key']) and e['key'] not in keys,'Duplicate/invalid key')
        keys.add(e['key']);w=e.get('weight',1)
        rc.require(isinstance(w,(int,float)) and not isinstance(w,bool) and math.isfinite(w) and w>0,'Invalid weight')
        e['slots']=1
    for _ in range(budget-len(rows)):
        max(rows,key=lambda e:e.get('weight',1)/e['slots'])['slots']+=1
    return rows

def choose_plan(plan,slots):
    p=copy.deepcopy(plan);p['max_parallel']=slots
    rc.require(type(slots) is int and 1<=slots<=64,'Invalid slots')
    setup=float(p['setup_seconds']);cap=min(float(p.get('max_job_seconds',p['target_job_seconds'])),3000)
    rc.require(0<=setup<cap,'Invalid overhead/cap');p['max_job_seconds']=cap
    _,weights=rc.mapping_for(p);reused={(r['scene'],f) for r in p.get('reuse',[]) for f in r['frames']}
    targets={cap}
    for scene in p['scenes']:
        costs=[t for key,t in weights.items() if key[0]==scene and key not in reused]
        for n in range(1,min(len(costs),3*slots,256)+1):
            target=setup+sum(costs)/n+1e-6
            if setup<target<=cap:targets.add(target)
    options=[]
    for target in sorted(targets):
        trial=dict(p,target_job_seconds=target)
        try:q=rc.make_plan(trial)
        except ValueError:continue
        longest=max((j['predicted_seconds'] for j in q['matrix']['include']),default=0)
        if longest>cap or q['estimated_runner_seconds']>p.get('max_runner_seconds',float('inf')):continue
        options.append((q['estimated_parallel_seconds'],q['estimated_runner_seconds'],longest,trial,q))
    rc.require(bool(options),'No feasible plan')
    best=min(options,key=lambda x:x[:3]);q=best[4]
    print(json.dumps(dict(event='PLAN_ESTIMATE',options=len(options),wall_s=best[0],runner_s=best[1],shards=len(q['matrix']['include']),slots=slots)))
    return best[3]

def collect_reuse(plan,runs):
    from PIL import Image
    p=copy.deepcopy(plan);_,weights=rc.mapping_for(p);needed=set(weights);covered=set();refs=[]
    explicit={(r['run_id'],r['artifact']):r for r in p.get('reuse',[])}
    for run in sorted(set(runs)|{k[0] for k in explicit}):
        for name,row in sorted(rc.list_artifacts(run).items()):
            old=explicit.get((run,name))
            if not old and not name.startswith('rc2-'+p['project']+'-'):continue
            if covered==needed:break
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp)/'data';rc.fetch(row,folder);mf=folder/'manifest.json'
                try:
                    m=rc.read_json(mf);scene=m['scene']
                    if scene not in p['scenes'] or m['status'] not in ('COMPLETE','PARTIAL') or m['identity']!=rc.identity(p,scene):continue
                    if old and (rc.sha(mf)!=old['manifest_sha256'] or old['scene']!=scene):continue
                    allowed=set(old['frames']) if old else None;verified=[]
                    for f,checksum in m['frames'].items():
                        if not isinstance(f,str) or not f.isdecimal():continue
                        n=int(f);key=(scene,n)
                        if f!=str(n) or key not in needed or key in covered or (allowed is not None and n not in allowed):continue
                        path=folder/'post'/f'k_{n:04d}.png'
                        try:
                            if not path.is_file() or rc.sha(path)!=checksum:continue
                            with Image.open(path) as im:
                                if im.size!=(p['width'],m['identity']['height']):continue
                                im.verify()
                        except (OSError,ValueError,TypeError):continue
                        verified.append(n)
                    if verified:
                        refs.append(dict(run_id=run,artifact=name,scene=scene,frames=sorted(verified),identity=m['identity'],manifest_sha256=rc.sha(mf)))
                        covered.update((scene,n) for n in verified)
                except (KeyError,TypeError,ValueError,OSError,AttributeError) as e:print('REJECT_MANIFEST',name,str(e)[:160])
    p['reuse']=refs;p['recovery_generation']=int(p.get('recovery_generation',0))+1
    print(json.dumps(dict(event='RECOVERY_COVERAGE',reused=len(covered),missing=len(needed-covered))))
    return p

def stop_process(proc):
    if proc.poll() is not None:return
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:return
    try:proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.wait()

def run_blender(cmd,log_path,frames,deadline,first_timeout,gap_timeout):
    started=last=time.monotonic();expected=set(frames);times={};q=queue.Queue()
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True)
    def reader():
        try:
            for line in proc.stdout:q.put(line)
        finally:q.put(None)
    threading.Thread(target=reader,daemon=True).start();why=None
    try:
        with Path(log_path).open('w') as log:
            while True:
                try:line=q.get(timeout=.5)
                except queue.Empty:line=''
                if line is None:break
                if line:
                    print(line,end='',flush=True);log.write(line);log.flush()
                    m=re.search(r'FRAME (\d+) ([\d.]+)s',line)
                    if m and int(m[1]) in expected and m[1] not in times:times[m[1]]=float(m[2]);last=time.monotonic()
                now=time.monotonic()
                if now>=deadline:why='SOFT_JOB_BUDGET'
                elif first_timeout and not times and now-started>first_timeout:why='NO_FIRST_FRAME'
                elif gap_timeout and times and len(times)<len(expected) and now-last>gap_timeout:why='NO_FRAME_PROGRESS'
                if why:print('WATCHDOG',why,len(times),flush=True);stop_process(proc);break
        try:code=proc.wait(timeout=max(1,min(15,deadline-time.monotonic())))
        except subprocess.TimeoutExpired:why=why or 'PROCESS_EXIT_TIMEOUT';stop_process(proc);code=proc.returncode
    finally:
        if proc.poll() is None:stop_process(proc)
        if proc.stdout:proc.stdout.close()
    return code,times,why

def render_worker(p,j):
    from PIL import Image
    rc.require(j in rc.make_plan(p)['matrix']['include'],'Shard not in plan')
    t0=time.monotonic();out=Path('evidence');(out/'post').mkdir(parents=True)
    scene=p['scenes'][j['scene']];rows=rc.resolve_refs([rc.RUNTIME,scene]);work=Path('scratch');work.mkdir()
    rc.fetch(rows[rc.RUNTIME['run_id']][rc.RUNTIME['artifact']],work/'runtime')
    rc.fetch(rows[scene['run_id']][scene['artifact']],work/'scene')
    archive=rc.checked_file(work/'runtime',rc.RUNTIME);blend=rc.checked_file(work/'scene',scene)
    runtime=work/'rc';rc.safe_extract(archive,runtime)
    subprocess.run(['python',str(runtime/'tests/check_package.py')],check=True)
    subprocess.run(['bash','working/rc2/install_blender.sh'],check=True)
    raw=work/'raw';raw.mkdir();setup=time.monotonic()-t0
    ident=rc.identity(p,j['scene']);size=(p['width'],ident['height']);entries={};times={}
    policy=p.get('watchdog',{});budget=float(policy.get('retry_worker_budget_seconds',policy.get('worker_budget_seconds',3000)) if p.get('recovery_generation',0)>0 else policy.get('worker_budget_seconds',3000));reserve=float(policy.get('salvage_reserve_seconds',180))
    rc.require(120<budget<=3000 and 30<=reserve<budget,'Invalid budget')
    multiplier=float(policy.get('budget_multiplier',0))
    if multiplier:rc.require(multiplier>=1,'Invalid multiplier');budget=min(budget,max(2*reserve+120,multiplier*j['predicted_seconds']))
    first=float(policy.get('first_frame_seconds',0));gap=float(policy.get('gap_seconds',0));rc.require(first>=0 and gap>=0,'Invalid watchdog')
    def manifest(status,render_wall=0,post_wall=0,reason=None):
        atomic_json(out/'manifest.json',dict(status=status,scene=j['scene'],identity=ident,frames=entries,job=j['id'],plan_sha256=rc.digest(p),failure_reason=reason,timing=dict(setup_seconds=round(setup,2),render_wall_seconds=round(render_wall,2),post_seconds=round(post_wall,2),frame_seconds=times)))
    manifest('PARTIAL');start=time.monotonic()
    cmd=['/tmp/blender/blender','-b',str(blend.resolve()),'--python-exit-code','1','-P',str((runtime/rc.RENDERER).resolve()),'--',str(raw.resolve()),str(p['samples']),str(p['width']),','.join(map(str,j['frames']))]
    code,times,why=run_blender(cmd,out/'render.log',j['frames'],t0+budget-reserve,first,gap)
    render_wall=time.monotonic()-start;start_post=time.monotonic()
    # Batch is opt-in, benchmarked at preview settings only; the author post
    # script is invoked unchanged. A failed batch falls back to isolated calls.
    batch_size=p.get('post_batch_size',1)
    rc.require(type(batch_size) is int and 1<=batch_size<=16,'Invalid post batch size')
    rc.require(batch_size==1 or (p['stage']=='preview' and p['width']==360 and p['samples']==4),'Batch parity only tested at preview 360/4')
    postscript=str((runtime/rc.POST).resolve())
    valid=[]
    for f in j['frames']:
        source=raw/f'k_{f:04d}.png'
        if not source.is_file():continue
        try:
            with Image.open(source) as im:rc.require(im.size==size,'Raw size mismatch');im.verify()
            valid.append(f)
        except (OSError,ValueError) as e:print('INVALID_RAW',f,str(e)[:160])
    batch_code="import json,runpy,sys;from pathlib import Path\nscript=sys.argv[1];pairs=json.loads(sys.argv[2]);sys.path.insert(0,str(Path(script).parent))\nfor source,target in pairs:\n sys.argv=[script,source,target]\n try:runpy.run_path(script,run_name='__main__')\n except SystemExit as e:\n  if e.code not in (0,None):raise\n"
    for i in range(0,len(valid),batch_size):
        group=valid[i:i+batch_size];pairs=[(str(raw/f'k_{f:04d}.png'),str(out/'post'/f'k_{f:04d}.png')) for f in group]
        remaining=t0+budget-time.monotonic()
        if remaining<=0:why=why or 'SALVAGE_BUDGET';break
        done=False
        if len(group)>1:
            try:
                subprocess.run(['python','-c',batch_code,postscript,json.dumps(pairs)],check=True,timeout=max(1,remaining))
                for _,target in pairs:
                    with Image.open(target) as im:rc.require(im.size==size,'Batch post size mismatch');im.verify()
                done=True
            except (OSError,ValueError,subprocess.SubprocessError) as e:
                print('BATCH_FALLBACK',str(e)[:160])
                for _,target in pairs:Path(target).unlink(missing_ok=True)
        for f,(source,target) in zip(group,pairs):
            source=Path(source);target=Path(target)
            remaining=t0+budget-time.monotonic()
            if remaining<=0 and not done:why=why or 'SALVAGE_BUDGET';break
            try:
                if not done:subprocess.run(['python',postscript,str(source),str(target)],check=True,timeout=max(1,remaining))
                with Image.open(target) as im:rc.require(im.size==size,'Post size mismatch');im.verify()
                entries[str(f)]=rc.sha(target)
                if p['stage']=='preview' and f in {j['frames'][0],j['frames'][len(j['frames'])//2],j['frames'][-1]}:
                    (out/'qa_raw').mkdir(exist_ok=True);shutil.copy2(source,out/'qa_raw'/source.name)
            except (OSError,ValueError,subprocess.SubprocessError) as e:
                entries.pop(str(f),None);target.unlink(missing_ok=True);print('INVALID_FRAME',f,str(e)[:160])
            manifest('PARTIAL',render_wall,time.monotonic()-start_post,why)
    complete=code==0 and set(entries)=={str(x) for x in j['frames']}
    manifest('COMPLETE' if complete else 'PARTIAL',render_wall,time.monotonic()-start_post,why)
    rc.require(complete,'Incomplete shard')

def publish(p,output,retry=None):
    q=rc.make_plan(p);atomic_json(output,p)
    fields=dict(matrix=json.dumps(q['matrix'],separators=(',',':')),project=p['project'],hash=q['plan_sha256'][:12],has_render=str(q['has_render']).lower(),slots=str(q['max_parallel']))
    if retry is not None:fields['has_retry']=str(retry and q['has_render']).lower()
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        for k,v in fields.items():f.write(f'{k}={v}\n')

def load_source(run,artifact,file):
    rc.require(rc.safe_rel(file),'Invalid plan path')
    if not run:return rc.read_json(file)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'source';row=rc.resolve_refs([dict(run_id=run,artifact=artifact)])[run][artifact];rc.fetch(row,root)
        return rc.read_json(root/file)

def status_summary(repo,run):
    from collections import Counter
    base=f'repos/{repo}/actions/runs/{run}';data=json.loads(rc.gh(base));counts=Counter()
    for line in rc.gh('--paginate',base+'/jobs?per_page=100&filter=latest','--jq','.jobs[] | @json').splitlines():
        if line.strip():
            j=json.loads(line);counts[j.get('conclusion') or j['status']]+=1
    return dict(run=run,status=data['status'],conclusion=data.get('conclusion'),jobs=dict(counts),reviews=[n for n in rc.list_artifacts(run) if n.startswith('rc3-review-')])

def main():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='command',required=True)
    x=sub.add_parser('allocate');x.add_argument('--episodes',required=True);x.add_argument('--budget',type=int,required=True)
    x=sub.add_parser('prepare');x.add_argument('--key',required=True);x.add_argument('--source-run',type=int,default=0);x.add_argument('--artifact',default='');x.add_argument('--file',required=True);x.add_argument('--slots',type=int,required=True);x.add_argument('--resume-runs',default='[]');x.add_argument('--output',required=True);x.add_argument('--overhead',type=float,default=0);x.add_argument('--frame-seconds',type=float,default=0);x.add_argument('--watchdog-first',type=float,default=0);x.add_argument('--watchdog-gap',type=float,default=0);x.add_argument('--post-batch-size',type=int,default=0)
    x=sub.add_parser('render');x.add_argument('plan');x.add_argument('--job-json',required=True)
    x=sub.add_parser('reconcile');x.add_argument('plan');x.add_argument('--result',required=True,choices=['success','failure','skipped','cancelled']);x.add_argument('--output',required=True)
    x=sub.add_parser('assemble');x.add_argument('plan')
    x=sub.add_parser('status');x.add_argument('--repo',default='18032010thanh-stack/watermelon-zack-cloud');x.add_argument('--run-id',type=int,required=True)
    args=a.parse_args()
    if args.command=='status':print(json.dumps(status_summary(args.repo,args.run_id),separators=(',',':')));return
    if args.command=='allocate':
        rows=allocate_slots(json.loads(args.episodes),args.budget)
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('matrix='+json.dumps({'include':rows},separators=(',',':'))+'\n')
        return
    if args.command=='prepare':
        p=load_source(args.source_run,args.artifact,args.file);binding=rc.input_binding(p)
        rc.require(args.key==p['project'] and rc.ident(args.key),'Project mismatch')
        if args.post_batch_size:p['post_batch_size']=args.post_batch_size
        if args.overhead>0:p['setup_seconds']=args.overhead
        if args.frame_seconds>0:
            for shot in p['timeline']:shot['seconds_per_frame']=args.frame_seconds
        if args.watchdog_first or args.watchdog_gap:p['watchdog']=dict(p.get('watchdog',{}),first_frame_seconds=args.watchdog_first,gap_seconds=args.watchdog_gap,budget_multiplier=2)
        runs=json.loads(args.resume_runs);rc.require(isinstance(runs,list) and all(rc.positive_int(r) for r in runs),'Invalid resume runs')
        if runs or p.get('reuse'):p=collect_reuse(p,runs)
        p=choose_plan(p,args.slots);rc.require(binding==rc.input_binding(p),'Editorial binding changed')
        rc.resolve_refs([rc.RUNTIME,p['audio'],*p['scenes'].values(),*p.get('reuse',[])]);rc.verify_approval(p);publish(p,args.output)
    elif args.command=='render':render_worker(rc.read_json(args.plan),json.loads(args.job_json))
    elif args.command=='reconcile':
        p=rc.read_json(args.plan);q=rc.make_plan(p);run=int(os.environ['GITHUB_RUN_ID'])
        prefix=f'rc2-{p["project"]}-{q["plan_sha256"][:12]}-'
        expected={prefix+j['id'] for j in q['matrix']['include']}
        live=set(rc.list_artifacts(run)) if expected else set()
        if args.result in ('failure','cancelled') or not expected<=live:publish(choose_plan(collect_reuse(p,[run]),p['max_parallel']),args.output,retry=True)
        else:publish(p,args.output,retry=False)
    else:rc.assemble(rc.read_json(args.plan))
if __name__=='__main__':main()
