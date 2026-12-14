"""THE LAST REP -- original WILLFORGE short.
Authored native 2.5D geometry; no image assets or reference pixel rendering.
EP01 Canvas + original actor drawing + native Cycles backend.
Music is privately cut from user-provided Fearless Funk, never in the repo.
"""
import math,random,sys,json,hashlib,argparse,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"discipline-stair"))
from canvas import Canvas,mix as colmix
from motion import _draw_actor
from render import BlenderCanvas
FPS=30
COUNT=886
AUDIO_START=25.846153846
BEAT=60/130
DROP=3.477
CUTS=(0.,DROP,DROP+16*BEAT,DROP+32*BEAT,DROP+48*BEAT,COUNT/FPS)
FLOOR=1340.
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(x):
    x=clamp(x);return x*x*(3-2*x)
def mix(a,b,u):return a+(b-a)*u
def blend(a,b,u):return tuple(mix(x,y,u) for x,y in zip(a,b))
def key(t,ks):
    if t<=ks[0][0]:return ks[0][1]
    for (a,p),(b,q) in zip(ks,ks[1:]):
        if t<=b:return mix(p,q,smooth((t-a)/(b-a)))
    return ks[-1][1]
def vadd(a,b):return (a[0]+b[0],a[1]+b[1])
def vsub(a,b):return (a[0]-b[0],a[1]-b[1])
def mul(a,k):return(a[0]*k,a[1]*k)
def norm(a):
    n=math.hypot(*a);return mul(a,1/max(n,1e-8))
def joint(a,b,l1,l2,side=1):
    delta=vsub(b,a);d=math.hypot(*delta)
    assert abs(l1-l2)-1e-5<=d<=l1+l2+1e-5,(a,b,d,l1,l2)
    u=norm(delta);v=(-u[1],u[0])
    along=(l1*l1-l2*l2+d*d)/(2*d)
    h=math.sqrt(max(0.,l1*l1-along*along))
    return vadd(a,vadd(mul(u,along),mul(v,h*side)))
def scene_state(t):
    i=next((j for j in range(5) if CUTS[j]<=t<CUTS[j+1]),4)
    local=t-CUTS[i]
    pulse=math.exp(-((local%BEAT)/.075)**2)
    if i==0:
        h=key(local,[(0,92),(.28,135),(.63,91),(1.08,185),(1.39,208),(1.80,101),(2.26,78),(2.70,111),(3.01,82),(3.45,72)])
        return i,local,h,0,pulse,False
    # Beat-aware nonconstant movement. One cycle = four beats for clean,
    # two beats for explosive, four for single-arm control.
    period=(4 if i in (1,3,4) else 2)*BEAT
    u=(local%period)/period
    if i==1:
        h=key(u,[(0,232),(.16,206),(.50,91),(.63,91),(.88,232),(1,232)])
        return i,local,h,0,pulse,False
    if i==2:
        h=key(u,[(0,102),(.20,88),(.42,214),(.55,270),(.70,246),(.83,209),(1,102)])
        lift=key(u,[(0,0),(.41,0),(.55,70),(.65,62),(.80,0),(1,0)])
        return i,local,h,lift,pulse,False
    if i==3:
        h=key(u,[(0,229),(.28,160),(.53,95),(.66,95),(.94,229),(1,229)])
        return i,local,h,0,pulse,True
    # Last rep: deliberate descent and a decisive lockout; hold the victory.
    h=key(local,[(0,229),(.52,162),(1.15,94),(1.48,94),(2.14,229),(4,229)])
    return i,local,h,0,pulse,True

