"""Bo animation review: scene orchestration only, never reimplement author motion.
Engine checked out separately at the pinned author revision.
"""
from pathlib import Path
import sys, json, math, traceback
ENGINE = Path(__file__).resolve().parents[1] / "engine"
for sub in ("core", "moves", "camera"):
    sys.path.insert(0, str(ENGINE / "bounce" / sub))
import anim
import walk as W
import jump as J
import fall as F
import sit as SI
import act as A
import use as U
import propinfo

OUT = Path(__file__).resolve().parents[1] / "bo-review"
FPS = 24
T = .55
cases = []
def case(name, source, recipe, duration=2.4, *, az=30, el=22, distance=15, follow=True):
    cases.append((name, source, recipe, duration, az, el, distance, follow))

# Each recipe calls unmodified public functions from the pinned author engine.
for gait in ("walk","carry","stagger","scurry","run"):
    def locomotion(S,a,gait=gait):
        if gait=="carry":
            a.held=[["pizza_box",0,5]]
        end=W.walk(a,T,0,8,scene=S,gait=gait)
        S.duration=max(2.5,end+.65)
    case("walk_"+gait,"moves/walk.py:walk (gait="+gait+")",locomotion,az=55)
for angle in (45,90,180,-90):
    case("turn_"+str(angle).replace("-","minus"),"moves/walk.py:turn",lambda S,a,angle=angle: W.turn(a,T,angle,scene=S))
def turn_walk(S,a):
    end=W.walk(a,T,6,0,scene=S,gait="walk")
    S.duration=max(2.5,end+.65)
case("turn_into_walk","moves/walk.py:walk/turn",turn_walk,az=45)
def explicit_stop(S,a):
    t=W.walk(a,T,0,5,scene=S,stop_at_end=False)
    e=W.stop(a,t,scene=S)
    S.duration=max(2.5,e+.65)
case("walk_stop","moves/walk.py:walk/stop",explicit_stop,az=55)

for name,dx,dy in (("in_place",0,0),("forward",0,3),("side",3,0),("back",0,-3)):
    case("jump_"+name,"moves/jump.py:jump",lambda S,a,dx=dx,dy=dy:J.jump(a,T,dx=dx,dy=dy,scene=S),az=45,distance=16)
def chain(S,a):
    t=J.jump(a,T,dy=2,scene=S,recover=False)
    J.jump(a,t,dy=2,scene=S)
case("jump_chain","moves/jump.py:jump(recover=False)",chain,3,az=50,distance=17)
case("land","moves/jump.py:land",lambda S,a:J.land(a,T,scene=S))
case("land_heavy","moves/jump.py:land(heavy=1.5)",lambda S,a:J.land(a,T,scene=S,heavy=1.5))
case("hop","moves/jump.py:hop",lambda S,a:J.hop(a,T,scene=S))
case("tantrum_hops","moves/jump.py:tantrum_hops",lambda S,a:J.tantrum_hops(a,T,scene=S),3)
case("pop_up","moves/jump.py:pop_up",lambda S,a:J.pop_up(a,T,scene=S),2.4)
case("trip_fall","moves/fall.py:trip_fall",lambda S,a:F.trip_fall(a,T,scene=S),az=60,el=28)
case("fall_back","moves/fall.py:fall_back",lambda S,a:F.fall_back(a,T,scene=S),az=60,el=28)
case("death_drop","moves/fall.py:death_drop",lambda S,a:F.death_drop(a,T,scene=S),az=60,el=28)
case("hit_react","moves/fall.py:hit_react",lambda S,a:F.hit_react(a,T,scene=S),3.5)
case("collapse_sit","moves/fall.py:collapse_sit",lambda S,a:F.collapse_sit(a,T,scene=S),3)
for label,action in (("face_down",F.trip_fall),("back",F.fall_back),("seated",F.collapse_sit),("hurt",F.hit_react)):
    def recover(S,a,action=action):
        if action is F.hit_react: action(a,T,scene=S,hurt=.5)
        elif action is F.collapse_sit: action(a,T,scene=S,idle=.4)
        else: action(a,T,scene=S)
        F.get_up(a,1.8,scene=S)
    case("get_up_"+label,"moves/fall.py:get_up after "+action.__name__,recover,3.2,az=50,el=26)
for name,seat in (("floor",None),("low_box",dict(h=1.0)),("high_box",dict(h=1.55))):
    def seated(S,a,seat=seat):
        SI.sit(a,T,seat=seat,scene=S)
    case("sit_"+name,"moves/sit.py:sit",seated,2.5,az=45)
    for kind in ("unroll","pop"):
        def stand(S,a,seat=seat,kind=kind):
            SI.sit(a,.2,seat=seat,scene=S)
            SI.stand_up(a,1.5,kind=kind)
        case("stand_"+name+"_"+kind,"moves/sit.py:sit/stand_up("+kind+")",stand,3.2,az=45)
def sit_idle(S,a):
    t=SI.sit(a,.25,scene=S)
    SI.sit_idle(a,t,3.2)
