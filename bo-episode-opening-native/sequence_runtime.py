"""Bake the existing shot evaluator to Blender animation, then render once.
Native geometry stays unchanged. Actual 3s 8fps Full HD pilot, not final 24fps.
Record only channels that change; preserve light switches and visibility.
"""
import os,sys,pathlib,time,json,hashlib,struct,zlib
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
# Resume only when the complete render identity matches. Keep the original
# source and prior artifact read-only; write validated PNGs into this run.
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def png_ok(p):
    try:
        with p.open("rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n":return False
            dims=None;ended=False
            while True:
                raw=f.read(8)
                if len(raw)!=8:return False
                size,kind=struct.unpack(">I4s",raw)
                if size>100_000_000:return False
                payload=f.read(size);check=f.read(4)
                if len(payload)!=size or len(check)!=4:return False
                if zlib.crc32(kind+payload)&0xffffffff!=struct.unpack(">I",check)[0]:return False
                if kind==b"IHDR":dims=struct.unpack(">II",payload[:8])
                if kind==b"IEND":
                    ended=True;break
            return ended and dims==(1080,1920)
    except (OSError,ValueError,struct.error):return False
paths=[pathlib.Path(__file__).resolve(),pathlib.Path(I.__file__).resolve(),pathlib.Path(__file__).with_name("adaptation.py").resolve()]
paths.extend(sorted((pathlib.Path(__file__).resolve().parent.parent/"bo-scene-props").glob("*.py")))
identity=dict(episode=ep,role=role,resolution=[1080,1920],fps=8,samples=8,frames=report["source_frames"],blender=bpy.app.version_string,engine_commit="709befbdfc002d8065014fffa1e86fe174f5b930",native_sha256=(out/"input-sha256.txt").read_text().split()[0],code={p.name:digest(p) for p in paths})
identity_sha=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
checkpoint=out/"FRAME_CHECKPOINT.json"
def save_checkpoint():
    frame_hashes={}
    for f in range(1,len(snapshots)+1):
        p=folder/f"{f:04}.png"
        if png_ok(p):frame_hashes[p.name]=digest(p)
    payload=dict(identity=identity,identity_sha256=identity_sha,completed=frame_hashes)
    tmp=checkpoint.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,indent=2));tmp.replace(checkpoint)
    return frame_hashes
resume=out/"resume"
reused=0
if (resume/"FRAME_CHECKPOINT.json").is_file():
    import shutil
    old=json.loads((resume/"FRAME_CHECKPOINT.json").read_text())
    if old.get("identity_sha256")==identity_sha and old.get("identity")==identity:
        for name,sha in old.get("completed",{}).items():
            if name not in {f"{f:04}.png" for f in range(1,len(snapshots)+1)}:continue
            p=resume/"frames"/name
            if png_ok(p) and digest(p)==sha:
                shutil.copyfile(p,folder/name);reused+=1
    else:print("Resume identity mismatch; skip old frames")
report["reused_frames"]=reused
completed=save_checkpoint()
missing=[f for f in range(1,len(snapshots)+1) if f"{f:04}.png" not in completed]
ranges=[]
for f in missing:
    if ranges and f==ranges[-1][1]+1:ranges[-1][1]=f
    else:ranges.append([f,f])
def on_write(scene):
    # Persist each completed frame without rehashing every previous file.
    f=scene.frame_current;p=folder/f"{f:04}.png"
    if png_ok(p):
        completed[p.name]=digest(p)
        tmp=checkpoint.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(identity=identity,identity_sha256=identity_sha,completed=completed),indent=2));tmp.replace(checkpoint)
bpy.app.handlers.render_write.append(on_write)
t=time.perf_counter()
try:
    for first,last in ranges:
        sc.frame_start=first;sc.frame_end=last
        bpy.ops.render.render(animation=True)
finally:
    bpy.app.handlers.render_write.remove(on_write)
    save_checkpoint()
sec=time.perf_counter()-t

files=sorted(p for p in folder.glob("*.png") if png_ok(p));assert len(files)==24,len(files)
assert native.issubset(set(bpy.data.objects))
report.update(status="VISUAL_QA_PENDING",frames=len(files),render_seconds=round(sec,2),seconds_per_frame=round(sec/max(1,len(files)-reused),2))
(out/"SEQUENCE_QA.json").write_text(json.dumps(report,indent=2))
print("SEQUENCE RESULTS:",json.dumps(report))
