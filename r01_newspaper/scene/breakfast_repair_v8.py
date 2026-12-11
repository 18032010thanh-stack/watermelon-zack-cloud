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
    root.rotation_euler.z=math.pi
    return root


def carton():
    root=_asset('milk_carton_adapted.glb','opening_acquired_milk_carton_v8')
    root.scale=(.75,.75,.55)
    return root


def update_carton(ob,hand):
    from mathutils import Vector,Euler
    ob.location=hand.matrix_world@Vector((.012731,-.225976,-.832208))
    # Native XZY right-arm contact, with the actual roof cap facing screen
    # right. Retain this hand-local orientation through the breathing motion.
    local=Euler(tuple(math.radians(a)for a in (-126.18665,-10.08408,-9.67331)),'XYZ').to_matrix()
    ob.rotation_euler=(hand.matrix_world.to_3x3()@local).to_euler('XYZ')
