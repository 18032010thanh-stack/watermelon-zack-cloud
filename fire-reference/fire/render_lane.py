"""Blender 5.0.1 render entrypoint; production frames are rendered on GitHub."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from motion_fire import pose_at
from rig_fire import StickFigure
from scene_fire import build_environment,update_environment

def setup_scene(lane,width=1080,height=378,samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='FIRE_'+lane
    try:scene.render.engine='BLENDER_EEVEE'
    except TypeError:scene.render.engine='BLENDER_EEVEE_NEXT'
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.render.fps=60
    scene.render.film_transparent=False
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.compression=15
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    scene.render.dither_intensity=0
    if hasattr(scene,'eevee'):
        if hasattr(scene.eevee,'taa_render_samples'):scene.eevee.taa_render_samples=samples
        if hasattr(scene.eevee,'use_shadows'):scene.eevee.use_shadows=False
        if hasattr(scene.eevee,'use_raytracing'):scene.eevee.use_raytracing=False
    actual_samples=int(scene.eevee.taa_render_samples)
    if actual_samples!=samples:
        raise RuntimeError(f'Requested {samples} EEVEE samples, runtime reports {actual_samples}')
    world=bpy.data.worlds.new('FireWorld')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.001,.001,.003,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.0
    scene.world=world
    env=build_environment(lane)
    data=bpy.data.cameras.new('Camera')
    cam=bpy.data.objects.new('Camera',data);scene.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.clip_start=.01;cam.data.clip_end=1000
    # Local camera -Z points toward +Y, local +Y points up toward +Z.
    cam.rotation_euler=(math.pi/2,0,0)
    scene.camera=cam
    return scene,env,cam,{}

def set_pose(scene,env,cam,figures,pose,frame):
    scene.frame_set(frame+1)
    camera=pose['camera']
    cam.location=(camera['x'],-30,camera['z'])
    # Blender ortho_scale uses the horizontal extent at landscape aspect.
    cam.data.ortho_scale=camera['width']
    update_environment(env,pose,frame/60)
    seen=set()
    for actor in pose['actors']:
        name=actor['id'];seen.add(name)
        if name not in figures:
            figures[name]=StickFigure(name,actor['color'],depth=actor.get('depth',-.15))
        figures[name].update(actor)
    for name,figure in figures.items():
        if name not in seen:
            if hasattr(figure,'hide'):figure.hide()
            elif hasattr(figure,'set_visible'):figure.set_visible(False)
            elif hasattr(figure,'root'):
                for ob in [figure.root]+list(figure.root.children_recursive):ob.hide_render=True
    bpy.context.view_layer.update()

def main():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument('--lane',required=True)
    p.add_argument('--frames',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--bake',type=Path)
    p.add_argument('--save-scene',action='store_true')
    a=p.parse_args(argv)
    frames=[int(x) for x in a.frames.split(',')]
    assert all(0<=i<2910 for i in frames)
    a.output.mkdir(parents=True,exist_ok=True)
    scene,env,cam,figures=setup_scene(a.lane,samples=a.samples)
    baked=None
    if a.bake:
        manifest=json.loads((a.bake/'manifest.json').read_text())
        raw=(a.bake/(a.lane+'.json')).read_bytes()
        assert manifest['fps']==60 and manifest['start']==0 and manifest['end_exclusive']==2910
        assert manifest['commit']==os.environ.get('GITHUB_SHA')
        assert str(manifest['run_id'])==str(os.environ.get('GITHUB_RUN_ID'))
        assert hashlib.sha256(raw).hexdigest()==manifest['lanes'][a.lane]['sha256']
        baked=json.loads(raw)
        assert len(baked)==2910
    for frame in frames:
        started=time.monotonic()
        pose=baked[frame] if baked is not None else pose_at(a.lane,frame/60)
        set_pose(scene,env,cam,figures,pose,frame)
        dest=a.output/f'frame_{frame:06d}.png'
        scene.render.filepath=str(dest)
        bpy.ops.render.render(write_still=True)
        receipt={'task':'fire-reference-20261211','source_frame':frame,'blender_frame':frame+1,
          'time_s':frame/60,'lane':a.lane,'width':1080,'height':378,'fps':60,
          'renderer':scene.render.engine,'blender_version':bpy.app.version_string,
          'samples':int(scene.eevee.taa_render_samples),'requested_samples':a.samples,
          'actual_samples':int(scene.eevee.taa_render_samples),
          'elapsed_s':round(time.monotonic()-started,4),
          'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),
          'commit':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID'),
          'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),'pose':pose}
        (a.output/f'frame_{frame:06d}.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print('FIRE_RENDERED '+json.dumps({k:v for k,v in receipt.items() if k!='pose'}),flush=True)
    if a.save_scene:
        bpy.ops.wm.save_as_mainfile(filepath=str(a.output/(a.lane+'.blend')))

if __name__=='__main__':main()
