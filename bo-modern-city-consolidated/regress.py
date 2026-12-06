import sys,pathlib,json,time,statistics
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from common import *
mode,source,out,loc=sys.argv[sys.argv.index("--")+1:];out=pathlib.Path(out).resolve()
t=time.perf_counter();bpy.ops.wm.open_mainfile(filepath=str(pathlib.Path(source).resolve()));load=time.perf_counter()-t
sc=bpy.context.scene;cfg=json.loads((pathlib.Path(__file__).parent.parent/"bo-modern-city-benchmark/config.json").read_text())
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=8
sc.render.resolution_x=480;sc.render.resolution_y=854;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
sc.render.fps=12
world=bpy.data.worlds.new("Matched QA world");world.use_nodes=True;sc.world=world
bg=world.node_tree.nodes.get("Background")
rig=bpy.data.collections.new("QA_ONLY");sc.collection.children.link(rig)
sun=bpy.data.lights.new("QA Sun","SUN");sun.angle=.12
lamp=bpy.data.objects.new("QA Sun",sun);rig.objects.link(lamp);lamp.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));rig.objects.link(cam);sc.camera=cam;cam.data.lens=30;cam.data.clip_start=.1;cam.data.clip_end=10000
frames=[]
def lighting(night):
    sun.energy=.18 if night else 3;sun.color=(.52,.68,1) if night else (1,1,1);bg.inputs[0].default_value=(.035,.055,.12,1) if night else (.55,.65,.8,1);bg.inputs[1].default_value=.22 if night else .65
def render(name,p,q,f,night=False):
    lighting(night);sc.frame_set(f);cam.location=Vector(p);cam.rotation_euler=(Vector(q)-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=str(out/(mode+"_"+name+".png"));bpy.context.view_layer.update()
    start=time.perf_counter();bpy.ops.render.render(write_still=True);frames.append({"name":name,"seconds":time.perf_counter()-start,"camera":list(cam.location),"target":list(q),"night":night})
    dump(out/(mode+"-report.json"),{"mode":mode,"load_seconds":load,"frames":frames,"blender":bpy.app.version_string,"settings":{"resolution":[480,854],"fps":12,"samples_target":8},"source":str(source)})
start=cfg["cameras"][0];end=cfg["cameras"][2];p=Vector(start["camera"]);q=Vector(end["camera"]);target=Vector(start["target"])
# All 12 consecutive frames of a 1-second test, not sparse samples. Camera only, no actor motion.
for i in range(12):render(f"motion_{i+1:03}",p.lerp(q,i/11),target,i+1)
park=cfg["cameras"][3]
render("park_day",park["camera"],park["target"],1)
render("park_night",park["camera"],park["target"],1,True)
render("junction_night",start["camera"],start["target"],1,True)
# Reuse exact previous survey cameras if available for unexplained black geometry.
idx=json.loads(findfile(loc,"render-index.json").read_text())
for name in ("J03_street","P02_street"):
    item=next((r for r in idx if r["name"]==name),None)
    if item:render(name,item["camera"],item["target"],1)
print("REGRESSION_DONE",mode,len(frames),flush=True)
