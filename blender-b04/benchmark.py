"""Independent renderer comparison, reuse B01 geometry, no visual retuning."""
import bpy,sys,time,json
from pathlib import Path
args=sys.argv[sys.argv.index("--")+1:]
source,data,out,engine=Path(args[0]),Path(args[1]),Path(args[2]),args[3]
out.mkdir(parents=True,exist_ok=True)
# Execute only verified B01 definitions (not its original render loop).
text=source.read_text()
assert text.count("reports=[]")==1
sys.argv=["blender","--",str(data),str(out),"smoke"]
ns={}
exec(compile(text.split("reports=[]")[0],str(source),"exec"),ns)
report=[]
for stage in (0,2):
    s,cam=ns["base"](stage)
    meta=[ns["molecule"],ns["atom"],ns["nucleus"]][stage](s,cam)
    first,last=ns["ranges"][stage]
    s.render.engine=engine
    s.render.resolution_x=540;s.render.resolution_y=960;s.render.resolution_percentage=100
    if engine=="CYCLES":s.cycles.samples=8;s.cycles.use_denoising=True
    elif hasattr(s,"eevee") and hasattr(s.eevee,"taa_render_samples"):s.eevee.taa_render_samples=32
    f=(first+last)//2;s.frame_set(f)
    s.render.filepath=str(out/("stage%d.png"%stage))
    t=time.monotonic();bpy.ops.render.render(write_still=True);elapsed=time.monotonic()-t
    report.append({"episode":ns["ep"],"engine":engine,"stage":stage,"frame":f,"resolution":[540,960],"seconds":elapsed,**meta})
    (out/"benchmark.json").write_text(json.dumps(report,indent=2))
