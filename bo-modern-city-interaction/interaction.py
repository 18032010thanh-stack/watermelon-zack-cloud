"""Calibrate the actual red R6 used by both earlier Bo openings.
No native object changes, no save. Same actor source, three candidate scales.
Visual candidates only; seated/roof contact needs review.
"""
import bpy,sys,pathlib,json,math
from mathutils import Vector
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/"bo-modern-city-consolidated"))
from common import hierarchy,mesh_desc,bounds,dump
out,engine=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
out=out.resolve();engine=engine.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(engine/"blender"))
import rbx_import
sc=bpy.context.scene
names=["Bus_Stop_01_A","parkBench_A","cafeSet","cafeTableRound_a","Kitchen_DiningChair","Door_Interior_Frame_A_Static","DinnerwareSet_1"]
refs={}
for n in names:
    o=sc.objects.get(n)
    if o:
        bb=bounds(mesh_desc(o))
        if bb: refs[n]={"name":n,"path":hierarchy(o),"bounds":bb,"parts":[{"name":p.name,"bounds":bounds([p])} for p in mesh_desc(o)]}
dump(out/"NATIVE_REFERENCE_BOUNDS.json",refs)
rig=rbx_import.import_avatar(str(engine/"assets/avatars_classic/red"),"Bo_calibration")
actor=rig["root"];parts=rig["parts"];joints=rig["joints"]
bpy.context.view_layer.update()
base=bounds(list(parts.values()));allbase=bounds([o for o in rig["collection"].objects if o.type=="MESH"])
height=base[1][2]-base[0][2]
assert rig["type"]=="R6" and height>0
# Body height not accessory-inclusive; hair clearance recorded separately.
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=960;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
qa=bpy.data.collections.new("QA LIGHT CAMERA ONLY");sc.collection.children.link(qa)
world=bpy.data.worlds.new("QA daylight");world.use_nodes=True;sc.world=world
bg=world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.55,.65,.8,1);bg.inputs[1].default_value=.65
sun=bpy.data.lights.new("QA Sun","SUN");sun.energy=2.75;sun.angle=math.radians(2)
lamp=bpy.data.objects.new("QA Sun",sun);qa.objects.link(lamp);lamp.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));qa.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_end=10000
# Interaction-only regression at native scale 1.0; no foliage or prop mutations.
from mathutils.bvhtree import BVHTree
rows=[]
def ray(origin,direction,distance):
    bpy.context.view_layer.update()
    ok,p,n,i,o,m=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector(origin),Vector(direction),distance=distance)
    return {"object":o.name,"point":list(p),"normal":list(n)} if ok else None
def park_actor():
    actor.location=(0,0,10000);bpy.context.view_layer.update()
def reset():
    actor.scale=(1,1,1)
    for j in joints.values():j.rotation_euler=(0,0,0)
def center(bb):return (Vector(bb[0])+Vector(bb[1]))/2
def show(name,focus,targets,distances):
    # Perspective rays must see head and torso; choose a real clear view, never hide town meshes.
    cand=[]
    for d in distances:
        for a in range(0,360,30):
            r=math.radians(a);p=focus+Vector((d*math.cos(r),d*math.sin(r),d*.22))
            hits=[]
            for point,allowed in targets:
                v=point-p
                q=ray(p,v.normalized(),v.length+.15)
                hits.append(q)
            score=sum(q is not None and q["object"] in allowed for q,(_,allowed) in zip(hits,targets))
            cand.append((score,-d,a,p,hits))
    best=max(cand,key=lambda c:(c[0],c[1]))
    cam.data.type="PERSP";cam.data.lens=32
    cam.location=best[3];cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=str(out/(name+".png"));bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
    return {"camera":list(cam.location),"visible_targets":best[0],"total_targets":len(targets),"rays":best[4]}
def bvh(o):
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh()
    try:return BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons])
    finally:e.to_mesh_clear()
def overlaps(objects):
    result=[]
    for a in parts.values():
        t=bvh(a)
        for o in objects:
            if o.type=="MESH":
                q=t.overlap(bvh(o))
                if q:result.append({"actor_part":a.name,"native_mesh":o.name,"triangle_pairs":len(q)})
    return result
def actor_targets():
    return [(center(bounds([parts[k]])),{parts[k].name}) for k in ("Head","Torso")]
# Actual bus shelter: sample ground and overhead using native ray hits.
reset();park_actor()
bus=sc.objects["Bus_Stop_01_A"];bb=bounds(mesh_desc(bus));lo,hi=map(Vector,bb);mid=(lo+hi)/2
bus_names={o.name for o in mesh_desc(bus)}
valid=[]
for fx in (.25,.5,.75):
    for fy in (.25,.5,.75):
        x=lo.x+(hi.x-lo.x)*fx;y=lo.y+(hi.y-lo.y)*fy
        floor=ray((x,y,lo.z+.45),(0,0,-1),3)
        if not floor or not floor["object"].lower().startswith(("sidewalk","road","street")):continue
        z=floor["point"][2];roof=ray((x,y,z+.25),(0,0,1),20)
        if roof and roof["object"] in bus_names:
            clearance=roof["point"][2]-z
            valid.append((clearance,x,y,z,floor,roof))
