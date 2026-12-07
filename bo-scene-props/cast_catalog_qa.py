"""Download creator-published Kenney CC0 sample; one catalog scene, not a rig approval."""
import bpy, pathlib, urllib.request, zipfile, hashlib, json, math
from mathutils import Vector

def run(out):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
    url="https://opengameart.org/sites/default/files/kenney_blocky-characters_2.0.zip"
    archive=out/"kenney_blocky-characters_2.0.zip"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (asset catalog preview)"})
    with urllib.request.urlopen(req,timeout=60) as f: archive.write_bytes(f.read())
    src=out/"kenney_source";src.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        assert all(not n.startswith("/") and ".." not in pathlib.PurePosixPath(n).parts for n in z.namelist())
        z.extractall(src)
    models=sorted(src.rglob("*.glb"))
    if not models: models=sorted(src.rglob("*.gltf"))
    if not models: models=sorted(src.rglob("*.fbx"))
    if not models: raise ValueError("No supported models in creator archive")
    # Prefer the supplied 18 distinct skin models, never duplicate format variants.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    rows=[]; n=len(models);cols=min(6,n);nr=math.ceil(n/cols)
    for i,p in enumerate(models):
        before=set(bpy.data.objects)
        if p.suffix.lower()==".fbx":bpy.ops.import_scene.fbx(filepath=str(p.resolve()))
        else:bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
        obs=[o for o in bpy.data.objects if o not in before]
        for o in obs:
            if o.animation_data:o.animation_data_clear()
        bpy.context.view_layer.update()
        meshes=[o for o in obs if o.type=="MESH"]
        if not meshes:raise ValueError(str(p)+" has no meshes")
        pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
        lo=Vector(tuple(min(v[j] for v in pts) for j in range(3)))
        hi=Vector(tuple(max(v[j] for v in pts) for j in range(3)))
        root=bpy.data.objects.new("catalog_"+p.stem,None);sc.collection.objects.link(root)
        for o in obs:
            if o.parent not in obs:
                mat=o.matrix_world.copy();o.parent=root;o.matrix_world=mat
        scale=1.7/max(hi.z-lo.z,.001);root.scale=(scale,)*3
        x=(i%cols-(cols-1)/2)*2.2; y=0; z=((nr-1)/2-i//cols)*2.5
        root.location=(x-(lo.x+hi.x)*scale/2,y-(lo.y+hi.y)*scale/2,z-lo.z*scale)
        # Name labels stay separate from imported assets.
        d=bpy.data.curves.new("label","FONT");d.body=f"{i+1:02d} {p.stem}";d.size=.17;d.align_x="CENTER"
        label=bpy.data.objects.new("label",d);sc.collection.objects.link(label)
        label.location=(x,-1.1,z-.28);label.rotation_euler=(math.pi/2,0,0)
        rows.append(dict(index=i+1,file=str(p.relative_to(src)),mesh_count=len(meshes),armatures=sum(o.type=="ARMATURE" for o in obs),original_height=float(hi.z-lo.z)))
    try:sc.render.engine="BLENDER_EEVEE_NEXT"
    except TypeError:sc.render.engine="BLENDER_EEVEE"
    if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=24
    w=bpy.data.worlds.new("catalog");w.use_nodes=True;sc.world=w;w.node_tree.nodes.get("Background").inputs[0].default_value=(.16,.18,.22,1);w.node_tree.nodes.get("Background").inputs[1].default_value=.8
    for pos,energy,size in [((0,-10,8),1800,12),((-8,-4,4),1000,9),((8,6,6),1500,10),((0,10,8),1800,12)]:
        d=bpy.data.lights.new("catalog area","AREA");d.energy=energy;d.size=size;o=bpy.data.objects.new("catalog area",d);sc.collection.objects.link(o);o.location=pos;o.rotation_euler=(-o.location).to_track_quat("-Z","Y").to_euler()
    d=bpy.data.cameras.new("catalog");d.type="ORTHO";d.ortho_scale=max(cols*2.2,nr*2.5*cols/nr);cam=bpy.data.objects.new("catalog",d);sc.collection.objects.link(cam);sc.camera=cam
    target=Vector((0,0,.7));cam.location=target+Vector((0,-25,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.resolution_x=cols*440;sc.render.resolution_y=nr*500;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.filepath=str(out/"CAST_CATALOG.png");bpy.ops.render.render(write_still=True)
    (out/"CAST_CATALOG.json").write_text(json.dumps(dict(source=url,license="CC0; creator Kenney",sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),count=n,models=rows,scope="external candidate preview, not R6 or production approval"),indent=2))
    print("CAST CATALOG:",n,"models",rows)
