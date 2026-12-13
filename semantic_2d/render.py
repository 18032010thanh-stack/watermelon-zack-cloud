"""GitHub-only rendering entry point. Native Blender scene and actual frame receipts."""
import sys,os,argparse,json,time,hashlib,pathlib,math
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import planar,story
from planar import Renderer
p=argparse.ArgumentParser();p.add_argument("--frames",default="0");p.add_argument("--width",type=int,default=1440);p.add_argument("--samples",type=int,default=12);p.add_argument("--out",required=True);p.add_argument("--font",required=True);p.add_argument("--audit-only",action="store_true");p.add_argument("--save-blend",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
font=pathlib.Path(a.font)
font_hash=hashlib.sha256(font.read_bytes()).hexdigest();assert font_hash=="a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"
spec=json.loads((pathlib.Path(__file__).parent/"production_spec.json").read_text())
assert [f for s in spec["timeline"] for f in range(s["start"],s["end"])]==list(range(1800))
assert spec["audio"]["ignition_frame"]==882
if a.audit_only:
    # Evaluate the exact production picture() control paths, with only drawing
    # calls disabled. This validates every pose/contact without spending a renderer.
    class Null:
        def __getattr__(self,name):return lambda *a,**k:None
    planar.Picture.batch=lambda *a,**k:Null()
    planar.Picture.reflect=lambda *a,**k:None
    class Text:
        def text(self,*a,**k):return 0
    maximum=0.;hand_count=0;limb_count=0;meeting=[];limb_ratios=[]
    for f in range(1800):
        pic=story.picture(f,Text())
        for c in pic.audit["contacts"]:
            maximum=max(maximum,c["error"]);hand_count+=1
        for l in pic.audit["limbs"]:
            x,y=l["lengths"];assert x>0 and y>0
            ratio=x/y;expected=19/18 if "arm" in l else 26/25
            assert abs(ratio-expected)<1e-6,(f,l);limb_count+=1
        if "high_five_gap" in pic.audit:meeting.append((f,pic.audit["high_five_gap"]))
    assert min(v for f,v in meeting)<.001
    report={"status":"ALL_1800_STATE_CONTROLS_PASS_NOT_VISUAL_APPROVAL","frames":1800,"hand_targets":hand_count,"limbs_checked":limb_count,"max_hand_error":maximum,"high_five_min_gap":min(v for f,v in meeting),"geometry_method":"native planar semantic state; no source pixels"}
    (out/"state_audit.json").write_text(json.dumps(report,indent=2)+"\n");print(report,flush=True);sys.exit(0)
ids=list(map(int,a.frames.split(",")));assert ids==sorted(set(ids)) and all(0<=f<1800 for f in ids)
assert a.width in (360,720,1440)
R=Renderer(a.width,font,a.samples);records=[]
for f in ids:
    st=time.perf_counter();pic=story.picture(f,R.glyph);metrics=R.install(pic,f);setup=time.perf_counter()-st
    if a.save_blend and f==ids[0]:
        # Native font outlines have already become semantic meshes. No packed fonts or reference textures.
        planar.bpy.ops.wm.save_as_mainfile(filepath=str(out/"EDITABLE_SEMANTIC_SAMPLE.blend"),compress=True)
    file=out/f"{f:06d}.png";R.s.render.filepath=str(file)
    st=time.perf_counter();planar.bpy.ops.render.render(write_still=True);duration=time.perf_counter()-st
    data=file.read_bytes()
    assert data[:8]==b"\x89PNG\r\n\x1a\n"
    import struct
    assert struct.unpack(">II",data[16:24])==(a.width,a.width*16//9)
    record={"frame":f,"file":file.name,"sha256":hashlib.sha256(data).hexdigest(),"geometry_seconds":round(setup,4),"render_seconds":round(duration,4),**metrics,"camera":{"x":pic.view.x,"y":pic.view.y,"zoom":pic.view.zoom},"max_hand_error":max([c["error"] for c in pic.audit["contacts"]]+[0]),"contact_count":len(pic.audit["contacts"]),"high_five_gap":pic.audit.get("high_five_gap")}
    records.append(record);print("SEMANTIC_RENDER",json.dumps(record),flush=True)
receipt={"status":"SEMANTIC_2D_TECHNICAL_PREVIEW_NOT_FINAL","engine":R.s.render.engine,"blender_version":planar.bpy.app.version_string,"source_revision":os.environ.get("GITHUB_SHA","unknown"),"width":a.width,"height":a.width*16//9,"fps":30,"samples":a.samples,"font_sha256":font_hash,"reference_pixels_used":False,"no_image_textures":True,"qms_used":False,"frames":records}
(out/"render_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
