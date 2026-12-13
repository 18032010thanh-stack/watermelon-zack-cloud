"""Compare the R06 director with the exact completed R05B source.

This is a scene-command and state regression, not visual acceptance.
It produces a per-frame manifest and a conservative whole-shard reuse plan.
"""
import hashlib, importlib.util, json, math, sys
from pathlib import Path
import scene

ROOT=Path(__file__).resolve().parents[1]
BASELINE_COMMIT="e3074db47c1c36eedca92efe9a4eecc00ec9264e"
BASELINE_SOURCE="33bb2e213236f51eb169067f0ed67e19015bbd8ce4621e2810d983622bad58ab"
BASELINE_RUN=49109879518
base_path=Path(__file__).with_name("_baseline_r05b.py")
fx=Path(__file__).with_name("native_fx.py").read_bytes()
assert hashlib.sha256(base_path.read_bytes()+b"\0"+fx).hexdigest()==BASELINE_SOURCE
source=hashlib.sha256(Path(scene.__file__).read_bytes()+b"\0"+fx).hexdigest()
spec=importlib.util.spec_from_file_location("_baseline_r05b",base_path)
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
assert old.COUNT==scene.COUNT==1104 and old.FPS==scene.FPS==30

def digest(c):
    return hashlib.sha256(json.dumps(c.commands,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()

# Check actual geometry emission, not just labels in assembly6_7_state.
# No Blender import is required for this command-level evaluation.
original_rocket=scene.rocket
original_section=scene.silver_section
original_smoke=scene.smoke_segment
calls=[]
def rocket_probe(*args,**kw):
    n=kw.get("n",args[7] if len(args)>7 else None)
    if n in (4,6,7):calls.append(("rocket",n,tuple(args[1:5]),kw.get("gear"),kw.get("nose_lift",0.)))
    return original_rocket(*args,**kw)
def section_probe(*args,**kw):
    lower=kw.get("lower",args[5] if len(args)>5 else None)
    calls.append(("section",bool(lower),tuple(args[1:5])))
    return original_section(*args,**kw)
def smoke_probe(b,d,t,begin,end,cutoff):
    assert begin<=end<=cutoff+1e-9 and end<=t+1e-9
    assert any(abs(begin-a)<1e-9 and abs(cutoff-e)<1e-9 for a,e in scene.emission_intervals(d))
    return original_smoke(b,d,t,begin,end,cutoff)
scene.rocket=rocket_probe
scene.silver_section=section_probe
scene.smoke_segment=smoke_probe
rows=[];changed=[];assembly_rows=[]
retest={0,92,180,244,245,250,266,345,440,489,490,512,640,641,654,710,803,805,835,854,855,857,858,859,869,870,871,877,878,887,888,890,891,899,900,929,930,945,1050,1103}
for f in range(1104):
    calls.clear()
    c,m=scene.assemble(f);h=digest(c);seen=list(calls)
    assert m["frame"]==f and m["commands"]==len(c.commands)>100
    assert all(math.isfinite(float(x)) for x in m["camera"])
    oldc,oldm=old.assemble(f);previous=digest(oldc)
    if h!=previous:changed.append(f)
    t=f/30
    active=next((d for d in scene.FLIGHTS if d["start"]<=t<d["end"]),None)
    assert m["engine"]==(scene.engine_level(active,t) if active else 0.)
    for d in scene.FLIGHTS:
        hist=scene.emission_history(d,t)
        for a,end,e in hist:assert a< t and a<=end<=e and end<=t+1e-9
        if not any(a<=t<e for a,e in scene.emission_intervals(d)):
            assert scene.engine_level(d,t)==0.
    # Validate actual geometry calls during the two newly measured hoists.
    if 356<=f<430:
        four=[x for x in seen if x[0]=="rocket" and x[1]==4]
        assert len(four)==int(f>=359),(f,four)
    if 710<=f<771:
        six=[x for x in seen if x[0]=="rocket" and x[1]==6]
        assert len(six)==int(f>=716),(f,six)
        if six:
            if f<745:assert six[0][4] is None,(f,six)
            elif f<750:assert six[0][4]>0,(f,six)
            else:assert six[0][4]==0.,(f,six)
    if 855<=f<930:
        st=m["assembly"]
        cap=[x for x in seen if x[0]=="rocket" and x[1]==6]
        boost=[x for x in seen if x[0]=="rocket" and x[1]==7]
        sections=[x[1] for x in seen if x[0]=="section"]
        assert len(cap)==1 and st["capsules"]==1,(f,seen,st)
        assert len(boost)==int(f>=888),(f,seen)
        expected=[] if f<858 or f>=888 else ([True,False] if f>=870 else [True])
        assert sections==expected,(f,sections,expected)
        assert st["capsule_docked"]==(f>=900)
        assert all(math.isfinite(v) for v in cap[0][2]) and min(cap[0][2][2:])>0
        assembly_rows.append(dict(frame=f,phase=st["phase"],capsule=cap[0],booster=boost,sections=sections))
    if f in retest or f in (356,359,360,372,378,408,420,430,482,486,491,497,505,512,513,714,715,716,720,732,744,745,747,750,770,771):
        calls.clear()
        c2,m2=scene.assemble(f)
        assert digest(c2)==h and m2==m and calls==seen,("non deterministic",f)
    rows.append(dict(frame=f,r05b=previous,r06=h,changed=h!=previous,engine=m["engine"],assembly=m["assembly"]))
    if f%60==0:print("R06_COMPARE",f,"changed",len(changed),flush=True)
assert changed, "Revision generated identical commands"
d4=next(d for d in scene.FLIGHTS if d["n"]==4)
angles=[scene.flight(d4,f/30)[2] for f in range(430,514)]
assert max(abs(y-x) for x,y in zip(angles,angles[1:]))<.5,"#4 discontinuous angle"
assert all(math.isfinite(x) for x in angles)
shards=[]
for i in range(24):
    a=i*46;e=a+46;delta=[f for f in changed if a<=f<e]
    shards.append(dict(id="%02d"%i,start=a,end=e,changed_frames=len(delta),action="RERENDER" if delta else "REUSE_CANDIDATE"))
ranges=[]
for f in changed:
    if ranges and ranges[-1][1]==f:ranges[-1][1]=f+1
    else:ranges.append([f,f+1])
report=dict(status="COMMAND_STATE_REGRESSION_PASS_NOT_VISUAL_ACCEPTANCE",baseline_commit=BASELINE_COMMIT,baseline_run_id=BASELINE_RUN,baseline_source_sha256=BASELINE_SOURCE,combined_source_sha256=source,frames=1104,changed_frames=len(changed),unchanged_frames=1104-len(changed),changed_ranges_end_exclusive=ranges,reuse_shards=[r["id"] for r in shards if r["action"]=="REUSE_CANDIDATE"],rerender_shards=[r["id"] for r in shards if r["action"]=="RERENDER"],shards=shards,assembly_frames=assembly_rows,frame_hashes=rows,note="Identical ordered command hash plus unchanged renderer is a reuse candidate; actual decoded shard/hash/transition verification still required. No final visual approval.")
out=Path("r06_evidence");out.mkdir(exist_ok=True)
(out/"command_diff.json").write_text(json.dumps(report,indent=2))
print("R06_ALL_1104_PASS",json.dumps({k:report[k] for k in ("combined_source_sha256","changed_frames","unchanged_frames","changed_ranges_end_exclusive","reuse_shards","rerender_shards")}),flush=True)
