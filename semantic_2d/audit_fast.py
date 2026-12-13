"""Fast CPU validation of exact director state, no Blender render required.
Only the drawing calls are stubbed; all joint and contact math stays unchanged."""
import sys,types,json,math,pathlib
sys.modules["bpy"]=types.ModuleType("bpy")
import planar,story
class Null:
    def __getattr__(self,name):return lambda *a,**k:None
planar.Picture.batch=lambda *a,**k:Null()
planar.Picture.reflect=lambda *a,**k:None
class Text:
    def text(self,*a,**k):return 0
maximum=0.;hand_count=0;limb_count=0;meeting=[];gaps=[]
for f in range(1800):
    p=story.picture(f,Text())
    for c in p.audit["contacts"]:
        maximum=max(maximum,c["error"]);hand_count+=1
    for l in p.audit["limbs"]:
        x,y=l["lengths"];expected=19/18 if "arm" in l else 26/25
        assert abs(x/y-expected)<1e-6,(f,l);limb_count+=1
    if "high_five_gap" in p.audit:meeting.append((f,p.audit["high_five_gap"]))
    if "typing_key_gaps" in p.audit:gaps+=p.audit["typing_key_gaps"]
assert min(v for f,v in meeting)<.001 and len(gaps)==118 and min(gaps)<.001 and max(gaps)<=2.20001
report={"status":"ALL_1800_STATE_CONTROLS_PASS_NOT_VISUAL_APPROVAL","frames":1800,"hand_targets":hand_count,"limbs_checked":limb_count,"max_hand_error":maximum,"high_five_min_gap":min(v for f,v in meeting),"keyboard_gap_min_max":[min(gaps),max(gaps)],"no_render":True}
out=pathlib.Path(sys.argv[1]);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+"\n");print(report)
