"""Story-role staging, not a generic survey. Keep full native city untouched.
Render each distinct place separately; reuse measured terrain and author props.
"""
import bpy, json, math, pathlib, sys, time
from mathutils import Vector
out,engine=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
out=out.resolve();out.mkdir(parents=True,exist_ok=True);engine=engine.resolve()
sys.path[:0]=[str(engine/"bounce/render"),str(engine/"bounce/core"),str(engine/"blender"),str(pathlib.Path(__file__).parent.parent/"bo-scene-props")]
import proplib,propinfo,small_props,large_props,rbx_import
small_props.register();large_props.register()
sc=bpy.context.scene
native=set(bpy.data.objects); native_count=len(native)
ground_names={"Part.170","Part.171","Part.173","Part.174","Part.175","Part.176","Part.177"}
# Keep ground and obstacle tests separate. Tree canopy above head height
# is not floor obstruction. Nothing is hidden or deleted.
def support(x,y,dg):
    hit,p,n,_,o,_=sc.ray_cast(dg,(x,y,4.5),(0,0,-1),distance=9)
    if not hit or not (o.name in ground_names or o.name.lower().startswith(("road_","sidewalk","crosswalk"))):raise ValueError(f"{x:.2f},{y:.2f}: {o.name if hit else 'no surface'}")
    if n.z<.9:raise ValueError("sloped support")
    return float(p.z),o.name
def select(sites,half):
    dg=bpy.context.evaluated_depsgraph_get()
    attempts=[]
    # Evaluate a coarse neighbourhood before selecting; sample the actual
    # footprint, not only the center. Reject walls and debris on the ground.
    offsets=sorted(((dx,dy) for dx in range(-24,25,4) for dy in range(-24,25,4)),key=lambda q:q[0]**2+q[1]**2)
    seen=set()
    for dx,dy in offsets:
        for sx,sy in sites:
            x,y=sx+dx,sy+dy
            if (x,y) in seen:continue
            seen.add((x,y))
            try:
                pts=[support(x+ox,y+oy,dg) for ox in (-half[0],-half[0]/2,0,half[0]/2,half[0]) for oy in (-half[1],-half[1]/2,0,half[1]/2,half[1])]
                zs=[a[0] for a in pts]
                if max(zs)-min(zs)>.45:raise ValueError("height variation")
                return x,y,support(x,y,dg)[0],attempts,pts
            except ValueError as e:
                if len(attempts)<25:attempts.append({"xy":[x,y],"reason":str(e)})
    raise ValueError("No usable sampled site: "+str(attempts))
def asset(kind,x,y,z,yaw=0,scale=1):
    o=proplib.build(kind);o.location=(x,y,z);o.rotation_euler.z=math.radians(yaw);o.scale=(scale,)*3
    return o
def box(k,size,pos,color):
    return k.box(size,pos,color,bevel=0.025)
def table(k,x,y):
    box(k,(5,2.8,.22),(x,y,3.0),"#a78059")
    for i in (-2.1,2.1):
        for j in (-1.1,1.1):box(k,(.32,.32,2.9),(x+i,y+j,1.45),"#6b4935")
def actor(name,x,y,z,avatar="ben"):
    rig=rbx_import.import_avatar(str(engine/"assets/avatars_classic"/avatar),name)
    rig["root"].location=(x,y,z);return rig
def sign(label,x,y,z):
    d=bpy.data.curves.new(label,"FONT");d.body=label;d.size=1.1;d.align_x="CENTER";d.extrude=.015
    o=bpy.data.objects.new(label,d);sc.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=(math.pi/2,0,0)
    m=bpy.data.materials.get("role sign") or bpy.data.materials.new("role sign");m.diffuse_color=(.08,.09,.12,1);d.materials.append(m)
    return o
