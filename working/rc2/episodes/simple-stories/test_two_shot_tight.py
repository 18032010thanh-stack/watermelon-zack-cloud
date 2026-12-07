"""Camera-only two-shot test on the already baked A/B scenes. No rig or action changes."""
import ast,bpy,math,json,sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
author,out,ep=sys.argv[sys.argv.index('--')+1:]
out=Path(out);out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene;cam=sc.camera;cd=cam.data
actors=[bpy.data.objects[n] for n in ('Mom_rig','Kid_rig')]
tree=ast.parse(Path(author).read_text())
ns={'Vector':Vector,'cam':cam,'cd':cd}
fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='set_cam')
exec(compile(ast.Module(body=[fn],type_ignores=[]),author,'exec'),ns)
def eyes(arm):
    p=arm.pose.bones
    return arm.matrix_world @ ((p['eye.L'].head+p['eye.R'].head)/2)
def visible(loc,p,arm):
    d=p-loc
    hit,pt,_,_,obj,_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),loc,d.normalized(),distance=max(0,d.length-.07))
    return not hit or (obj.original.name.startswith(arm.name.split('_')[0]) and (pt-p).length<.22)
def project(p):
    return world_to_camera_view(sc,cam,p)
# One shared kitchen layout: refine on A only, avoiding redundant B tests.
rows=[]
f=31
sc.frame_set(f);bpy.context.view_layer.update()
heads=[eyes(a) for a in actors]
target=sum(heads,Vector((0,0,0)))/2-Vector((0,0,.14))
base=Vector((-1.8454792499542236,-2.4841701984405518,1.2549018859863281))
for i,(lens,advance) in enumerate(((28,0),(32,0),(36,0),(28,.45)),1):
    loc=base+(target-base).normalized()*advance
    ns['set_cam'](loc,target,lens,target,f,5.6)
    bpy.context.view_layer.update()
    pts=[project(p) for p in heads]
    if not all(.06<p.x<.94 and .12<p.y<.88 and p.z>0 for p in pts):continue
    if not all(visible(loc,p,a) for a,p in zip(actors,heads)):continue
    sc.render.resolution_percentage=50
    if hasattr(sc,'cycles'):sc.cycles.samples=8
    name=f'tight_{i}_{lens}mm.png'
    sc.render.filepath=str(out/name)
    bpy.ops.render.render(write_still=True)
    rows.append(dict(frame=f,location=list(loc),target=list(target),lens=lens,advance=advance,image=name,head_uv=[list(p) for p in pts]))
(out/'camera_candidates.json').write_text(json.dumps({'episode':ep,'status':'TIGHT_CAMERA_TEST_NOT_APPROVED','candidates':rows},indent=2))
