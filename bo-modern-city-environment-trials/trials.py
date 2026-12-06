import bpy,sys,pathlib,json,math,time,collections
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"bo-modern-city-consolidated"))
from common import hierarchy,subtree,mesh_desc,bounds,detail,dump
out,src=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:]);out=out.resolve()
sc=bpy.context.scene
# Precise followup of seven unresolved road connections; do not edit road meshes.
roadroot=sc.objects["StreetMeshes"];vs=[];fs=[]
for o in mesh_desc(roadroot):
    o.data.calc_loop_triangles();base=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices)
    fs.extend(tuple(base+i for i in t.vertices) for t in o.data.loop_triangles)
road=BVHTree.FromPolygons(vs,fs,all_triangles=True)
def hit(x,y,z):
    p,n,i,d=road.ray_cast(Vector((x,y,z)),Vector((0,0,-1)),10000)
    return None if p is None else float(p.z)
reports=[]
for l in json.loads((src/"ROUTE_GEOMETRY_AUDIT.json").read_text())["links"]:
    if l["status"]!="REVIEW":continue
    a,b=[bounds(mesh_desc(sc.objects[k])) for k in (l["a"],l["b"])]
    p=(Vector(a[0])+Vector(a[1]))/2;q=(Vector(b[0])+Vector(b[1]))/2
    v=q-p;v.z=0;dist=v.length;d=v.normalized();n=Vector((-d.y,d.x,0));z=max(a[1][2],b[1][2])+30
    count=math.ceil(dist/.25)+1
    scans=[]
    for off in [-6,-3,0,3,6]:
        heights=[hit((p.lerp(q,i/(count-1))+n*off).x,(p.lerp(q,i/(count-1))+n*off).y,z) for i in range(count)]
        runs=[];start=None
        for i,h in enumerate(heights+[0.]):
            if h is None and start is None:start=i
            if h is not None and start is not None:runs.append([start*dist/(count-1),i*dist/(count-1)]);start=None
        scans.append({"offset":off,"samples":count,"unsupported_intervals_sample_approx":runs,"largest_step":max((abs(x-y) for x,y in zip(heights,heights[1:]) if x is not None and y is not None),default=None)})
    reports.append({"a":l["a"],"b":l["b"],"length":dist,"scans":scans,"prior_obstruction":l["obstruction_at_provisional_height"],"status":"REVIEW_ROLE_CLEARANCE_NO_AUTO_FIX"})
dump(out/"ROAD_SEAM_DETAIL.json",reports)
# Collect B19 interior candidate details using actual named hierarchy.
building=sc.objects["26_bldg"];interior=[o for o in mesh_desc(building) if "/Interior/" in hierarchy(o)]
by_parent=collections.defaultdict(list)
for o in interior:
    q=o
    while q.parent and q.parent.name!="Interior":q=q.parent
    if q.parent:by_parent[q.name].append(o)
rooms=[]
for name,os in by_parent.items():
    bb=bounds(os)
    if bb:rooms.append({"root":name,"bounds":bb,"mesh_count":len(os),"materials":sorted({s.material.name for o in os for s in o.material_slots if s.material})})
