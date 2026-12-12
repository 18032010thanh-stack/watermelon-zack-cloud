"""STILL RISE visual-only preview. Baseline: Silent Summit Night R04.
V1: identical R04 environment; V2: original tread geometry with engineered modular finish.
No motion, contact, camera, city-layout, landing-light or prop changes.
"""
from stage import _point, _mix

def draw_brand(c):
    # Only the requested wordmark: fixed screen coordinate, no icon or extra text.
    # UI 24px at 540x960 -> 48px em at 1080x1920; renderer em conversion = 1.85.
    c.emit('text',95,.86,x=540.,y=1920.*.82,text='STILL RISE',
           size=48./1.85,color='#F4D8C2',anchor='center',stroke=None,
           stroke_width=0,angle=0,label=False,brand=True)

def quad(bl,br,fr,fl,u,v):
    return _point(_point(bl,br,u),_point(fl,fr,u),v)

def draw_modular_step(stage,c,k):
    # Retain the measured V1 tread, foot and camera geometry.
    # The new facing is applied only to the existing step surface and front wall.
    bl,br,fr,fl=stage.tread(k)
    layer=-45+k*.0005
    # A cool graphite outer border and broad matte slate insert with soft depth.
    c.polygon([bl,br,fr,fl],'#43515d',layer=layer)
    for i in range(22):
        t0=.045+.91*i/22;t1=.045+.91*(i+1)/22
        light=.2+.48*(1-abs(2*(i+.5)/22-1))
        pts=[quad(bl,br,fr,fl,t0,.05),quad(bl,br,fr,fl,t1,.05),
             quad(bl,br,fr,fl,t1,.91),quad(bl,br,fr,fl,t0,.91)]
        c.polygon(pts,_mix('#576571','#8c9aa4',light),layer=layer+.004)
    # Narrow inset anti-slip strip, edge chamfer; subdued, no decorative neon.
    c.polygon([quad(bl,br,fr,fl,.05,.88),quad(bl,br,fr,fl,.95,.88),
               quad(bl,br,fr,fl,.95,.94),quad(bl,br,fr,fl,.05,.94)],
              '#394956',layer=layer+.008)
    c.line([quad(bl,br,fr,fl,.05,.88),quad(bl,br,fr,fl,.95,.88)],
           '#8a9ba7',1.3,layer=layer+.009,opacity=.70)
    if k<stage.world_top_step:
        next_bl,_,_,next_fl=stage.tread(k+1)
        for i in range(10):
            t0=i/10;t1=(i+1)/10
            c.polygon([_point(next_bl,br,t0),_point(next_fl,fr,t0),
                       _point(next_fl,fr,t1),_point(next_bl,br,t1)],
                      _mix('#536371','#303d49',i/9),layer=layer+.02)
        # Joint in the riser makes individual removable modules readable.
        c.line([_point(next_bl,br,.89),_point(next_fl,fr,.89)],
               '#26333f',2.4,layer=layer+.027,opacity=.9)
    # Side module cap follows the existing silhouette without altering support.
    # Kept below top surface: face panel is inset into the wall, not an extra step.
    d=24.
    lo=(fl[0],fl[1]+d);ro=(fr[0],fr[1]+d)
    c.polygon([fl,fr,ro,lo],'#3c4b57',layer=layer+.03)
    c.line([lo,ro],'#22313d',2.,layer=layer+.032)
    c.line([fl,fr],'#aebbc4',2.2,layer=layer+.038)
    c.line([bl,fl],'#bdc9ce',2.5,layer=layer+.041)
    c.line([br,fr],'#2d3d4c',1.5,layer=layer+.042)
    # Small sockets at the modules used in the proposed EP02 narrative.
    if k in (5,13,14,40,41,42):
        for t in (.25,.75):
            x,y=_point(fl,fr,t)
            c.ellipse(x,y+11,4.1,3.1,'#1f2e3b','#6c7d8b',1.,
                      layer=layer+.046)

def apply_stair_variant(stage,variant):
    if variant=='V1':
        return
    if variant!='V2':
        raise ValueError('Unknown stair design variant '+str(variant))
    # Bind only this stage instance; all baseline methods and files remain intact.
    stage._draw_step=lambda c,k:draw_modular_step(stage,c,k)
