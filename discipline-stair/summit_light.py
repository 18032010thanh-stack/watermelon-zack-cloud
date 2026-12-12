"""Ending light for Silent Summit, rendered as analytic Blender emission masks.
The original 2.5D camera, geometry and actor commands remain unchanged.
Shafts are feathered shader masks, not physical volumetric simulations.
"""
import math
import random

def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)

def lerp(a,b,t):
    return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)

def light(c,mode,points,color,opacity,layer,**kw):
    if opacity>.0005:
        c.emit('soft_light',layer,opacity,points=points,color=color,mode=mode,**kw)

def draw_summit_light(stage,c,bl,fl,end_back,end_front):
    # Build continuously as the hero approaches. The pool is fixed to the
    # landing in world-step coordinates, not locked to the hero or the screen.
    gain=smooth((stage.progress-39.0)/5.5)*smooth((stage.frame-1018)/46.)
    if gain<.001:return
    p=lerp(bl,fl,.53)
    center=(p[0]+390.,p[1]-390./16.)
    cx,cy=c.point(center)
    zoom=c.zoom
    # Clip all ground light to the existing landing silhouette.
    floor=[c.point(p) for p in (bl,end_back,end_front,fl)]
    light(c,'pool',floor,'#ffe0af',.59*gain,-30.5,x=cx,y=cy,rx=420*zoom,ry=115*zoom)
    light(c,'pool',floor,'#fff3d9',.86*gain,-30.4,x=cx,y=cy,rx=295*zoom,ry=73*zoom)
    light(c,'pool',floor,'#fff9e9',.27*gain,-30.3,x=cx,y=cy,rx=168*zoom,ry=35*zoom)
    # The thin limestone coping catches the same warm light, fading outward.
    for t in range(44):
        s0=t*24.;s1=(t+1)*24.
        v=math.exp(-((.5*(s0+s1)-390.)/285.)**2)*gain
        c.line([(fl[0]+s0,fl[1]-s0/16.),(fl[0]+s1,fl[1]-s1/16.)],
               '#ffe6b6',2.7,layer=-30.2,opacity=.72*v)
    # Three softly feathered, slightly angled shafts from offscreen upper
    # right; all end near the same bright area, behind actors and props.
    # One broad atmospheric envelope, one dominant core, one delicate ray.
    for shift,top_shift,w0,w1,op,col,layer in [
        (0,180,250,345,.26,'#ffe0ac',-26.0),
        (-30,115,105,158,.45,'#fff5df',-25.9),
        (146,255,45,73,.19,'#ffe4b6',-25.8),
        (-155,40,37,52,.14,'#ffdbab',-25.7)]:
        x0=cx+top_shift*zoom;x1=cx+shift*zoom
        y0=-260.;y1=cy+11*zoom
        if y1<50:continue
        wa=w0*zoom;wb=w1*zoom
        bounds=[(x0-wa,y0),(x0+wa,y0),(x1+wb,y1),(x1-wb,y1)]
        light(c,'shaft',bounds,col,op*gain,layer,x0=x0,x1=x1,y0=y0,y1=y1,w0=wa,w1=wb)
    # Sparse, small dust motes visible in the shaft. Stable seed and smooth
    # trajectories; no frame-random flicker. Behind the actor silhouette.
    rng=random.Random(1877)
    for i in range(21):
        u=rng.uniform(.16,.88)
        y=cy*u-120+math.sin(stage.frame*.012+i)*12
        x=cx+(1-u)*170*zoom+rng.uniform(-125,125)*zoom
        r=rng.uniform(.85,2.0)*zoom
        op=rng.uniform(.12,.36)*gain
        pts=[(x+math.cos(j*math.tau/12)*r,y+math.sin(j*math.tau/12)*r) for j in range(12)]
        c.emit('poly',-24,op,points=pts,color='#fff1d4')
