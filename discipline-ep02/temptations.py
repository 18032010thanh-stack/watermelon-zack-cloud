"""EP02 R04: distinct, hand-authored 2.5D temptations on the verified V1 renderer.
No image synthesis, external images, external episode code or new character rig.
All geometry below is projected stage-space; props share deterministic anchors.
"""
import math
from copy import deepcopy
from canvas import TransformCanvas
import motion as m
from props import rr,gradient_rect,heart,star,coin,burger_bun_top,burger_bottom,burger_patty,burger_lettuce,burger_cheese,draw_soda,draw_fries,draw_door
TAU=math.tau
INK='#171720'
def sm(f,a,b):return m.smooth((f-a)/max(1,b-a))
def env(f,a,b,c,d):return sm(f,a,b)*(1-sm(f,c,d))
def tint(c,s,k,col,w=1):
    if w<.005:return
    for i,a in [(-1,.07),(0,.18),(1,.10)]:
        bl,br,fr,fl=s.tread(k+i)
        c.polygon([bl,br,fr,fl],col,opacity=a*w,layer=-33)
    x,y=s.foot(k,.45);c.glow(x,y-38,155,col,.19*w,layer=-31)
def plate(c,x,y,w,h,col,accent):
    rr(c,x-w/2,y-h/2,w,h,9,col,INK,2.2,0)
    rr(c,x-w/2+3,y-h/2+3,w-6,h-6,7,col,accent,1.2,.05)
def sign(c,x,y,word,col,sz=26,w=160):
    rr(c,x-w/2,y-18,w,36,7,'#181922',col,1.8,0)
    c.text(x,y,word,sz,col,layer=.1,stroke=INK,stroke_width=.6)
def steam(c,x,y,f,opacity=1,color='#f9dfb0',layer=3):
    for i in range(3):
        pts=[]
        for j in range(18):
            u=j/17
            pts.append((x+(i-1)*12+7*math.sin(u*TAU+f*.065+i),y-44*u))
        c.line(pts,color,1.8,opacity=opacity*.45,layer=layer+i*.01)
def cup(c):
    c.ellipse(0,2,25,7,'#64402c',layer=.1,opacity=.7)
    c.ellipse(18,-22,11,12,'#7f4c2e','#e9caa1',3,.2)
    rr(c,-20,-37,38,38,9,'#e5ccb4','#59432f',2.2,.3)
    c.ellipse(-1,-36,19,5,'#f4e0cc','#8b6242',1.4,.4)
    c.ellipse(-1,-35,15,3.6,'#805034',layer=.5)
    c.line([(-12,-29),(-12,-8)],'#fff2da',2,.6,opacity=.75)