def stage(role,x,y,z):
    k=proplib.Kit("role_"+role);k.root.location=(x,y,z)
    if role=="market":
        for q in (-6,0,6):
            table(k,q,0);box(k,(5.4,3.2,.16),(q,0,6.2),"#bc5b45")
            for i in (-2.35,2.35):
                for j in (-1.35,1.35):box(k,(.14,.14,6.1),(q+i,j,3.05),"#775c44")
            asset("bo_bread_basket",x+q,y,z+3.15)
        sign("MARKET",x,y-1.7,z+6.4);actor("market_scale",x-3,y-4,z);actor("market_vendor",x+3,y+2,z,"dad")
    elif role=="school":
        box(k,(10,.35,1.8),(0,0,5.2),"#dfdbca")
        for q in (-4.8,4.8):box(k,(.6,.6,5.7),(q,0,2.85),"#586879")
        box(k,(.7,.4,.7),(0,-.25,5.5),"#4b9d63")
        sign("SCHOOL",x,y-.26,z+4.9);actor("school_scale",x+2,y-5,z);actor("school_peer",x-3,y-5,z,"kai")
    elif role=="residential":
        asset("bo_open_bin",x+4,y,z,scale=.75);asset("bo_bin_lid",x+4,y,z+4.16,scale=.75)
        actor("resident_scale",x,y,z)
    elif role=="square":
        asset("bo_open_bin",x+5,y,z);asset("bo_bin_lid",x-5,y,z)
        table(k,-7,4);actor("square_scale",x,y-4,z)
    elif role=="alley":
        asset("bo_bin_lid",x,y,z);actor("alley_scale",x,y-4,z)
    elif role=="parking":
        for q in (-8,0,8):
            box(k,(.12,24,.025),(q,0,.025),"#f2f1e8")
        asset("bo_ice_van",x,y,z);actor("parking_scale",x+7,y-4,z)
    elif role=="repair":
        asset("bo_rescue_truck",x,y,z);actor("repair_scale",x+6,y-5,z);sign("AUTO REPAIR",x,y-10,z+5.0)
    elif role=="court":
        # Translate the existing V2 court recipe to the measured native parcel.
        box(k,(28,20,.08),(0,0,.04),"#658f91")
        for q in (-14,0,14):box(k,(.12,20,.03),(q,0,.09),"#f6f3df")
        for q in (-10,10):box(k,(28,.12,.03),(0,q,.09),"#f6f3df")
        k.torus(3,.045,(0,0,.11),"#f6f3df",seg=32,ring=6)
        for side in (-1,1):
            q=side*12;box(k,(.35,.35,8),(q,0,4),"#414b56")
            box(k,(.25,3.4,2),(q-side*1.2,0,7.8),"#f6f3df")
            k.torus(.67,.07,(q-side*2.05,0,7.1),"#b64d30",seg=24,ring=8)
        # Perimeter and open gate. No fence across the entry.
        for yy in (-11.2,11.2):
            for xx in range(-15,16,3):
                if yy>0 and abs(xx)<5:continue
                box(k,(.12,.12,4),(xx,yy,2),"#414b56")
            for xx,w in ([(0,30)] if yy<0 else [(-10,10),(10,10)]):
                for zz in (.35,1.2,2.05,2.9,3.75):box(k,(w,.065,.065),(xx,yy,zz),"#414b56")
        for xx in (-15,15):
            for yy in range(-11,12,3):box(k,(.12,.12,4),(xx,yy,2),"#414b56")
            for zz in (.35,1.2,2.05,2.9,3.75):box(k,(.065,22,.065),(xx,0,zz),"#414b56")
        actor("court_scale",x,y+13,z)
    elif role=="vacant":
        asset("bo_ice_van",x,y,z);asset("bo_rescue_truck",x-16,y+8,z,0);actor("vacant_scale",x+8,y,z)
    bpy.context.view_layer.update()
# Source coordinates from verified LOCATION_MAP and native object inventory.
# These are explicit candidates, not automatically approved locations.
roles=[
 ("market",[(455,-56),(465,-58),(477,-57),(455,27)],(10,8),(0,-33,9),18),
 ("school",[(242,-50),(249,-51),(282,-49),(242,25)],(7,7),(0,-29,8),15),
 ("residential",[(170,-145),(171,-138),(171,-217),(173,-225)],(7,6),(18,0,7),14),
 ("repair",[(827,-253),(827,-265),(825,-277),(828,-290),(835,-207)],(9,12),(19,-22,10),22)
]

# Reuse the same native scene, lighting and rig import; no repeated Blender launch.
sc.render.engine="BLENDER_EEVEE";sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG"
sc.world=bpy.data.worlds.new("role preview daylight");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.55,.65,.8,1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
d=bpy.data.lights.new("role preview sun","SUN");d.energy=2.75;d.angle=.12
sun=bpy.data.objects.new("role preview sun",d);sc.collection.objects.link(sun);sun.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
d=bpy.data.cameras.new("role preview");d.type="PERSP";d.lens=35;d.clip_end=10000
cam=bpy.data.objects.new("role preview",d);sc.collection.objects.link(cam);sc.camera=cam
keep=set(bpy.data.objects);rows=[]
for role,sites,half,offset,span in roles:
    t=time.monotonic()
    try:
        x,y,z,attempts,pts=select(sites,half);stage(role,x,y,z)
        focus=Vector((x,y,z+3.3));cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
        # Target the proposed action area rather than generic facade survey.
        cam.data.lens=30 if role in ("court","parking","vacant","square") else 35
        sc.render.filepath=str(out/(role+".png"));bpy.ops.render.render(write_still=True)
        rows.append(dict(role=role,status="RENDERED_PENDING_VISUAL_QA",center=[x,y,z],footprint_half=half,support=pts,rejected=attempts,seconds=round(time.monotonic()-t,2)))
    except Exception as e:
        rows.append(dict(role=role,status="HOLD",error=str(e)))
    finally:
        for o in list(bpy.data.objects):
            if o not in keep:bpy.data.objects.remove(o,do_unlink=True)
        bpy.context.view_layer.update()
    print("LOCATION STAGING:",json.dumps(rows[-1]),flush=True)
    (out/"ROLE_STAGING.json").write_text(json.dumps({"native_count":native_count,"source_saved":False,"roles":rows},indent=2))
assert native.issubset(set(bpy.data.objects)), "native objects removed"
print("LOCATION BATCH COMPLETE:",len(rows))
