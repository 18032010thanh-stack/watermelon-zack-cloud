"""Acquired carton and single-plate breakfast for the opening insert."""
import bpy,math
import r01_sets as R


def _asset(filename,name,loc=(0,0,0)):
    before=set(bpy.data.objects)
    path=R.STATE['project_root']/'r01_newspaper/assets/breakfast_v8'/filename
    bpy.ops.import_scene.gltf(filepath=str(path));made=set(bpy.data.objects)-before
    root=R.empty(name,loc)
    for o in made:
        if o.parent not in made:o.parent=root
    root['source_provenance']='r01_newspaper/assets/breakfast_v8/PROVENANCE.json'
    return root


def plate(loc):
    root=_asset('breakfast_plate_adapted.glb','opening_acquired_breakfast_plate_v8',loc)
    root.scale=(.56371,)*3
    return root


def carton():
    root=_asset('milk_carton_adapted.glb','opening_acquired_milk_carton_v8')
    root.scale=(.75,.75,.55)
    return root


def update_carton(ob,hand):
    from mathutils import Vector
    ob.location=hand.matrix_world@Vector((0,-.03,-.87))
    # The real carton leans toward the mouth while the blue roof cap remains
    # on the viewer-facing side. Its form is acquired, never a primitive box.
    ob.rotation_euler=(math.radians(-15),math.radians(-12),math.radians(-15))
