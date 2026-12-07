"""Bake the existing shot evaluator to Blender animation, then render once.
Native geometry stays unchanged. Actual 3s 8fps Full HD pilot, not final 24fps.
Record only channels that change; preserve light switches and visibility.
"""
import os,sys,pathlib,time,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
os.environ["BO_MOTION_PILOT"]="1"
import incident as I
from adaptation import *
snapshots=[]
def capture(name,focus,offset,source_frame):
    cam.location=Vector(focus)+Vector(offset)
    cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.update()
    state={}
    for ob in bpy.data.objects:
        if ob in native:continue
        for path in ("location","rotation_euler","scale","hide_render"):
            v=getattr(ob,path);state[(ob,path)]=bool(v) if path=="hide_render" else tuple(v)
        if ob.type=="LIGHT":
            state[(ob.data,"energy")]=float(ob.data.energy)
        if ob.type=="MESH" and ob.get("bo_private_lens"):
            m=ob.data.materials[0]
            n=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            sock=n.inputs.get("Emission Strength")
            if sock is not None:state[(sock,"default_value")]=float(sock.default_value)
    snapshots.append((source_frame,state))
    return 0.0
I.render=capture
role,base,half=("bin",(285,-433),(15,15)) if ep=="EP01" else ("park",(312.7,-198.7),(6,7))
start=time.perf_counter()
I.incident(role,base,half)
assert len(snapshots)==24,len(snapshots)
keys=set().union(*(s.keys() for _,s in snapshots))
changed=0
for item in keys:
    obj,path=item
    vals=[s.get(item) for _,s in snapshots]
    if any(v is None for v in vals):raise RuntimeError("channel created mid-shot: "+str(item))
    if all(v==vals[0] for v in vals):
        setattr(obj,path,vals[0]);continue
    changed+=1
    for f,value in enumerate(vals,1):
        setattr(obj,path,value)
        obj.keyframe_insert(data_path=path,frame=f)
bake_s=round(time.perf_counter()-start,2)
sc.render.engine="CYCLES"
sc.cycles.device="CPU";sc.cycles.samples=8;sc.cycles.use_denoising=True
sc.render.use_persistent_data=True
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100
sc.render.fps=8;sc.render.fps_base=1
sc.frame_start=1;sc.frame_end=len(snapshots)
sc.render.image_settings.file_format="PNG"
sc.view_settings.exposure=.35
folder=out/"frames";folder.mkdir(exist_ok=True)
sc.render.filepath=str(folder)+"/";sc.frame_set(1);bpy.context.view_layer.update()
report=dict(episode=ep,role=role,resolution=[1080,1920],fps=8,source_fps=24,source_frames=[f for f,_ in snapshots],bake_seconds=bake_s,changed_channels=changed,samples=8,persistent_data=True,native_retained=native.issubset(set(bpy.data.objects)),status="RENDERING")
(out/"SEQUENCE_QA.json").write_text(json.dumps(report,indent=2))
t=time.perf_counter()
bpy.ops.render.render(animation=True)
sec=time.perf_counter()-t
files=sorted(folder.glob("*.png"));assert len(files)==24,len(files)
assert native.issubset(set(bpy.data.objects))
report.update(status="VISUAL_QA_PENDING",frames=len(files),render_seconds=round(sec,2),seconds_per_frame=round(sec/len(files),2))
(out/"SEQUENCE_QA.json").write_text(json.dumps(report,indent=2))
print("SEQUENCE RESULTS:",json.dumps(report))
