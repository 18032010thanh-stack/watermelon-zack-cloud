"""Native Blender render entry for the two R06 proof shots."""
import argparse,sys,pathlib,hashlib,json,time,os,struct
root=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"semantic_2d"));sys.path.insert(0,str(root))
from planar import Renderer,View,Picture,dist,clamp,transform
import planar,director
p=argparse.ArgumentParser();p.add_argument("--frames");p.add_argument("--width",type=int,default=1440);p.add_argument("--samples",type=int,default=16);p.add_argument("--font",required=True);p.add_argument("--out",required=True);p.add_argument("--audit-only",action="store_true");p.add_argument("--save-blend",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:]);out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
font=pathlib.Path(a.font);fh=hashlib.sha256(font.read_bytes()).hexdigest();assert fh=="a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"
def control_audit():
    # Actual director camera and fixed-length IK, with artwork calls stubbed.
    class Null:
        def __getattr__(self,name):return lambda *a,**kw:None
    original_batch=Picture.batch;original_reflect=Picture.reflect;original_depth=director.depth_shift
    Picture.batch=lambda *a,**kw:Null();Picture.reflect=lambda *a,**kw:None;director.depth_shift=lambda *a,**kw:None
    limbs=0;contacts=0;maxerr=0.;samples=[];bounds=[]
    try:
        for kind,rr,cam,trajectory in [("A",director.A_RANGE,director.camera_a,director.failure_state),("B",director.B_RANGE,director.camera_b,director.hero_state)]:
            for f in range(*rr):
                v=cam(f);pic=Picture(v);head=director.crew(pic,f,kind)
                for l in pic.audit["limbs"]:
                    m,n=l["lengths"];ratio=19/18 if "arm" in l else 26/25
                    assert abs(m/n-ratio)<1e-6,(f,l);limbs+=1
                for c in pic.audit["contacts"]:maxerr=max(maxerr,c["error"]);contacts+=1
                state=trajectory(f)
                if state:
                    ps=[v.screen(transform((x,y),*state["nozzle"],state["scale"],state["angle"])) for x in (-21,21) for y in (-442,0)]
                    margin=min(min(x,720-x,y,1280-y) for x,y in ps)
                    bounds.append((kind,f,margin))
                    assert margin>=8,(kind,f,margin)
                if kind=="B" and f<=director.LAUNCH:
                    h=442*state["scale"]*v.zoom/1280
                    assert .48<=h<=.58,(f,h)
                    samples.append(h)
        v=director.camera_a(director.T)
        blast=v.screen(director.IMPACT)
        # Impact appears above the same ground-plane foreground foot line.
        assert 50<blast[0]<670 and 200<blast[1]<1160
        assert maxerr<.15
    finally:
        Picture.batch=original_batch;Picture.reflect=original_reflect;director.depth_shift=original_depth
    return {"status":"R06_CONTROL_PREFLIGHT_PASS_NOT_VISUAL_APPROVAL","frames":sum(b-a for a,b in (director.A_RANGE,director.B_RANGE)),"limbs_checked":limbs,"hand_targets":contacts,"max_hand_error":maxerr,"hero_height_fraction_min_max":[min(samples),max(samples)],"min_rocket_screen_margin":min(q[2] for q in bounds),"impact_projected":blast}
if a.audit_only:
    d=control_audit();(out/"control_audit.json").write_text(json.dumps(d,indent=2)+"\n");print(d,flush=True);sys.exit(0)
ids=list(map(int,a.frames.split(",")));assert ids==sorted(set(ids)) and ids
assert all(director.A_RANGE[0]<=f<director.A_RANGE[1] or director.B_RANGE[0]<=f<director.B_RANGE[1] for f in ids)
R=Renderer(a.width,font,a.samples);R.s.cycles.transparent_max_bounces=128;R.s.cycles.seed=83
records=[]
for f in ids:
    start=time.perf_counter();pic=director.picture(f,R.glyph);metrics=R.install(pic,f);setup=time.perf_counter()-start
    # Independently inspect all generated materials, including procedural smoke.
    assert all(n.type!="TEX_IMAGE" for m in planar.bpy.data.materials if m.use_nodes for n in m.node_tree.nodes)
    if a.save_blend and f==ids[0]:
        planar.bpy.ops.wm.save_as_mainfile(filepath=str(out/"EDITABLE_R06_PLANAR_SAMPLE.blend"),compress=True)
    dest=out/f"{f:06d}.png";R.s.render.filepath=str(dest)
    start=time.perf_counter();planar.bpy.ops.render.render(write_still=True);secs=time.perf_counter()-start
    data=dest.read_bytes();assert data[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",data[16:24])==(a.width,a.width*16//9)
    rec={"frame":f,"file":dest.name,"sha256":hashlib.sha256(data).hexdigest(),"geometry_seconds":round(setup,4),"render_seconds":round(secs,4),**metrics,"camera":{"x":pic.view.x,"y":pic.view.y,"zoom":pic.view.zoom},"event":pic.audit["event"],"hand_targets":len(pic.audit["contacts"]),"max_hand_error":max([c["error"] for c in pic.audit["contacts"]]+[0])}
    records.append(rec);print("R06_NATIVE_FRAME",json.dumps(rec),flush=True)
receipt={"status":"R06_NATIVE_CINEMATIC_2D_PROOF_NOT_FINAL","engine":R.s.render.engine,"blender_version":planar.bpy.app.version_string,"source_revision":os.environ.get("GITHUB_SHA","unknown"),"width":a.width,"height":a.width*16//9,"fps":30,"samples":a.samples,"font_sha256":fh,"reference_pixels_used":False,"no_image_textures":True,"qms_used":False,"procedural_smoke_shader":True,"frames":records}
(out/"render_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
