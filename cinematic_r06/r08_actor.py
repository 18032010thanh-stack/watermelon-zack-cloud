"""R08 authored 2D pose track over the existing fixed-length planar solver.
No new skeleton engine; no reference pixels. Foot placement is independent
of pose interpolation, and the prop owner supplies actual world contact points.
"""
from planar import *
from r08_direction import pose_at,POSES,FIELDS,shot_at

# Explicit support-foot changes in normalized rig units. Each swing travels
# from its last fixed support to the next; the other foot remains world locked.
FOOT_TRACKS={
    "setup":[(0,20,0,-1.),(20,42,1,22.)],
    "flight1":[(282,290,0,-23.),(294,303,1,0.)],
    "hero":[(844,855,0,-26.),(855,870,1,-3.)],
    "payoff":[(1591,1608,0,3.),(1608,1630,1,26.)],
}
def feet_at(f,base,ground,scale,face,track=None):
    offsets=[-11.,12.];lifts=[0.,0.]
    for start,end,i,target in FOOT_TRACKS.get(track,()):
        if f<start:break
        q=clamp((f-start)/(end-start))
        offsets[i]=lerp(offsets[i],target,smooth(q))
        if start<=f<end:lifts[i]=8.5*sin(pi*q)**2
    return [(base+face*offsets[i]*scale,ground-(4.65+lifts[i])*scale) for i in range(2)]
def neutral():
    return {**dict(zip(FIELDS,POSES["neutral"])),"hip_shift":0.}
def solve_pose(f,base,ground,scale,face,track=None,frame_offset=0,
               pose_override=None,contacts=None,feet_override=None):
    """Return exact rig joint positions. Contact entries {hand:(point,weight)}
    blend toward a real anchor; weight=1 is a hard contact and never clamped.
    frame_offset delays secondary performers' authored reaction.
    """
    sf=max(0,min(1799,f-frame_offset))
    p=pose_override or pose_at(sf) or neutral()
    s=float(scale);assert s>0 and face in (-1,1)
    x=base+face*p.get("hip_shift",0.)*s
    feet=feet_override or feet_at(sf,base,ground,s,face,track)
    hip_y=ground-p["hip_height"]*s
    # Preserve actual foot supports, allowing the pelvis to lower for
    # reach. A horizontally unreachable planted target is a design error.
    for foot in feet:
        dx=foot[0]-x;assert abs(dx)<50.9*s,(f,"foot horizontal reach",dx,s)
        hip_y=max(hip_y,foot[1]-sqrt((50.9*s)**2-dx*dx))
    hip=(x,hip_y)
    theta=math.radians(p["torso_lean_deg"])*face
    shoulder=(x+42*s*sin(theta),hip_y-42*s*cos(theta))
    phi=math.radians(p["head_tilt_deg"])*face
    head=(shoulder[0]+16*s*sin(phi),shoulder[1]-16*s*cos(phi))
    hands=[(shoulder[0]+face*p[k+"_hand_dx"]*s,shoulder[1]+p[k+"_hand_dy"]*s) for k in ("left","right")]
    hard={}
    for i,(anchor,w) in (contacts or {}).items():
        assert i in (0,1) and 0<=w<=1
        hands[i]=xy(hands[i],anchor,w)
        if w>=1-1e-7:hard[i]=anchor
    arms=[];legs=[]
    for i,target in enumerate(feet):
        knee,ankle,err=ik(hip,target,26*s,25*s,-face)
        assert err<.15,(f,"foot",i,err,hip,target)
        legs.append((knee,ankle,err))
    for i,target in enumerate(hands):
        elbow,palm,err=ik(shoulder,target,19*s,18*s,1 if target[0]>=shoulder[0] else -1)
        assert err<.15,(f,"hand",i,err,shoulder,target)
        arms.append((elbow,palm,err))
    return {"hip":hip,"shoulder":shoulder,"head":head,"feet":feet,"hands":hands,"arms":arms,"legs":legs,"hard_contacts":hard,"pose":p}
def soft_reflect(pic,b,ground,gain=.31,compression=.57):
    """Reflect actual artwork, then shorten its depth on the wet floor.
    Do not touch the original geometry or its contacts.
    """
    mirror=b.mirror(ground,"Reflection / "+b.name,40+b.z*.08,gain)
    out=[]
    for x,ny,z in mirror.v:
        d=max(0,-ny-ground);y=ground+d*compression
        # Restrained ripple distortion; original contact remains exact.
        x+=sin(d*.091+x*.017)*min(3.2,d*.026)
        out.append((x,-y,z))
    mirror.v=out
    pic.groups.append(mirror)
def draw_pose(pic,name,f,base,ground=842,scale=1.,face=1,track=None,
              frame_offset=0,pose_override=None,contacts=None,feet_override=None,
              rim=0.,draw=True):
    p=solve_pose(f,base,ground,scale,face,track,frame_offset,pose_override,contacts,feet_override)
    hip,sh,head=p["hip"],p["shoulder"],p["head"];s=scale
    b=pic.batch(name,70) if draw else None
    def ink(ps,w,col):
        if not draw:return
        if rim>.01:b.stroke([(x-face*.95*s,y-.24*s) for x,y in ps],(w+3.15)*s,(255,194,113),clamp(rim*.76))
        b.stroke(ps,(w+2.1)*s,(8,11,17));b.stroke(ps,w*s,col)
    for i,(knee,ankle,err) in enumerate(p["legs"]):
        ink([hip,knee,ankle,(ankle[0]+face*9*s,ankle[1]+s)],5.2,FAR if i==0 else WHITE)
        pic.audit["limbs"].append({"actor":name,"leg":i,"lengths":[dist(hip,knee),dist(knee,ankle)],"target_error":err})
    for i,(elbow,palm,err) in enumerate(p["arms"]):
        ink([sh,elbow,palm],5.1,FAR if i==0 else WHITE)
        pic.audit["contacts"].append({"actor":name,"hand":i,"target":p["hands"][i],"actual":palm,"error":err,"hard_prop_contact":i in p["hard_contacts"]})
        pic.audit["limbs"].append({"actor":name,"arm":i,"lengths":[dist(sh,elbow),dist(elbow,palm)]})
    ink([hip,sh,(head[0],head[1]+8*s)],5.9,WHITE)
    if draw:
        if rim>.01:b.circle(head[0]-face*1.12*s,head[1]-.18*s,12.3*s,12.4*s,(255,207,133),clamp(rim*.88),40)
        b.circle(*head,11.8*s,12*s,(8,11,17),n=40);b.circle(*head,10.6*s,10.8*s,WHITE,n=40)
        soft_reflect(pic,b,ground)
    return p