dump(out/"B19_INTERIOR_INDEX.json",rooms)
# Matched rendering setup. Save variant before QA lights/cameras are introduced.
cfg=json.loads((pathlib.Path(__file__).resolve().parent.parent/"bo-modern-city-benchmark/config.json").read_text())
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=720;sc.render.resolution_y=1280;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
orig_world=sc.world;orig_camera=sc.camera
world=bpy.data.worlds.new("QA daylight");world.use_nodes=True;world.node_tree.nodes.get("Background").inputs[0].default_value=(.55,.65,.8,1);world.node_tree.nodes.get("Background").inputs[1].default_value=.65;sc.world=world
rig=bpy.data.collections.new("QA_TEMP");sc.collection.children.link(rig)
sun=bpy.data.lights.new("QA Sun","SUN");sun.energy=3;sun.angle=.12
lamp=bpy.data.objects.new("QA Sun",sun);rig.objects.link(lamp);lamp.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));rig.objects.link(cam);sc.camera=cam;cam.data.lens=30;cam.data.clip_start=.05;cam.data.clip_end=10000
frames=[]
def render(name,p,q,ortho=None,w=720,h=1280):
    cam.location=Vector(p);cam.rotation_euler=(Vector(q)-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO" if ortho else "PERSP"
    if ortho:cam.data.ortho_scale=ortho
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=str(out/(name+".png"));bpy.context.view_layer.update()
    t=time.monotonic();bpy.ops.render.render(write_still=True);frames.append({"name":name,"camera":list(p),"target":list(q),"seconds":time.monotonic()-t})
    dump(out/"FRAME_INDEX.json",frames)
park=cfg["cameras"][3]
views=[("park_street",park["camera"],park["target"],None,720,1280),("park_high",(350,-360,130),(270,-200,12),190,1200,900)]
for n,p,q,o,w,h in views:render("A_"+n,p,q,o,w,h)
# Existing native maples: optional reduced-scale variant only, anchor at root origin rather than mesh bbox min.
changes=[]
for r in json.loads((src/"NATIVE_FOLIAGE_ROOTS.json").read_text()):
    if not r["name"].startswith("MapleLeafTreeVar01"):continue
    o=sc.objects.get(r["name"])
    if o is None or "/Park_Foliage/" not in hierarchy(o):continue
    before=o.matrix_world.copy();anchor=before.translation.copy()
    # Trial factor only, no claim smaller is inherently better.
    factor=.8
    o.matrix_world=Matrix.Translation(anchor)@Matrix.Scale(factor,4)@Matrix.Translation(-anchor)@before
    bpy.context.view_layer.update()
    changes.append({"root":o.name,"path":hierarchy(o),"factor":factor,"anchor":list(anchor),"before_matrix":[list(x) for x in before],"after_matrix":[list(x) for x in o.matrix_world],"before_bounds":r["bounds"],"after_bounds":bounds(mesh_desc(o))})
for n,p,q,o,w,h in views:render("B_"+n,p,q,o,w,h)
dump(out/"FOLIAGE_TRIAL.json",{"changes":changes,"status":"TRIAL_ONLY_PENDING_VISUAL_AND_GROUND_CONTACT_QA","external_imports":0})
# Actual existing interior survey: room light and exterior window view; no wall hiding, no new furniture.
# Position chosen from measured inventory of existing apothecary/kitchen cluster, not a new room.
render("B19_exterior_window",(385,-245.76,6.2),(416,-245.76,6.2))
render("B19_inside_counter",(410,-245,7.0),(420,-237,5.0))
render("B19_inside_room",(405,-265,7.0),(421,-250,6.0))
# A temporary point light exposes existing geometry only; does not change native materials.
ld=bpy.data.lights.new("QA interior fill","POINT");ld.energy=1800;ld.shadow_soft_size=2.0
li=bpy.data.objects.new("QA interior fill",ld);rig.objects.link(li);li.location=(410,-248,10)
render("B19_inside_counter_fill",(410,-245,7.0),(420,-237,5.0))
bpy.data.objects.remove(li,do_unlink=True)
# QA context omitted in saved trial; revert camera and world, keep original scene layout.
sc.camera=orig_camera;sc.world=orig_world
for o in list(rig.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(rig)
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(out/"MODERN_CITY_ENVIRONMENT_CANDIDATE.blend"),compress=True)
dump(out/"TRIAL_SUMMARY.json",{"road_links_reviewed":len(reports),"interior_meshes":len(interior),"interior_candidate_roots":len(rooms),"foliage_roots_changed":len(changes),"render_frames":len(frames),"status":"HOLD_VISUAL_REVIEW","scope":"trial copy only, no original change, no exterior asset import, no sofa placement"})
