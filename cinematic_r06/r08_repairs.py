"""Three distinct authored R08 repair actions, all in the same planar world.
The visible prop state and actual hand anchors are evaluated together.
"""
from planar import *
from r08_direction import camera_intent
from r08_actor import draw_pose,soft_reflect
from r08_art import ArtPicture,stage
from native_fx import puffs
G=842
def layout(f,attempt):
    if attempt==1:
        assert 327<=f<365
        q=.82*smooth((f-330)/14) if f<344 else .82+.18*smooth((f-344)/3)
        center=xy((284,G-75),(300,G-112),q)
        angle=lerp(-.40,0,q)
        def point(p):return transform(p,*center,1.,angle)
        grips=[point((-8,1)),point((8,1))]
        # Lift and seat, then release with a continuous handoff to the button.
        release=smooth((f-347)/5);press=smooth((f-353)/2)*(1-smooth((f-358)/6))
        contacts={0:(grips[0],1-release),1:(xy(grips[1],(307,G-96),release),max(1-release,press))}
        return {"center":center,"angle":angle,"grips":grips,"contacts":contacts,"seated":f>=347,"tested":f>=355,"press":press}
    if attempt==2:
        assert 530<=f<561
        q=smooth((f-530)/8)*(1-smooth((f-549)/10))
        board=xy((280,G-91),(284,G-104),smooth((f-530)/7))
        grip=(board[0]-3,board[1]+9)
        switch=(308,G-103)
        press=smooth((f-538)/3)*(1-smooth((f-549)/7))
        return {"board":board,"grip":grip,"switch":switch,"contacts":{0:(grip,1.),1:(switch,press)},"tested":f>=547,"press":press}
    assert attempt==3 and 745<=f<782
    pivot=(297,G-100)
    turn=.73*smooth((f-750)/15) if f<765 else .73+.27*smooth((f-765)/4)
    angle=lerp(-1.10,.65,turn)
    handle=(pivot[0]+12*cos(angle),pivot[1]+12*sin(angle))
    grip=(290,G-105)
    hold=1-smooth((f-769)/8)
    return {"pivot":pivot,"handle":handle,"angle":angle,"contacts":{0:(grip,hold),1:(handle,hold)},"locked":f>=769}
def draw_panel(pic,f,state):
    b=pic.batch("Repair01 / panel fixture and independent seated module",69)
    x,y=state["center"];a=state["angle"]
    b.quad(286,G-119,29,28,(81,96,113),(33,43,55))
    b.line((287,G-119),(287,G-108),2.6,(157,167,180))
    b.line((313,G-119),(313,G-108),2.6,(157,167,180))
    b.quad(285,G-103,32,10,(34,43,55),(20,25,34))
    b.circle(307,G-96,3,3,(123,220,154) if state["tested"] else RED,n=24)
    b.quad(269,G-67,28,4,(88,100,114),(40,48,61))
    def p(t):return transform(t,x,y,1,a)
    b.poly([p(t) for t in [(-11,-7),(11,-7),(11,7),(-11,7)]],rgba((64,76,93)))
    b.poly([p(t) for t in [(-10,-6),(10,-6),(10,-2),(-10,-2)]],rgba((201,209,216)))
    b.line(p((-10,4)),p((10,4)),2.8,(121,137,153))
    for dx in (-8,8):b.circle(*p((dx,1)),1.4,1.4,(225,226,221),n=20)
    soft_reflect(pic,b,G,.28,.58)
def draw_diagnostic(pic,f,state):
    b=pic.batch("Repair02 / diagnostic console and held clipboard",69)
    b.quad(303,G-128,32,104,(67,81,97),(28,38,51))
    b.quad(307,G-123,24,35,(16,30,33),(11,19,25))
    for i in range(5):
        yy=G-118+i*5
        b.line((310,yy),(327-(i%3)*3,yy),.85,(101,167,132),.88,False)
    b.circle(308,G-103,2.7,2.7,(164,187,183),n=20)
    b.circle(327,G-83,2.8,2.8,(111,211,142) if state["tested"] else RED,n=24)
    b.line((308,G-84),(308,G-72),2.1,(111,124,139))
    x,y=state["board"]
    b.quad(x-9,y-13,18,24,(109,88,67),(70,61,53))
    b.quad(x-7,y-11,14,19,(223,221,205))
    b.quad(x-3,y-14,6,3,(128,138,148))
    for i in range(4):b.line((x-4,y-7+i*4),(x+4-(i%2)*2,y-7+i*4),.65,(97,110,124),1,False)
    soft_reflect(pic,b,G,.28,.56)
def draw_lock(pic,f,state):
    b=pic.batch("Repair03 / assembly fitting and moving lock lever",69)
    b.quad(287,G-129,37,105,(72,87,102),(31,43,54))
    b.quad(290,G-123,30,23,(44,54,69),(26,33,46))
    b.line((292,G-116),(319,G-116),2,(154,165,180))
    x,y=state["pivot"];hx,hy=state["handle"]
    b.circle(x,y,10,10,(27,35,46),n=36)
    b.circle(x,y,7.4,7.4,(126,142,160),n=36)
    b.circle(x,y,4.2,4.2,(63,78,96),n=28)
    b.line((x,y),(hx,hy),4.1,(35,44,57))
    b.line((x,y),(hx,hy),2.6,(194,202,207))
    b.circle(hx,hy,3.2,3.2,(207,213,218),n=24)
    b.quad(289,G-108,4,8,(139,153,166))
    b.circle(317,G-80,3,3,(113,213,144) if state["locked"] else (221,156,66),n=24)
    soft_reflect(pic,b,G,.29,.58)
def repair_scene(f,glyph,attempt,draw=True):
    state=layout(f,attempt)
    anchor={"REPAIR"+str(attempt)+"_GROUP":(289,G-111)}
    cx,cy,z=camera_intent(f,anchor)
    pic=ArtPicture(View(cx,cy,z))
    if draw:
        stage(pic,f)
        (draw_panel if attempt==1 else draw_diagnostic if attempt==2 else draw_lock)(pic,f,state)
    pose=draw_pose(pic,"Elon / directed repair "+str(attempt),f,258,G,1.4,1,contacts=state["contacts"],draw=draw)
    if draw:
        # Three distinct actions remain visible even without the text.
        b=pic.batch("Editorial / short repair cue",111)
        if attempt==1 and state["tested"]:pic.text(b,glyph,"TRY AGAIN.",(360,118),22,WHITE,track=2,maxwidth=440)
        elif attempt==2 and state["tested"]:pic.text(b,glyph,"CHECKED.",(360,118),22,WHITE,track=2,maxwidth=440)
        elif attempt==3 and state["locked"]:pic.text(b,glyph,"READY.",(360,118),22,WHITE,track=2,maxwidth=440)
        if attempt==1:puffs(pic,"Repair / lingering rear haze",58).add(438,G-61,106,43,(115,122,139),.12*(1-smooth((f-327)/37)),13+f*.013)
    pic.audit["event"]={"scene":"REPAIR0"+str(attempt),"part_state":("TESTED" if state["tested"] else "SEATED" if state["seated"] else "LIFT") if attempt==1 else ("DIAGNOSTIC_CONFIRMED" if state["tested"] else "INSPECT") if attempt==2 else ("FITTING_LOCKED" if state["locked"] else "LOCKING"),"hard_prop_contacts":pose["hard_contacts"]}
    return pic
