"""Actual 1080-state and critical geometry audit, no production render.
Stub only bpy import; the original planar IK and actual scene construction
are executed. Font and Blender shading are checked in native proof later.
"""
import sys,types,json,pathlib,math
ROOT=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT.parent/"semantic_2d"),str(ROOT.parent/"cinematic_r06")]
sys.modules["bpy"]=types.ModuleType("bpy")
sys.modules["numpy"]=types.ModuleType("numpy")
import planar,bridge_state,bridge_story
def verify(path):
    base=bridge_state.audit()
    count=0;maxerr=0.;scene_counts={};last=(0.,0.)
    for f in range(1080):
        s=bridge_state.layout(f)
        p=bridge_story.picture(f,draw=False)
        e=p.audit["event"];v=p.view
        assert all(math.isfinite(x) for x in (v.x,v.y,v.zoom)) and v.zoom>0
        assert e["first_span_deploy"]>=last[0]-1e-10 and e["second_span_deploy"]>=last[1]-1e-10
        last=e["first_span_deploy"],e["second_span_deploy"]
        for c in p.audit["contacts"]:
            maxerr=max(maxerr,c["error"]);count+=1;assert c["error"]<.15
        for k in ("hero","companion"):
            a=s[k]
            for q in [a["head"],a["hip"],a["shoulder"],*a["feet"],*a["hands"]]:
                assert all(math.isfinite(x) for x in q)
            for i,(knee,ankle,err) in enumerate(a["legs"]):
                assert abs(planar.dist(a["hip"],knee)-26*bridge_state.S)<1e-6
                assert abs(planar.dist(knee,ankle)-25*bridge_state.S)<1e-6
            for i,(elbow,palm,err) in enumerate(a["arms"]):
                assert abs(planar.dist(a["shoulder"],elbow)-19*bridge_state.S)<1e-6
                assert abs(planar.dist(elbow,palm)-18*bridge_state.S)<1e-6
        if f==129:
            assert s["props"]["test_board_attached"]
            assert any(310<pt[0]<=340 and abs(pt[1]-(bridge_state.G-4.65*bridge_state.S))<.01 for pt in s["hero"]["feet"])
        # A detached board must not disappear while still inside the view.
        if 155<=f<230:
            assert e["board_visible"] and not e["board_attached"]
            assert s["props"]["test_board_drop"]>=0
        if f==230:
            # Include conservative rotated-corner clearance.
            assert not e["board_visible"] and s["props"]["test_board_drop"]+bridge_state.G-50>v.bounds[3],(f,"board still in view")
        if f==404:assert e["first_span_open"] and e["first_span_deploy"]==1
        if f==610:assert e["second_span_open"] and e["second_span_deploy"]==1
        if f==905:assert e["palm_gap"]<.001
        if f==1079:assert e["fade"]==1
        scene_counts[e["scene"]]=scene_counts.get(e["scene"],0)+1
        if f%180==0:print("BRIDGE_STATE",f,flush=True)
    critical=(0,35,65,89,112,129,144,155,172,189,190,203,222,229,230,280,303,328,372,392,404,425,490,520,559,584,610,632,685,719,748,770,790,799,808,818,828,894,900,905,908,951,1024,1079)
    geom=[]
    for f in critical:
        p=bridge_story.cull(bridge_story.picture(f))
        assert p.groups
        for g in p.groups:
            assert isinstance(g,planar.Batch)
            assert len(g.v)==len(g.c) and len(g.faces)==len(g.material),(f,g.name)
            assert all(math.isfinite(x) for v in g.v for x in v),(f,g.name)
            assert all(0<=x<=1 for row in g.c for x in row),(f,g.name)
        geom.append({"frame":f,"groups":len(p.groups),"triangles":sum(len(g.faces) for g in p.groups)})
        print("BRIDGE_GEOMETRY",f,len(p.groups),flush=True)
    # Deterministic geometry for a given frame regardless of shard order.
    def signature(f):
        p=bridge_story.cull(bridge_story.picture(f))
        return [(g.name,g.v,g.c,g.faces,g.material) for g in p.groups]
    a=signature(490);signature(905);assert a==signature(490)
    report={"status":"THE_BRIDGE_INTEGRATED_PREFLIGHT_PASS_NOT_VISUAL_APPROVAL",**{k:v for k,v in base.items() if k!="status"},"hand_targets":count,"max_hand_error":maxerr,"geometry_frames":geom,"scene_counts":scene_counts,"deterministic_geometry":True,"audio":"UNSELECTED"}
    dest=pathlib.Path(path);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
if __name__=="__main__":verify(sys.argv[1])
