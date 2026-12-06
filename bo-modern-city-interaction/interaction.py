"""Calibrate the actual red R6 used by both earlier Bo openings.
No native object changes, no save. Same actor source, scale 1.0; targeted delta only.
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
# Delta only: previous park bench and B19 standing evidence remain valid.
# Cache static native BVHs; search placement, do not change the town or actor scale.
def colliders(actor_objects,native):
    hits=[]
    for p in actor_objects:
        t=bvh(p)
        for n,tree in native:
            q=t.overlap(tree)
            if q:hits.append({"actor_part":p.name,"native_mesh":n,"triangle_pairs":len(q)})
    return hits
actor_meshes=[o for o in rig["collection"].objects if o.type=="MESH"]
# Bus: choose a point under the roof with no frame or glass intersection, not maximum roof height.
reset();park_actor()
bus=sc.objects["Bus_Stop_01_A"];lo,hi=map(Vector,bounds(mesh_desc(bus)))
native=[(o.name,bvh(o)) for o in mesh_desc(bus)];names={n for n,t in native}
options=[]
for fx in (.18,.30,.42,.54,.66,.78,.86):
    for fy in (.20,.35,.50,.65,.80):
        x=lo.x+(hi.x-lo.x)*fx;y=lo.y+(hi.y-lo.y)*fy
        park_actor();floor=ray((x,y,lo.z+.45),(0,0,-1),3)
        if not floor or not floor["object"].lower().startswith("sidewalk"):continue
        z=floor["point"][2];roof=ray((x,y,z+.25),(0,0,1),20)
        if not roof or roof["object"] not in names or roof["point"][2]-z<5.9:continue
        for yaw in (-math.pi/2,math.pi/2,0,math.pi):
            actor.location=(x,y,z);actor.rotation_euler=(0,0,yaw);bpy.context.view_layer.update()
            hits=colliders(actor_meshes,native)
            options.append((len(hits),sum(h["triangle_pairs"] for h in hits),abs(fx-.5)+abs(fy-.5),x,y,z,yaw,floor,roof,hits))
            if not hits:break
if options:
    _,_,_,x,y,z,yaw,fl,rf,hits=min(options,key=lambda x:x[:3])
    actor.location=(x,y,z);actor.rotation_euler=(0,0,yaw);bpy.context.view_layer.update()
    focus=Vector((x,y,z+4.5))
    v=show("Bo_bus_clearance_delta",focus,actor_targets()+[(Vector(rf["point"]),names)],[12,16,20])
    rows.append({"test":"bus","floor":fl,"roof":rf,"actor_location":list(actor.location),"yaw":yaw,"roof_clearance":rf["point"][2]-z,"actor_top":allbase[1][2],"mesh_surface_overlaps":hits,"tested_candidates":len(options),"view":v})
else:rows.append({"test":"bus","status":"HOLD_NO_VALID_POSITION"})
# Dining cushion: use isolated cushion BVH for precise top surface, independent of occluding tabletop.
# Include nearby table/chair meshes in overlap test; a collision means this seat isn't approved yet.
reset();park_actor()
chair=sc.objects["Kitchen_DiningChair"];seat=sc.objects["Furniture_Kitchen_Chair_Cushion"]
lo,hi=map(Vector,bounds([seat]));mid=(lo+hi)/2;tree=bvh(seat)
samples=[]
for fx in (.25,.5,.75):
    for fy in (.25,.5,.75):
        x=lo.x+(hi.x-lo.x)*fx;y=lo.y+(hi.y-lo.y)*fy
        q,n,idx,d=tree.ray_cast(Vector((x,y,hi.z+.25)),Vector((0,0,-1)),hi.z-lo.z+.5)
        if q is not None and abs(n.z)>.8:samples.append((q,n))
if samples:
    # Limit static BVH checks to actual nearby B19 interior geometry; don't move furniture.
    native=[]
    for o in sc.objects:
        if o.type!="MESH" or "/26_bldg/" not in hierarchy(o) or "/Interior/" not in hierarchy(o):continue
        b=bounds([o])
        if b and all(b[0][k]<=mid[k]+(5 if k<2 else 6) and b[1][k]>=mid[k]-(5 if k<2 else 3) for k in range(3)):
            native.append((o.name,bvh(o)))
    for k in ("Left Leg","Right Leg"):joints[k].rotation_euler.x=math.pi/2
    options=[]
    for yaw in (math.pi/2,-math.pi/2,0,math.pi):
        actor.rotation_euler=(0,0,yaw)
        for q,n in samples:
            actor.location=(q.x,q.y,0);bpy.context.view_layer.update()
            b=bounds([parts["Left Leg"],parts["Right Leg"]]);actor.location.z=q.z-b[0][2]+.015;bpy.context.view_layer.update()
            hits=colliders(actor_meshes,native)
            options.append((len(hits),sum(h["triangle_pairs"] for h in hits),(q-mid).xy.length,yaw,actor.location.copy(),list(q),hits))
    _,_,_,yaw,p,q,hits=min(options,key=lambda v:v[:3])
    actor.location=p;actor.rotation_euler=(0,0,yaw);bpy.context.view_layer.update()
    v=show("Bo_dining_seat_delta",p+Vector((0,0,3.4)),actor_targets()+[(Vector(q),{seat.name})],[7,9,11])
    rows.append({"test":"dining_seat","seat_contact":q,"actor_location":list(p),"yaw":yaw,"mesh_surface_overlaps":hits,"tested_candidates":len(options),"native_meshes_checked":len(native),"view":v})
else:rows.append({"test":"dining_seat","status":"HOLD_NO_CUSHION_SURFACE"})
dump(out/"BO_INTERACTION_DELTA.json",{"identity":"red R6","scale":1.0,"tests":rows,"status":"HOLD_VISUAL_QA","scope":"Only two unresolved interactions; no native edits; no previous renders repeated. If seat has no valid pose, defer seat-specific staging to actual story rather than resizing Bo or furniture."})
