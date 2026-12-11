"""Bounded renderer feasibility check on actual project geometry.

This does not change the production engine or count as reference approval.
"""
import json,sys,os,time
from pathlib import Path
import bpy

project=Path('projects/weights_blender_v2').resolve()
sys.path.insert(0,str(project))
import main

old_configure=main.configure
def configure(args):
    scene=old_configure(args)
    chosen=None
    for name in ('BLENDER_EEVEE_NEXT','BLENDER_EEVEE'):
        try:
            scene.render.engine=name;chosen=name;break
        except TypeError:pass
    if not chosen:raise RuntimeError('This pinned build exposes no EEVEE engine')
    eevee=getattr(scene,'eevee',None)
    if eevee:
        for field,value in [('taa_render_samples',32),('use_raytracing',True)]:
            if hasattr(eevee,field):setattr(eevee,field,value)
    return scene
main.configure=configure

shot=os.environ.get('PROBE_SHOT','walk')
frames={'walk':'975,1019','fire':'8175,8176'}[shot]
out=Path('engine_probe_output')/shot
sys.argv=['blender','--','--shot',shot,'--frame-list',frames,
    '--resolution','1920x1080','--samples','16','--output',str(out),
    '--receipt',str(out/'renderer_receipt.json')]
t=time.monotonic()
main.main()
report=json.loads((out/'renderer_receipt.json').read_text())
report['experiment']='Actual scene EEVEE feasibility; not production approval'
report['wall_seconds']=time.monotonic()-t
report['software_gl_requested']=os.environ.get('LIBGL_ALWAYS_SOFTWARE')=='1'
report['reference_visual_approved']=False
try:
    import gpu
    report['graphics_vendor']=gpu.platform.vendor_get()
    report['graphics_renderer']=gpu.platform.renderer_get()
    report['graphics_version']=gpu.platform.version_get()
except Exception as e:report['graphics_query_error']=str(e)
(out/'experiment.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'shot':shot,'engine':bpy.context.scene.render.engine,
    'wall_seconds':report['wall_seconds'],'render_seconds':report['render_seconds']}))
