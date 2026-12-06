"""Small adapters for the author's existing baked actor/prop format.
No scene construction, new rigs or timing estimation. No private story text.
Vehicle path uses sets.prop key convention (seconds,x,y,yaw degrees,z,pitch).
Actor bake loc is world XYZ; yaw is radians; joints remain authored by sit.py.
Seat root offset must come from actual cabin/pose QA, not guessed dimensions.
"""
import copy
import math

def _keyframes(path, fps):
    if not isinstance(fps,int) or fps<=0: raise ValueError("fps")
    keys=[]
    for key in path:
        if len(key)!=6: raise ValueError("explicit t,x,y,yaw,z,pitch required")
        t,x,y,yaw,z,pitch=map(float,key)
        if not all(map(math.isfinite,(t,x,y,yaw,z,pitch))) or t<0: raise ValueError("nonfinite/negative path")
        if abs(pitch)>1e-8: raise ValueError("actor bake supports yaw only; tilted vehicle requires measured full rig transform")
        f=round(t*fps)
        if keys and f<=keys[-1][0]:raise ValueError("path keys collide after frame quantization")
        keys.append((f,x,y,yaw,z))
    if len(keys)<2:raise ValueError("at least two path keys")
    return keys

def _sample(keys,i):
    if i<=keys[0][0]:return keys[0][1:]
    if i>=keys[-1][0]:return keys[-1][1:]
    for a,b in zip(keys,keys[1:]):
        if a[0]<=i<=b[0]:
            u=(i-a[0])/(b[0]-a[0])
            return tuple(a[j]+(b[j]-a[j])*u for j in range(1,5))
    raise AssertionError("unreachable")

def seat_track(bake, path, windows):
    """Copy bake; bind each already-posed seated actor to a measured local root.
    windows: actor, seat_id, start_frame/end_frame inclusive (zero-based),
    local_root=(x,y,z), local_yaw_deg. Path yaw is continuous/unwrapped.
    Do not alter actor entry/exit outside the explicitly authored windows.
    """
    out=copy.deepcopy(bake)
    keys=_keyframes(path,out["fps"]);frames=out["frames"]
    occupied=set(); actors=set()
    for w in windows:
        a=w["actor"];seat=w["seat_id"];start=w["start_frame"];end=w["end_frame"]
        if not seat or not isinstance(start,int) or not isinstance(end,int) or not (0<=start<=end<len(frames)) or start<keys[0][0] or end>keys[-1][0]:raise ValueError("invalid seated interval")
        sx,sy,sz=map(float,w["local_root"]);dyaw=float(w["local_yaw_deg"])
        if not all(map(math.isfinite,(sx,sy,sz,dyaw))):raise ValueError("nonfinite seat")
        for i in range(start,end+1):
            if (i,seat) in occupied or (i,a) in actors:raise ValueError("duplicate occupant or actor binding")
            occupied.add((i,seat));actors.add((i,a))
            st=frames[i]["actors"].get(a)
            if not st or not st.get("vis",True) or "joints" not in st:raise ValueError("missing visible authored seated pose")
            x,y,yaw,z=_sample(keys,i);r=math.radians(yaw);c,s=math.cos(r),math.sin(r)
            st["loc"]=(x+c*sx-s*sy,y+s*sx+c*sy,z+sz)
            st["yaw"]=math.radians(yaw+dyaw)
    return out

def shadow_step(active, *, night, off_street_owners, directly_lit_owners):
    """State transition over verified illumination events, not a lighting simulator.
    Caller derives actual street-lamp falling edges and owner membership from
    scene rays/beam coverage. Portable lights must never enter off_street_owners.
    Strong direct light to owner, not shadow, releases that owner's state.
    Simultaneous strong light takes precedence; one shadow per owner.
    """
    old=set(active);off=set(off_street_owners);lit=set(directly_lit_owners)
    if any(not isinstance(x,str) or not x for x in old|off|lit):raise ValueError("stable owner ids required")
    # No automatic new activation at daytime. Existing state changes only by
    # explicit release evidence; daylight is not an invented cure rule.
    new=(old|(off if night else set()))-lit
    return {"active":sorted(new),"detached":sorted(new-old),"returned":sorted(old-new)}


def vehicle_camera_layer(path, fps, start_frame, end_frame):
    """Use original Camera.layer() to translate an authored camera with its vehicle.
    Camera offsets and orbit/push remain authored by the engine. Do not also
    follow the stationary pre-bake actor in this interval. No camera auto-hide.
    Frame boundaries are explicit. For a cut, use a separate Camera instance.
    """
    keys=_keyframes(path,fps)
    if not (isinstance(start_frame,int) and isinstance(end_frame,int) and keys[0][0]<=start_frame<=end_frame<=keys[-1][0]):raise ValueError("camera interval outside path")
    def layer(t):
        frame=t*fps
        if frame<start_frame-1e-7 or frame>end_frame+1e-7:return {}
        x,y,_,z=_sample(keys,frame)
        return {"tx":x,"ty":y,"tz":z}
    return layer

def bake_bound_scene(scene, fps, path, windows):
    """Run the actual engine bake, then bind authored seated poses.
    Camera.follow() reads root channels, not final bound positions. Reject
    stale follows during seated windows; author vehicle_camera_layer instead.
    Caller must check actor/prop contact and camera framing after binding.
    """
    cams=[scene.cam]+[c for _,c in scene.cuts]
    for cam in cams:
        for follow in cam.follows:
            for w in windows:
                if follow["actor"].name==w["actor"] and follow["start"]<=w["end_frame"]/fps and follow["end"]>=w["start_frame"]/fps:
                    raise ValueError("camera follows unbound actor; use explicit vehicle camera layer")
    # Ensure the rendered prop actually uses this exact path, not a second
    # independently interpolated path. Multiple identical paths are ambiguous.
    matches=[p for p in scene.props if p.get("kind") in ("model","bus","lib") and p.get("path")==path]
    if len(matches)!=1:raise ValueError("one authored vehicle prop with exact path required")
    return seat_track(scene.bake(fps=fps),path,windows)
