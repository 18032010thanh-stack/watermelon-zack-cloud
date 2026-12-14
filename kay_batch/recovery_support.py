"""T04b: reuse accepted technical fall, replace recovery with explicit hand/feet supports."""
import bpy,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_recovery','kay_structured','kay_foundation'):sys.path.insert(0,str(ROOT/d))
import fall_recovery as old
from structured_rig import V,ray,rad,smooth
original_trajectory=old.trajectory
original_audit=old.audit
def mix(a,b,t):return a*(1-t)+b*t
def solve(a,b,l1,l2,sign):
    d=(b-a).length
    assert abs(l1-l2)+.001<d<l1+l2-.001,(a,b,d)
    u=(b-a)/d;k=(l1*l1-l2*l2+d*d)/(2*d)
    return a+u*k+V(-u.y,u.x)*sign*math.sqrt(l1*l1-k*k)
def trajectory():
    poses,rows,impact=original_trajectory()
    p0=poses[130];h0=p0['hip'];s0=p0['shoulder']
    a0=p0['near_leg'][2];b0=p0['far_leg'][2];w0=p0['near_arm'][2];w1=p0['far_arm'][2]
    keys=[(130,h0.x,h0.y,145),(145,233,36,151),(160,263,46,151),(168,276,51,143),(182,284,72,106),(200,284,94,80),(216,284,97,84),(239,284,97,84)]
    def val(n,j):
        i=next((i for i in range(len(keys)-1) if n<=keys[i+1][0]),len(keys)-2)
        a,b=keys[i],keys[i+1];return a[j]+(b[j]-a[j])*smooth((n-a[0])/(b[0]-a[0]))
    for n in range(131,old.N):
        h=V(val(n,1),val(n,2));angle=rad(val(n,3));s=h+ray(angle,79)
        p={'hip':h,'shoulder':s,'head':s+ray(angle,26)}
        a=mix(a0,V(265,6.55),smooth((n-130)/20))
        wa=mix(mix(w0,V(176,6.55),smooth((n-130)/14)),s+V(-8,-72),smooth((n-154)/17))
        wb=s+mix(w1-s0,V(15,-73),smooth((n-130)/48))
        for side,ank,wrist,sign in [('near',a,wa,-1),('far',b0,wb,1)]:
            knee=solve(h,ank,48.,48.,1)
            elbow=solve(s,wrist,44.,43.,sign)
            p[side+'_leg']=(h,knee,ank,ank+V(8,0));p[side+'_arm']=(s,elbow,wrist)
        poses[n]=p
        contacts=['far_ankle']
        if n>=150:contacts.append('near_ankle')
        if 144<=n<=154:contacts.append('near_wrist')
        rows[n]={'frame':n,'root':[h.x,h.y],'state':'braced_recovery' if n<172 else 'rise_over_feet','support':'far_ankle','locked':True,'contacts':contacts,'ground_lift':old.ground(p)[0]}
    return poses,rows,impact
def audit(s,poses,rows):
    m=original_audit(s,poses,rows);previous={};slip=0.;margin=0.;count=0
    from structured_rig import xy
    for n in range(131,old.N):
        s.frame_set(n+1);bpy.context.view_layer.update()
        contacts=rows[n]['contacts']
        for k in contacts:
            q=xy('CTL_MOTIVATION_'+k)
            if k in previous and previous[k][0]==n-1:slip=max(slip,(q-previous[k][1]).length)
            previous[k]=(n,q);margin=max(margin,abs(q.y-old.ORIGIN.y-old.S*6.55));count+=1
    assert slip<.005 and margin<.005,(slip,margin)
    m.update(explicit_support_drift_px=slip,explicit_support_floor_error_px=margin,support_samples=count)
    return m
old.trajectory=trajectory;old.audit=audit
if __name__=='__main__':old.main()
