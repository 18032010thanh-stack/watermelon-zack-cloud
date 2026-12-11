"""C06 — source frames [4530,6984), the stone/weight demonstration.

49 camera shots and four short effect states, conformed from adjacent source
frames. All rendered content is editable Blender geometry; no source-image
plates. Technical coverage is deliberately separate from visual approval.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector,Matrix
from assets.characters import pose_hero,bake_pose,finalize_bake,_children,mats
from assets.rivals import pose_mentor,pose_dog,hand_pose
from assets.rig_helpers import set_visible,update_tube,empty,patch,material
from assets.environment_helpers import rgb
from assets.bake_helpers import capture_pose,finalize_pose,keyframe_samples
from shots import courtyard as base
from shots import courtyard_training_assets as assets

FPS=30
SUPPORTED_RANGES=((4530,6984),)
CUTS=(4530,4596,4706,4760,4800,4822,4916,4944,4973,5027,5045,5086,5114,5178,5223,5324,5369,5410,5471,5495,5509,5511,5512,5536,5562,5581,5713,5773,5799,5832,5979,6027,6114,6142,6154,6158,6169,6188,6224,6243,6269,6286,6324,6348,6432,6482,6515,6556,6638,6659,6751,6764,6941,6984)
LABELS=('continue_two','walk_to_rock','rock_approach_wide','angry_close','punch_windup_side','punch_wide','fist_contact','hero_shock','fist_and_ant','hero_withdraw','mentor_laugh','hero_tired_close','hero_tired_medium','well_pause','hero_decides','hero_winces','hero_close_push','hero_neck','cuff_unlatch','cuff_drop_wide','impact_negative','impact_positive','impact_recover','blossom_shake','crater_reaction','rock_flick_wide','launch_and_tilt','aura_hero','aura_wide','anatomy_outline','three_anatomy','halo_scan','mentor_jar','reverse_landing','landing_shadow','reverse_land_close','mentor_jar_hold','hero_startled','mentor_dog','dog_reverse','mentor_dog_return','mentor_dog_side','hero_turn_to_crater','retrieve_overhead','cuff_relock','return_rear_wide','hero_head_touch','mentor_profile','hero_answer_close','hero_shrug','mentor_close','second_flick','court_departure_wide')
FX_LABELS={'impact_negative','impact_positive','impact_recover','landing_shadow'}
CONFORM={'source_start_frame':4530,'source_end_exclusive':6984,'fps':FPS,
         'shots':[{'label':label,'start':a,'end_exclusive':b,'kind':'effect_state' if label in FX_LABELS else 'camera_shot'} for label,a,b in zip(LABELS,CUTS,CUTS[1:])],
         'camera_shot_count':49,'fx_state_count':4,'notes':'F6941 is a courtyard wide shot. Forest begins at F6984. F5509/5511 are two-frame/one-frame impact flashes; F6154 is falling-stone shadow, not a camera cut. The legacy label second_flick means a held seed and lowering hand: the source hero walks down the path and is not launched.'}

clamp=base.clamp
smooth=base.smooth
mix=base.mix
vecmix=base.vecmix
_visible=base._visible


def shot_index(f):return next(i for i in range(len(LABELS)) if CUTS[i]<=f<CUTS[i+1])


def _point(cam,x,y,depth):
    q=cam.rotation_euler.to_quaternion();forward=q@Vector((0,0,-1));right=q@Vector((1,0,0));up=q@Vector((0,1,0));focal=1920*cam.data.lens/36
    return cam.location+forward*depth+right*((x-960+cam.data.shift_x*1920)*depth/focal)+up*((540-y+cam.data.shift_y*1920)*depth/focal)


def _cam(ctx,location,target,lens=42,focus=None,fstop=7):
    cam=base._cam(ctx,location,target,lens,focus,fstop);cam.data.shift_x=0;cam.data.shift_y=0;return cam


def _head_cam(ctx,hp,diameter=650,anchor=(1240,450),direction=(.65,-1,.10),lens=65,offset=(0,0,0),focus=True):
    scale=hp.get('scale',1);center=Vector(hp['root'])+Vector((0,0,(1.638+hp.get('hip_bob',0))*scale))+Vector(offset)
    distance=(1920*lens/36)*(.606*scale)/diameter;d=Vector(direction).normalized()
    cam=_cam(ctx,center+d*distance,center,lens,distance if focus else None,5.0)
    cam.data.shift_x=(960-anchor[0])/1920;cam.data.shift_y=(anchor[1]-540)/1920
    return cam


def _mentor_cam(ctx,mp,diameter=300,anchor=(1030,430),direction=(.05,-1,.04),lens=62):
    center=Vector(mp['root'])+Vector((0,0,(1.21+mp.get('hip_bob',0))*mp.get('scale',1)))
    distance=1920*lens/36*(.334*mp.get('scale',1))/diameter
    cam=_cam(ctx,center+Vector(direction).normalized()*distance,center,lens,distance,5.5)
    cam.data.shift_x=(960-anchor[0])/1920;cam.data.shift_y=(anchor[1]-540)/1920;return cam


def _walk(root_a,root_b,t,phase,yaw,scale=1.):
    root=vecmix(root_a,root_b,smooth(t));pose={'root':root,'yaw':yaw,'scale':scale,'shirt_handprints':True,'mouth':'closed','hip_bob':-.015+.019*math.cos(phase*math.tau*2)}
    for side,sign,off in (('left',1,0),('right',-1,.5)):
        q=(phase+off)%1;pose[side+'_foot']=(sign*.13,.22*math.cos(q*math.tau),max(0,.115*math.sin(q*math.tau)))
        pose[side+'_hand']=(sign*.335,-.05-.075*math.cos(q*math.tau),.80+.025*math.sin(q*math.tau))
    return pose


def _tint_materials(objects,prefix):
    mapping={};nodes=[]
    for obj in objects:
        if obj.type not in ('MESH','CURVE','FONT'):continue
        for idx,mat in enumerate(obj.data.materials):
            if not mat or not mat.use_nodes:continue
            if mat not in mapping:
                clone=mat.copy();clone.name=prefix+'.'+mat.name;mapping[mat]=clone
                for emission in [n for n in clone.node_tree.nodes if n.type=='EMISSION']:
                    mul=clone.node_tree.nodes.new('ShaderNodeMixRGB');mul.name='C06_AbsoluteTimeTint';mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(1,1,1,1)
                    socket=emission.inputs['Color']
                    if socket.is_linked:
                        old=socket.links[0].from_socket;clone.node_tree.links.new(old,mul.inputs[1])
                    else:mul.inputs[1].default_value=socket.default_value
                    clone.node_tree.links.new(mul.outputs[0],socket);nodes.append(mul.inputs[2])
            obj.data.materials[idx]=mapping[mat]
    return nodes


def build_scene():
    ctx=base.build_scene();extra=assets.build_extras(ctx);ctx['training']=extra
    sparkroot=empty('C06.DelightSparkles',ctx['camera']);sparkroot.location=(0,0,-2)
    ink=material('C06.SparkOutline','#4d3940');pale=material('C06.SparkCream','#fff0ad')
    for i,(px,py,r) in enumerate(((975,493,28),(1274,481,17),(937,555,18))):
        coords=[]
        for j in range(8):
            a=j*math.pi/4;radius=r if j%2==0 else r*.27
            coords.append((px-960+radius*math.cos(a),540-py+radius*math.sin(a),0))
        patch('C06.SparkOutline'+str(i),coords,ink,sparkroot)
        patch('C06.SparkFill'+str(i),[(px-960+(x-(px-960))*.77,540-py+(y-(540-py))*.77,.015) for x,y,z in coords],pale,sparkroot)
    extra['sparkles']=sparkroot
    # All new controls are included in native transform and deformation baking.
    for key in ('hero','mentor','dog'):ctx[key]['objects']=_children(ctx[key]['root'])
    roots=[extra['root'],extra['insert']['root'],extra['insert']['other']['root'],extra['insert']['loose']['root'],extra['jar'],extra['flash']['root'],extra['fist']['root'],extra['reverse_porch']['root'],extra['seed_hand']['root'],extra['sparkles']]
    extra['tree_objects']=[o for o in _children(extra['root']) if o.name.startswith(('C06.CherryTrunk','C06.CherryBark','C06.BloomLayer'))]
    dynamic=ctx['dynamic_props']+[obj for root in roots for obj in _children(root)]
    ctx['dynamic_props']=list({o.name:o for o in dynamic}.values())
    extra['effects']['objects']=_children(extra['root'])
    # Scene materials are private copies; the frozen C05 module is untouched.
    ctx['training_environment_tints']=_tint_materials(list(ctx['environment']['collection'].objects)+_children(extra['root'])+_children(extra['jar'])+_children(extra['reverse_porch']['root']),'C06.Environment')
    ctx['training_actor_tints']=_tint_materials([o for key in ('hero','mentor','dog') for o in ctx[key]['objects']],'C06.Actor')
    # Locate the copied hero-light vector after the per-scene material clone.
    ctx['normal_lights']=[];ctx['screen_light_nodes']=set()
    for obj in ctx['hero']['objects']:
        if obj.type=='MESH':
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for n in mat.node_tree.nodes:
                        if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT':
                            if n not in ctx['normal_lights']:ctx['normal_lights'].append(n)
                            if mat.get('hero_screen_light',False):ctx['screen_light_nodes'].add(n.as_pointer())
    for obj in _children(extra['insert']['root'])+_children(extra['insert']['other']['root']):
        if obj.type=='MESH':
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type=='VECT_MATH' and node.operation=='DOT_PRODUCT' and node not in ctx['normal_lights']:ctx['normal_lights'].append(node)
    ctx['objects']=list(bpy.context.scene.objects)
    ctx['base_visibility']={o.name:bool(o.hide_render) for o in ctx['objects']}
    ctx['base_viewport']={o.name:bool(o.hide_viewport) for o in ctx['objects']}
    ctx['camera'].name='C06.SourceConformedCamera';ctx['camera'].data.clip_end=1000
    deform=list({o.name:o for rig in (ctx['hero'],ctx['mentor'],ctx['dog'],extra['effects']) for o in rig['deform_meshes']}.values())
    ctx['training_native']={'kind':'C06_complete_scene','objects':ctx['objects'],'deform_meshes':deform,'pose_cache':{}}
    ctx['training_channel_samples']=[]
    return ctx


def _cuff_insert(ctx,f,closing=False):
    extra=ctx['training'];entry=extra['insert'];cam=ctx['camera'];q=cam.rotation_euler.to_quaternion();right=q@Vector((1,0,0));up=q@Vector((0,1,0));forward=q@Vector((0,0,-1))
    z=(-right*.63+up*.777).normalized();y=forward;x=y.cross(z).normalized();rotation=Matrix((x,y,z)).transposed()
    entry['root'].rotation_euler=rotation.to_euler();entry['root'].location=_point(cam,1190,620,2.1);entry['root'].scale=(2.20,)*3
    hand_pose(entry['hand'],'relaxed');entry['hand']['root'].rotation_euler=(0,0,0);entry['hand']['root'].location=(0,0,0)
    t=smooth((f-(6463 if closing else 5481))/14);entry['cuff']['hinge'].rotation_euler.z=(1-t)*1.0 if closing else t*1.0
    _visible(entry['root'],True);_visible(entry['other']['root'],True)
    other=entry['other'];base._orient_insert(other,cam,585,1190,1.95,2.45,'up');other['root'].rotation_euler.rotate_axis('Y',-.30)
    hand_pose(other,'grip');other['thumb'].rotation_euler=(-.80,-.40,0)
    bpy.context.view_layer.update();latch=entry['cuff']['root'].matrix_world@Vector((-.099,-.065,0));tip=other['thumbtip'].matrix_world@Vector((0,0,-.025))
    other['root'].location+=latch-tip+right*mix(-.032,.0,t)


def _dog_sit(rig):
    rig['body'].rotation_euler.x=-1.0;rig['body'].location=(0,.23,.33)
    for side,sign in (('left',1),('right',-1)):
        label=side+'_front';hip=Vector((sign*.15,-.19,.74));foot=Vector((sign*.17,-.39,.035));mid=hip.lerp(foot,.53)+Vector((0,-.035,0))
        update_tube(rig['legs'][label],hip,mid,foot);rig['feet'][label].location=foot-Vector((0,0,.035))


def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not 4530<=f<6984:raise ValueError('courtyard_training supports source [4530,6984)')
    if ctx.get('finalized'):raise RuntimeError('Use native frame_set after finalize, not procedural evaluation.')
    base.evaluate(ctx,4529)
    extra=ctx['training'];hero=ctx['hero'];mentor=ctx['mentor'];dog=ctx['dog'];env=ctx['environment'];p=ctx['props'];cam=ctx['camera'];cam.data.shift_x=cam.data.shift_y=0
    idx=shot_index(f);label=LABELS[idx];start=CUTS[idx];end=CUTS[idx+1];u=(f-start)/max(1,end-start-1)
    negative=f!=5511
    extra['flash']['background'].inputs['Color'].default_value=(*rgb('#20202f' if negative else '#e7ddbd'),1)
    extra['flash']['ink'].inputs['Color'].default_value=(*rgb('#e7ddbd' if negative else '#20202f'),1)
    for obj in ctx['path']['objects']:obj.hide_render=True;obj.hide_viewport=True
    for obj in extra['old_tree']:obj.hide_render=True;obj.hide_viewport=True
    for root in (p['bag'],p['bag_on_porch'],p['loose_cuffs'],p['jar'],p['seed'],ctx['hero_insert']['root'],ctx['mentor_insert']['root'],ctx['reaction_lines'],ctx['hero_shadow'],extra['insert']['root'],extra['insert']['other']['root'],extra['flash']['root'],extra['fist']['root'],extra['aura']['root'],extra['aura']['text'],extra['reverse_porch']['root'],extra['seed_hand']['root'],extra['sparkles']):_visible(root,False)
    p['strap'].hide_render=True;p['strap'].hide_viewport=True
    _visible(extra['root'],True)
    for diagram in extra['diagrams']:_visible(diagram['root'],False)
    for ring in extra['aura']['halos']:_visible(ring,False)
    _visible(extra['aura']['root'],False);_visible(extra['aura']['text'],False)
    for root in extra['face'].values():_visible(root,False)
    for bird in ctx['birds']:_visible(bird,False)
    for obj in ctx['old_books']:obj.hide_render=True;obj.hide_viewport=True
    _visible(p['book'],True);p['book'].location=(-1.55,9.4,.77)
    _visible(extra['jar'],f>=6114);extra['jar'].location=(-3.35,7.09,.67);extra['jar'].rotation_euler=(0,0,0);extra['jar'].scale=(1,)*3
    for i,bloom in enumerate(extra['blooms']):bloom.hide_render=bloom.hide_viewport=f>=int(5740+i*43)
    for obj in extra['tree_objects']:obj.location=(-2.6,3.0,0) if 5495<=f<5581 else (0,0,0)
    # Source's monolith rises intact and drops back; it never explodes.
    rock_z=0.
    if 5713<=f<6158:
        rock_z=min(70.,((f-5713)/30)*45.+18.) if f<5738 else 70.
        if f>=6154:rock_z=70*(1-smooth((f-6154)/4))
    for obj in env['monolith_objects']:
        obj.location=(assets.STONE[0]-6.4*1.33- (4.5 if 5495<=f<5581 else 0),assets.STONE[1]-8*1.33,rock_z);obj.scale=(1.33,1.33,1.176);obj.hide_render=obj.hide_viewport=False
    extra['covers'][0].hide_render=extra['covers'][0].hide_viewport=f>=5509
    extra['covers'][1].hide_render=extra['covers'][1].hide_viewport=f>=5713
    for obj in extra['cracks']:obj.hide_render=obj.hide_viewport=f<5509
    _visible(extra['debris'],f>=5509);_visible(extra['petals'],True)
    loose=extra['insert']['loose'];_visible(loose['root'],5495<=f<6418)
    loose['root'].location=(assets.CUFF_HOLE[0],assets.CUFF_HOLE[1],max(-.96,1.05-4.905*((f-5495)/30)**2));loose['root'].rotation_euler=(0,0,.26);loose['root'].scale=(1.25,)*3;loose['hinge'].rotation_euler.z=1.8
    reverse=label in ('walk_to_rock','well_pause','reverse_landing','landing_shadow','reverse_land_close','dog_reverse','hero_turn_to_crater','hero_head_touch','second_flick')
    for obj in ctx['removable_facade']:obj.hide_render=obj.hide_viewport=reverse
    for obj in ctx['reverse_landscape']:
        obj.hide_render=obj.hide_viewport=not reverse
        obj.location=(0,-15,0) if label=='second_flick' else (0,0,0)
    for obj in ctx['well_objects']:
        obj.hide_render=obj.hide_viewport=not reverse and label not in ('court_departure_wide','return_rear_wide')
        obj.location=(-3.0,-5.48,0) if label=='second_flick' else (0,0,0)
        obj.scale=(.9,.9,.70) if label=='second_flick' else (1,1,1)
    hp={'root':(10.05,6.2,0),'yaw':math.pi/2,'shirt_handprints':True,'mouth':'closed','left_hand':(.335,-.012,.785),'right_hand':(-.335,-.012,.785)}
    mp=base._mentor_seated();mp['scale']=1.32;mp['head_yaw']=.25
    dp={'root':(.30,7.35,.69),'yaw':-math.pi/2,'lying':True,'scale':1.0}
    hero_on=True;mentor_on=True;dog_on=True;eyes='tired';mouth='closed';brow=0.;anger=False;veins=False;dogsit=False;rock_shadow=False
    if label=='continue_two':
        turn=smooth((f-4577)/18)
        hp={'root':(mix(-1.55,-1.13,turn),7.05,0),'yaw':mix(0,.40,turn),'scale':mix(1.,1.04,turn),'hip_bob':0,'left_hand':(.335,-.012,.785),'right_hand':(-.335,-.012,.785),'shirt_handprints':True,'head_yaw':mix(-.15,0.,turn)}
        mp.update(root=(-2.25,7.24,.75),scale=.9,yaw=.25,head_yaw=.55)
        mouth='smile';eyes='round' if f>=4577 else 'tired'
        _cam(ctx,(-1.9,1.95,1.9),(-1.8,7.2,mix(1.85,1.95,turn)),45,5.0,4)
        _visible(p['book'],False)
        spark=extra['sparkles'];factor=2*36/(1920*cam.data.lens);spark.location=(180*turn*factor,-30*turn*factor,-2);spark.scale=(factor,)*3;_visible(spark,f>=4565)
    elif label=='walk_to_rock':
        _cam(ctx,(-5.5,7.0,1.59),(8.0,4.0,1.59),32,5.3,5)
        walk=smooth((f-4627)/79);depth=mix(4.5,8.5,walk);position=_point(cam,mix(1050,1180,walk),520,depth)-Vector((0,0,1.638));position.z=0
        yaw=mix(-.78,1.35,smooth((f-4623)/23));hp=_walk(position,position,0,(f-4627)/25 if f>=4627 else 0,yaw)
        mp['root']=tuple(_point(cam,840,795,2.7)-Vector((0,0,(1.21+mp['hip_bob'])*mp['scale'])));mp['yaw']=1.35
        dp['root']=tuple(_point(cam,190,1080,2.4)-Vector((0,0,.28)));dp['yaw']=1.35
        for obj in env['monolith_objects']:obj.location=(4.1-6.4*1.33,5.6-8*1.33,0)
    elif label in ('rock_approach_wide','punch_wide','rock_flick_wide','launch_and_tilt'):
        _cam(ctx,(20,-11.4,2.3),(10.9,8,2.1),55)
        rock_shadow=f<5713 or f>=6158
        if label=='rock_approach_wide':hp=_walk((9.95,6.2,0),(10.15,6.2,0),clamp(u*1.6),(f-4706)/25,math.pi/2)
        if label=='punch_wide':
            t=smooth((f-4858)/18);hp['right_hand']=vecmix((-.28,.22,1.30),(-.20,-.55,1.20),t);hp['right_elbow_pole']=(-.50,-.16,1.03);hp['right_hand_mode']='fist';hp['left_hand']=(.33,-.03,.82)
            hp['hip_bob']=-.04*math.sin(t*math.pi);hp['root']=(10.05-.11*math.sin(t*math.pi),6.2,0);eyes='angry';mouth='clenched'
        elif label=='rock_flick_wide':
            hp['yaw']=math.pi/2;rise=smooth((f-5650)/20);release=smooth((f-5699)/12)
            hp['left_hand']=vecmix((.335,-.012,.785),(.32,-.46,1.24),rise);hp['left_elbow_pole']=(.50,-.12,1.08);hp['left_hand_mode']='flick_release' if release>.5 else 'flick_ready';eyes='tired'
        elif label=='launch_and_tilt':
            hp['left_hand']=(.32,-.46,1.24);hp['left_hand_mode']='flick_release';hp['head_tilt']=-.10
            tilt=smooth((f-5713)/12)*(1-smooth((f-5742)/25));target=Vector((10.9,8,2.1))+Vector((0,0,14.5*tilt));_cam(ctx,(20,-11.4,2.3),target,55)
            _visible(extra['aura']['root'],f>=5765);extra['aura']['root'].location=(10.05,6.2,0)
    elif label in ('angry_close','punch_windup_side','hero_shock','hero_withdraw','hero_tired_close','hero_tired_medium','hero_decides','hero_winces','hero_close_push','hero_neck'):
        mentor_on=label not in ('angry_close','punch_windup_side');hp['yaw']=math.pi/2
        diameter=665;anchor=(1280,470);direction=(.95,-.32,.07);offset=(0,0,0)
        if label=='angry_close':diameter=585;anchor=(1280,548);eyes='angry';mouth='clenched';brow=.18;anger=True
        elif label=='punch_windup_side':
            diameter=245;anchor=(760,345);direction=(.24,-1,.02);hp['head_yaw']=-.25;hp['right_hand']=(-.30,.24,1.31);hp['right_hand_mode']='fist';hp['left_hand']=(.33,-.08,.8);eyes='angry';mouth='clenched';anger=True
        elif label=='hero_shock':
            diameter=710;anchor=(1225,335);eyes='round';hp['right_hand']=(-.20,-.55,1.20);hp['right_hand_mode']='fist';brow=-.14
        elif label=='hero_withdraw':
            diameter=630;anchor=(1245,355);eyes='round';mouth='frown';t=smooth((f-5027)/17);hp['right_hand']=vecmix((-.20,-.55,1.20),(-.18,-.26,.91),t);hp['right_hand_mode']='fist'
        elif label=='hero_tired_close':diameter=850;anchor=(1300,520);brow=-.15
        elif label=='hero_tired_medium':diameter=mix(605,555,smooth(u));anchor=(1285,445);brow=-.15
        elif label=='hero_decides':
            diameter=615;anchor=(1265,395);brow=-.12
            t=smooth((f-5264)/12)*(1-smooth((f-5297)/16));hp['right_hand']=vecmix((-.335,-.012,.785),(-.20,-.49,1.21),t);hp['right_hand_mode']='open';eyes='round' if 5270<=f<5292 else 'tired';mouth='frown' if eyes=='round' else 'closed'
        elif label=='hero_winces':diameter=740;anchor=(1270,400);eyes='wince';mouth='clenched';brow=-.18
        elif label=='hero_close_push':diameter=mix(800,940,smooth(u));anchor=(1185,510);brow=.06;eyes='wince' if f<5399 else 'tired';mouth='clenched' if f<5399 else 'closed'
        elif label=='hero_neck':diameter=1330;anchor=(1040,100);offset=(0,0,0);mouth='O' if f>=5440 else 'closed';veins=True;diameter=mix(1220,1360,smooth(u))
        _head_cam(ctx,hp,diameter,anchor,direction,65,offset)
    elif label in ('fist_contact','fist_and_ant'):
        hero_on=False;mentor_on=False;dog_on=False
        _cam(ctx,(16.4,2.4,1.45),(2.2,8.0,1.95),75,2.0,2.8);_visible(extra['fist']['root'],True)
        extra['fist']['root'].scale=(2*36/(1920*cam.data.lens),)*3
        extra['fist']['fist'].location=(0,0,0);_visible(extra['fist']['ant'],label=='fist_and_ant')
        t=smooth((f-4973)/53);extra['fist']['ant'].location=(mix(1470,1260,t)-960,540-mix(410,660,t),0);extra['fist']['ant'].rotation_euler.z=mix(-.65,.40,t)
    elif label=='mentor_laugh':
        hero_on=False;mp['head_yaw']=.28;mp['mouth']='talk';mp['mouth_open']=.55+.10*math.sin(f*.3);mp['head_tilt']=.025*math.sin(f*.15);_mentor_cam(ctx,mp,235,(1060,435),(.10,-1,.04),55)
    elif label=='well_pause':
        hero_on=False;mentor_on=False;dog_on=False;_cam(ctx,(10,8.3,2.5),(-7,-1.8,2.9),34)
    elif label in ('cuff_unlatch','cuff_relock'):
        hero_on=False;mentor_on=False;dog_on=False;_cam(ctx,(16.4,2.4,1.45),(2.2,8.0,1.95),65,2.1,2.0)
        _cuff_insert(ctx,f,label=='cuff_relock')
    elif label in ('cuff_drop_wide','impact_negative','impact_positive','impact_recover','crater_reaction'):
        hp['root']=(assets.CUFF_HOLE[0]+1.3,3.7,0);hp['yaw']=.5;eyes='round';hp['left_hand']=(.40,-.25,.95);hp['right_hand']=(-.16,-.30,1.02);hp['right_hand_mode']='point'
        reaction=smooth((f-5509)/3)*(1-smooth((f-5523)/11));hp['hip_bob']=-.19*reaction;hp['left_foot']=(.20,-.10,0);hp['right_foot']=(-.20,.08,0)
        _cam(ctx,(10,-15,6.5),(-.5,7,2.0),50);cam.data.shift_x=-.03;cam.data.shift_y=-.016
        if label in ('impact_negative','impact_positive'):
            _visible(extra['flash']['root'],True);extra['flash']['root'].scale=(2*36/(1920*cam.data.lens),)*3
            negative=label=='impact_negative';extra['flash']['background'].inputs['Color'].default_value=(*rgb('#20202f' if negative else '#e7ddbd'),1);extra['flash']['ink'].inputs['Color'].default_value=(*rgb('#e7ddbd' if negative else '#20202f'),1)
        if label=='crater_reaction':hp['left_hand']=(.335,-.012,.785);hp['right_hand']=(-.335,-.012,.785);hp['hip_bob']=0
    elif label=='blossom_shake':
        hero_on=False;mentor_on=False;dog_on=False;_cam(ctx,(8,-2.8,5.1),(1.4,9.8,5.1),53)
        cam.location.x+=.025*math.sin(f*1.9);cam.location.z+=.018*math.cos(f*1.3)
    elif label in ('aura_hero','aura_wide','anatomy_outline','three_anatomy','halo_scan'):
        hp['root']=(10.05,6.2,0);hp['yaw']=.08;eyes='round' if label=='aura_hero' else 'angry';brow=.05
        if label=='aura_hero':hp['yaw']=1.20;hp['left_hand']=(.61,-.05,1.28);hp['left_hand_mode']='flick_release';_head_cam(ctx,hp,430,(850,355),(.95,-.32,.08),48)
        elif label=='aura_wide':hp['yaw']=-math.pi/2;_cam(ctx,(21,-11,4.0),(4.8,7.8,2.8),43)
        elif label=='anatomy_outline':hp['yaw']=.15;hp['head_yaw']=-.15;_head_cam(ctx,hp,240,(1375,430),(.4,-1,.12),55,focus=False)
        elif label=='three_anatomy':hp['yaw']=.15;hp['head_yaw']=-.15;_head_cam(ctx,hp,185,(1380,480),(.4,-1,.14),55,focus=False)
        else:hp['yaw']=.04;_head_cam(ctx,hp,280,(1005,300),(.15,-1,.15),55,focus=False)
        extra['aura']['root'].location=hp['root'];_visible(extra['aura']['root'],True)
    elif label in ('mentor_jar','mentor_jar_hold','mentor_dog','mentor_dog_return','mentor_dog_side','mentor_profile','mentor_close'):
        hero_on=False;mp['head_yaw']=.14
        if label in ('mentor_jar_hold','mentor_dog','mentor_dog_return'):
            mp['right_hand']=(-.57,-.18,.61);mp['right_elbow_pole']=(-.42,-.15,.53);mp['right_hand_mode']='open';mp['mouth']='talk';mp['mouth_open']=.35+.05*math.sin(f*.25)
        if label in ('mentor_dog','mentor_dog_return'):
            dp={'root':(-1.16,7.45,.69),'yaw':-.55,'lying':False,'scale':1.15,'head_yaw':-.10};_mentor_cam(ctx,mp,285,(880,420),(.07,-1,.05),58)
        elif label=='mentor_dog_side':
            mp['head_yaw']=.23;dp={'root':(-1.05,7.62,.69),'yaw':.10,'lying':False,'scale':1.15};dogsit=True
            _cam(ctx,(-7.8,1.0,2.25),(-1.5,7.35,1.52),58,8.5,6)
        elif label=='mentor_profile':
            mp['yaw']=math.pi/2;mp['head_yaw']=.08;mp['mouth']='talk';mp['mouth_open']=.28+.08*math.sin(f*.27);_mentor_cam(ctx,mp,265,(1010,485),(.02,-1,.10),57)
        elif label=='mentor_close':mp['mouth']='talk';_mentor_cam(ctx,mp,460,(1015,480),(.08,-1,.03),68)
        else:_mentor_cam(ctx,mp,330,(985,420),(.07,-1,.05),62)
    elif label in ('reverse_landing','landing_shadow','reverse_land_close'):
        hp['root']=(10.05,6.2,0);hp['yaw']=1.35
        _cam(ctx,(-5.5,7.0,1.59),(9.1,4.0,1.59),34)
        hp['root']=tuple(_point(cam,1150,560,12.0)-Vector((0,0,1.638)));hp['root']=(hp['root'][0],hp['root'][1],0)
        mp['root']=tuple(_point(cam,835,805,2.9)-Vector((0,0,(1.21+mp['hip_bob'])*mp['scale'])));mp['yaw']=-.48;mp['head_yaw']=.10;dp['root']=(-4,5.6,.2)
        extra['aura']['root'].location=hp['root'];_visible(extra['aura']['root'],True)
        if label=='reverse_land_close':cam.data.lens=39
    elif label=='hero_startled':
        hp['yaw']=1.18;eyes='round';brow=-.18;hp['right_hand']=(-.01,-.30,1.24);hp['left_hand']=(.22,-.28,1.17);hp['left_hand_mode']='grip';hp['right_hand_mode']='grip'
        _head_cam(ctx,hp,670,(1140,290),(.95,-.32,.04),58)
    elif label=='dog_reverse':
        hp['yaw']=1.35;dp={'root':(-1.05,5.9,.69),'yaw':math.pi/2,'lying':False,'scale':1.3};dogsit=True
        _cam(ctx,(-3.8,7.0,2.15),(10.05,4.3,1.10),40,11,6)
    elif label=='hero_turn_to_crater':
        hp['root']=(1.8,3.7,0);hp['yaw']=mix(-2.76,-2.35,smooth(u));hp['left_hand']=(.26,-.25,1.11);eyes='round';brow=-.2
        _head_cam(ctx,hp,440,(1180,635),(-.4,1,.1),55)
    elif label=='retrieve_overhead':
        mentor_on=False;dog_on=False;_cam(ctx,(assets.CUFF_HOLE[0],assets.CUFF_HOLE[1],30),(assets.CUFF_HOLE[0],assets.CUFF_HOLE[1],-.4),300);cam.rotation_euler=(0,0,0);hp['scale']=.75;loose['root'].scale=(.95,)*3
        approach=smooth((f-6348)/26);leave=smooth((f-6397)/30)
        a=Vector((assets.CUFF_HOLE[0]-1.05,assets.CUFF_HOLE[1]-.72,.0));b=Vector((assets.CUFF_HOLE[0]-.13,assets.CUFF_HOLE[1]-.10,-.97));c=Vector((assets.CUFF_HOLE[0]-1.10,assets.CUFF_HOLE[1]-.70,0))
        pos=a.lerp(b,approach).lerp(c,leave);pos.z+=.30*math.sin(approach*math.pi)*(1-leave)+.45*math.sin(leave*math.pi)
        hp['root']=pos;hp['yaw']=-.35;hp['hip_bob']=-.24*smooth((f-6376)/5)*(1-smooth((f-6398)/6));hp['right_hand']=(-.30,-.27,.58);hp['left_hand']=(.30,-.24,.62);eyes='tired'
        if f>=6398:loose['root'].location=pos+Vector((-.23,-.30,.61));loose['root'].rotation_euler=(math.pi/2,.3,.2)
    elif label=='return_rear_wide':
        hp['root']=(1.8,3.7,0);hp['yaw']=math.pi;_cam(ctx,(7,-12,3.0),(-1.7,7.2,2.5),46)
    elif label in ('hero_head_touch','hero_answer_close','hero_shrug'):
        hp['root']=(10.05,6.2,0);hp['yaw']=-.15 if label=='hero_head_touch' else -.6;eyes='open';brow=-.27;mouth='O' if (f//8)%3==0 else 'frown'
        if label=='hero_head_touch':
            hp['root']=(1.8,3.7,0);hp['yaw']=-2.85
            hp['left_hand']=(.18,-.12,1.95);hp['left_hand_mode']='point';hp['left_elbow_pole']=(.65,-.10,1.40);_head_cam(ctx,hp,490,(1310,470),(-.3,1,.10),58)
        elif label=='hero_answer_close':_head_cam(ctx,hp,610,(1100,395),(-.55,-1,.1),60)
        else:
            t=smooth((f-6659)/16)*(1-smooth((f-6702)/18));hp['left_hand']=vecmix((.335,-.012,.785),(.45,-.20,1.28),t);hp['right_hand']=vecmix((-.335,-.012,.785),(-.44,-.18,1.27),t);hp['hand_mode']='open'
            _head_cam(ctx,hp,490,(1030,365),(-.55,-1,.1),55)
    elif label=='second_flick':
        hp={'root':(-8.5,-15,0),'yaw':0,'scale':.75,'shirt_handprints':True,'mouth':'closed'};eyes='open'
        retreat=smooth((f-6874)/58);_cam(ctx,(-1.6,7.0,1.60),(-3.8,-5,1.1),47,2.0 if f<6876 else 16.0,3.8 if f<6876 else 4.5)
        hand_drop=smooth((f-6890)/43);hand=extra['seed_hand']['root'];_visible(hand,True);pixel_scale=1.7*36/(1920*cam.data.lens);hand.scale=(pixel_scale,)*3;hand.location=(0,-hand_drop*720*pixel_scale,-1.7);hand.rotation_euler=(0,0,-hand_drop*.06)
        hp['root']=Vector(hp['root'])+Vector((-.25*retreat,-2.3*retreat,-1.60*retreat))
        if f>=6865:
            dp.update(root=tuple(_point(cam,1550,1370,3.0)-Vector((0,0,.50))),yaw=0,lying=False,scale=.95,tail_wag=.04*math.sin(f*.2));dogsit=True
    elif label=='court_departure_wide':
        hero_on=False;dog_on=True;dp.update(root=(-.8,4.1,0),yaw=math.pi*.6,lying=False,scale=1.05)
        _cam(ctx,(-9.0,-16.0,7.0),(-.2,6.1,2.7),38)
    if label in ('walk_to_rock','reverse_landing','landing_shadow','reverse_land_close','dog_reverse','second_flick'):
        env['structures'].hide_render=env['structures'].hide_viewport=True
        for obj in env['collection'].objects:
            if obj.name.startswith('ENV.Cottage.Ink') and obj not in env['monolith_objects']:obj.hide_render=obj.hide_viewport=True
        for obj in p['collection'].objects:obj.hide_render=obj.hide_viewport=True
        _visible(p['book'],False);_visible(extra['jar'],False)
        if label!='second_flick':
            _visible(extra['reverse_porch']['root'],True);extra['reverse_porch']['root'].scale=(1.8*36/(1920*cam.data.lens),)*3
    # Apply actor poses, then assign explicit source states and attachments.
    hp['cuff_visible']={'wrist_L':not(5495<=f<6482),'wrist_R':True,'ankle_L':True,'ankle_R':True};hp['mouth']=mouth
    hp['leg_lengths']=(.275,.275) if label in ('walk_to_rock','rock_approach_wide','retrieve_overhead') else (.25,.25)
    pose_hero(hero,hp);hero['root'].rotation_euler.y=0;hero['head_control'].rotation_euler.x=hp.get('head_pitch',0);base._hero_hands(hero,hp)
    base._expression(hero,'tired' if eyes in ('round','wince') else eyes,mouth,brow)
    if eyes in ('round','wince'):
        _visible(hero['features']['eyes'],False);_visible(extra['face'][eyes],True)
    _visible(extra['face']['anger'],anger);_visible(extra['face']['veins'],veins)
    _visible(hero['court_face']['smudge'],True)
    for obj in hero['court_sweat']:obj.hide_render=obj.hide_viewport=not(label in ('hero_withdraw','hero_decides','hero_winces','hero_turn_to_crater'))
    for obj in hero['court_cheeks']:obj.hide_render=obj.hide_viewport=label not in ('hero_winces','hero_head_touch')
    mp['back_hair_cap']=label in ('walk_to_rock','reverse_landing','landing_shadow','reverse_land_close','dog_reverse')
    pose_mentor(mentor,mp);dog['body'].rotation_euler=(0,0,0);dog['body'].location=(0,0,0);pose_dog(dog,dp)
    if label in ('mentor_jar_hold','mentor_dog','mentor_dog_return'):base._face_hand_to_camera(mentor['hands']['right'],mentor,cam,(-1,-.20))
    if dogsit:_dog_sit(dog)
    for side,arm in mentor['court_forearms'].items():
        jp=mentor['joint_positions'][side];s=Vector(jp['shoulder']);el=Vector(jp['elbow']);wr=Vector(jp['wrist']);tip=wr+(el-wr).normalized()*.11
        update_tube(mentor['arms'][side],s,el,tip);update_tube(arm,tip,(tip+wr)*.5,wr)
    if not hero_on:_visible(hero['root'],False)
    if not mentor_on:_visible(mentor['root'],False)
    if not dog_on:_visible(dog['root'],False)
    # Reset world light and all FX from absolute time, independent of evaluation order.
    bpy.context.view_layer.update();cq=cam.rotation_euler.to_quaternion();light=(cq@Vector((-.40,.70,1.0))).normalized()
    for node in ctx['normal_lights']:node.inputs[1].default_value=Vector((.50,.40,-1.)).normalized() if node.as_pointer() in ctx['screen_light_nodes'] else light
    _visible(extra['shadow'],rock_shadow);assets.update_shadow(extra,hero);assets.update_debris(extra,f);assets.update_petals(extra,f,hero,cam)
    if label in ('anatomy_outline','three_anatomy','halo_scan'):
        q=cam.rotation_euler.to_quaternion();right=q@Vector((1,0,0));forward=q@Vector((0,0,-1));z=Vector((0,0,1));y=forward.copy();y.z=0;y.normalize();x=y.cross(z).normalized();rotation=Matrix((x,y,z)).transposed().to_euler()
        count=1 if f<5947 else 3
        for j,diagram in enumerate(extra['diagrams']):
            _visible(diagram['root'],j<count);diagram['root'].rotation_euler=rotation
            diagram['root'].location=Vector(hp['root'])-right*(1.20+(count-1-j)*.88)+forward*.12;diagram['root'].scale=(1.12,)*3
            lift=smooth((f-5981)/28)
            for sign,arm in zip((-1,1),diagram['arms']):arm.rotation_euler.y=sign*lift*2.55
        if f>=5988:
            _visible(extra['aura']['text'],True);extra['aura']['text'].location=Vector(hp['root'])-right*2.1+Vector((0,0,2.95));extra['aura']['text'].rotation_euler=cam.rotation_euler
        if label=='halo_scan':
            scan=smooth((f-6027)/86)
            for i,ring in enumerate(extra['aura']['halos']):
                _visible(ring,True);ring.location=Vector(hp['root'])+Vector((0,0,2.30-i*.25-scan*.85));ring.scale=(1+.2*math.sin(i+scan*math.pi),)*3;ring.rotation_euler=(0,0,0)
    else:
        for diagram in extra['diagrams']:
            diagram['root'].location=(0,0,-30);diagram['root'].rotation_euler=(0,0,0);diagram['root'].scale=(1,)*3
            for arm in diagram['arms']:arm.rotation_euler=(0,0,0)
    dusk=smooth((f-5223)/286);night=smooth((f-6158)/580)
    shadow=.23 if 6154<=f<6158 else 1.
    tint=(mix(mix(1,.88,dusk),.45,night)*shadow,mix(mix(1,.62,dusk),.32,night)*shadow,mix(mix(1,1.25,dusk),.82,night)*shadow,1.)
    for socket in ctx['training_environment_tints']:socket.default_value=tint
    for socket in ctx['training_actor_tints']:socket.default_value=(shadow,shadow,shadow,1)
    ctx['source_frame']=f;ctx['shot_label']=label;bpy.context.view_layer.update()
    return {'source_frame':f,'shot':label,'visual_approved':False}


def bake(ctx,blender_frame):
    frame=int(blender_frame)
    if frame-1!=ctx.get('source_frame'):raise ValueError('Bake frame must equal evaluated source frame + 1')
    capture_pose(ctx['training_native'],frame,visibility_immediate=False)
    cam=ctx['camera'];fx=ctx['training']['flash']
    ctx['training_channel_samples'].append((frame,{'lens':cam.data.lens,'shift_x':cam.data.shift_x,'shift_y':cam.data.shift_y,
        'use_dof':cam.data.dof.use_dof,'focus_distance':cam.data.dof.focus_distance,'aperture_fstop':cam.data.dof.aperture_fstop,
        'environment_tint':tuple(ctx['training_environment_tints'][0].default_value),'actor_tint':tuple(ctx['training_actor_tints'][0].default_value),
        'normal_light':tuple((cam.rotation_euler.to_quaternion()@Vector((-.40,.70,1.))).normalized()),
        'flash_background':tuple(fx['background'].inputs['Color'].default_value),'flash_ink':tuple(fx['ink'].inputs['Color'].default_value)}))
    ctx['baked_frames'].add(frame-1)
    return {'source_frame':frame-1,'blender_frame':frame}


def finalize(ctx):
    if ctx.get('finalized'):return ctx['final_receipt']
    finalize_pose(ctx['training_native']);samples=ctx['training_channel_samples'];cam=ctx['camera']
    for key in ('lens','shift_x','shift_y'):keyframe_samples(cam.data,key,[(f,s[key]) for f,s in samples])
    for key in ('use_dof','focus_distance','aperture_fstop'):keyframe_samples(cam.data.dof,key,[(f,s[key]) for f,s in samples],'CONSTANT' if key=='use_dof' else 'LINEAR')
    for name,key in (('training_environment_tints','environment_tint'),('training_actor_tints','actor_tint')):
        values=[(f,s[key]) for f,s in samples]
        for socket in ctx[name]:keyframe_samples(socket,'default_value',values)
    values=[(f,s['normal_light']) for f,s in samples]
    for node in ctx['normal_lights']:
        if node.as_pointer() in ctx['screen_light_nodes']:node.inputs[1].default_value=Vector((.50,.40,-1.)).normalized()
        else:keyframe_samples(node.inputs[1],'default_value',values)
    for key in ('background','ink'):keyframe_samples(ctx['training']['flash'][key].inputs['Color'],'default_value',[(f,s['flash_'+key]) for f,s in samples],'CONSTANT')
    ctx['finalized']=True
    receipt={'shot':'C06_COURTYARD_TRAINING','supported_ranges':[list(r) for r in SUPPORTED_RANGES],'conform':CONFORM,
             'baked_source_frames':sorted(ctx['baked_frames']),'native_geometry_only':True,'external_images':False,
             'actors':['hero','mentor','dog'],'visual_approved':False,
             'native_bake_statistics':ctx['training_native'].get('bake_stats',{}),'remaining':'Source-comparison stills, native replay and rendered motion review are separate gates.'}
    ctx['final_receipt']=receipt;return receipt