def pose(t):
    i,local,h,lift,pulse,single=scene_state(t)
    # Side-view rigid plank, feet planted and torso/leg lengths fixed.
    # Two-bone arm IK has actual wrist constraints, not sliding hands.
    near_ankle=(193.,FLOOR-37)
    far_ankle=(190.,FLOOR-34)
    mid=(191.5,FLOOR-35.5)
    dy=h-35.5
    shoulder=(mid[0]+math.sqrt(462**2-dy**2),FLOOR-h)
    axis=norm(vsub(shoulder,mid))
    hip=vsub(shoulder,mul(axis,194))
    neck=vadd(shoulder,mul(axis,24))
    head=vadd(shoulder,vadd(mul(axis,70),(0,-12)))
    p={"hip":hip,"shoulder":shoulder,"neck":neck,"head":head}
    for which,ankle,offset in (("near",near_ankle,0.),("far",far_ankle,30.)):
        knee=joint(hip,ankle,137,135,1 if which=="near" else -1)
        p[which+"_knee"]=knee;p[which+"_ankle"]=ankle
        p[which+"_toe"]=(ankle[0]+25,FLOOR-7)
        hand=(622.+offset,FLOOR-12-lift)
        if lift>0:
            # In the flight phase hands come together and then spread.
            hand=(mix(622.+offset,shoulder[0]+23+(-6 if which=="near" else 6),smooth(lift/60)),FLOOR-12-lift)
        if single and which=="far":
            hand=vadd(hip,(18,-58))
            elbow=joint(shoulder,hand,125,123,-1)
        else:
            elbow=joint(shoulder,hand,125,123,1)
        p[which+"_elbow"]=elbow;p[which+"_hand"]=hand
    return p,(i,local,h,lift,pulse,single)

rng=random.Random(24019)
BUILDINGS=[]
for k in range(35):
    depth=0 if k<18 else 1
    x=(k%18)*69-70+rng.randint(-24,24)
    w=rng.randint(42,104);h=rng.randint(85,360)
    wins=[(xx,yy,rng.random()) for xx in range(10,w-7,17) for yy in range(18,h-10,26) if rng.random()<.27]
    BUILDINGS.append((depth,x,w,h,wins))
RAIN=[(rng.uniform(-150,1250),rng.uniform(0,1920),rng.uniform(19,46),rng.uniform(370,650)) for _ in range(38)]
def sky(c,i,t):
    warm=(0,.04,.09,.34,.63)[i]
    # Opaque horizontal gradient strips preserve render speed. Native
    # geometry city silhouettes supply depth rather than a raster backdrop.
    for k in range(38):
        u=k/37
        a=colmix("#070c1b","#111c31",u)
        b=colmix("#171726","#604036",u)
        c.rect(-30,k*51,1140,53,colmix(a,b,warm),layer=-200+k*.01)
    c.glow(835,590,450,colmix("#315478","#e5a45b",warm),.17+.12*warm,layer=-199)
    if i>=3:
        c.circle(835,687,48,colmix("#9f7f68","#ffdb8f",warm),layer=-198)
    else:
        c.circle(833,543,35,"#abbac9",layer=-198)
        c.circle(846,532,34,"#131d31",layer=-197.9)
    for d,x,w,h,wins in BUILDINGS:
        y=1064+d*55-h
        x=x+(1 if d else .45)*math.sin(t*.22)*14
        c.rect(x,y,w,h+90,("#172130" if not d else "#0c121e"),layer=-180+d*5)
        c.rect(x+w*.82,y,w*.18,h+90,("#111a28" if not d else "#080e17"),layer=-179+d*5)
        for xx,yy,a in wins:
            if y+yy>1115:continue
            color=colmix("#445d73","#ad804b",a)
            c.rect(x+xx,y+yy,5,9,color,layer=-178+d*5)
    # Layered rooftop wall and railings with vanishing-plane floor.
    c.rect(-40,1090,1160,190,"#202733",layer=-60)
    c.rect(-40,1086,1160,15,"#454b54",layer=-59)
    for x in range(-20,1150,144):
        c.line([(x,1098),(x,1263)],"#111923",4,layer=-58)
    for y in (982,1019):
        c.line([(-40,y),(1120,y)],"#4b5563",7,layer=-57)
        c.line([(-40,y-3),(1120,y-3)],"#747d85",2,layer=-56)
    for x in range(10,1100,133):
        c.rect(x,930,8,160,"#394552",layer=-56)
    for k in range(22):
        u=k/21;c.rect(-20,1275+k*31,1120,33,colmix("#303640","#080d15",u),layer=-30+k*.001)
    for k in range(-4,8):
        x=540+k*156
        c.line([(540+(x-540)*.38,1275),(x,1925)],"#131c26",2,layer=-27)
    for y in (1344,1480,1660):
        c.line([(-30,y),(1110,y)],"#3d434a",3,layer=-26)
        c.line([(-30,y+4),(1110,y+4)],"#161b22",2,layer=-25)
    # Mat and shadow anchor the character. Stable scene geometry, no crawling
    # random details. Different stage lighting but same training area.
    c.polygon([(102,1298),(852,1298),(929,1384),(33,1384)],"#151b24","#52616b",2,layer=-5)
    c.polygon([(114,1305),(840,1305),(904,1374),(55,1374)],"#1c2630",layer=-4)
    for x in range(112,850,52):
        c.line([(x,1307),(x-20,1371)],"#24313c",1.6,layer=-3)
    c.ellipse(476,1354,340,26,"#10141b",layer=-2)
    # Floor reflection reduced to soft bands, not a second visible actor.
    c.ellipse(489,1385,260,21,"#35414d",layer=-1,opacity=.17)
    # Practical lamp left and a warm strip behind the training surface.
    c.rect(60,552,14,715,"#333d49",layer=-14)
    c.rect(53,549,28,22,"#566370",layer=-13)
    c.polygon([(58,550),(189,550),(205,574),(66,574)],"#414a55",layer=-13)
    c.rect(78,574,103,6,colmix("#c6d8ec","#f0c790",warm),layer=-12)
    c.glow(129,610,224,colmix("#97c6eb","#ffc489",warm),.22,layer=-11)
    c.polygon([(85,580),(182,580),(376,1274),(-18,1274)],"#9cc7eb",layer=-10,opacity=.032*(1-warm))
    # Low bench and two plates, not foreground clutter.
    c.rect(819,1187,165,19,"#303d49",layer=2)
    c.line([(842,1206),(821,1288)],"#26313c",11,layer=2)
    c.line([(960,1206),(979,1288)],"#26313c",11,layer=2)
    for x,y,r in [(947,1270,36),(903,1288,27)]:
        c.ellipse(x,y,r*.78,r,"#101824","#5a6673",3,layer=3)
        c.circle(x,y,r*.22,"#65737d",layer=4)
