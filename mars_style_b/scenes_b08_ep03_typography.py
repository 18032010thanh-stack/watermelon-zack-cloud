"""B08 EP03-matched typography pass, preserving B07 seated proportions 2D/2.5D scene graph across all 33 beats.
The camera is orthographic; every visible asset is a planar colored mesh.
No raster input, external images, simulation, or source-video frame is used.
Run renders on GitHub Actions only.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vector_core_b03 import *
SPEC=json.loads((ROOT/"mars_style_b/timeline_b.json").read_text())
shots=SPEC["shots"]
def local(f,lo,hi):return clamp((f-lo)/max(1,hi-lo))
def header(d,year,detail="",accent=WHITE,brand=False):
    if brand:
        d.line(56,110,75,91,2.4,WHITE);d.poly([(75,91),(72,100),(66,95)],WHITE);d.label("FCM",101,101,19)
    w=max(158,min(566,len(year)*13+42));d.rect(360-w/2,94,w,43,C("090D16"));d.label(year,360,116,25,accent)
    if detail:d.label(detail,360,158,min(18,620/max(1,len(detail))*1.35),C("DADCE0"))
def ground(d,seam):
    d.grad(0,seam,720,max(1,1280-seam),FLOOR_TOP,FLOOR_TOP,FLOOR_BOTTOM,FLOOR_BOTTOM)
    for k in range(1,5):
        yy=seam+5+k*k*7
        d.line(0,yy,720,yy,.65,mix(FLOOR_TOP,FLOOR_BOTTOM,k/5))
    d.line(0,seam,720,seam,1.1,C("45434A"))
def mapped_draw(d,w,seam,zoom=1,shift=0,cx=360,fade=.51):
    m=Draw()
    transform_parts(m,w,lambda x,y:(360+(x-cx)*zoom,seam+(y-754)*zoom+shift))
    reflection(d,m,seam+shift,fade)
    transform_parts(d,m,lambda x,y:(x,y))
    return m
def outlined(d,pts,width,col=WHITE):
    for a,b in zip(pts,pts[1:]):
        d.line(*a,*b,width+1.4,C("0A0D15"));d.disk(*b,(width+1.4)/2,C("0A0D15"),16)
    for a,b in zip(pts,pts[1:]):
        d.line(*a,*b,width,col);d.disk(*b,width/2,col,16)
def pose_side(d,x,y,h,phase=0,mode="typing"):
    # y is ground. All control points are explicit; chair and keyboard share targets.
    hip=(x,y-h*.25);sh=(x+3,y-h*.62);head=(x+9,y-h*.79)
    knee=(x+h*.24,y-h*.20);foot=(x+h*.27,y-3)
    outlined(d,[hip,knee,foot,(foot[0]+h*.07,y-3)],h*.038)
    outlined(d,[(hip[0]-5,hip[1]+1),(knee[0]-9,knee[1]+5),(foot[0]-12,foot[1]),(foot[0]-5,foot[1])],h*.032,C("C6CBD1"))
    outlined(d,[hip,(x+1,y-h*.42),sh,head],h*.041)
    if mode=="typing":
        target=(x+h*.54,y-h*.35+sin(phase)*1.8)
        target2=(x+h*.49,y-h*.32+cos(phase)*1.8)
        outlined(d,[sh,(x+h*.18,y-h*.44),target2],h*.025,C("C6CBD1"))
        outlined(d,[sh,(x+h*.20,y-h*.49),target],h*.036)
    else:outlined(d,[sh,(x+h*.20,y-h*.63),(x+h*.44,y-h*.71)],h*.030)
    d.disk(*head,h*.083+1.6,C("0A0D15"),44);d.disk(*head,h*.083,WHITE,44)
def station(d,x,y,h,phase,kind="blastar",child=False,gesture=0):
    # Side-on office furniture: keyboard plane and hand targets coincide.
    s=h/160;dx=lambda v:x+v*s;dy=lambda v:y+v*s
    wood=C("6B5040");leg=C("555C67");beige=C("C3BBA5")
    # chair and steel desk
    d.rect(dx(-27),dy(-39),51*s,6*s,C("454953"))
    d.rect(dx(-31),dy(-94),8*s,62*s,C("3D414B"))
    d.line(dx(-17),dy(-33),dx(-17),y,3*s,leg);d.line(dx(13),dy(-33),dx(13),y,3*s,leg)
    # Bring desk and keyboard nearer; chair and hips stay at their original contact points.
    dx=lambda v:x+(v-20)*s
    d.rect(dx(41),dy(-50),157*s,7*s,wood)
    d.poly([(dx(41),dy(-50)),(dx(48),dy(-57)),(dx(205),dy(-57)),(dx(198),dy(-50))],C("927765"))
    for xx in (113,184):d.rect(dx(xx),dy(-43),5*s,43*s,leg)
    d.rect(dx(149),dy(-43),34*s,39*s,C("494D55"))
    for j in range(3):
        d.line(dx(151),dy(-39+j*12),dx(180),dy(-39+j*12),.8*s,C("242832"))
        d.rect(dx(161),dy(-34+j*12),10*s,2*s,C("999997"))
    # CRT housing, inset display on left-facing side and side shade.
    d.poly([(dx(113),dy(-136)),(dx(181),dy(-135)),(dx(199),dy(-117)),(dx(197),dy(-65)),(dx(110),dy(-65))],C("929181"))
    d.grad(dx(110),dy(-137),66*s,65*s,beige,C("A09F91"),C("797D74"),C("B3B09D"))
    d.rect(dx(115),dy(-130),48*s,45*s,C("21262A"))
    d.grad(dx(119),dy(-126),40*s,37*s,C("112A23"),C("0A181A"),C("0A1619"),C("153A2B"))
    if kind=="blastar":
        for j in range(10):
            q=(j*17.3)%31;v=(j*9.1)%23;d.rect(dx(122+q),dy(-122+v),.8*s,.8*s,C("83C592"))
        sx=dx(138+7*sin(phase*.10));sy=dy(-107)
        d.poly([(sx,sy-6*s),(sx-4*s,sy+5*s),(sx,sy+2*s),(sx+4*s,sy+5*s)],C("8EF5A9"))
        d.rect(sx-.5*s,sy+7*s,1*s,4*s,C("D6F2B1"))
    elif kind=="zip":
        for j in range(4):
            xx=dx(123+10*j);d.line(xx,dy(-123),xx,dy(-92),.75*s,C("65A988"))
            yy=dy(-122+8*j);d.line(dx(120),yy,dx(158),yy,.75*s,C("659D84"))
        d.disk(dx(145),dy(-112),2.2*s,C("DDB36A"),12)
    else:
        for j in range(5):d.rect(dx(122),dy(-123+6*j),(17+(j%3)*7)*s,1.5*s,C("69A9D8"))
    for j in range(4):d.rect(dx(180+j*3),dy(-120),1.0*s,18*s,C("535B57"))
    d.rect(dx(161),dy(-78),3*s,2*s,C("89BC7F"))
    d.rect(dx(128),dy(-65),19*s,8*s,C("797C72"))
    d.rect(dx(121),dy(-58),43*s,2*s,beige)
    # actual angled keyboard at the hand targets, not a remote floating prop
    d.poly([(dx(55),dy(-56)),(dx(99),dy(-56)),(dx(106),dy(-50)),(dx(51),dy(-50))],C("BBB4A5"))
    for row in range(3):
        for k in range(9):d.rect(dx(55+k*4.6),dy(-55+row*1.7),3.3*s,1.0*s,C("696C69"))
    pose_side(d,x,y,h,phase,"typing",gesture)
def roadster(d,x,y,w,phase):
    # Hand-authored profile, continuous fenders, shaded side panels and tire arches.
    h=w*.31;X=lambda a:x+a*w;Y=lambda a:y+a*h
    outline=[(0,-.20),(.025,-.43),(.09,-.51),(.28,-.59),(.36,-.79),(.56,-.85),(.69,-.61),(.87,-.57),(.97,-.45),(1,-.25),(.95,-.12),(.08,-.12)]
    # Convex strip tessellation between sampled silhouette and rocker panel.
    for (ax,ay),(bx,by) in zip(outline[:10],outline[1:11]):
        p=[(X(ax),Y(ay)),(X(bx),Y(by)),(X(bx),Y(-.13)),(X(ax),Y(-.13))]
        d.tri((p[0],p[1],p[2]),(C("BD3D3B"),C("C64742"),C("681C22")));d.tri((p[0],p[2],p[3]),(C("BD3D3B"),C("681C22"),C("681C22")))
    d.poly([(X(.37),Y(-.76)),(X(.55),Y(-.82)),(X(.65),Y(-.60)),(X(.31),Y(-.60))],C("263543"))
    d.line(X(.37),Y(-.76),X(.31),Y(-.60),2,C("CFD3D7"))
    d.line(X(.55),Y(-.82),X(.65),Y(-.60),2,C("858D96"))
    d.line(X(.15),Y(-.47),X(.89),Y(-.47),1.5,C("DB6051"))
    d.line(X(.37),Y(-.57),X(.34),Y(-.23),1,C("612027"));d.line(X(.64),Y(-.58),X(.67),Y(-.23),1,C("612027"))
    d.rect(X(.57),Y(-.51),w*.055,2,C("C78B80"));d.rect(X(.035),Y(-.38),w*.065,4,C("DDDFD3"));d.rect(X(.93),Y(-.36),w*.045,4,C("D3574B"))
    for a in (.21,.80):
        xx=X(a);r=w*.095;yy=y-r
        d.disk(xx,yy,r+3,C("331820"),48);d.disk(xx,yy,r,C("141820"),48);d.disk(xx,yy,r*.67,C("757D87"),40);d.disk(xx,yy,r*.48,C("303640"),36)
        for i in range(5):
            t=i*2*pi/5+phase;d.line(xx,yy,xx+r*.56*cos(t),yy+r*.56*sin(t),2.0,C("B1B5BB"))
        d.disk(xx,yy,r*.14,C("D4D7D9"),20)
def equipment(d):
    for x,y,w,h,c in [(94,721,44,26,C("746140")),(131,707,38,42,C("444C52")),(189,731,31,19,C("806746")),(241,723,36,28,C("4D575A")),(451,711,36,40,RED),(493,718,35,33,C("555C61")),(562,728,36,24,C("393D46"))]:
        box_prop(d,x,y,w,h,c);d.line(x+4,y+h*.48,x+w-3,y+h*.48,1,C("252A31"))
        if x>430:d.rect(x+5,y+7,3,3,C("BCA57C"))
    # hoses, toolbox, safety fence
    for x in (70,275,614,653):
        d.line(x,699,x,754,1.4,C("676D72"));d.line(x,699,x+27,699,1.2,C("535B64"));d.line(x,715,x+27,715,.8,C("414751"))
    d.rect(438,742,52,9,C("582D2D"));d.line(447,741,478,741,1.4,C("9D8072"))
def yard(d,f,seam=754,zoom=1,shift=0):
    sky(d,f,zoom,shift);ground(d,seam)
def plume(d,x,nozzle_y,ground_y,elapsed,width=1):
    # Layered geometry with feathered cross-section; no volume simulation.
    length=max(0,ground_y-nozzle_y);t=max(0,elapsed)
    if length>14:
        n=44
        def at(u):
            yy=nozzle_y+length*u
            xx=x+sin(u*7.7+t*.4)*(5+12*u)*width*u
            w=(8+35*u)*(1+.08*sin(u*36+t))*width
            return xx,yy,w
        for j in range(n):
            u=j/n;v=(j+1)/n
            x1,y1,w1=at(u);x2,y2,w2=at(v)
            core=mix(C("E3E3E1"),C("656A73"),u*.50)
            edge=mix(C("747780"),C("313640"),u*.72)
            for a,b in [(-1,-.4),(-.4,.4),(.4,1)]:
                ca=edge if abs(a)>.8 else core;cb=edge if abs(b)>.8 else core
                p=[(x1+w1*a/2,y1),(x1+w1*b/2,y1),(x2+w2*b/2,y2),(x2+w2*a/2,y2)]
                d.tri((p[0],p[1],p[2]),(ca,cb,cb));d.tri((p[0],p[2],p[3]),(ca,cb,ca))
    # nozzle fire never extends through the ground
    L=max(8,min((65+12*sin(t*21))*width,max(8,length-3)));w=15*width
    d.poly([(x-w*.5,nozzle_y),(x+w*.5,nozzle_y),(x+w*.32,nozzle_y+L*.43),(x,nozzle_y+L),(x-w*.32,nozzle_y+L*.43)],C("E77D30"))
    d.poly([(x-w*.28,nozzle_y),(x+w*.28,nozzle_y),(x+w*.18,nozzle_y+L*.55),(x,nozzle_y+L*.83),(x-w*.18,nozzle_y+L*.55)],C("FFF2B5"))
    d.poly([(x-w*.13,nozzle_y),(x+w*.13,nozzle_y),(x,nozzle_y+L*.48)],WHITE)
def vapor(d,x,y,t,scale=1):
    if t<=0:return
    for i in range(11):
        age=t-i*.065
        if age<=0:continue
        sg=-1 if i%2 else 1
        xx=x+sg*(8+i*7+min(age,3)*20)*scale;yy=y-(7+min(age,2)*4+(i%3)*4)*scale
        rr=(14+min(2.7,age)*9)*scale
        d.soft(xx,yy,rr*1.6,rr*.68,C("85868A"),C("363A43"),n=36,seed=100+i)
def boom(d,x,y,t,s=1):
    if t<=0:return
    rr=(14+54*ease(t/.65))*s
    d.soft(x,y,rr,rr*.78,mix(C("FFF7D9"),C("8C4F31"),clamp(t)),C("493A36"),n=48,seed=19)
    if t<.34:
        d.disk(x,y,rr*.30,C("FFF2BD"),48)
        for i in range(16):
            a=2*pi*i/16;dx=rr*(.7+t*3)*cos(a);dy=rr*(.7+t*3)*sin(a)
            d.line(x+dx*.7,y+dy*.7,x+dx,y+dy,1.8,C("DC9A52"))
def booster(d,x,base,h,legs=0,heavy=False,cone=False,steel_ship=False):
    w=h*(.086 if not steel_ship else .15)
    nose=h*(.18 if cone or steel_ship else .05)
    top=base-h
    stops=[(0,C("808791")),(.18,C("B5BAC1")),(.43,C("F1F2F2")),(.72,C("D0D4D9")),(1,C("9097A0"))]
    if steel_ship:stops=[(0,C("555C67")),(.20,C("8E99A3")),(.43,C("D6DADF")),(.71,C("A1A9B3")),(1,C("626C78"))]
    for (u,ca),(v,cb) in zip(stops,stops[1:]):
        xx=x-w/2+u*w;ww=(v-u)*w
        d.grad(xx,top+nose,ww,h-nose-8,ca,cb,cb,ca)
        for k in (1,2,3,4):
            yy=top+nose+(h-nose)*k/5;d.rect(xx,yy,ww,.9,mix(ca,C("474E59"),.35))
    for i in range(12):
        u=i/12;v=(i+1)/12
        r1=w*.5*(sin(pi*u/2)**.7 if cone or steel_ship else .90+.1*u)
        r2=w*.5*(sin(pi*v/2)**.7 if cone or steel_ship else .90+.1*v)
        d.poly([(x-r1,top+nose*u),(x+r1,top+nose*u),(x+r2,top+nose*v),(x-r2,top+nose*v)],mix(C("C9CDD2"),C("F5F6F6"),u*.12))
    if not steel_ship:
        d.rect(x-w/2,top+h*.19,w,h*.043,C("1B2029"));d.rect(x-w/2,base-h*.12,w,5,C("252A34"))
        for sg in (-1,1):
            d.rect(x+sg*w*.52-4,top+h*.13,8,12,C("272C36"))
    else:
        for sg in (-1,1):
            d.poly([(x+sg*w*.48,top+h*.23),(x+sg*w*.94,top+h*.37),(x+sg*w*.50,top+h*.42)],C("7D8791"))
            d.poly([(x+sg*w*.48,base-h*.25),(x+sg*w*1.15,base-h*.08),(x+sg*w*.49,base-h*.06)],C("697580"))
    d.poly([(x-w*.22,base-8),(x+w*.22,base-8),(x+w*.28,base),(x-w*.28,base)],C("818994"))
    if legs>0:
        a=ease(legs)
        for sg in (-1,1):
            endx=x+sg*w*(.45+1.12*a);endy=base-5-(1-a)*h*.17
            d.line(x+sg*w*.43,base-h*.18,endx,endy,4,C("131922"));d.line(x+sg*w*.43,base-h*.18,endx,endy,1.4,C("8C9298"))
            d.line(endx-6,endy,endx+6,endy,3.3,C("252A32"))
def space(d,f,mars=False):
    d.grad(0,0,720,1280,C("030612"),C("040713"),C("0B101C"),C("050814"))
    rng=random.Random(81)
    for j in range(180):d.disk(rng.uniform(0,720),rng.uniform(0,1280),rng.uniform(.35,1.15),mix(C("18233A"),C("B5BCCB"),rng.random()*.75),10)
    t=local(f,1662,1799) if mars else local(f,997,1107)
    x=490 if mars else 420;y=910 if mars else 1160;r=(380+155*t) if mars else 630
    colors=(C("8B3426"),C("B45937"),C("371D26")) if mars else (C("244A7C"),C("4888B1"),C("132847"))
    glow(d,x,y,r+10,colors[1],C("0A101D"),96)
    d.disk(x,y,r,colors[0],128)
    # broad planar bands and individually clipped continent/terrain patches
    for i in range(190):
        a=rng.uniform(0,2*pi);q=sqrt(rng.random())*.94
        xx=x+r*q*cos(a);yy=y+r*q*sin(a);rr=rng.uniform(8,36)*(1-q*.35)
        if math.hypot(xx-x,yy-y)+rr<r*.99:
            d.ellipse(xx,yy,rr,rr*.52,mix(colors[0],colors[1] if i%3 else colors[2],rng.uniform(.15,.55)),20)
    d.ring(x,y,r,3.0,mix(colors[1],WHITE,.30),120)
    ship=Draw();booster(ship,0,0,124 if mars else 86,cone=True,steel_ship=mars)
    ang=1.12 if mars else .48;cx=148+140*t;cy=490-60*t
    transform_parts(d,ship,lambda x,y:(cx+x*cos(ang)-y*sin(ang),cy+x*sin(ang)+y*cos(ang)))
    if mars:
        d.line(cx-40,cy+20,cx-90,cy+49,2,C("A99883"))
def office(d,f,scene):
    office_backdrop(d,f,scene)
    w=Draw()
    if scene=="SC01":
        p=local(f,0,221);h=175;station(w,240,754,h,f*.60,"blastar")
        box_prop(w,185,731,36,23,C("716653"))
        # lamp and soft panel glow as geometry
        w.line(394,693,394,607,3,STEEL);w.poly([(370,611),(417,611),(410,600),(377,600)],C("AA9061"))
        w.rect(371,611,46,3,C("D8BB83"))
        paint_light(w,394,678,135,105,C("E1B47D"),.27)
        zoom=1.55+.17*ease(local(f,55,110))-.22*ease(local(f,166,221));cx=337+11*ease(local(f,55,110))
        mapped_draw(d,w,754,zoom,0,cx,.60)
        if f<55:header(d,"ELON MUSK","FROM CODE TO MARS  /  1983",brand=True)
        elif f<111:header(d,"BLASTAR","AGE 12  /  FIRST GAME")
        elif f<166:header(d,"$500","SOLD GAME CODE")
        else:header(d,"1995","A NEW START")
    elif scene=="SC02":
        p=local(f,222,442);station(w,143,754,137,f*.58,"zip")
        station(w,387,754,137,f*.62+3,"zip")
        # small distant desks behind, expanded floor and map board as the company grows.
        if f>=332:
            station(w,90,686,84,f*.65+1,"zip");station(w,522,686,84,f*.60+5,"zip")
            w.rect(62,476,596,99,C("272D35"));w.rect(70,483,580,85,C("162831"))
            for k in range(9):w.line(79+k*63,488,79+k*63,564,.8,C("407065"))
            for k in range(4):w.line(76,492+k*23,643,492+k*23,.8,C("407065"))
            for k in range(6):w.disk(104+k*95,507+17*sin(k*3.1),3,C("D5B376"),16)
        zoom=1.12-.27*ease(local(f,277,388))
        mapped_draw(d,w,754,zoom,0,360,.43)
        header(d,"1995 / ZIP2" if f<388 else "1999 / ZIP2","CITY GUIDES ONLINE" if f<388 else "ACQUIRED")
    else:
        station(w,111,754,140,f*.63,"payment")
        for j in range(4):
            x=375+j*70;w.grad(x,540,58,211,C("575C68"),C("3A414B"),C("1C2027"),C("313842"))
            for k in range(12):
                yy=550+k*16;w.rect(x+5,yy,48,11,C("181D27"));w.rect(x+45,yy+3,3,3,C("65A3CA"))
            pulse=(f*.054+j*.23)%1;xx=316+(x-316)*pulse;yy=625+(555-625)*pulse
            w.line(316,625,x,555,.8,C("436D91"));w.disk(xx,yy,3.0,C("99D7FF"),20)
        mapped_draw(d,w,754,.92,0,360,.45)
        header(d,"1999 / X.COM" if f<498 else "2002 / PAYPAL","ONLINE PAYMENTS" if f<498 else "$1.5B ACQUISITION")
def launch(d,f,scene):
    p=local(f,882,996)
    if scene=="SC06" and f>=997:
        space(d,f);header(d,"2008 / ORBIT ACHIEVED","FALCON 1");return
    world=Draw();zoom=1;shift=0;cx=360;seam=754
    tower(world,45,754,601);equipment(world);platform(world,267,748,204)
    if scene=="SC04":
        q=local(f,554,664);rocket(world,308,742,435)
        if f>=609:roadster(world,411-17*ease(q),752,232,-.60*ease(q))
        stick(world,648,754,137,"watch" if f>=609 else "ready",f)
        # Blueprint concept panel distinguishes the 2004 investment from a delivered vehicle.
        if f>=609:
            world.rect(399,476,245,111,C("252E3D"));world.rect(405,483,233,96,C("172433"))
            car_diagram(world,421,569,202)
        yard(d,f);mapped_draw(d,world,seam,.94,0,360,.51)
        header(d,"2002 / SPACEX" if f<609 else "2004 / TESLA","A NEW MISSION" if f<609 else "ELECTRIC CAR CONCEPT")
        return
    if scene=="SC05":
        starts=[665,720,775,831];idx=max(i for i,v in enumerate(starts) if f>=v)
        q=local(f,starts[idx],starts[idx+1]-1 if idx<3 else 881)
        base=742;rx=380;hh=255+idx*57
        if idx<3:
            rise=(110,210,175)[idx]*ease(q/.60)
            base-=rise;rx+=(1,-1,1)[idx]*(20+idx*27)*ease(q/.75)
            if q<.72:
                plume(world,rx,base,742,q,.55)
                rocket(world,rx,base,hh)
            else:
                boom(world,rx,base-55,(q-.72)*2.3,1.0)
                paint_light(world,rx,base-45,160,140,C("FFB16D"),.57*(1-q*.38))
            vapor(world,380,749,q*1.8,.75)
        else:rocket(world,380,742,510)
        stick(world,540,754,141,"watch" if q<.7 else "ready",f)
        stick(world,623,754,126,"ready",f+7)
        yard(d,f);mapped_draw(d,world,seam,1,0,360,.53)
        header(d,["2006 / FLIGHT 01","2007 / FLIGHT 02","2008 / FLIGHT 03","2008 / FLIGHT 04"][idx],"FAILED" if idx<3 and q>.60 else ("ONE MORE ATTEMPT" if idx==3 else "TEST FLIGHT"),C("E9837A") if idx<3 and q>.60 else WHITE)
        pill(d,"ELON MUSK",540,586,133,17)
        return
    # Bass-drop shot: continuous virtual camera motion and reflected exhaust geometry.
    t=(f-882)/30;rise=19*t+63*t*t;zoom=1-.48*ease(t/3.1)
    shift=min(520,rise*.55)*zoom
    rx=380+sin(t*.65)*min(21,rise*.03);base=742-rise
    plume(world,rx,base,742,t,1.0)
    rocket(world,rx,base,510)
    ignition_accent(world,rx,base,t,f)
    vapor(world,380,749,t,1.0)
    stick(world,540,754,141,"watch" if t<1.5 else "cheer",f)
    stick(world,623,754,126,"watch",f+9)
    yard(d,f,754+shift,zoom,shift);mapped_draw(d,world,754,zoom,shift,360,.57)
    if t<1.0:pill(d,"ELON MUSK",360+(540-360)*zoom,754+(586-754)*zoom+shift,133*zoom,max(14,17*zoom))
    header(d,"2008 / FLIGHT 04","FALCON 1",brand=f<900)
def later(d,f,scene):
    world=Draw();zoom=1;shift=0
    if scene=="SC07":
        p=local(f,1108,1218);alt=390*(1-ease(p));base=742-alt
        platform(world,194,748,344);equipment(world)
        if f<1218:plume(world,370,base,742,p*2,.72)
        if f>=1198 and f<1232:paint_light(world,370,740,120,65,C("E3AA65"),.22*(1-ease(local(f,1218,1232))))
        booster(world,370,base,540,local(f,1163,1218))
        if f>=1180:vapor(world,370,748,local(f,1180,1274)*2,.86)
        stick(world,583,754,143,"cheer" if f>=1274 else "watch",f)
        zoom=.78+.12*ease(local(f,1218,1328));shift=alt*.46*zoom
        yard(d,f,754+shift,zoom,shift);mapped_draw(d,world,754,zoom,shift,360,.55)
        header(d,"2015 / FALCON 9","RETURN TO EARTH" if f<1218 else ("FIRST LAND LANDING" if f<1274 else "REUSABLE ROCKETS"))
    elif scene=="SC08":
        platform(world,152,748,424);tower(world,37,754,635);equipment(world)
        if f<1440:
            p=local(f,1385,1439);rise=220*p*p;zoom=.78-.16*p;shift=rise*.42*zoom
            for xx,hh in [(305,450),(415,450),(360,520)]:
                if f>=1385:plume(world,xx,742-rise,742,p*2,.75)
                booster(world,xx,742-rise,hh,cone=True)
            if f>=1385:
                vapor(world,360,749,p*2.5,1.25);paint_light(world,360,742,165,110,C("FFBD75"),.35*(1-p*.60))
            header_text=("2018 / FALCON HEAVY","THREE CORES / ONE LAUNCH")
        else:
            p=local(f,1440,1495);alt=285*(1-ease(p));zoom=.83;shift=alt*.35
            for xx in (245,477):
                if f<1495:plume(world,xx,742-alt,742,p*2,.64)
                booster(world,xx,742-alt,425,local(f,1455,1495),cone=True)
                if f>=1475:vapor(world,xx,749,local(f,1475,1550)*2,.75)
            header_text=("2018 / FALCON HEAVY","TWIN BOOSTER LANDING" if f>=1495 else "TWO BOOSTERS RETURN")
        yard(d,f,754+shift,zoom,shift);mapped_draw(d,world,754,zoom,shift,360,.56);header(d,*header_text)
    elif scene=="SC09":
        q=local(f,1551,1661);zoom=.72-.18*ease(q);rise=170*ease(local(f,1606,1661));shift=rise*.32
        tower(world,101,754,780);equipment(world);platform(world,268,748,250)
        super_heavy(world,389,742-rise,500)
        starship_upper(world,389,242-rise,300)
        stick(world,575,754,131,"watch",f)
        if f>=1606:
            plume(world,389,742-rise,742,q,1.45);vapor(world,389,749,q,1.4);paint_light(world,389,742,185,130,C("FFBC73"),.30)
        yard(d,f,754+shift,zoom,shift);mapped_draw(d,world,754,zoom,shift,360,.57)
        header(d,"STARSHIP","DESIGNED FOR MARS")
    else:
        space(d,f,True)
        header(d,"MARS" if f<1717 else "THE NEXT FRONTIER","FUTURE VISION" if f<1773 else "FROM CODE TO MARS",brand=f>=1717)
        # Exact final short fade handled by per-vertex display colors.
        if f>=1790:
            opacity=ease(local(f,1790,1799))
            d.parts=[(p,tuple(mix(c,C("050810"),opacity) for c in cols)) for p,cols in d.parts]
            d.labels=[(s,x,y,size,mix(c,C("050810"),opacity),al) for s,x,y,size,c,al in d.labels]
def state(f):
    for ob in list(bpy.data.objects):
        if ob.type in {"MESH","FONT"}:
            data=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
            if data.users==0:
                if isinstance(data,bpy.types.Mesh):bpy.data.meshes.remove(data)
                elif isinstance(data,bpy.types.Curve):bpy.data.curves.remove(data)
    d=Draw()
    if a.scene in {"SC01","SC02","SC03"}:office(d,f,a.scene)
    elif a.scene in {"SC04","SC05","SC06"}:launch(d,f,a.scene)
    else:later(d,f,a.scene)
    ob,z=mesh_obj(d)
    for body,x,y,size,c,align in d.labels:textmesh(body,x,y,size,c,align,z)
    bpy.context.view_layer.update();return len(d.parts)

# B03 art-direction overrides. Reuse scene actions and global timing unchanged.
def header(d,year,detail="",accent=WHITE,brand=False):
    if brand:
        xx,yy=65,99
        for i in range(25):
            t=-.75+i*.12;u=t+.12
            d.line(xx+14*cos(t),yy+14*sin(t),xx+14*cos(u),yy+14*sin(u),1.8,C("DBE0E5"))
        d.poly([(xx+10,yy-14),(xx+23,yy-22),(xx+19,yy-8)],C("E8E9EC"))
        d.label("FCM",111,100,19,WHITE)
    size=min(32,580/max(1,len(year))*1.55)
    w=max(160,min(592,len(year)*size*.62+34));y=110
    d.rect(360-w/2+6,y-26,w-12,52,C("070B13"));d.rect(360-w/2,y-20,w,40,C("070B13"))
    for x in (360-w/2+6,360+w/2-6):
        for yy in (y-20,y+20):d.disk(x,yy,6,C("070B13"),20)
    d.label(year,360,y+2,size,accent)
    if detail:
        ds=min(20,595/max(1,len(detail))*1.55)
        d.label(detail,360,164,ds,C("E0E1E4"))
        d.rect(339,184,42,1.5,C("A78C56"))
def ground(d,seam):
    d.grad(0,seam,720,max(1,1280-seam),C("222833"),C("1D2431"),FLOOR_BOTTOM,FLOOR_BOTTOM)
    d.grad(0,seam,720,min(20,max(1,1280-seam)),C("343943"),C("333B47"),FLOOR_TOP,FLOOR_TOP)
    for k in range(1,8):
        yy=seam+8+k*k*5.5
        d.line(0,yy,720,yy,.55,mix(C("343B46"),FLOOR_BOTTOM,.65+k*.037))
    d.line(0,seam,720,seam,1.5,C("746C61"))
def mapped_draw(d,w,seam,zoom=1,shift=0,cx=360,fade=.62):
    m=Draw()
    transform_parts(m,w,lambda x,y:(360+(x-cx)*zoom,seam+(y-754)*zoom+shift))
    reflection(d,m,seam+shift,min(.76,fade+.10))
    rng=random.Random(141)
    for j in range(42):
        yy=seam+shift+rng.uniform(12,430);x=rng.uniform(0,720);ww=rng.uniform(6,39)
        d.line(x,yy,x+ww,yy,.65,mix(floor_color(yy,seam+shift),C("77808B"),.10+.07*rng.random()))
    transform_parts(d,m,lambda x,y:(x,y))
    return m
def yard(d,f,seam=754,zoom=1,shift=0):
    sky(d,f,zoom,shift)
    ground(d,seam)
    # Two industrial floodlight masts with restrained screen-space bloom.
    # All fixtures and lit faces are explicit 2D geometry, no Blender lights.
    for x,sy in [(16,seam-470*zoom),(704,seam-395*zoom)]:
        y=sy;pole=C("3F495A")
        d.line(x,y,x,seam,2.1,pole);d.line(x-1,y,x-1,seam,.65,C("85909D"))
        d.rect(x-15,y-7,30,10,C("383E47"))
        radial(d,x,y,46,34,C("646A74"),grad_sky(y),44)
        for j in range(4):
            xx=x-11+j*7;d.disk(xx,y,2.4,C("F8F2DA"),24)
        # A narrow conic soft beam is baked by modulating existing vertex colors.
        # Avoid an opaque triangle that erases skyline detail.
        dx=130 if x<360 else -130
        for j,(pts,cols) in enumerate(d.parts):
            new=[]
            for (px,py),col in zip(pts,cols):
                t=(py-y)/max(1,seam-y)
                if 0<t<1.0:
                    center=x+dx*t;spread=8+115*t
                    mask=max(0,1-abs(px-center)/spread)**2*math.sin(pi*t*.9)
                    new.append(mix(col,C("BAC6D5"),mask*.12))
                else:new.append(col)
            d.parts[j]=(pts,tuple(new))
def equipment(d):
    # Reference-style industrial clutter: individual layered parts, not generic cubes.
    col=C("4D5359")
    for x,y,w,h,c in [(38,712,51,31,C("777055")),(116,720,43,23,C("84724D")),(172,699,35,49,C("555E61")),(215,718,40,30,C("6C5A44")),(452,706,40,46,C("A03831")),(492,725,45,23,C("676B67")),(577,715,34,32,C("3F4C55"))]:
        box_prop(d,x,y,w,h,c)
        d.line(x+3,y+h*.40,x+w-2,y+h*.40,1.1,C("252C34"))
        d.rect(x+5,y+5,max(3,w-12),2,mix(c,WHITE,.23))
        if x>430:
            for j in range(3):d.rect(x+w-8,y+8+4*j,2.4,2,C("D2AB67") if j==1 else C("9BABA9"))
    # stacked fuel/service drums with curved lid shading
    for x,y,cc in [(73,715,C("80503A")),(95,727,C("73553D")),(473,725,C("7D302A")),(553,733,C("7D6847"))]:
        d.grad(x-12,y,24,752-y,mix(cc,C("0C121A"),.32),cc,mix(cc,C("080C11"),.43),mix(cc,C("080C11"),.37))
        d.ellipse(x,y,12,3.9,mix(cc,WHITE,.18),28);d.line(x-12,y+10,x+12,y+10,1.0,C("4D4D4A"))
    # tool bench and recessed drawer handles
    d.rect(203,712,66,7,C("76766D"))
    for x in (208,258):d.line(x,719,x,751,3.0,C("565B60"))
    d.rect(221,721,34,26,C("42494E"))
    for y in (728,736,744):d.line(226,y,250,y,1.2,C("B0AAA0"))
    # cables, pipes and portable control case
    for k in range(25):
        u=k/25;v=(k+1)/25
        d.line(83+156*u,749-11*sin(pi*u),83+156*v,749-11*sin(pi*v),1.6,C("252B34"))
    for x in (23,277,653):
        d.line(x,694,x,754,1.7,C("707680"))
        d.line(x,694,x+28,694,1.2,C("57616D"))
        d.line(x,710,x+28,710,.8,C("454F5D"))
    d.rect(422,738,51,11,C("7F282A"));d.rect(426,740,43,3,C("A74A3D"))
    d.line(439,737,456,737,2,C("B8ADA1"))
    for j in range(5):
        d.rect(310+j*12,745,7,3,C("B3A074"))
def catmull(points,steps=10):
    a=[points[0]]+list(points)+[points[-1]];res=[]
    for k in range(1,len(a)-2):
        p,q,r,s=a[k-1:k+3]
        for i in range(steps):
            t=i/steps;t2=t*t;t3=t2*t
            res.append(tuple(.5*((2*q[j])+(-p[j]+r[j])*t+(2*p[j]-5*q[j]+4*r[j]-s[j])*t2+(-p[j]+3*q[j]-3*r[j]+s[j])*t3) for j in range(2)))
    return res+[points[-1]]
def roadster(d,x,y,w,phase):
    # Original hand-drawn EV side-profile, smooth hood/fender curves and
    # individually painted details. No model, asset import or photographic texture.
    h=w*.32;X=lambda v:x+v*w;Y=lambda v:y+v*h
    red=C("BF3933");shadow=C("4C1520");edge=C("141821")
    pts=[(.005,-.19),(.012,-.33),(.07,-.45),(.24,-.51),(.33,-.60),(.41,-.78),(.53,-.81),(.61,-.75),(.71,-.55),(.90,-.51),(.98,-.39),(.995,-.23)]
    pp=catmull(pts,9)
    # Dark outline and layered skin panels follow the continuous path.
    for (a,b),(cc,dd) in zip(pp,pp[1:]):
        p=[(X(a),Y(b)),(X(cc),Y(dd)),(X(cc),Y(-.14)),(X(a),Y(-.14))]
        d.tri((p[0],p[1],p[2]),(C("D84F46"),C("D84F46"),shadow));d.tri((p[0],p[2],p[3]),(C("D84F46"),shadow,shadow))
        d.line(*p[0],*p[1],1.8,edge)
    # dark glass with a continuous A-pillar and roof line
    glass=catmull([(.34,-.57),(.41,-.735),(.52,-.765),(.59,-.71),(.66,-.57)],8)
    for (a,b),(cc,dd) in zip(glass,glass[1:]):
        d.poly([(X(a),Y(b)),(X(cc),Y(dd)),(X(cc),Y(-.56)),(X(a),Y(-.56))],C("202D3A"))
    for (a,b),(cc,dd) in zip(glass,glass[1:]):d.line(X(a),Y(b),X(cc),Y(dd),1.1,C("B3B8BD"))
    d.line(X(.54),Y(-.756),X(.55),Y(-.56),2,C("10161F"))
    d.line(X(.08),Y(-.43),X(.89),Y(-.43),1.5,C("F0876A"))
    d.line(X(.34),Y(-.55),X(.31),Y(-.22),1.0,C("69262A"));d.line(X(.65),Y(-.56),X(.67),Y(-.20),1.0,C("69262A"))
    d.line(X(.33),Y(-.24),X(.67),Y(-.24),1.4,C("91322F"))
    d.rect(X(.58),Y(-.49),w*.055,2,C("E3A99A"))
    d.poly([(X(.017),Y(-.32)),(X(.085),Y(-.408)),(X(.122),Y(-.38)),(X(.065),Y(-.30))],C("DDE1DB"))
    d.rect(X(.94),Y(-.37),w*.045,3.5,C("E15C4B"))
    d.rect(X(.02),Y(-.25),w*.09,3,C("1B2029"));d.rect(X(.90),Y(-.20),w*.075,2.5,C("191E26"))
    for xx in (.205,.79):
        cx=X(xx);rr=w*.093;cy=y-rr
        d.disk(cx,cy,rr+3.2,C("471C20"),60);d.disk(cx,cy,rr,C("13171D"),60)
        d.ring(cx,cy,rr*.79,1.1,C("41464C"),48)
        d.disk(cx,cy,rr*.66,C("9298A1"),52);d.disk(cx,cy,rr*.54,C("282F39"),48)
        for i in range(10):
            t=i*2*pi/10+phase
            d.line(cx+rr*.17*cos(t),cy+rr*.17*sin(t),cx+rr*.59*cos(t+.17),cy+rr*.59*sin(t+.17),1.6,C("C3C7C9"))
        d.disk(cx,cy,rr*.15,C("C7CBCC"),22)
    d.line(X(.30),Y(-.14),X(.70),Y(-.14),2,C("24151D"))
def plume(d,x,nozzle_y,ground_y,elapsed,width=1):
    # Soft continuous trail built from varying silhouette strips and gradients.
    t=max(0,elapsed);length=max(0,ground_y-nozzle_y)
    if length>12:
        n=72
        def at(u):
            yy=nozzle_y+length*u
            xx=x+(sin(u*8.9+t*.31)*8+sin(u*21-t*.15)*3)*width*u
            ww=(9+42*u)*(1+.16*sin(u*27+t*.42)+.07*cos(u*57+t))*width
            return xx,yy,ww
        for j in range(n):
            u=j/n;v=(j+1)/n
            x1,y1,w1=at(u);x2,y2,w2=at(v)
            def cc(q,side):
                base=mix(C("B8BFC7"),C("717780"),q*.74)
                shade=.52*(abs(side)**1.8)+.11*sin(q*48+t)
                return mix(base,C("3B414D"),clamp(shade))
            for a,b in zip((-1,-.72,-.36,0,.36,.72),(-.72,-.36,0,.36,.72,1)):
                p=[(x1+w1*a/2,y1),(x1+w1*b/2,y1),(x2+w2*b/2,y2),(x2+w2*a/2,y2)]
                d.tri((p[0],p[1],p[2]),(cc(u,a),cc(u,b),cc(v,b)));d.tri((p[0],p[2],p[3]),(cc(u,a),cc(v,b),cc(v,a)))
    # Broad amber outer envelope, white core and tapered, flickering gradients.
    L=max(9,min((80+10*sin(t*21))*width,max(9,length-3)));w=22*width
    for u,v,colors in [(0,.26,(C("E29442"),C("FFF0A8"))),(.26,.64,(C("E36D23"),C("FFE8A0"))),(.64,1,(C("B94E25"),C("E5AD5E")))]:
        w1=w*(1-u**1.4)/2;w2=w*(1-v**1.4)/2
        yy=nozzle_y+L*u;zz=nozzle_y+L*v
        ca,cb=colors
        for a,b in zip((-1,-.4,0,.4),(-.4,0,.4,1)):
            p=[(x+w1*a,yy),(x+w1*b,yy),(x+w2*b,zz),(x+w2*a,zz)]
            A=mix(cb,ca,abs(a));B=mix(cb,ca,abs(b))
            d.tri((p[0],p[1],p[2]),(A,B,B));d.tri((p[0],p[2],p[3]),(A,B,A))
    d.poly([(x-w*.15,nozzle_y),(x+w*.15,nozzle_y),(x+w*.11,nozzle_y+L*.35),(x,nozzle_y+L*.67),(x-w*.11,nozzle_y+L*.35)],C("FFFBE7"))
    for i in range(12):
        p=(t*.8+i*.083)%1;yy=nozzle_y+p*min(L*1.7,max(0,length));xx=x+sin(i*2.4+p*4)*w*.75*p
        if length>30:d.line(xx,yy,xx+sin(i)*2,yy+3+5*p,.8,C("E2AB66"))
def vapor(d,x,y,t,scale=1):
    if t<=0:return
    # Mixed irregular, softly shaded smoke forms with varied sizes and heights.
    for layer in range(3):
        for i in range(7):
            age=t-i*.11-layer*.05
            if age<=0:continue
            sg=-1 if (i+layer)%2 else 1
            xx=x+sg*(12+i*9+min(age,2.4)*23)*scale
            yy=y-(9+layer*7+min(age,2)*6+(i%3)*4)*scale
            rr=(13+min(age,2.5)*9+i*.3)*scale
            edge=C("333841");center=mix(C("A3A4A1"),C("6A6C73"),layer*.21)
            d.soft(xx,yy,rr*(1.25+layer*.13),rr*.69,center,edge,n=44,seed=19+i+layer*11)
def inside(poly,x,y):
    yes=False;j=len(poly)-1
    for i,(a,b) in enumerate(poly):
        c,e=poly[j]
        if (b>y)!=(e>y) and x<(c-a)*(y-b)/(e-b)+a:yes=not yes
        j=i
    return yes
# Simplified authored geographic shapes, not external textures or photoreal maps.
LAND=[
 [(-.84,-.48),(-.62,-.74),(-.29,-.79),(-.12,-.63),(-.26,-.47),(-.10,-.30),(-.26,-.20),(-.38,-.07),(-.55,-.17),(-.59,-.32),(-.77,-.33)],
 [(-.34,-.02),(-.12,.05),(-.02,.24),(-.15,.45),(-.24,.72),(-.40,.52),(-.48,.19)],
 [(.02,-.58),(.29,-.74),(.64,-.65),(.86,-.43),(.68,-.21),(.43,-.26),(.29,-.09),(.11,-.21),(-.02,-.35)],
 [(.10,-.20),(.33,-.17),(.46,.04),(.31,.42),(.18,.53),(.03,.25),(-.01,.03)],
 [(.52,.34),(.76,.26),(.91,.43),(.72,.60),(.51,.51)],
]
def space(d,f,mars=False):
    d.grad(0,0,720,1280,C("030611"),C("070B1B"),C("101726"),C("050914"))
    rng=random.Random(81)
    for j in range(185):
        x,y=rng.uniform(0,720),rng.uniform(0,1280);r=rng.uniform(.24,1.02)
        d.disk(x,y,r,mix(C("1F2A3F"),C("D5DAE5"),rng.random()*.78),12)
    t=local(f,1662,1799) if mars else local(f,997,1107)
    x=489 if mars else 395;y=915 if mars else 1160;r=(385+155*t) if mars else 655
    rim=C("C87C5D") if mars else C("65ADD8")
    radial(d,x,y,r+20,r+20,mix(rim,C("101827"),.45),C("0C1525"),100)
    def painter(u,v):
        n=fbm(u*4.3+5,v*4.3-3,81 if mars else 23);fine=fbm(u*15,v*15,39)
        light=clamp(.28+.80*sqrt(max(0,1-u*u-v*v))-.23*u-.29*v)
        if mars:
            terrain=fbm(u*2.6-5,v*2.6+7,25)
            # muted volcanic terrain and bright dusty ridges, no dotted pattern
            tone=clamp(.34+.45*n+.28*terrain+.14*(fine-.5))
            col=mix(C("51292B"),C("D18C5C"),tone)
            for cx,cy,rr in [(-.43,-.35,.16),(.31,-.24,.13),(-.19,.26,.10),(.55,.37,.09)]:
                q=math.hypot(u-cx,v-cy)/rr
                if q<1:col=mix(col,C("5D2F2C"),.32*(1-q))
                elif q<1.14:col=mix(col,C("D4966D"),.15*(1.14-q)/.14)
            if abs(v)>.90:col=mix(col,C("D7B2A0"),.28)
        else:
            U=u+.075*(fbm(u*5,v*5,13)-.5);V=v+.075*(fbm(u*5+5,v*5-2,14)-.5)
            land=any(inside(poly,U,V) for poly in LAND)
            col=mix(C("23476C"),C("346F9F"),.45+.35*n)
            if land:col=mix(C("325D4C"),C("B8A078"),clamp(n*.85+.24*fine))
            cloud=fbm(u*7+v*2.5+8,v*5-3,90)
            col=mix(col,C("E3E9E9"),ease((cloud-.55)/.26)*.72)
            if abs(v)>.88:col=mix(col,C("CBDDE0"),ease((abs(v)-.88)/.12)*.75)
        col=mix(C("080D1A"),col,light)
        edge=ease((math.hypot(u,v)-.89)/.11)
        return mix(col,rim,edge*.58)
    painted_disc(d,x,y,r,painter,52,144)
    d.ring(x,y,r,1.4,mix(rim,WHITE,.32),144)
    ship=Draw();booster(ship,0,0,135 if mars else 110,cone=True,steel_ship=mars)
    ang=1.12 if mars else .48;cx=130+140*t;cy=475-58*t
    transform_parts(d,ship,lambda xx,yy:(cx+xx*cos(ang)-yy*sin(ang),cy+xx*sin(ang)+yy*cos(ang)))
    if mars:d.line(cx-40,cy+20,cx-90,cy+49,1.2,C("A99883"))


def super_heavy(d,x,base,h):
    # Side elevation of the steel booster: a cylindrical stack with a flat
    # mating ring at its top, not a second Starship nose or second set of flaps.
    w=h*.142;top=base-h
    stops=[(0,C("545D69")),(.10,C("85919C")),(.30,C("CBD0D5")),(.46,C("E6E9EB")),(.66,C("B0BAC4")),(.85,C("808B97")),(1,C("525D68"))]
    d.rect(x-w/2-1,top,w+2,h-8,C("151D28"))
    for (a,ca),(b,cb) in zip(stops,stops[1:]):
        xx=x-w/2+w*a;ww=w*(b-a)
        d.grad(xx,top,ww,h-9,ca,cb,mix(cb,C("818993"),.12),mix(ca,C("818993"),.12))
    for k in range(1,19):
        yy=top+k*(h-11)/19
        d.rect(x-w/2,yy,w,.8,C("7F8995"));d.rect(x-w*.32,yy-1,w*.54,.5,C("CDD1D7"))
    d.grad(x-w/2,top,w,7,C("333E4A"),C("75818D"),C("AAB1B7"),C("48515A"))
    d.rect(x-w/2,base-27,w,6,C("424A54"))
    for sg in (-1,1):
        xx=x+sg*w*.5
        # grid fins are dark rectangular planar lattice shapes, not wings
        d.rect(xx-12,top+31,24,13,C("27313D"));d.rect(xx-10,top+33,20,9,C("66747E"))
        for i in range(6):d.line(xx-10+i*4,top+33,xx-10+i*4,top+42,.9,C("202B36"))
        d.line(xx-10,top+37.5,xx+10,top+37.5,.9,C("202B36"))
    for j in range(5):
        xx=x-w*.37+j*w*.185
        d.poly([(xx-w*.067,base-9),(xx+w*.067,base-9),(xx+w*.087,base),(xx-w*.087,base)],C("59636D"))
def starship_upper(d,x,base,h):
    # Width matches booster exactly at the mating seam; clean silhouette.
    w=500*.142;top=base-h;nose=h*.34
    stops=[(0,C("4E5967")),(.14,C("8E9BA8")),(.40,C("D8DDE1")),(.58,C("EEF0F1")),(.80,C("9AA6B3")),(1,C("57616E"))]
    for (a,ca),(b,cb) in zip(stops,stops[1:]):
        d.grad(x-w*.5+w*a,top+nose,w*(b-a),h-nose,ca,cb,cb,ca)
    for i in range(36):
        a=i/36;b=(i+1)/36;ra=w*.5*sin(a*pi/2)**.80;rb=w*.5*sin(b*pi/2)**.80
        for (u,ca),(v,cb) in zip(stops,stops[1:]):
            p=[(x+(2*u-1)*ra,top+nose*a),(x+(2*v-1)*ra,top+nose*a),(x+(2*v-1)*rb,top+nose*b),(x+(2*u-1)*rb,top+nose*b)]
            d.tri((p[0],p[1],p[2]),(ca,cb,cb));d.tri((p[0],p[2],p[3]),(ca,cb,ca))
    for k in range(1,12):
        yy=top+nose+k*(h-nose)/12
        d.rect(x-w/2,yy,w,.85,C("78838F"))
    for sg in (-1,1):
        d.poly([(x+sg*w*.39,top+h*.30),(x+sg*w*.76,top+h*.43),(x+sg*w*.49,top+h*.51)],C("727E8A"))
        d.poly([(x+sg*w*.47,base-h*.26),(x+sg*w*.92,base-h*.10),(x+sg*w*.70,base-h*.035),(x+sg*w*.47,base-h*.06)],C("7D8894"))
    d.rect(x-w*.5,base-4,w,4,C("67727D"))


# B04: reference-matched 2D lighting and interiors; no model-space changes.
def paint_light(d,x,y,rx,ry,tint,strength):
    # Modulate existing vertex RGB. Subtle and localized rather than covering detail.
    if strength<=0:return
    for i,(pts,cols) in enumerate(d.parts):
        cc=[]
        for (px,py),col in zip(pts,cols):
            q=((px-x)/rx)**2+((py-y)/ry)**2
            k=strength*math.exp(-2.1*q)
            lum=.2126*col[0]+.7152*col[1]+.0722*col[2]
            cc.append(tuple(min(1,c+k*t*(.30+.7*lum)) for c,t in zip(col,tint)))
        d.parts[i]=(pts,tuple(cc))
def office_backdrop(d,f,scene):
    sky(d,f,1,0)
    # Flat cross-section: city seen through one continuous panoramic window.
    # Dark wood/steel framing ties the indoors to the reference palette.
    wall=C("1C222D");mid=C("252D37");trim=C("3E4249")
    d.grad(0,0,720,338,SKY_TOP,SKY_TOP,wall,wall)
    # The moon belongs inside the visible window, never clipped by the roof.
    radial(d,128,401,56,50,C("303844"),grad_sky(401),48)
    painted_disc(d,128,401,21,lambda u,v:mix(C("848B94"),C("E7E5D8"),clamp(.77-.19*(u*u+v*v)+.14*(fbm(6*u,6*v,43)-.5))),12,72)
    d.rect(0,338,720,9,trim);d.rect(0,347,720,6,C("141B25"))
    d.grad(0,653,720,101,wall,wall,C("0F151F"),C("111822"))
    d.rect(0,643,720,12,C("363C47"));d.rect(0,640,720,3,C("626570"))
    for x in (14,247,479,703):
        d.rect(x-5,349,10,294,C("101724"))
        d.rect(x-4,349,2,294,C("555B65"))
        d.rect(x+3,349,2,294,C("242E3D"))
    # window reflection strips, understated, no photographic window texture
    for x in (80,310,550):
        d.poly([(x,353),(x+5,353),(x+105,643),(x+100,643)],C("242B37"))
    for i in range(9):
        x=i*90;d.line(x,657,x,754,.65,C("323A44"))
    d.rect(0,740,720,9,C("333D46"))
    # Fixture(s) and a narrow ceiling trim. Large dark area for headline.
    for x in ((389,) if scene=="SC01" else (175,545)):
        d.rect(x-68,327,136,8,C("42454C"))
        d.rect(x-58,335,116,2.6,C("DED1A5"))
        paint_light(d,x,385,140,120,C("BFB3A1"),.11)
    ground(d,754)
    # Keep the glossy but more restrained interior floor.
    d.line(0,754,720,754,1.3,C("57524D"))
def pose_side(d,x,y,h,phase=0,mode="typing",gesture=0):
    # Screen-space two-link arm solve, with invariant lengths. Prior pose
    # averaged ~99 design units shoulder-to-wrist; B07 uses 39+34=73.
    # All lengths scale together with character height, not camera zoom.
    edge=C("080D15");s=h/160
    g=clamp(gesture);nod=.9*g*sin(phase*.28)
    hip=(x,y-40*s);sh=(x+(2+1.4*g)*s,y-(103+.5*nod)*s)
    head=(x+(8+1.6*g)*s,y-(132+nod)*s)
    foot=(x+49*s,y-2*s);foot2=(x+33*s,y-2*s)
    knee=(x+41*s,y-39*s);knee2=(x+31*s,y-33*s)
    outlined(d,[(hip[0]-4*s,hip[1]+2*s),knee2,foot2,(foot2[0]+10*s,foot2[1])],h*.032,C("BCC4CF"))
    outlined(d,[hip,knee,foot,(foot[0]+11*s,foot[1])],h*.037)
    outlined(d,[hip,(x-3*s,y-70*s),sh,(head[0],head[1]+9*s)],h*.041)
    def solve(target,upper,lower):
        ax,ay=sh;dx,dy=target[0]-ax,target[1]-ay
        dist=max(.0001,math.hypot(dx,dy));ux,uy=dx/dist,dy/dist
        reach=max(abs(upper-lower)+.25*s,min(dist,upper+lower-.20*s))
        # A tucked elbow: choose the lower/near-body circle intersection.
        k=(upper*upper-lower*lower+reach*reach)/(2*reach)
        side=sqrt(max(0,upper*upper-k*k))
        wrist=(ax+ux*reach,ay+uy*reach)
        elbow=(ax+ux*k-uy*side,ay+uy*k+ux*side)
        assert abs(math.dist(sh,elbow)-upper)<.0001*s
        assert abs(math.dist(elbow,wrist)-lower)<.0001*s
        return [sh,elbow,wrist]
    # Two actual keyboard targets within reach. Typing lifts only 1.3 units.
    far=(x+45*s,y-(54.8+1.3*sin(phase+1.4))*s)
    near=(x+(52-12*g)*s,y-(54.8+1.3*sin(phase)+23*g)*s)
    # Secondary hand remains on keyboard while speaker makes a short gesture.
    outlined(d,solve(far,39*s,34*s),h*.030,C("BFC7D1"))
    outlined(d,solve(near,39*s,34*s),h*.036,WHITE)
    d.disk(*head,h*.083+1.6,edge,48);d.disk(*head,h*.083,WHITE,48)
    d.ellipse(head[0]-h*.018,head[1]-h*.02,h*.035,h*.025,C("FFFFFF"),28)

def car_diagram(d,x,y,w):
    # Editorial technical illustration rather than a duplicate solid-color car.
    h=w*.30;X=lambda q:x+q*w;Y=lambda q:y+q*h
    col=C("83A5BC")
    for j in range(5):
        d.line(X(0),Y(-.94+j*.23),X(1),Y(-.94+j*.23),.55,C("314857"))
    for j in range(9):d.line(X(j/8),Y(-.94),X(j/8),Y(.06),.55,C("314857"))
    pts=catmull([(.01,-.20),(.04,-.39),(.24,-.51),(.33,-.60),(.41,-.78),(.53,-.81),(.61,-.75),(.71,-.55),(.90,-.51),(.99,-.23)],7)
    for (a,b),(cc,dd) in zip(pts,pts[1:]):d.line(X(a),Y(b),X(cc),Y(dd),1.5,col)
    d.line(X(.02),Y(-.14),X(.98),Y(-.14),1.2,col)
    for xx in (.205,.79):
        d.ring(X(xx),y-w*.093,w*.093,1.2,col,48);d.ring(X(xx),y-w*.093,w*.055,.8,col,36)
    d.line(X(.36),Y(-.61),X(.33),Y(-.18),1,col)
    d.line(X(.64),Y(-.61),X(.67),Y(-.18),1,col)
    d.line(X(.05),Y(.04),X(.95),Y(.04),.75,col)
    for xx in (.05,.95):d.line(X(xx),Y(.01),X(xx),Y(.075),1,col)
def ignition_accent(d,x,base,t,f):
    # The ignition begins at frame 882 and peaks at the measured 886 transient.
    pulse=math.exp(-((f-886)/5.5)**2)
    paint_light(d,x,base+5,102,100,C("FFC179"),.18+.68*pulse)
    # Orange-white conical flare and radiant streaks only at ignition.
    if t<.60:
        q=max(0,min(1,t/.60));rr=13+14*pulse
        d.soft(x,base+3,rr,rr*.52,C("FFF5D4"),C("9C633F"),32,42)
        for i in range(17):
            ang=.11+i*pi*.88/16
            L=(8+22*pulse)*(1-q*.65)
            xx=x+cos(ang)*L;yy=base+sin(ang)*L*.35
            d.line(x+cos(ang)*L*.42,base+sin(ang)*L*.17,xx,yy,1.1,C("F0B976"))
    # At speed, keep a bright exhaust close to the nozzle; avoid a straight
    # unvarying white tube over the whole trail.
    if t>.30:
        rr=10+3*sin(t*17)
        d.soft(x,base+9,rr,18,C("FFF3C6"),C("B47640"),32,13)


# Targeted repair: the B04 risk frames showed floating rear stations and
# visually undersized actors. All office furniture now rests on the same seam.
def office(d,f,scene):
    office_backdrop(d,f,scene)
    w=Draw()
    if scene=="SC01":
        h=186;station(w,232,754,h,f*.60,"blastar",gesture=dialogue_gesture(f))
        # Visible power unit, desk lamp and a small manual on the worktop.
        box_prop(w,178,729,42,24,C("716653"))
        w.line(429,698,429,597,3.2,STEEL)
        w.poly([(401,603),(455,603),(444,590),(413,590)],C("AA9061"))
        w.rect(402,603,52,3,C("D8BB83"))
        w.poly([(327,696),(354,696),(361,691),(334,691)],C("918677"))
        paint_light(w,429,672,145,110,C("E1B47D"),.32)
        zoom=1.56+.12*ease(local(f,55,110))-.22*ease(local(f,166,221));cx=335+8*ease(local(f,55,110))
        mapped_draw(d,w,754,zoom,0,cx,.56)
        if f<55:header(d,"ELON MUSK","FROM CODE TO MARS  /  1983",brand=True)
        elif f<111:header(d,"BLASTAR","AGE 12  /  FIRST GAME")
        elif f<166:header(d,"$500","SOLD GAME CODE")
        else:header(d,"1995","A NEW START")
    elif scene=="SC02":
        if f<332:
            # Two larger side-on characters; visible chair, desk, and foot contacts.
            station(w,112,754,183,f*.60,"zip",gesture=dialogue_gesture(f))
            station(w,401,754,174,f*.62+3,"zip")
            zoom=1.12-.06*ease(local(f,277,331))
        else:
            # Growth is a deliberate wider composition, not a suspended rear row.
            for j,x in enumerate((74,287,500)):
                station(w,x,754,144,f*.59+j*2.3,"zip",gesture=dialogue_gesture(f) if j==0 else 0)
            zoom=.97+.025*ease(local(f,332,442))
        # A detailed illuminated city-directory board, clear above the actor heads.
        x,y,ww,hh=74,455,572,103
        w.rect(x-3,y-3,ww+6,hh+6,C("5C656B"))
        w.rect(x,y,ww,hh,C("172C35"))
        for k in range(12):
            xx=x+10+k*50
            w.line(xx,y+7,xx,y+hh-6,.75,C("426C6C"))
        for k in range(5):
            yy=y+9+k*19
            w.line(x+7,yy,x+ww-7,yy,.75,C("426C6C"))
        for k in range(6):
            xx=x+34+k*93;yy=y+22+17*sin(k*3.1)
            w.disk(xx,yy,3.2,C("C5A367"),20)
            if k>0:w.line(xx-93, y+22+17*sin((k-1)*3.1),xx,yy,1.0,C("8A9C80"))
        # Animated search cue propagates across the directory.
        q=(f*.021)%1;xx=x+20+(ww-40)*q
        w.disk(xx,y+hh-12,3.2,C("C7F2C8"),20)
        for xx in (205,507):paint_light(w,xx,687,112,115,C("D4B17D"),.12)
        mapped_draw(d,w,754,zoom,0,360,.47)
        header(d,"1995 / ZIP2" if f<388 else "1999 / ZIP2","CITY GUIDES ONLINE" if f<388 else "ACQUIRED")
    else:
        station(w,113,754,195,f*.63,"payment",gesture=dialogue_gesture(f))
        # Four distinct server towers, grounded feet and animated transactions.
        for j in range(4):
            x=409+j*68;yy=491+(j%2)*12
            w.grad(x,yy,55,754-yy,C("717B85"),C("414B57"),C("171F2B"),C("303B48"))
            w.rect(x-1,747,57,7,C("171C25"))
            w.rect(x+4,yy+5,47,12,C("272E3A"))
            for k in range(12):
                yy2=yy+24+k*18
                w.rect(x+5,yy2,45,13,C("1A222F"))
                w.rect(x+6,yy2+1,39,1,C("465363"))
                w.rect(x+43,yy2+4,3,3,C("A9E3F1") if (k+j+f//8)%5==0 else C("527C9D"))
            pulse=(f*.055+j*.23)%1;xx=338+(x-338)*pulse;py=617+(yy+24-617)*pulse
            w.line(338,617,x,yy+24,1.4,C("477C9D"))
            w.line(xx-8,py,xx+2,py,2.1,C("9ECDE4"));w.disk(xx,py,4.0,C("CCF5FF"),24)
        # Visible neutral payment symbol moves from terminal toward server bank.
        q=(f*.038)%1;xx=330+68*q;yy=574-45*q
        w.rect(xx-14,yy-9,29,18,C("354E65"));w.rect(xx-12,yy-7,25,14,C("6E97B0"))
        w.line(xx-9,yy-3,xx+8,yy-3,2,C("D9E5E9"));w.rect(xx-9,yy+2,7,3,C("D5C394"))
        paint_light(w,305,647,115,130,C("7CA7D4"),.18)
        mapped_draw(d,w,754,1.04,0,365,.50)
        header(d,"1999 / X.COM" if f<498 else "2002 / PAYPAL","ONLINE PAYMENTS" if f<498 else "$1.5B ACQUISITION")


# Dialogue is an authored dramatic reconstruction, NOT actual Musk quotations.
# Match the supplied EP03 visual device: short floating uppercase phrases,
# restrained white/red accents near the speaker, no comic bubble, no new audio.
# Deliberately fewer speech beats. Authored dramatization, not real quotes.
DIALOGUE=[
 (18,71,"I CAN BUILD","IT."),
 (117,164,"MY FIRST","$500."),
 (243,300,"LET'S MAP","THE CITY."),
 (350,410,"WE NEED TO","GROW."),
 (456,517,"MAKE PAYMENTS","SIMPLE."),
]
def dialogue_at(f):
    return next((q for q in DIALOGUE if q[0]<=f<q[1]),None)
def dialogue_gesture(f):
    q=dialogue_at(f)
    if not q:return 0.0
    # Brief ease-in/ease-out gesture within the phrase; no hand teleport.
    u=(f-q[0])/(q[1]-q[0])
    return .88*ease((u-.22)/.20)*(1-ease((u-.69)/.24))
# The visual reference uses bold, condensed capitals, on a single baseline.
# The exact EP03 typeface cannot be identified from the MP4; use the existing
# licensed system bold face, geometrically condensed in Blender, no font copied.
_regular_textmesh=textmesh
def textmesh(body,x,y,size,color,align,z):
    if align!="EP03_SPEECH":return _regular_textmesh(body,x,y,size,color,align,z)
    # Geometry widths, not approximate character counts: two colored runs
    # sit next to each other on the same baseline and center as one phrase.
    first,accent,fade_s=body.split("|")
    fade=float(fade_s);bg=C("141B29")
    white=mix(bg,C("E1E0DF"),fade);red=mix(bg,C("BA3044"),fade)
    objects=[]
    for s,col in ((first,white),(accent,red)):
        if not s:continue
        o=_regular_textmesh(s,0,0,size,col,"LEFT",z)
        o.scale.x=.67
        xs=[v.co.x for v in o.data.vertices]
        lo=min(xs)*.67;hi=max(xs)*.67
        objects.append((o,lo,hi))
    gap=4.0/R
    total=sum(hi-lo for _,lo,hi in objects)+gap*(len(objects)-1)
    max_width=218.0/R
    fit=min(1.0,max_width/max(.0001,total))
    total*=fit
    cur=max(34/R,min(686/R-total,x/R-total/2))
    for o,lo,hi in objects:
        o.scale.x*=fit;o.scale.y*=fit
        o.location.x=cur-lo*fit
        o.location.y=(1280-y)/R
        cur+=(hi-lo)*fit+gap*fit
    return objects[-1][0]
def speech_text(d,f,scene):
    q=dialogue_at(f)
    if not q:return
    start,end,first,second=q
    if scene=="SC01":
        zoom=1.56+.12*ease(local(f,55,110))-.22*ease(local(f,166,221))
        cx=335+8*ease(local(f,55,110))
        h=186;hx=360+(232+8*h/160-cx)*zoom
        hy=754-132*h/160*zoom
        xx=hx+18;yy=hy-h*.083*zoom-38
    elif scene=="SC02":
        if f<332:
            h=183;zoom=1.12-.06*ease(local(f,277,331));actor_x=112
        else:
            h=144;zoom=.97+.025*ease(local(f,332,442));actor_x=74
        hx=360+(actor_x+8*h/160-360)*zoom
        top_head=754-(132*h/160+h*.083)*zoom
        bottom_board=754+(558-754)*zoom
        # Use the actual free strip between the directory and head.
        # Never overlap the ceiling lights as in B07.
        xx=hx+56;yy=(bottom_board+top_head)/2
    else:
        h=195;zoom=1.04;hx=360+(113+8*h/160-365)*zoom
        hy=754-132*h/160*zoom
        xx=hx+42;yy=hy-h*.083*zoom-40
    # Reference-like stable single-line hold; only the final keyword red.
    # A brief fade, no bouncing, word-by-word typing, box or speech tail.
    fade=min(ease((f-start+1)/5),ease((end-f)/6))
    d.label(first+"|"+second+"|"+str(fade),max(115,min(605,xx)),yy,28.5,WHITE,"EP03_SPEECH")
old_office=office
def office(d,f,scene):
    old_office(d,f,scene)
    speech_text(d,f,scene)

receipts=[]
valid=[s for s in shots if s["scene"]==a.scene]
lo=min(s["start"] for s in valid);hi=max(s["end"] for s in valid)
for f in [int(v) for v in a.frames.split(",")]:
    assert lo<=f<hi,(a.scene,f,lo,hi)
    S.frame_set(f+1);t=time.monotonic();tris=state(f)
    path=out/(a.scene+"_%04d.png"%f);S.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    receipts.append({"frame":f,"file":path.name,"triangles":tris,"seconds":round(time.monotonic()-t,3),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
assert not any(im.source in {"FILE","MOVIE","SEQUENCE"} for im in bpy.data.images)
(out/"receipt.json").write_text(json.dumps({"status":"B08_TYPOGRAPHY_NOT_FINAL","scene":a.scene,"engine":S.render.engine,"blender":bpy.app.version_string,"width":W,"height":H,"fps":30,"frames":receipts,"no_image_textures":True,"method":"original semantic planar triangles + display RGB + Workbench"},indent=2))
