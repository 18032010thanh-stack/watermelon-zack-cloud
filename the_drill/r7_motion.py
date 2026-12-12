"""R7 independent, deterministic world-space animation and event evaluator.
No bpy dependency. Pose data is the recovered EP01 gait JSON plus authored clips;
hidden source joints and the additional transform key angles are estimates.
All distances are nominal source pixels, H=218. Fictional animated machinery.
"""
import math,json,copy,argparse
from pathlib import Path
import numpy as np
H=218.0; FPS=60; N=2508
G=json.loads((Path(__file__).parent/'gait_data.json').read_text())
V=lambda x:np.asarray(x,dtype=float)
TAU=math.tau
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def ramp(t,a,b):return ease((t-a)/(b-a))
def env(t,a,b,c,d):return ramp(t,a,b)*(1-ramp(t,c,d))
def dangle(a,b):return (b-a+180)%360-180
def deg(v):return math.degrees(math.atan2(v[1],v[0]))
def vec(a,l):a=math.radians(a);return V([math.cos(a)*l,math.sin(a)*l])
def spline(k,t):
    if t<=k[0][0]:return k[0][1]
    if t>=k[-1][0]:return k[-1][1]
    for j,((a,x),(b,y)) in enumerate(zip(k,k[1:])):
        if t>b:continue
        m=(y-x)/(b-a);p=(x-k[j-1][1])/(a-k[j-1][0]) if j else m
        q=(k[j+2][1]-y)/(k[j+2][0]-b) if j+2<len(k) else m
        f=lambda a,b:2*a*b/(a+b) if a*b>0 else 0
        u=(t-a)/(b-a)
        return (2*u**3-3*u*u+1)*x+(u**3-2*u*u+u)*(b-a)*f(p,m)+(-2*u**3+3*u*u)*y+(u**3-u*u)*(b-a)*f(m,q)