def draw_comfort(c,f,s,anchor):
    w=1-sm(f,58,78)
    if f>=78:return
    x,y=anchor;sc=.91*(.86+.14*sm(f,0,15))*(1-.30*sm(f,58,78))
    # Real 2.5D lounge chair, cushion, lamp and cup. Anchored to extracted module.
    tint(c,s,5,'#ffb65a',w)
    c.glow(x+20,y-145,245,'#ffad55',.31*w,layer=16)
    tc=TransformCanvas(c,x+22,y-14,scale=sc,opacity=w,layer=34)
    tc.ellipse(3,5,104,16,'#100d14',layer=-.2,opacity=.48)
    # Lamp mounted behind chair; shades and light shaft.
    tc.line([(70,-13),(70,-254)],'#352b32',10,layer=.1)
    tc.line([(67,-16),(67,-249)],'#bb9060',3,layer=.2)
    tc.polygon([(43,-273),(96,-273),(117,-221),(22,-221)],'#f6c27f',INK,2.8,.4)
    tc.polygon([(43,-271),(60,-271),(42,-222),(25,-222)],'#fff0be',layer=.5)
    tc.ellipse(70,-221,47,6,'#ffe8ac','#8e6038',1.6,.6)
    tc.glow(70,-222,128,'#ffcf79',.29,layer=.7)
    # Upholstered back with gold piping, seams and buttons.
    rr(tc,-79,-212,118,167,24,'#98523b','#412632',4,1)
    rr(tc,-69,-201,98,147,18,'#d28e63','#efc08f',2,1.1)
    for yy in [-171,-138,-105]:
        tc.line([(-65,yy),(-28,yy+17),(24,yy)],'#a6654c',1.6,1.2)
        tc.circle(-28,yy+17,3,'#f0c090','#8d5342',.8,1.3)
    tc.polygon([(-81,-68),(37,-65),(92,-36),(-45,-33)],'#f7d2a0',INK,3,1.5)
    rr(tc,-81,-52,172,39,12,'#a56248','#5d332d',3,1.6)
    rr(tc,-86,-68,181,24,10,'#e5af80','#f1d1aa',1.7,1.7)
    rr(tc,-91,-97,34,65,12,'#bb7652','#4a2d2c',3,1.8)
    rr(tc,66,-99,34,66,12,'#bb7652','#4a2d2c',3,1.9)
    for xx in [-68,68]:
        tc.line([(xx,-17),(xx+2,4)],'#b29a74',8,layer=1.4)
    # Pillow and cup on narrow side table.
    pillow=TransformCanvas(tc,-29,-111,angle=-.16,layer=2)
    rr(pillow,-37,-28,74,56,12,'#fff0ce','#b78352',2,0)
    pillow.line([(-24,-13),(25,11)],'#e1c8aa',1,layer=.2)
    tc.line([(117,-7),(117,-62)],'#71493b',9,layer=2.1)
    tc.ellipse(117,-64,33,10,'#a66f4d','#624034',2,layer=2.2)
    cup(TransformCanvas(tc,118,-67,scale=.65,layer=2.3))
    steam(tc,118,-94,f,.9,layer=2.5)
    sign(TransformCanvas(tc,0,-254,layer=3),0,0,'COMFORT','#ffdc9d',23,150)
    # Local luminous dust follows the object, not the camera.
    for i in range(10):
        t=(f*.018+i*.103)%1
        star(tc,85*math.sin(i*2.4+t)-12,-45-194*t,2+3*math.sin(math.pi*t),'#ffe5b1',3.4,.55*math.sin(math.pi*t))
