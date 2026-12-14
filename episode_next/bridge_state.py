"""THE BRIDGE — deterministic animation blocking, no render on import.
World coordinates are stylized illustration units. No engineering simulation.
Reuse original fixed-length planar IK; contacts are owned by visible prop state.
"""
from pathlib import Path
import json,math,sys
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/"semantic_2d"),str(ROOT.parent/"cinematic_r06")]
from planar import *
from r08_actor import solve_pose
D=json.loads((ROOT/"direction.json").read_text())
B=json.loads((ROOT/"blocking.json").read_text())
P=json.loads((ROOT.parent/"cinematic_r06/r08_direction.json").read_text())
G=B["ground"];S=B["actor_scale"]
def phase(f,a,b):return smooth((f-a)/(b-a))
def shot_at(f):return next(s for s in D["shots"] if s["range"][0]<=f<s["range"][1])
def track(keys,f):
    if f<=keys[0][0]:return keys[0][1:]
    if f>=keys[-1][0]:return keys[-1][1:]
    for a,b in zip(keys,keys[1:]):
        if a[0]<=f<b[0]:return tuple(lerp(x,y,phase(f,a[0],b[0])) for x,y in zip(a[1:],b[1:]))
def pose(f,crew=False):
    if crew and f<850:
        key="look_up" if f<155 else "recover" if f<222 else "inspect" if f<685 else "recognize"
        v=P["poses"][key][:]
    else:
        k=shot_at(max(0,f-(3 if crew else 0)))["pose_keys"]
        v=track([[n,*P["poses"][name]] for n,name in k],f-(3 if crew else 0))
    return dict(zip(P["pose_fields"],v))
def foot_track(f,crew=False):
    xx=list(B["companion_initial_feet" if crew else "hero_initial_feet"]);lift=[0.,0.]
    for a,b,i,x in B["companion_steps" if crew else "hero_steps"]:
        if f<a:break
        q=clamp((f-a)/(b-a));xx[i]=lerp(xx[i],x,smooth(q))
        if f<b:lift[i]=9*sin(pi*q)**2
    return [(x,G-4.65*S-lift[i]) for i,x in enumerate(xx)]
def actor_args(f,crew=False):
    ft=foot_track(f,crew)
    face=-1 if crew and f<980 else -1 if not crew and 226<=f<280 else 1
    return dict(base=sum(p[0] for p in ft)/2,ground=G,scale=S,face=face,pose_override=pose(f,crew),feet_override=ft)
def envelope(f,name):
    a,b,c,d=B["grasp"][name]
    return phase(f,a,b)*(1-phase(f,c,d))
def prop_state(f):
    center=track(B["panel_centers"],f)
    # These are painted handles belonging to the same folded panel.
    panel_grips=[(center[0]-9,center[1]),(center[0]+9,center[1])]
    latch=(480+6*phase(f,559,610),737+12*phase(f,559,610))
    return dict(test_board_visible=f<B["board"]["visible_until"],test_board_attached=f<155,
                test_board_tilt=.35*phase(f,132,155)+1.15*max(0.,(f-155)/35),
                test_board_drop=155*max(0.,(f-155)/35)**2,
                first_span_deploy=phase(f,392,404),
                second_span_deploy=phase(f,559,610),
                panel_center=center,panel_grips=panel_grips,
                first_span_open=f>=404,second_span_open=f>=610,
                latch=latch)
def layout(f):
    assert 0<=f<1080
    props=prop_state(f);a=actor_args(f);b=actor_args(f,True)
    p=solve_pose(f,**a);q=solve_pose(f,**b)
    contacts={};other={}
    w=envelope(f,"panel")
    if w>0:
        contacts={0:(props["panel_grips"][0],w),1:(props["panel_grips"][1],w)}
    w=envelope(f,"latch")
    if w>0:contacts[1]=(props["latch"],w)
    w=envelope(f,"highfive")
    if w>0:
        pt=xy(p["shoulder"],q["shoulder"],.5);pt=(pt[0],pt[1]-16.)
        contacts[1]=(pt,w);other[1]=(pt,w)
    a["contacts"]=contacts;b["contacts"]=other
    p=solve_pose(f,**a);q=solve_pose(f,**b)
    def focus(name):
        h=p["head"];c=q["head"];panel=props["panel_center"]
        return {"hero":h,"gap":(470,725),"test_board":(325,785),
                "hero_board":xy(h,(325,805),.5),"panel":panel,
                "panel_hero":xy(h,panel,.5),"first_span":(380,765),
                "hero_gap":xy(h,(470,725),.5),"joint":(478,767),
                "joint_hero":xy(h,(478,767),.5),"both":xy(h,c,.5)}[name]
    keys=shot_at(f)["camera_keys"]
    k=[[n,*focus(name),z] for n,name,z in keys]
    cx,cy,zoom=track(k,f);view=View(cx,cy+55,zoom)
    return dict(frame=f,shot=shot_at(f)["id"],hero_args=a,companion_args=b,
                hero=p,companion=q,props=props,view=view,fade=phase(f,1050,1079))
def support_ok(f,x):
    return x<=310 or 430<=x<=490 or x>=630 or (f<155 and 310<x<=340) or (f>=404 and 310<x<462) or (f>=610 and 462<x<630)
def audit():
    hard=0;maxerr=0.;feet_checks=0
    for f in range(1080):
        s=layout(f)
        for key in ("hero","companion"):
            p=s[key]
            for foot in p["feet"]:
                if abs(foot[1]-(G-4.65*S))<.01:
                    assert support_ok(f,foot[0]),(f,"unsupported contact",foot)
                    feet_checks+=1
            for _,_,e in p["arms"]+p["legs"]:maxerr=max(maxerr,e);assert e<.15
            hard+=len(p["hard_contacts"])
        if f==303:assert len(s["hero"]["hard_contacts"])==2
        if f==155:assert max(p[0] for p in s["hero"]["feet"])<=310
        if f==520:assert all(430<=p[0]<=490 for p in s["hero"]["feet"])
        if f==828:assert all(p[0]>=630 for p in s["hero"]["feet"])
        if f==905:
            assert dist(s["hero"]["arms"][1][1],s["companion"]["arms"][1][1])<.001
            assert dist(s["hero"]["head"],s["companion"]["head"])>23.6*S+10
    return {"frames":1080,"foot_support_checks":feet_checks,"hard_hand_contacts":hard,"max_ik_error":maxerr,"status":"BLOCKING_CONTROLS_ONLY_NOT_VISUAL_APPROVAL"}
if __name__=="__main__":print(json.dumps(audit(),indent=2))
