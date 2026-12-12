"""Read exact V1 poses, not a newly designed gait or a copy of the V1 story.
Offline Master data is preferred. On GitHub the exact, hash-verified actor
projection is recovered from the existing immutable V1 source, once per process.
No baseline MP4 pixels or private music are used in production rendering.
"""
import hashlib, json, math
from functools import lru_cache
from pathlib import Path
import base_motion as bm
from stage import Stage
from canvas import Canvas
ROOT=Path(__file__).resolve().parent
JOINTS=['head','neck','shoulder','hip']+[f'{s}_{j}' for s in ('near','far') for j in ('elbow','hand','knee','ankle','toe','foot')]
DIGEST='a5768dd0e16ac2bfea7dca3772179cd1eb40edd5556d8b8f0f1044fba1911788'
CLIPS={'gait_open':(0,68),'pull_group':(222,351),'block':(526,547),'low_strike':(548,568),'uppercut':(570,587),'rear_grapple_flip':(590,641),'kick_enemy':(646,664),'counter':(665,682),'clock_grab_throw':(916,980),'grab_lift_throw':(979,1058),'landing':(1050,1107),'push_door_85':(76,94),'punch_tv_149':(141,164),'kick_phone_420':(414,431)}

def rec(p,opacity=1.):
    return {'hip':[round(x,4) for x in p['hip']], 'relative_joints':[[round(x,4) for x in bm.sub(p[k],p['hip'])] for k in JOINTS], 'opacity':round(float(opacity),5)}

@lru_cache(maxsize=1)
def bank():
    p=ROOT.parent/'MOTION_BANK.json'
    if p.is_file():
        data=json.loads(p.read_text());assert data['joint_order']==JOINTS
        for c in data['clips']:
            if c['id'] in CLIPS: assert tuple(c['range'])==CLIPS[c['id']]
        rows=[{k:r['actors'][k] for k in ('hero','distraction')} for r in data['frames']]
    else:
        # EXACT projection of the existing bank from pinned source. This
        # avoids transferring a redundant 1.4 MB asset through the connector.
        rows=[]
        for f in range(1107):
            st=Stage(f,progress=bm.root_progress(f));a=bm.draw_characters(Canvas(st.camera()),f,st)
            rows.append({'hero':rec(a['hero_pose']),'distraction':rec(a['distraction_pose'],a['distraction_opacity'])})
    assert len(rows)==1107
    assert hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()==DIGEST, 'V1 bank pose projection drift'
    return rows

def sample(clip,source_frame,hip,actor='hero',angle=0.):
    lo,hi=CLIPS[clip];x=max(lo,min(hi-1,source_frame));i=int(x);t=x-i;rows=bank();a=rows[i][actor];b=rows[min(i+1,hi-1)][actor]
    out={}
    for k,p,q in zip(JOINTS,a['relative_joints'],b['relative_joints']):
        xy=bm.mix(p,q,t);out[k]=bm.add(hip,bm.rotate(xy,angle))
    return out

def blend(p,clip,source_frame,w,actor='hero',legs=False,angle=0.):
    if w<=0:return p
    src=sample(clip,source_frame,p['hip'],actor,angle)
    # Keep world contacts from EP01. Source upper-body and joint shapes are
    # copied; knees use source bend as a guide while boots remain on the tread.
    out=dict(p)
    for k in JOINTS:
        if k in ('hip','near_foot','near_ankle','near_toe','far_foot','far_ankle','far_toe'):continue
        if k.endswith('_knee'):
            if not legs:continue
            side=k.split('_')[0];mid=bm.mix(src['hip'],src[side+'_ankle'],.5)
            bend=bm.sub(src[k],mid);dst=bm.add(bm.mix(p['hip'],p[side+'_ankle'],.5),bend)
        else:dst=src[k]
        out[k]=bm.mix(p[k],dst,w)
    return out

def phase(f,a,b,c,sa,sb,sc):
    if f<=b:return bm.lerp(sa,sb,bm.clamp((f-a)/max(1,b-a)))
    return bm.lerp(sb,sc,bm.clamp((f-b)/max(1,c-b)))
