"""R08 targeted native hero art; retain verified planar renderer and rig.
D04 proof identified a thin/detached white column during ascent. The hero
column addition is isolated to the last launch, pending actual visual proof.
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

def hero_column(pic,f,state_at,start,ground=842):
    """Art-directed launch column following the exact authored nozzle path.
    A continuous, soft-edged ivory ribbon beneath irregular shaded curls.
    Not a physical exhaust simulation. Only the hero ascent uses this art.
    """
    if f<start:return
    state=state_at(f)
    q=clamp(state["thrust"],0.,1.2)/1.2
    if q<.002:return
    x,y=state["nozzle"]
    # Sample backwards along the authored trajectory, preserving world-space
    # registration. Keep a short ground bridge while the apron remains visible.
    points=[(x,y,float(f))]
    for k in range(f-1,max(start-1,f-270),-1):
        st=state_at(k);xx,yy=st["nozzle"]
        if dist((xx,yy),points[-1][:2])>=8.0:
            points.append((xx,yy,float(k)))
    initial=state_at(start)["nozzle"]
    if f-start<=270 and dist(points[-1][:2],initial)>1.:
        points.append((*initial,float(start)))
    if f-start<=270 and points[-1][1]<ground-2:
        points.append((initial[0],ground-2,float(start)))
    # Resample the polyline at bounded spatial steps. Old source positions
    # remain fixed; interpolated age/phase vary continuously between frames.
    samples=[(*points[0],0.)]; length=0.
    for a,b in zip(points,points[1:]):
        d=dist(a[:2],b[:2])
        if d<.01:continue
        n=max(1,math.ceil(d/17.))
        for i in range(1,n+1):
            t=i/n
            samples.append((lerp(a[0],b[0],t),lerp(a[1],b[1],t),
                            lerp(a[2],b[2],t),length+d*t))
        length+=d
    if length<2.:return
    def shape(p):
        xx,yy,k,s=p
        age=max(0.,(f-k)/30.)
        open_=smooth(s/260.)
        width=(11.+29.*open_+min(17.,.008*s)) * state["scale"]
        phase=k*.115
        width*=1.+(.08+.12*open_)*sin(phase)+.07*sin(k*.31)
        drift=open_*(3.2*sin(phase+age*.32)+3.*sin(k*.24))
        # Cold shaded silhouette at edges, broad opaque ivory interior.
        color=mix((247,245,232),(205,218,232),smooth((s-100.)/370.))
        density=q*(.96-.18*smooth((s-420.)/1700.))
        if f-start>270:density*=1.-smooth((s-length*.83)/max(1.,length*.17))
        return xx+drift,yy,width,color,density,age
    b=pic.batch("R08 hero / connected ivory vapor spine",59.65)
    cloud=fx.puffs(pic,"R08 hero / shaded expanding column curls",60.15)
    l,t,r,bot=pic.view.bounds
    profiles=[(-1.24,0.,.42),(-.89,.46,.59),(-.54,.86,.83),
              (-.12,.97,1.),(.27,.94,.96),(.66,.77,.76),
              (.98,.34,.48),(1.24,0.,.42)]
    shape_data=[shape(p) for p in samples]
    def cross(a,n,u):return (a[0]+n[0]*a[2]*u,min(ground-1,a[1]+n[1]*a[2]*u))
    def shade(a,v):return rgba(tuple(c*v[2] for c in a[3]),a[4]*v[1])
    # Use a shared normal at every vertex to avoid visible wedges at turns.
    normals=[]
    for i,a in enumerate(shape_data):
        prev=shape_data[max(0,i-1)];nxt=shape_data[min(len(shape_data)-1,i+1)]
        dx,dy=nxt[0]-prev[0],nxt[1]-prev[1];d=max(.001,math.hypot(dx,dy))
        normals.append((-dy/d,dx/d))
    last_card=-100.
    for i,(a,z) in enumerate(zip(shape_data,shape_data[1:])):
        if max(a[0],z[0])+150<l or min(a[0],z[0])-150>r or max(a[1],z[1])+150<t or min(a[1],z[1])-150>bot:continue
        for u,v in zip(profiles,profiles[1:]):
            b.poly([cross(a,normals[i],u[0]),cross(z,normals[i+1],u[0]),
                    cross(z,normals[i+1],v[0]),cross(a,normals[i],v[0])],
                   [shade(a,u),shade(z,u),shade(z,v),shade(a,v)])
        xx,yy,k,s=samples[i];w=a[2]
        if s<18. or s-last_card<max(13.,w*.71):continue
        last_card=s
        phase=k*.31
        offset=w*.30*sin(phase)
        nx,ny=normals[i]
        cloud.add(a[0]+offset*nx,min(ground-2,a[1]+offset*ny),
                  w*(1.04+.16*sin(phase)),w*(1.23+.19*cos(phase)),
                  a[3],a[4]*.64,k*.077+a[5]*.19,0.)
    # A restrained warm accent attached to the nozzle, not a round orange
    # bloom competing with the white column. The existing ivory core supplies
    # the bright moving jet in front of this spine.
    s=state["scale"]
    cx,cy=transform((0,15),x,y,s,state["angle"])
    fx.soft_glow(pic,"R08 hero / local ivory nozzle light",64.,
                 cx,min(ground-2,cy),24*s,43*s,(255,231,170),.17*q)
