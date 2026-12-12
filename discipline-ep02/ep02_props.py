"""Episode 02: authored 2.5D prop geometry. No image textures or generated images.
Uses V1 Canvas, TransformCanvas, shape/debris/effect primitives, and pose anchors.
All states are deterministic and world-anchored, including random-access shards.
"""
import math
from canvas import TransformCanvas, mix
from props import rr, gradient_rect, star, heart, debris, draw_clock, draw_table, draw_effects, noise, ease, clamp, INK
from ep02_layout import origin

EVENTS={'door':(12,85,99),'tv':(102,149,184),'phone':(378,396,435),'burger':(432,480,528),'slot':(684,736,813),'drinks':(774,822,865),'bed':(858,888,947)}
PALETTES={'door':'#E8B66B','tv':'#44D7E4','phone':'#6BA9F2','burger':'#F4B773','slot':'#D8B44F','drinks':'#FFD581','bed':'#91B5E8'}
def box(c,x,y,w,h,col,edge=INK,r=5,l=0):
    rr(c,x,y,w,h,r,col,edge,2,l)
def text(c,x,y,s,size=18,col='#F7F4E8',l=2):
    c.text(x,y,s,size,col,layer=l,stroke='#222633',stroke_width=.5)
def poly(c,p,col,l=0,edge=INK,w=2):
    c.polygon(p,col,edge,w,l)
def line(c,p,col,w=2,l=1,op=1):
    c.line(p,col,w,l,op)
def light(c,x,y,r,col,op=.18,l=-2):
    c.glow(x,y,r,col,op,l)
def rect(c,x,y,w,h,col,l=0,edge=None):
    c.rect(x,y,w,h,col,edge,1.7,l)
def ellipse(c,x,y,rx,ry,col,l=0,edge=None):
    c.ellipse(x,y,rx,ry,col,edge,1.5,l)
def fade(t,a,b):
    return 1-ease((t-a)/max(1,b-a))
def part(c,x,y,t,vx=5,vy=-8,spin=.04,gravity=.45,end=36,l=1,scale=1):
    t=max(0,t)
    return TransformCanvas(c,x+vx*t,y+vy*t+gravity*t*t,angle=spin*t,scale=scale,opacity=fade(t,end-10,end),layer=l)
def flecks(c,f,hit,p,colors,n=10):
    debris(c,f,hit,p,colors,n,.75)
def arrow(c,x,y,up=True,col='#FFE6A9',s=1,l=2):
    d=-1 if up else 1
    line(c,[(x,y-d*12*s),(x,y+d*10*s),(x-7*s,y+d*3*s)],col,2.6*s,l)
    line(c,[(x,y+d*10*s),(x+7*s,y+d*3*s)],col,2.6*s,l)

def elevator(c,f):
    # Door geometry contains the exact V1-style palm contact (-77,-238).
    close=ease((f-76)/9)
    opened=ease((f-12)/12)*(1-close)
    poly(c,[(94,-425),(116,-414),(116,4),(94,17)],'#473B31')
    box(c,-110,-430,208,440,'#574A39',r=3)
    gradient_rect(c,-94,-402,176,395,'#463741','#BD914C',16,.12)
    poly(c,[(-91,-9),(80,-9),(60,-68),(-69,-68)],'#BFA16D',.3)
    for j in range(5):
        line(c,[(-83+j*32,-9),(-67+j*24,-67)],'#E8D09F',1.1,.4,.45)
    rect(c,-76,-381,143,10,'#FFE7BA',.5)
    line(c,[(-71,-368),(-71,-28)],'#E4C58D',3,.55)
    line(c,[(61,-368),(61,-28)],'#E4C58D',3,.55)
    # Two leaves slide into recesses, never pop or change identity.
    for side in (-1,1):
        w=88*(1-opened)
        if w>0.5:
            x=-94 if side==-1 else 82-w
            gradient_rect(c,x,-402,w,394,'#C1B58D','#71685B',14,.7)
            line(c,[(x+min(w-1,4),-393),(x+min(w-1,4),-19)],'#F3E1B1',1.7,.8)
            if w>15:line(c,[(x+w-4,-397),(x+w-4,-11)],'#51473F',2,.85)
    rect(c,-110,-430,208,25,'#A78654',1.1,INK)
    rect(c,-110,-405,16,414,'#8C7450',1.1,INK)
    rect(c,82,-405,16,414,'#8C7450',1.1,INK)
    box(c,-61,-427,113,18,'#171D26',r=3,l=1.3)
    text(c,-4,-418,'SKIP',14,'#FFE4A1',1.4)
    box(c,100,-258,18,55,'#353A42',r=3,l=1.1)
    c.circle(109,-245,4,'#5DF0CB',layer=1.3)
    arrow(c,109,-222,up=False,col='#FCE1A5',s=.5,l=1.4)
    if opened>.03:
        arrow(c,-6,-88,up=True,s=2,col='#FFEBB2',l=.6)
    poly(c,[(-113,-7),(96,0),(111,12),(91,20),(-119,8)],'#88744E',1.2)
    line(c,[(-111,-6),(95,2)],'#F0D8A5',2,1.4)

