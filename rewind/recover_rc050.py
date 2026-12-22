"""Restore the one missing original part; leave all other artifacts unchanged."""
from control import *

def restore():
 req=batch();ident=signature();assert req['identity']==ident
 jobs=schedule(req['limits'])
 job=next(j for j in jobs if j['key']=='RC050_0001')
 target=pathlib.Path('media')/job['key']
 assert not target.exists()
 assert {p.name for p in target.parent.iterdir()}=={r['key'] for r in jobs if r!=job}
 pieces=[]; manifests=[]; receipts=[]; frames=[]
 for sub in recovery_parts(job):
    folder=pathlib.Path('repair')/sub['key']; file=folder/'part.mp4'
    r=read(folder/'part.json'); meta=read(folder/'r01_render_receipt.json')
    assert all(r[k]==v for k,v in sub.items()) and r['identity']==ident and r['sha256']==sha(file)
    assert str(r['run'])=='51054039879' and r['commit']=='0277eae26c8ed377e937c56cb5608cfe086e2419'
    assert meta['bake_sha256']==read(base/'bake_lock.json')[job['id']]
    assert meta['samples']==24 and meta['resolution']==[1080,1920] and meta['blender_version'].startswith('5.0.1')
    assert meta['render_profile']=='shadow_budget_1_6'
    raw=[json.loads(l) for l in (folder/'frame_receipts.jsonl').read_text().splitlines()]
    assert meta['frames_rendered']==list(range(sub['first'],sub['last']+1))==[l['frame'] for l in raw]
    assert r['png']==[l['png_sha256'] for l in raw] and r['time']==[l['render_seconds'] for l in raw]
    check(stream(file)[0],50)
    pieces.append(file.resolve()); manifests.append(r); receipts.append(meta); frames.extend(raw)
 target.mkdir()
 concat=target/'pieces.txt'
 concat.write_text(''.join("file '"+str(f)+"'\nduration %.9f\n"%(50/30) for f in pieces))
 out=target/'part.mp4'
 run('ffmpeg','-v','error','-f','concat','-safe',0,'-i',concat,'-c:v','copy','-video_track_timescale',90000,out)
 check(stream(out)[0],150)
 run('ffmpeg','-xerror','-v','error','-i',out,'-f','null','-')
 concat.unlink()
 meta=receipts[0].copy();meta['frames_rendered']=[l['frame'] for l in frames];meta['recovered_subparts']=receipts
 write(target/'r01_render_receipt.json',meta)
 (target/'frame_receipts.jsonl').write_text(''.join(json.dumps(l)+'\n' for l in frames))
 write(target/'part.json',dict(**job,identity=ident,sha256=sha(out),commit=git('rev-parse','HEAD'),
      run=os.environ['GITHUB_RUN_ID'],attempt=os.environ['GITHUB_RUN_ATTEMPT'],
      wall=sum(r['wall'] for r in manifests),png=[l['png_sha256'] for l in frames],
      time=[l['render_seconds'] for l in frames],recovered_subparts=manifests))
if __name__=='__main__':
 restore()
