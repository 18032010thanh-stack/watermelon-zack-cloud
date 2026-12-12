"""Rebuild-specific deterministic checks, not a substitute for visual review."""
import sys,math,json,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core.geometry import *
from core.rig import solve,validate
from ep02.story import *
from ep02.pose import pose_at
def main():
    speeds=[];max_bone=max_root=max_joint=max_swing=0;prev={};gaps=[];warnings=[];max_ground_reach=0;gate_min_clearance=1000
    for i,tr in enumerate(TRACKS):
        assert tr[0][0]==0 and tr[-1][0]==DURATION
        assert all(b[0]>a[0] and b[1]>=a[1] for a,b in zip(tr,tr[1:]))
        assert all(b>=a for a,b in zip(FRONTS[i],FRONTS[i][1:]))
    for n in range(FRAMES):
        t=n/FPS
        for i in range(4):
            s=state(i,t);p=pose_at(i,t);err=validate(p);max_bone=max(max_bone,err)
            assert err<1e-5 and all(math.isfinite(v) for k in ('hip','shoulder','head') for v in p[k])
            pts=[p['hip'],p['shoulder'],p['head']]+[q for k in ('legs','arms') for chain in p[k] for q in chain[1:]]
            if i in prev:
                max_root=max(max_root,math.dist(prev[i][0],pts[0]))
                max_joint=max(max_joint,max(math.dist(a,b) for a,b in zip(prev[i],pts)))
            prev[i]=pts
            if s['mode'] in ('run','sprint'):speeds.append(s['speed'])
            if s['mode'] in ('run','sprint','walk','limp','balance','carry'):
                actual=solve(s,i);max_ground_reach=max(max_ground_reach,max(actual['errors'][:2]))
            # The gate must clear the actual drawn head and any joints underneath it.
            if not s['rank']:
                clearance=gate_clearance(t)
                if 10735-20<=p['head'][0]<=10796+20:gate_min_clearance=min(gate_min_clearance,clearance-p['head'][1]-20)
                for x,y in pts:
                    if 10735<=x<=10796:gate_min_clearance=min(gate_min_clearance,clearance-y-6)
            if s['mode']=='swing':
                actual=solve(s,i);max_swing=max(max_swing,max(actual['errors'][2:]))
            if not s['rank']:
                cam_x,cam_y,z=camera(i,t,s)
                screen_edge=54+(front(t,i)-cam_x)*z
                gaps.append(s['x']-front(t,i))
                assert 54<=screen_edge<=1026,(i,n,screen_edge)
            if s['rank']:assert t>=RANK_TIMES[i]
    assert max_root<35 and max_joint<65,(max_root,max_joint)
    assert statistics.median(speeds)>250
    assert max_swing<1.5,max_swing
    assert max_ground_reach<2,("foot reach",max_ground_reach)
    assert gate_min_clearance>=-1,("gate clearance",gate_min_clearance)
    assert RANK_TIMES[2]<RANK_TIMES[1]<RANK_TIMES[3]<RANK_TIMES[0]
    assert sum(LANE_HEIGHTS)+GAP*3+HEADER+BOTTOM==1920
    print(json.dumps({'frames':FRAMES,'seconds':DURATION,'actors':FRAMES*4,'median_running_speed':statistics.median(speeds),'minimum_running_speed':min(speeds),'max_root_delta':max_root,'max_joint_delta':max_joint,'max_bone_error':max_bone,'max_swing_reach_clamp':max_swing,'max_ground_reach_clamp':max_ground_reach,'minimum_gate_clearance':gate_min_clearance,'hazard_edge_in_camera':'PASS','no_reverse_root':'PASS','rank_order':'PASS','layout':'PASS','warning':'Joint/visibility checks only; still and motion review required.'},indent=2))
if __name__=='__main__':main()
