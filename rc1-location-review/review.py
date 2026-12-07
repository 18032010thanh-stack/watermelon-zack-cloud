# Targeted survey only, using unchanged native city. No location or interaction approval.
import bpy,sys,json,pathlib,time
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
native=set(sc.objects)
for n in ("4way_intersection","t_intersection.005","26_bldg","straight_90x45.073","straight_90x45.076"):
    if sc.objects.get(n) is None: raise RuntimeError("Missing native root "+n)
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee"):sc.eevee.taa_render_samples=8
sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
sc.world=bpy.data.worlds.new("Survey daylight");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.55,.65,.8,1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
rig=bpy.data.collections.new("SURVEY ONLY — NOT SAVED");sc.collection.children.link(rig)
sun=bpy.data.lights.new("Survey Sun","SUN");sun.energy=3;sun.angle=.12
light=bpy.data.objects.new("Survey Sun",sun);rig.objects.link(light);light.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("Survey Camera",bpy.data.cameras.new("Survey Camera"));rig.objects.link(cam);sc.camera=cam
cam.data.clip_start=.1;cam.data.clip_end=10000
records=[]
def render(name,loc,target,ortho=None,w=1080,h=720):
    cam.location=Vector(loc);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO" if ortho else "PERSP"
    if ortho:cam.data.ortho_scale=ortho
    else:cam.data.lens=30
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=str(out/(name+".png"))
    bpy.context.view_layer.update()
    t=time.monotonic();bpy.ops.render.render(write_still=True)
    records.append({"name":name,"camera":list(cam.location),"target":list(target),"resolution":[w,h],"seconds":round(time.monotonic()-t,2),"camera_type":cam.data.type})
    (out/"render-index.json").write_text(json.dumps(records,indent=2))

# Locations from frozen source LOCATION_MAP. These are survey views, not actor anchors.
render("J01_inward",(600,-7.5,6.75),(600,-75,6.75),w=960,h=640)
render("J07_inward",(138.75,-322.5,6.75),(195,-322.5,6.75),w=960,h=640)
render("B19_frontage",(442.5,-322.5,6.75),(447,-289.34,9),w=960,h=640)
render("ROAD_073_north",(352.5,-272,6.75),(352.5,-238,6.75),w=960,h=640)
render("ROAD_076_south",(352.5,-145,6.75),(352.5,-181,6.75),w=960,h=640)
assert native.issubset(set(sc.objects))
print("TARGETED_SURVEY",json.dumps({"native_objects":len(native),"views":len(records),"scope":"VISUAL_REVIEW_ONLY"}))
