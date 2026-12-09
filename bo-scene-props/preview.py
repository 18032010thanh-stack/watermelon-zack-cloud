"""Render only newly authored prop geometry on an empty stage, no third-party models."""
import sys,pathlib,json,math,os
import bpy
from mathutils import Vector
out,engine=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:]);out=out.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(engine.resolve()/"bounce/render"),str(engine.resolve()/"bounce/core"),str(engine.resolve()/"bounce/moves"),str(pathlib.Path(__file__).resolve().parent.parent/"bo-scene-deltas"),str(pathlib.Path(__file__).resolve().parent)]
import proplib,propinfo
from small_props import register,set_lamps
import large_props
bpy.ops.wm.read_factory_settings(use_empty=True)
register();large_props.register()
sc=bpy.context.scene
try:sc.render.engine="BLENDER_EEVEE_NEXT"
except TypeError:sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=640;sc.render.resolution_y=480;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.film_transparent=False
world=bpy.data.worlds.new("neutral QA world");world.use_nodes=True;sc.world=world
bg=world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.24,.30,.39,1);bg.inputs[1].default_value=.6
def lamp(name,xyz,energy,size):
    d=bpy.data.lights.new(name,"AREA");d.energy=energy;d.shape="DISK";d.size=size
    ob=bpy.data.objects.new(name,d);sc.collection.objects.link(ob);ob.location=xyz
    ob.rotation_euler=(-Vector(xyz)).to_track_quat("-Z","Y").to_euler()
lamp("key",(3,5,6),500,4);lamp("fill",(-4,2,4),280,3);lamp("rim",(0,-4,5),450,3)
cam=bpy.data.objects.new("camera",bpy.data.cameras.new("camera"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO"
def bb(ob):
    dg=bpy.context.evaluated_depsgraph_get();pts=[]
    for o in ob.children_recursive:
        if o.type=="MESH":
            e=o.evaluated_get(dg);pts.extend(e.matrix_world@Vector(p) for p in e.bound_box)
    return [list(Vector([min(p[i] for p in pts) for i in range(3)])),list(Vector([max(p[i] for p in pts) for i in range(3)]))]
def frame(root,name):
    bpy.context.view_layer.update();lo,hi=map(Vector,bb(root));mid=(lo+hi)/2
    cam.location=mid+Vector((3.2,4.8,3.0));cam.rotation_euler=(mid-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=max(1.5,max(hi-lo)*1.45);sc.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)
    return [list(lo),list(hi)]
results=[]
selected=set(filter(None,os.environ.get("BO_PROP_QA","").split(",")))
for name,count in [("bo_flashlight",1),("bo_headlamp",1),("bo_four_lamp_hat",4),("bo_bread_basket",0), *[(n,0) for n in large_props.BUILDERS]]:
    if selected and name not in selected:continue
    root=proplib.build(name);bpy.context.view_layer.update()
    lights=set_lamps(root,True);assert len(lights)==count
    for ob in lights:
        bpy.context.view_layer.update()
        direction=ob.matrix_world.to_quaternion()@Vector((0,0,-1))
        assert direction.normalized().dot(Vector((0,1,0)))>.999
        assert ob.data.energy>0
    b=frame(root,name)
    checks={}
    if name=="bo_four_lamp_hat":
        ok,p,n,i,o,m=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((0,0,-.1)),Vector((0,0,1)),distance=2)
        assert ok and p.z>.60, "Hat center must open from below to inner roof"
        checks["cavity_center_ray_z"]=float(p.z)
        mid=Vector((0,0,.35));cam.location=mid+Vector((2.5,3.5,-3.0));cam.rotation_euler=(mid-cam.location).to_track_quat("-Z","Y").to_euler()
        sc.render.filepath=str(out/"bo_four_lamp_hat_underside.png");bpy.ops.render.render(write_still=True)
    if name=="bo_bread_basket":
        loaves=[o for o in root.children_recursive if o.type=="MESH" and o.data.materials and o.data.materials[0].name.startswith("prop_d89d48")]
        assert len(loaves)==3
        dg=bpy.context.evaluated_depsgraph_get();ranges=[]
        for o in loaves:
            e=o.evaluated_get(dg);pts=[e.matrix_world@Vector(p) for p in e.bound_box]
            mn=[min(p[i] for p in pts) for i in range(3)];mx=[max(p[i] for p in pts) for i in range(3)]
            assert mn[0]>=-.795 and mx[0]<=.795 and mn[1]>=-.505 and mx[1]<=.505, "Loaf protrudes outside inner wall footprint"
            ranges.append([mn,mx])
        checks["loaf_bounds"]=ranges
    if name in ("bo_ice_van","bo_rescue_truck","bo_cargo_truck"):
        dg=bpy.context.evaluated_depsgraph_get();seats=[]
        for x in (-2.45,2.45):
            hit,p,*_=sc.ray_cast(dg,Vector((x,3.55,7.9)),Vector((0,0,-1)),distance=7)
            assert hit and abs(p.z-2.8)<.03, "seat obstruction or missing pad"
            hit,r,*_=sc.ray_cast(dg,Vector((x,3.55,2.85)),Vector((0,0,1)),distance=7)
            assert hit and abs(r.z-8.25)<.03, "roof clearance not as authored"
            seats.append({"x":x,"seat_z":float(p.z),"roof_z":float(r.z)})
        checks["seat_vertical_rays"]=seats
        doors=[o for o in root.children if o.name.startswith("door_")];assert len(doors)==2
        for o in doors:o.rotation_euler.z=math.radians(o["open_yaw_deg"])
        bpy.context.view_layer.update()
        if name=="bo_ice_van":
            mid=Vector((0,4.4,4.9));cam.location=mid+Vector((12,5,3));cam.rotation_euler=(mid-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=13
            sc.render.filepath=str(out/"bo_ice_van_cabin.png");bpy.ops.render.render(write_still=True)
        for o in doors:o.rotation_euler.z=0
    if name=="bo_open_bin":
        hit,p,*_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((0,0,6)),Vector((0,0,-1)),distance=7)
        assert hit and abs(p.z-.24)<.03, "bin interior filled or missing base"
        checks["cavity_depth"]=5.55-float(p.z)
    if count:
        set_lamps(root,False);assert all(ob.data.energy==0 for ob in lights)
        for lens in [o for o in root.children_recursive if o.get("bo_lens")]:
            assert next(n for n in lens.data.materials[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED").inputs["Emission Strength"].default_value==0
        if name=="bo_flashlight":frame(root,name+"_off")
        assert len(set_lamps(root,True))==count
    results.append({"name":name,"mesh_bounds":b,"lens_count":count,"mesh_count":sum(o.type=="MESH" for o in root.children_recursive),"metadata":propinfo.PROPS[name],"delta_checks":checks,"status":"CANDIDATE_VISUAL_QA"})
    for o in list(root.children_recursive):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.objects.remove(root,do_unlink=True)
(out/"PROP_QA.json").write_text(json.dumps({"scope":"original prop meshes only; no actor fit, no real beam coverage, no city, no episode","props":results},indent=2))

if "interaction" in selected:
    from interaction_qa import run
    run(sc,frame,out)
