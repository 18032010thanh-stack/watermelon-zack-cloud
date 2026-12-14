"""R08 C06: execute actual integrated Python story states, including real
IK/props and camera geometry. Blender modules are stubbed only because no
render or material evaluation is requested here. Native proof is separate."""
import sys,pathlib,types,json,math
root=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/"semantic_2d")]
sys.modules["bpy"]=types.ModuleType("bpy")
sys.modules["numpy"]=types.ModuleType("numpy")
import planar
import r08_quality_story as s
from r08_direction import validate
class Glyph:
    def text(self,b,text,cx,cy,height,*args,**kwargs):return len(text)*height*.5
g=Glyph()
def verify(out):
    direction=validate();limbs=contacts=hard=0;maxerr=0.;gaps=[];minheight=1.;maxheight=0.;scene_counts={};failed=[];min_margin=1e9
    for f in range(1800):
        p=s.picture(f,g,draw=False);v=p.view
        assert all(math.isfinite(x) for x in (v.x,v.y,v.zoom)) and v.zoom>0,(f,v.__dict__)
        for l in p.audit["limbs"]:
            a,b=l["lengths"];assert abs(a/b-(19/18 if "arm" in l else 26/25))<1e-6,(f,l);limbs+=1
        for c in p.audit["contacts"]:
            err=c["error"];maxerr=max(maxerr,err);contacts+=1;hard+=int(c.get("hard_prop_contact",False));assert err<.15,(f,c)
        e=p.audit["event"];scene=s.SHOTS[next(i for i,q in enumerate(s.SHOTS) if q["start"]<=f<q["end"])]["id"]
        scene_counts[scene]=scene_counts.get(scene,0)+1
        if 841<=f<=882:
            q=e["hero_projected_height"]/1280;minheight=min(minheight,q);maxheight=max(maxheight,q);assert .48<=q<=.58,(f,"hero",q)
        if "failed_caption" in e and e["failed_caption"]:
            assert (e["scene"]=="FLIGHT02" and f>=486 and e["rocket_parts"][-1]["thrust"]<=.001) or (e["scene"]=="FLIGHT03" and f>=689), (f,e)
            failed.append((f,e["failed_caption"]))
        if "high_five_gap" in p.audit:gaps.append(p.audit["high_five_gap"])
        if f==1640:assert p.audit["high_five_gap"]<.001
        if f>=1558:
            a1,a2,a1p,a2p,meet,w=s.payoff_layout(f)
            # World-space silhouette spacing and real hand reach.
            assert planar.dist(a1p["head"],a2p["head"])>=23.6*1.3+10,(f,"heads overlap")
            feet1=max(p[0]+9*1.3 for p in a1p["feet"])
            feet2=min(p[0]-9*1.3 for p in a2p["feet"])
            assert feet2-feet1>=10,(f,"feet overlap",feet2-feet1)
        if f==689:assert e["stage_gap"]<.001
        if f==677:assert e["stage_gap"]>20
        if f==486:assert e["rocket_parts"][-1]["thrust"]<=.001
        if f==882:assert e["rocket"]["thrust"]>0
        if f==881:assert e["rocket"]["thrust"]==0
        if e.get("orbit_radius_error") is not None:assert e["orbit_radius_error"]<.01
        # Only check selected camera subjects. Deliberate close crops of
        # lower stage or prelaunch rocket are not failures.
        st=e.get("rocket_parts",[e["rocket"]] if e.get("rocket") else [])
        if f>=100 and st:
            if 455<=f<530 or 1185<=f<1336:st=st[-1:]
            for state in st:
                xy=[v.screen(a) for a in s.bounds(state)]
                m=min(min(x,720-x,y,1280-y) for x,y in xy)
                min_margin=min(min_margin,m);assert m>=8,(f,"selected rocket out of frame",m)
        if f%300==0:print("R08_CONTROL_FRAME",f,flush=True)
    assert len(failed)>0 and min(gaps)<.001
    # Real geometry construction with stub glyphs on critical frames catches
    # missing calls, geometry exceptions and invalid material inputs before
    # spending native render minutes. This does not evaluate Blender shaders.
    geometry=[]
    for f in (84,174,270,294,297,303,313,326,327,331,339,347,355,364,486,536,541,547,689,750,765,769,790,804,812,834,881,882,894,920,960,1020,1035,1039,1044,1058,1061,1092,1155,1200,1430,1598,1615,1637,1640,1642,1643,1675,1750,1799):
        p=s.cull(s.picture(f,g,draw=True));assert p.groups,(f,"empty scene")
        for b in p.groups:
            if isinstance(b,planar.Batch):
                assert len(b.v)==len(b.c) and len(b.faces)==len(b.material),(f,b.name)
                assert all(math.isfinite(v) for row in b.v for v in row),(f,b.name)
        geometry.append({"frame":f,"groups":len(p.groups)})
        print("R08_GEOMETRY_FRAME",f,len(p.groups),flush=True)
    d={"status":"R08_CORRECTED_CONTROL_AND_GEOMETRY_PASS_NOT_VISUAL_APPROVAL","direction":direction,"frames":1800,"limbs":limbs,"hand_targets":contacts,"hard_contacts":hard,"max_hand_error":maxerr,"min_selected_airframe_margin":min_margin,"hero_height_fraction":[minheight,maxheight],"min_highfive_gap":min(gaps),"first_failed02_caption":next(f for f,x in failed if x=="FAILED 02"),"first_failed03_caption":next(f for f,x in failed if x=="FAILED 03"),"geometry_frames":geometry,"scene_counts":scene_counts}
    p=pathlib.Path(out);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+"\n");print(d,flush=True)
if __name__=="__main__":verify(sys.argv[1])
