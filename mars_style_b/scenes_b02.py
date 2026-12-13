"""B02 authored 2D/2.5D scene graph across all 33 beats.
The camera is orthographic; every visible asset is a planar colored mesh.
No raster input, external images, simulation, or source-video frame is used.
Run renders on GitHub Actions only.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vector_core_b02 import *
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
    outlined(d,[hip,knee,foot,(foot[0]+h*.07,y-3)],h*.028)
    outlined(d,[(hip[0]-5,hip[1]+1),(knee[0]-9,knee[1]+5),(foot[0]-12,foot[1]),(foot[0]-5,foot[1])],h*.025,C("C6CBD1"))
    outlined(d,[hip,(x+1,y-h*.42),sh,head],h*.032)
    if mode=="typing":
        target=(x+h*.54,y-h*.35+sin(phase)*1.8)
        target2=(x+h*.49,y-h*.32+cos(phase)*1.8)
        outlined(d,[sh,(x+h*.18,y-h*.44),target2],h*.025,C("C6CBD1"))
        outlined(d,[sh,(x+h*.20,y-h*.49),target],h*.029)
    else:outlined(d,[sh,(x+h*.20,y-h*.63),(x+h*.44,y-h*.71)],h*.030)
    d.disk(*head,h*.073+1,C("0A0D15"),44);d.disk(*head,h*.073,WHITE,44)
def station(d,x,y,h,phase,kind="blastar",child=False):
    # Side-on office furniture: keyboard plane and hand targets coincide.
    s=h/160;dx=lambda v:x+v*s;dy=lambda v:y+v*s
    wood=C("6B5040");leg=C("555C67");beige=C("C3BBA5")
    # chair and steel desk
    d.rect(dx(-27),dy(-39),51*s,6*s,C("454953"))
    d.rect(dx(-31),dy(-94),8*s,62*s,C("3D414B"))
    d.line(dx(-17),dy(-33),dx(-17),y,3*s,leg);d.line(dx(13),dy(-33),dx(13),y,3*s,leg)
    d.rect(dx(41),dy(-50),157*s,7*s,wood)
    d.poly([(dx(41),dy(-50)),(dx(48),dy(-57)),(dx(205),dy(-57)),(dx(198),dy(-50))],C("927765"))
    for xx in (49,184):d.rect(dx(xx),dy(-43),5*s,43*s,leg)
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
    d.poly([(dx(65),dy(-56)),(dx(109),dy(-56)),(dx(116),dy(-50)),(dx(61),dy(-50))],C("BBB4A5"))
    for row in range(3):
        for k in range(9):d.rect(dx(65+k*4.6),dy(-55+row*1.7),3.3*s,1.0*s,C("696C69"))
    pose_side(d,x,y,h,phase,"typing")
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
    yard(d,f)
    w=Draw()
    if scene=="SC01":
        p=local(f,0,221);h=175;station(w,240,754,h,f*.60,"blastar")
        box_prop(w,185,731,36,23,C("716653"))
        # lamp and soft panel glow as geometry
        w.line(394,693,394,607,3,STEEL);w.poly([(370,611),(417,611),(410,600),(377,600)],C("AA9061"))
        zoom=1.15+.30*ease(local(f,55,110))-.24*ease(local(f,166,221));cx=325+35*ease(local(f,55,110))
        mapped_draw(d,w,754,zoom,0,cx,.41)
        if f<55:header(d,"ELON MUSK","AGE 12  /  1983",brand=True)
        elif f<111:header(d,"BLASTAR","FIRST GAME")
        elif f<166:header(d,"$500","SOLD GAME CODE")
        else:header(d,"1995","A NEW START")
    elif scene=="SC02":
        p=local(f,222,442);station(w,143,754,137,f*.58,"zip")
        station(w,387,754,137,f*.62+3,"zip")
        # small distant desks behind, expanded floor and map board as the company grows.
        if f>=332:
            station(w,90,686,84,f*.65+1,"zip");station(w,522,686,84,f*.60+5,"zip")
            w.rect(62,510,596,99,C("272D35"));w.rect(70,517,580,85,C("162831"))
            for k in range(9):w.line(79+k*63,522,79+k*63,598,.8,C("407065"))
            for k in range(4):w.line(76,526+k*23,643,526+k*23,.8,C("407065"))
            for k in range(6):w.disk(104+k*95,541+17*sin(k*3.1),3,C("D5B376"),16)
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
    tower(world,126,754,474);equipment(world);platform(world,275,748,197)
    if scene=="SC04":
        q=local(f,554,664);rocket(world,305,742,345)
        if f>=609:roadster(world,422-17*ease(q),752,205,0)
        stick(world,664,754,111,"watch" if f>=609 else "ready")
        # Blueprint concept panel distinguishes the 2004 investment from a delivered vehicle.
        if f>=609:
            world.rect(399,476,245,111,C("252E3D"));world.rect(405,483,233,96,C("172433"))
            roadster(world,421,569,202,0)
        yard(d,f);mapped_draw(d,world,seam,.94,0,360,.51)
        header(d,"2002 / SPACEX" if f<609 else "2004 / TESLA","A NEW MISSION" if f<609 else "ELECTRIC CAR CONCEPT")
        return
    if scene=="SC05":
        starts=[665,720,775,831];idx=max(i for i,v in enumerate(starts) if f>=v)
        q=local(f,starts[idx],starts[idx+1]-1 if idx<3 else 881)
        base=742;rx=380;hh=205+idx*40
        if idx<3:
            rise=(110,210,175)[idx]*ease(q/.60)
            base-=rise;rx+=(1,-1,1)[idx]*(20+idx*27)*ease(q/.75)
            if q<.72:
                plume(world,rx,base,742,q,.55)
                rocket(world,rx,base,hh)
            else:
                boom(world,rx,base-55,(q-.72)*2.3,1.0)
            vapor(world,380,749,q*1.8,.75)
        else:rocket(world,380,742,370)
        stick(world,535,754,108,"watch" if q<.7 else "ready")
        stick(world,593,754,96,"ready")
        yard(d,f);mapped_draw(d,world,seam,1,0,360,.53)
        header(d,["2006 / FLIGHT 01","2007 / FLIGHT 02","2008 / FLIGHT 03","2008 / FLIGHT 04"][idx],"FAILED" if idx<3 and q>.60 else ("ONE MORE ATTEMPT" if idx==3 else "TEST FLIGHT"),C("E9837A") if idx<3 and q>.60 else WHITE)
        pill(d,"ELON MUSK",535,616,113,15)
        return
    # Bass-drop shot: continuous virtual camera motion and reflected exhaust geometry.
    t=(f-882)/30;rise=18*t+61*t*t;zoom=1-.46*ease(t/3.1)
    shift=min(520,rise*.55)*zoom
    rx=380+sin(t*.65)*min(21,rise*.03);base=742-rise
    plume(world,rx,base,742,t,1.0)
    rocket(world,rx,base,370)
    vapor(world,380,749,t,1.0)
    stick(world,535,754,108,"watch" if t<1.5 else "cheer")
    stick(world,593,754,96,"watch")
    yard(d,f,754+shift,zoom,shift);mapped_draw(d,world,754,zoom,shift,360,.57)
    if t<1.0:pill(d,"ELON MUSK",535,616+shift,113,15)
    header(d,"2008 / FLIGHT 04","FALCON 1",brand=f<900)
def later(d,f,scene):
    world=Draw();zoom=1;shift=0
    if scene=="SC07":
        p=local(f,1108,1218);alt=390*(1-ease(p));base=742-alt
        platform(world,194,748,344);equipment(world)
        if f<1218:plume(world,370,base,742,p*2,.72)
        booster(world,370,base,480,local(f,1163,1218))
        if f>=1180:vapor(world,370,748,local(f,1180,1274)*2,.86)
        stick(world,583,754,112,"cheer" if f>=1274 else "watch")
        zoom=.78+.12*ease(local(f,1218,1328));shift=alt*.46*zoom
        yard(d,f,754+shift,zoom,shift);mapped_draw(d,world,754,zoom,shift,360,.55)
        header(d,"2015 / FALCON 9","RETURN TO EARTH" if f<1218 else ("FIRST LAND LANDING" if f<1274 else "REUSABLE ROCKETS"))
    elif scene=="SC08":
        platform(world,152,748,424);tower(world,87,754,555);equipment(world)
        if f<1440:
            p=local(f,1385,1439);rise=220*p*p;zoom=.78-.16*p;shift=rise*.42*zoom
            for xx,hh in [(300,450),(360,520),(420,450)]:
                if f>=1385:plume(world,xx,742-rise,742,p*2,.75)
                booster(world,xx,742-rise,hh,cone=True)
            if f>=1385:vapor(world,360,749,p*2.5,1.25)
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
        booster(world,389,742-rise,500,steel_ship=True)
        booster(world,389,242-rise,300,cone=True,steel_ship=True)
        stick(world,575,754,103,"watch")
        if f>=1606:plume(world,389,742-rise,742,q,1.45);vapor(world,389,749,q,1.4)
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
receipts=[]
valid=[s for s in shots if s["scene"]==a.scene]
lo=min(s["start"] for s in valid);hi=max(s["end"] for s in valid)
for f in [int(v) for v in a.frames.split(",")]:
    assert lo<=f<hi,(a.scene,f,lo,hi)
    S.frame_set(f+1);t=time.monotonic();tris=state(f)
    path=out/(a.scene+"_%04d.png"%f);S.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    receipts.append({"frame":f,"file":path.name,"triangles":tris,"seconds":round(time.monotonic()-t,3),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
assert not any(im.source in {"FILE","MOVIE","SEQUENCE"} for im in bpy.data.images)
(out/"receipt.json").write_text(json.dumps({"status":"B02_SCENE_CANDIDATE_NOT_FINAL","scene":a.scene,"engine":S.render.engine,"blender":bpy.app.version_string,"width":W,"height":H,"fps":30,"frames":receipts,"no_image_textures":True,"method":"original semantic planar triangles + display RGB + Workbench"},indent=2))
