"""Deterministic preflight. Export the exact V1 pose bank, check EP02 frame logic."""
import json,math,sys,hashlib
from pathlib import Path
import motion as m
from stage import Stage
from episode import EpisodeStage,hero,antagonist,assemble_canvas,progress,active,gait
def check_pose(p):
    assert set(p)=={'hip','shoulder','head','neck','near_elbow','near_hand','far_elbow','far_hand','near_knee','near_ankle','near_foot','near_toe','far_knee','far_ankle','far_foot','far_toe'}
    assert all(math.isfinite(v) for pt in p.values() for v in pt)
def main():
    out=Path('preflight');out.mkdir(exist_ok=True)
    bank=[]
    unsupported=[]; maxreach=0
    for f in range(1107):
        st=Stage(f,m.root_progress(f))
        bank.append({'frame':f,'progress':m.root_progress(f),'hero':m._hero_pose(f,st),'camera':st.camera()})
        s=EpisodeStage(f);p=hero(f,s);q=antagonist(f,s)
        check_pose(p);check_pose(q)
        # Check stationary gait anchor and unavailable-support exact foot contacts.
        for side in ('near','far'):
            x,y=p[side+'_foot']
            for k in range(1,46):
                if not active(f,k) and math.dist((x,y),s.foot(k))<2:
                    unsupported.append([f,side,k])
            maxreach=max(maxreach,math.dist(p[side+'_hand'],p['shoulder']))
    (out/'v1_pose_bank.json').write_text(json.dumps(bank,separators=(',',':')))
    # Samples around the risky cues. Build command buffers with approved Canvas.
    frames=[0,20,68,78,183,235,266,402,416,432,450,570,585,612,684,714,810,901,927,948,972,990,1090,1106]
    command_counts={}
    for f in frames:
        c,a=assemble_canvas(f);assert len(c.commands)>20;command_counts[f]=len(c.commands)
    result={'frame_count':len(bank),'pose_finite':'PASS','source_pose_bank_sha256':hashlib.sha256((out/'v1_pose_bank.json').read_bytes()).hexdigest(),
    'unsupported_exact_contacts':unsupported,'max_shoulder_hand_distance':maxreach,'command_counts':command_counts,
    'visual_approval':'NOT_ASSERTED','scope':'finite pose and sampled command checks; not full visual or contact proof'}
    (out/'report.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    assert not unsupported, 'Exact foot contact on missing tread'
if __name__=='__main__':main()
