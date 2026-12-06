import bpy,sys,pathlib,json,math,time,re
from mathutils import Vector
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"bo-modern-city-consolidated"))
from common import hierarchy,mesh_desc,bounds,subtree,pointer_refs,dump
out,src=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:]);out=out.resolve()
sc=bpy.context.scene;sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=480;sc.render.resolution_y=854;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
world=bpy.data.worlds.new("QA world");world.use_nodes=True;sc.world=world
bg=world.node_tree.nodes.get("Background")
rig=bpy.data.collections.new("QA ONLY");sc.collection.children.link(rig)
sun=bpy.data.lights.new("QA Sun","SUN");sun.angle=.12;lamp=bpy.data.objects.new("QA Sun",sun);rig.objects.link(lamp);lamp.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));rig.objects.link(cam);sc.camera=cam;cam.data.lens=30;cam.data.clip_start=.1;cam.data.clip_end=10000
cfg=json.loads((pathlib.Path(__file__).resolve().parent.parent/"bo-modern-city-benchmark/config.json").read_text())
survey=json.loads((src/"render-index.json").read_text())
def position(p,q):
    cam.location=Vector(p);cam.rotation_euler=(Vector(q)-cam.location).to_track_quat("-Z","Y").to_euler();bpy.context.view_layer.update()
def light(night=False):
    sun.energy=.18 if night else 3;sun.color=(.52,.68,1) if night else (1,1,1);bg.inputs[0].default_value=(.035,.055,.12,1) if night else (.55,.65,.8,1);bg.inputs[1].default_value=.22 if night else .65
frames=[]
def render(name):
    sc.render.filepath=str(out/(name+".png"));t=time.monotonic();bpy.ops.render.render(write_still=True);frames.append({"name":name,"seconds":time.monotonic()-t});dump(out/"FRAME_INDEX.json",frames)
s=next(x for x in survey if x["name"]=="J03_street");position(s["camera"],s["target"]);light()
# Use existing evidence frame: J03 black rectangle centers (normalized x, top-down y).
# Camera frame extents are exact for current 480x854 camera.
fr=cam.data.view_frame(scene=sc);xmin=min(p.x for p in fr);xmax=max(p.x for p in fr);ymin=min(p.y for p in fr);ymax=max(p.y for p in fr);z=fr[0].z
dg=bpy.context.evaluated_depsgraph_get();hits=[];suspects=set()
for u,v in [(0.326,.408),(.585,.42),(.90,.408),(.32,.40),(.58,.40),(.89,.40)]:
    ray=cam.matrix_world.to_3x3()@Vector((xmin+(xmax-xmin)*u,ymax-(ymax-ymin)*v,z));ray.normalize();origin=cam.location.copy();distance=10000
    hit=None
    for k in range(20):
        ok,p,n,idx,o,m=sc.ray_cast(dg,origin,ray,distance=distance)
        if not ok:break
        if o.hide_render:
            distance-=(p-origin).length+.01;origin=p+ray*.01;continue
        hit={"name":o.name,"hierarchy":hierarchy(o),"point":list(p),"materials":[x.material.name if x.material else None for x in o.material_slots]}
        if hierarchy(o).startswith("Workspace/TempStorage/"):suspects.add(o.name)
        break
    hits.append({"uv":[u,v],"hit":hit})
dump(out/"J03_RAY_TRACE.json",hits)
# Only exact ray-hit helper objects; avoid broad hide of base/ground. Check dependency references.
refs=[]
for o in sc.objects:
    if o.name in suspects:continue
    for r in pointer_refs(o):
        if r["target"] in suspects:refs.append({"object":o.name,**r})
ref_targets={x["target"] for x in refs};flags={}
for name in sorted(suspects):
    o=sc.objects[name]
    # Thin/small panel only, not massive shared helper ground or other geometry.
    if name in ref_targets or max(o.dimensions)>200 or o.type!="MESH":continue
    flags[name]=o.hide_render;o.hide_render=True
bpy.context.view_layer.update()
render("J03_helper_trial")
dump(out/"J03_HELPER_TRIAL.json",{"ray_hit_helpers":sorted(suspects),"trial_hidden_exact_meshes":list(flags),"external_object_modifier_constraint_refs":refs,"status":"HOLD_VISUAL_QA","note":"No deletion; exact ray hit in TempStorage only. Other dependency types not fully proven. Original source untouched."})
for name,flag in flags.items():sc.objects[name].hide_render=flag
# Night pilot: lights placed below actual bulb mesh of existing native lamp root.
light(True)
cameras=[cfg["cameras"][0],cfg["cameras"][3]]
for c in cameras:
    position(c["camera"],c["target"]);render("night_A_"+c["name"])
centers=[Vector(c["camera"]) for c in cameras]+[Vector(c["target"]) for c in cameras]
new=[];records=[]
for o in list(sc.objects):
    if not re.fullmatch(r"StreetLamp_A(?:\.\d+)?|Streetlamp_B(?:\.\d+)?",o.name):continue
    if "/StreetLights/" not in hierarchy(o):continue
    if min((o.matrix_world.translation-c).length for c in centers)>140:continue
    bs=[x for x in mesh_desc(o) if re.fullmatch(r"bulbs?(?:\.\d+)?",x.name,re.I)]
    bb=bounds(bs)
    if not bb:continue
    p=(Vector(bb[0])+Vector(bb[1]))/2;p.z=bb[0][2]-.3
    ld=bpy.data.lights.new("QA_native_"+o.name,"SPOT");ld.energy=6500;ld.color=(1.0,.85,.65);ld.spot_size=math.radians(115);ld.spot_blend=.7;ld.shadow_soft_size=.45
    lo=bpy.data.objects.new(ld.name,ld);rig.objects.link(lo);lo.location=p;lo.rotation_euler=(0,0,0);new.append(lo)
    records.append({"root":o.name,"path":hierarchy(o),"bulb_meshes":[x.name for x in bs],"position":list(p),"energy_trial_watts":ld.energy})
dump(out/"NATIVE_LIGHT_TRIAL.json",{"light_count":len(new),"lights":records,"status":"HOLD_VISUAL_QA","note":"QA only, spot directed along local -Z; not a production lighting preset."})
for c in cameras:
    position(c["camera"],c["target"]);render("night_B_"+c["name"])
print("ANOMALY_LIGHTING_COMPLETE",len(flags),len(new),flush=True)
