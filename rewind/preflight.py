"""Validate the complete film's scene animation and flag large world-space jumps."""
from control import *
from bake import make
import math,collections
def test():
 start=time.time();dst=pathlib.Path('evidence');dst.mkdir(exist_ok=True);lock={};records=[];total=0
 positions={};seams=[];sp=collections.Counter();resets={}
 for q in shots:
    d=make(q);i=q['id'];count=q['end']-q['start']
    raw=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    lock[i]=hashlib.sha256(raw.encode()).hexdigest()
    assert len(d['frames'])==len(d['r01']['action_frames'])==len(d['r01']['prop_frames'])==count
    assert total==q['start']
    last=None;maxstep=0;minimum=10;distances=[];cracks=[]
    for j,(fr,a,p) in enumerate(zip(d['frames'],d['r01']['action_frames'],d['r01']['prop_frames'])):
        assert fr['cut']==0 and a['frame']==p['frame']==j
        assert sorted(fr['actors'])==sorted(q['cast'])
        ids=[x['id'] for x in p['props']];assert len(ids)==len(set(ids))
        assert all((pathlib.Path('author/assets/generated/faces')/(v['face']+'.png')).exists() for v in fr['actors'].values())
        if fr.get('speaker'):sp[fr['speaker']]+=1
        dist=math.dist(fr['cam']['pos'],fr['cam']['target']);minimum=min(dist,minimum);assert dist>1
        if last:
            maxstep=max(maxstep,max(math.dist(v['loc'],last[n]['loc']) for n,v in fr['actors'].items()))
        elif q['stage']==positions.get('stage'):
            for role,value in fr['actors'].items():
                if role in positions:
                    delta=math.dist(value['loc'],positions[role]['loc'])
                    if delta>.38:seams.append(dict(frame=total,actor=role,delta=round(delta,3)))
        if q['stage']=='road':
            h,k=[fr['actors'][r]['loc'] for r in ['hero','kid']];distances.append(math.dist(h[:2],k[:2]))
            if total in (9000,9450,9900,10350):resets[total]=[a['channels']['ball'],p['props'][0]['loc'],h[:2],k[:2]]
        cracks.append(a['channels']['cracks']);last=fr['actors'];total+=1
    positions=dict(**last,stage=q['stage'])
    records.append(dict(id=i,count=count,start=q['start'],end=q['end'],min_lens_distance=minimum,root_jump=maxstep,min_actor_gap=min(distances) if distances else None,cracks=[min(cracks),max(cracks)],bake=lock[i]))
 assert total==14400 and len(lock)==91
 write(dst/'bake_lock.json',lock);write(dst/'bake_report.json',dict(commit=git('rev-parse','HEAD'),identity=signature(),seconds=time.time()-start,total=total,shots=records,seams=seams,speech=sp,resets=resets,visual='UNKNOWN'))
 print(total,len(records),seams,sp,resets,flush=True)
if __name__=='__main__':test()
