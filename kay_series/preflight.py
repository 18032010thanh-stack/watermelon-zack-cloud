"""Rebuild-specific deterministic checks, not a substitute for visual review."""
import sys,math,json,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core.geometry import *
from core.rig import solve,validate
from ep02.story import *
from ep02.pose import pose_at
from core.design_system import HURDLES,SAW,madness_fx
from ep02.visual_props import rope_endpoint
def main():
    speeds=[];max_bone=max_root=max_joint=max_swing=0;prev={};gaps=[];warnings=[];max_ground_reach=0;gate_min_clearance=1000;min_hurdle=1000;min_saw=1000;max_rope_delta=0;zones=set();bridge_intrusions=[];head_top=1000;head_bottom=1000;swing_wrist_top=1000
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
            # Sample entire bones, not only their endpoint joints. Contact checks
            # are against actual designed prop surfaces, not abstract root position.
            segs=[(p['hip'],p['shoulder'])]+[(a,b) for key in ('legs','arms') for chain in p[key] for a,b in zip(chain,chain[1:])]
            nearby=[(lo,hi,hh) for _,_,lo,hi,hh,_ in HURDLES if abs(s['x']-(lo+hi)/2)<240 and t<=fall_time((lo+hi)/2,i)]
            if nearby or abs(s['x']-SAW[0])<260:
                samples=[(p['head'],20)]
                for a,b in segs:
                    for k in range(13):
                        u=k/12;samples.append(((a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u),4.5))
                for (x,y),r in samples:
                    for lo,hi,hh in nearby:
                        if lo-r<=x<=hi+r and y>=-r:min_hurdle=min(min_hurdle,y-r-hh)
                    if abs(s['x']-SAW[0])<260:
                        min_saw=min(min_saw,math.hypot(x-SAW[0],y-SAW[1])-SAW[2]-r)
            if s['mode']=='swing':
                ax,ay=s['anchor'];L=s['rope_length'];end,held=rope_endpoint(i,t,ax,ay,L,s,p)
                assert held
                max_rope_delta=max(max_rope_delta,abs(math.hypot(end[0]-ax,end[1]-ay)-L))
            # Verify angled bridge against core and legs, excluding hinge and intentional arm contact.
            ang=bridge_angle(i,t)
            if abs(ang)>8 and abs(s['x']-8780)<700 and not s['rank']:
                theta=-math.radians(ang);co,si=math.cos(theta),math.sin(theta)
                core=[(p['hip'],p['shoulder'])]+[(a,b) for chain in p['legs'] for a,b in zip(chain,chain[1:])]
                for a,b in core:
                    for k in range(13):
                        u=k/12;x=a[0]+(b[0]-a[0])*u-8780;y=a[1]+(b[1]-a[1])*u
                        xx=x*co-y*si;yy=x*si+y*co
                        if 36<xx<568 and -17<yy<-2:bridge_intrusions.append((i,n,round(xx,2),round(yy,2)))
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
                lane_top=HEADER+sum(LANE_HEIGHTS[:i])+i*GAP;floor=lane_top+LANE_HEIGHTS[i]-90
                hy=floor-(p['head'][1]-cam_y)*z
                head_top=min(head_top,hy-20*z-lane_top-61)
                head_bottom=min(head_bottom,lane_top+LANE_HEIGHTS[i]-(hy+20*z))
                if s['mode']=='swing':
                    wy=min(floor-(chain[-1][1]-cam_y)*z for chain in p['arms'])
                    swing_wrist_top=min(swing_wrist_top,wy-lane_top-61)
                screen_edge=54+(front(t,i)-cam_x)*z
                gaps.append(s['x']-front(t,i))
                assert 54<=screen_edge<=1026,(i,n,screen_edge)
            if s['rank']:assert t>=RANK_TIMES[i]
    assert max_root<35 and max_joint<65,(max_root,max_joint)
    assert statistics.median(speeds)>250
    assert max_swing<1.5,max_swing
    assert max_ground_reach<2,("foot reach",max_ground_reach)
    assert gate_min_clearance>=-1,("gate clearance",gate_min_clearance)
    assert min_hurdle>=-3,('hurdle penetration',min_hurdle)
    assert min_saw>=-3,('saw penetration',min_saw)
    assert max_rope_delta<2.5,('grip rope length',max_rope_delta)
    assert not bridge_intrusions,('angled bridge core overlap',bridge_intrusions[:10])
    assert swing_wrist_top>=16,('swing grip clipped',swing_wrist_top)
    assert head_top>=-3 and head_bottom>=-3,('head crop',head_top,head_bottom)
    assert madness_fx(25.8)['focus']>.9 and madness_fx(30.1)['black']>.97
    assert RANK_TIMES[2]<RANK_TIMES[1]<RANK_TIMES[3]<RANK_TIMES[0]
    assert sum(LANE_HEIGHTS)+GAP*3+HEADER+BOTTOM==1920
    print(json.dumps({'frames':FRAMES,'seconds':DURATION,'actors':FRAMES*4,'median_running_speed':statistics.median(speeds),'minimum_running_speed':min(speeds),'max_root_delta':max_root,'max_joint_delta':max_joint,'max_bone_error':max_bone,'max_swing_reach_clamp':max_swing,'max_ground_reach_clamp':max_ground_reach,'minimum_gate_clearance':gate_min_clearance,'hurdle_min_clearance':min_hurdle,'saw_min_clearance':min_saw,'rope_length_max_error':max_rope_delta,'bridge_core_intrusions':len(bridge_intrusions),'head_top_clearance_px':head_top,'head_bottom_clearance_px':head_bottom,'swing_wrist_top_clearance_px':swing_wrist_top,'hazard_edge_in_camera':'PASS','no_reverse_root':'PASS','rank_order':'PASS','layout':'PASS','warning':'Joint/visibility checks only; still and motion review required.'},indent=2))
if __name__=='__main__':main()
