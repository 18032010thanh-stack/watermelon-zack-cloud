"""F18904–18918 reuses the authored cottage/lying rig, not source pixels."""
from shots import courtyard
SUPPORTED_RANGES=((18904,18919),)

def build_scene():
    ctx=courtyard.build_scene();ctx['supported_ranges']=SUPPORTED_RANGES
    evaluate(ctx,18904);return ctx

def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not 18904<=f<18919:raise ValueError('Outside train memory cut')
    mapped=3778+f-18904
    result=courtyard.evaluate(ctx,mapped)
    courtyard._expression(ctx['hero'],'angry','clenched',.30,0)
    features=ctx['hero']['features']
    for name in ('mouth','closed_mouth'):courtyard._visible(features[name],False)
    courtyard._visible(features['clenched_mouth'],True)
    # The reused pose is evaluated at its original source frame, but native
    # keys must be written on the flashback's absolute destination timeline.
    ctx['source_frame']=f
    return {'frame':f,'mapped_authored_pose':mapped,'visual_approved':False,'scope':'Same source low cottage angle; likeness still requires comparison'}

def bake(ctx,blender_frame):courtyard.bake(ctx,blender_frame)
def finalize(ctx):courtyard.finalize(ctx)

