"""Working-only removal of the onion-story backpack from these two projects.
Do not use on stories that require this prop. Never edit the source/RC1 library.
"""
import bpy
def remove_unneeded_backpack():
    ob=bpy.data.objects.get('Backpack')
    if ob is None:return {'status':'already_absent'}
    mats=[m.name for m in ob.data.materials if m] if ob.type=='MESH' else []
    if ob.type!='MESH' or not any(m=='BackpackFab' or m.startswith('BackpackFab.') for m in mats) or ob.children:
        raise RuntimeError('Unexpected Backpack identity; inspect before removal')
    report={'status':'removed','name':ob.name,'materials':mats}
    before=set(bpy.data.objects.keys())
    bpy.data.objects.remove(ob,do_unlink=True)
    assert before-set(bpy.data.objects.keys())=={'Backpack'}
    assert not set(bpy.data.objects.keys())-before
    assert bpy.data.objects.get('ChairFront') is not None
    return report
