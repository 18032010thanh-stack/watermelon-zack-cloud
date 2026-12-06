import bpy,sys,pathlib,json,collections,math,time
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve()
vs=json.loads((out/"variants.json").read_text())
assemblies=json.loads((out/"assemblies.json").read_text())
# Explicit model roots verified from the first actual inventory.
# Render individual assets, not district-sized collections or isolated parts.
src=bpy.context.scene
targets=[
("bench_seating","parkBench_A"),("bus_stop","Bus_Stop_01_A"),
("street_light","StreetLamp_A"),("street_light","Streetlamp_B"),
("trash_bin","trashCan_a"),("trash_bin","dumpster"),
("traffic_utility","hydrant"),("street_prop","mailBox"),("street_prop","newPaperStand"),
("foliage","BeechwoodTree_Var02"),("foliage","DogwoodTree_Var01"),
("foliage","MapleLeafTreeVar01"),("foliage","BroadLeafTree_Var01"),
("foliage","RhododendronVar01"),("foliage","MountainLaurelBush_Var01"),("foliage","Marigold_A"),
("interior_prop","cafeSet"),("interior_prop","Kitchen_DiningChair"),("interior_prop","Kitchen_BarStool"),
("interior_prop","Furniture_Console_A"),("interior_prop","Furniture_Kitchen_LowerCabinetDoors_Sink"),
("interior_prop","Piano"),("interior_prop","DiningRoom_Hutch"),
("vehicle","Sedan (red)"),("vehicle","Sedan (white)"),
("creature_candidate","Giant Monster R6"),("creature_candidate","Monster with jumpscare"),
("road_junction","t_intersection"),("road_sidewalk","road_straight"),("road_sidewalk","sidewalk"),
("architecture","17_bldg"),("architecture","44_BLDG"),
("helper_storage","HelperGUI")]
jobs=[]
for i,(category,name) in enumerate(targets,1):
    o=src.objects.get(name)
    if o is None:raise RuntimeError("Missing verified object "+name)
    chain=[];p=o
    while p is not None:chain.append(p.name);p=p.parent
    descendants=[o]+list(o.children_recursive)
    meshes=[x.name for x in descendants if x.type=="MESH"]
    jobs.append({"id":"MC-R-"+str(i).zfill(3),"category":category,"name":name,"objects":meshes,"kind":"complete named root","hierarchy":"/".join(chain[::-1])})
# Keep representative unknown geometry from previous inventory, not every anonymous instance.
unknown=[v for v in vs if v["category"]=="unknown"]
for v in sorted(unknown,key=lambda v:-v["count"])[:6]:
    jobs.append({"id":v["asset_id"],"category":"unknown","name":v["representative"],"objects":[v["representative"]],"kind":"mesh","hierarchy":v["hierarchy"]})
# Render on a separate scene, linked duplicates use original material data. Never save.
src=bpy.context.scene;sc=bpy.data.scenes.new("MC QA ONLY")
bpy.context.window.scene=sc
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee"):sc.eevee.taa_render_samples=8
sc.render.resolution_x=512;sc.render.resolution_y=512;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.film_transparent=False
sc.world=bpy.data.worlds.new("QA World");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.22,.22,.22,1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO"
sun=bpy.data.objects.new("QA Sun",bpy.data.lights.new("QA Sun","SUN"));sc.collection.objects.link(sun);sun.data.energy=3;sun.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
folder=out/"renders";folder.mkdir(exist_ok=True)
records=[]
for j in jobs:
    made=[]
    try:
        pts=[]
        for name in j["objects"]:
            o=src.objects.get(name)
            if not o or o.type!="MESH":continue
            x=bpy.data.objects.new("QA copy",o.data);sc.collection.objects.link(x);x.matrix_world=o.matrix_world.copy()
            for i,s in enumerate(o.material_slots):
                if i<len(x.material_slots):x.material_slots[i].link="OBJECT";x.material_slots[i].material=s.material
            made.append(x)
            pts.extend(o.matrix_world@Vector(p) for p in o.bound_box)
        if not pts:raise RuntimeError("No mesh")
        lo=Vector([min(p[k] for p in pts) for k in range(3)]);hi=Vector([max(p[k] for p in pts) for k in range(3)])
        c=(lo+hi)/2;size=max((hi-lo).length,.01)
        # Center duplicates, avoiding precision problems far from the world origin.
        for x in made:x.location-=c
        cam.location=Vector((1,-1,.85)).normalized()*size*2.6;cam.rotation_euler=(-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=size*1.12;cam.data.clip_start=max(size*.00005,.00001);cam.data.clip_end=max(size*10,10)
        sc.render.filepath=str(folder/(j["id"]+".png"));t=time.monotonic()
        bpy.ops.render.render(write_still=True,scene=sc.name)
        j.update(status="RENDERED_PENDING_VISUAL_QA",image="renders/"+j["id"]+".png",seconds=round(time.monotonic()-t,2))
    except Exception as e:j.update(status="HOLD_RENDER_ERROR",error=str(e))
    finally:
        for x in made:bpy.data.objects.remove(x,do_unlink=True)
        records.append(j);(out/"catalog-index.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
print("CATALOG_RESULTS",len(records),sum(j["status"]=="RENDERED_PENDING_VISUAL_QA" for j in records),flush=True)
