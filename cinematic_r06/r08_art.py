"""R08 selective art pass: improve actual silhouettes, painted depth and
continuous vapor, without changing the validated native renderer."""
from planar import *
from r08_actor import soft_reflect
import full_story as base
import native_fx as fx

class ArtPicture(Picture):
    def reflect(self,b,ground=842,gain=.46):
        # A wet apron, not a mirror of the whole skyline or flight path.
        if "Exhaust /" in b.name or "Engine /" in b.name:return
        if not b.v:return
        soft_reflect(self,b,ground,min(.38,gain*.58),.56 if "Elon" in b.name else .62)
def stage(pic,f,hero=False,boost=0.):
    base.stage(pic,f,hero,boost*.60)
    # Reduce distracting practical light halos and horizon linework.
    # Keep their solid geometry and preserve the scene's functional detail.
    for g in pic.groups:
        if not isinstance(g,Batch):continue
        if any(k in g.name for k in ("light cones","practical light pools","foreground frame","paving")):
            g.c=[(c[0],c[1],c[2],c[3]*.63) for c in g.c]
    l,t,r,b=pic.view.bounds
    if b>842:
        # Long, low wet surface highlights; diffuse and broken, not duplicate
        # of the sky. Thin silhouette stays readable against the apron.
        pool=pic.batch("R08 / wet apron irregular diffuse bands",52)
        for i in range(9):
            y=849+i*13
            pool.radial(390+28*sin(i*1.9),y,154+18*sin(i),3.8,(105,121,145),.065*(1-i/11),3,30)
def finish(pic):
    keep=[]
    for g in pic.groups:
        if g.name.startswith("Reflection /") and isinstance(g,fx.Puffs):
            if "Exhaust / aged" in g.name or "connected" in g.name:continue
            # Shorten and soften reflected procedural cards, leave light pools.
            g.cards=[(x,842+(y-842)*.58,rx*1.12,ry*.48,c,a*.55,seed,ang) for x,y,rx,ry,c,a,seed,ang in g.cards]
        keep.append(g)
    pic.groups=keep
    return pic
def trail(pic,f,state_at,start,hero=False,loss_frame=None,ground=842):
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
        x+=-sin(a)*7+age*2.1+sin(k*.23+age*.51)*min(age*2.8,12)
        y=min(ground-6,y+cos(a)*7+age*1.7)
        width=((19 if hero else 6.5)+(12 if hero else 5.2)*sqrt(age))*(.97+.20*sin(k*.12+age*.37)+.12*sin(k*.47))
        fade=math.exp(-age/(5.3 if hero else 2.6))
        if loss_frame is not None and f>=loss_frame:fade*=1-.93*smooth((f-loss_frame)/31)
        opacity=(.79 if hero else .64)*fade*min(1.,st["thrust"]+.12)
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
            ribbon.poly([pos(aa,u),pos(bb,u),pos(bb,v),pos(aa,v)],[rgba(col,aa[3]*al),rgba(col,bb[3]*al),rgba(col,bb[3]*ar),rgba(col,aa[3]*ar)])
        # Adaptive sampling between frames; variable phase and overlap.
        count=max(1,min(16,math.ceil(dd/max(4.,min(aa[2],bb[2])*.58))))
        for j in range(count+1):
            q=j/count;v=tuple(lerp(a,z,q) for a,z in zip(aa,bb))
            x,y,w,alpha,k,age,ang=v
            if last and dist(last,(x,y))<max(3.,w*.50):continue
            last=(x,y)
            jitter=.24*w*sin(k*.61+age*.88);x+=nx*jitter;y+=ny*jitter
            color=mix((237,239,235) if hero else (192,204,217),(133,146,163),clamp(age/5.5))
            cloud.add(x,y,w*(1.10+.16*sin(k*.47)),w*(1.35+.22*cos(k*.22)),color,alpha*.68,k*.093+age*.17,ang)
            if int(k)%4==0:
                cloud.add(x+nx*w*.47,y+ny*w*.47,w*.75,w*1.18,color,alpha*.26,7+k*.15+age*.23,ang)
        travel+=dd
def exhaust(pic,state,f,hero=False,ground=842):
    if state["thrust"]<=.001:return
    begin=len(pic.groups);fx.exhaust(pic,state,f,hero,ground)
    # Keep actual nozzle attachment and luminous contour, suppress
    # hard orange halo/dots that dominated the high-altitude R07.
    for g in pic.groups[begin:]:
        if isinstance(g,Batch) and "optical halo" in g.name:
            g.c=[(c[0],c[1],c[2],c[3]*.52) for c in g.c]
        elif isinstance(g,fx.Puffs) and "hot core accents" in g.name:
            g.cards=[(x,y,rx,ry,c,a*.42,seed,ang) for x,y,rx,ry,c,a,seed,ang in g.cards]
    if hero:
        x,y=state["nozzle"];s=state["scale"];a=state["angle"];q=state["thrust"]
        b=pic.batch("R08 / coherent ivory nozzle core",65.15)
        def p(u,v):
            xx,yy=transform((u,v),x,y,s,a)
            return xx,min(ground-1,yy) if state.get("near_ground") else yy
        length=72*min(1.2,q)
        for i in range(12):
            u=i/12;v=(i+1)/12
            w=lambda z:10.1*(1-z)**.74*(.94+.09*sin(z*15-f*.42))
            c=lambda z:rgba(mix((255,254,238),(255,211,113),z),.95*(1-z*z))
            b.poly([p(-w(u),length*u),p(w(u),length*u),p(w(v),length*v),p(-w(v),length*v)],[c(u),c(u),c(v),c(v)])
def explosion(pic,f,T,impact,ground=842):
    fx.explosion(pic,f,T,impact,ground)
    n=f-T
    if not 0<=n<=8:return
    # Short, asymmetric, high-contrast illustration, matching the
    # expressive impact language of EP01 rather than a uniform glow.
    x,y=impact
    alpha=1-smooth(n/9);scale=.84+.19*n
    flash=pic.batch("R08 blast / brief sharp ivory artwork",68.9)
    pts=[]
    for i in range(32):
        a=2*pi*i/32
        rr=(44+18*sin(i*2.61)+9*cos(i*1.19))*scale
        pts.append((x+rr*cos(a),y+rr*.68*sin(a)))
    for a,b in zip(pts,pts[1:]+pts[:1]):flash.poly([(x,y),a,b],[rgba((255,255,243),alpha),rgba((255,247,212),alpha*.94),rgba((255,235,180),alpha*.87)])
    for i in range(15):
        a=i*2.399+0.13;v=(66+17*sin(i*1.4))*scale
        flash.line((x+cos(a)*v*.58,y+sin(a)*v*.45),(x+cos(a)*v*1.23,y+sin(a)*v*.79),1.35+(i%3)*.65,(255,239,194),alpha*.88,False)
