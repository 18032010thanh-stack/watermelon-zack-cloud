"""Bounded smoke revision: rapid age-dependent dispersion for the failed
flights, preserving hero's continuous arc-length ribbon and fixed geometry."""
from planar import *
import native_fx as fx
def corrected_trail(pic,f,state_at,start,hero=False,loss_frame=None,ground=842):
    """Art-directed age-based vapor. Interpolate between world nozzle
    samples along arc length, so rapid ascent never leaves a string of beads.
    A continuous tapered ribbon under irregular shaded, overlapping curls.
    No mirror of a high-altitude column.
    """
    if f<start:return
    l,t,r,b=pic.view.bounds
    ribbon=pic.batch("R08 vapor / continuous soft gradient",57)
    cloud=fx.puffs(pic,"R08 vapor / overlapping shaded curls",58)
    samples=[]
    for k in range(max(start,f-270),f+1):
        st=state_at(k)
        if not st or st["thrust"]<.009:
            samples.append(None);continue
        age=(f-k)/30.;x,y=st["nozzle"];a=st["angle"]
        # Drift in world space; broad age-dependent curls.
        x+=-sin(a)*7+age*(2.1 if hero else 3.0)+sin(k*.23+age*.51)*min(age*(2.8 if hero else 4.9),18)
        y=min(ground-6,y+cos(a)*7+age*1.7)
        width=((19 if hero else 6.5)+(13 if hero else 10.3)*sqrt(age))*(.97+.25*sin(k*.12+age*.37)+.18*sin(k*.47))
        fade=math.exp(-age/(5.0 if hero else 1.13))
        if loss_frame is not None and f>=loss_frame:fade*=1-.985*smooth((f-loss_frame)/15)
        opacity=(.79 if hero else .54)*fade*min(1.,st["thrust"]+.12)
        samples.append((x,y,width,opacity,k,age,a))
    last=None;travel=0.
    for aa,bb in zip(samples,samples[1:]):
        if aa is None or bb is None:last=None;travel=0.;continue
        dx=bb[0]-aa[0];dy=bb[1]-aa[1];dd=math.hypot(dx,dy)
        if dd<.45:continue
        if max(aa[0],bb[0])+100<l or min(aa[0],bb[0])-100>r or max(aa[1],bb[1])+100<t or min(aa[1],bb[1])-100>b:
            travel+=dd;continue
        nx,ny=-dy/dd,dx/dd
        def pos(q,k):return (q[0]+nx*q[2]*k,min(ground-2,q[1]+ny*q[2]*k))
        # Nonuniform color and alpha across the width.
        col=(212,221,231) if hero else (163,175,192)
        for u,v,al,ar in [(-1.25,-.54,0,.39),(-.54,0,.39,.64),(0,.54,.64,.39),(.54,1.25,.39,0)]:
            strength=.72 if hero else .21
            ribbon.poly([pos(aa,u),pos(bb,u),pos(bb,v),pos(aa,v)],[rgba(col,aa[3]*al*strength),rgba(col,bb[3]*al*strength),rgba(col,bb[3]*ar*strength),rgba(col,aa[3]*ar*strength)])
        # Adaptive sampling between frames; variable phase and overlap.
        count=max(1,min(16,math.ceil(dd/max(4.,min(aa[2],bb[2])*.58))))
        for j in range(count+1):
            q=j/count;v=tuple(lerp(a,z,q) for a,z in zip(aa,bb))
            x,y,w,alpha,k,age,ang=v
            if last and dist(last,(x,y))<max(3.,w*.50):continue
            last=(x,y)
            jitter=(.27 if hero else .58)*w*sin(k*.61+age*.88);x+=nx*jitter;y+=ny*jitter
            color=mix((237,239,235) if hero else (192,204,217),(133,146,163),clamp(age/5.5))
            cloud.add(x,y,w*(1.10+.16*sin(k*.47)),w*(1.35+.22*cos(k*.22)),color,alpha*(.68 if hero else .59)*(.83+.17*cos(k*.39)),k*.093+age*.17,ang)
            if int(k)%4==0:
                cloud.add(x+nx*w*.47,y+ny*w*.47,w*.75,w*1.18,color,alpha*.26,7+k*.15+age*.23,ang)
        travel+=dd