def rain(c,t,i):
    if i>1:return
    for x,y,l,s in RAIN:
        yy=(y+t*s)%1990-35;xx=x+(yy/20)%55
        c.line([(xx,yy),(xx-9,yy+l)],"#8aaac1",1.3,layer=130,opacity=.22 if i==0 else .12)
def render_frame(f):
    t=f/FPS;p,(i,local,h,lift,pulse,single)=pose(t)
    # Camera moves subtly within shots, never cuts mid-contact except on
    # music section boundaries. Text is drawn in screen space.
    zoom=[1.12,1.06,1.14,1.09,1.18][i]+.045*smooth(local/max(.1,CUTS[i+1]-CUTS[i]))
    zoom+=.012*pulse
    cam={"zoom":zoom,"cx":540,"cy":1130,"dx":-13*math.sin(local*.65),"dy":-35}
    c=Canvas(cam)
    sky(c,i,t)
    # Actual EP01 stick rig renderer. Single-arm rear limb is held at hip.
    _draw_actor(c,p,"hero",layer=70,scale=1.65)
    # Contact cues: thin bright rim, small dust or water ripples on impact.
    if lift<1 and i==2 and pulse>.18:
        for k in range(5):
            x=p["near_hand"][0]+(k-2)*14
            c.line([(x,FLOOR-4),(x+(k-2)*12,FLOOR-23-7*pulse)],"#d6c2a2",2.8,layer=80,opacity=.7*pulse)
    # On beat: subtle localized ground response, never blank-screen flash.
    c.glow(605,FLOOR-10,115,"#e9c594" if i>=3 else "#a0c5ea",.07*pulse,layer=81)
    rain(c,t,i)
    ui=Canvas()
    accent=["#efb8a0","#d7e9f9","#edc27f","#ffcf81","#f9dcaa"][i]
    ui.text(82,152,"WILLFORGE",29,"#aeb7c5",anchor="left",layer=200)
    ui.rect(82,188,94,5,accent,layer=200)
    day=[1,30,100,365,365][i]
    # Keep text in the Shorts-safe central area. Fast hook first, not logo intro.
    ui.text(540,298,f"DAY {day}",84,"#ffffff",layer=202)
    ui.text(540,426,["ONE MORE REP.","CONTROL.","EXPLOSIVE.","ONE ARM.","THE LAST REP."][i],51,accent,layer=202)
    if i==0:
        if local<1.2:sub="HE COULDN'T FINISH ONE."
        else:sub="HE TRIED AGAIN."
    elif i==1:sub="SHOW UP EVERY DAY."
    elif i==2:sub="TURN PAIN INTO POWER."
    elif i==3:sub="BUILT, NOT GIVEN."
    else:sub="YOU VS YOU."
    ui.text(540,540,sub,32,"#d6dde5",layer=203)
    ui.text(540,1560,["FAILURE","DISCIPLINE","POWER","MASTERY","KEEP GOING"][i],37,"#d2dbe4",layer=202)
    # Compact 4-day timeline.
    for k,dd in enumerate((1,30,100,365)):
        x=255+k*180;on=k<=min(3,i)
        ui.rect(x-60,1660,120,5,accent if on else "#46505b",layer=202)
        ui.text(x,1704,str(dd),24,"#e4e8ee" if on else "#697684",layer=202)
    # Letterboxed shadows only along extreme edges, actual vertical frame.
    ui.rect(0,0,1080,70,"#050910",layer=199,opacity=.6)
    ui.rect(0,1800,1080,120,"#050910",layer=199,opacity=.55)
    c.commands.extend(ui.commands)
    return c,dict(frame=f,day=day,shot=i,shoulder_h=h,hand_lift=lift,single_arm=single,commands=len(c.commands))