def draw_feed(c,f,s,anchor,amount):
    if f<135 or f>=266:return
    w=sm(f,135,155)*(1-sm(f,240,266))
    if w<.003:return
    x,y=anchor
    tint(c,s,13,'#50cfff',w)
    c.glow(x+25,y-155,260,'#58b5ff',.30*w,layer=17)
    c.glow(x+55,y-219,160,'#e13ac8',.20*w,layer=17.1)
    # Screen emerges from the hinge and retracts with it. Distinct moving feed.
    sc=.93*(.76+.24*sm(f,135,170))*(.65+.35*(1-sm(f,241,266)))
    # Visible projector collar and beam connect the higher screen to the hinge.
    c.ellipse(x+36,y-5,60,10,'#1c2840','#6de3f9',2,layer=34,opacity=.86*w)
    c.polygon([(x+8,y-7),(x+66,y-7),(x+82,y-54),(x+1,y-54)],'#5be9f4',layer=34.1,opacity=.16*w)
    c.line([(x+36,y-6),(x+36,y-47)],'#6defff',3.6,layer=34.2,opacity=w)
    tc=TransformCanvas(c,x+36,y-48,scale=sc,opacity=w,layer=35)
    tc.ellipse(0,-1,72,12,'#1c2840','#61e7ff',2,layer=.1,opacity=.9)
    tc.line([(0,-4),(0,-39)],'#5bf2ff',4,layer=.2)
    rr(tc,-92,-327,184,300,18,'#202738','#8ab9ef',3,.3)
    rr(tc,-84,-319,168,284,14,'#111a35','#6cf1f5',2,.5)
    gradient_rect(tc,-79,-306,158,32,'#214782','#612f92',10,.6)
    tc.text(0,-290,'ONE MORE',25,'#f5f9ff',layer=.7)
    # Three different moving content cards with progress bars.
    palettes=[('#7b3ec1','#ff75ca'),('#2b9cae','#9af6ed'),('#b65349','#ffcd77'),('#4b54b5','#96b2ff')]
    shift=int(f//11)%4
    for j in range(3):
        yy=-264+j*67;bg,hi=palettes[(j+shift)%4]
        rr(tc,-73,yy,146,60,8,bg,'#26344c',1.6,1+j*.1)
        tc.polygon([(-67,yy+41),(-38,yy+14),(-19,yy+31),(4,yy+6),(17,yy+41)],hi,layer=1.02+j*.1,opacity=.77)
        tc.circle(-55,yy+16,8,hi,layer=1.03+j*.1)
        tc.circle(1,yy+25,12,'#10142b',layer=1.04+j*.1,opacity=.65)
        tc.polygon([(-3,yy+17),(9,yy+25),(-3,yy+33)],'#f4f7ff',layer=1.05+j*.1)
        tc.line([(25,yy+16),(59,yy+16)],'#edf4ff',3,layer=1.06+j*.1,opacity=.85)
        tc.line([(25,yy+25),(49,yy+25)],'#c6ccdf',2,layer=1.07+j*.1)
        heart(tc,50,yy+42,7,'#ff90bc',layer=1.08+j*.1)
        tc.line([(-66,yy+52),(-66+132*((f*.041+j*.33)%1),yy+52)],hi,2.8,layer=1.09+j*.1)
    tc.line([(-23,-43),(23,-43)],'#d5faff',3.5,layer=2)
    # New notifications leave the phone and pulse. Keep them by the device.
    for i in range(3):
        u=(f*.024+i/3)%1;xx=102+16*math.sin(u*math.pi+i);yy=-90-175*u
        a=math.sin(math.pi*u)
        rr(tc,xx-20,yy-15,40,30,7,'#ec467f','#ffbfdf',1.1,2.2,opacity=a)
        heart(tc,xx,yy,10,'#fff8fa',2.3,a)
def draw_gold(c,f,s,rock_position):
    if not 351<=f<=445:return
    x,y=rock_position(max(369,f),s);w=1-sm(f,432,445)
    if w<=.001:return
    a=(max(369,f)-369)*.105
    c.glow(x,y,145,'#ffc842',.38*w,layer=39)
    if f<=402:tint(c,s,min(24,max(19,round(23.7-(f-369)*.085))),'#ffd66b',.8*w)
    c.ellipse(x+3,y+47,40,10,'#0b0b12',opacity=.48*w,layer=40)
    # Gold object retains the physical collision envelope of the R03 rock.
    tc=TransformCanvas(c,x,y,angle=-a,opacity=w,layer=48)
    tc.circle(0,0,51,'#b3701f','#50300e',3,0)
    tc.circle(-2,-2,46,'#f7c44b','#fbe397',2.2,.1)
    tc.circle(-2,-2,36,'#e0a432','#ac7023',2,.2)
    tc.circle(-2,-2,33,'#f8cd67','#fff1af',1,.3)
    for j in range(12):
        ang=j*TAU/12
        tc.line([(math.cos(ang)*40,math.sin(ang)*40),(math.cos(ang)*45,math.sin(ang)*45)],'#fff1bb',2,layer=.4)
    tc.text(-1,0,'$',50,'#9e6a25',stroke='#fff2b2',stroke_width=1.3,layer=.6)
    star(c,x-23,y-27,15,'#fff8d0',layer=50,opacity=w*.87)
    for i in range(8):
        u=(f*.037+i*.137)%1
        xx=x+64*math.cos(i*2.4)*u+24;yy=y-24-52*u+58*u*u
        coin(c,xx,yy,5+i%3,u*TAU+i,layer=52,opacity=math.sin(math.pi*u)*w*.8)
    if 351<=f<382:
        tc2=TransformCanvas(c,x-47,y-106,opacity=env(f,351,358,375,382),layer=53)
        sign(tc2,0,0,'QUICK CASH','#ffe4a0',22,170)
def burger(tc):
    burger_bottom(TransformCanvas(tc,0,-23,layer=.1))
    burger_patty(TransformCanvas(tc,0,-31,layer=.2))
    burger_cheese(TransformCanvas(tc,0,-41,layer=.3))
    burger_lettuce(TransformCanvas(tc,0,-48,layer=.4))
    burger_bun_top(TransformCanvas(tc,0,-50,layer=.5))
def draw_food(c,f,s):
    if f<445 or f>575:return
    w=env(f,445,462,550,575)
    if w<.005:return
    x,y=s.foot(23,-1.06);x+=42;y-=9
    c.glow(x,y-122,225,'#ff8337',.26*w,layer=18)
    c.glow(x+20,y-169,105,'#ffd67f',.22*w,layer=18.1)
    tint(c,s,23,'#ffb35d',.8*w)
    # Physical cantilever behind the real tread; the cart is on a side landing.
    bl,br,fr,fl=s.tread(23)
    la=(x-112,y+7);ra=(x+112,y+7)
    c.polygon([bl,br,ra,la],'#3b3036','#b68064',1.8,layer=26,opacity=w)
    c.polygon([la,ra,m.add(ra,(0,12)),m.add(la,(0,12))],'#392731','#91614f',1.2,layer=26.1,opacity=w)
    c.line([bl,la,ra,br],'#d3a176',1.6,layer=26.2,opacity=.85*w)
    tc=TransformCanvas(c,x,y,scale=.94,opacity=w,layer=31)
    tc.ellipse(0,5,121,15,'#10121a',layer=-.1,opacity=.55)
    # Small premium food stand with visible support legs, trim and menu.
    tc.line([(-96,-5),(-96,-184)],'#4f3031',8,layer=.1)
    tc.line([(96,-5),(96,-184)],'#4f3031',8,layer=.1)
    tc.polygon([(-105,-182),(105,-182),(130,-222),(-81,-222)],'#cd3d46',INK,2.5,.2)
    for i in range(5):
        l=-101+i*42
        tc.polygon([(l,-183),(l+20,-183),(l+44,-221),(l+24,-221)],'#fff0d5',layer=.25)
    rr(tc,-111,-183,222,20,6,'#b83239','#ffb079',1.5,.3)
    tc.glow(0,-168,145,'#ffd477',.28,layer=.4)
    tc.polygon([(-108,-77),(99,-77),(119,-61),(-88,-61)],'#e0a165',INK,2.5,.8)
    tc.polygon([(-88,-61),(119,-61),(119,-7),(-88,-7)],'#7c323a',INK,2.5,.9)
    tc.polygon([(-108,-77),(-88,-61),(-88,-7),(-108,-20)],'#552d37',INK,2.2,.91)
    rr(tc,-76,-48,183,27,5,'#ae5149','#e1a476',1.3,1)
    tc.text(17,-35,'TAKE A BREAK',21,'#fff0c9',layer=1.1)
    burger(TransformCanvas(tc,-44,-77,scale=.49,layer=1.3))
    draw_fries(TransformCanvas(tc,28,-88,scale=.68,layer=1.2))
    draw_soda(TransformCanvas(tc,78,-77,scale=.58,layer=1.25))
    steam(tc,-45,-143,f,.85,layer=2)
    for i in range(5):
        u=(f*.038+i*.21)%1
        tc.circle(76+4*math.sin(u*TAU+i),-118-34*u,1.8,'#ffdbbc',layer=2.1,opacity=.65*math.sin(math.pi*u))
def draw_approval(c,f,s,h,e):
    if f<530 or f>632:return
    w=env(f,530,550,612,632);x,y=e['near_hand']
    c.glow(x,y-58,190,'#f24eaa',.31*w,layer=18)
    # The attention tether is still drawn by the exact R03 cable system.
    # This animated notification stream makes its origin and attraction visible.
    if f<608:
        tc=TransformCanvas(c,e['head'][0]+110,e['head'][1]-15,scale=1.04,opacity=w,layer=50)
        rr(tc,-67,-55,134,110,15,'#482a58','#ff8dc8',2,0)
        tc.circle(-39,-26,13,'#79d9ff','#c4edff',1.2,.1)
        tc.circle(-39,-30,4,'#e9fbff',layer=.15)
        tc.ellipse(-39,-22,7,4,'#e9fbff',layer=.16)
        tc.line([(-17,-33),(49,-33)],'#fff0fc',4,layer=.2)
        tc.line([(-17,-23),(26,-23)],'#cca4e1',2,layer=.21)
        heart(tc,-32,14,19,'#ff7db9',.3)
        tc.text(23,14,str(80+int((f-530)*4))+'K',25,'#fff3fd',layer=.31)
        tc.line([(-50,40),(50,40)],'#bd75bf',2,layer=.4)
    for i in range(6):
        u=(f*.027+i/6)%1
        target=h['near_hand'];a=m.mix(e['near_hand'],target,u*.77)
        a=m.add(a,(8*math.sin(u*TAU+i),-68*math.sin(math.pi*u)-20))
        al=w*.80*math.sin(math.pi*u)
        c.glow(a[0],a[1],23,'#ef58ab',.2*al,layer=56)
        if i%2:heart(c,*a,13+i%3,'#ff85bf',layer=56.1,opacity=al)
        else:
            c.circle(*a,13,'#6f9fe8','#c5eaff',1.2,layer=56.1,opacity=al)
            star(c,*a,9,'#eefbff',56.2,al)
def trophy(tc):
    tc.ellipse(0,3,40,8,'#8b6340',layer=.1)
    rr(tc,-23,-10,46,14,5,'#dca047','#fff0af',1.3,.2)
    tc.line([(0,-10),(0,-37)],'#e8b74b',12,layer=.3)
    tc.line([(-29,-79),(-49,-79),(-43,-54),(-24,-44)],'#f8cf6d',7,layer=.35)
    tc.line([(29,-79),(49,-79),(43,-54),(24,-44)],'#f8cf6d',7,layer=.35)
    tc.polygon([(-34,-91),(34,-91),(28,-56),(11,-38),(-11,-38),(-28,-56)],'#f2bd50','#8e5d2c',2,.4)
    tc.polygon([(-25,-87),(-7,-87),(-5,-48),(-18,-57)],'#ffed9b',layer=.5)
    star(tc,8,-76,9,'#fff8d8',.6)
def draw_portal(c,f,s,origin,close):
    if not 666<=f<=773:return
    x,y=origin;openw=1-close
    c.glow(x+14,y-150,235,'#ffc568',.34*openw,layer=18)
    c.glow(x+25,y-190,150,'#52e6dc',.25*openw,layer=18.1)
    tint(c,s,32,'#ffce85',openw)
    tc=TransformCanvas(c,x,y,scale=.69,layer=33)
    draw_door(tc,f,closed=close)
    # Replace only the opening, preserving the approved V1 door leaf/hinge.
    gradient_rect(tc,-91,-407,173,396,'#17697c','#f6ae62',26,.60)
    tc.circle(13,-321,38,'#fff0ae',layer=.601)
    tc.polygon([(-91,-232),(-60,-293),(-16,-225),(26,-278),(82,-205),(82,-178),(-91,-178)],'#356f83',layer=.602)
    tc.polygon([(-91,-205),(-44,-249),(1,-201),(40,-230),(82,-181),(82,-9),(-91,-9)],'#70c4b7',layer=.603)
    # Descending stairs inside the seemingly idyllic shortcut.
    for i in range(5):
        yy=-165+i*30;xx=-75+i*18
        tc.polygon([(xx,yy),(xx+65,yy),(xx+59,yy+15),(xx-7,yy+15)],'#e5c49a',layer=.604+i*.0001)
        tc.line([(xx,yy),(xx+65,yy)],'#fff0c8',2,layer=.605+i*.0001)
    trophy(TransformCanvas(tc,-1,-152,scale=.95,layer=.615))
    for i in range(6):
        u=(f*.04+i*.16)%1
        star(tc,-58+i*23,-240-95*u,3+3*math.sin(math.pi*u),'#fff7bd',.70,math.sin(math.pi*u))
    tc.text(-4,-365,'WIN NOW',25,'#fffde9',stroke='#22515c',stroke_width=1.1,layer=.75)
    c.text(x,y-318,'SHORTCUT',28,'#ffe6bc',stroke='#10131c',stroke_width=2,layer=150)
def draw_exit(c,f,s):
    if f<780 or f>995:return
    w=env(f,780,809,952,995)
    if w<.005:return
    x,y=s.foot(39,-1.12);x+=65;y-=10
    # A false endpoint on a side landing, before the real broken staircase.
    # Cool violet lounge / elevator invites surrender, unlike golden shortcut.
    c.glow(x,y-166,245,'#9d75e7',.30*w,layer=16)
    tint(c,s,39,'#caa7ff',.72*w)
    # Side branch is physically joined to tread 39, rather than floating.
    bl,br,fr,fl=s.tread(39)
    la=(x-71,y-12);ra=(x+68,y-12)
    c.polygon([bl,br,ra,la],'#45405a','#a699c7',1.8,layer=26,opacity=w)
    c.line([bl,la,ra,br],'#b9a5de',2.1,layer=26.1,opacity=w*.75)
    c.polygon([la,ra,m.add(ra,(0,12)),m.add(la,(0,12))],'#272436','#655779',1.2,layer=26.2,opacity=w)
    tc=TransformCanvas(c,x,y,scale=.82,opacity=w,layer=30)
    tc.polygon([(-88,-15),(82,-15),(124,6),(-45,6)],'#514561','#a6a0c9',2,0)
    tc.polygon([(-45,6),(124,6),(124,20),(-45,20)],'#2b243d','#4c405e',1.5,.1)
    rr(tc,-80,-314,160,299,12,'#29243a','#c6a5e4',2.5,.2)
    gradient_rect(tc,-69,-267,138,242,'#16182d','#746a9c',24,.3)
    tc.line([(-68,-266),(-68,-27),(68,-27),(68,-266)],'#e9c4ff',3,layer=.4)
    tc.glow(0,-139,115,'#bd98ff',.19,layer=.41)
    # Moon and stars within the softly lit resting niche.
    tc.circle(33,-223,22,'#e9d4fc',layer=.5)
    tc.circle(41,-230,20,'#4c456f',layer=.51)
    for i in range(6):
        star(tc,-49+i*17,-185-(i%3)*22,3.6,'#f8e7ff',.52,.70)
    # Softly lit cushioned bench inside the doorway.
    rr(tc,-53,-104,106,60,10,'#9e83bc','#e9c6ee',2.1,.6)
    rr(tc,-59,-57,118,23,9,'#d8b8d9','#f4daf0',1.6,.61)
    rr(tc,-40,-102,42,38,8,'#eee2f1','#ad9bc7',1,.62)
    tc.line([(-45,-34),(-45,-21)],'#c6a9db',6,layer=.63)
    tc.line([(45,-34),(45,-21)],'#c6a9db',6,layer=.63)
    rr(tc,-71,-303,142,34,6,'#3a2853','#b69cf1',1.6,.7)
    tc.text(0,-285,'ENOUGH',26,'#f1ddff',layer=.71)
    tc.text(0,-151,'STOP HERE',19,'#d4c2e7',layer=.65)
    # Low luminous arrow points into the side alcove, never along real steps.
    tc.line([(0,-8),(-22,-8),(-22,-21)],'#d7b5f5',3.2,layer=.8)
    tc.line([(-33,-11),(-22,-21),(-11,-11)],'#d7b5f5',3.2,layer=.81)
def draw_summit(c,f,s):
    w=sm(f,996,1078)*(1-sm(f,1090,1106))
    if w<=.005:return
    x,y=s.foot(46,.45)
    c.glow(x+260,y-175,430,'#ffda93',.23*w,layer=-24)
    c.glow(x+185,y-39,250,'#ffe9bd',.19*w,layer=-23)
    for j in range(5):
        xx=x+30+j*105
        c.polygon([(xx-25,-700),(xx+35,-700),(xx+120,y),(xx-70,y)],'#ffdfab',opacity=.014*w,layer=-22)
    # Dust moves into warm light, distinct from temptation sparks.
    for i in range(18):
        u=(f*.004+i*.057)%1;xx=x+50+(i%6)*68+16*math.sin(f*.032+i)
        yy=y-300*u
        c.circle(xx,yy,1.5+(i%3)*.8,'#fff1c8',layer=-20,opacity=w*.45*math.sin(math.pi*u))
def gaze_pose(f,p):
    # No eyes added: the head/neck direction and open palm convey awareness.
    # All contact-critical and user-liked gait frames are bit-identical.
    w=max(env(f,5,13,22,29),env(f,105,119,130,134),env(f,455,477,506,530),env(f,649,659,666,674),env(f,812,821,830,840))
    if w<1e-8:return p
    p=deepcopy(p)
    p['head']=m.add(p['head'],(9*w,-6*w));p['neck']=m.add(p['neck'],(3.6*w,-1.8*w))
    # A passing refusal at the food stand: the foot cycle is not interrupted.
    g=env(f,469,483,495,512)
    if g>0:
        b=deepcopy(p);m.set_arm(b,'near',m.add(b['shoulder'],(89,48)),-1,m.add(b['shoulder'],(39,23)))
        p=m.blend_pose(p,b,.88*g)
    return p