case("sit_idle","moves/sit.py:sit_idle",sit_idle,3.5)
case("hold_alive","moves/sit.py:hold(alive)",lambda S,a:SI.hold(a,T,3.5,kind="alive"),4)
case("hold_dead","moves/sit.py:hold(dead)",lambda S,a:SI.hold(a,T,2.2,kind="dead"))
case("attitude","moves/sit.py:attitude",lambda S,a:SI.attitude(a,T))
# Named poses from source itself, excluding identical aliases only.
seen=set()
for name,pose in A.POSES.items():
    identity=json.dumps(pose,sort_keys=True)
    if identity in seen: continue
    seen.add(identity)
    case("pose_"+name,"moves/act.py:pose("+name+")",lambda S,a,name=name:A.pose(a,T,name))
for angry in (False,True):
    case("point_angry" if angry else "point_normal","moves/act.py:point",lambda S,a,angry=angry:A.point(a,T,angry=angry,scene=S))
for side in ("r","l"):
    case("wave_"+side,"moves/act.py:wave",lambda S,a,side=side:A.wave(a,T,side=side,scene=S))
case("shock","moves/act.py:shock",lambda S,a:A.shock(a,T,scene=S))
for side in ("r","l"):
    case("slap_"+side,"moves/act.py:slap",lambda S,a,side=side:A.slap(a,T,side=side,scene=S),2.4,az=45)
def lift(S,a):
    a.held=[["pizza_box",.55,2.0]]
    A.lift(a,T,scene=S)
    A.lift(a,1.65,up=False,scene=S)
case("lift_and_lower","moves/act.py:lift",lift,2.8)
case("weight","moves/act.py:weight",lambda S,a:A.weight(a,T,scene=S))
for quick in (False,True):
    case("nod_quick" if quick else "nod","moves/act.py:nod",lambda S,a,quick=quick:A.nod(a,T,quick=quick,scene=S))
case("look","moves/act.py:look",lambda S,a:A.look(a,T,turn=45,nod=12,tilt=8,scene=S))
for kind in ("scrub","headscrub","swat","tantrum"):
    case("loop_"+kind,"moves/act.py:loop("+kind+")",lambda S,a,kind=kind:A.loop(a,T,2.6,kind=kind,scene=S),3.2)
case("alive_layer","moves/use.py:alive_layer",lambda S,a:U.alive_layer(a,.15,3.2),3.5)
case("lie","moves/use.py:lie",lambda S,a:U.lie(a,T,0,0),2.5,az=55,el=32)
def sleep(S,a):
    S.props.append(dict(kind="box",pos=(0,0,0),size=(4,7,2.5),color="#9DA6AD"))
    U.lie(a,T,0,0,2.5,0,face="sleep")
    U.sleep_layer(a,1.2,5.1)
case("sleep","moves/use.py:lie/sleep_layer",sleep,5.4,az=55,el=34,distance=18)
def eat(S,a):
    a.held=[["cookie",0,3.5]]
    U.eat(a,T,3.1)
case("eat","moves/use.py:eat",eat,3.5)
def ride(S,a):
    U.ride(S,a,T,3.0,0,6)
case("ride_bike","moves/use.py:ride",ride,3.3,az=55,el=24,distance=18)
def give(S,a):
    b=S.actor("partner",avatar="mia",x=3.5,y=0,yaw=90)
    U.give(a,b,1.4,"pizza_slice")
case("give","moves/use.py:give",give,3.5,az=0,el=22,distance=19,follow=False)
def receive(S,a):
    b=S.actor("partner",avatar="mia",x=3.5,y=0,yaw=90)
    U.give(b,a,1.4,"pizza_slice")
case("receive","moves/use.py:give (Bo receiver)",receive,3.5,az=0,el=22,distance=19,follow=False)
def swing(S,a):
    S.props.append(dict(kind="lib",prop="swing_set",name="swings",pos=(2.2,-1.2,0),yaw=0,size=propinfo.size("swing_set")))
    seat=propinfo.seat(S.set,"swing1",S.props)
    t=SI.sit(a,T,seat=dict(seat,box=False),scene=S)
    U.hold_ropes(a,t)
case("hold_ropes","moves/use.py:hold_ropes",swing,3.0,az=35,el=18,distance=20,follow=False)

def main():
    OUT.mkdir(exist_ok=True)
    manifest=[]
    for name,source,recipe,duration,az,el,dist,follow in cases:
        try:
            S=anim.Scene(name,duration=duration,set_name="bo_review_stage")
            a=S.actor("bo",avatar="red",x=0,y=0,yaw=0)
            recipe(S,a)
            # Review-only camera; no modification to motion channels.
            S.cam=anim.Camera(tx=0 if follow else 1.2,ty=0,tz=2.8,dist=dist,az=az,el=el,fov=36)
            if follow: S.cam.follow(a,axes="xy")
            S.look={"haze":None}
            data=S.bake(FPS)
            assert len(data["frames"])==round(S.duration*FPS)
            assert data["actors"]["bo"]=="red"
            dest=OUT/name/"bake.json"
            anim.save(data,str(dest))
            manifest.append(dict(name=name,source=source,status="BAKED",fps=FPS,frames=len(data["frames"]),seconds=S.duration))
        except Exception as e:
            traceback.print_exc()
            manifest.append(dict(name=name,source=source,status="BAKE_FAIL",error=str(e)))
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("CATALOG",len(manifest),"BAKED",sum(x["status"]=="BAKED" for x in manifest))
    assert manifest
if __name__=="__main__": main()
