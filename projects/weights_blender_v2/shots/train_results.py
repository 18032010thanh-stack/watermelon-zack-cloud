"""Announcement, crowd, ranking and historic-record inserts.

Source18473..18724. The scoreboard-to-plaque move is one continuous pan,
and18696..18701 is an optical transition, not six invented hard cuts.
Reconstruction of that transition remains subject to visual QA.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.characters import bake_pose,finalize_bake
from assets.bake_helpers import keyframe_samples,capture_pose
from shots import train,train_montage,train_props as P,train_results_props,train_wrist_insert

SUPPORTED_RANGES=((18473,18725),)

def _early_props(coll,hero,montage):
    props=train_results_props.build(coll)
    props['wrist']=train_wrist_insert.build(None)
    props['wrist_background']=train_wrist_insert.background(None)
    props['roots'] += [props['wrist']['root'],props['wrist_background']]
    props['plaque_hidden']=[o for o in props['plaque'].children_recursive if o.hide_render]
    props['rig']={'objects':[obj for root in props['roots'] for obj in [root,*root.children_recursive]],'deform_meshes':[],'pose_cache':{}}
    props['camera_cache']={}
    props['wrist_color_cache']={}
    return props

def build_scene():
    ctx=train.build_scene(early_props=_early_props)
    ctx['results']=ctx['extra_props'];ctx['supported_ranges']=SUPPORTED_RANGES
    ctx['results']['wrist']['root'].parent=ctx['camera']
    ctx['results']['wrist_background'].parent=ctx['camera']
    m=ctx['montage'];p=ctx['results']
    roots=[ctx['train'],ctx['school'],ctx['field'],ctx['railway'],ctx['crowd'],ctx['reaction_set'],*ctx['chain'],*m['roots'],*p['roots']]
    roots += [obj for obj in ctx['root'].children if obj.name.startswith(('Training stadium ground','Sleepers ballast'))]
    actors=[ctx['hero'],ctx['giant'],m['official'],*m['spectators'],*m['people'].values()]
    p['reset_objects']=list({obj.name:obj for obj in [o for root in roots for o in (root,*root.children_recursive)]+[o for rig in actors for o in rig['objects']]}.values())
    animated=[ctx['camera'],ctx['crowd'],*ctx['crowd'].children_recursive]
    animated += [o for root in [*m['roots'],*p['roots']] for o in (root,*root.children_recursive)]
    p['native_props']={'objects':list({o.name:o for o in animated}.values()),'deform_meshes':[],'pose_cache':{}}
    evaluate(ctx,18473);return ctx

def _restore(ctx,f):
    # The hero, train and rivals never appear in these inserts. Re-posing
    # them and rebuilding their chain for every announcement frame wasted
    # time and dirtied dependency evaluation. Reset actual visible shot
    # components directly, without running an unrelated train animation.
    m=ctx['montage'];p=ctx['results']
    # Restoring the normal wrist palette also restores its gold-strip
    # visibility. Do that before the exhaustive visibility reset so it
    # cannot leak into earlier scoreboard shots.
    train_wrist_insert.set_bronze(p['wrist'],False)
    for obj in p['reset_objects']:
        if not obj.hide_render:obj.hide_render=True
        if not obj.hide_viewport:obj.hide_viewport=True
    ctx['root'].hide_render=False;ctx['root'].hide_viewport=False
    ctx['crowd'].location=(0,0,0);ctx['crowd'].rotation_euler=(0,0,0);ctx['crowd'].scale=(1,1,1)
    ctx['camera'].data.dof.use_dof=False;ctx['camera'].data.dof.focus_distance=10.;ctx['camera'].data.dof.aperture_fstop=2.8
    m['board']['root'].location=(-14,28,4.6);m['board']['root'].rotation_euler=(0,0,0);m['board']['root'].scale=(1,1,1)
    m['ranking'].location=(0,2,3.2);m['ranking'].scale=(1,1,1)
    m['ranking'].rotation_euler=(0,0,0);m['confetti'][0].location=(0,0,0)
    m['backdrop'].location=(0,0,0);m['backdrop'].rotation_euler=(0,0,0)
    p['plaque'].location=(0,5,8);p['plaque'].scale=(1,1,1)
    p['bird']['root'].location=(.80,4.6,6.48);p['bird']['root'].rotation_euler=(0,0,0)
    p['speaker'].location=(-17.3,17,2.25)
    bpy.context.scene.render.motion_blur_shutter=0.

def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not 18473<=f<18725:raise ValueError('Outside train result insert range')
    _restore(ctx,f);p=ctx['results'];m=ctx['montage'];cam=ctx['camera']
    if f<18561:
        H.set_visible(m['landscape'],True);train_montage.show_board(m,12)
        H.set_visible(p['speaker'],True)
        H.set_visible(m['confetti'][0],True);m['confetti'][0].location=(-15,17,1.2);P.pose_confetti(m['confetti'],f)
        train_montage.aim(cam,(-16,8,3.3),(-14,28,4.5),40)
        u=train.ease((f-18500)/37)
        cam.data.dof.use_dof=True;cam.data.dof.focus_distance=9+11*u;cam.data.dof.aperture_fstop=1.8
    elif f<18607:
        H.set_visible(ctx['crowd'],True)
        train_montage.crowd_reaction(ctx,f)
        for index,rig in enumerate(m['spectators']):
            hand=.08*math.sin((f-18561)*.22+index)
            P.pose_spectator(rig,dict(root=(-2.8,11.45+index*1.1,.04),scale=.98 if index<2 else .8,yaw=math.pi/2,
                left_hand=(.28,-.15,1.92+hand),right_hand=(-.25,-.15,1.94-hand)))
        P.pose_official(m['official'],dict(root=(-2.8,9.5,0),scale=1.0,yaw=math.pi/2))
        train_montage.aim(cam,(4.6,11.45,2.05),(-5.0,11.45,2.0),37)
    elif f<18702:
        H.set_visible(m['ranking'],True);H.set_visible(p['plaque'],True)
        for obj in p['plaque_hidden']:obj.hide_render=True
        u=train.ease((f-18616)/16)
        loc=Vector((-1,-3.5,3.65)).lerp(Vector((0,-3.5,8.0)),u)
        target=Vector((-1,2,3.65)).lerp(Vector((0,5,8.0)),u)
        lens=50-7*u
        if f>=18632:
            zoom=train.ease((f-18648)/43);loc=Vector((0,-3.5+3.1*zoom,8.0-.28*zoom));target=Vector((0,5,8.0-.28*zoom));lens=43+7*zoom
            if f<18666:
                bird=p['bird'];H.set_visible(bird['root'],True)
                t=f-18632;bird['root'].location.x=.1+.045*t;bird['head'].location.z=.32+.022*math.sin(t*.55)
                for i,foot in enumerate(bird['feet']):foot.rotation_euler.y=.22*math.sin(t*.55+i*math.pi)
        train_montage.aim(cam,loc,target,lens)
        # Source optical bridge: the bronze relief softens before the white
        # wrist insert. Blur timing is reconstructed and must be compared.
        if f>=18696:
            cam.data.dof.use_dof=True;cam.data.dof.focus_distance=max(2,5.4-(f-18696)*.85);cam.data.dof.aperture_fstop=.7
            if f>=18699:
                H.set_visible(p['wrist']['root'],True)
                train_wrist_insert.set_bronze(p['wrist'],True)
                unit=2*cam.data.sensor_width/(cam.data.lens*640)
                train_wrist_insert.place(p['wrist']['root'],cam,2,scale=(.36,.56,1.)[f-18699],
                    offset=((6,0,0)[f-18699]*unit,(14,13,0)[f-18699]*unit))
    else:
        train_montage.aim(cam,(.2,2,.80),(-.275,0,.80),70)
        H.set_visible(p['wrist']['root'],True);H.set_visible(p['wrist_background'],True)
        train_wrist_insert.place(p['wrist']['root'],cam,2)
        train_wrist_insert.place(p['wrist_background'],cam,8)
        cam.data.dof.use_dof=True;cam.data.dof.focus_distance=2.;cam.data.dof.aperture_fstop=1.0
    bpy.context.view_layer.update()
    return {'frame':f,'visual_approved':False,'source_transition18696_18702':'approximate optical bridge, visual QA pending'}

def bake(ctx,blender_frame):
    p=ctx['results'];m=ctx['montage']
    for rig in [m['official'],*m['spectators']]:capture_pose(rig,blender_frame,visibility_immediate=False)
    capture_pose(p['native_props'],blender_frame,visibility_immediate=False)
    d=ctx['camera'].data.dof
    p['camera_cache'][blender_frame]=(d.use_dof,d.focus_distance,d.aperture_fstop,ctx['camera'].data.lens)
    p['wrist_color_cache'][blender_frame]=[tuple(inp.default_value) for inp,base,bronze in p['wrist']['colors']]

def finalize(ctx):
    p=ctx['results'];m=ctx['montage'];d=ctx['camera'].data.dof
    for rig in [m['official'],*m['spectators']]:finalize_bake(rig)
    finalize_bake(p['native_props'])
    for i,name in enumerate(('use_dof','focus_distance','aperture_fstop')):
        keyframe_samples(d,name,[(f,state[i]) for f,state in p['camera_cache'].items()],interpolation='CONSTANT' if i==0 else 'LINEAR')
    keyframe_samples(ctx['camera'].data,'lens',[(f,state[3]) for f,state in p['camera_cache'].items()])
    for i,(inp,base,bronze) in enumerate(p['wrist']['colors']):
        keyframe_samples(inp,'default_value',[(f,state[i]) for f,state in p['wrist_color_cache'].items()],interpolation='CONSTANT')

