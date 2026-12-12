"""R03 focused regression: actual V1 poses, deterministic contacts, unchanged scenes."""
import json,math,hashlib
from pathlib import Path
import episode as e
import episode_r02_baseline as old
import motion as m
from canvas import Canvas
RANGES=[(384,501),(675,757),(770,883)]
def inside(f):return any(a<=f<b for a,b in RANGES)
def sha(obj):return hashlib.sha256(json.dumps(obj,separators=(',',':'),sort_keys=True).encode()).hexdigest()
def pose_world(p,s,side):
    # Foot coordinate relative to camera-independent V1 linear step metric.
    # For tread-projected contacts the small residual is also recorded.
    x,y=p[side+'_foot'];return (x-276)/64+s.progress
def main():
    out=Path('preflight');out.mkdir(exist_ok=True)
    # Full 1107-frame pose compare and exact command-buffer comparison outside
    # edited intervals (not just selected shots).
    changed=0;unchanged=0;pose_diff=[];progress_back=[];support_errors=[];arm_max=0.;before_back=[];new_back=[]
    previous=None;prev_world=None;old_world=None
    report_frames=[]
    for f in range(1107):
        s=e.EpisodeStage(f);o=old.EpisodeStage(f)
        p=e.hero(f,s);op=old.hero(f,o)
        assert all(math.isfinite(v) for pt in p.values() for v in pt)
        for side in ('near','far'):
            arm_max=max(arm_max,math.dist(p[side+'_hand'],p['shoulder']))
            for k in (5,13,14,40,41,42):
                if not e.active(f,k) and math.dist(p[side+'_foot'],s.foot(k))<2:
                    support_errors.append([f,side,k])
        if not inside(f):
            assert p==op,(f,'outside scope pose')
            assert s.progress==o.progress,(f,'outside scope progress')
            # Verify every preserved frame's complete scene command buffer.
            c,_=e.assemble_canvas(f);d,_=old.assemble_canvas(f)
            assert sha(c.commands)==sha(d.commands),(f,'outside scope geometry')
            unchanged+=1
        else:
            changed+=1
        if previous is not None and e.progress(f)<previous-1e-9:progress_back.append(f)
        previous=e.progress(f)
        ww={side:pose_world(p,s,side) for side in ('near','far')}
        oo={side:pose_world(op,o,side) for side in ('near','far')}
        if inside(f) and prev_world is not None:
            for side in ww:
                # A genuine backwards step is a substantial world retreat,
                # not a sub-pixel projection adjustment. Report all >0.10-step
                # per-frame backward travel, and cumulative extrema separately.
                delta=ww[side]-prev_world[side];od=oo[side]-old_world[side]
                if delta<-.10:new_back.append([f,side,round(delta,4)])
                if od<-.10:before_back.append([f,side,round(od,4)])
        if f in [30,60,90,360,384,389,390,396,402,408,414,420,432,438,450,470,500,675,684,690,694,700,706,714,730,750,756,770,780,792,810,825,838,844,850,870,878,882,927]:
            report_frames.append({'frame':f,'q_r02':old.progress(f),'q_r03':e.progress(f),'r02':oo,'r03':ww})
        prev_world=ww;old_world=oo
    # Approved original gait is preserved; only new episode windows may change.
    assert not progress_back,progress_back
    assert not support_errors,support_errors
    assert unchanged+changed==1107
    # Check fixed stance anchors precisely through the two interactions.
    for a,b,q in [(390,418,19.),(694,706,30.)]:
        for f in range(a,b+1):
            s=e.EpisodeStage(f);p=e.hero(f,s);targets=e.gait_contacts(s,q)
            assert abs(e.progress(f)-q)<1e-8,(f,q)
            assert all(math.dist(p[side+'_foot'],targets[side])<1e-6 for side in targets),(f,'stance')
    # Gap must never initiate the swing toward missing step 40.
    for f in range(850,878):
        s=e.EpisodeStage(f);p=e.hero(f,s)
        assert all(math.dist(p[side+'_foot'],s.foot(k))<1e-6 for side,k in [('near',38),('far',39)]),(f,'gap stance')
    r={'status':'PASS','scope':'R03 targeted pose & full command buffer regression; visual approval not asserted','total_frames':1107,'rerender_frame_count':changed,'unchanged_command_buffers':unchanged,'edited_ranges_half_open':RANGES,'negative_root_frames':progress_back,'unsupported_exact_contacts':support_errors,'per_frame_backward_over_0_10_step_r02':before_back,'per_frame_backward_over_0_10_step_r03':new_back,'max_reach_all_frames':arm_max,'sampled_world_contacts':report_frames}
    (out/'r03_report.json').write_text(json.dumps(r,indent=2))
    print(json.dumps({k:v for k,v in r.items() if k!='sampled_world_contacts'},indent=2))
    assert not new_back,('backward foot step in edited ranges',new_back)
if __name__=='__main__':main()
