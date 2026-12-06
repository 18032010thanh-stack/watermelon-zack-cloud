"""A2: one-time clean reference scene from accepted C019 packed source reproduction.
No new animation, no source asset/material/light modification.
The baked original onion timeline is retained as reference, not a new episode.
"""
import bpy,sys,json,hashlib
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
def light_snapshot():
    bg=sc.world.node_tree.nodes['Background']
    return {'view_transform':sc.view_settings.view_transform,'exposure':sc.view_settings.exposure,'gamma':sc.view_settings.gamma,'look':sc.view_settings.look,'world_strength':bg.inputs['Strength'].default_value,'world_color':list(bg.inputs['Color'].default_value),'lights':{o.name:{'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color),'matrix':[list(r) for r in o.matrix_world],'size':getattr(o.data,'size',None),'angle':getattr(o.data,'angle',None),'shadow_soft_size':getattr(o.data,'shadow_soft_size',None)} for o in sc.objects if o.type=='LIGHT'}}
def frame_state(f):
    sc.frame_set(f);bpy.context.view_layer.update()
    return {'light':light_snapshot(),'camera':[list(x) for x in sc.camera.matrix_world],'lens':sc.camera.data.lens,'objects':{o.name:{'matrix':[list(x) for x in o.matrix_world],'data':o.data.name if o.data else None,'hide_render':o.hide_render} for o in sc.objects}}
frames=(100,466,800)
before={f:frame_state(f) for f in frames}
chair_names=sorted(o.name for o in sc.objects if 'chair' in o.name.lower())
assert chair_names,'Source dining chair missing'
bag=bpy.data.objects.get('Backpack')
assert bag is not None,'Expected source kitchen Backpack absent; do not substitute another object'
remove=[o.name for o in bag.children_recursive]+[bag.name]
for name in reversed(remove):
    ob=bpy.data.objects.get(name)
    if ob:bpy.data.objects.remove(ob,do_unlink=True)
after={f:frame_state(f) for f in frames}
for f in frames:
    assert before[f]['light']==after[f]['light'],('Lighting changed',f)
    assert before[f]['camera']==after[f]['camera'] and before[f]['lens']==after[f]['lens'],('Camera changed',f)
    assert {k:v for k,v in before[f]['objects'].items() if k not in remove}==after[f]['objects'],('Other object changed',f)
assert sorted(o.name for o in sc.objects if 'chair' in o.name.lower())==chair_names
k=after[466]['light'];expected={'Sun':4.5,'WindowFill':160,'CeilFill':100,'CamFill':70,'LampPt':25}
for n,v in expected.items():assert abs(k['lights'][n]['energy']-v)<1e-5,(n,k['lights'][n])
assert k['view_transform']=='Khronos PBR Neutral' and abs(k['exposure']+.25)<1e-6 and abs(k['world_strength']-.15)<1e-6
# Save the intact source timeline as reference template. Later new episodes
# need explicit source action/pose transfer, not direct old story playback.
sc.frame_set(800);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'author-clean-reference.blend'))
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.cycles.samples=16
sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/'f800-clean-raw.png')
bpy.ops.render.render(write_still=True)
report={'status':'A2_CLEAN_REFERENCE_UNREVIEWED','source':'C019 artifact 15983812766, source director + original fixes','removed':remove,'chairs_preserved':chair_names,'source_lights_unchanged_at_frames':list(frames),'camera_and_remaining_object_states_unchanged_at_frames':list(frames),'kitchen_light':k,'living_room_frame100_light':after[100]['light'],'preserved_story_specific_objects':[n for n in ('SofaBackpack','BackpackPocket','BagTest','Remote') if bpy.data.objects.get(n)],'limits':['Only kitchen Backpack removed; do not remove living-room BagTest required by original source director. Exclude unrelated sofa props in later production if the selected story does not need them.','Original timeline is retained for reference; not a neutral new-episode stage.','Living room is appended source room reproduction, not independently reconstructed Doc rig. Street is window background only. Doc original studio/room evidence does not supply ready reusable blend.','No new light power/exposure correction. C036 brightness varies with blocking/framing; source look must be checked in later shots.','Visual review of f800 required before A2 acceptance.']}
(out/'a2-report.json').write_text(json.dumps(report,indent=2))
print('A2 SOURCE SCENE CLEANED; AWAIT VISUAL REVIEW',flush=True)
