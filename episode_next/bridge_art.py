"""Original THE BRIDGE native planar scene artwork.
The gorge, city, deck and props are editable Blender batches. All structure
is fictional visual storytelling, not a functional bridge design.
"""
from planar import *
from bridge_state import G,S,phase
def sky(pic):
    l,t,r,b=pic.view.bounds
    sky=pic.batch("Sky / quiet navy to violet",0)
    sky.quad(l-5,t-5,r-l+10,b-t+10,(10,16,31),(47,50,70))
    halo=pic.batch("Sky / broad distant atmosphere",2)
    halo.radial(545,465,560,285,(93,100,127),.16,6,52)
    halo.circle(810,282,42,42,(204,213,220),.90,64)
    halo.radial(810,282,80,80,(159,181,212),.13,5,40)
    rng=random.Random(431)
    for i in range(42):
        x=rng.uniform(-500,1700);y=rng.uniform(0,610)
        # Consume the same random numbers even for offscreen stars.
        rx=rng.uniform(.5,1.1);ry=rng.uniform(.5,1.1);alpha=rng.uniform(.18,.45)
        if l<x<r and t<y<b:halo.circle(x,y,rx,ry,(183,200,223),alpha,10)
def city(pic):
    # Fixed world-space layered silhouettes, translated a little with
    # camera displacement for genuine depth. No flat screen sticker.
    l,t,r,b=pic.view.bounds
    for layer in range(3):
        rng=random.Random(923+layer)
        z=6+layer*3;batch=pic.batch("Distant city / depth "+str(layer),z)
        horizon=768+layer*19;coef=(.14,.35,.57)[layer]
        shift=(pic.view.x-470)*(1-coef)
        x=-1250;index=0
        while x<2000:
            w=rng.uniform(26,70)*(1+layer*.17)
            h=rng.uniform(45,210)*(1+layer*.14)
            detail=random.Random(8901+layer*1000+index)
            xx=x+shift
            c=mix((53,61,82),(21,29,44),layer/2)
            if xx+w>l-100 and xx<r+100:
                batch.quad(xx,horizon-h,w,h,c,mix(c,(15,24,37),.38))
                batch.quad(xx+w*.83,horizon-h,w*.17,h,mix(c,(8,14,26),.26))
                if detail.random()<.32:batch.line((xx+w*.38,horizon-h),(xx+w*.38,horizon-h-detail.uniform(6,18)),1.1,c,1,False)
                for yy in range(int(horizon-h+12),int(horizon-6),15):
                    for k in range(max(1,int((w-8)/11))):
                        wx=xx+6+k*11
                        if detail.random()<(.28,.22,.17)[layer]:
                            warm=detail.random()<.57
                            batch.quad(wx,yy,3.4+layer*.65,5.2,(182,146,99) if warm else (105,147,166),alpha=(.29,.40,.48)[layer])
            x+=w+rng.uniform(6,16);index+=1
    haze=pic.batch("Distance / quiet horizontal haze",16)
    haze.quad(l-5,752,r-l+10,66,(95,107,126),(35,47,65),.22)
def gorge(pic):
    l,t,r,b=pic.view.bounds
    deep=pic.batch("Gorge / cool lower depth",18)
    deep.quad(l-15,842,r-l+30,max(120,b-842+30),(17,28,45),(7,13,25))
    # Broad uneven rock faces remain behind the foreground decking.
    for side in (-1,1):
        cx=310 if side<0 else 630
        face=pic.batch("Gorge / layered cliff "+str(side),21)
        far=cx+side*280
        pts=[(cx,G+5),(far,G+5),(far,G+570),(cx+side*60,G+570),(cx+side*30,G+355),(cx-side*8,G+192)]
        face.poly(pts,[rgba((48,57,72)),rgba((29,39,55)),rgba((12,20,33)),rgba((17,26,40)),rgba((26,37,52)),rgba((35,46,62))])
        rng=random.Random(123+side)
        for i in range(18):
            x=cx+side*rng.uniform(10,246);y=G+rng.uniform(30,480)
            face.line((x,y),(x+side*rng.uniform(8,29),y+rng.uniform(22,79)),rng.uniform(1.3,3.2),(66,78,94),.26,False)
    water=pic.batch("Gorge / distant water glints",23)
    for i in range(28):
        y=G+377+i*8
        x=463+71*sin(i*1.83)
        w=32+62*(.5+.5*cos(i*.79))
        water.radial(x,y,w,2.3,(95,126,155),.14,3,22)
def deck_shape(pic,x0,x1,name,z=45):
    b=pic.batch(name,z)
    # Side-view top contact plane at G. No false mirror across the gap.
    b.quad(x0,G,x1-x0,16,(95,108,123),(44,56,73))
    b.quad(x0,G+16,x1-x0,42,(38,50,66),(22,31,46))
    b.line((x0,G+.8),(x1,G+.8),1.3,(165,177,188),.82,False)
    for x in range(int(x0)+12,int(x1),34):
        b.line((x,G+5),(x,G+13),1.0,(46,60,78),.7,False)
        b.circle(x,G+27,2.2,2.2,(112,126,139),.78,12)
    return b
def lamp(pic,x,y):
    b=pic.batch("Deck / practical lamp "+str(x),39)
    b.line((x,G),(x,y),3.7,(59,75,94))
    b.line((x,y),(x+18,y-5),3.5,(67,82,101))
    b.quad(x+13,y-8,20,7,(110,119,129),(55,67,84))
    b.quad(x+15,y-2,17,2.6,(239,209,148))
    q=pic.batch("Deck / selective warm practical glow "+str(x),40)
    q.radial(x+24,y,39,33,(242,197,121),.19,5,30)
    q.radial(x+23,G-2,79,14,(224,183,113),.16,4,36)
