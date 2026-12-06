"""Benchmark-only input adapter; execute original room_set.py unchanged.
The ZIP has no doc_mpfb.blend/doc_room.blend, and living_room.py needs
only room objects, not Doc. Use the ready family rig as temporary
scaffold, remove all original input objects (except Cam) afterward.
No author scripts or production episode files modified.
"""
import bpy,sys,runpy,json
from pathlib import Path
a=sys.argv.index('--');root=Path(sys.argv[a+1]).resolve()
original={o.name for o in bpy.data.objects}
# Avoid two possible active rigs in the original room builder.
kid=bpy.data.objects.get('Kid_rig')
if kid:
    for n in [o.name for o in kid.children_recursive][::-1]+[kid.name]:
        o=bpy.data.objects.get(n)
        if o:bpy.data.objects.remove(o,do_unlink=True)
sys.argv=sys.argv[:a+1]+['none','16','360']
runpy.run_path(str(root/'room_set.py'),run_name='__main__')
assert bpy.context.mode=='OBJECT'
# Source removes the studio lights/backdrop itself; exclude their original
# names because fresh room objects could reuse a name. Keep the source Cam
# (living_room.py explicitly skips it).
studio={'Cam','ViewRig','Backdrop','Key','Fill','Rim','RimL'}
removed=[]
for n in sorted(original-studio):
    o=bpy.data.objects.get(n)
    if o:
        removed.append(n);bpy.data.objects.remove(o,do_unlink=True)
assert not any(o.type=='ARMATURE' for o in bpy.context.scene.objects)
out=root/'renders'/'doc_room.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print('ROOM_SCAFFOLD_REMOVED',json.dumps(removed),flush=True)
