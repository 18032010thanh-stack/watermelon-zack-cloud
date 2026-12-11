"""Source-indexed, editable Blender production scene. No image generation/assets."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument('--shot', choices=['walk','cuff','fire','train','opening','courtyard','train_results','train_school','train_flashback','train_award_close','train_awards_crowd','train_awards','rivals_intro','training_failures','courtyard_training'], default='walk')
    f = p.add_mutually_exclusive_group(required=True)
    f.add_argument('--frames')
    f.add_argument('--frame-list')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--receipt', type=Path)
    p.add_argument('--save-blend', type=Path)
    p.add_argument('--resolution', default='1920x1080')
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--engine', choices=['CYCLES'], default='CYCLES')
    p.add_argument('--bake', action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])


def mix(a,b,t):
    return a+(b-a)*t


def sample(points, frame):
    if frame <= points[0][0]:
        return points[0][1:]
    for a,b in zip(points, points[1:]):
        if frame <= b[0]:
            u=(frame-a[0])/(b[0]-a[0])
            return tuple(mix(x,y,u) for x,y in zip(a[1:],b[1:]))
    return points[-1][1:]


def hero_root(frame):
    return sample([(883,-.74,6.12,0),(903,-.70,4.80,0),
                   (960,-.54,1.05,0),(975,-.50,0.,0),
                   (1019,-.46,-2.96,0),(1039,-.44,-4.3,0)],frame)


def passer_root(frame):
    return sample([(903,-.72,17.,0),(930,-.90,12.,0),(940,-1.30,10.0,0),
                   (960,-1.70,6.45,0),(975,-2.16,3.20,0),(990,-2.10,-1.32,0),
                   (1004,-2.10,-4.30,0),(1024,-2.10,-8.,0)],frame)


def foot_target(frame, side, root_fn, cycle=20, stance=.51, stride=.33, lift=.05, scale=1.0):
    phase=cycle/2 if side=='left' else 0
    start=900+phase+math.floor((frame-900-phase)/cycle)*cycle
    u=(frame-start)/cycle
    root_now=Vector(root_fn(frame))
    contact=Vector(root_fn(start))+Vector((.135 if side=='left' else -.135,-stride,0))
    if u > stance:
        t=(u-stance)/(1-stance)
        at_lift=contact-Vector(root_fn(start+stance*cycle))
        at_land=Vector((.135 if side=='left' else -.135,-stride,0))
        ease=t*t*(3-2*t)
        contact=root_now+at_lift.lerp(at_land,ease)
        contact.z=root_now.z+lift*math.sin(math.pi*t)**1.3
    local=(contact-root_now)/scale
    return tuple(local)


def set_camera(camera,frame):
    y,pitch=sample([(903,-10.30,-.025),(975,-9.20,-.0141),(1019,-8.55,-.0025)],frame)
    camera.location=(0,y,.50)
    target=Vector((0,y+10,.50+10*math.tan(pitch)))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='PERSP'
    camera.data.lens=35
    camera.data.sensor_width=36
    camera.data.sensor_fit='HORIZONTAL'
    camera.data.clip_start=.03
    camera.data.clip_end=1000


def rig_objects(rig):
    root=rig['root']
    return [root,*root.children_recursive]


def pose_scene(frame,hero,passer,camera,pose_hero,pose_passer):
    for rig in (hero,passer):
        for obj in rig_objects(rig):
            obj.hide_render=rig['base_visibility'][obj.name]
    phase=(frame-900)*math.tau/20
    left_lift=max(0.,-math.cos(phase))
    right_lift=max(0.,math.cos(phase))
    pose_hero(hero,dict(root=hero_root(frame),hip_bob=.025-.008*math.cos(phase*2),
        left_foot=foot_target(frame,'left',hero_root),
        right_foot=foot_target(frame,'right',hero_root),
        left_hand=(.30,-.04-.16*left_lift,.79+.24*left_lift),
        right_hand=(-.30,-.04-.16*right_lift,.79+.24*right_lift),
        left_elbow_pole=(.30,-.45+.55*left_lift,.98-.06*left_lift),
        right_elbow_pole=(-.30,-.45+.55*right_lift,.98-.06*right_lift),
        head_tilt=.014*math.sin(phase/2),mouth='O' if 968<=frame<985 else 'tense',blink=0.0))
    phase2=(frame-930)*math.tau/15
    pose_passer(passer,dict(root=passer_root(frame),scale=1.2,hip_bob=.012*math.sin(phase2*2),
        left_foot=foot_target(frame,'left',passer_root,cycle=15,stance=.21,stride=.48,lift=.19,scale=1.2),
        right_foot=foot_target(frame,'right',passer_root,cycle=15,stance=.21,stride=.48,lift=.19,scale=1.2),
        left_hand=(.02,-.15,1.20+.01*math.sin(phase2)),
        right_hand=(-.07,-.18,1.37+.005*math.sin(phase2)),mouth='closed',blink=0.0))
    if frame<932 or frame>1006:
        for obj in rig_objects(passer):
            obj.hide_render=True
    set_camera(camera,frame)
    bpy.context.view_layer.update()


def configure(args):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=args.samples
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.03
    scene.cycles.use_denoising=True
    try:
        scene.cycles.denoiser='OPENIMAGEDENOISE'
    except TypeError:
        if bpy.app.version_string=='5.0.1':
            raise RuntimeError('The pinned production runtime must expose OpenImageDenoise')
        scene.cycles.use_denoising=False
        print('LOCAL_PREFLIGHT: this Blender build has no OpenImageDenoise; receipt records denoising=false',flush=True)
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=1
    scene.cycles.glossy_bounces=2
    scene.cycles.transparent_max_bounces=12
    scene.cycles.seed=1000
    scene.render.threads_mode='FIXED'
    scene.render.threads=4
    scene.render.fps=30
    scene.render.fps_base=1.0
    scene.render.resolution_x,scene.render.resolution_y=map(int,args.resolution.split('x'))
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.compression=15
    scene.render.film_transparent=False
    scene.render.use_file_extension=True
    scene.render.use_persistent_data=True
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    world=bpy.data.worlds.new('Overcast world')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.41,.46,.54,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
    scene.world=world
    return scene


def main():
    initial_code={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(ROOT.rglob('*.py')) if 'vendor' not in p.parts and 'existing_source' not in p.parts}
    args=arguments()
    if args.frames:
        first,end=map(int,args.frames.split(':'))
        frames=list(range(first,end))
    else:
        frames=list(map(int,args.frame_list.split(',')))
    if not frames or len(set(frames))!=len(frames):
        raise ValueError('Frame selection must be nonempty and unique')
    args.output.mkdir(parents=True,exist_ok=True)
    scene=configure(args)
    if args.shot=='walk':
        if min(frames)<903 or max(frames)>1019:
            raise ValueError('walk implements source [903,1020)')
        from assets.characters import build_hero,pose_hero,build_passer,pose_passer,bake_pose,finalize_bake
        from assets.environments import build_academy_track
        from shots import walk_fx
        env=build_academy_track()
        hero=build_hero('Hero');passer=build_passer('Cup runner')
        for rig in (hero,passer):
            rig['base_visibility']={o.name:o.hide_render for o in rig_objects(rig)}
        camera=bpy.data.objects.new('Matched walk camera',bpy.data.cameras.new('Matched walk camera'))
        scene.collection.objects.link(camera)
        water=walk_fx.build(hero_root)
        def evaluate(frame):
            pose_scene(frame,hero,passer,camera,pose_hero,pose_passer)
            walk_fx.evaluate(water,frame)
        def bake(frame):
            bake_pose(hero,frame);bake_pose(passer,frame);walk_fx.bake(water,frame)
            for field in ['location','rotation_euler','scale','hide_render']:
                camera.keyframe_insert(data_path=field,frame=frame)
        def finalize():
            finalize_bake(hero);finalize_bake(passer)
        bake_frames=list(range(903,1020))
    else:
        import importlib
        module=importlib.import_module('shots.'+args.shot)
        ctx=module.build_scene()
        camera=ctx['camera']
        evaluate=lambda frame:module.evaluate(ctx,frame)
        bake=lambda frame:module.bake(ctx,frame)
        finalize=lambda:module.finalize(ctx)
        bake_frames=module.bake_frame_selection(frames) if hasattr(module,'bake_frame_selection') else frames
    scene.camera=camera
    scene.frame_start=min(bake_frames)+1
    scene.frame_end=max(bake_frames)+1
    if args.bake or args.save_blend:
        for frame in bake_frames:
            scene.frame_set(frame+1)
            evaluate(frame)
            bake(frame+1)
    external=[im.filepath for im in bpy.data.images if im.filepath]
    if external:
        raise RuntimeError('This authored-geometry gate must not load external images: '+repr(external))
    output=[]
    start=time.monotonic()
    for frame in frames:
        scene.frame_set(frame+1)
        evaluate(frame)
        path=args.output/f'F{frame:06d}.png'
        scene.render.filepath=str(path)
        before=time.monotonic()
        bpy.ops.render.render(write_still=True)
        output.append({'frame':frame,'file':path.name,'seconds':round(time.monotonic()-before,3),
                       'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        print('FRAME_RECEIPT '+json.dumps(output[-1]),flush=True)
    if args.save_blend:
        finalize()
        scene.frame_set(frames[-1]+1)
        args.save_blend.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend),compress=True)
    code={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
          for p in sorted(ROOT.rglob('*.py')) if 'vendor' not in p.parts and 'existing_source' not in p.parts}
    receipt={'blender_version':bpy.app.version_string,'engine':scene.render.engine,'device':scene.cycles.device,
             'samples':scene.cycles.samples,'denoising':scene.cycles.use_denoising,
             'fps':30,'resolution':[scene.render.resolution_x,scene.render.resolution_y],
             'rendered_frames':frames,'outputs':output,'external_image_files':external,'ai_images_used':False,
             'asset_origin':'Authored Blender mesh/curve geometry and procedural materials',
             'code_sha256':initial_code,'code_sha256_at_completion':code,
             'source_inventory_stable':initial_code==code,
             'code_modified_during_run':sorted(k for k in set(initial_code)|set(code) if initial_code.get(k)!=code.get(k)),
             'scene_objects':len(scene.objects),'render_seconds':round(time.monotonic()-start,3),
             'source_sha256':'5aeb18fa0e67f064bcbac5d7203fad4098ffc1d41a2ff15351cb1aa77a33eb04',
             'visual_approved':False,'full_film_complete':False}
    dest=args.receipt or args.output/'render_receipt.json'
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(receipt,indent=2)+'\n')
    print('RENDER_COMPLETE '+str(dest),flush=True)


if __name__=='__main__':
    main()
