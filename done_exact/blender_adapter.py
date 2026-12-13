"""Reuse approved Blender renderer without modifying the EP01 source."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'shredder/render'))
import render_mesh as m
original=m.configure
def configure(w,h):
    s=original(w,h)
    s.render.fps=30;s.render.fps_base=1;s.frame_end=1104
    s['reference_credit']='User-provided Done Is Better Than Perfect'
    return s
m.configure=configure
m.main()
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[args.index('--out')+1])/'render_receipt.json'
r=json.loads(out.read_text());r['fps']=30
for f in r['frames']:f['time_seconds']=f['frame']/30
out.write_text(json.dumps(r,indent=2))
