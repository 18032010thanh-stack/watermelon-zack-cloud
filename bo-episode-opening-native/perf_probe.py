"""Measure same native town + identical animated poses, no permanent asset changes.
Compare still loop versus Blender animation renderer and CPU Cycles persistent data.
All variants use same camera, 270x480, three adjacent frames; no final quality approval.
"""
import sys,pathlib,time,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from adaptation import *
from incident import shadow,readable_camera
x,y,z=choose((316.7,-198.7),(3,3))
S=anim.Scene("render_cost_probe",duration=1.2)
a,r=cast(S,"jax","jax",x-2,y,0)
d,dr=cast(S,"dad","dad",x+1,y,0)
q,qr=cast(S,"shadow","dad",x+1,y-2.5,0);shadow(qr)
walk.walk(a,.05,x-2,y+2,scene=S,gait="walk")
walk.walk(d,.05,x+1,y+2,scene=S,gait="walk")
walk.walk(q,.1,x+1,y-.5,scene=S,gait="walk")
data=S.bake(24)
sc.render.resolution_x=270;sc.render.resolution_y=480;sc.render.resolution_percentage=100
sc.render.fps=24
sc.frame_start=1;sc.frame_end=3
light("probe fill","AREA",(x+8,y+8,z+12),(x,y,z+2.5),1800,size=10)
light("probe lamp","SPOT",(x-2,y+1,z+6),(x+1,y+1,z+2.5),5500,(1,.87,.65))
rigs={"jax":r,"dad":dr,"shadow":qr}
for f,source in enumerate((10,11,12),1):
    sc.frame_set(f)
    for name,rig in rigs.items():
        pose(rig,data["frames"][source-1]["actors"][name],z)
        rig["root"].keyframe_insert("location",frame=f);rig["root"].keyframe_insert("rotation_euler",frame=f)
        for joint in rig["joints"].values():joint.keyframe_insert("rotation_euler",frame=f)
    bpy.context.view_layer.update()
    focus=Vector((x,y+1,z+2.5))
    if f==1:
        pts=[rig["parts"]["Head"].matrix_world.translation.copy() for rig in rigs.values()]
        offset=readable_camera(focus,(14,8,5.5),pts)
    cam.location=focus+offset;cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert("location",frame=f);cam.keyframe_insert("rotation_euler",frame=f)
report=[]
for name,engine_id,animation in [("eevee_stills","BLENDER_EEVEE",False),("eevee_animation","BLENDER_EEVEE",True),("cycles_persistent","CYCLES",True)]:
    folder=out/name;folder.mkdir(exist_ok=True)
    try:
        sc.render.engine=engine_id
        if engine_id=="CYCLES":
            sc.cycles.device="CPU";sc.cycles.samples=8;sc.cycles.use_denoising=True
            sc.render.use_persistent_data=True
        else:
            sc.render.use_persistent_data=False
            for key in ("taa_samples","taa_render_samples"):
                if hasattr(sc.eevee,key):setattr(sc.eevee,key,4)
        sc.frame_set(1);bpy.context.view_layer.update()
        # Same warmed scene, render all 3 frames and time full operation.
        started=time.perf_counter()
        if animation:
            sc.render.filepath=str(folder)+"/";bpy.ops.render.render(animation=True)
        else:
            for f in range(1,4):
                sc.frame_set(f);sc.render.filepath=str(folder/f"{f:04}.png");bpy.ops.render.render(write_still=True)
        sec=time.perf_counter()-started
        files=sorted(str(p.relative_to(out)) for p in folder.glob("*.png"))
        assert len(files)==3,files
        report.append(dict(mode=name,engine=engine_id,frames=3,seconds=round(sec,2),seconds_per_frame=round(sec/3,2),files=files,status="MEASURED"))
    except Exception as e:
        import traceback;traceback.print_exc();report.append(dict(mode=name,status="HOLD",error=str(e)))
    (out/"PERF_QA.json").write_text(json.dumps(dict(native_objects=len(native),native_retained=native.issubset(set(bpy.data.objects)),resolution=[270,480],same_poses=True,results=report),indent=2))
assert native.issubset(set(bpy.data.objects))
print("PERF RESULTS:",json.dumps(report))