if valid:
    h,x,y,z,fl,rf=max(valid,key=lambda v:v[0]);actor.location=(x,y,z);actor.rotation_euler=(0,0,-math.pi/2);bpy.context.view_layer.update()
    clash=overlaps(mesh_desc(bus))
    focus=Vector((x,y,z+4))
    targets=actor_targets()+[(Vector(rf["point"]),bus_names)]
    v=show("Bo_bus_shelter",focus,targets,[10,15,20])
    rows.append({"test":"bus_shelter","floor":fl,"roof":rf,"clearance":h,"actor_top":bounds([o for o in rig["collection"].objects if o.type=="MESH"])[1][2]-z,"mesh_surface_overlaps":clash,"view":v})
else:rows.append({"test":"bus_shelter","status":"HOLD_NO_VALID_FLOOR_ROOF_RAY"})
# R6 seated pose: seat contact from actual surface and leg underside, not the whole prop bounding box.
# Existing dining chair faces the table to its west; park bench faces north (+Y).
for name,seat,yaw in [("parkBench_A","parkBenchWood",0),("Kitchen_DiningChair","Furniture_Kitchen_Chair_Cushion",math.pi/2)]:
    reset();park_actor();o=sc.objects[name];s=sc.objects[seat];lo,hi=map(Vector,bounds([s]));mid=(lo+hi)/2
    samples=[]
    # Find horizontal seat below backrest: choose low, upward-facing surface inside seat footprint.
    for fx in (.25,.5,.75):
        for fy in (.25,.5,.75):
            x=lo.x+(hi.x-lo.x)*fx;y=lo.y+(hi.y-lo.y)*fy
            q=ray((x,y,hi.z+.4),(0,0,-1),hi.z-lo.z+.8)
            if q and q["object"]==seat and q["normal"][2]>.8:samples.append(q)
    if not samples:
        rows.append({"test":name,"status":"HOLD_NO_SEAT_SURFACE"});continue
    seat_z=min(q["point"][2] for q in samples)
    usable=[q for q in samples if abs(q["point"][2]-seat_z)<.12]
    q=min(usable,key=lambda q:(Vector(q["point"])-mid).xy.length)
    # Neutral sitting with rigid R6 legs extending forward. Actual body and geometry remain intact.
    actor.rotation_euler=(0,0,yaw);actor.location=(q["point"][0],q["point"][1],0)
    for k in ("Left Leg","Right Leg"):joints[k].rotation_euler.x=math.pi/2
    bpy.context.view_layer.update()
    leg_bb=bounds([parts["Left Leg"],parts["Right Leg"]]);actor.location.z=seat_z-leg_bb[0][2]+.015
    bpy.context.view_layer.update()
    # Try small offsets along seat front/back to avoid actual backrest collision, keep seat contact.
    orig=actor.location.copy();forward=Vector((-math.sin(yaw),math.cos(yaw),0))
    options=[]
    for shift in (-.25,0,.25):
        actor.location=orig+forward*shift;bpy.context.view_layer.update()
        c=overlaps(mesh_desc(o));options.append((len(c),abs(shift),shift,c))
    _,_,shift,clash=min(options,key=lambda v:(v[0],v[1]))
    actor.location=orig+forward*shift;bpy.context.view_layer.update()
    focus=Vector((actor.location.x,actor.location.y,seat_z+1.7))
    v=show("Bo_seated_"+name,focus,actor_targets()+[(Vector(q["point"]),{seat})],[6,9,12])
    rows.append({"test":name,"seat_ray":q,"seat_z":seat_z,"actor_location":list(actor.location),"mesh_surface_overlaps":clash,"view":v,"note":"R6 rigid legs; surface intersection and image still require QA, not automatic PASS"})
# Standing in actual dining room next to native table, not the obstructed cafe set.
reset();park_actor()
p=Vector((412.8,-268.1,1.9));floor=ray((p.x,p.y,p.z+.45),(0,0,-1),3)
if floor:
    actor.location=(p.x,p.y,floor["point"][2]);actor.rotation_euler=(0,0,math.pi/2);bpy.context.view_layer.update()
    v=show("Bo_B19_dining",actor.location+Vector((-2,0,2.7)),actor_targets(),[5,7,9])
    rows.append({"test":"B19_dining","floor":floor,"view":v,"status":"VISUAL_ONLY"})
dump(out/"BO_INTERACTION_REPORT.json",{"identity":"red R6 original","root_scale":1.0,"neutral_body_bounds":base,"neutral_accessory_bounds":allbase,"tests":rows,"status":"HOLD_VISUAL_QA","scope":"No scenery edits, no saved blend, no repeated scale trials. Small props deferred until story requires."})
