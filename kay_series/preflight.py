"""Full-timeline deterministic preflight. No Blender required."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core.geometry import *
from core.rig import solve,validate
from ep02.story import *
def main():
    errors=[];max_bone=0;max_swing=0;max_stance=0;mode_counts={};previous_front=-1e9
    for n in range(FRAMES):
        t=n/60;f=front(t)
        assert f>=previous_front;previous_front=f
        for i in range(4):
            s=state(i,t);p=solve(s,i);err=validate(p);max_bone=max(max_bone,err)
            assert err<1e-6 and all(math.isfinite(v) for k in ('hip','shoulder','head') for v in p[k])
            mode=s['mode'];mode_counts[mode]=mode_counts.get(mode,0)+1
            if mode=='swing':max_swing=max(max_swing,max(p['errors'][2:]))
            if mode in ('run','sprint','walk','balance','limp','carry'):
                max_stance=max(max_stance,max(p['errors'][:2]))
            if s['rank']:assert t>=RANK_TIMES[i]
    assert max_swing<1, max_swing
    assert max_stance<8, max_stance
    assert sum(LANE_HEIGHTS)+GAP*3+HEADER+BOTTOM==1920
    assert RANK_TIMES[2]<RANK_TIMES[3]<RANK_TIMES[1]<RANK_TIMES[0]
    assert abs(lift_height(0,34.2)+170)<1e-5 and abs(lift_height(0,38.4)-240)<1e-5
    assert bridge_angle(2,23.1)==0
    print(json.dumps({'frames':FRAMES,'actor_states':4*FRAMES,'max_bone_length_error':max_bone,'swing_reach_clamp':max_swing,'max_gait_foot_reach_clamp':max_stance,'modes':mode_counts,'layout':'PASS','rank_order':'PASS','collapse_monotonic':'PASS','mechanics_endpoints':'PASS','limitations':'Geometric joint length and target reach tests, not full visual or collision certification'},indent=2))
if __name__=='__main__':main()
