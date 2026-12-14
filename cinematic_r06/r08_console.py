"""R08 CRT shot: retain verified keyboard/casing, author read/type/stop/decide.
The original semantic desk art is reused; hands follow the actual key anchors.
"""
from planar import *
from r08_art import ArtPicture
from r08_actor import draw_pose
from r08_direction import camera_intent
G=842
def control_room(f,glyph,draw=True):
    # Deliberate side-on 2D shot: no perspective workstation geometry.
    q=smooth((f-782)/59);pic=ArtPicture(View(*camera_intent(f,{"CONSOLE_GROUP":(365,694)})))
    b=pic.batch("Control room / wall gradient",0)
    b.quad(0,0,W,H,(9,11,22),(18,21,31))
    b.quad(34,250,652,575,(21,25,37),(12,15,22))
    for x in (54,232,410,588):b.line((x,260),(x,825),2,(37,43,55),.65,False)
    # Broad window with actual distant flat silhouettes.
    win=pic.batch("Control room / night window",10);win.quad(64,291,592,243,(6,10,24),(24,27,48))
    rng=random.Random(407)
    for i in range(45):
        x=68+i*13;h=rng.uniform(22,87);win.quad(x,529-h,12,h,(12,17,29),(9,13,22))
        for j in range(int(h/9)):
            if rng.random()<.4:win.quad(x+4,525-j*9,1.8,2.2,(91,75,46),alpha=.7)
    win.quad(61,532,598,7,(80,84,93),(31,37,47))
    floor=pic.batch("Control room / polished floor",30);floor.quad(0,G,W,H-G,(19,22,30),(4,6,12))
    floor.line((0,G),(W,G),1.4,(74,79,91),.7,False)
    desk=pic.batch("Control desk / CRT / keyboard / chair",56)
    # At this close-up scale the character is larger, but limbs retain proportions.
    scale=1.52;x=258;hipy=G-44*scale
    seat=hipy+5
    desk.quad(219,seat,76,8,(70,74,82),(32,35,42))
    desk.line((228,seat+8),(228,G-3),5,(76,82,94))
    desk.line((285,seat+8),(285,G-3),5,(76,82,94))
    desk.line((224,seat-46),(224,seat+2),6,(65,70,81))
    desk.quad(299,G-117,230,9,(95,100,112),(37,42,51))
    for xx in (307,516):desk.line((xx,G-108),(xx,G-5),6,(76,83,96))
    # CRT screen front and side are drawn flat, with a shaded casing.
    desk.quad(393,G-233,104,116,(110,117,123),(55,61,74))
    desk.poly([(497,G-233),(512,G-220),(512,G-117),(497,G-117)],rgba((51,58,71)))
    desk.quad(402,G-224,85,94,(9,18,22),(14,29,31))
    for i in range(8):
        w=36+14*sin(i*2.1+f*.045)
        desk.quad(411,G-212+i*9,w,2,(77,166,131),alpha=.72)
    desk.quad(403,G-137,83,3,(110,143,129),alpha=.6)
    # Native cursor and a readable state change on the CRT; no image texture.
    desk.quad(411,G-140,32+29*q,1.8,(84,153,125),alpha=.75)
    if int((f-782)/6)%2==0:desk.quad(447+27*q,G-140,4,2.7,(163,223,175))
    desk.circle(490,G-126,2,2,(106,179,120))
    # Visible keyboard and distinct two keys touched by the two wrists.
    desk.quad(300,G-125,86,8,(74,79,90),(37,42,50))
    typing=smooth((f-786)/7)*(1-smooth((f-800)/4))+.96*smooth((f-806)/4)*(1-smooth((f-818)/5))
    wave=.5+.5*cos((f-782)*2*pi*3.75/30);p1=typing*wave;p2=typing*(1-wave)
    for i in range(10):
        press=(p1,p2)[i] if i<2 else 0
        desk.quad(303+i*8,G-128+press,5.7,3.2,(140,147,158))
    pic.reflect(desk,G,.37)
    # The original two keyboard targets and short-arm dimensions are retained.
    hands=[(305.85,G-128+p1-3.6*scale-3.2*(1-p1)),(313.85,G-128+p2-3.6*scale-3.2*(1-p2))]
    amount=typing
    pose=draw_pose(pic,"Elon / R08 read type decide",f,x,G,scale,1,
                   contacts={0:(hands[0],amount),1:(hands[1],amount)},
                   feet_override=[(x+20*scale,G-4.65*scale),(x+28*scale,G-4.65*scale)],draw=draw)
    pic.audit["typing_key_gaps"]=[dist(pose["hands"][i],hands[i])+3.2*(1-v) for i,v in enumerate((p1,p2))]
    if draw:
        glow=pic.batch("Monitor soft emission",64);glow.radial(414,G-177,112,89,(83,157,139),.085)
        if 793<=f<836:
            b=pic.batch("Speech / R08 anchored above actual head",110)
            sx,sy=pic.view.screen(pose["head"])
            y=max(165,sy-12*scale*pic.view.zoom-34)
            alpha=min(smooth((f-793)/3),smooth((836-f)/4))
            pic.text(b,glyph,"ONE MORE TRY.",(clamp(sx,120,600),y),23.33,(215,212,210),"MORE TRY.",2.,220,alpha,clamp((f-793)/5.4))
            pic.audit["speech_clearance_px"]=sy-12*scale*pic.view.zoom-(y+13)
            assert pic.audit["speech_clearance_px"]>=10
        if f<794:
            b=pic.batch("Editorial / brief console cue",111)
            pic.text(b,glyph,"FLIGHT 04 / PREPARATION",(360,85),20,WHITE,track=1.4,maxwidth=550,alpha=1-smooth((f-788)/6))
    pic.audit["event"]={"scene":"CONSOLE","typing_active":amount,"ready":f>=825}
    return pic

