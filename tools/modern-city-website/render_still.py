"""Render real native Modern City stills for website reference only."""
import bpy, sys, math, json, time
from pathlib import Path
from mathutils import Vector

view, output = sys.argv[sys.argv.index("--")+1:]
assert view in {"overview-west","overview-east","residential","square","core-northwest","core-northeast","park"}
out=Path(output).resolve()
out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
native=set(sc.objects)
assert len(native)>100, "Native scene not loaded"
bpy.context.view_layer.update()
# Derive the built footprint from real mesh bounds, not a fabricated city layout.
rows=[]
for o in native:
    if o.type!="MESH" or o.hide_render or not o.data.vertices:
        continue
    pts=[o.matrix_world @ Vector(v) for v in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    rows.append((o,lo,hi))
assert len(rows)>100
# Exclude only oversized environment-floor/sky geometry from camera FIT.
# ALL original meshes remain in the scene and render unchanged.
def percentile(values,q):
    a=sorted(values)
    return a[round((len(a)-1)*q)]
centers=[(lo+hi)/2 for _,lo,hi in rows]
sx=percentile([v.x for v in centers],.99)-percentile([v.x for v in centers],.01)
sy=percentile([v.y for v in centers],.99)-percentile([v.y for v in centers],.01)
limit=max(sx,sy,100)*1.2
fit=[]
excluded=[]
for o,lo,hi in rows:
    dx,dy,dz=hi-lo
    if (max(dx,dy)>limit and dz<max(8,.035*max(dx,dy))) or (max(dx,dy,dz)>2*limit and min(dx,dy,dz)>limit*.6):
        excluded.append(o.name)
    else:
        fit.extend(Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z))
assert fit, "No built footprint"
lo=Vector(tuple(min(p[i] for p in fit) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in fit) for i in range(3)))
center=(lo+hi)/2
# Prior native staging daylight recipe; no night/headlight story effects.
sc.render.engine="BLENDER_EEVEE"
sc.render.resolution_percentage=100
sc.render.resolution_x=1440
sc.render.resolution_y=1120
sc.render.image_settings.file_format="PNG"
sc.render.image_settings.color_mode="RGB"
sc.render.film_transparent=False
sc.render.use_compositing=False
sc.render.use_sequencer=False
sc.world=bpy.data.worlds.new("website preview daylight")
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value=(.55,.65,.8,1)
bg.inputs[1].default_value=.65
d=bpy.data.lights.new("website daylight sun","SUN")
d.energy=3.6
d.angle=.12
sun=bpy.data.objects.new("website daylight sun",d)
sc.collection.objects.link(sun)
sun.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
# No additive artificial lamps from previous story. Temporary session only.
for o in native:
    if o.type=="LIGHT":
        o.hide_render=True
sc.view_settings.view_transform="AgX"
sc.view_settings.exposure=0.3
sc.view_settings.gamma=1.0
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):
    sc.eevee.taa_render_samples=24
cd=bpy.data.cameras.new("website still camera")
cam=bpy.data.objects.new("website still camera",cd)
sc.collection.objects.link(cam)
sc.camera=cam
cd.clip_start=.1
cd.clip_end=max(10000,8*(hi-lo).length)
cd.dof.use_dof=False
if view.startswith("core") or view=="park":
    # Exact bounding box of the 62 building roots from the existing RC1
    # LOCATION_MAP.json. Frame the built town, not undeveloped map terrain.
    # This is camera composition only; no meshes or source scenery are hidden.
    if view=="park":
        l=Vector((150,-302,0)); h=Vector((405,-100,74))
        direction=Vector((-.62,.55,1.45)).normalized()
    else:
        l=Vector((70,-480,-10)); h=Vector((960,28,250))
        direction=Vector((-.72,1,1.65) if view=="core-northwest" else (.75,1,1.55)).normalized()
    fit2=[Vector((x,y,z)) for x in (l.x,h.x) for y in (l.y,h.y) for z in (l.z,h.z)]
    fcenter=(l+h)/2
    rot=(-direction).to_track_quat("-Z","Y")
    right=rot @ Vector((1,0,0))
    up=rot @ Vector((0,1,0))
    xx=[p.dot(right) for p in fit2]; yy=[p.dot(up) for p in fit2]
    focus=fcenter+right*((min(xx)+max(xx))/2-fcenter.dot(right))+up*((min(yy)+max(yy))/2-fcenter.dot(up))
    cam.location=focus+direction*(max((hi-lo).length,100)*1.6)
    cam.rotation_euler=rot.to_euler()
    cd.type="ORTHO"
    cd.ortho_scale=(1.04 if view=="park" else 1.055)*max(max(xx)-min(xx),(max(yy)-min(yy))*sc.render.resolution_x/sc.render.resolution_y)
elif view.startswith("overview"):
    direction=Vector((-1,-1,1.15) if view=="overview-west" else (1,-1,.98)).normalized()
    # Frame every built mesh bounding corner in the camera's projected plane.
    rot=(-direction).to_track_quat("-Z","Y")
    right=rot @ Vector((1,0,0))
    up=rot @ Vector((0,1,0))
    xx=[p.dot(right) for p in fit]
    yy=[p.dot(up) for p in fit]
    midx=(min(xx)+max(xx))/2
    midy=(min(yy)+max(yy))/2
    focus=center+right*(midx-center.dot(right))+up*(midy-center.dot(up))
    cam.location=focus+direction*(max((hi-lo).length,50)*1.6)
    cam.rotation_euler=rot.to_euler()
    cd.type="ORTHO"
    cd.ortho_scale=1.09*max(max(xx)-min(xx),(max(yy)-min(yy))*sc.render.resolution_x/sc.render.resolution_y)
else:
    # Coordinates from prior real native location staging, not newly created sets.
    if view=="residential":
        focus=Vector((171,-180,9))
        offset=Vector((94,-112,100))
        cd.lens=38
    else:
        focus=Vector((285,-433,7))
        offset=Vector((-100,-100,105))
        cd.lens=38
    cam.location=focus+offset
    cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
    cd.type="PERSP"
assert native.issubset(set(sc.objects)), "Native object removed"
bpy.context.view_layer.update()
meta={"view":view,"source":"MODERN_CITY_OPTIMIZED_WORKING.blend","native_objects":len(native),"native_render_meshes":len(rows),"fit_bounds":[list(lo),list(hi)],"fit_only_excluded":excluded,"camera_location":list(cam.location),"camera_rotation":list(cam.rotation_euler),"camera_type":cd.type,"ortho_scale":cd.ortho_scale if cd.type=="ORTHO" else None,"resolution":[sc.render.resolution_x,sc.render.resolution_y],"lighting":"daylight preview, temporary sun and world","source_saved":False,"new_geometry":False}
print("CITY_STILL_SETUP="+json.dumps(meta),flush=True)
sc.render.filepath=str(out/(view+".png"))
t=time.monotonic()
bpy.ops.render.render(write_still=True)
p=out/(view+".png")
assert p.is_file() and p.stat().st_size>10000
meta.update(seconds=round(time.monotonic()-t,3),png_bytes=p.stat().st_size)
(out/(view+".json")).write_text(json.dumps(meta,indent=2))
print("CITY_STILL_RENDERED="+json.dumps(meta),flush=True)