def validate():
    for f in range(COUNT):
        p,st=pose(f/FPS);i,local,h,lift,pulse,single=st
        for which in ("near","far"):
            a=p[which+"_ankle"];k=p[which+"_knee"]
            assert abs(math.dist(p["hip"],k)-137)<1e-5
            assert abs(math.dist(k,a)-135)<1e-5
            assert k[1]<FLOOR-17
            assert abs(math.dist(p["shoulder"],p[which+"_elbow"])-125)<1e-5
            assert abs(math.dist(p[which+"_elbow"],p[which+"_hand"])-123)<1e-5
            if not (which=="far" and single):
                assert abs(p[which+"_hand"][1]-(FLOOR-12-lift))<1e-6
        assert math.dist(p["shoulder"],p["hip"])>193.999
        c,m=render_frame(f)
        assert m["commands"]>150 and m["frame"]==f
        json.dumps(c.commands,allow_nan=False)
    print("ALL_886_POSE_AND_GEOMETRY_PASS",flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("--check",action="store_true");a.add_argument("--start",type=int,default=0);a.add_argument("--end",type=int,default=COUNT);a.add_argument("--frames");a.add_argument("--out",default="frames");a.add_argument("--width",type=int,default=1080);a.add_argument("--samples",type=int,default=8);a.add_argument("--threads",type=int,default=4)
    q=a.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    if q.check:validate();return
    fs=list(map(int,q.frames.split(","))) if q.frames else list(range(q.start,q.end))
    assert fs and len(set(fs))==len(fs) and all(0<=f<COUNT for f in fs)
    out=Path(q.out);out.mkdir(parents=True,exist_ok=True)
    r=BlenderCanvas(q.width,round(q.width*16/9),q.samples,q.threads)
    manifest=[]
    for f in fs:
        start=time.monotonic();c,m=render_frame(f)
        p=out/f"frame_{f:06d}.png";r.render(c,p,f)
        m.update(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,seconds=round(time.monotonic()-start,3))
        manifest.append(m);(out/"manifest.json").write_text(json.dumps(manifest,indent=2))
        print("FRAME_DONE",json.dumps(m),flush=True)
        if len(manifest)%8==0:
            r.clear()
            for mat in list(r.material_pool.values()):
                if mat.users==0:r.bpy.data.materials.remove(mat)
            r.material_pool.clear()
if __name__=="__main__":main()