def shoe(c,col='#E5EEF4'):
    pts=[(-58,-3),(-57,-24),(-42,-34),(-26,-32),(-11,-17),(18,-14),(39,-7),(57,-5),(61,7),(54,16),(-53,16)]
    poly(c,pts,col)
    poly(c,[(-56,6),(59,4),(61,10),(53,19),(-55,19)],'#D7E1E9',.4)
    poly(c,[(-55,13),(55,12),(53,20),(-55,20)],'#576775',.5)
    poly(c,[(-50,-20),(-33,-29),(-19,-14),(-29,-2),(-52,-3)],'#2A788D',.6)
    poly(c,[(-18,-17),(5,-13),(26,-4),(8,1),(-15,-4)],'#F49A51',.7)
    for i in range(5):
        xx=-30+i*8;line(c,[(xx,-18+i*1.5),(xx+8,-7+i*.8)],'#F6FAF8',2.1,.9)
    for i in range(8):line(c,[(-45+i*12,16),(-40+i*12,16)],'#263647',1,.9)
    line(c,[(-49,-30),(-46,-21)],'#C0D7E0',2,1)
def shoe_box(c,opening=0):
    # The lid hinges open continuously; the white interior becomes visible.
    lift=17*opening
    if opening>.01:
        poly(c,[(-50,-30),(42,-26),(58,-37),(-37,-41)],'#FFF0D4',.12)
        poly(c,[(-47,-31),(9,-29),(27,-35),(-20,-39)],'#E7D7C8',.18)
    poly(c,[(-53,-29-lift),(43,-25-lift),(60,-38),(-38,-43)],'#E8A460',.25)
    poly(c,[(-53,-29),(43,-25),(43,8),(-53,4)],'#BE643F')
    poly(c,[(43,-25),(60,-38),(60,-6),(43,8)],'#854E3C')
    rect(c,-40,-15,29,12,'#F3EDE1',.5)
    line(c,[(-36,-10),(-16,-10)],'#514742',1.2,.6)
def gear_cabinet(c,f,broken=False):
    poly(c,[(119,-338),(136,-351),(136,-139),(119,-120)],'#253947')
    box(c,-130,-351,251,229,'#283948',r=5)
    gradient_rect(c,-120,-340,231,205,'#2B687C','#172E43',12,.2)
    for x in (-120,108):line(c,[(x,-338),(x,-136)],'#56DFEB',4,.4)
    rect(c,-118,-216,228,8,'#87D6DE',.5)
    rect(c,-118,-154,228,6,'#547F8C',.5)
    text(c,-3,-326,'NEW GEAR',19,'#E5FAFF',1)
    # Layered display plinth, shoe reflections and moving highlights.
    ellipse(c,1,-225,90,12,'#1B2732',.6)
    ellipse(c,1,-230,81,8,'#638998',.65)
    swing=math.sin(f*.075)*.08
    if not broken:
        shoe(TransformCanvas(c,-38,-248,angle=-.12+swing,scale=.89,layer=.9))
    shoe(TransformCanvas(c,43,-277,angle=.09-swing,scale=.78,layer=.82))
    line(c,[(-111,-204),(-97,-204),(-97,-187),(-111,-187),(-111,-204)],'#C2F7F8',2,1)
    c.circle(-101,-196,6,'#F6AE5D',layer=1.2)
    text(c,12,-182,'UPGRADE',15,'#A9D9E4',1.2)
    if broken:
        line(c,[(-100,-194),(-72,-244),(-17,-271),(40,-322)],'#D8F7FA',1.8,2)
        line(c,[(-72,-244),(-113,-260)],'#D8F7FA',1.4,2)
    else:
        xx=-105+(f%48)/48*180
        c.polygon([(xx,-339),(xx+15,-339),(xx+57,-137),(xx+48,-137)],'#DAFAFF',layer=.93,opacity=.09)
