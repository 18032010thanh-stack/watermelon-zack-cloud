"""Asset inspection stills using the author's Blender materials and light helpers."""
from pathlib import Path
import sys
import math

import bpy
from mathutils import Vector

engine, dest, batch = sys.argv[sys.argv.index("--") + 1:]
engine, dest = Path(engine), Path(dest)
dest.mkdir(parents=True,exist_ok=True)
sys.path[:0] = [str(Path(__file__).resolve().parent), str(engine/"bounce"/"render")]
import horror_props as props
import rc2_rooms as rooms
import sets as S
import sets_school as K

groups={
    "furniture": (*props.FURNITURE,"console","rocking_chair","shelf_photo","lamp"),
    "equipment": (*props.GEAR,*props.RC1,"controller","remote","homework","map_stack","night_light"),
    "environment": ("lamp_broken","door_leaf","plate_stack","mug","medical_cabinet","exam_bed","puddle"),
    "layouts": (*props.BEDROOMS,"kitchen","living"),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE"
scene.eevee.use_shadows=True
scene.eevee.taa_render_samples=16
scene.render.resolution_x=scene.render.resolution_y=384
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.view_settings.view_transform="Standard"
scene.view_settings.look="None"
look = S.LOOKS["day"]
S.sky(scene,"day",look)
sun = S.sun(2.45,58,-24,"#fff1dc",3,shadow=True)
camera = bpy.data.objects.new("Model preview",bpy.data.cameras.new("Model preview"))
scene.collection.objects.link(camera)
camera.data.type="ORTHO"
scene.camera=camera
floor=S.box("Backdrop",(0,0,-0.11),(360,360,0.2),S.mat("Backdrop","#48535a",0.83),bevel=0)
fill=K.area_light((-4,4,7),(4.0,4.0),140,"#b5d4f1",shadow=True,square=True)
persistent=set(scene.objects)
for name in groups[batch]:
    if batch=="layouts":
        root = props.bedroom(name) if name in props.BEDROOMS else rooms.furniture(name)
        platform=S.box("-room size 15x15-", (0,0,-0.035),(15,15,0.07),S.mat("room slab","#867663"),bevel=0)
    else:
        root=props.build(name)
    bpy.context.view_layer.update()
    added=set(scene.objects)-persistent
    points=[o.matrix_world@Vector(c) for o in added if o.type=="MESH" for c in o.bound_box]
    assert points, name
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    centre=(lo+hi)/2
    diameter=max(hi-lo)
    assert diameter>0
    angle=Vector((0.72,1.0,1.50 if batch=="layouts" or name in {"puddle","rug","key_ring"} else 0.82)).normalized()
    camera.location=centre+angle*(8+diameter*2)
    camera.rotation_euler=(-angle).to_track_quat("-Z","Y").to_euler()
    camera.data.clip_end=max(120,diameter*10)
    rotation=camera.rotation_euler.to_matrix().transposed()
    projected=[rotation@(p-centre) for p in points]
    scale=max(max(q[i] for q in projected)-min(q[i] for q in projected) for i in (0,1))
    camera.data.ortho_scale=scale*(1.24 if name=="puddle" else 1.18)
    fill.location=centre + Vector((-0.7,1.4,2.0))*diameter
    fill.data.energy=22*diameter**2
    fill.data.size=1.2*diameter
    scene.render.filepath=str(dest/(name+".png"))
    bpy.ops.render.render(write_still=True)
    for ob in added:
        bpy.data.objects.remove(ob,do_unlink=True)
