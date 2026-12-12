"""New story pilot. Reuse the pinned R01 engine; never edit its source/assets."""
import argparse, hashlib, json, math, os, sys
from pathlib import Path

FPS=30
SCALE=.8
GRIP_Z=1.36
CONTACT=1.6
TRANSFER=3.0
SHOTS=[
    ("M2_001",120,"classroom","A pupil leaves his bag; friend notices."),
    ("M2_002",120,"classroom","Friend bends, grips the bag, then stands."),
    ("M2_003",150,"corridor","Friend carries the bag down the corridor."),
    ("M2_004",210,"corridor","Friend returns the bag and they smile."),
]
def write_json(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--author",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    project=a.project.resolve();author=a.author.resolve();out=a.out.resolve()
    os.environ["R01_AUTHOR_ROOT"]=str(author)
    sys.path.insert(0,str(project/"scene"))
    import full_story as F
    assert (project/"assets/backpack_jtoastie.glb").is_file()
    def make(index):
        ident,count,location,desc=SHOTS[index]
        start=sum(s[1] for s in SHOTS[:index])
        return F.StoryScene({"id":ident,"in":start,"out":start+count,"set":location,
            "action":"master_v2_"+ident.lower(),"description":desc})
    def person(S,name,loc,yaw=0,face="neutral"):
        role,av=("pupil_denim","kai") if name=="friend" else ("pupil_greencap","pizza_guy")
        return S.person(name,role=role,avatar=av,loc=loc,yaw=yaw,face=face)
    def bag_world(pt,yaw=0):
        return F.world("schoolbag",(pt[0],pt[1],pt[2]-GRIP_Z),(0,0,yaw),(SCALE,)*3)
    def grip(actor,t,side="Right Arm"):
        return F.part_anchor(actor,t,side)
    def grip_pose(actor,duration):
        actor.nospring(["torso","arms","head","legs"],0,duration)
    def dist(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
    def attach(actor,t,side="Right Arm",yaw=None):
        if yaw is None:yaw=math.degrees(actor.world(t)["yaw"])
        return bag_world(grip(actor,t,side),yaw)
    def pick_setup(S):
        friend=person(S,"friend",(-7.5,3.0,0),face="worried")
        grip_pose(friend,S.duration)
        friend.key(0,{"arms.swing":5,"head.nod":8})
        # Solve bend so native grip reaches top of real 1.7-unit bag at .8 scale.
        # Fixed pose calibration is an offline solver, not a visual approval.
        temp=make(1);probe=person(temp,"friend",(-7.5,3.0,0))
        lo,hi=-60.,0.
        for _ in range(24):
            mid=(lo+hi)/2
            probe.key(0,{"torso.pitch":25,"legs.swing":mid,"rarm.swing":20,"rarm.raise":0})
            temp.prepare()
            if grip(probe,0)[2]>GRIP_Z+.004:hi=mid
            else:lo=mid
        bend=(lo+hi)/2
        reach={"torso.pitch":25,"legs.swing":bend,"rarm.swing":20,"rarm.raise":0,"head.nod":9}
        friend.move(.35,1.0,reach)
        friend.key(CONTACT,reach)
        friend.move(CONTACT+.1,.9,{"torso.pitch":0,"legs.swing":0,"rarm.swing":82,"head.nod":0})
        friend.face(2.7,"happy")
        S.prepare()
        pos=grip(friend,CONTACT)
        assert abs(pos[2]-(GRIP_Z+.004))<.01,(bend,pos)
        return friend,pos,bend
    second=make(1)
    friend,rest,bend=pick_setup(second)
    second.prop("schoolbag","backpack",lambda t:bag_world(rest) if t<CONTACT else attach(friend,t,yaw=0))
    F.camera(second,(-6.7,3.0,2.4),(-3.7,13.5,5.3),52,(-6.7,3,2.6),(-3.7,13.1,5.2))
    first=make(0)
    owner=person(first,"owner",(-3.9,5.0,0),yaw=-90,face="happy")
    friend1=person(first,"friend",(-7.5,3.0,0))
    F.walk_for(owner,0,8.3,5.0,3.1,gait="walk",stop=False)
    F.pose(friend1,.1,{"head.turn":-20,"head.nod":-4},face="neutral")
    F.pose(friend1,2.1,{"head.turn":-23,"head.nod":20,"rarm.swing":15},face="shock",dur=.3)
    friend1.face(3.2,"worried")
    first.prop("schoolbag","backpack",lambda t:bag_world(rest))
    F.camera(first,(-4.6,4.0,2.9),(-4.6,24.0,7.6),55,(-6.6,3.2,2.8),(-6.6,20.0,6.8))
    third=make(2)
    friend3=person(third,"friend",(-1.5,-14.0,0),face="worried")
    owner3=person(third,"owner",(1.5,-3.0,0),yaw=90)
    friend3.key(0,{"arms.swing":82,"arms.raise":-6,"torso.pitch":6,"head.nod":-4})
    friend3.nospring("arms",0,third.duration)
    F.walk_for(friend3,.15,-1.5,-3.0,3.4,gait="carry",stop=False)
    friend3.face(3.6,"happy")
    F.pose(owner3,2.8,{"head.turn":0,"head.nod":-3},face="shock",dur=.2)
    third.prop("schoolbag","backpack",lambda t:attach(friend3,t))
    F.camera(third,(-.6,-9,3.0),(-2,5.5,6.2),55,(0,-3.3,3.1),(-2,10,6))
    fourth=make(3)
    giver=person(fourth,"friend",(-1.5,-3,0),yaw=-90,face="happy")
    receiver=person(fourth,"owner",(1.5,-3,0),yaw=90,face="worried")
    grip_pose(giver,fourth.duration);grip_pose(receiver,fourth.duration)
    giver.key(0,{"rarm.swing":82,"rarm.raise":0,"head.turn":-25})
    receiver.key(0,{"larm.swing":0,"larm.raise":0,"head.turn":25})
    gp={"rarm.swing":90,"rarm.raise":0,"rarm.twist":0}
    rp={"larm.swing":90,"larm.raise":0,"larm.twist":0}
    giver.move(.8,1.4,gp);receiver.move(1.0,1.2,rp)
    giver.key(TRANSFER+.2,gp);receiver.key(TRANSFER+.2,rp)
    giver.move(TRANSFER+.2,.8,{"rarm.swing":5})
    receiver.move(TRANSFER+.2,.8,{"larm.swing":45})
    giver.face(.25,"talk");giver.face(1.5,"happy")
    receiver.face(3.4,"talk");receiver.face(4.8,"happy")
    receiver.move(5.0,.4,{"head.nod":8});receiver.move(5.45,.4,{"head.nod":-2})
    fourth.prop("schoolbag","backpack",lambda t:attach(giver,t,yaw=0) if t<TRANSFER else attach(receiver,t,"Left Arm",yaw=0))
    F.camera(fourth,(0,-3.5,3.0),(0,-16.2,5.3),52,(0,-3.5,3.0),(0,-15.5,5.2))
    fourth.prepare()
    handgap=dist(grip(giver,TRANSFER),grip(receiver,TRANSFER,"Left Arm"))
    assert handgap<.08,handgap
    report={"status":"BAKE_TECHNICAL_ONLY","source_pin":"709befbdfc002d8065014fffa1e86fe174f5b930","fps":FPS,
      "pickup_contact_gap":abs(rest[2]-GRIP_Z-.004),"handoff_contact_gap":handgap,
      "pickup_leg_swing_deg":bend,"pickup_torso_pitch_deg":25,"reference_alignment":"NOT_APPLICABLE_NEW_STORY","visual":"NOT_REVIEWED",
      "audio":"PENDING","shots":[]}
    jobs=[]
    for S,(ident,count,location,desc),key in zip([first,second,third,fourth],SHOTS,[18,49,85,91]):
        d=S.bake(FPS)
        assert len(d["frames"])==count
        meta=d["r01"]
        meta["world_parameters"]="New original pilot using reused R01 assets; no source timeline alignment."
        meta["source_action"]="master_v2_"+ident.lower()
        assert all(len(f["actors"])>=1 for f in d["frames"])
        props=meta["prop_frames"]
        assert len(props)==count and all(len(f["props"])==1 for f in props)
        coords=[f["props"][0]["loc"] for f in props]
        assert all(math.isfinite(v) for xyz in coords for v in xyz)
        max_step=max(dist(x,y) for x,y in zip(coords,coords[1:]))
        assert max_step<.35,(ident,max_step)
        path=out/"bakes"/(ident+".json")
        write_json(path,d)
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        report["shots"].append({"id":ident,"set":location,"frames":count,"bake_sha256":sha,
           "max_prop_displacement_per_frame":max_step,"native_keyframe":key,"description":desc})
        jobs.append({"id":ident,"proof":"story","shot_id":ident,"bake":str(path.relative_to(project)),
             "bake_sha256":sha,"frame_list":[key]})
    assert sum(x["frames"] for x in report["shots"])==600
    write_json(out/"technical.json",report)
    config={"task_id":"master_v2_bag_pilot","phase":"native_canary","fps":FPS,"resolution":"1080x1920",
      "samples":24,"quality":"final","render_profile":"shadow_budget_1_6","dof":0,"blur":0,
      "keep_frames":True,"assemble":False,"jobs":jobs,"visual_status":"NOT_REVIEWED"}
    write_json(out/"native_config.json",config)
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
