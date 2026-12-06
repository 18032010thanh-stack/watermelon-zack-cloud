"""C036: compare real source lighting at onion f466 with C035.
Exact source setup first; optional exposure candidate measured against source
skin highlights. No new lights, material or pose change. Not automatic PASS.
"""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Matrix
args=sys.argv[sys.argv.index('--')+1:]
reference,current,out,delta=Path(args[0]),Path(args[1]),Path(args[2]),float(args[3])
out.mkdir(parents=True,exist_ok=True)
NAMES=('Sun','WindowFill','CeilFill','CamFill','LampPt')
def snapshot():
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    bg=sc.world.node_tree.nodes.get('Background')
    assert bg
    lights={}
    for name in NAMES:
        o=bpy.data.objects[name];d=o.data
        p={'type':d.type,'energy':d.energy,'color':list(d.color),'matrix_world':[list(r) for r in o.matrix_world]}
        for k in ('angle','size','size_y','shape','shadow_soft_size','use_shadow','spread'):
            if hasattr(d,k):p[k]=getattr(d,k)
        lights[name]=p
    return {'lights':lights,'world_color':list(bg.inputs['Color'].default_value),'world_strength':bg.inputs['Strength'].default_value,'view_transform':sc.view_settings.view_transform,'look':sc.view_settings.look,'exposure':sc.view_settings.exposure,'gamma':sc.view_settings.gamma,'other_lights':[o.name for o in sc.objects if o.type=='LIGHT' and o.name not in NAMES]}
bpy.ops.wm.open_mainfile(filepath=str(reference));sc=bpy.context.scene;sc.frame_set(466)
source=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(current));sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
before=snapshot()
# Restore the *actual* benchmark kitchen rig, not a guessed replacement.
for name,p in source['lights'].items():
    o=bpy.data.objects[name];d=o.data
    assert d.type==p['type']
    o.matrix_world=Matrix(p['matrix_world'])
    for k,v in p.items():
        if k not in ('type','matrix_world'):setattr(d,k,v)
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=source['world_color']
bg.inputs['Strength'].default_value=source['world_strength']
sc.view_settings.view_transform=source['view_transform']
sc.view_settings.look=source['look']
sc.view_settings.exposure=source['exposure'];sc.view_settings.gamma=source['gamma']
bpy.context.view_layer.update()
exact=snapshot()
assert not exact['other_lights'],('Unexpected extra current lights; do not silently alter',exact['other_lights'])
# Comparison uses C035 saved pose/camera; retain hands/props unchanged.
rig=bpy.data.objects['Mom_rig'];spoon=bpy.data.objects['P_wooden_spoon']
def owner(): 
    bpy.context.view_layer.update()
    return (rig.matrix_world@rig.pose.bones['wrist.L'].matrix).inverted()@spoon.matrix_world
owner0=owner()
report={'status':'C036_AUTHOR_LIGHT_COMPARISON_UNREVIEWED','reference':'C019 author-packed.blend f466; original kitchen_set.py','current':'C035 scoop-packed.blend withdrawal pose','source':source,'current_before':before,'exact_source_restored':exact,'identical_kitchen_light_snapshot_before':all(before[k]==source[k] for k in ('lights','world_color','world_strength','view_transform','look','exposure','gamma')),'candidate_delta_ev':delta,'limits':['Variant A is exact source values. Variant B is reference-guided exposure test, NOT an author-written numeric exposure.','Display-referred ROI luminance ratio only estimates the correction; visual comparison decides.','No changes to pose, grip, light power, shaders, scene or camera. Different actor orientation relative to window can still change local highlights.']}
def render(name,exposure):
    sc.view_settings.exposure=exposure
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.cycles.samples=16;sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    o=owner();drift=max(abs(o[i][j]-owner0[i][j]) for i in range(4) for j in range(4))
    assert drift<.0005,('Prop ownership changed',drift)
    report.setdefault('variants',[]).append({'name':name,'exposure':exposure,'owner_matrix_max_delta':drift})
    (out/'lighting.json').write_text(json.dumps(report,indent=2))
render('A-source-exact',source['exposure'])
render('B-reference-calibrated',source['exposure']+delta)
# Leave working scene unchanged; neither candidate is active yet.
print('SOURCE LIGHTS',json.dumps(report,indent=2))
