"""No-render preflight of every actual R07 director control state.
Only drawing methods are disabled; camera/trajectory and actual IK math are
unchanged. This is not a claim about rendered visual quality."""
import sys,types,pathlib,json,math
root=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/"semantic_2d")]
sys.modules["bpy"]=types.ModuleType("bpy")
sys.modules["numpy"]=types.ModuleType("numpy")
import planar,full_story as s
class Null:
    def __getattr__(self,name):return lambda *a,**k:None
class Glyph:
    def text(self,*a,**kw):return 0
planar.Picture.batch=lambda *a,**k:Null()
planar.Picture.reflect=lambda *a,**k:None
s.AUDIT=True
for n in ("city","gantry","equipment","rocket","trails","nozzle_flame","flash"):
    setattr(s.legacy,n,lambda *a,**kw:None)
g=Glyph();limbs=0;contacts=0;maxerr=0.;margin=[];meeting=[];keys=[];min_clearance=1e9;scenes={}
for f in range(1800):
    p=s.picture(f,g);v=p.view
    assert all(math.isfinite(a) for a in (v.x,v.y,v.zoom)) and v.zoom>0,(f,v.__dict__)
    for l in p.audit["limbs"]:
        m,n=l["lengths"];assert abs(m/n-(19/18 if "arm" in l else 26/25))<1e-6,(f,l);limbs+=1
    for c in p.audit["contacts"]:maxerr=max(maxerr,c["error"]);contacts+=1
    if "typing_key_gaps" in p.audit:keys+=p.audit["typing_key_gaps"]
    if "speech_clearance_px" in p.audit:min_clearance=min(min_clearance,p.audit["speech_clearance_px"])
    if "high_five_gap" in p.audit:meeting.append(p.audit["high_five_gap"])
    event=p.audit.get("event",{})
    st=event.get("rocket_parts",[event["rocket"]] if event.get("rocket") else [])
    for q in st:
        h={"full":442.,"lower":306.,"upper":136.}[q.get("part","full")]
        pts=[v.screen(planar.transform((x,y),*q["nozzle"],q["scale"],q["angle"])) for x in (-22,22) for y in (-h,0)]
        m=min(min(x,720-x,y,1280-y) for x,y in pts)
        assert m>=6,(f,"airframe margin",m,q,v.__dict__)
        margin.append(m)
    scene=next(n for n,a,b in s.TIMELINE if a<=f<b)
    scenes[scene]=scenes.get(scene,0)+1
    if f%300==0:print("AUDIT_FRAME",f,flush=True)
assert maxerr<.2 and len(keys)==118 and min(keys)<.001 and max(keys)<=2.20001 and min(meeting)<.001
assert min_clearance>=10
report={"status":"R07_ALL_1800_STATE_CONTROLS_PASS_NOT_VISUAL_APPROVAL","frames":1800,"limbs_checked":limbs,"hand_targets":contacts,"max_hand_error":maxerr,"min_airframe_margin_logical_px":min(margin),"high_five_min_gap":min(meeting),"keyboard_gap_min_max":[min(keys),max(keys)],"minimum_console_text_clearance":min_clearance,"ignition_frame":882,"timeline":scenes}
p=pathlib.Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(report,indent=2)+"\n");print(report,flush=True)
