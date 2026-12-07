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
rows=[]
for beat,f in [('opening',31),('ending',sc.frame_end-22)]:
    sc.frame_set(f);bpy.context.view_layer.update()
    heads=[eyes(a) for a in actors]
    # Frame the eyes and upper torsos together, not two isolated portraits.
    torsos=[h-Vector((0,0,.34)) for h in heads]
    target=sum(heads+torsos,Vector((0,0,0)))/4
    across=heads[1]-heads[0];across.z=0;across.normalize()
    perpendicular=Vector((-across.y,across.x,0))
    candidates=[]
    for side in (-1,1):
        for shift in (-.65,0,.65):
            for distance in (1.7,2.2,2.8,3.4,4.0):
                loc=target+perpendicular*side*distance+across*shift+Vector((0,0,.12))
                for lens in (24,28,32,35):
                    cam.location=loc;cam.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler();cd.lens=lens
                    bpy.context.view_layer.update()
                    pts=[project(p) for p in heads+torsos]
                    if not all(.09<p.x<.91 and .12<p.y<.88 and p.z>0 for p in pts):continue
                    if not all(visible(loc,p,a) for a,p in zip(actors,heads)):continue
                    # Prefer usable head separation, large framing and less perspective distortion.
                    separation=abs(pts[0].x-pts[1].x)
                    if separation<.18:continue
                    height=sum(abs(pts[i].y-pts[i+2].y) for i in (0,1))/2
                    score=abs(separation-.48)+abs(height-.23)+.015*abs(lens-32)
                    candidates.append((score,side,tuple(loc),lens))
    candidates.sort()
    chosen=[]
    for candidate in candidates:
        if not chosen or candidate[1]!=chosen[0][1]:chosen.append(candidate)
        if len(chosen)==2:break
    if not chosen:
        rows.append({'beat':beat,'frame':f,'status':'NO_CLEAR_TWO_SHOT'})
        continue
    for i,(_,side,loc,lens) in enumerate(chosen,1):
        ns['set_cam'](Vector(loc),target,lens,target,f,5.6)
        bpy.context.view_layer.update()
        sc.render.resolution_percentage=50
        if hasattr(sc,'cycles'):sc.cycles.samples=8
        name=f'{beat}_{i}.png'
        sc.render.filepath=str(out/name)
        bpy.ops.render.render(write_still=True)
        rows.append({'beat':beat,'frame':f,'side':side,'location':loc,'target':list(target),'lens':lens,'image':name})
(out/'camera_candidates.json').write_text(json.dumps({'episode':ep,'status':'CAMERA_TEST_NOT_APPROVED','candidates':rows},indent=2))
