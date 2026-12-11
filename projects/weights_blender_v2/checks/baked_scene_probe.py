"""Read-only native .blend replay probe, launched in a fresh Blender process.

This reports actual evaluated scene state. It never assigns poses or imports the
shot evaluator. A caller compares it to previously recorded procedural state.
"""
import json,hashlib,sys
from pathlib import Path
import bpy

args=sys.argv[sys.argv.index('--')+1:]
frames=[int(x) for x in args[0].split(',')]
destination=Path(args[1]);results=[]
for source_frame in frames:
    bpy.context.scene.frame_set(source_frame+1)
    bpy.context.view_layer.update()
    row={'source_frame':source_frame,'camera':bpy.context.scene.camera.name,
         'camera_matrix':[round(float(x),8) for r in bpy.context.scene.camera.matrix_world for x in r],
         'lens':bpy.context.scene.camera.data.lens,'objects':{}}
    deps=bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if not obj.animation_data and not (obj.type=='MESH' and obj.data.shape_keys):continue
        item={'hidden':obj.hide_render,'matrix':[round(float(x),8) for r in obj.matrix_world for x in r]}
        if obj.type=='MESH' and obj.data.shape_keys:
            evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
            item['vertices']=[[round(float(x),7) for x in v.co] for v in mesh.vertices]
            evaluated.to_mesh_clear()
        row['objects'][obj.name]=item
    results.append(row)
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(json.dumps({'blender_version':bpy.app.version_string,'scene':bpy.data.filepath,
    'source_frames':frames,'results':results,'visual_approved':False},separators=(',',':'))+'\n')
print(json.dumps({'file':str(destination),'bytes':destination.stat().st_size,'sha256':hashlib.sha256(destination.read_bytes()).hexdigest()}))
