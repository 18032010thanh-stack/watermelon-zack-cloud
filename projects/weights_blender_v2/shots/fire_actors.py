"""Authored acting for the three non-environment cuts in source C03.

This module owns actor blocking/cameras only. It does not substitute actors with
fire footage. All motion is evaluated from an absolute source frame.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector
from assets.rivals import (build_giant,build_thrower,build_tall,build_sprinter,
    pose_giant,pose_thrower,pose_tall,pose_sprinter)
from assets.characters import bake_pose,finalize_bake
from assets.environment_helpers import Batch,Lines,material,rgb,look_at

RANGES=((7980,8021),(8021,8076),(8133,8155))
POSE={'giant':pose_giant,'thrower':pose_thrower,'tall':pose_tall,'sprinter':pose_sprinter}

def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def vlerp(a,b,t):return tuple(lerp(x,y,t) for x,y in zip(a,b))


def _night_grade(rigs):
    copies={}
    for rig in rigs.values():
        for obj in rig['objects']:
            for slot in obj.material_slots:
                old=slot.material
                if not old or 'ink' in old.name.lower():continue
                if old.name not in copies:
                    m=old.copy();m.name='C03.Night.'+old.name
                    for n in m.node_tree.nodes:
                        if n.type=='VALTORGB':
                            for e in n.color_ramp.elements:
                                r,g,b,a=e.color;e.color=(r*.94+.011,g*.77+.005,b*.68+.006,a)
                        elif n.type=='EMISSION' and not n.inputs['Color'].is_linked:
                            r,g,b,a=n.inputs[0].default_value;n.inputs[0].default_value=(r*.94+.011,g*.77+.005,b*.68+.006,a)
                    copies[old.name]=m
                slot.material=copies[old.name]


def _match(hand,coll):
    root=bpy.data.objects.new('C03.Match.Attachment',None);coll.objects.link(root);root.parent=hand['root']
    b=Batch('C03.Match.Wood',coll,root)
    wood=material('C03.MatchWood','#d3b582');char=material('C03.MatchHead','#3c2926')
    b.cylinder((-.015,-.025,-.10),(-.015,-.025,-.24),.0045,wood,10)
    b.ellipsoid((-.015,-.025,-.244),(.008,.008,.011),[char],12,8);stick=b.finish()
    flame_mat=bpy.data.materials.new('C03.Match.FlameNormalPaint');flame_mat.use_nodes=True
    n=flame_mat.node_tree.nodes;n.clear();l=flame_mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');geo=n.new('ShaderNodeNewGeometry')
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';l.new(geo.outputs['Normal'],dot.inputs[0]);l.new(geo.outputs['Incoming'],dot.inputs[1])
    ab=n.new('ShaderNodeMath');ab.operation='ABSOLUTE';l.new(dot.outputs[1],ab.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
    ramp.color_ramp.elements[0].position=0;ramp.color_ramp.elements[0].color=(*rgb('#ed621d'),1)
    ramp.color_ramp.elements[1].position=.65;ramp.color_ramp.elements[1].color=(*rgb('#fff6b9'),1)
    mid=ramp.color_ramp.elements.new(.28);mid.color=(*rgb('#ffbc54'),1)
    l.new(ab.outputs[0],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs[0]);l.new(em.outputs[0],out.inputs[0])
    b=Batch('C03.Match.Flame',coll,root)
    for i in range(12):
        t0=i/12;t1=(i+1)/12
        r0=.020*math.sin(math.pi*t0)**.55*(1-.45*t0);r1=.020*math.sin(math.pi*t1)**.55*(1-.45*t1)
        for j in range(16):
            a=j*math.tau/16;c=(j+1)*math.tau/16
            b.poly([(-.015+r*math.cos(ang)+.018*t*t,-.025+r*math.sin(ang),-.243-.095*t) for t,r,ang in ((t0,r0,a),(t0,r0,c),(t1,r1,c),(t1,r1,a))],flame_mat)
    flame=b.finish()
    for p in flame.data.polygons:p.use_smooth=True
    smoke=Lines('C03.Match.Smoke',coll,root)
    smoke.add([(-.015+.011*k,-.025,-.248-.007*k+.005*math.sin(k)) for k in range(9)],material('C03.MatchSmoke','#9a9cae'),.0018)
    smoke_objects=smoke.finish()
    return {'root':root,'stick':stick,'flame':flame,'smoke':smoke_objects,'objects':[root,stick,flame,*smoke_objects]}


def build(ctx):
    environment_objects=[*ctx['environment']['collection'].objects,*ctx['collection'].objects]
    environment_baseline={obj.name:{'hide':obj.hide_render,'location':tuple(obj.location),'scale':tuple(obj.scale)} for obj in environment_objects}
    rigs={'giant':build_giant('C03.Giant'),'thrower':build_thrower('C03.Thrower'),
          'tall':build_tall('C03.Tall'),'sprinter':build_sprinter('C03.Sprinter')}
    for name,rig in rigs.items():POSE[name](rig,{'night_costume':True})
    _night_grade(rigs)
    for rig in rigs.values():rig['night_visibility']={o.name:o.hide_render for o in rig['objects']}
    match=_match(rigs['thrower']['hands']['right'],ctx['collection'])
    b=Batch('C03.Matchbox',ctx['collection'],rigs['thrower']['hands']['left']['root'])
    card=material('C03.MatchboxCard','#d0af80');side=material('C03.MatchboxStriker','#714934')
    b.box((.015,-.045,-.13),(.098,.039,.068),card,side)
    b.box((.015,-.067,-.13),(.075,.003,.044),material('C03.MatchboxPaper','#ddc7a3'))
    match['objects'].append(b.finish())
    state={'rigs':rigs,'match':match,'baked_frames':set(),'finalized':False,
           'environment_objects':environment_objects,'environment_baseline':environment_baseline}
    hide(state)
    return state


def hide(state):
    for rig in state['rigs'].values():
        for obj in rig['objects']:obj.hide_render=True
    for obj in state['match']['objects']:obj.hide_render=True


def _pose(state,name,pose,visible=True):
    rig=state['rigs'][name]
    for obj in rig['objects']:obj.hide_render=rig['night_visibility'][obj.name]
    POSE[name](rig,dict(night_costume=True,**pose))
    if not visible:
        for obj in rig['objects']:obj.hide_render=True


def restore_environment(state):
    for obj in state['environment_objects']:
        base=state['environment_baseline'][obj.name]
        obj.hide_render=base['hide'];obj.location=base['location'];obj.scale=base['scale']


def prepare_environment(ctx,state,f):
    """Per-cut placement of the authored set; actors never receive image plates."""
    if not any(a<=f<b for a,b in RANGES):return
    for obj in ctx['occluder']:obj.hide_render=True
    for item in ctx['smoke']:item['object'].hide_render=True
    for node in ctx['glow_nodes']:node.inputs[1].default_value=.92
    for node in ctx['roof_glow_nodes']:node.inputs[1].default_value=.45
    if f<8076:
        for obj in state['environment_objects']:
            if obj.name.startswith(('FIRE.BareTree','FIRE.BarkAndTwigs')):obj.location=(1.2,2.0,0) if f<8021 else (.75,1.65,0)
        from .fire import _flame_coords
        for item in ctx['flames']:
            item['object'].hide_render=item['kind']!='pile'
            if item['kind']!='pile':continue
            adjusted=dict(item);x,y,z=item['origin']
            adjusted['origin']=(x,y,z*(.55 if f<8021 else .45));adjusted['height']=item['height']*(.60 if f<8021 else .50)
            item['object'].data.vertices.foreach_set('co',_flame_coords(adjusted,(f-7980)/30,.9));item['object'].data.update()
    else:
        for obj in state['environment_objects']:
            if obj.type not in ('CAMERA','LIGHT') and not obj.name.startswith('ENV.SkyDome'):obj.hide_render=True
        for i,item in enumerate(ctx['smoke']):
            obj=item['object'];obj.hide_render=False;obj.location=(.8+i*1.4,-3,4.6+.3*math.sin(i));obj.scale=(1.6,1.3,1.1)
        for i,item in enumerate(ctx['sparks']):
            obj=item['object'];obj.hide_render=False
            obj.location=((i*.737+(f-8133)*.025)%12,-2-(i%3)*.2,2+(i*.331)%3)
            obj.scale=(1.7,1,1)


def evaluate(ctx,state,f):
    """Set the appropriate actor cut and camera, after fire/environment update."""
    f=float(f);cam=ctx['camera'];cam.data.dof.use_dof=False
    if not any(a<=f<b for a,b in RANGES):hide(state);return
    prepare_environment(ctx,state,f)
    # Restore night variants without revealing dormant day clothes or alternate eyes.
    if f<8021:
        pan=smooth((f-7987)/14);gesture=smooth((f-7986)/11)
        cam.location=(8,-.7,1.15);cam.data.lens=35
        look_at(cam,(lerp(4.8,6.9,pan),7,lerp(1.45,2.30,pan)))
        turn=smooth((f-7985)/13)
        _pose(state,'thrower',{'root':(4.8,5.8,0),'yaw':lerp(-.30,.65,turn),
              'right_hand':(-.38,-.33,2.04+.02*math.sin((f-7980)*.15)),
              'left_hand':(.02,-.34,1.82),'right_elbow_pole':(-.65,-.15,1.64),
              'left_elbow_pole':(.65,-.12,1.76),'right_hand_mode':'fist','left_hand_mode':'fist',
              'head_yaw':lerp(-.65,.03,turn),'mouth':'closed','right_wrist_roll':-.25})
        _pose(state,'giant',{'root':(7.5,4.5,0),'scale':.96,'yaw':-.18,'head_pitch':-.12*gesture,
              'left_hand':vlerp((.58,-.06,1.25),(1.12,-.15,2.30),gesture),
              'right_hand':vlerp((-.58,-.06,1.25),(-1.12,-.12,2.27),gesture),
              'left_elbow_pole':(.77,-.15,1.74),'right_elbow_pole':(-.77,-.15,1.74),
              'hand_mode':'open' if gesture>.35 else 'relaxed','left_wrist_roll':1.1*gesture,'right_wrist_roll':-1.1*gesture,
              'mouth':'talk' if gesture>.35 else 'closed','mouth_open':.35+.2*math.sin((f-7980)*.4)})
        _pose(state,'tall',{'root':(10.2,7,0),'yaw':-.10,'head_pitch':.07})
        _pose(state,'sprinter',{'root':(12.1,7.3,0),'yaw':-.14})
    elif f<8076:
        cam.location=(7.8,2.8,1.96);cam.data.lens=64;look_at(cam,(5.0,6.2,1.96))
        focus=smooth((f-8040)/12)
        cam.data.dof.use_dof=True;cam.data.dof.focus_distance=lerp(4.15,7.0,focus);cam.data.dof.aperture_fstop=lerp(1.5,.65,focus)
        _pose(state,'thrower',{'root':(4.8,5.8,0),'yaw':.65,'right_hand':(-.40,-.32,2.18),
              'left_hand':(.02,-.41,1.88),'right_elbow_pole':(-.74,-.15,1.67),
              'left_elbow_pole':(.64,-.1,1.77),'right_hand_mode':'fist','left_hand_mode':'fist',
              'right_wrist_roll':-.25,'head_yaw':.03,'head_pitch':-.03,
              'mouth':'O' if f>=8032 else 'closed','mouth_open':1.0 if f>=8032 else .1})
        for name in ('giant','tall','sprinter'):_pose(state,name,{'root':(12,5,0)},False)
    else:
        cam.location=(6,8,.9);cam.data.lens=50;look_at(cam,(6,0,1.90))
        u=smooth((f-8133)/9)
        _pose(state,'giant',{'root':(6.34,0,0),'yaw':math.pi,'head_pitch':lerp(-.16,-.28,u),
              'mouth':'O','mouth_open':2.0,'mouth_width':.55,'hand_mode':'open'})
        _pose(state,'thrower',{'root':(7.92,.10,0),'yaw':math.pi,'scale':.79,'head_pitch':lerp(-.14,-.26,u),
              'right_hand':(-.40,-.32,2.18),'left_hand':(.02,-.41,1.88),
              'right_elbow_pole':(-.74,-.15,1.67),'left_elbow_pole':(.64,-.10,1.77),
              'right_hand_mode':'fist','left_hand_mode':'fist','right_wrist_roll':-.25,'mouth':'O','mouth_open':1.1})
        _pose(state,'tall',{'root':(5.10,-.35,0),'yaw':math.pi,'scale':.92,'head_pitch':lerp(-.18,-.30,u),'mouth':'O','mouth_open':2.0,'mouth_width':.55})
        _pose(state,'sprinter',{'root':(4.01,.05,0),'yaw':math.pi,'scale':.77,'head_pitch':-.12,'head_yaw':.17,
              'mouth':'talk','mouth_open':.5,'hand_mode':'open'})
        for name,width in (('thrower',1.20),('tall',1.30),('sprinter',1.20)):state['rigs'][name]['root'].scale.x*=width
    for obj in state['match']['objects']:obj.hide_render=False
    state['match']['flame'].hide_render=f>=8032
    state['match']['flame'].scale=(1+.12*math.sin(f*.43),1,1+.17*math.sin(f*.31))
    for obj in state['match']['smoke']:obj.hide_render=not (8032<=f<8052)
    bpy.context.view_layer.update()


def bake(state,frame):
    for rig in state['rigs'].values():bake_pose(rig,frame)
    for obj in state['match']['objects']:
        for field in ('location','rotation_euler','scale','hide_render'):obj.keyframe_insert(field,frame=frame)
    state['baked_frames'].add(int(frame)-1)


def finalize(state):
    if state['baked_frames'] and not state['finalized']:
        for rig in state['rigs'].values():finalize_bake(rig)
        state['finalized']=True
    return {'actor_source_ranges':[list(r) for r in RANGES],'source_baked_frames':sorted(state['baked_frames']),
            'match_extinguishes_at_source_frame':8032,'focus_transfer_source_range':[8040,8052],
            'visual_approved':False}
