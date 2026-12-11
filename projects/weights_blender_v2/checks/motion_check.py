"""Measure actual evaluated Blender rig contacts, reach and screen positions."""
import argparse,json,math,sys
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import main
from assets.characters import build_hero,pose_hero,build_passer,pose_passer

out=Path(sys.argv[sys.argv.index('--')+1])
scene=main.configure(SimpleNamespace(samples=1,resolution='1920x1080'))
hero=build_hero();passer=build_passer()
for rig in (hero,passer):rig['base_visibility']={o.name:o.hide_render for o in main.rig_objects(rig)}
cam=bpy.data.objects.new('QA camera',bpy.data.cameras.new('QA camera'))
scene.collection.objects.link(cam);scene.camera=cam
samples=[];groups={};max_reach={'hero':0,'passer':0}
for frame in range(903,1020):
    scene.frame_set(frame+1);main.pose_scene(frame,hero,passer,cam,pose_hero,pose_passer)
    row={'frame':frame,'actors':{}}
    for name,rig,cycle,stance in [('hero',hero,20,.51),('passer',passer,15,.21)]:
        actor={}
        for side in ['left','right']:
            pts=rig['joint_positions'][side]
            sole=rig['root'].matrix_world@Vector(pts['sole'])
            span=(Vector(pts['ankle'])-Vector(pts['hip'])).length
            max_reach[name]=max(max_reach[name],span)
            phase=cycle/2 if side=='left' else 0
            contact=900+phase+math.floor((frame-900-phase)/cycle)*cycle
            u=(frame-contact)/cycle
            if u<=stance:
                groups.setdefault((name,side,contact),[]).append(tuple(sole))
            actor[side]={'sole_world':tuple(sole),'leg_reach_local_m':span,'stance':u<=stance}
        row['actors'][name]=actor
    if frame in (903,975,1019):
        head=hero['head_control'].matrix_world.translation
        screen=world_to_camera_view(scene,cam,head)
        row['hero_head_px']=[round(screen.x*1920,2),round((1-screen.y)*1080,2)]
    samples.append(row)
drift=[]
for key,values in groups.items():
    if len(values)>1:
        base=Vector(values[0]);drift.append({'actor':key[0],'side':key[1],'contact_frame':key[2],
            'max_world_drift_m':max((Vector(v)-base).length for v in values)})
result={'range':[903,1020],'samples':samples,'max_leg_reach_local_m':max_reach,
        'stance_groups':drift,'max_stance_drift_m':max(x['max_world_drift_m'] for x in drift),
        'visual_pass':False,'note':'Geometry/contact measurements only; source visual timing must be reviewed separately.'}
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in ('samples','stance_groups')}))
