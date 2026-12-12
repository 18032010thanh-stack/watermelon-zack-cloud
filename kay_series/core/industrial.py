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
        heat=clamp(1-abs((x-x0)/l.scale+l.cam_x-front)/360)*.44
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
    for x in range(-200,11000,560):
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
    warning=0<(-dt)<.45
    fill=mix('#3C4653','#D66B36',.78) if warning else '#3C4653'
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

def bridge_new(l,ang,locked=False,braced=False):
    cx,cy,L=8780,0,570
    def P(p):return rotated(p,(cx,cy),ang)
    def ln(a,b,w,c):l.line(P(a),P(b),w,c)
    def poly(p,c):l.poly([P(q) for q in p],c)
    poly([(cx,0),(cx+L,0),(cx+L,-19),(cx,-19)],BLACK)
    poly([(cx+2,-2),(cx+L-2,-2),(cx+L-2,-15),(cx+2,-15)],STEEL)
    ln((cx,0),(cx+L,0),2.7,'#A3ADB5')
    for j in range(0,540,60):
        ln((cx+j,-16),(cx+j+30,-49),5,'#65727D')
        ln((cx+j+30,-49),(cx+j+60,-16),5,'#65727D')
        ln((cx+j+6,-10),(cx+j+17,-10),3,'#A9B3BF')
    wheel(l,cx,-6,24)
    if braced:
        l.line((cx-90,-66),(cx+43,-15),15,BLACK)
        l.line((cx-90,-66),(cx+43,-15),9,'#9AA5AF')
    if locked:l.disk(cx-12,29,6,'#8FD1A4',20)
def machinery(l,i,t,s,ang,lift_y,pose):
    from ep02.story import gate_clearance
    # Same modular steel deck, ladder, control, rope and truss assets as R4.
    for x in (700,2050,3100,4600,5900,7050,7900,9600):
        if l.visible(x,70):crate(l,x,212,52,34)
    if l.visible(3750,440):
        extension=62+290*smooth((t-10.55)/.65) if i==2 else 62
        rail_platform(l,3780,0,extension)
        control_box(l,3747,57,i==2 and t>=11.2)
        rail_platform(l,3840,-170,280);ladder(l,4110,-170,0)
        for x in (3840,3980,4120):l.line((x,-170),(x,-124),3,'#3E4B58')
        l.line((3840,-124),(4120,-124),3,'#414D58')
    for ax,ay,L in ((3960,460,270),(9050,595,385)):
        if not l.visible(ax-110,220):continue
        l.line((ax-72,ay+23),(ax+72,ay+23),10,'#495563');wheel(l,ax,ay,16)
        if s.get('anchor')==(ax,ay):
            hx,hy=s['hand'];l.line((ax,ay),(hx,hy),8,BLACK);l.line((ax,ay),(hx,hy),4.2,'#C28C53');l.disk(hx,hy,6,'#ADB5BD')
        else:
            # Hanging chain/rope is pre-established before it is needed.
            sw=8*math.sin(t*2+ax);l.line((ax,ay),(ax+sw,ay-L),5,'#B67A44');l.disk(ax+sw,ay-L,6,'#A4ADB5')
    if l.visible(8580,790):
        control_box(l,8710,73,(i==2 and t>=28.2) or (i==1 and t>=30.1))
        bridge_new(l,ang,i==2 and t>=28.2,i==2 and t>=28.2)
        if i==2 and t<26.8:l.line((8630,15),(8740,15),8,'#93A0AC')
        if s['mode']=='brace':
            w=pose['arms'][0][-1];l.line((w[0]-45,w[1]+15),(8787,1),11,'#8797A6')
        if s['mode'] in ('pull','pry'):
            w=pose['arms'][0][-1];e=rotated((8970,-5),(8780,0),ang)
            l.line(w,e,5,'#B6BFC7')
        if i==0 and 28.98<=t<29.65:
            u=t-28.98
            for j in range(13):
                a=j*.483;d=10+150*u;X=8780+math.cos(a)*d;Y=65+math.sin(a)*d-130*u*u
                l.line((X,Y),(X+12*math.cos(a),Y+12*math.sin(a)),3,'#FFC477')
    if l.visible(10070,380):
        # Single readable closing gate, then the familiar glowing exit.
        g=gate_clearance(t)
        l.box_outline(10082,0,32,263,'#52606D',th=3)
        l.box_outline(10155,0,29,263,'#52606D',th=3)
        l.box_outline(10105,g,61,265-g,'#58636F',th=3)
        hazard_stripe(l,10110,g+4,50,14)
        l.line((10108,g),(10165,g),4,'#D4D8DA')
        l.disk(10165,250,6,'#EB5140' if g<180 else '#A4D9A9',20)
        door(l,10310,0)
def collapse(l,t,front,fall_time):
    from ep02.story import DECKS
    b=l.b
    # A deep, red-lit exposed shaft behind the failing floor.
    fx,fy=l.xy((front,0));x0,y0,x1,y1=l.box
    if fx>x0:
        b.rect(x0,max(y0,fy+2),min(x1,fx)-x0,max(0,y1-max(y0,fy+2)),'#07090D',l.box)
    # Red heat at failure lip, with strong warning and visible jagged seam.
    for j in range(9,0,-1):
        w=j*17;c=mix('#171C24','#A32F22',(10-j)*.067)
        b.rect(fx-w,fy-65-j*3,w,max(0,65+j*3),c,l.box)
    for start,end in DECKS:
        x=start
        while x<end:
            w=min(100,end-x)
            if l.visible(x,w):
                dt=t-fall_time(x+w*.5)
                steel_tile(l,x,w,dt,t)
                if -.43<dt<0:
                    l.line((x+3,1),(x+w-3,1),3.5,'#F6A54B')
                    l.line((x+w*.44,1),(x+w*.53,-11),3,'#FFCC82')
                if 0<dt<1.15:
                    for j in range(8):
                        rng=random.Random(int(x)*101+j*19)
                        X=x+w*rng.random()+rng.uniform(-100,90)*dt
                        Y=-4+rng.uniform(60,230)*dt-360*dt*dt
                        c=('#FFC87C','#F48A36','#8B96A3','#46515C')[j%4]
                        l.poly([(X,Y),(X+9,Y+4),(X+12,Y-5),(X+1,Y-11)],c)
            x+=w
    if l.visible(front,150) and front<10219:
        # Sparks move continuously during their short lifetime instead of
        # random screen-wide flashing. High-contrast debris stays by the crack.
        for j in range(23):
            tick=int(t*7+j*.31);rng=random.Random(l.i*100003+tick*231+j*31)
            age=((t*7+j*.31)%1)*.32
            X=front+rng.uniform(-75,24)-age*rng.uniform(120,270)
            Y=rng.uniform(-7,12)+rng.uniform(90,260)*age-390*age*age
            c=('#FFCA78','#F18A3C','#798796','#C96938')[j%4]
            if j%3==0:l.line((X,Y),(X-10,Y-10),3,c)
            else:l.poly([(X,Y),(X+7,Y+3),(X+10,Y-7),(X-2,Y-8)],c)
        l.line((front-15,1),(front+7,-12),4.5,'#FFB158')
