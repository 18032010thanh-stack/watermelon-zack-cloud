"""Use the first video's verified Workbench surface backend on original artwork.
The generated cache is NOT sourced from the reference video.
"""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"shredder/render"))
import render_mesh as m
old=m.configure
def configure(w,h):
    s=old(w,h)
    s.render.fps=30;s.render.fps_base=1;s.frame_end=1800
    s["reference_credit"]="Original Falcon 1 Direction C artwork; style reference only"
    s["reconstruction_method"]="Code-authored planar RGB geometry"
    s["limits"]="2D affine canvas, no 3D assets or source video"
    return s
m.configure=configure
m.main()
args=sys.argv[sys.argv.index("--")+1:]
out=Path(args[args.index("--out")+1])/"render_receipt.json"
r=json.loads(out.read_text());r["fps"]=30;r["method"]="original procedural planar colored geometry"
for f in r["frames"]:f["time_seconds"]=f["frame"]/30
out.write_text(json.dumps(r,indent=2))