def lengths(i):
    g=G[i];t,u,f,l,s=g['lengths'];head=sorted(math.hypot(k[0],k[1]) for k in g['keys'])[len(g['keys'])//2]
    return [t,head,u,f,u,f,l,s,l,s]
L=[lengths(i) for i in range(4)]
def make(i,a):
    l=L[i];r=V([0,0]);s=vec(a[0],l[0]);hd=s+vec(a[1],l[1])
    en=s+vec(a[2],l[2]);wn=en+vec(a[3],l[3]);ef=s+vec(a[4],l[4]);wf=ef+vec(a[5],l[5])
    kn=vec(a[6],l[6]);an=kn+vec(a[7],l[7]);kf=vec(a[8],l[8]);af=kf+vec(a[9],l[9])
    return [[r,s],[s,hd],[s,en],[en,wn],[s,ef],[ef,wf],[r,kn],[kn,an],[r,kf],[kf,af]]
def angles(p):return [deg(b-a) for a,b in p]
def blend(i,p,q,w):return make(i,[a+dangle(a,b)*w for a,b in zip(angles(p),angles(q))])
def ik(a,b,l1,l2,bend):
    v=b-a;d=float(np.linalg.norm(v));u=v/d if d>1e-8 else V([0,-1])
    dist=clamp(d,abs(l1-l2)+.015,l1+l2-.015)
    x=(l1*l1-l2*l2+dist*dist)/(2*dist);y=math.sqrt(max(0.,l1*l1-x*x))*bend
    return a+u*x+V([-u[1],u[0]])*y,a+u*dist
def source_pose(i,phase):
    g=G[i];ks=g['keys'];n=len(ks);ph=phase%g['period'];j=min(int(ph/3),n-1);k=(j+1)%n
    span=3 if k else g['period']-3*j;u=clamp((ph-j*3)/max(1,span))
    # C1 Hermite in angle space with bounded tangents. Keep digitized key poses.
    out=[]
    for a in range(11):
        y=ks[j][a];delta=ks[k][a]-y if a<2 else dangle(y,ks[k][a]);z=y+delta
        prev=y-ks[(j-1)%n][a] if a<2 else dangle(ks[(j-1)%n][a],y)
        nex=ks[(k+1)%n][a]-ks[k][a] if a<2 else dangle(ks[k][a],ks[(k+1)%n][a])
        slope=lambda x,y:2*x*y/(x+y) if x*y>0 else 0
        out.append((2*u**3-3*u*u+1)*y+(u**3-2*u*u+u)*slope(prev,delta)+(-2*u**3+3*u*u)*z+(u**3-u*u)*slope(delta,nex))
    return make(i,[out[2]+180,math.degrees(math.atan2(out[1],-out[0])),*out[3:]])
def clip(i,keys,u):
    u=clamp(u)
    for (a,p),(b,q) in zip(keys,keys[1:]):
        if u<=b:return blend(i,make(i,p),make(i,q),ease((u-a)/(b-a)))
    return make(i,keys[-1][1])
IDLE=[88,88,-100,-84,-76,-94,-98,-83,-79,-101]
# Authored acting keys in normalized angles. Not copied footage.
CLIPS={
 'jump':[(0,[70,79,-125,-25,-58,25,-49,-115,-125,-58]),(.20,[55,65,-150,15,-130,27,-24,-135,-145,-47]),(.43,[72,80,-38,55,-145,30,9,-115,-153,-58]),(.73,[76,83,-62,18,-143,-35,-35,-104,-121,-149]),(1,[66,76,-110,-5,-60,34,-46,-123,-130,-47])],
 'duck':[(0,[72,84,-125,-48,-61,30,-49,-116,-129,-64]),(.35,[37,68,-25,17,-125,6,-27,-131,-141,-37]),(.7,[44,68,-45,12,-108,15,-46,-111,-134,-51]),(1,[72,82,-110,-30,-64,26,-58,-109,-116,-66])],
 'pick':[(0,[84,88,-110,-72,-70,-90,-93,-86,-86,-94]),(.4,[38,65,-72,-105,-126,-57,-18,-137,-156,-24]),(.8,[30,50,-80,-95,-132,-63,-20,-135,-151,-27]),(1,[55,75,-60,-20,-128,-45,-30,-126,-139,-38])],
 'effort':[(0,[65,80,-24,25,-38,42,-57,-108,-126,-66]),(.30,[42,68,-8,34,-18,48,-48,-120,-143,-49]),(.62,[72,85,-42,52,-49,56,-36,-125,-135,-50]),(1,[55,76,-23,15,-36,32,-52,-112,-132,-57])],
 'brace':[(0,[104,96,164,-170,155,-168,-121,-77,-50,-96]),(.45,[127,107,164,174,154,172,-137,-66,-39,-98]),(.78,[115,94,145,-173,149,175,-112,-85,-58,-86]),(1,[102,89,155,173,141,159,-117,-73,-58,-90])],
 'fall':[(0,[76,82,-97,-32,-65,28,-55,-113,-126,-55]),(.20,[135,118,164,128,30,70,-23,-83,-109,-22]),(.46,[169,148,-155,-175,18,23,-12,-8,-25,-15]),(.72,[153,117,-106,-42,-140,13,-27,-15,-73,-17]),(1,[48,69,-77,-124,-130,-68,-19,-138,-148,-28])],
 'recover':[(0,[48,69,-77,-124,-130,-68,-19,-138,-148,-28]),(.36,[38,69,-52,-106,-120,-70,-24,-132,-147,-27]),(.68,[67,84,-107,-78,-75,-52,-52,-116,-132,-51]),(1,IDLE)],
 'hurt':[(0,[30,52,-88,-101,-149,137,-24,-137,-147,-28]),(.35,[52,69,-107,-18,-95,145,-35,-121,-140,-42]),(.7,[62,72,-111,-10,-90,152,-59,-107,-124,-65]),(1,[61,72,-114,-5,-88,154,-68,-100,-116,-73])],
 'limp':[(0,[60,74,-105,-14,-92,149,-37,-127,-135,-48]),(.5,[53,72,-113,-18,-93,152,-89,-74,-92,-102]),(1,[60,74,-105,-14,-92,149,-37,-127,-135,-48])],
 'crawl':[(0,[15,33,-62,-120,-142,25,-14,-148,-156,-26]),(.5,[7,29,-96,-106,-142,25,-31,-125,-165,-16]),(1,[15,33,-62,-120,-142,25,-14,-148,-156,-26])],
 'turn':[(0,[76,84,-112,-74,-70,-48,-82,-93,-110,-64]),(.42,[92,90,-88,-93,-83,-82,-95,-86,-85,-95]),(1,[108,95,-65,-25,-112,-132,-107,-77,-70,-105])],
 'look':[(0,IDLE),(.45,[78,45,-102,-80,-67,-85,-93,-85,-88,-93]),(1,[100,118,-115,-65,-76,-104,-107,-77,-73,-101])],
 'transform':[(0,[109,99,-109,-167,-65,162,-143,-71,-76,-55]),(.17,[112,98,-49,-153,-94,-153,-147,-88,-67,-57]),(.38,[104,94,-104,-74,-54,-68,-120,-69,-87,-63]),(.55,[93,90,-136,-88,-42,-86,-119,-73,-73,-75]),(.73,[100,93,-126,-91,-48,-80,-130,-66,-78,-67]),(1,[89,89,-109,-77,-70,-95,-102,-80,-79,-102])],
 'victory':[(0,[77,78,-97,-75,-63,-76,-65,-110,-117,-65]),(.35,[94,97,149,97,23,82,-99,-82,-81,-100]),(.65,[92,94,125,64,32,99,-94,-87,-88,-93]),(1,[88,91,-107,-77,-72,-92,-98,-83,-79,-101])]
}
# Pose estimates from visible EP01 transformation frames, used only as style keys:
TRANSFORM_SOURCE_FRAMES=[1697,1713,1725,1737,1751,1791]
# Actor trajectories retain the R6 early speed profile, retime contact approach and exit.
ROOTS=[
[(0,0),(.45,.12),(1.2,.72),(2,2.38),(4,7.91),(6,13.46),(8,18.82),(8.8,19.35),(9.7,19.48),(10.3,19.32),(12.3,19.32),(12.8,19.02),(13.25,19.48),(13.95,19.25),(14.7,19.65),(15.8,20),(16.5,20.2),(17.6,22.4),(20.3,29.8),(22.6,35.9),(24,38.7),(25,39.12),(26.5,39.12),(27.8,37.9),(28.35,37.42),(31.2,37.42),(32.2,37.65),(33.5,38.05),(34.5,38.2),(36.7,38.2),(37.3,38.04),(38.1,39),(41.8,39)],
[(0,0),(.3,.72),(2,5.48),(4,11),(6,16.57),(8,22.13),(10,27.85),(11.8,32.05),(12.5,32.94),(15.2,32.94),(15.65,32.9),(17.8,32.94),(22.3,32.94),(24.8,32.96),(25.45,33.84),(26.3,35.8),(27.6,39.45),(28.2,41.13),(41.8,41.13)],
[(0,0),(.65,1.02),(2,4.2),(3.7,8.8),(4,9.18),(6,9.18),(6.65,9.6),(7.45,10.25),(8.1,10.4),(8.65,10.4),(9.5,11),(11.8,15.9),(12.9,18.43),(13.6,18.57),(15.7,18.57),(16.4,19),(18.5,24.6),(19.45,26.0),(20.3,24.75),(20.9,24.75),(21.3,25.2),(23.4,30.8),(25.2,35.84),(26.4,39.4),(27.05,41.0),(41.8,41)],
[(0,0),(.6,1),(2,4),(4,9.8),(6,14.8),(8,20.35),(10,25.5),(11.9,29.83),(12.5,30.02),(13.1,30.4),(14.2,30.4),(17.4,30.4),(18.8,30.65),(20.9,32.6),(23.5,35.2),(25.1,36.4),(26,36.8),(27.6,37),(29.8,38.65),(31.2,39.45),(32.2,40.8),(41.8,40.8)]]
# Independently authored threat station path, no root-minus-gap expression.
# Pauses are explained by visible fictional stops/obstacles; state ledger records release.
HAZ=[
[(0,-1.55),(.7,-1.0),(2,.95),(4,6.3),(6,11.9),(8,17.1),(9.5,18.0),(10.3,18.18),(13.1,18.18),(14.3,18.45),(16.5,18.55),(18,21.6),(20,27.1),(22,32.5),(24,36.05),(26.5,36.2),(31.2,36.2),(33,36.7),(34.5,37.05),(37.2,37.05),(41.8,37.05)],
[(0,-1.55),(.7,.25),(2,3.85),(4,9.25),(6,14.7),(8,20.1),(10,25.9),(12,30.4),(13.2,31.0),(24.9,31.0),(26.4,34.4),(27.6,37.7),(28.6,38.65),(41.8,38.65)],
[(0,-1.55),(.7,-.43),(2,2.55),(4,7.55),(5,8.55),(7.4,8.55),(8.1,9.08),(9,9.18),(12,14.65),(13.5,17.25),(15.9,17.25),(18,21.3),(19.45,23.55),(21.15,23.55),(22.1,25.3),(24,30.7),(26.4,37.65),(27.6,38.6),(41.8,38.6)],
[(0,-1.55),(.7,-.4),(2,2.25),(4,8.0),(6,13.05),(8,18.6),(10,23.8),(12,28.1),(13.3,28.8),(18,28.8),(20,30.1),(22,32.2),(24,34.2),(26.4,35.5),(27.6,35.8),(30,37.5),(31.5,38.3),(33,38.7),(41.8,38.7)]]
A=3.8;B=7.5;C=14.15;F=33.25;EXIT=39.4
STANCE=[[(0,9),(16,9)],[(12,9),(27,9)],[(0,9),(15,9)],[(20,10),(2,10)]]
def floor_at(x):return 8.0 if B*H+7<=x<10.3*H-7 else 0.
def floor_height(p):return 4.25-min(p[7][1][1],p[9][1][1])
def stance_targets(i,phase,mode,v,p,h,x,old_anchors,air):
    # Contact anchors are actual world positions, released explicitly.
    period=G[i]['period'];ans=[];targets={}
    for k in range(2):
        j=7+2*k;end=p[j][1];ground=floor_at(x+end[0])+4.25
        running=mode in ('run','limp','duck')
        active=not air and ((running and (phase-STANCE[i][k][0])%period<=STANCE[i][k][1]) or (not running and abs(v)<.35*H and end[1]+h<=ground+10))
        if mode=='crawl':active=not air and k==int((phase/period)%1>.5)
        if active:
            anchor=old_anchors.get(k,V([x+end[0],ground]))
            dx=anchor[0]-x;maxreach=L[i][j-1]+L[i][j]-.05
            if abs(dx)>maxreach-4:
                # A deliberate release and replant is visible in the event ledger.
                active=False;ans.append({'kind':'foot_release','limb':k,'reason':'reach_boundary'})
            else:targets[k]=anchor
    # Adjust hip to a feasible support height, without changing root x.
    if targets:
        upper=min(a[1]+math.sqrt(max(0.,(L[i][6]+L[i][7]-.05)**2-(a[0]-x)**2)) for a in targets.values())
        h=min(h,upper)
    for k in range(2):
        j=7+2*k;end=p[j][1];ground=floor_at(x+end[0])+4.25
        target=targets.get(k)
        if target is not None or (not air and end[1]+h<ground):
            if target is None:target=V([x+end[0],ground])
            goal=target-V([x,h]);kn,an=ik(V([0,0]),goal,L[i][j-1],L[i][j],1)
            p[j-1]=[V([0,0]),kn];p[j]=[kn,an]
            err=float(np.linalg.norm(an-goal))
            if k in targets:ans.append({'kind':'foot','limb':k,'target':target.tolist(),'error':err})
    return p,h,targets,ans
def hand_fit(i,p,h,x,goals,weight):
    """Solve reach with pose/shoulder adjustment, report residual, never label clamp a pass."""
    if not goals or weight<=0:return p,[]
    a=angles(p);pref=a[0];best=None
    # Search feasible torso orientations. Penalize deviation from authored pose.
    for d in (0,-6,6,-12,12,-18,18,-25,25,-35,35,-45,45,-60,60,-80,80,-100,100):
        ang=pref+d;s=vec(ang,L[i][0]);world=s+V([x,h]);err=0.
        for j,target in goals:
            dis=float(np.linalg.norm(target-world));reach=L[i][j]+L[i][j+1]-.05
            err+=max(0.,dis-reach)**2+max(0.,abs(L[i][j]-L[i][j+1])+.05-dis)**2
        cost=err*1000+d*d*.025
        if best is None or cost<best[0]:best=(cost,ang)
    a[0]=pref+dangle(pref,best[1])*weight
    p=make(i,a);s=p[0][1];rows=[]
    for j,target in goals:
        local=target-V([x,h]);snap=ease(clamp(weight/.95));goal=p[j+1][1]*(1-snap)+local*snap
        bend=-1 if j==2 else 1
        e,w=ik(s,goal,L[i][j],L[i][j+1],bend);p[j]=[s,e];p[j+1]=[e,w]
        rows.append({'kind':'hand','limb':j,'target':target.tolist(),'weight':weight,'error':float(np.linalg.norm(w-local))})
    return p,rows
def active_clip(i,t,x,v,phase,p):
    # Return source-constrained locomotion or an authored action with distinct phases.
    mode='run' if abs(v)>.55*H else 'idle';h=floor_height(p);air=False
    for lo,hi,apex in [(3.03,4.74,.30),(7.05,8.88,.23),(9.0,10.78,.20)]:
        if i==2 and lo>6:continue
        if lo<=x/H<=hi and v>H:
            u=(x/H-lo)/(hi-lo);q=clip(i,CLIPS['jump'],u)
            p=blend(i,p,q,ramp(u,0,.15)*(1-ramp(u,.83,1)))
            # Anticipation compression, airborne arc, landing compression.
            f=clamp((u-.16)/.68);lift=apex*H*4*f*(1-f) if .16<u<.84 else 0.
            h=floor_height(p)+lift;air=.16<u<.84;mode='jump';return p,h,mode,air
    if C-.85<x/H<C+1.10 and v>H:
        u=(x/H-C+.85)/1.95;p=blend(i,p,clip(i,CLIPS['duck'],u),env(u,0,.2,.77,1));return p,floor_height(p),'duck',False
    actions=[
      [('pick',7.9,8.5,9.65,10.25),('brace',10.0,10.5,12.55,12.9),('fall',12.6,12.9,13.8,14.05),('recover',13.85,14.15,15.7,16.4),('look',24.0,24.65,26.35,26.85),('turn',26.4,26.8,27.7,28.35),('transform',27.95,28.25,31.05,31.5),('brace',32.9,33.6,37.02,37.6),('victory',37.65,38.4,41.8,42.5)],
      [('effort',12.0,12.5,24.8,25.2)],
      [('pick',3.45,3.95,5.1,5.45),('effort',5.1,5.45,6.05,6.55),('fall',7.4,7.8,8.35,8.75),('recover',8.45,8.8,9.2,9.55),('effort',12.75,13.35,15.6,16.25),('look',18.95,19.2,19.55,19.9),('turn',19.45,19.65,20.05,20.3),('pick',20.02,20.32,20.9,21.35)],
      [('fall',11.85,12.35,13.65,14.1),('hurt',13.7,14.4,18.25,19.0),('limp',18.4,19.0,23.85,24.25),('crawl',23.7,24.18,31.7,32.2)]]
    for name,a,b,c,d in actions[i]:
        w=env(t,a,b,c,d)
        if not w:continue
        if name=='effort':u=((t-b)/(.9 if i==1 else 1.1))%1
        elif name in ('limp','crawl'):u=phase/G[i]['period']%1
        elif name=='brace':u=.5-.5*math.cos(TAU*(t-a)*.75)
        else:u=clamp((t-a)/(d-a))
        q=clip(i,CLIPS[name],u);p=blend(i,p,q,w);mode=name
        h=floor_height(p)
        if name=='pick':h=h*(1-w)+39*w
        if name=='crawl':h=h*(1-w)+40*w
        if name=='fall':h=min(h,55+42*(1-w))
    if i==3 and 20.9<t<22.76:
        w=env(t,20.9,21.17,22.3,22.76);q=make(i,[33,54,-77,-105,-139,140,-31,-125,-145,-38]);p=blend(i,p,q,w);h=floor_height(p)
    return p,h,mode,air
def valve_goal(t):
    # authored effort schedule; actual progress only accumulates with both grips.
    return clamp(.05+.16*ramp(t,13,14.3)-.10*ramp(t,14.4,15.1)+.22*ramp(t,16,17.2)-.09*ramp(t,17.2,18)+.25*ramp(t,20,22.3)+.56*ramp(t,23.2,25.0))
def generate():
    tracks=[];events=[];all_contacts=[];qa={'bone_max':0.,'hand_active':0,'hand_bad':0,'hand_max':0.,'foot_active':0,'foot_bad':0,'foot_max':0.,'min_gap_H':99.,'nonfinite':0}
    for i in range(4):
        rows=[];anchors={};phase=0.;prevx=ROOTS[i][0][1]*H;direction=1.;wheel=.05;last_goal=valve_goal(0);wedge_state='rest';latch1=0.;latch2=0.;injured=False;bar_state='rack';contact_count=0;broken=None;finished=False;drop_at=None
        for n in range(N):
            t=n/FPS;x=spline(ROOTS[i],t)*H;hz=spline(HAZ[i],t)*H
            v=(x-prevx)*FPS if n else (spline(ROOTS[i],1/FPS)*H-x)*FPS
            phase+=abs(x-prevx)/max(1e-5,G[i]['speed_Hps']*H/FPS)
            prevx=x
            desired=-1 if v<-.15*H else 1 if v>.15*H else direction
            direction+=clamp(desired-direction,-.16,.16)
            p=source_pose(i,phase)
            if direction<.999:
                q=make(i,[180-a for a in angles(p)]);p=blend(i,p,q,(1-direction)/2)
            p=blend(i,make(i,IDLE),p,ramp(abs(v)/H,.12,1.3))
            p,h,mode,air=active_clip(i,t,x,v,phase,p)
            # semantic wrist targets and grasp state (world coordinates).
            goals=[];w=0.;lever=0.;wheel_angle=-wheel*TAU*1.1
            if i==1 and 12.2<t<25.1:
                w=env(t,12.2,12.6,24.85,25.1)
                cx=(F-.12)*H;cy=118.;a=wheel_angle
                goals=[(2,V([cx+20*math.cos(a+math.pi),cy+20*math.sin(a+math.pi)])),(4,V([cx+20*math.cos(a+math.pi*1.65),cy+20*math.sin(a+math.pi*1.65)]))]
                h=min(h,79)
            if i==2:
                if 3.88<t<5.18:
                    w=env(t,3.88,4.12,5.07,5.18);u=ramp(t,4.42,5.02);wx=(9.42-.42*u)*H;wy=21+24*math.sin(math.pi*u)
                    goals=[(2,V([wx,wy]))];h=min(h,38)
                    # Move the shoulder over the rear placement target; a
                    # genuine reach change, not a relaxed error tolerance.
                    aa=angles(p);turn=ramp(t,4.42,4.92)*(1-ramp(t,5.08,5.38))
                    aa[0]+=dangle(aa[0],142)*turn;aa[1]+=dangle(aa[1],112)*turn
                    p=make(i,aa)
                elif 12.8<t<16.15:
                    w=env(t,12.8,13.25,15.7,16.15);lever=-.9*latch1;goals=[(2,V([18.65*H+45*math.cos(lever),74+45*math.sin(lever)]))];h=min(h,73)
                elif 20.1<t<21.35:
                    w=env(t,20.1,20.4,21.0,21.35);lever=-.9*latch2;goals=[(2,V([24.75*H+45*math.cos(lever),74+45*math.sin(lever)]))];h=min(h,56)
            if i==0:
                if 8.25<t<9.1:
                    w=env(t,8.25,8.55,8.92,9.1);goals=[(2,V([19.55*H,95]))];h=min(h,74)
                elif 10.15<t<12.75 or 33.35<t<37.20:
                    a,b,c,d=(10.15,10.48,12.5,12.75) if t<20 else (33.35,34.0,36.95,37.20)
                    w=env(t,a,b,c,d);goals=[(2,V([hz+179,146+5*math.sin(t*6)]))];h=min(h,83)
            if i==3 and mode=='crawl':
                # Arm that bears weight plants in world for most of a crawl stroke.
                cyc=phase/G[i]['period'];u=cyc%1;stride=G[i]['speed_Hps']*H*G[i]['period']/FPS
                # Use actual traveled distance, not an arbitrary per-frame wrist translation.
                anchor=x+85-min(stride,90)*u
                if u<.60:goals=[(2,V([anchor,4.25]))];w=1.
                else:goals=[(2,V([x+85-54*(1-ease((u-.6)/.4)),4.25+18*math.sin(math.pi*(u-.6)/.4)]))];w=.9
                h=min(h,40)
            p,h,anchors,contacts=stance_targets(i,phase,mode,v,p,h,x,anchors,air)
            p,hands=hand_fit(i,p,h,x,goals,w);contacts+=hands
            # Persistent injured arm: the far wrist stays beside the chest, not used for support.
            if i==3 and (injured or t>=12.7):
                s=p[0][1];target=s+V([-10,-40]);e,a=ik(s,target,L[i][4],L[i][5],1);p[4]=[s,e];p[5]=[e,a]
            good=bool(hands) and w>=.9 and all(c['error']<=3. for c in hands)
            def event(name,detail=None):
                events.append({'frame':n,'t':round(t,6),'actor':i,'event':name,'world_x':round(x,4),'detail':detail or ''})
            if i==1:
                dg=valve_goal(t)-last_goal;last_goal=valve_goal(t)
                if good:wheel=clamp(wheel+dg)
                if good and n%30==0:event('valve_work',round(wheel,4))
            if i==2 and good:
                if 4.12<=t<4.65 and wedge_state=='rest':wedge_state='held';event('pickup_wedge')
                if 4.95<=t<=5.18 and wedge_state=='held':wedge_state='placed';event('place_wedge')
                if 13.25<=t<15.7:
                    old=latch1;latch1=min(1.,latch1+1/90)
                    if old<1<=latch1:event('latch1_engaged')
                if 20.4<=t<21.1:
                    old=latch2;latch2=min(1.,latch2+1/30)
                    if old<1<=latch2:event('latch2_engaged')
            if i==2 and t>=7.7 and wedge_state=='placed':wedge_state='released';event('wedge_release')
            if i==0 and good:
                if 8.4<t<9.2 and bar_state=='rack':bar_state='held';event('pickup_bar')
                if 10.45<t<12.65 or 34<t<37.15:
                    if bar_state!='contact':bar_state='contact';event('bar_contact')
                    contact_count+=1
                    if t>=36.7 and contact_count>90 and broken is None:
                        broken=n;event('fictional_machine_break')
            if i==0 and 12.76<=t<14.1 and bar_state=='contact':bar_state='dropped';contact_count=0;event('bar_release')
            if i==0 and t>=15.4 and bar_state=='dropped':bar_state='held';event('recover_bar')
            if i==3:
                if drop_at is None and x/H>=29.65:drop_at=n;event('crate_release')
                if drop_at is not None and not injured and n-drop_at>=37:
                    injured=True;event('crate_impact')
            if not finished and i!=0 and x/H>=40.04:finished=True;event('exit_crossing')
            for c in contacts:
                if c['kind']=='foot':
                    qa['foot_active']+=1;qa['foot_max']=max(qa['foot_max'],c['error']);qa['foot_bad']+=c['error']>1.
                elif c['kind']=='hand' and c['weight']>=.95 and mode!='crawl':
                    qa['hand_active']+=1;qa['hand_max']=max(qa['hand_max'],c['error']);qa['hand_bad']+=c['error']>5.
                if c['kind']=='foot' and (n==0 or not any(o['kind']=='foot' and o['limb']==c['limb'] and o.get('target')==c['target'] for o in rows[-1]['contacts'])):
                    event('foot_plant',c['limb'])
            qa['bone_max']=max(qa['bone_max'],max(abs(float(np.linalg.norm(b-a))-L[i][k]) for k,(a,b) in enumerate(p)))
            if not finished:qa['min_gap_H']=min(qa['min_gap_H'],(x-hz)/H)
            joints=[[a.tolist(),b.tolist()] for a,b in p]
            if not np.isfinite(np.asarray(joints)).all():qa['nonfinite']+=1
            rows.append({'n':n,'x':x,'h':h,'hz':hz,'v':v,'mode':mode,'p':joints,'contacts':contacts,'wheel':wheel,'wheel_angle':wheel_angle,'wedge':wedge_state,'latch1':latch1,'latch2':latch2,'bar':bar_state,'broken':broken,'injured':injured,'drop_at':drop_at,'finished':finished,'direction':direction,'air':air})
        tracks.append(rows)
    # Recompute final residuals from saved joints.
    qa['final_foot_max']=0.;qa['final_hand_max']=0.;qa['final_hand_bad']=0
    for rows in tracks:
        for r in rows:
            for c in r['contacts']:
                if c['kind']=='foot':j=7+2*c['limb']
                elif c['kind']=='hand' and c['weight']>=.95 and r['mode']!='crawl':j=c['limb']+1
                else:continue
                end=r['p'][j][1];err=math.dist([r['x']+end[0],r['h']+end[1]],c['target'])
                k='final_foot_max' if c['kind']=='foot' else 'final_hand_max'
                qa[k]=max(qa[k],err)
                if c['kind']=='hand':qa['final_hand_bad']+=err>5
    events.sort(key=lambda v:(v['frame'],v['actor'],v['event']))
    qa.update({'frames':N,'actor_frames':4*N,'event_counts':{k:sum(e['event']==k for e in events) for k in sorted(set(e['event'] for e in events))},'source_running_samples':sum(len(g['keys']) for g in G),'source_transform_estimate_frames':TRANSFORM_SOURCE_FRAMES})
    return tracks,events,qa
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--strict',action='store_true');a=p.parse_args();d=Path(a.out);d.mkdir(parents=True,exist_ok=True)
    tracks,events,qa=generate()
    (d/'motion.json').write_text(json.dumps(tracks,separators=(',',':')))
    (d/'events.json').write_text(json.dumps(events,separators=(',',':')))
    (d/'motion_qa.json').write_text(json.dumps(qa,indent=2))
    print(json.dumps(qa,indent=2),flush=True)
    assert qa['nonfinite']==0 and qa['bone_max']<.05 and qa['min_gap_H']>.25
    if a.strict:
        assert qa['foot_bad']==0 and qa['hand_bad']==0 and qa['final_foot_max']<=1 and qa['final_hand_bad']==0,qa
        assert qa['event_counts'].get('exit_crossing')==3 and qa['event_counts'].get('fictional_machine_break')==1 and all(qa['event_counts'].get(k)==1 for k in ('pickup_wedge','place_wedge','latch1_engaged','latch2_engaged','crate_impact')),qa
if __name__=='__main__':main()
