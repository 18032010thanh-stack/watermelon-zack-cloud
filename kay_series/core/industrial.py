"""Reusable modular factory, steel deck, bridge, counterweight, doors, and FX."""
import math,random
from .geometry import mix,clamp,smooth
# Shared palette sampled from EP01 documentation.
WALL='#1B1F2A';BEAM='#0D1015';DARK='#0A0D12';STEEL='#424D59';EDGE='#697583';HILITE='#88939E';BLACK='#080A0E'
ORANGE='#E89B43';GOLD='#E5C16A';CABLE='#B67A44'
def rotated(p,c,a):
    a=math.radians(a);x,y=p[0]-c[0],p[1]-c[1]
    return (c[0]+x*math.cos(a)-y*math.sin(a),c[1]+x*math.sin(a)+y*math.cos(a))
def background(l,t,front):
    b=l.b;x0,y0,x1,y1=l.box
    b.rect(x0,y0,x1-x0,y1-y0,'#12171E')
    # Deep shaft silhouette, parallax ribs, cold wall panels and highlight seams.
    k0=int((l.cam_x*.62-350)//360);k1=k0+7
    for k in range(k0,k1):
        x=x0+(k*360-l.cam_x*.62)*l.scale;w=360*l.scale
        heat=clamp(1-abs((x-x0)/l.scale+l.cam_x-front)/360)*.13
        c=mix(WALL,'#60302A',heat)
        b.rect(x+17,y0+10,w-26,y1-y0-16,c,l.box)
        inner=mix(c,'#111821',.17)
        ih=max(30,y1-y0-119)
        # Localized warm bounce near failure, not a full flat red panel.
        for band in range(7):
            cc=mix(inner,'#71402E',heat*(band/6)**2*2.4)
            b.rect(x+22,y0+31+band*ih/7,w-40,ih/7+.1,cc,l.box)
        if k%3==0:
            vx=x+w*.7;vy=y0+45
            b.rect(vx,vy,48*l.scale,29*l.scale,'#111820',l.box)
            b.rect(vx+3,vy+3,42*l.scale,23*l.scale,'#333E49',l.box)
            for slit in range(4):b.rect(vx+7,vy+6+slit*4*l.scale,34*l.scale,2*l.scale,'#141D26',l.box)
        if heat>.045:
            vx=x+30*l.scale;vy=y0+17
            b.rect(vx-5,vy-5,17,14,'#13181F',l.box)
            b.disk(vx+3,vy+2,4.3,'#C86B3B' if int(t*4)%2==0 else '#F4B65B',l.box,16)
        b.rect(x+22,y0+31,w-40,2,mix(c,'#56606D',.18),l.box)
        b.rect(x+22,y1-90,w-40,2,'#29313A',l.box)
        b.rect(x,y0,23*l.scale,y1-y0,BEAM,l.box)
        b.rect(x+23*l.scale,y0,4*l.scale,y1-y0,'#2B333D',l.box)
        for Y in (y0+15,y1-35):b.disk(x+12*l.scale,Y,2.6,'#414A54',l.box,12)
    # Top conduit and light fixtures with depth-separated color bands.
    b.rect(x0,y0,x1-x0,10,'#0F1319',l.box)
    b.rect(x0,y0+11,x1-x0,3,'#3A424B',l.box)
    for x in range(-200,4700,560):
        if not l.visible(x,170):continue
        X,Y=l.xy((x,305))
        if y0+5<Y<y1-25:
            b.rect(X,Y,100*l.scale,9,'#0B0E14',l.box)
            b.rect(X+4,Y+2,92*l.scale,3,'#626C76',l.box)
            b.rect(X+9,Y+5,82*l.scale,2,'#343F49',l.box)
    b.rect(x0,y1-29,x1-x0,29,'#0A0D12',l.box)
def steel_tile(l,x,w,dt,t):
    # Draw a mechanical panel with a truss and bolted edges. Actual rigid rotation of all parts.
    if dt>1.55:return
    drop=0 if dt<=0 else 270*dt*dt
    angle=0 if dt<=0 else -min(105,105*dt)
    pivot=(x+w*.5,-7)
    def P(p):
        q=rotated(p,pivot,angle);return q[0],q[1]-drop
    def poly(p,c):l.poly([P(v) for v in p],c)
    def line(a,b,width,c):l.line(P(a),P(b),width,c)
    warning=0<(-dt)<.55
    fill=mix('#3C4653','#76503A',.55) if warning else '#3C4653'
    poly([(x,0),(x+w-2,0),(x+w-2,-19),(x,-19)],BLACK)
    poly([(x+2,-2),(x+w-4,-2),(x+w-4,-16),(x+2,-16)],fill)
    line((x+1,0),(x+w-3,0),2.2,'#8B96A0')
    line((x+3,-18),(x+w-4,-18),2.8,'#212A34')
    line((x+7,-20),(x+w*.5,-62),5.5,'#46525F')
    line((x+w*.5,-62),(x+w-8,-20),5.5,'#46525F')
    line((x+8,-24),(x+w-10,-24),3,'#232D38')
    for dx in (10,w-12):
        X,Y=P((x+dx,-9));l.disk(X,Y,2.6,'#A0A7AD',12)
    if warning:
        line((x+w*.45,-3),(x+w*.4,-9),2,'#DF9554')
        line((x+w*.4,-9),(x+w*.57,-13),2,'#E7B15D')
def hazard_stripe(l,x,y,w,h):
    l.box_outline(x,y,w,h,'#23262A',th=1)
    for j in range(0,int(w),14):
        if j+12<w:l.poly([(x+j,y+1),(x+j+6,y+1),(x+j+14,y+h-1),(x+j+8,y+h-1)],'#AD803A')
def rail_platform(l,x,y,w):
    l.box_outline(x,y-15,w,15,'#505C69',th=2)
    l.line((x,y),(x+w,y),2,'#9AA3AE')
    for j in range(0,int(w),70):
        l.line((x+j,y-15),(x+j+35,y-47),3,'#4A5663')
        l.line((x+j+35,y-47),(x+min(w,j+70),y-15),3,'#4A5663')
def crate(l,x,y,w=62,h=55):
    l.box_outline(x,y,w,h,'#485563',th=3)
    l.box_outline(x+7,y+7,w-14,h-14,'#283441',th=2)
    l.line((x+7,y+7),(x+w-7,y+h-7),5,'#465565')
    l.line((x+7,y+h-7),(x+w-7,y+7),5,'#465565')
    l.line((x+3,y+h-2),(x+w-3,y+h-2),1.8,'#8E9BA6')
    for X in (x+5,x+w-5):
        for Y in (y+5,y+h-5):l.disk(X,Y,2.5,'#9AA4AF',12)
def ladder(l,x,y0,y1):
    for dx in (-14,14):l.line((x+dx,y0),(x+dx,y1),5,'#78838E')
    for y in range(int(y0)+6,int(y1),27):l.line((x-14,y),(x+14,y),4,'#8A949E')
def door(l,x,y,open=True):
    # Layered glow built from colored polygons, not a stock image or texture.
    for j in range(7,0,-1):
        r=j*10
        l.poly([(x-r-34,y),(x+100+r,y),(x+100+r*.3,y+205+r*.2),(x-r*.3,y+205+r*.2)],mix('#181E26','#B3A97F',.018*(8-j)))
    l.box_outline(x,y,100,206,'#77828B',th=3)
    l.rect(x+8,y+6,84,192,'#11171D')
    for j in range(16):
        c=mix('#333C40','#E0E6B8',(j+1)/16)
        l.rect(x+11+j*4.8,y+9,5,186,c if open else '#26303A')
    l.line((x+8,y+198),(x+92,y+198),2.5,'#B0B7B7')
    l.rect(x+19,y+213,62,14,'#243B32');l.rect(x+25,y+218,50,5,'#A8D3A3')
def wheel(l,x,y,r):
    l.disk(x,y,r+3,BLACK,32);l.disk(x,y,r,STEEL,32)
    l.disk(x,y,r-5,'#1A222D',32);l.disk(x,y,r*.45,'#7F8B97',24)
    l.disk(x,y,r*.22,'#242C36',24)
    for j in range(6):
        a=j*math.pi/3;l.disk(x+(r-8)*math.cos(a),y+(r-8)*math.sin(a),2.2,'#AAB2BA',10)
def bridge(l,ang,locked=False,braced=False):
    cx,cy=2790,0;L=375
    def P(p):return rotated(p,(cx,cy),ang)
    def line(a,b,w,c):l.line(P(a),P(b),w,c)
    def poly(p,c):l.poly([P(q) for q in p],c)
    poly([(cx,0),(cx+L,0),(cx+L,-17),(cx,-17)],BLACK)
    poly([(cx+2,-2),(cx+L-2,-2),(cx+L-2,-13),(cx+2,-13)],STEEL)
    line((cx,0),(cx+L,0),2.5,'#9CA7B1')
    for j in range(0,360,60):
        line((cx+j,-15),(cx+j+30,-43),4,'#687583');line((cx+j+30,-43),(cx+j+60,-15),4,'#687583')
        line((cx+j+4,-9),(cx+j+11,-9),3,'#B1BAC1')
    wheel(l,cx,-4,20)
    if braced:
        l.line((cx-86,-80),(cx+46,-15),13,BLACK);l.line((cx-86,-80),(cx+46,-15),8,'#8C9BA7')
    if locked:l.disk(cx-12,27,5,'#7ECF94',16)
def control_box(l,x,y,active=False):
    l.box_outline(x,y,45,63,'#414C58',th=3)
    l.rect(x+7,y+40,31,15,'#141C24')
    l.disk(x+22,y+48,4,'#8ED1A4' if active else '#E8A348',16)
    l.line((x+22,y+21),(x+43,y+39 if active else y+6),5,'#A1AAB4')
    l.disk(x+43,y+39 if active else y+6,6,'#E4AC50',16)
def machinery(l,i,t,s,ang,lift_y,pose):
    # Fixed, shared route options are visible to every contestant.
    for x in (585,1240,2310):
        if l.visible(x,80):
            # Recessed wall-mounted junction box; not a collision obstacle.
            crate(l,x,214,52,34)
    # Second-gap narrow girder and overhead rope.
    # A narrow telescoping beam is an available tool in all lanes; only Discipline deploys it.
    extension=62+220*smooth((t-8.4)/.65) if i==2 else 62
    rail_platform(l,1748,0,extension)
    if l.visible(1660,130):control_box(l,1695,50,i==2 and t>=9.05)
    # Lower maintenance deck catches Motivation; guard rail is in background.
    rail_platform(l,1815,-170,232);ladder(l,2030,-170,0)
    for x in (1820,1930,2040):l.line((x,-170),(x,-125),3,'#3E4B58')
    l.line((1820,-125),(2040,-125),3,'#414D58')
    for ax,ay in ((1875,410),(2960,455)):
        if not l.visible(ax-80,160):continue
        l.line((ax-65,ay+25),(ax+65,ay+25),10,'#3F4B56');wheel(l,ax,ay,14)
        if s.get('anchor')==(ax,ay):
            hx,hy=s['hand'];l.line((ax,ay),(hx,hy),6,BLACK);l.line((ax,ay),(hx,hy),3.5,CABLE)
            l.disk(hx,hy,5,'#ADB5BD')
        else:
            # Swing line hangs in a consistent rest position.
            L=250 if ax==1875 else 285
            sway=12*math.sin(t*2+ax);l.line((ax,ay),(ax+sway,ay-L),4,CABLE)
            l.disk(ax+sway,ay-L,5,'#9A9FA7')
    if l.visible(2470,800):
        # Panel latch, removable support and real rotating truss.
        crate(l,2475,-6,65,31)
        l.line((2490,32),(2590,32),8,'#7D8C9C')
        control_box(l,2688,72,(i==2 and 16.8<=t<18.7) or (i==2 and t>=23.1) or (i==1 and t>=26.1))
        bridge(l,ang,i==2 and t>=23.1,i==2 and t>=23.1)
        if i==1 and 15.7<=t<26.1:
            end=rotated((2940,-4),(2790,0),ang)
            l.line(end,pose['arms'][0][-1] if s['mode']=='pull' else (2740,114),4,'#A4ADB5')
        if i==2 and 20.15<=t<23.1:
            x,y=pose['arms'][0][-1];q=(x+105,y-37) if s['mode']=='brace' else (x+87,y+5);a=(x-43,y+15)
            l.line(a,q,11,BLACK);l.line(a,q,7,'#96A4B0')
        if i==0 and s['mode']=='pry':
            w=pose['arms'][0][-1];l.line(w,(2788,4),11,BLACK);l.line(w,(2788,4),7,'#A4B1BC')
        # Separate maintenance lift, overhead pulleys and counterweight.
        for X in (2620,2760):l.line((X,-190),(X,465),7,'#343E49');l.line((X+4,-190),(X+4,465),1.5,'#737D88')
        for X in (2690,2500):wheel(l,X,465,23)
        cy=205-(lift_y+170)
        l.line((2690,lift_y+9),(2690,465),5,'#929CA7')
        l.line((2690,465),(2500,465),5,'#929CA7')
        l.line((2500,465),(2500,cy+78),5,'#929CA7')
        l.box_outline(2456,cy,88,78,'#53606D',th=3)
        hazard_stripe(l,2461,cy+54,78,18)
        for X in (2465,2534):l.disk(X,cy+10,3,'#ACB6C0',12)
        rail_platform(l,2610,lift_y,160)
        l.line((2620,lift_y),(2620,lift_y+36),4,'#8C98A4')
        l.line((2760,lift_y),(2760,lift_y+36),4,'#8C98A4')
        l.line((2620,lift_y+36),(2655,lift_y+36),4,'#677482')
        control_box(l,2728,-99,i==0 and t>=34.2)
        rail_platform(l,2690,240,460)
        door(l,3050,240)
    if l.visible(3250,280):
        # The descending counterweight also engages a fictional emergency deck catch.
        k=smooth((t-34.2)/1.25) if i==0 else 0
        base=(3290,-162);end=(3290+110*k,-162+162*k)
        l.line((3260,-162),(3430,-162),12,'#374451')
        l.line(base,end,16,BLACK);l.line(base,end,9,'#8996A2');wheel(l,base[0],base[1],11)
        l.box_outline(3376,-36,50,28,'#53616B',th=2)
        l.disk(3401,-22,5,'#9CC8A5' if k>.98 else '#DB9D4E',16)
        if i==0 and 35.1<t<35.6:
            for j in range(10):
                a=j*.628;d=15+50*(t-35.1);X=3400+math.cos(a)*d;Y=math.sin(a)*d;l.line((X,Y),(X+8*math.cos(a),Y+8*math.sin(a)),2.5,'#F5BE70')
    if l.visible(3500,200):door(l,3570,0)
def collapse(l,t,front,fall_time):
    for start,end in ((0,800),(1000,1750),(2030,2800),(3150,3800)):
        x=start
        while x<end:
            w=min(100,end-x)
            if l.visible(x,w):
                dt=t-fall_time(x+w*.25)
                steel_tile(l,x,w,dt,t)
                if 0<dt<1.3:
                    for j in range(7):
                        rng=random.Random(int(x)*101+j*19)
                        px=x+w*rng.random()+rng.uniform(-100,80)*dt;py=-8+rng.uniform(40,170)*dt-330*dt*dt
                        c=('#E2A64F','#F1C77B','#82909F','#3C4854')[j%4]
                        l.poly([(px,py),(px+7,py+3),(px+9,py-4),(px+1,py-8)],c)
            x+=w
    if l.visible(front,150) and not (l.i==0 and t>35.5):
        # Deterministic sparks, flakes and silhouette fragments at the failure front.
        epoch=int(t*14)
        for j in range(17):
            rng=random.Random(19019+epoch*37+j)
            age=(t*14-epoch+rng.random())*.29
            X=front+rng.uniform(-80,28)-age*rng.uniform(70,200)
            Y=rng.uniform(-20,6)+rng.uniform(60,190)*age-450*age*age
            c=('#DCA04C','#F3CC81','#67727E','#B57A43')[j%4]
            if j%3==0:l.line((X,Y),(X-9,Y-8),2.5,c)
            else:l.poly([(X,Y),(X+5,Y+3),(X+9,Y-5),(X+2,Y-8)],c)
        # Warning light and cracks communicate the hazard's actual location.
        l.line((front-8,-8),(front+13,-15),3,'#EEAD59')
