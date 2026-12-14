"""THE BRIDGE native integrated director render. No local production render."""
import sys,pathlib,argparse,hashlib,json,time,os,struct
root=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/"semantic_2d")]
import planar,bridge_story as full_story
from planar import Renderer
from preview_approval_gate import require_preview_approval
p=argparse.ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--width",type=int,default=405);p.add_argument("--samples",type=int,default=16);p.add_argument("--font",required=True);p.add_argument("--out",required=True);p.add_argument("--save-blend",action="store_true");p.add_argument("--approval")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:]);out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
font=pathlib.Path(a.font);fh=hashlib.sha256(font.read_bytes()).hexdigest();assert fh=="a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"
ids=list(map(int,a.frames.split(",")));assert ids==sorted(set(ids)) and ids and all(0<=f<1080 for f in ids)
assert a.width in (360,405,540,720,1080,1440)
require_preview_approval(a.width,a.approval,1080,30)
R=Renderer(a.width,font,a.samples);R.s.cycles.transparent_max_bounces=128;R.s.cycles.seed=83;records=[]
for f in ids:
    st=time.perf_counter();pic=full_story.picture(f,R.glyph);full_story.cull(pic);metrics=R.install(pic,f);setup=time.perf_counter()-st
    assert all(n.type!="TEX_IMAGE" for m in planar.bpy.data.materials if m.use_nodes for n in m.node_tree.nodes)
    if a.save_blend and f==ids[0]:planar.bpy.ops.wm.save_as_mainfile(filepath=str(out/"EDITABLE_THE_BRIDGE_SAMPLE.blend"),compress=True)
    dest=out/f"{f:06d}.png";R.s.render.filepath=str(dest);st=time.perf_counter();planar.bpy.ops.render.render(write_still=True);secs=time.perf_counter()-st
    data=dest.read_bytes();assert data[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",data[16:24])==(a.width,a.width*16//9)
    rec={"frame":f,"file":dest.name,"sha256":hashlib.sha256(data).hexdigest(),"geometry_seconds":round(setup,4),"render_seconds":round(secs,4),**metrics,"scene":next(n for n,a,b in full_story.TIMELINE if a<=f<b),"camera":{"x":pic.view.x,"y":pic.view.y,"zoom":pic.view.zoom},"event":pic.audit.get("event",{}),"hand_targets":len(pic.audit["contacts"]),"max_hand_error":max([c["error"] for c in pic.audit["contacts"]]+[0])}
    records.append(rec);print("THE_BRIDGE_NATIVE_FRAME",json.dumps(rec),flush=True)
receipt={"status":"THE_BRIDGE_NATIVE_CANDIDATE_NOT_FINAL","engine":R.s.render.engine,"blender_version":planar.bpy.app.version_string,"source_revision":os.environ.get("GITHUB_SHA","unknown"),"width":a.width,"height":a.width*16//9,"fps":30,"samples":a.samples,"font_sha256":fh,"reference_pixels_used":False,"no_image_textures":True,"qms_used":False,"procedural_smoke_shader":False,"frames":records}
(out/"render_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
