"""Small-prop integration using acquired meshes; never procedural substitutes."""
import math


def backpack(R, name='backpack_imported', loc=(0,0,0), parent=None):
    from full_sets import asset
    ob=asset('backpack_jtoastie.glb',1.7)
    ob.name=name
    # Source front is -X and straps face +X. Rotate the real mesh so its
    # pocket faces away from the character's -Y back; preserve the same
    # body/ground/hand anchor envelope as the replaced proxy.
    fac=1.7/1.460846
    ob.scale=(.72/(.925922*fac),1.55/(1.363894*fac),1)
    ob.rotation_euler.z=math.pi/2
    ob.parent=parent;ob.location=loc
    body=R.material('backpack_imported_yellow_v7','#f1df1d',.48)
    trim=R.material('backpack_imported_trim_v7','#d9c21a',.53)
    for i,child in enumerate(ob.children_recursive):
        child.name=name+'_%03d'%i
        if child.type!='MESH':continue
        child.data=child.data.copy()
        for j,ma in enumerate(list(child.data.materials)):
            if ma and 'silver' in ma.name.lower():continue
            child.data.materials[j]=trim if ma and 'brown2' in ma.name.lower() else body
    ob['source_file']='backpack_jtoastie.glb'
    ob['source_creator']='J-Toastie'
    ob['source_license']='CC-BY-3.0'
    return ob
