"""Isolated real Blender catalog; no modifications to original assets."""
import bpy, sys, json, math, traceback, os
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
mode,engine,out,start,end=args
engine=Path(engine).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((out/"prepared.json").read_text())
sys.path.insert(0,str(engine/"blender"))

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
    for im in list(bpy.data.images):
        if im.name not in ("Render Result","Viewer Node"): bpy.data.images.remove(im,do_unlink=True)
def camera_scene():
    sc=bpy.context.scene
    try: sc.render.engine="BLENDER_EEVEE_NEXT"
    except TypeError: sc.render.engine="BLENDER_EEVEE"
    if hasattr(sc,"eevee"): sc.eevee.taa_render_samples=8
    sc.render.resolution_percentage=100
    sc.render.resolution_x=720;sc.render.resolution_y=720
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA"
    sc.render.film_transparent=True
    sc.world=bpy.data.worlds.new("Catalog world");sc.world.use_nodes=True
    sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.55,.6,.7,1)
    sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.55
    sc.view_settings.view_transform="AgX"
    cam=bpy.data.objects.new("CatalogCamera",bpy.data.cameras.new("CatalogCamera"));sc.collection.objects.link(cam);sc.camera=cam
    cam.data.type="ORTHO";cam.data.clip_end=10000
    for name,vec,energy in [("Key",(.4,-.7,1),3.0),("Fill",(-.8,-.2,.6),.7),("Rim",(.3,.8,.7),1.1)]:
        l=bpy.data.lights.new(name,"SUN");l.energy=energy;l.angle=.12
        o=bpy.data.objects.new(name,l);sc.collection.objects.link(o);o.rotation_euler=(-Vector(vec)).to_track_quat("-Z","Y").to_euler()
    return sc,cam
def bounds():
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    pts=[];tris=0
    for o in bpy.context.scene.objects:
        if o.type!="MESH" or o.hide_render: continue
        ev=o.evaluated_get(dg)
        pts.extend(ev.matrix_world@Vector(p) for p in ev.bound_box)
        ev.data.calc_loop_triangles();tris+=len(ev.data.loop_triangles)
    if not pts: raise RuntimeError("No mesh geometry")
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    return lo,hi,tris
records=[]
items=manifest
for item in items:
    code,mid=item["code"],item["id"];rec={**item,"status":"RENDER_FAILED"}
    try:
        clear()
        if mode=="native":
            meta=json.loads((engine/"assets/models"/mid/"model.json").read_text())
            rec.update(name=meta["name"],dimensions=meta["size_studs"],conversion=meta.get("stats",{}),source="original author ZIP/upstream")
            props.place(mid)
            # Compatibility only: old EEVEE exposes blend_method instead of surface_render_method.
            mat=bpy.data.materials.get("rbx_glass")
            if mat and hasattr(mat,"blend_method"): mat.blend_method="BLEND"
        else:
            if item.get("error"): raise RuntimeError(item["error"])
            p=Path(item["file"])
            if p.suffix.lower() in (".gltf",".glb"): bpy.ops.import_scene.gltf(filepath=str(p))
            elif p.suffix.lower()==".fbx": bpy.ops.import_scene.fbx(filepath=str(p))
            elif p.suffix.lower()==".obj": bpy.ops.wm.obj_import(filepath=str(p))
            else: raise RuntimeError("Unsupported source format")
            rec.update(name=item["name"],source=item["source"],license=item["license"],unit=item.get("unit","source units"))
            # A glTF asset may contain cameras/lights; remove them for matched studio lighting.
            for o in list(bpy.context.scene.objects):
                if o.type in ("LIGHT","CAMERA"): bpy.data.objects.remove(o,do_unlink=True)
        lo,hi,tris=bounds();size=hi-lo;c=(lo+hi)/2
        rec["mesh_bounds"]=list(size);rec["triangles"]=tris
        if tris>30000:
            rec["status"]="REJECT_COST";records.append(rec)
            (out/"results.json").write_text(json.dumps(records,indent=2,ensure_ascii=False));continue
        rec["width_height_ratio"]=round(max(size.x,size.y)/max(size.z,0.000001),3)
        rec["proposed_height_m"]=item.get("target_height_m")
        rec["proposed_width_m"]=round(rec["width_height_ratio"]*item.get("target_height_m",5),3)
        rec["size_note"]="Source import bounds; proposed scale is uniform, not applied. Individual trees in multi-tree files must be separated."
        # Reject missing image files instead of treating pink or placeholder material as a successful preview.
        missing=[im.filepath for im in bpy.data.images if im.users and im.source=="FILE" and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).is_file()]
        if missing: raise RuntimeError("Missing textures: "+str(missing))
        sc,cam=camera_scene();span=max(size);span=max(span,.001)
        views=[("34",(1,-1,.65))]
        views.append(("front",(0,-1,0.05)))
        views.append(("side",(1,0,.05)))
        
        # Orthographic framing based on actual projected geometry bounds, not fake scale.
        for view,direction in views:
            cam.location=c+Vector(direction).normalized()*max(span*3,1)
            cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
            bpy.context.view_layer.update()
            inv=cam.matrix_world.inverted()
            corners=[inv@Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
            cam.data.ortho_scale=max(max(p.x for p in corners)-min(p.x for p in corners),max(p.y for p in corners)-min(p.y for p in corners)) * 1.12
            sc.render.filepath=str(out/(code+"_"+view+".png"))
            bpy.ops.render.render(write_still=True)
        rec["status"]="RENDERED_PENDING_VISUAL_QA"
    except Exception as e:
        rec["error"]=str(e);traceback.print_exc()
    records.append(rec)
    (out/"results.json").write_text(json.dumps(records,indent=2,ensure_ascii=False))
print("CATALOG RESULTS",json.dumps(records,ensure_ascii=False))
if any(r["status"]=="RENDER_FAILED" for r in records): sys.exit(2)
