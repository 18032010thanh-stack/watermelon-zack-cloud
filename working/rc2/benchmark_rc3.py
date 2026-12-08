"""Matched RC2/RC3 microbenchmark; original engine and post unchanged."""
import argparse, json, os, sys, time, subprocess, runpy, tempfile, statistics, math
from pathlib import Path
from PIL import Image, ImageChops
import parallel as rc
import rc3

def source(ep):
    return rc3.load_source(48022295535,'pair02-preview-plans',ep+'.json')

def sample(p):
    n=p['timeline'][0]['last']
    return sorted({f for k in range(6) for f in range(1+round(k*(n-8)/5),9+round(k*(n-8)/5))})

def benchmark(ep,variant,part):
    assert os.environ.get('GITHUB_ACTIONS')=='true'
    p=source(ep);assert p['width']==360 and p['samples']==4 and p['stage']=='preview'
    frames=sample(p);assert len(frames)==48
    chosen=frames[part::2] if variant in ('A','B') else frames[part*24:(part+1)*24]
    p.update(project=f'rc3-bench-{ep.lower()}-{variant.lower()}-{part}',timeline=[dict(scene='episode',first=f,last=f,count=1,seconds_per_frame=5.18 if ep=='C' else 4.805,label='') for f in chosen],setup_seconds=72.77,target_job_seconds=1000,max_parallel=1,reuse=[])
    p['watchdog']=dict(first_frame_seconds=300,gap_seconds=180,worker_budget_seconds=900,salvage_reserve_seconds=180)
    q=rc.make_plan(p);assert len(q['matrix']['include'])==1
    j=q['matrix']['include'][0];t=time.monotonic()
    if variant=='A':rc.render_job(p,j)
    else:rc3.render_worker(p,j)
    elapsed=time.monotonic()-t;out=Path('evidence');m=rc.read_json(out/'manifest.json')
    assert m['status']=='COMPLETE' and set(m['frames'])==set(map(str,chosen))
    result=dict(episode=ep,variant=variant,part=part,frames=chosen,worker_seconds=elapsed,timing=m['timing'],identity=m['identity'],hashes=m['frames'])
    if variant=='B' and part==0:
        script=Path('scratch/rc')/rc.POST;raw=Path('scratch/raw');subset=chosen[:8]
        try:
            with tempfile.TemporaryDirectory() as td:
                d=Path(td);sep=d/'sep';bat=d/'batch';sep.mkdir();bat.mkdir()
                t=time.monotonic()
                for f in subset:
                    name=f'k_{f:04d}.png';subprocess.run([sys.executable,str(script),str(raw/name),str(sep/name)],check=True)
                separate=time.monotonic()-t;t=time.monotonic()
                argv=sys.argv[:];paths=sys.path[:];sys.path.insert(0,str(script.parent))
                try:
                    for f in subset:
                        name=f'k_{f:04d}.png';sys.argv=[str(script),str(raw/name),str(bat/name)]
                        try:runpy.run_path(str(script),run_name='__main__')
                        except SystemExit as e:
                            if e.code not in (0,None):raise
                finally:sys.argv=argv;sys.path[:]=paths
                batch=time.monotonic()-t
                equal=True
                for f in subset:
                    name=f'k_{f:04d}.png'
                    with Image.open(sep/name) as a,Image.open(bat/name) as b:
                        equal &= a.size==b.size and ImageChops.difference(a.convert('RGB'),b.convert('RGB')).getbbox() is None
                result['post_probe']=dict(frames=len(subset),separate_seconds=separate,batch_seconds=batch,pixel_exact=equal)
        except (Exception,SystemExit) as e:result['post_probe']=dict(status='UNSUPPORTED',error=str(e)[:300])
    rc3.atomic_json(out/'benchmark.json',result)