def fixed_decks(pic):
    deck_shape(pic,-950,310,"Deck / left platform")
    deck_shape(pic,430,490,"Deck / isolated middle platform")
    deck_shape(pic,630,1800,"Deck / far platform")
    post=pic.batch("Deck / deep structural silhouettes",36)
    for x in (-250,80,268,444,480,670,840,1030):
        post.quad(x,G+24,12,285,(34,46,63),(15,24,39))
        post.line((x+3,G+32),(x-32,G+118),6,(44,57,73),1,False)
    # Background railings only on safe platforms; keep gap and action clear.
    rails=pic.batch("Deck / rear rails",42)
    for a,z in ((-850,255),(690,1700)):
        rails.line((a,G-53),(z,G-53),3.2,(70,86,104),.88,False)
        rails.line((a,G-31),(z,G-31),2.1,(48,64,82),.87,False)
        for x in range(a,z,49):
            rails.line((x,G-53),(x,G),2.6,(63,79,96),1,False)
    lamp(pic,119,G-156);lamp(pic,734,G-148)
    # Visible initial warning at each edge.
    edge=pic.batch("Deck / small warm edge marks",46)
    for a in (280,430,468,630):
        for i in range(3):
            x=a+i*7
            edge.poly([(x,G+3),(x+4,G+3),(x+1,G+13),(x-3,G+13)],rgba((202,158,74),.77))
def test_board(pic,p):
    if not p["test_board_visible"]:return
    b=pic.batch("Prop / loose board",54)
    ang=p["test_board_tilt"];drop=p["test_board_drop"]
    def q(v):return transform(v,309+8*smooth(drop/155),G+drop,1,ang)
    pts=[q(v) for v in ((-4,0),(32,0),(32,8),(-4,8))]
    b.poly(pts,[rgba((176,135,87)),rgba((198,154,98)),rgba((82,56,42)),rgba((110,78,51))])
    b.line(pts[0],pts[1],1.15,(220,181,128),.8,False)
    b.line(q((2,4)),q((29,5)),.8,(91,63,46),.8,False)
def deployed_span(pic,p,x0,x1,which):
    q=p["first_span_deploy" if which==1 else "second_span_deploy"]
    if q<=.001:return
    b=pic.batch("Prop / opening span "+str(which),50)
    # The animated panels are a stylized fictional visual metaphor.
    # Smoothly reveal from the already established platform, with
    # the same teal surface and light strip as the control cartridge.
    xend=lerp(x0+6,x1,q)
    h=10+4*sin(pi*q)
    b.poly([(x0,G),(xend,G),(xend,G+h),(x0,G+h)],
        [rgba((108,144,151)),rgba((134,174,175)),rgba((38,63,73)),rgba((48,81,88))])
    b.line((x0,G),(xend,G),1.55,(178,212,204),.96,False)
    for i in range(1,8):
        x=x0+(xend-x0)*i/8
        b.line((x,G+2),(x,G+h-1),1.2,(58,90,101),.84,False)
    # Quiet underside shapes follow visible span, not a full fixed bridge
    # while the prop is still closed.
    if q>.16:
        b.line((x0,G+h+2),(xend,G+h+2),2.8,(49,76,87),1,False)
def folded_panel(pic,f,p):
    q=p["first_span_deploy"]
    # The hand-carried object remains a visible control cartridge in its
    # receptacle after the span deploys; it never vanishes on the cut.
    b=pic.batch("Prop / carried teal cartridge and real hand grips",69)
    x,y=p["panel_center"]
    a=1.
    w=25;h=41
    b.quad(x-w*.5,y-h*.5,w,h,(99,143,149),(48,78,90),a)
    b.quad(x-w*.5+3,y-h*.5+3,w-6,h-6,(76,114,128),(39,62,76),a)
    for i in range(4):
        yy=y-h*.5+5+i*(h-10)/3
        b.line((x-9,yy),(x+9,yy),1.2,(147,191,191),a,False)
    for xx,yy in p["panel_grips"]:
        b.circle(xx,yy,3.0,3.0,(184,194,194),a,18)
    b.circle(x,y+14,2.5,2.5,(114,223,167) if q>=1 else (205,167,105),1,16)
def cartridge_socket(pic):
    b=pic.batch("Prop / permanent cartridge socket",65)
    b.quad(300,731,28,111,(49,68,83),(25,39,53))
    b.quad(299,730,30,46,(91,108,122),(43,57,70))
    b.quad(301,732,26,43,(23,38,51))
    b.line((300,777),(327,777),2.2,(105,125,138))
    b.line((314,779),(314,G-2),2.2,(72,97,113))
def latch(pic,p):
    # The small fictional control is visible from all shots. The
    # drawing's handle follows the same state as the hand constraint.
    b=pic.batch("Prop / middle platform control",66)
    b.quad(470,G-112,20,105,(72,89,105),(29,42,57))
    b.quad(473,G-108,14,19,(30,52,62))
    b.circle(479,G-95,2.9,2.9,(112,213,161) if p["second_span_open"] else (228,169,78),1,20)
    tip=p["latch"];pivot=(479,754)
    b.line(pivot,tip,4.2,(143,165,177))
    b.circle(*tip,4.,4.,(186,201,205),1,24)
    b.circle(*tip,2.2,2.2,(68,100,114),1,18)
def art(pic,f,s):
    sky(pic);city(pic);gorge(pic);fixed_decks(pic)
    p=s["props"]
    test_board(pic,p)
    deployed_span(pic,p,310,462,1);deployed_span(pic,p,462,630,2)
    cartridge_socket(pic);folded_panel(pic,f,p);latch(pic,p)
