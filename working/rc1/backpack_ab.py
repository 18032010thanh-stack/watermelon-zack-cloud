"""A/B same packed scene, same frame, same camera, same settings.
Only remove the identified unused Backpack; report actual geometric evidence.
"""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ep,out=sys.argv[sys.argv.index('--')+1:];out=Path(out);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parent))
from remove_story_props import remove_unneeded_backpack
sc=bpy.context.scene
ob=bpy.data.objects.get('Backpack');chair=bpy.data.objects.get('ChairFront')
assert ob and chair,'Missing expected source objects'
frames={'01':[378,674,791],'02':[424,479,731]}[ep]
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
if sc.render.engine=='CYCLES':
    sc.cycles.samples=16;sc.cycles.seed=18;sc.cycles.use_animated_seed=False
def tree(o,dep):
    ev=o.evaluated_get(dep);mesh=ev.to_mesh()
    try:
        verts=[ev.matrix_world@v.co for v in mesh.vertices]
        faces=[tuple(p.vertices) for p in mesh.polygons]
        return BVHTree.FromPolygons(verts,faces),[[min(v[i] for v in verts) for i in range(3)],[max(v[i] for v in verts) for i in range(3)]]
    finally:ev.to_mesh_clear()
def camera_evidence():
    dep=bpy.context.evaluated_depsgraph_get();camera=sc.camera.evaluated_get(dep)
    corners=camera.data.view_frame(scene=sc)
    xmin,xmax=min(p.x for p in corners),max(p.x for p in corners)
    ymin,ymax=min(p.y for p in corners),max(p.y for p in corners)
    z=sum(p.z for p in corners)/len(corners);origin=camera.matrix_world.translation
    counts={}
    for i in range(25):
        for j in range(25):
            pt=Vector((xmin+(xmax-xmin)*(i+.5)/25,ymin+(ymax-ymin)*(j+.5)/25,z))
            direction=(camera.matrix_world@pt-origin).normalized()
            hit,_,_,_,o,_=sc.ray_cast(dep,origin,direction,distance=100)
            name=o.name if hit else '(none)';counts[name]=counts.get(name,0)+1
    return {'camera_world':list(origin),'grid_ray_hits':counts,'backpack_ray_fraction':counts.get('Backpack',0)/625}
def pose_signature():
    return {'camera_matrix':[list(r) for r in sc.camera.matrix_world],'lens':sc.camera.data.lens,'frame':sc.frame_current}
report={'episode':ep,'status':'AB_RENDER_UNREVIEWED','comparison':'Same baked scene; only Backpack removed','frames':{}}
sc.frame_set(frames[0]);bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get()
bt,bb=tree(ob,dep);overlap=[]
for child in [chair,*chair.children_recursive]:
    if child.type=='MESH':
        ct,cb=tree(child,dep)
        overlap.append({'mesh':child.name,'triangle_pair_overlap_count':len(bt.overlap(ct)),'bounds':cb})
report['backpack']={'name':ob.name,'materials':[m.name for m in ob.data.materials if m],'bounds_world_m':bb,'chair_surface_overlap':overlap}
for f in frames:
    sc.frame_set(f);bpy.context.view_layer.update()
    r={'before_camera':pose_signature(),'before_visibility':camera_evidence()}
    sc.render.filepath=str(out/f'{f:04d}-before.png');bpy.ops.render.render(write_still=True)
    report['frames'][str(f)]=r
report['removal']=remove_unneeded_backpack()
for f in frames:
    sc.frame_set(f);bpy.context.view_layer.update()
    r=report['frames'][str(f)];r['after_camera']=pose_signature();r['after_visibility']=camera_evidence()
    assert r['before_camera']==r['after_camera'],'Camera changed during A/B'
    sc.render.filepath=str(out/f'{f:04d}-after.png');bpy.ops.render.render(write_still=True)
assert bpy.data.objects.get('Backpack') is None
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'story-cleaned.blend'))
(out/'report.json').write_text(json.dumps(report,indent=2))
print('Working cleaned scene and A/B evidence ready; visual review pending')