def gear_base(c):
    poly(c,[(-131,-104),(116,-92),(138,-105),(-108,-119)],'#71848C')
    poly(c,[(-131,-104),(116,-92),(116,15),(-131,1)],'#3D4F5C')
    poly(c,[(116,-92),(138,-105),(138,-2),(116,15)],'#243342')
    for x in (-120,-36,49):
        box(c,x,-90,66,78,'#334553',r=3,l=.4)
        line(c,[(x+8,-82),(x+57,-80)],'#657C89',1.5,.6)
    line(c,[(-128,-100),(114,-89)],'#5DE5E8',2,.7)

def planner(c,f,broken=False):
    # The left border at -54,-153 and lower brace -54,-78 receive strikes.
    poly(c,[(-12,-51),(11,-51),(20,6),(-20,6)],'#455D78')
    poly(c,[(-65,-83),(-46,-83),(-24,4),(-43,4)],'#435B73')
    poly(c,[(-83,-277),(80,-282),(88,-54),(-71,-50)],'#2C3C53')
    box(c,-77,-270,153,208,'#C4D9EE',r=5,l=.2)
    rect(c,-72,-265,142,36,'#447FC4',.35)
    text(c,-1,-248,'PERFECT PLAN',13,'#F7FCFF',.5)
    for i in range(3):
        for j in range(4):
            xx=-65+j*32;yy=-219+i*23
            box(c,xx,yy,26,18,'#E5EDF5','#91AEC8',2,.4)
            if (i*4+j+int(f/5))%4==0:
                line(c,[(xx+5,yy+10),(xx+11,yy+14),(xx+20,yy+4)],'#38A68F',2,.6)
    for j,col in enumerate(('#57C9B7','#F0C265','#7B9BE2')):
        box(c,-65,-142+j*20,123,15,col,'#8A9DAE',2,.5)
        line(c,[(-59,-135+j*20),(13+((f//3+j)%3)*10,-135+j*20)],'#ECF4F5',1.8,.65)
    ellipse(c,53,-176,9,9,'#F0F5F6',.7,'#507BBD')
    line(c,[(53,-176),(53+7*math.cos(f*.12),-176+7*math.sin(f*.12))],'#447DC2',1.8,.8)
    if broken:
        line(c,[(-54,-153),(-19,-185),(18,-163),(54,-212)],'#F6FCFF',2,1.5)
        line(c,[(-19,-185),(-62,-224)],'#678DB9',1.2,1.6)
def task_card(c,i):
    box(c,-21,-12,42,24,['#78C9BC','#E7BC69','#84A3DA'][i%3],r=2)
    line(c,[(-15,-4),(12,-4)],'#F2F6F3',1.7,.4)
    line(c,[(-15,3),(5,3)],'#F2F6F3',1.7,.4)
def footrest(c):
    poly(c,[(-45,-17),(37,-19),(53,-32),(-29,-33)],'#E1A77B')
    box(c,-48,-19,86,28,'#B87B57',r=8)
    poly(c,[(38,-19),(53,-32),(53,-2),(38,9)],'#8B5C45')
    for x in (-39,28):line(c,[(x,7),(x-4,25)],'#715341',7,.4)
    line(c,[(-39,-12),(30,-12)],'#F1D0AB',1.5,.5)
def cushion(c):
    box(c,-30,-24,60,48,'#E9CCA4',r=10)
    line(c,[(-21,-18),(-13,-7),(-18,9)],'#B59778',1.3,.5)
    line(c,[(19,-15),(12,-6),(20,12)],'#B59778',1.2,.5)
def chair(c):
    # Seat base (-74,0) is reinforced, rather than kicking through upholstery.
    poly(c,[(-60,-210),(65,-221),(86,-204),(87,-58),(63,-48),(-60,-61)],'#95634D')
    box(c,-70,-219,139,157,'#C08460',r=19,l=.1)
    gradient_rect(c,-60,-208,117,114,'#E1AE83','#BA7959',13,.2)
    line(c,[(-52,-197),(-52,-113)],'#EFD0AE',1.5,.3)
    for i in range(3):
        c.circle(-34+i*35,-155,3,'#98644D',layer=.35)
    poly(c,[(-84,-72),(70,-80),(102,-43),(-59,-33)],'#E5B58C',.5)
    box(c,-83,-48,172,45,'#A36A4F',r=9,l=.6)
    poly(c,[(89,-48),(106,-64),(106,-18),(89,-3)],'#6E473D',.7)
    box(c,-91,-110,39,80,'#C99570',r=11,l=.8)
    box(c,61,-115,37,79,'#C99570',r=11,l=.8)
    line(c,[(-76,-42),(81,-42)],'#E8BD93',2,.9)
    line(c,[(-74,-5),(-78,12)],'#65463A',10,1)
    line(c,[(72,-5),(78,11)],'#65463A',10,1)
def lamp(c):
    ellipse(c,0,0,31,7,'#614E40',.1,INK)
    line(c,[(0,-2),(0,-219)],'#A38B6A',5,.2)
    poly(c,[(-30,-252),(30,-252),(43,-213),(-43,-213)],'#EDC78A',.5)
    line(c,[(-36,-217),(36,-217)],'#FFF0C3',2,.7)
    light(c,0,-197,108,'#FFC77B',.23,-.1)
def progress_machine(c,f,broken=False):
    poly(c,[(79,-338),(111,-350),(113,3),(85,18)],'#601B32')
    box(c,-92,-345,176,360,'#A83048',r=5)
    box(c,-99,-368,191,35,'#B88E3E',r=5,l=.4)
    line(c,[(-90,-362),(82,-362)],'#F5D688',2,.6)
    text(c,-2,-349,'INSTANT',18,'#FFF0B8',.8)
    box(c,-76,-326,151,101,'#243747',r=5,l=.7)
    progress=(f-684)%42/41 if not broken else .04
    text(c,0,-300,str(round(100*progress))+'%',32,'#6FF4DC' if not broken else '#F8928C',1.1)
    box(c,-66,-276,130,13,'#131B28',r=3,l=.95)
    if progress>.015:box(c,-64,-274,126*progress,9,'#55DCC7','#55DCC7',2,1)
    for i in range(8):
        c.circle(-65+i*18,-243,3.3,'#EBD075' if (i+f//4)%3 else '#805F38',layer=1)
    box(c,-70,-213,140,68,'#71374A',r=4,l=.6)
    for i,x in enumerate((-41,41)):
        a=(f*.1 if not broken else 736*.1+ease((f-736)/8)*.6)*(-1 if i else 1)
        c.circle(x,-181,20,'#C29A52','#684D34',2,.8)
        for j in range(8):
            th=a+j*math.tau/8
            line(c,[(x+13*math.cos(th),-181+13*math.sin(th)),(x+23*math.cos(th),-181+23*math.sin(th))],'#DCC17A',6,1)
        c.circle(x,-181,7,'#5B4850',layer=1.2)
    box(c,-73,-138,143,44,'#291F2C',r=3,l=.8)
    line(c,[(-67,-125),(60,-125)],'#AE8848',3,1)
    poly(c,[(-72,-106),(71,-106),(83,-89),(-72,-89)],'#CA9D4C',1.1)
    box(c,-74,-61,148,41,'#6F2337',r=4,l=.6)
    text(c,0,-40,'CHECK',16,'#F6DEA0',.85)
    c.circle(62,-42,4,'#E8AF55',layer=1)
def check_ticket(c,i):
    box(c,-17,-11,34,22,'#F1D18A','#80643A',3)
    line(c,[(-9,-1),(-3,4),(9,-5)],'#5A927B',2.6,.4)
    line(c,[(-13,7),(12,7)],'#C6A260',1,.5)
def reward_table(c):
    # Original V1 tabletop and pedestal, with a visible reinforced side
    # support passing through the first kick anchor (-84,-145).
    draw_table(c)
    for sign in (-1,1):
        pts=[(sign*84,-180),(sign*84,-121),(sign*53,-44),(sign*27,-5)]
        line(c,pts,'#2B2530',13,.25)
        line(c,pts,'#967042',7,.26)
        line(c,[(sign*84-2,-177),(sign*84-2,-123)],'#D8B16E',2,.27)
    c.circle(-84,-145,5,'#E3C37C','#5C4231',1.3,.29)
def trophy(c):
    # Cup, two handles, inset and plinth, all independently shaded.
    ellipse(c,-32,-69,19,23,'#D7AA4B',0,INK)
    ellipse(c,-32,-69,11,15,'#37282D',.1,INK)
    ellipse(c,32,-69,19,23,'#D7AA4B',0,INK)
    ellipse(c,32,-69,11,15,'#37282D',.1,INK)
    poly(c,[(-31,-97),(31,-97),(25,-64),(15,-46),(0,-41),(-15,-46),(-25,-64)],'#EAC469',.3)
    poly(c,[(-24,-92),(-15,-91),(-12,-60),(-2,-48),(-16,-52),(-22,-65)],'#FFF0B1',.5,None,0)
    ellipse(c,0,-97,32,7,'#FFE8A0',.6,'#AC813C')
    rect(c,-8,-43,16,27,'#C19A43',.8,INK)
    ellipse(c,0,-15,26,6,'#DEB85E',.8,INK)
    box(c,-32,-15,64,20,'#563A32',r=3,l=1)
    box(c,-20,-10,40,11,'#E8C36A',r=2,l=1.2)
    star(c,0,-70,11,'#FFF1BE',1.2,.9)
def gift(c):
    box(c,-31,-42,63,45,'#BD3857',r=3)
    box(c,-36,-49,73,13,'#DD5570',r=2,l=.5)
    rect(c,-5,-47,12,49,'#F4D18A',.7)
    ellipse(c,-13,-52,14,8,'#F1C46F',.8,INK)
    ellipse(c,15,-52,14,8,'#F1C46F',.8,INK)
    c.circle(0,-52,5,'#F9D890',layer=.9)
def medal(c):
    poly(c,[(-17,-77),(0,-39),(19,-77),(9,-79),(0,-55),(-8,-79)],'#AC405E')
    c.circle(0,-29,21,'#D5AB4D','#775837',2,.4)
    c.circle(0,-29,15,'#F1CF76','#C59F4A',1.5,.6)
    star(c,0,-29,9,'#FFF0AE',.8,1)
def calendar(c,f):
    poly(c,[(-135,-4),(-106,-186),(108,-186),(136,-4)],'#3F526B')
    poly(c,[(-135,-4),(-120,7),(144,7),(136,-4)],'#647D95')
    box(c,-141,-231,258,195,'#C3D4E6',r=7)
    for i in range(3):rect(c,-133+i*2,-38+i*3,241-i*4,7,'#9DAFC4',.3+i*.05)
    box(c,-136,-227,249,184,'#ECF0F5',r=5,l=.4)
    rect(c,-136,-227,249,49,'#607DA9',.5)
    text(c,-12,-203,'TOMORROW',25,'#FFFFFF',.7)
    for x in (-111,-44,25,92):
        line(c,[(x,-239),(x,-221)],'#35475F',7,.85)
        line(c,[(x-1,-240),(x-1,-223)],'#B9CFE4',3,.9)
    day=(f-858)//9%9+1
    phase=(f-858)%9/9
    text(c,-12,-116,'0'+str(day),56,'#3E5679',.8)
    text(c,-12,-66,'START',15,'#6382A1',.85)
    fold=math.sin(math.pi*phase)*27
    if fold>.1:poly(c,[(-130,-44),(106,-44),(106-fold*.6,-44-fold),(-130+fold*.3,-44-fold)],'#C4D4E3',.95,'#8FA6BD',1.2)
def calendar_stand(c):
    poly(c,[(-46,-96),(45,-94),(60,0),(-55,3)],'#53657B')
    poly(c,[(-46,-96),(45,-94),(56,-107),(-35,-109)],'#8E9EAC')
    box(c,-43,-86,84,35,'#4B5B70',r=3,l=.4)
    line(c,[(-32,-74),(30,-74)],'#AEBFD0',1.5,.6)
    line(c,[(-51,1),(-46,12)],'#303A4A',9,.6)

def draw_props(canvas,f,stage,anchors):
    f=int(f)
    for name,(appear,hit,end) in EVENTS.items():
        if not appear<=f<=end:continue
        x,y=origin(stage,name)
        alpha=ease((f-appear)/5)
        d=f-hit
        base=TransformCanvas(canvas,x,y,opacity=alpha,layer=40)
        tint=PALETTES[name]
        # Local glow spills onto treads, retaining V1's dark background.
        last={'door':85,'tv':149,'phone':420,'burger':492,'slot':762,'drinks':834,'bed':906}[name]
        a=alpha*fade(f,last,last+10)
        light(canvas,x,y-115,205,tint,.15*a,37)
        light(canvas,x+12,y+8,139,tint,.14*a,38)
        if f-appear<11:
            light(canvas,x,y-150,175,'#A24BC6',.23*math.sin(math.pi*clamp((f-appear)/11)),36)
        if name=='door':
            q=max(0,f-87)
            elevator(TransformCanvas(base,q*1.8,.42*q*q,angle=q*.013,opacity=fade(q,1,12)),f)
        elif name=='tv':
            t=max(0,d)
            # Case, box, plinth and loose shoe separate after first impact.
            cab=part(base,0,0,t,5,-9,-.031,.38,35)
            gear_cabinet(cab,f,d>0)
            gear_base(part(base,0,0,max(0,d-4),7,-2,.04,.58,37))
            shoe_box(part(base,38,-110,t,8,-10,.12,.42,35,l=3),ease((f-108)/12))
            if d>0:
                shoe(TransformCanvas(part(base,-38,-248,t,10,-14,.11,.4,34,l=3,scale=.89),angle=-.12+math.sin(149*.075)*.08))
                flecks(base,f,hit,(-101,-194),['#B1E7E9','#71848F','#E5B27C'],10)
        elif name=='phone':
            t=max(0,f-420)
            recoil=sum(.045*math.sin((f-h)*1.1)*math.exp(-(f-h)/4) for h in (396,408) if f>=h and f-h<12)
            planner(TransformCanvas(base,t*11,-t*10+.64*t*t,angle=t*.09+recoil,opacity=fade(t,9,15)),f,d>=0)
            for h in (396,408,420):
                q=f-h
                if 0<=q<18:
                    for i in range(4):
                        task_card(part(base,-35+i*19,-170-i*16,q,3+i*2,-7-i,.12*(1 if i%2 else -1),.45,18,l=4),i)
                    flecks(base,f,h,(-54,-153 if h<420 else -78),['#B6DDF1','#5BCBB5','#D9BC69'],6)
        elif name=='burger':
            # Footrest is placed on the preceding contact; chair remains
            # intact until the second kick. Distinct object identities.
            footrest(part(base,-112,-79,max(0,d),7,-6,.10,.48,38,l=3))
            t=max(0,f-492)
            chair(part(base,-9,0,t,7,-5,.046,.52,35,l=1,scale=.88))
            cushion(part(base,-7,-123,t,9,-10,-.08,.40,33,l=2,scale=.88))
            lamp(part(base,97,-4,t,4,-2,.042,.35,36,l=-.1,scale=.78))
            if d>0:flecks(base,f,hit,(-74,-96),['#F2C595','#B17B5E'],6)
        elif name=='slot':
            launch=max(0,f-762)
            recoil=sum(.065*math.sin((f-h)*.8)*math.exp(-(f-h)/5) for h in (736,750) if f>=h and f-h<14)
            progress_machine(TransformCanvas(base,launch*6,-launch*3+.50*launch*launch,angle=launch*.04+recoil,opacity=fade(launch,31,44)),f,d>=0)
            # Small cards visibly print before the first punch.
            if d<0:
                p=((f-684)%25)/25
                check_ticket(TransformCanvas(base,5,-118+p*30,scale=.78,opacity=ease(p*4)*fade(p,.8,1),layer=3),0)
            for i in range(24):
                delay=int(noise(i+97)*7)+(14 if i>=15 else 0)
                t=d-delay
                if 0<=t<=49:
                    theta=-math.pi*.88+noise(i+63)*math.pi*.95
                    v=7+noise(i+50)*13
                    check_ticket(part(base,0,-125,t,math.cos(theta)*v,math.sin(theta)*v,(noise(i+4)-.5)*.35,.33,49,l=4,scale=.65+.25*noise(i)),i)
        elif name=='drinks':
            t=max(0,d)
            td=max(0,f-834)
            wobble=.07*math.sin(math.pi*clamp(t/12))*math.sin(t*.7) if 0<t<12 else 0
            reward_table(TransformCanvas(part(base,0,0,td,8,-4,.08,.67,31),angle=wobble))
            trophy(part(base,-30,-198,t,6,-10,-.055,.48,32,l=2))
            gift(part(base,59,-191,t,10,-8,.11,.46,32,l=1))
            medal(part(base,-86,-181,td,5,-13,.08,.41,30,l=2))
            for i in range(15):
                q=(f-774+i*5)%35
                xx=-105+noise(i+19)*210+math.sin(q*.11+i)*14
                yy=-352+q*4.6
                if d>0:xx+=d*(i%3+2);yy+=d*d*.22
                p=TransformCanvas(base,xx,yy,angle=q*.12+i,opacity=.7*fade(max(0,d),10,30),layer=3)
                rect(p,-2,-5,4,10,['#E9C36B','#D76F91','#FFF1BC'][i%3],0)
        elif name=='bed':
            t=max(0,d)
            calendar(part(base,0,-16,t,6,-19,-.043,.42,52),f)
            td=max(0,f-906)
            calendar_stand(part(base,-100,7,td,11,-2,.08,.7,38,l=1))
            for i in range(4):
                if t>0:task_card(part(base,-32+i*24,-130,t,6+i*2,-11-i,.09*(i-1.5),.33,35,l=3,scale=1.05),i)
    # One persistent V1 alarm-clock asset. Mount and release are continuous.
    if 858<=f<=975:
        anchor=anchors.get('clock')
        if anchor is not None:
            x,y=anchor;angle=anchors.get('clock_angle',0)
            alpha=anchors.get('clock_opacity',fade(f,963,975))
        else:
            bx,by=origin(stage,'bed')
            mount=(bx-97,by-116)
            if f<888:
                x,y=mount;angle=math.sin(f*.5)*.018;alpha=ease((f-858)/5)
            elif f<918:
                p=ease((f-888)/30);hand=anchors['hero_hands']['near']
                x=mount[0]*(1-p)+hand[0]*p;y=mount[1]*(1-p)+hand[1]*p-95*math.sin(math.pi*p)
                angle=-(f-888)*.065;alpha=1
            else:return
        draw_clock(TransformCanvas(canvas,x,y,angle=angle,opacity=alpha,layer=82),f<924,f)
    # Social invitations: two concise bubbles, gone before crowd grappling.
    for i,p in enumerate(anchors.get('npc_poses',[])[:2]):
        a=ease((f-177-i*25)/8)*fade(f,226+i*5,248+i*3)
        if a<=.002:continue
        x,y=p['head'];bubble=TransformCanvas(canvas,x+38,y-60,opacity=a,layer=138,scale=.86)
        box(bubble,-43,-16,86,33,'#713F65','#D39BBF',9)
        poly(bubble,[(-20,16),(-10,16),(-21,28)],'#713F65',.1,'#D39BBF',1.4)
        text(bubble,0,0,'STAY',15,'#FFF0F4',.6)
