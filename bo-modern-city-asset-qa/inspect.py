import bpy,sys,pathlib,json,csv,re,time
from mathutils import Vector
out,inventory=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:]);out=out.resolve()
src=bpy.context.scene
rows=list(csv.DictReader(inventory.open(encoding="utf-8-sig")))
# Data evidence, not proof of absence; unknown aliases may exist.
terms={"sofa":r"sofa|couch|settee|loveseat","bed":r"bedroom|bedframe|mattress|(?:^|[^a-z])bed(?:[^a-z]|$)","school_desk":r"desk|school.?chair","clock":r"clock","workbench":r"workbench","curtain":r"curtain|drape","electrical_cabinet":r"utility|electric|power.?pole","flashlight":r"flashlight|torch"}
gaps={k:[{"object":r["object"],"hierarchy":r["hierarchy"],"category":r["category"]} for r in rows if re.search(p,r["object"],re.I)] for k,p in terms.items()}
(out/"native-name-query.json").write_text(json.dumps({"status":"NAME_QUERY_NOT_VISUAL_ABSENCE_PROOF","queries":gaps},indent=2,ensure_ascii=False))
# Verified names from inventory. Reuse previous 34 catalog images; inspect only additional assemblies.
targets=[("MC-I-001","Cabinets_Bar"),("MC-I-002","SmallerSink-LowerCabinet"),("MC-I-003","Lower_fridge_WetBar"),("MC-I-004","Lower-SingleCabinetDrawers"),("MC-I-005","Furniture_Kitchen_IslandPanel"),("MC-I-006","cafeTableRound_a"),("MC-I-007","Table_Lamp_SG_On"),("MC-I-008","Bankers_Lamp_on"),("MC-I-009","DinnerwareSet_1"),("MC-I-010","Radio"),("MC-I-011","Door_Interior_Frame_A_Static"),("MC-I-012","CeilingLight"),("MC-I-013","Apothecary_Counter"),("MC-I-014","Metal Shelf")]
sc=bpy.data.scenes.new("QA_ONLY");bpy.context.window.scene=sc
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=8
sc.render.resolution_x=600;sc.render.resolution_y=600;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG"
sc.world=bpy.data.worlds.new("QA world");sc.world.use_nodes=True;sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.28,.28,.28,1);sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.7
cam=bpy.data.objects.new("QA camera",bpy.data.cameras.new("QA camera"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO"
sun=bpy.data.objects.new("QA sun",bpy.data.lights.new("QA sun","SUN"));sc.collection.objects.link(sun);sun.data.energy=3;sun.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
records=[];folder=out/"renders";folder.mkdir(exist_ok=True)
for id,name in targets:
    made=[];rec={"id":id,"name":name,"source":"Modern City","rights":"HOLD_UNVERIFIED","scale":"HOLD_AVATAR_CALIBRATION","performance":"HOLD_IN_SCENE","approval":"HOLD","reason":"No automatic PASS from successful render"}
    try:
        root=src.objects.get(name)
        if root is None:raise ValueError("name missing")
        meshes=[x for x in [root]+list(root.children_recursive) if x.type=="MESH"]
        if not meshes:raise ValueError("no mesh in root")
        pts=[];tris=0;materials=set()
        for o in meshes:
            o.data.calc_loop_triangles();tris+=len(o.data.loop_triangles)
            x=bpy.data.objects.new("QA copy",o.data);sc.collection.objects.link(x);x.matrix_world=o.matrix_world.copy()
            for i,s in enumerate(o.material_slots):
                if i<len(x.material_slots):
                    x.material_slots[i].link="OBJECT";x.material_slots[i].material=s.material
                if s.material:materials.add(s.material.name)
            made.append(x);pts.extend(o.matrix_world@Vector(p) for p in o.bound_box)
        lo=Vector([min(p[k] for p in pts) for k in range(3)]);hi=Vector([max(p[k] for p in pts) for k in range(3)])
        c=(lo+hi)/2;size=max((hi-lo).length,.01)
        for x in made:x.location-=c
        cam.location=Vector((1,-1,.8)).normalized()*size*2.6;cam.rotation_euler=(-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=size*1.12;cam.data.clip_start=max(size*.00005,.00001);cam.data.clip_end=max(size*10,10)
        sc.render.filepath=str(folder/(id+".png"));t=time.monotonic();bpy.ops.render.render(write_still=True,scene=sc.name)
        rec.update(status="RENDERED_PENDING_VISUAL_QA",image="renders/"+id+".png",dimensions=list(hi-lo),root_pivot_world=list(root.matrix_world.translation),bounds_min=list(lo),bounds_max=list(hi),mesh_objects=len(meshes),triangles=tris,materials=sorted(materials),seconds=round(time.monotonic()-t,3))
    except Exception as e:rec.update(status="HOLD_RENDER_ERROR",error=str(e))
    finally:
        for x in made:bpy.data.objects.remove(x,do_unlink=True)
        records.append(rec);(out/"native-interior-qa.json").write_text(json.dumps(records,indent=2,ensure_ascii=False))
print("NATIVE_QA_REPORT",len(records),sum(r["status"]=="RENDERED_PENDING_VISUAL_QA" for r in records),flush=True)
