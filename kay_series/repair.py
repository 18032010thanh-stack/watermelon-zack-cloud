"""R4 localized correction. Preserve original R3 pixels outside exactly 388 proven changed frames."""
import json,sys,hashlib,subprocess,shutil,os
from pathlib import Path
from production import sha,verify_video,assemble
OLD_RUN='48965597698';OLD_COMMIT='54f91f3080d22e9ba27cfc3f1de28dad1ccc0892'
RANGES=[(653,847),(1661,1853)]
SIZE=1080*1920*3
def proof(old):
    code="""import json
from ep02.pose import pose_at
from ep02.story import FRAMES
print(json.dumps([[(p['hip'],p['shoulder'],p['head'],p['legs'],p['arms']) for p in [pose_at(i,n/60) for i in range(4)]] for n in range(FRAMES)]))
"""
    paths=[Path(old).resolve(),Path(__file__).resolve().parent]
    a,b=[json.loads(subprocess.check_output([sys.executable,'-c',code],cwd=p)) for p in paths]
    changed=[n for n,(x,y) in enumerate(zip(a,b)) if x!=y]
    assert len(a)==len(b)==2520
    assert changed==[n for lo,hi in RANGES for n in range(lo,hi+1)],changed
    print(json.dumps({'old_commit':OLD_COMMIT,'changed_frames':len(changed),'ranges':RANGES,'unchanged_frames':2520-len(changed),'proof':'all four complete joint arrays compared at every frame'}))
def exact_read(f,n):
    data=f.read(n)
    if not data:return None
    while len(data)<n:
        more=f.read(n-len(data))
        if not more:raise EOFError('Truncated frame')
        data+=more
    return data
def decoder(p):
    return subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','4','-i',str(p),'-map','0:v:0','-an','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'],stdout=subprocess.PIPE)
def pixel_md5(p):
    s=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-map','0:v:0','-an','-pix_fmt','rgb24','-f','framemd5','-'],text=True)
    return [line.split(',')[-1].strip() for line in s.splitlines() if line and not line.startswith('#')]
def splice(original,patch,out,offset,length,count):
    original,patch,out=map(Path,(original,patch,out))
    d=decoder(original);q=decoder(patch)
    e=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-an','-c:v','libx264rgb','-crf','0','-preset','fast','-threads','4','-g','120','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    selected=[]
    try:
        for n in range(count):
            x=exact_read(d.stdout,SIZE);assert x is not None
            if offset<=n<offset+length:
                x=exact_read(q.stdout,SIZE);assert x is not None
            selected.append(hashlib.md5(x).hexdigest())
            e.stdin.write(x)
        assert exact_read(d.stdout,SIZE) is None and exact_read(q.stdout,SIZE) is None
        e.stdin.close();assert d.wait()==q.wait()==e.wait()==0
    except BaseException:
        for p in (d,q,e):p.kill()
        raise
    verify_video(out,count)
    actual=pixel_md5(out);assert actual==selected,'Lossless splice changed pixels'
    return hashlib.sha256(''.join(actual).encode()).hexdigest()
def records(root,expected_run,expected_commit):
    rows=[]
    for p in Path(root).rglob('part.json'):
        d=json.loads(p.read_text());v=p.with_suffix('.mp4')
        assert d['run_id']==expected_run and d['commit']==expected_commit
        assert sha(v)==d['sha256'];verify_video(v,d['count'])
        rr=json.loads((p.parent/'render_receipt.json').read_text())
        assert [r['frame'] for r in rr['frames']]==list(range(d['first'],d['last']+1))
        rows.append((d['first'],d,v,rr,p.parent))
    return sorted(rows,key=lambda x:x[0])
def merge(originals,patches,merged,run_id,commit):
    old=records(originals,OLD_RUN,OLD_COMMIT);new=records(patches,run_id,commit)
    assert [(d['first'],d['last']) for _,d,*_ in old]==[(0,629),(630,1259),(1260,1889),(1890,2519)]
    assert [(d['first'],d['last']) for _,d,*_ in new]==RANGES
    merged=Path(merged);merged.mkdir(exist_ok=True)
    report=[]
    for a,d,v,r,srcdir in old:
        dest=merged/str(a);dest.mkdir(exist_ok=True);(dest/'qa').mkdir(exist_ok=True)
        hit=[q for q in new if d['first']<=q[1]['first'] and q[1]['last']<=d['last']]
        part=dest/'part.mp4';frames=[]
        if hit:
            assert len(hit)==1;_,pd,pv,pr,pdir=hit[0]
            lo=pd['first'];hi=pd['last'];n=hi-lo+1
            dig=splice(v,pv,part,lo-a,n,d['count'])
            repl={f['frame']:f for f in pr['frames']}
        else:
            shutil.copyfile(v,part);assert sha(part)==d['sha256']
            lo=hi=-1;n=0;dig=None;repl={};pd=None
        for f in r['frames']:
            replacement=f['frame'] in repl
            item=dict(repl[f['frame']] if replacement else f)
            item['source_run']=run_id if replacement else OLD_RUN
            item['source_commit']=commit if replacement else OLD_COMMIT
            frames.append(item)
        for f in (srcdir/'qa').glob('*.png'):
            if int(f.stem) not in repl:shutil.copyfile(f,dest/'qa'/f.name)
        if hit:
            for f in (pdir/'qa').glob('*.png'):shutil.copyfile(f,dest/'qa'/f.name)
        rr=dict(r,frames=frames,run_id=run_id,commit=commit,method='R3 exact original pixels plus R4 corrected native frames; no full rerender')
        (dest/'render_receipt.json').write_text(json.dumps(rr))
        meta=dict(d,run_id=run_id,commit=commit,sha256=sha(part),bytes=part.stat().st_size,render_seconds=(pd['render_seconds'] if pd else 0),provenance={'reused_run':OLD_RUN,'reused_commit':OLD_COMMIT,'reused_frames':d['count']-n,'repaired_frames':n,'patch_range':[lo,hi] if hit else None,'lossless_decoded_pixel_hash':dig,'original_video_sha256':d['sha256'],'patch_video_sha256':pd['sha256'] if pd else None})
        (dest/'part.json').write_text(json.dumps(meta,indent=2));report.append(meta)
    assert sum(q['provenance']['repaired_frames'] for q in report)==388
    (merged/'repair_report.json').write_text(json.dumps({'reused_frames':2132,'native_repaired_frames':388,'full_frames':2520,'source_run':OLD_RUN,'repair_run':run_id,'shards':report},indent=2))
if __name__=='__main__':
    if sys.argv[1]=='proof':proof(sys.argv[2])
    elif sys.argv[1]=='merge':merge(*sys.argv[2:7])
    else:raise ValueError(sys.argv)
