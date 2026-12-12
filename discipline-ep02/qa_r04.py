"""R04 preflight: verify every R03 support/hip and camera. Sample full scenes."""
import json,math,hashlib
from pathlib import Path
import episode as e
import episode_r03_baseline as b
import motion as m
KEYS=[12,48,72,152,183,235,260,352,380,402,426,465,486,516,550,570,600,675,690,700,810,840,948,1080]
def main():
    out=Path('preflight');out.mkdir(exist_ok=True)
    lower=['hip']+[side+'_'+joint for side in ('near','far') for joint in ('knee','ankle','foot','toe')]
    max_leg=0.;reach=0.;pose_changed=[]
    for f in range(1107):
        s=e.EpisodeStage(f);o=b.EpisodeStage(f)
        p=e.hero(f,s);q=b.hero(f,o)
        assert s.camera()==o.camera() and s.progress==o.progress,(f,'camera or root drift')
        assert all(math.isfinite(v) for pt in p.values() for v in pt)
        assert all(p[k]==q[k] for k in lower),(f,'lower-body changed')
        if p!=q:pose_changed.append(f)
        if 30<=f<=90 or 360<=f<=390 or 420<=f<=450 or 690<=f<=750 or 780<=f<=810:
            assert p==q,(f,'approved/corrected pose changed')
        reach=max(reach,max(math.dist(p[side+'_hand'],p['shoulder']) for side in ('near','far')))
    samples={}
    for f in KEYS:
        c,a=e.assemble_canvas(f);old,_=b.assemble_canvas(f)
        assert len(c.commands)>30
        for cmd in c.commands:
            assert math.isfinite(cmd['layer']) and 0<=cmd['opacity']<=1
            if 'points' in cmd:assert all(math.isfinite(v) for pt in cmd['points'] for v in pt)
        samples[f]={'r04':len(c.commands),'r03':len(old.commands),'delta':len(c.commands)-len(old.commands)}
    r={'status':'PASS','all_r03_lower_body_frames_exact':1107,'camera_and_root_exact':1107,'modified_upper_body_frames':len(pose_changed),'max_shoulder_hand':reach,'samples':samples,'visual_approval':'NOT_ASSERTED','scope':'lower-body and camera exactness, selected command validation; not subjective quality proof'}
    (out/'r04_report.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
if __name__=='__main__':main()
