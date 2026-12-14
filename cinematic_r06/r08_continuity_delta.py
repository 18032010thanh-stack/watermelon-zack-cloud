"""R08 correction for observed F318-364 and F1640/F1750 issues.
Staged candidate: not imported into the running proof.
"""
from planar import *
from r08_actor import solve_pose
from r08_direction import pose_at
import director as d
import native_fx as fx
G=842
MARKS=([[1593,1605,0,3],[1610,1624,1,26],[1655,1669,1,14],[1669,1682,0,-8]],[[1596,1608,0,1],[1613,1627,1,22],[1657,1671,1,13],[1671,1684,0,-8]])
def phase(f,a,b):return smooth((f-a)/(b-a))
def performer_args(f,crew=False):
    sf=max(1558,f-(5 if crew else 0))
    p=dict(pose_at(sf))
    if crew:
        p["torso_lean_deg"]*=.65;p["head_tilt_deg"]*=.7
        p["left_hand_dx"]=-18.;p["left_hand_dy"]=30.
        p["hip_shift"]*=.93
    base=442 if crew else 318
    face=-1 if crew else 1
    scale=1.3
    offsets=[-11.,12.];lift=[0.,0.]
    for a,b,i,target in MARKS[int(crew)]:
        if sf<a:break
        q=clamp((sf-a)/(b-a));offsets[i]=lerp(offsets[i],target,smooth(q))
        if sf<b:lift[i]=10.2*sin(pi*q)**2
    feet=[(base+face*offsets[i]*scale,G-(4.65+lift[i])*scale) for i in range(2)]
    return dict(base=base,ground=G,scale=scale,face=face,pose_override=p,feet_override=feet)
def payoff_layout(f):
    a1=performer_args(f,False);a2=performer_args(f,True)
    p1=solve_pose(f,**a1);p2=solve_pose(f,**a2)
    p=xy(p1["shoulder"],p2["shoulder"],.5)
    meet=(p[0],p[1]-19.)
    # Three-frame snap, exact contact on F1640, prompt release before recoil.
    w=phase(f,1637,1640)*(1-phase(f,1640,1643))
    return a1,a2,p1,p2,meet,w
def contact_accent(pic,f,meet):
    n=f-1640
    if not 0<=n<6:return
    b=pic.batch("R08 correction / high-five contact accent",71.5)
    strength=1-smooth(n/6);x,y=meet
    for i in range(7):
        angle=i*2*pi/7+.21;rr=6+n*1.6
        a=(x+rr*cos(angle),y+rr*sin(angle))
        z=(x+(rr+5+3*strength)*cos(angle),y+(rr+5+3*strength)*sin(angle))
        b.line(a,z,1.1,(255,244,204),strength*.8,False)
def carry_loss_into_repair(pic,f):
    # Retain world-space age, location and the earlier debris silhouette.
    # Only the already existing repair camera changes at the editorial cut.
    if not 327<=f<365:return
    pic.groups=[g for g in pic.groups if not g.name.startswith("Repair / lingering rear haze")]
    fx.explosion(pic,f,d.T,d.IMPACT,G)
    d.fragments(pic,f,d.T,d.failure_state(d.T-1),d.IMPACT)
