"""R08 bounded loss-scene art correction from actual F270–313.
Decorative native planar illustration, not a physical blast model.
"""
from planar import *
import native_fx as fx
from r08_art import explosion as original_explosion
def loss_art(pic,f,T,impact,ground=842):
    start=len(pic.groups)
    original_explosion(pic,f,T,impact,ground)
    # Actual R08 F294/297: circular yellow floor glow competes with
    # the white flash and the actor. Retain light but keep it local.
    x,y=impact
    age=max(0.,(f-T)/30.)
    rise=smooth(age/.35)
    for g in pic.groups[start:]:
        if isinstance(g,Batch):
            if g.name=="Blast / stretched wet apron reflection":
                g.c=[(c[0],c[1],c[2],c[3]*.19) for c in g.c]
            elif g.name=="Blast / amber atmospheric bloom":
                g.c=[(c[0],c[1],c[2],c[3]*.46) for c in g.c]
            elif g.name in ("Blast / sustained white-hot center","R08 blast / brief sharp ivory artwork"):
                # Increase the readable local silhouette, not the floor glow.
                g.v=[(x+(vx-x)*1.18,-(y+(-vy-y)*1.30-9*rise),vz)
                     for vx,vy,vz in g.v]
        elif isinstance(g,fx.Puffs) and g.name=="Blast / bright irregular expanding lobes":
            g.cards=[(x+(cx-x)*1.20,y+(cy-y)*1.35-24*rise,
                      rx*1.24,ry*1.52,col,a,seed,ang)
                     for cx,cy,rx,ry,col,a,seed,ang in g.cards]
        elif isinstance(g,fx.Puffs) and g.name=="Blast / hot smoke cooling into layered ash":
            # More neutral deep ash in the tail; retain separate warm
            # highlights rather than a homogeneous orange fog.
            q=smooth((f-T-7)/19)
            g.cards=[(cx,min(ground-4,y+(cy-y)*1.19-20*rise),rx*1.07,ry*1.18,
                      mix(col,(104,107,120),.34*q),a,seed,ang)
                     for cx,cy,rx,ry,col,a,seed,ang in g.cards]
def panel_art(pic,f,T,state,impact,ground=842):
    n=f-T
    if not 0<=n<70:return
    b=pic.batch("Blast / R08 recognizable painted broken shell pieces",67.7)
    # A visual shape-change cut is hidden by the first white flash.
    # The audience reads a few larger irregular panels, not a row of
    # identical white squares along the previous airframe.
    shapes=[ [(-12,-23),(12,-18),(14,5),(1,22),(-12,11)],
             [(-21,-8),(12,-12),(20,3),(9,10),(-17,9)],
             [(-8,-16),(10,-12),(13,2),(2,15),(-10,5)],
             [(-11,-9),(9,-10),(13,6),(-7,12)] ]
    x,y=impact
    rng=random.Random(613)
    for j in range(10):
        # Fixed illustration key positions and phase offsets. Origin
        # stays in the white core; selected silhouettes separate in
        # screen depth as the flash clears. Not a physical simulation.
        sx=rng.uniform(-20,20);sy=rng.uniform(-28,14)
        dx=rng.uniform(-114,114);dy=rng.uniform(-108,12)
        settle_x=x+dx*.95+rng.uniform(-13,13)
        settle_y=ground-7-j%4
        q=ease((n-1)/16);hold=smooth((n-10)/21)
        pos=xy((x+sx+dx*q,y+sy+dy*q),(settle_x,settle_y),hold)
        angle=rng.uniform(-.9,.9)+(-1 if j%2 else 1)*q*1.5
        s=state["scale"]*(.78+.22*rng.random())
        shape=shapes[j%len(shapes)]
        pts=[transform(p,*pos,s,angle) for p in shape]
        alpha=smooth(n/3)*(1-smooth((n-39)/31))
        col=(174,180,190) if j%3 else (95,110,130)
        b.poly(pts,rgba(col,alpha))
        for a,z in zip(pts,pts[1:]+pts[:1]):
            b.line(a,z,1.45*s,(28,34,45),alpha,False)
        b.line(pts[0],pts[1],1.2*s,(247,224,193),alpha*.82,False)
        if j%3==0:b.line(pts[-2],pts[-1],2.7*s,(163,64,48),alpha,False)
    pic.reflect(b,ground,.20)
