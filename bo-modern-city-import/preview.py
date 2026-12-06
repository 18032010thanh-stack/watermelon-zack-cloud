"""Real EEVEE preview of imported baseline; never save the preview rig over baseline."""
import bpy,sys,pathlib,json,time,math
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve()
sc=bpy.context.scene
objs=[o for o in sc.objects if o.type=="MESH"]
def bbox(os):
    lo=[float("inf")]*3;hi=[-float("inf")]*3
    for o in os:
        for p in o.bound_box:
            v=o.matrix_world@Vector(p)
            for k in range(3):lo[k]=min(lo[k],v[k]);hi[k]=max(hi[k],v[k])
    return Vector(lo),Vector(hi)
lo,hi=bbox(objs)
# Framing only: ignore terrain when computing district focus. No object visibility changes.
district=[o for o in objs if not any(t in o.name.lower() for t in ("terrainchunk","waterchunk","baseplate"))]
dlo,dhi=bbox(district or objs)
center=(dlo+dhi)/2;span=max(dhi.x-dlo.x,dhi.y-dlo.y,1)
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee"): sc.eevee.taa_render_samples=16
sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
sc.render.film_transparent=False
sc.world=bpy.data.worlds.new("QA daylight");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.55,.65,.8,1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
sc.view_settings.view_transform="AgX"
rig=bpy.data.collections.new("QA PREVIEW ONLY");sc.collection.children.link(rig)
sun=bpy.data.lights.new("QA Sun","SUN");sun.energy=3.0;sun.angle=.12
light=bpy.data.objects.new("QA Sun",sun);rig.objects.link(light);light.rotation_euler=(-Vector((.6,-.7,1))).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));rig.objects.link(cam);sc.camera=cam
cam.data.type="ORTHO";cam.data.clip_end=max(span*10,10000)
def render(name,target,direction,scale,w=1600,h=1000):
    cam.location=target+Vector(direction).normalized()*max(span*2,10)
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=scale
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+".png"))
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    return {"name":name,"seconds":round(time.monotonic()-t,2),"camera_location":list(cam.location),"target":list(target),"ortho_scale":scale,"resolution":[w,h]}
records=[]
records.append(render("01_full_map_top",(lo+hi)/2,(0,0,1),max(hi.x-lo.x,(hi.y-lo.y)*1.6)*1.08))
records.append(render("02_city_overview",center,(1,-1,1.15),span*1.7))
records.append(render("03_central_district",center,(1,-1,.6),span*.36,1600,1000))
records.append(render("04_other_district",center+Vector((-span*.18,span*.17,0)),(-1,1,.7),span*.38,1600,1000))
(out/"preview-report.json").write_text(json.dumps({"status":"RENDERED_PENDING_VISUAL_QA","frames":records,"source_scene_modified":False,"daylight_note":"QA lighting, not exact Roblox Lighting recreation. Baseline .blend not overwritten."},indent=2))
