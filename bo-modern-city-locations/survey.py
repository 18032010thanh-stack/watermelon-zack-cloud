import bpy,sys,json,pathlib,math,time,collections,csv
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve()
sc=bpy.context.scene
def root(n):
    o=sc.objects.get(n)
    if o is None:raise RuntimeError("Missing root "+n)
    return o
def meshes(o):
    return [x for x in [o]+list(o.children_recursive) if x.type=="MESH"]
def bounds(os):
    lo=[float("inf")]*3;hi=[-float("inf")]*3
    for o in os:
        for pt in o.bound_box:
            v=o.matrix_world@Vector(pt)
            for k in range(3):
                lo[k]=min(lo[k],v[k]);hi[k]=max(hi[k],v[k])
    return Vector(lo),Vector(hi)
def info(o,kind):
    os=meshes(o)
    if not os:return None
    lo,hi=bounds(os);c=(lo+hi)/2
    return {"root":o.name,"kind":kind,"center":list(c),"min":list(lo),"max":list(hi),"mesh_objects":len(os)}
city=root("City_Template");street=root("StreetMeshes");build=root("CityTemplateBuildings")
roads=[info(o,"junction" if "intersection" in o.name else "road") for o in sorted(street.children,key=lambda o:o.name)]
roads=[r for r in roads if r]
buildings=[info(o,"building") for o in sorted(build.children,key=lambda o:o.name)];buildings=[r for r in buildings if r]
junctions=[r for r in roads if r["kind"]=="junction"]
for i,r in enumerate(junctions,1):r["id"]="J%02d"%i
for i,r in enumerate(buildings,1):r["id"]="B%02d"%i
extras=[info(root(n),kind) for n,kind in [("Park_Benches","park"),("Bus_Stop_01_A","bus stop"),("26_bldg","interior candidate")]]
for i,r in enumerate(extras,1):r["id"]="P%02d"%i
# Approximate road adjacency from world AABB overlap/near touch. Not a navigability test.
links=[]
for i,a in enumerate(roads):
    for b in roads[i+1:]:
        dx=max(a["min"][0]-b["max"][0],b["min"][0]-a["max"][0],0)
        dy=max(a["min"][1]-b["max"][1],b["min"][1]-a["max"][1],0)
        if math.hypot(dx,dy)<1.5:links.append([a["root"],b["root"]])
locations={"roads":roads,"buildings":buildings,"junctions":junctions,"extras":extras,"road_aabb_candidate_links":links,"note":"Bounds measured from source meshes; AABB connections provisional; no changes or route approvals."}
(out/"LOCATION_MAP.json").write_text(json.dumps(locations,indent=2))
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
lo,hi=bounds(meshes(city));c=(lo+hi)/2
span=max(hi.x-lo.x,(hi.y-lo.y)*1.5)*1.08
render("00_map_top",c+Vector((0,0,max(span,100))),c,span,1800,1200)
labels=[]
for r in buildings+junctions+extras:
    v=world_to_camera_view(sc,cam,Vector(r["center"]))
    labels.append({"id":r["id"],"root":r["root"],"kind":r["kind"],"xy":[v.x,1-v.y]})
(out/"map-labels.json").write_text(json.dumps(labels,indent=2))
# Sample each junction in an existing approach; use nearby straight-road centers.
# Camera height 5 source units is provisional until avatar-scale calibration.
straight=[r for r in roads if r["root"].startswith("straight")]
for r in junctions:
    j=Vector(r["center"])
    near=sorted(straight,key=lambda a:(Vector(a["center"])-j).length)
    a=near[0];p=Vector(a["center"])
    d=Vector((j.x-p.x,j.y-p.y,0))
    if d.length<.1:d=Vector((1,0,0))
    d.normalize()
    p.z=a["max"][2]+5
    target=Vector((j.x,j.y,r["max"][2]+5))
    render(r["id"]+"_street",p,target)
# Representative oblique/low views from actual junctions, not new layout.
for r in (junctions[0],junctions[-1]):
    j=Vector(r["center"])
    render(r["id"]+"_high",j+Vector((65,-65,65)),j,130)
    a=min(straight,key=lambda a:(Vector(a["center"])-j).length);p=Vector(a["center"]);p.z=a["max"][2]+1.7
    render(r["id"]+"_low",p,Vector((j.x,j.y,r["max"][2]+7)))
# Park and bus stop from nearby existing road modules, no object moved.
for r in extras[:2]:
    j=Vector(r["center"]);a=min(straight,key=lambda a:(Vector(a["center"])-j).length)
    p=Vector(a["center"]);p.z=a["max"][2]+5
    render(r["id"]+"_street",p,Vector((j.x,j.y,max(r["min"][2]+4,4))))
# Existing interior: overview only; no cutaway and no edits.
r=extras[2];j=Vector(r["center"]);s=max(Vector(r["max"])-Vector(r["min"]))
render("P03_building_oblique",j+Vector((s,-s,s)),j,s*1.65)
print("SURVEY_REPORT",json.dumps({"roads":len(roads),"junctions":len(junctions),"buildings_or_groups":len(buildings),"renders":len(records),"aabb_candidate_links":len(links),"source_modified":False}),flush=True)
