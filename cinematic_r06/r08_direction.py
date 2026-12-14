"""R08 direction contract. Deterministic, independent frame evaluation.
The shot data is authored screen composition, not recovered camera metadata.
No production artwork or state is inferred from reference pixels.
"""
from pathlib import Path
import json,math
from bisect import bisect_right
DATA=json.loads(Path(__file__).with_name("r08_direction.json").read_text())
SHOTS=DATA["shots"];POSES=DATA["poses"];EVENTS={e["id"]:e for e in DATA["events"]}
FIELDS=DATA["pose_fields"];STARTS=[s["start"] for s in SHOTS]
def clamp(v,lo=0.,hi=1.):return min(hi,max(lo,v))
def smooth(v):
    v=clamp(v);return v*v*(3-2*v)
def lerp(a,b,u):return a+(b-a)*u
def shot_at(f):
    if not 0<=f<DATA["frame_count"]:raise ValueError(f)
    return SHOTS[bisect_right(STARTS,f)-1]
def bracket(keys,f):
    if not keys:return None,None,0.
    if f<=keys[0]["f"]:return keys[0],keys[0],0.
    if f>=keys[-1]["f"]:return keys[-1],keys[-1],0.
    i=bisect_right([k["f"] for k in keys],f)-1
    a,b=keys[i],keys[i+1];return a,b,smooth((f-a["f"])/(b["f"]-a["f"]))
def pose_at(f):
    shot=shot_at(f);a,b,u=bracket(shot["pose_keys"],f)
    if a is None:return None
    values=[lerp(x,y,u) for x,y in zip(POSES[a["pose"]],POSES[b["pose"]])]
    # Contact is not guessed from a pose-name blend; actual prop positions
    # and explicit attachment windows are supplied by the story module.
    return {**dict(zip(FIELDS,values)),"hip_shift":lerp(a["hip_shift"],b["hip_shift"],u),"from_pose":a["pose"],"to_pose":b["pose"],"phase":u}
def camera_intent(f,anchors):
    """Convert authored screen placement to a world camera intent.
    anchors is a mapping of actual world positions for the current frame.
    Interpolate world camera targets after evaluating both active key anchors.
    Missing anchor raises rather than silently substituting a wrong subject.
    """
    a,b,u=bracket(shot_at(f)["camera_keys"],f)
    def view(k):
        x,y=anchors[k["target"]];sx,sy=k["screen"];z=k["zoom"]
        return (x-(sx-360)/z,y-(sy-640)/z,z)
    p,q=view(a),view(b)
    return tuple(lerp(x,y,u) for x,y in zip(p,q))
def fit_camera(intent,points,margin=(32.,100.,32.,100.)):
    """Safety fit only, preserving authored camera unless required.
    points are selected actual projected-object world extents, not all
    scene geometry. Deliberate crops must be declared by the story caller.
    """
    cx,cy,z=intent
    if not points:return intent
    l,t,r,b=margin
    minx=min(p[0] for p in points);maxx=max(p[0] for p in points)
    miny=min(p[1] for p in points);maxy=max(p[1] for p in points)
    z=min(z,(720-l-r)/max(1.,maxx-minx),(1280-t-b)/max(1.,maxy-miny))
    cx=clamp(cx,maxx-(360-r)/z,minx+(360-l)/z)
    cy=clamp(cy,maxy-(640-b)/z,miny+(640-t)/z)
    return cx,cy,z
def caption_for(event_id,f,confirmed):
    """A timed cue alone can never produce a failure/success caption.
    confirmed must come from actual deterministic scene geometry/state,
    e.g. visible upper thrust off plus coast, not merely f>=expected_frame.
    """
    event=EVENTS[event_id]
    if event["caption"] and f>=event["expected_frame"] and confirmed.get(event["visible_condition"],False):
        return event["caption"]
    return None
def validate():
    expected=0;ids=set();npose=ncam=0
    for shot in SHOTS:
        assert shot["start"]==expected and shot["end"]>expected,shot["id"]
        expected=shot["end"]
        assert shot["camera_keys"]
        for kind in ("pose_keys","camera_keys"):
            ff=[k["f"] for k in shot[kind]]
            assert ff==sorted(set(ff)) and all(shot["start"]<=f<shot["end"] for f in ff)
        for k in shot["pose_keys"]:assert k["pose"] in POSES
        for k in shot["camera_keys"]:assert k["zoom"]>0
        npose+=len(shot["pose_keys"]);ncam+=len(shot["camera_keys"])
        for e in shot["event_ids"]:
            assert e not in ids and shot["start"]<=EVENTS[e]["expected_frame"]<shot["end"]
            ids.add(e)
    assert expected==1800 and ids==set(EVENTS)
    assert EVENTS["HERO_IGNITION"]["expected_frame"]==882
    # All authored nominal hand targets are within the fixed 37-unit arm.
    # Real contacts/feet are validated again by the actual integrated rig.
    for name,p in POSES.items():
        assert len(p)==7 and math.hypot(*p[3:5])<37 and math.hypot(*p[5:7])<37,name
    for f in range(1800):
        p=pose_at(f)
        if p:assert math.hypot(p["left_hand_dx"],p["left_hand_dy"])<37 and math.hypot(p["right_hand_dx"],p["right_hand_dy"])<37
    assert caption_for("VISIBLE_ENGINE_CUT_02",500,{}) is None
    assert caption_for("VISIBLE_ENGINE_CUT_02",480,{"UPPER_ENGINE_OFF_AFTER_VISIBLE_FADE_AND_COAST":True}) is None
    assert caption_for("VISIBLE_ENGINE_CUT_02",500,{"UPPER_ENGINE_OFF_AFTER_VISIBLE_FADE_AND_COAST":True})=="FAILED 02"
    return dict(frames=expected,shots=len(SHOTS),events=len(EVENTS),poses=len(POSES),pose_keys=npose,camera_keys=ncam)
if __name__=="__main__":print(json.dumps(validate(),indent=2))
