"""Silent Summit: deterministic night city in the original V1 stage coordinate system.
Only environment drawing. All original rig, gait, contacts and camera keys stay intact.
Roof altitude is expressed in V1 stair steps; all roofs are below step 46.
"""
import math
import random
from functools import lru_cache

def mix(a,b,t):
    t=max(0,min(1,t))
    return '#'+''.join('%02x'%round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))

def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)

def rect(c,x,y,w,h,color,layer,opacity=1):
    c.polygon([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color,layer=layer,opacity=opacity)

def screen_rect(c,x,y,w,h,color,layer,opacity=1):
    c.emit('poly',layer,opacity,points=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color=color)

def screen_disc(c,x,y,r,color,layer,opacity=1):
    c.emit('poly',layer,opacity,points=[(x+r*math.cos(i*math.tau/80),y+r*math.sin(i*math.tau/80)) for i in range(80)],color=color)

@lru_cache(maxsize=3)
def city_layout(group):
    # Fixed world-space IDs, building widths, roof altitudes and rooftop details.
    # Layer parallax and altitude projection are separate from camera zoom.
    specs=[(.24,10,27,65,115),(.43,14,32,90,155),(.64,15,35,115,200)]
    depth,lo,hi,wlo,whi=specs[group]
    rng=random.Random(41941+group*101)
    x=-1300;buildings=[]
    while x<3600:
        w=rng.uniform(wlo,whi)
        roof=rng.uniform(lo,hi)
        shade=rng.random()
        side=w*rng.uniform(.12,.23)
        setback=rng.uniform(9,24)
        cap=rng.choice([0,0,1,2])
        seed=rng.randrange(2**30)
        buildings.append((x,w,roof,shade,side,setback,cap,seed))
        x+=w+side+rng.uniform(16,50 if group<2 else 100)
    return tuple(buildings)

def draw_city(stage,c,group,day):
    d=(.24,.43,.64)[group]
    offset=(-560,-485,-300)[group]
    col_a=('#2b3e55','#1b3045','#142437')[group]
    col_b=('#394a61','#293f53','#23384b')[group]
    side_a=('#25354a','#142336','#0d1928')[group]
    z=-112+group*4
    q=stage.progress
    for x,w,roof,shade,side,setback,cap,seed in city_layout(group):
        x=x-q*64*d
        # A fixed skyline, not a regenerated or resized per-frame image.
        # As the viewpoint ascends, the projected roof drops by 42*d per step.
        y=1289+(q-roof)*42*d+offset
        bottom=3350
        if c.point((x+w+side,y))[0]<-140 or c.point((x,y))[0]>1220:continue
        if c.point((x,y-38))[1]>2020:continue
        front=mix(col_a,col_b,.30*shade+.07*day)
        flank=mix(side_a,front,.12)
        roofcol=mix(front,'#667b91',.23+.09*day)
        c.polygon([(x,y),(x+w,y),(x+w,bottom),(x,bottom)],front,layer=z)
        c.polygon([(x+w,y),(x+w+side,y-setback),(x+w+side,bottom),(x+w,bottom)],flank,layer=z+.08)
        c.polygon([(x,y),(x+side,y-setback),(x+w+side,y-setback),(x+w,y)],roofcol,layer=z+.1)
        if cap:
            a=x+w*.25;cw=w*.36;ch=12+cap*6
            rect(c,a,y-setback-ch,cw,ch,mix(front,roofcol,.3),z+.14)
            c.polygon([(a,y-setback-ch),(a+cw,y-setback-ch),(a+cw+side*.5,y-setback-ch-8),(a+side*.5,y-setback-ch-8)],roofcol,layer=z+.15)
            if cap==2 and group>0:
                c.line([(a+cw*.5,y-setback-ch),(a+cw*.5,y-setback-ch-18)],flank,1.7,layer=z+.16)
        # Thin moonlit roof coping preserves perspective at night.
        c.line([(x,y),(x+side,y-setback),(x+w+side,y-setback)],mix(roofcol,'#91a7ba',.22),1.2,layer=z+.17,opacity=.46)
        # Subdued, structured windows with stable building-local row/column IDs.
        rw=(27,26,31)[group];cw=(17,24,28)[group]
        rng=random.Random(seed)
        win_dark=mix(front,'#0a1422',.35)
        win_light=mix(front,'#e2b978',(.45,.64,.74)[group])
        win_cool=mix(front,'#9bb9d0',(.36,.52,.63)[group])
        for row in range(72):
            yy=y+22+row*rw
            if yy>bottom or c.point((x,yy))[1]>1960:break
            for col in range(max(1,int((w-18)/cw))):
                u=rng.random()
                xx=x+11+col*cw
                if xx+cw*.39>x+w-6:continue
                if u<.40:continue
                # Most windows are asleep; scattered occupied rooms provide depth.
                color=win_light if u>.88 else (win_cool if u>.80 else win_dark)
                rect(c,xx,yy,cw*.34,rw*.40,color,z+.12,.88 if u>.80 else .50)
                if u>.965 and group>0:
                    c.glow(xx+cw*.17,yy+rw*.20,13 if group==1 else 18,'#e3b979',intensity=.13,layer=z+.115)
        if group==2:
            for dx in (8,w-8):
                c.line([(x+dx,y+8),(x+dx,min(bottom,y+1250))],mix(front,roofcol,.25),1.3,layer=z+.13,opacity=.48)

def draw_background(stage,c):
    q=stage.progress
    day=smooth(q/45.25)
    # Remain night for the entire film. Only the destination is warm.
    # A restrained blue-hour horizon separates the dark silhouette layers.
    zen='#070c18'
    horizon=mix('#22354b','#2d4057',day*.40)
    low='#152638'
    for i in range(192):
        t=(i+.5)/192
        col=mix(zen,horizon,smooth(t/.66)) if t<.66 else mix(horizon,low,smooth((t-.66)/.34))
        screen_rect(c,-5,i*10-1,1090,11.2,col,-120)
    c.emit('glow',-119,.25,x=430,y=930,radius=840,color='#415b76')
    # Very few distant stars, no oversized moon or distracting sun.
    rng=random.Random(7331)
    for i in range(36):
        x=rng.uniform(35,1045);y=rng.uniform(55,600)
        radius=rng.uniform(.65,1.55)
        screen_disc(c,x,y,radius,'#c7d4e4',-118,rng.uniform(.13,.40))
    # Wide low-contrast haze: no opaque clouds across the action.
    for cy,spread,strength in [(720,65,.025),(960,90,.032)]:
        for j in range(24):
            t=(j+.5)/24
            screen_rect(c,-4,cy-spread+j*spread/12,1088,spread/12+.8,'#7388a1',-116,strength*math.sin(math.pi*t)**2)
    for g in range(3):
        draw_city(stage,c,g,day)
        if g<2:
            y0=(1100 if g==0 else 1240)+q*(3.0 if g==0 else 5.0)
            for j in range(20):
                t=(j+.5)/20
                screen_rect(c,-5,y0-125+j*12.5,1090,13.1,'#64798e',-108+g*4,.09*math.sin(math.pi*t)**2)
    c.emit('glow',-99,.12,x=700,y=1380,radius=740,color='#3c5670')

def draw_glass(stage,c):
    # Back-edge safety glass: sparse fixed modules, low contrast, no actor
    # occlusion, no moving or disappearing rails during interactions.
    for a,b in [(1,3),(10,12),(17,19),(25,27),(33,35),(43,46)]:
        if b<stage.progress-17 or a>stage.progress+25:continue
        p=stage.tread(a)[0];q=stage.tread(b)[0]
        glass_panel(c,p,q,66)
    if stage.progress>28:
        p=stage.tread(stage.world_top_step)[0]
        for i in range(5):
            a=(p[0]+i*145,p[1]-i*145/16)
            b=(p[0]+(i+1)*145,p[1]-(i+1)*145/16)
            glass_panel(c,a,b,78)

def glass_panel(c,p,q,h):
    a=(p[0],p[1]-h);b=(q[0],q[1]-h)
    c.polygon([p,q,b,a],'#aecbd2',layer=-32,opacity=.15)
    c.line([a,b],'#c3d1d7',2.5,layer=-31.9,opacity=.63)
    c.line([p,a],'#8399a7',3,layer=-31.8,opacity=.80)
    c.line([q,b],'#8399a7',3,layer=-31.8,opacity=.80)
    c.line([p,q],'#778d97',1.6,layer=-31.8,opacity=.38)