def aggregate(root):
    rows=[];paths={}
    for f in Path(root).glob('*/benchmark.json'):
        m=rc.read_json(f);rows.append(m);paths[(m['episode'],m['variant'],m['part'])]=f.parent
    assert len(rows)==12,f'Expected 12 benchmark jobs, got {len(rows)}'
    comparison={}
    for ep in 'CD':
        by={}
        for v in 'ABC':
            rr=[r for r in rows if r['episode']==ep and r['variant']==v];assert len(rr)==2
            assert len({f for r in rr for f in r['frames']})==48
            by[v]={f:(r,paths[(ep,v,r['part'])]/'post'/f'k_{f:04d}.png') for r in rr for f in r['frames']}
        for v in 'BC':
            assert set(by['A'])==set(by[v])
            mismatches=[];pixel_mismatches=[]
            for f,(a,pa) in by['A'].items():
                b,pb=by[v][f];assert a['identity']==b['identity']
                if a['hashes'][str(f)]!=b['hashes'][str(f)]:
                    mismatches.append(f)
                    with Image.open(pa) as ia,Image.open(pb) as ib:
                        if ia.size!=ib.size or ImageChops.difference(ia.convert('RGB'),ib.convert('RGB')).getbbox() is not None:pixel_mismatches.append(f)
            comparison[ep+v]=dict(frames=48,sha_mismatches=mismatches,pixel_mismatches=pixel_mismatches)
    plans={}
    # Same full source, same measured costs, capacity sensitivity (simulation only).
    for ep in 'CD':
        p=source(ep);p['setup_seconds']=72.77
        for shot in p['timeline']:shot['seconds_per_frame']=5.18 if ep=='C' else 4.805
        plans[ep]={}
        for slots in range(1,9):
            base=dict(p,max_parallel=slots);old=rc.make_plan(base)
            opt=rc.make_plan(rc3.choose_plan(base,slots))
            plans[ep][str(slots)]={k:dict(shards=len(q['matrix']['include']),wall_s=q['estimated_parallel_seconds'],runner_s=q['estimated_runner_seconds']) for k,q in [('RC2',old),('RC3',opt)]}
    metrics={}
    for v in 'ABC':
        rr=[r for r in rows if r['variant']==v];n=sum(len(r['frames']) for r in rr)
        metrics[v]=dict(frames=n,worker_seconds=sum(r['worker_seconds'] for r in rr),median_worker_seconds=statistics.median(r['worker_seconds'] for r in rr),setup_seconds=sum(r['timing']['setup_seconds'] for r in rr),render_seconds=sum(r['timing']['render_wall_seconds'] for r in rr),post_seconds=sum(r['timing']['post_seconds'] for r in rr))
    jobs=[]
    try:
        api=f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}/jobs?per_page=100"
        for line in rc.gh('--paginate',api,'--jq','.jobs[] | @json').splitlines():
            if line.strip():
                j=json.loads(line);jobs.append({k:j.get(k) for k in ('name','started_at','completed_at','conclusion','runner_name','steps')})
    except Exception as e:print('JOB_TIMING_UNAVAILABLE',str(e)[:160])
    out=dict(status='MICROBENCH_COMPLETE',metrics=metrics,comparison=comparison,post_probes=[dict(episode=r['episode'],**r['post_probe']) for r in rows if 'post_probe' in r],full_plan_simulation=plans,job_times=jobs,limitations=['Representative 96 frames per variant; not end-to-end full-video A/B','C is contiguous chunks of sampled windows, not a full contiguous 590-frame sequence','Cache runtime alternative not tested','Technical equality is not visual/audio approval'])
    rc3.atomic_json('report/benchmark.json',out);print(json.dumps({k:out[k] for k in ('status','metrics','comparison','post_probes')},indent=2))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--episode',choices=['C','D']);a.add_argument('--variant',choices=list('ABC'));a.add_argument('--part',type=int,choices=[0,1]);a.add_argument('--aggregate');x=a.parse_args()
    if x.aggregate:aggregate(x.aggregate)
    else:benchmark(x.episode,x.variant,x.part)
