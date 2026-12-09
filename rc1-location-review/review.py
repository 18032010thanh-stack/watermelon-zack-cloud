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


# Scoped physical-light checks using existing sedan geometry; no episode content.
import math
native_before={o.name:(tuple(tuple(v) for v in o.matrix_world),o.hide_render) for o in native}
sun.energy=.12
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.14
sc.view_settings.exposure=.25
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def clear(a,b):
    d=b-a
    if d.length<.1:return False
    hit,p,n,i,o,m=sc.ray_cast(dg,a,d.normalized(),distance=max(.001,d.length-.12))
    return not hit
def support(x,y):
    hit,p,n,i,o,m=sc.ray_cast(dg,(x,y,12),(0,0,-1),distance=16)
    if hit and o.name.lower().startswith(("road_","sidewalk","crosswalk")):return p,o.name
    return None,(o.name if hit else "NO_HIT")
def blocker(a,b):
    d=b-a
    hit,p,n,i,o,m=sc.ray_cast(dg,a,d.normalized(),distance=max(.001,d.length-.12))
    return o.name if hit else None
receipts=[]
for label,root_name,lens_name,grill_name,axis in [
    ("red","Sedan (red)","light_white","grill",(1,0,0)),
    ("white","Sedan (white)","light_white.001","grill.001",(0,1,0))]:
    root=sc.objects.get(root_name);lens=sc.objects.get(lens_name)
    if root is None or lens is None:raise RuntimeError("missing native sedan/lens")
    direction=Vector(axis);side=Vector((-direction.y,direction.x,0))
    origin=root.matrix_world.translation
    vertices=[lens.matrix_world@v.co for v in lens.data.vertices]
    front=max((v-origin).dot(direction) for v in vertices)
    front_verts=[v for v in vertices if (v-origin).dot(direction)>front-.65]
    origins=[]
    for sign in (-1,1):
        vs=[v for v in front_verts if sign*(v-origin).dot(side)>.65]
        if not vs:raise RuntimeError("cannot distinguish native lens sides")
        q=sum(vs,Vector((0,0,0)))/len(vs)+direction*.25
        origins.append(q)
    # Test reachable points before any rendering. No fabricated floor.
    trials=[]
    for dist in (3,5,8,11,15,20):
        for lateral in (0,-1.5,1.5,-3,3,-5,5):
            center=sum(origins,Vector((0,0,0)))/2+dist*direction+lateral*side
            ground,obj=support(center.x,center.y)
            if ground is None:
                trials.append(dict(distance=dist,lateral=lateral,support=obj,clear=[False,False]));continue
            target=ground+Vector((0,0,2.5))
            blockers=[blocker(p,target) for p in origins]
            visible=[b is None and (target-p).normalized().dot(direction)>.85 for p,b in zip(origins,blockers)]
            trials.append(dict(distance=dist,lateral=lateral,ground=list(ground),support=obj,clear=visible,blockers=blockers))
    valid=[t for t in trials if all(t["clear"])]
    if not valid:
        receipts.append(dict(car=root_name,lens=lens_name,origins=[list(p) for p in origins],trials=trials,status="HOLD_NO_CLEAR_BEAM"))
        (out/"CAR_DIAGNOSTICS.json").write_text(json.dumps(receipts,indent=2))
        mid=sum(origins,Vector((0,0,0)))/2
        for j,sign in enumerate((-1,1,0) if label=="red" else (-1,1)):
            render(label+"_blocked_diagnostic_"+str(j),mid+direction*10+side*sign*12+Vector((0,0,6)),mid,w=960,h=640)
        continue
    choice=min(valid,key=lambda t:abs(t["distance"]-8)+abs(t["lateral"]))
    ground=Vector(choice["ground"]);target=ground+Vector((0,0,2.5))
    lights=[]
    for i,q in enumerate(origins):
        d=bpy.data.lights.new("RC1_test_"+label+str(i),"SPOT");d.color=(1,.88,.70);d.spot_size=math.radians(38);d.spot_blend=.25
        ob=bpy.data.objects.new(d.name,d);rig.objects.link(ob);ob.location=q
        ob.rotation_euler=(target-q).to_track_quat("-Z","Y").to_euler();lights.append(ob)
    # Same camera and target for A/B. No actor/contact approval implied.
    mid=(origin+ground)/2+Vector((0,0,2))
    # The midpoint of the headlights can lie inside the bumper: inspect each actual emitter separately.
    from bpy_extras.object_utils import world_to_camera_view
    camera_trials=[];good=[]
    for forward in (12,18,24,6):
        for lateral in (10,-10,15,-15,5,-5,0):
            for height in (5,8,11):
                p=mid+direction*forward+side*lateral+Vector((0,0,height))
                cam.location=p;cam.rotation_euler=(mid-p).to_track_quat("-Z","Y").to_euler();cam.data.type="PERSP";cam.data.lens=30
                sc.render.resolution_x=960;sc.render.resolution_y=640
                bpy.context.view_layer.update()
                probes=[target,ground+Vector((0,0,.15)),*origins]
                blocks=[blocker(p,q) for q in probes]
                projected=[world_to_camera_view(sc,cam,q) for q in probes]
                framed=all(q.z>0 and .06<q.x<.94 and .06<q.y<.94 for q in projected)
                camera_trials.append(dict(camera=list(p),blockers=blocks,framed=framed))
                if not any(blocks) and framed:good.append(p)
    (out/(label+"_camera_trials.json")).write_text(json.dumps(camera_trials,indent=2))
    if not good:
        for ob in lights:ob.data.energy=0
        receipts.append(dict(car=root_name,lens=lens_name,origins=[list(p) for p in origins],trials=trials,status="HOLD_NO_CLEAR_CAMERA"))
        (out/"CAR_DIAGNOSTICS.json").write_text(json.dumps(receipts,indent=2))
        for j,sign in enumerate((-1,1,0) if label=="red" else (-1,1)):render(label+"_camera_diagnostic_"+str(j),mid+direction*10+side*sign*12+Vector((0,0,6)),mid,w=960,h=640)
        continue
    for energy in ((0,3500,10000) if label=="red" else (3500,10000)):
        for ob in lights:ob.data.energy=energy
        render(label+"_energy_"+str(energy),good[0],mid,w=960,h=640)
    receipts.append(dict(car=root_name,lens=lens_name,origins=[list(p) for p in origins],target=list(target),chosen=choice,trials=trials,energy_variants=([0,3500,10000] if label=="red" else [3500,10000]),scope="geometry and light comparison only"))
    for ob in lights:ob.data.energy=0
    (out/"CAR_DIAGNOSTICS.json").write_text(json.dumps(receipts,indent=2))
# One bench size/access view, no jump proof.
bench=sc.objects.get("parkBench_A.001")
if bench is None:raise RuntimeError("missing native bench")
sun.energy=2.5;sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
verts=[ob.matrix_world@Vector(v) for ob in bench.children_recursive if ob.type=="MESH" for v in ob.bound_box]
if not verts:raise RuntimeError("no bench geometry")
lo=[min(p[i] for p in verts) for i in range(3)]
hi=[max(p[i] for p in verts) for i in range(3)]
p=Vector([(a+b)/2 for a,b in zip(lo,hi)])
 # Bench visual already recorded in R2 artifact 16073288915; no repeated render.
assert native.issubset(set(sc.objects))
assert all((tuple(tuple(v) for v in o.matrix_world),o.hide_render)==native_before[o.name] for o in native)
(out/"TARGETED_RECEIPT.json").write_text(json.dumps(dict(scope="native physical light and bench size; not actor interaction approval",cars=receipts,bench=dict(root=bench.name,min=lo,max=hi),native_retained=len(native)),indent=2))
