"""R08 D02 candidate art correction; NOT imported by the running proof.
Based on actual native F960 and contiguous F931–975, compared with original
Done Is Better Than Perfect ~32.3s. Activate only after the bounded art
review of both current proofs, and validate actual native frames.
Uses existing planar batches and procedural puff shader; no new renderer.
"""
from planar import *
import native_fx as fx

def wet_floor_attenuation(pic,state=None,ground=842):
    """Suppress the disconnected airborne reflection and attenuate distant
    reflected vertices. Preserve the actual surface/actor contact line."""
    lift=max(0,ground-18-state["nozzle"][1]) if state else 0
    keep=[]
    for group in pic.groups:
        name=group.name
        if not name.startswith("Reflection /"):
            keep.append(group);continue
        if isinstance(group,Batch):
            shell=("painted semantic shell" in name)
            airborne=1-smooth((lift-12)/125) if shell and state else 1.
            if airborne<.005:continue
            # The existing soft_reflect has already compressed the vertices.
            # Fade with reflected depth; do not compress a second time.
            new=[]
            for (x,ny,z),c in zip(group.v,group.c):
                depth=max(0,-ny-ground)
                decay=math.exp(-depth/(86 if shell else 51))
                new.append((c[0],c[1],c[2],c[3]*airborne*decay*.48))
            group.c=new
        elif isinstance(group,fx.Puffs):
            group.cards=[(x,y,rx,ry,c,a*.60*math.exp(-max(0,y-ground)/85),seed,ang)
                         for x,y,rx,ry,c,a,seed,ang in group.cards]
        keep.append(group)
    pic.groups=keep

def hero_core(pic,state,f,ground=842):
    """Candidate longer, coherent ivory exhaust for the successful launch.
    Pure stylized animation: shape, color and glow; not engine simulation."""
    q=clamp(state["thrust"],0,1.2)
    if q<.002:return
    x,y=state["nozzle"];s=state["scale"];angle=state["angle"]
    if y>=ground-1:return
    length=(163+9*sin(f*.41)+4*sin(f*.97))*q
    batch=pic.batch("R08 correction / long ivory exhaust artwork",65.8)
    def pt(u,v):
        xx,yy=transform((u,v),x,y,s,angle)
        return (xx,min(ground-1,yy))
    # Translucent outside and a near-white body, tapering into the already
    # existing world-space smoke. Avoid a homogeneous orange halo.
    bands=[(-1.,0.,(255,179,81)),(-.74,.57,(255,220,133)),
           (-.40,.96,(255,249,218)),(0.,1.,(255,255,245)),
           (.40,.96,(255,249,218)),(.74,.57,(255,220,133)),
           (1.,0.,(255,179,81))]
    def cross(t,k):
        width=17.0*(1+.62*sin(pi*t))*(1-t)**.58
        width*=1+.11*sin(19*t-f*.31)+.05*sin(37*t+f*.27)
        shift=1.4*sin(t*15+f*.22)*t
        return pt(shift+k*width,length*t)
    def shade(t,c,a):
        return rgba(mix(c,(255,228,155),smooth((t-.55)/.45)*.48),
                    a*(1-t**3.8))
    for i in range(24):
        t=i/24;u=(i+1)/24
        for (k,a,c),(kk,aa,cc) in zip(bands,bands[1:]):
            batch.poly([cross(t,k),cross(t,kk),cross(u,kk),cross(u,k)],
                       [shade(t,c,a),shade(t,cc,aa),shade(u,cc,aa),shade(u,c,a)])

def hero_ground_billows(pic,f,start,x,ground=842):
    """Candidate replacement for native_fx.ground_cloud in HERO only.
    Large low masses, rising lobes and darker pockets, not one flat fog band.
    Keep the early attempts' existing smaller clouds unchanged."""
    age=(f-start)/30
    if age<=0:return
    develop=smooth(age/.57);spread=smooth(age/1.35)
    fade=clamp(1-max(0,age-4.8)/3.2)
    if fade<=.001:return
    rng=random.Random(811)
    rear=fx.puffs(pic,"R08 correction / rear elevated smoke lobes",58.8)
    bank=fx.puffs(pic,"R08 correction / irregular main billow bank",59.3)
    front=fx.puffs(pic,"R08 correction / foreground thin drifting wisps",74)
    width=382*spread
    for i in range(24):
        side=-1 if i%2 else 1;u=(i//2+.42+rng.uniform(-.17,.17))/12
        xx=x+side*(18+width*u)+sin(i*1.7+age*.52)*6*develop
        rr=(37+rng.uniform(0,42))*(.28+.80*develop)
        hot=max(0.,1-u)*max(.23,1-age/4.5)
        yy=ground-(24+rr*.56+22*sin(i*1.37))*develop
        tint=mix((162,172,188),(246,237,211),.65*hot)
        bank.add(xx,yy,rr*1.18,rr*.82,tint,
                 fade*develop*(.66+.13*rng.random()),i*.67+age*.15)
        if i%3!=1:
            # Elevated, staggered curls; let dark negative space outline
            # cloud masses instead of making them uniformly white.
            raised=yy-rr*(.82+.47*rng.random())*develop
            rear.add(xx+side*rr*.12,raised,rr*.83,rr*1.13,
                     mix(tint,(219,225,235),.30),
                     fade*develop*(.45+.16*rng.random()),9+i*.39+age*.20)
        if i%4==0:
            front.add(xx,ground-rr*.16,rr*1.26,rr*.36,(147,157,174),
                      fade*develop*.17,i*.23+age*.16)
    fx.soft_glow(pic,"R08 correction / broad wet floor ignition light",51,
                 x,ground+17,max(30,width*.71),64,(255,220,146),
                 .32*develop*fade*max(.18,1-age/4.))

def apply_hero_delta(pic,state,f,start=882,ground=842):
    """Staged integration hook. Existing proof revision must not import this.
    Call after building hero scene; replace only old hero ground cloud,
    preserve actor, rocket, camera, and existing trail.
    """
    names=("Ground cloud /","Reflection / Ground cloud /",
           "Exhaust / apron light","R08 / coherent ivory nozzle core")
    pic.groups=[g for g in pic.groups if not g.name.startswith(names)]
    hero_ground_billows(pic,f,start,392,ground)
    hero_core(pic,state,f,ground)
    wet_floor_attenuation(pic,state,ground)
