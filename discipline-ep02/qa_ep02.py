"""Evaluate all EP02 frames against V1 source geometry, without Blender rendering."""
import math,json,sys
from pathlib import Path
from render import assemble_canvas
from stage import Stage
from motion import root_progress, gait_pose, _hero_pose, prop_contact, _ACTIONS
from ep02_layout import LAYOUT
from ep02_props import EVENTS
def main():
    errors=[];p=[];last=None
    for f in range(1107):
        s=Stage(f,progress=root_progress(f))
        c,a=assemble_canvas(f)
        for n,pose in [('hero',a['hero_pose']),('distraction',a['distraction_pose'])]:
            for key,xy in pose.items():
                if not all(math.isfinite(float(z)) for z in xy):errors.append([f,n,key,'nonfinite'])
        if not c.commands:errors.append([f,'empty canvas'])
        if last is not None and a['progress']<last-1e-8:errors.append([f,'progress reverses'])
        last=a['progress']
        p.append({'frame':f,'progress':last,'hero_pose':a['hero_pose'],'hero_hands':a['hero_hands'],'hero_feet':a['hero_feet']})
    contacts=[]
    for f,kind,name,contact,pre,rec in _ACTIONS:
        s=Stage(f,progress=root_progress(f))
        pose=_hero_pose(f,s)
        hand=pose['near_foot' if contact=='foot' else 'near_hand']
        target=prop_contact(name,s,contact,secondary=f in (492,906),frame=f)
        err=math.dist(hand,target)
        contacts.append({'frame':f,'slot':name,'gap_px':round(err,6),'target':target})
        if err>1e-5:errors.append([f,'contact gap',err])
    result={'frames':len(p),'progress':p[-1]['progress'],'contacts':contacts,'errors':errors,'status':'PASS' if not errors else 'FAIL'}
    print(json.dumps(result,indent=2))
    if len(sys.argv)>1:
        out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
        (out/'pose_cache_ep02.json').write_text(json.dumps(p))
        (out/'qa_ep02.json').write_text(json.dumps(result,indent=2))
    if errors:raise SystemExit(1)
if __name__=='__main__':main()
