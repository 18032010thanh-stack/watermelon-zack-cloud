"""Q03: 27 source-conformed sports-day shots, frames1493..2392 inclusive.

All characters, reflections, apparatus, typography and fixed-angle inserts are
editable Blender geometry. No image/video textures or generated images. The
supported range is a construction claim; visual likeness remains separately QA'd.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector,Matrix,Quaternion
from assets import rig_helpers as H
from assets.characters import build_hero,_children,bake_pose,finalize_bake
from assets.rivals import build_giant,build_tall,build_thrower,build_sprinter,hand_pose
from assets import competition_helpers as C
from assets import competition_props as P
from assets.environment_helpers import camera,look_at
from assets.bake_helpers import capture_pose,sparse_object_keys,keyframe_samples
from assets.opening_graphics import Drawing
from shots.opening import _bar_geometry,_set_bar_points

CUTS=[(1493,1550,'approach_crowd'),(1550,1608,'rival_group_walk'),(1608,1631,'sprinter_approaches'),
 (1631,1639,'race_blocks'),(1639,1640,'start_dark_flash'),(1640,1641,'start_inverted_flash'),(1641,1649,'race_push_off'),
 (1649,1693,'reaction_clock'),(1693,1714,'race_wide_official'),(1714,1789,'official_red_flag'),(1789,1857,'sprinter_waiting'),
 (1857,1874,'thrower_portrait'),(1874,1919,'javelin_flight'),(1919,1956,'measuring_field'),(1956,1969,'official_measure_close'),
 (1969,1981,'hero_exhausted'),(1981,1998,'tall_portrait'),(1998,2023,'tall_reach_jump'),(2023,2042,'tall_hanging'),
 (2042,2063,'giant_ready'),(2063,2089,'giant_overhead_lift'),(2089,2139,'giant_scoreboard'),(2139,2207,'rivals_puddle_reflection'),
 (2207,2265,'giant_bragging'),(2265,2323,'finals_21_days'),(2323,2344,'giant_tugs_cuff'),(2344,2393,'hero_rival_confrontation')]
SUPPORTED_RANGES=((1493,2393),)
CONFORM={'fps':30,'supported_ranges':[[1493,2393]],'shots':[{'start':a,'end_exclusive':b,'name':n} for a,b,n in CUTS],
 'boundary_evidence':'Source previous/current pairs checked at all26internal boundaries; frames1639 and1640 each one frame. Source2369/2370/2371 is continuous; next actual cut2393 is verified against2392/2393/2394.'}


def _camera(ctx,loc,target,lens=43.2,focus=None,fstop=8.):
    cam=ctx['camera'];cam.location=loc;look_at(cam,target);cam.data.lens=lens;cam.data.dof.focus_distance=focus or (Vector(target)-Vector(loc)).length;cam.data.dof.aperture_fstop=fstop
    return cam


def _restore(rig):
    for obj in rig['objects']:
        hidden=rig['base_visibility'][obj.name]
        if obj.hide_render!=hidden[0]:obj.hide_render=hidden[0]
        if obj.hide_viewport!=hidden[1]:obj.hide_viewport=hidden[1]


def _select(ctx,names):
    wanted=set(names)
    for name,rig in ctx['rigs'].items():
        if name in wanted:_restore(rig)
        else:H.set_visible(rig['root'],False)
    ctx['active_rigs']=sorted(wanted)


def _pose(ctx,name,pose):
    rig=ctx['rigs'][name]
    if rig['kind']=='track_actor':C.pose_track_actor(rig,pose)
    else:C.pose_competitor(rig,pose)
    # Shared hero's original API only exposes head tilt/yaw; compensate
    # torso lean here so the source face remains upright in Q03 close-ups.
    if rig['kind']=='hero':rig['head_control'].rotation_euler.x=pose.get('head_pitch',0.)
    return rig


def _foot_cycle(frame,offset,cycle,speed,width,lift=.14,stance=.59):
    phase=((frame+offset)/cycle)%1.;distance=abs(speed)*cycle*stance
    if phase<stance:y=C.mix(-distance/2,distance/2,phase/stance);z=0.;roll=0.
    else:
        t=(phase-stance)/(1-stance);y=C.mix(distance/2,-distance/2,C.smooth(t));z=lift*math.sin(math.pi*t)**1.2;roll=-.20*math.sin(math.pi*t)
    return (width,y,z),roll


def _walk_pose(rig,f,root,speed=-.045,cycle=34,phase=0,hand_scale=1.,yaw=0):
    cfg=rig.get('config',{});width=cfg.get('hw',.198)+.02;hip=cfg.get('hip',1.247)
    pose={'root':root,'yaw':yaw,'hip_bob':-.045+.012*math.cos((f+phase)*math.tau/cycle*2),'mouth':'closed'}
    for side,label,offset in ((1,'left',0),(-1,'right',cycle*.5)):
        foot,roll=_foot_cycle(f+phase,offset,cycle,speed,side*width)
        pose[label+'_foot']=foot;pose[label+'_foot_roll']=roll
        swing=math.sin((f+phase+offset)*math.tau/cycle)
        sw=cfg.get('sw',.442);pose[label+'_hand']=(side*(sw+.09),-.08+swing*.20*hand_scale,hip-.02+.03*math.cos((f+phase+offset)*math.tau/cycle))
    return pose


def _run_pose(rig,f,root,phase=0,crouch=False):
    cfg=rig.get('config',{});sw=cfg.get('sw',.21);hw=cfg.get('hw',.12);hip=cfg.get('hip',1.18)
    if crouch:
        return {'root':root,'yaw':0,'hip_bob':-.12,'torso_pitch':1.96,'head_pitch':-.45,
            'left_foot':(hw,.10,0),'right_foot':(-hw,.52,.04),'left_hand':(sw,-.81,.09),'right_hand':(-sw,-.81,.09),
            'left_elbow_pole':(sw+.05,-.48,.3),'right_elbow_pole':(-sw-.05,-.48,.3),'mouth':'closed'}
    phase=(f+phase)*math.tau/18.;pose={'root':root,'torso_pitch':.32,'hip_bob':-.05+.07*math.cos(phase*2),'head_pitch':-.18,'mouth':'closed'}
    for side,label,q in ((1,'left',phase),(-1,'right',phase+math.pi)):
        pose[label+'_foot']=(side*hw,.58*math.cos(q),.38*max(0,math.sin(q)))
        pose[label+'_foot_roll']=-.60*max(0,math.sin(q));pose[label+'_hand']=(side*(sw+.04),-.24-.45*math.cos(q),hip+.42+.23*math.sin(q))
        pose[label+'_elbow_pole']=(side*(sw+.15),.32*math.cos(q),hip+.37)
    return pose


def _build_flash_control():
    controls=[]
    for mat in list(bpy.data.materials):
        if not mat.use_nodes:continue
        nodes=mat.node_tree.nodes;links=mat.node_tree.links
        for emission in [node for node in nodes if node.bl_idname=='ShaderNodeEmission']:
            color=emission.inputs['Color'];original=color.links[0].from_socket if color.is_linked else None
            if original is None:
                rgb=nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=tuple(color.default_value);original=rgb.outputs[0]
            for link in list(color.links):links.remove(link)
            bw=nodes.new('ShaderNodeRGBToBW');links.new(original,bw.inputs[0]);ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
            ramp.color_ramp.elements[0].position=0.;ramp.color_ramp.elements[1].position=.32
            ramp.color_ramp.elements[0].color=H.rgba('#171323');ramp.color_ramp.elements[1].color=H.rgba('#f6e9c4');links.new(bw.outputs[0],ramp.inputs[0])
            mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=0;links.new(original,mix.inputs[1]);links.new(ramp.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],color)
            controls.append({'factor':mix.inputs[0],'elements':list(ramp.color_ramp.elements)})
    return controls


def _flash(ctx,mode):
    for control in ctx['flash_controls']:
        control['factor'].default_value=1. if mode else 0.
        colors=('#f6e9c4','#171323') if mode==2 else ('#171323','#f6e9c4')
        for element,color in zip(control['elements'],colors):element.color=H.rgba(color)
    ctx['flash_mode']=mode


def _build_smoke():
    root=H.empty('Q03.StarterPistolSmoke');cream=H.material('Q03 starter smoke','#f0dfb5');shade=H.material('Q03 starter smoke shade','#b8a4b4')
    for i,(x,z,r) in enumerate([(-.17,0,.18),(.05,.03,.21),(.23,.06,.17),(-.08,.21,.20),(.13,.27,.20),(.28,.24,.13),(-.24,.20,.13)]):
        C.ellipsoid('Q03 curled muzzle smoke'+str(i),(x,0,z),(r,.06,r),cream if i%3 else shade,root,.005)
    return {'root':root,'objects':_children(root)}


def build_scene():
    rigs={'giant':build_giant('Q03.Giant'),'tall':build_tall('Q03.Tall'),'thrower':build_thrower('Q03.Thrower'),'sprinter':build_sprinter('Q03.Sprinter'),'hero':build_hero('Q03.Hero')}
    rigs['official']=C.build_track_actor('Q03.Referee',kind='official')
    rigs['official2']=C.build_track_actor('Q03.AssistantReferee',kind='official')
    colors=['#3c7060','#3f6380','#485779','#597783','#3f6d78'];skins=['#b88763','#e0bda0','#77553f','#b88a69','#d0ac8b']
    for i in range(5):rigs['runner'+str(i)]=C.build_track_actor('Q03.Runner'+str(i),coat=colors[i],skin=skins[i])
    for name,color,tank in [('runner0','#65a69c',True),('runner1','#e4e5df',False),('runner2','#385f94',True),('runner3','#99b685',True)]:C.add_summer_costume(rigs[name],color,tank)
    C.add_tall_exercise_costume(rigs['tall'])
    crowd_cfg=[('#25858b','#906244','short',False,False),('#deded1','#e0bda0','longhair',False,False),('#c2545b','#e0bda0','short',True,False),('#d1c653','#8a5e41','short',True,True),('#345fba','#c59670','longhair',False,False),('#57985d','#e0bda0','short',False,False),('#4ba7b1','#d5aa86','short',False,False),('#697cba','#d3b08e','short',False,False),('#778aa0','#b78962','short',False,False)]
    for i,(coat,skin,kind,long_coat,hood) in enumerate(crowd_cfg):rigs['crowd'+str(i)]=C.build_track_actor('Q03.Spectator'+str(i),coat,skin,kind=kind,long_coat=long_coat,hood=hood)
    # Individual source costumes: cream open jacket/teal shirt, the red
    # coat's pale insert, yellow raincoat yoke, blue/green hoodie details.
    teal=H.material('Q03 spectator teal shirt','#27858a');pale=H.material('Q03 spectator pale shirt','#e2e6df');navy=H.material('Q03 spectator navy yoke','#38466d');seam=H.material('Q03 spectator seam','#30314a')
    H.patch('Q03 cream-jacket teal neck',[(-.17,-.164,2.045),(.17,-.164,2.045),(.085,-.168,1.80),(-.085,-.168,1.80)],teal,rigs['crowd1']['body'])
    H.patch('Q03 visible teal shirt',[(-.075,-.167,1.83),(.075,-.167,1.83),(.079,-.168,1.19),(-.079,-.168,1.19)],teal,rigs['crowd1']['body'])
    H.patch('Q03 red coat pale undershirt',[(-.162,-.168,2.047),(.162,-.168,2.047),(.118,-.169,1.87),(0,-.170,1.83),(-.118,-.169,1.87)],pale,rigs['crowd2']['body'])
    for side in (-1,1):
        H.stroke('Q03 red coat diagonal lapel',[(side*.17,-.173,2.0),(side*.12,-.174,1.82),(side*.10,-.174,1.07)],seam,rigs['crowd2']['body'],.0025)
    H.patch('Q03 yellow raincoat dark yoke',[(-.22,-.167,1.99),(-.105,-.168,2.056),(.105,-.168,2.056),(.22,-.167,1.99),(.205,-.17,1.79),(-.205,-.17,1.79)],navy,rigs['crowd3']['body'])
    for name in ('crowd4','crowd5'):
        body=rigs[name]['body']
        H.stroke('Q03 hoodie kangaroo pocket',[(-.14,-.17,1.49),(-.17,-.17,1.28),(.17,-.17,1.28),(.14,-.17,1.49)],seam,body,.002)
        for side in (-1,1):H.stroke('Q03 hoodie drawstring',[(side*.04,-.17,1.99),(side*.055,-.18,1.79)],pale,body,.0028)
    cap=H.material('Q03 spectator gray cap','#828983');head=rigs['crowd5']['head_control']
    C.ellipsoid('Q03 gray spectator cap crown',(0,.015,.20),(.165,.145,.065),cap,head,.003)
    H.patch('Q03 gray spectator cap brim',[(-.19,-.09,.18),(-.20,-.19,.15),(.19,-.19,.15),(.19,-.09,.18)],cap,head,.003)
    for rig in rigs.values():rig['objects']=_children(rig['root'])
    umbrellas=[]
    for actor,col,offset in [('crowd1','#28888b',(-.12,.16,0)),('crowd3','#cfba42',(.10,.18,0)),('crowd5','#c5475c',(.12,.15,0))]:
        ob=C.build_umbrella('Q03 Umbrella '+actor,rigs[actor]['root'],col);ob.location=offset;umbrellas.append(ob);rigs[actor]['objects']=_children(rigs[actor]['root'])
    for rig in rigs.values():rig['base_visibility']={o.name:(o.hide_render,o.hide_viewport) for o in rig['objects']}
    cam=camera('Q03.SourceCamera',(0,-10.4,1.82),(0,0,1.82),43.2);cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.025;cam.data.clip_end=800;cam.data.dof.use_dof=True;bpy.context.scene.camera=cam
    props={'clock':P.build_clock(),'finals':P.build_clock('Q03.FinalsClock',True),'rank':P.build_rank_board(),'frame':P.build_apparatus(),'flag':P.build_flag(),'reel':P.build_reel(),'javelin':P.build_javelin(),'blocks':P.build_starting_blocks(),'smoke':_build_smoke(),'birds':P.build_pigeons()}
    gate=H.empty('Q03.JavelinMeasuringGate');gate_mat=H.material('Q03 javelin gate dark steel','#5b596e')
    for x in (-2.1,1.0):C.rod('Q03 tall field measuring upright',(x,5,0),(x,5,6.50),.025,gate_mat,gate)
    C.rod('Q03 field low crossbar',(-2.1,5,1.90),(1.0,5,1.90),.023,gate_mat,gate)
    props['javelin_gate']={'root':gate,'objects':_children(gate)}
    shoe=H.empty('Q03.FallenTallSlipper');C.ellipsoid('Q03 cream fallen slipper sole',(0,0,.035),(.080,.155,.027),H.material('Q03 slipper cream sole','#ded7bf'),shoe,.002);C.ellipsoid('Q03 dark fallen slipper upper',(0,.015,.075),(.071,.095,.047),H.material('Q03 slipper dark cap','#31353a'),shoe,.002);props['loose_shoe']={'root':shoe,'objects':_children(shoe)}
    bar=_bar_geometry();bar['root'].name='Q03.Barbell'
    for plate in bar['plates']:plate.rotation_mode='QUATERNION'
    props['bar']={'root':bar['root'],'objects':_children(bar['root'])}
    gunroot=H.empty('Q03.StarterPistol');C.cuboid('Q03 pistol silhouette barrel',(0,0,.085),(.085,.15,.055),H.material('Q03 pistol black','#292638'),gunroot);C.cuboid('Q03 pistol grip',(0,.035,.025),(.045,.075,.13),H.material('Q03 pistol brown grip','#604347'),gunroot);props['gun']={'root':gunroot,'objects':_children(gunroot)}
    insert=P.build_cuff_insert(cam)
    sourceflash=Drawing('Q03.SourceStarterFlash',cam,.70);star=[(1320,325),(1265,261),(1337,293),(1347,219),(1373,290),(1435,237),(1411,307),(1499,306),(1416,338),(1456,400),(1381,367),(1350,427),(1344,354),(1278,372)]
    sourceflash.poly('muzzle star',star,H.material('Q03 flash cream','#f6e9c4'),2.,False)
    stage=C.build_stage()
    # A compact set of loose chalk flecks is used only when hands hit metal.
    chipsroot=H.empty('Q03.ChalkFlecks');chips=[];rng=random.Random(5031)
    for i in range(28):
        ob=C.ellipsoid('Q03 white chalk fragment '+str(i),(0,0,0),(rng.uniform(.003,.012),)*3,H.material('Q03 chalk white','#e7e8e8'),chipsroot,0,10,6)
        chips.append({'object':ob,'seed':rng.random(),'velocity':Vector((rng.uniform(-1,1),rng.uniform(-.5,.4),rng.uniform(-.2,1.4)))})
    props['chips']={'root':chipsroot,'objects':_children(chipsroot)}
    ctx={'rigs':rigs,'camera':cam,'stage':stage,'props':props,'bar':bar,'insert':insert,'sourceflash':sourceflash,'chips':chips,'baked_frames':[],'metadata':{},'extra_cache':{}}
    ctx['objects']=[cam,*stage['objects'],*insert['objects'],sourceflash.root,*sourceflash.objects,*[o for prop in props.values() for o in prop['objects']]]
    ctx['flash_controls']=_build_flash_control();evaluate(ctx,1550);bpy.context.view_layer.update();return ctx


def _props(ctx,*names):
    wanted=set(names)
    for name,prop in ctx['props'].items():H.set_visible(prop['root'],name in wanted)


def _group(ctx,f,y=0.,motion=False,arms=False):
    roots={'tall':(-2.15,y+.10,0),'giant':(-.70,y,0),'thrower':(.86,y+.22,0),'sprinter':(2.45,y+.10,0)}
    for i,(name,root) in enumerate(roots.items()):
        pose=_walk_pose(ctx['rigs'][name],f,root,-.0474,34,i*6) if motion else {'root':root,'mouth':'closed'}
        if name=='giant':
            pose.update(mouth='laugh' if arms else 'grin',laugh_open=.65,hair_height=.88)
            if arms:pose.update(left_hand=(1.02,-.07,2.12),right_hand=(-1.02,-.07,2.12),hand_mode='open',left_elbow_pole=(.84,.03,1.7),right_elbow_pole=(-.84,.03,1.7))
        if name=='tall' and motion:
            for side,label in ((1,'left'),(-1,'right')):
                old=pose[label+'_hand'];pose[label+'_hand']=(old[0],old[1],old[2]-.20);pose[label+'_elbow_pole']=(side*.25,-.30,1.95)
        _pose(ctx,name,pose)


def _crowd(ctx,f,opening=False):
    xs=[-2.85,-1.65,-.58,.62,1.92,3.1,-1.35,1.24,.05]
    for i,x in enumerate(xs):
        name='crowd'+str(i);rig=ctx['rigs'][name]
        t=C.smooth((f-1501)/47) if opening else 1.
        offset=(-1 if x<0 else 1)*t*(2.2 if i<6 else 2.4)
        root=(x+offset,(.28 if i<6 else 1.3),0)
        if not opening:root=(x*1.5+(-3.7 if x<0 else 3.7),.8 if i<6 else 3.5,0)
        step=math.sin((f+i*7)*math.tau/38);pose={'root':root,'hip_bob':-.005,'left_foot':(.13,-.1,.02*max(0,step)),'right_foot':(-.13,.10,.02*max(0,-step)),'head_tilt':.03*math.sin(f*.06+i),'mouth_open':2.4 if i%2 else .7,'blink':1. if i!=2 else 0.,'scale':1.05 if i==2 else .94 if i>=6 else 1.}
        if i==0:pose.update(left_hand=(.83,-.1,1.82),right_hand=(-.14,-.24,1.63))
        elif i==1:pose.update(right_hand=(-.90,-.1,1.83),left_hand=(.10,-.22,1.65))
        elif i in (3,4,5):pose.update(left_hand=(.18,-.21,1.72),right_hand=(-.13,-.24,1.62))
        if i==2 and f<=1500:pose.update(right_hand=(-.12,-.18,C.mix(1.94,1.18,C.smooth((f-1493)/6))),left_hand=(.18,-.12,1.18))
        if i==4:pose.update(left_hand=(.92,-.08,1.82),right_hand=(-.12,-.23,1.70))
        if i==5:pose.update(right_hand=(-.92,-.10,1.80),left_hand=(.12,-.23,1.65))
        _pose(ctx,name,pose)


def _race_actors(ctx,f,start=1631,wide=False):
    lane_names=['runner0','runner1','sprinter','runner2','runner3','runner4']
    for lane,name in enumerate(lane_names):
        x=(lane-2.5)*.95;y=0.;active=(f>=1642 if name=='sprinter' else f>=1700)
        if active:
            since=f-(1642 if name=='sprinter' else 1700);y=-.17*since;pose=_run_pose(ctx['rigs'][name],f,(x,y,0),lane*3)
            if name=='sprinter' and since<18:
                factor=C.smooth(since/18);pose['torso_pitch']=C.mix(1.85,.32,factor);pose['hip_bob']=C.mix(-.16,-.04,factor);pose['head_pitch']=-.90
                pose['left_hand']=(.25,-.65,.76+.45*factor);pose['right_hand']=(-.25,-.54,.82+.32*factor)
        else:pose=_run_pose(ctx['rigs'][name],f,(x,y,0),crouch=True)
        _pose(ctx,name,pose)
    root=(-2.9,.2,0) if wide else (3.6,2.2,0)
    official=_pose(ctx,'official',{'root':root,'left_hand':(.17,-.04,2.75),'right_hand':(-.23,-.10,1.24),'left_elbow_pole':(.24,-.12,2.25),'mouth_open':.7})
    hand=official['hands']['left'];ctx['props']['gun']['root'].parent=None;ctx['props']['gun']['root'].location=Vector(root)+Vector((.17,-.04,2.91));ctx['props']['gun']['root'].rotation_euler=(0,0,0)
    smoke=ctx['props']['smoke']['root'];smoke.location=Vector(root)+Vector((.17,-.02,3.18+.004*max(0,f-1641)));smoke.scale=(1+.005*max(0,f-1641),)*3
    H.set_visible(smoke,f>=1641)


def _bar_straight(ctx,center,height=3.0,roll=0.):
    center=Vector(center)
    points=[center+Vector(p) for p in [(-1.42,-.55,height-.08+roll),(-1.,-.16,height-.03),(-.57,0,height),(.57,0,height),(1.,.12,height-.02),(1.42,.22,height-.07-roll)]]
    _set_bar_points(ctx['bar'],points);a,b=points[0],points[-1]
    for i,ob in enumerate(ctx['bar']['plates']):
        side=-1 if i<4 else 1;index=i%4;tangent=(points[1]-points[0]).normalized() if side<0 else (points[-1]-points[-2]).normalized()
        endpoint=points[0] if side<0 else points[-1]
        ob.location=endpoint-tangent*(side*(.27-index*.073));ob.rotation_quaternion=Vector((1,0,0)).rotation_difference(tangent);ob.scale=(.81,.81,.81)
    return a,b


def _lift(ctx,f,root=(0,0,0),height=3.05):
    roots=Vector(root);barz=height
    a,b=_bar_straight(ctx,root,barz,math.sin(f*.15)*.025)
    rig=ctx['rigs']['giant'];pose={'root':root,'left_foot':(.24,0,0),'right_foot':(-.24,0,0),'left_hand':(.59,-.04,barz-.16),'right_hand':(-.59,-.04,barz-.16),'left_elbow_pole':(.8,-.05,2.28),'right_elbow_pole':(-.8,-.05,2.28),'hand_mode':'fist','mouth':'laugh','laugh_open':.65,'hair_height':.88,'torso_scale_z':.80,'leg_extension':.20,'shorts_fraction':.46,'head_offset':(0,0,-.08*C.smooth((f-2063)/7))}
    _pose(ctx,'giant',pose)
    # Match each palm to the bar axis; hand contact is measured in root space.
    for side,label in ((1,'left'),(-1,'right')):
        point=roots+Vector((side*.57,0,barz));tangent=Vector((1,0,0));elbow=roots+Vector(rig['joint_positions'][label]['elbow']);z=(elbow-point).normalized();z=(z-tangent*z.dot(tangent)).normalized();y=z.cross(tangent).normalized();z=tangent.cross(y).normalized();rotation=Matrix((tangent,y,z)).transposed().to_quaternion()
        wrist=point-roots-rotation@Vector((0,-.040*1.28,-.118*1.28));pose[label+'_hand']=tuple(wrist)
    _pose(ctx,'giant',pose)
    for side,label in ((1,'left'),(-1,'right')):
        hand=rig['hands'][label];h=hand['root'];point=Vector((side*.57,0,barz));z=(Vector(rig['joint_positions'][label]['elbow'])-point).normalized();x=Vector((1,0,0));z=(z-x*z.dot(x)).normalized();y=z.cross(x).normalized();z=x.cross(y).normalized();h.rotation_mode='QUATERNION';h.rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion()
        h.location=point-h.rotation_quaternion@Vector((0,-.040*1.28,-.118*1.28))
        shoulder=Vector(rig['joint_positions'][label]['shoulder']);wrist=h.location.copy();elbow=H.two_bone(shoulder,wrist,.455,.445,pose[label+'_elbow_pole'])
        H.update_tube(rig['arms'][label],shoulder,elbow,wrist);rig['joint_positions'][label].update(elbow=tuple(elbow),wrist=tuple(wrist))
        for collection in ('wraps','gold_bands'):
            ob=rig[collection][label];ob.location=wrist+(elbow-wrist).normalized()*(.065 if collection=='wraps' else .021);H.orient_z(ob,elbow-wrist)
        for finger in hand['fingers']:
            for bone,angle in zip(finger,(-1.1,-1.35,-1.0)):bone.rotation_euler.x=angle
        ctx['metadata'].setdefault('palm_bar_contact_error',{})[label]=(h.location+h.rotation_quaternion@Vector((0,-.040*1.28,-.118*1.28))-point).length
    ctx['metadata']['hand_bar_contacts']=2


def _exercise_sitters(ctx,f):
    for i,(name,root) in enumerate([('runner0',(-2.02,.75,.10)),('runner1',(-1.70,.05,.10)),('runner2',(1.55,.18,.10))]):
        _pose(ctx,name,{'root':root,'hip_bob':-.91,'torso_pitch':-.15,'left_foot':(.38,-.25,0),'right_foot':(-.34,-.3,0),'left_hand':(.32,-.2,.43),'right_hand':(-.31,-.2,.43),'left_knee_pole':(.65,-.6,.25),'right_knee_pole':(-.65,-.6,.25),'head_pitch':-.08})
        if name=='runner2':
            _pose(ctx,name,{'root':root,'hip_bob':-.91,'torso_pitch':-.15,'left_foot':(.36,-.15,.04),'right_foot':(-.30,-.29,0),'right_hand':(-.13,-.25,1.30),'left_hand':(.75,.04,1.12),'left_knee_pole':(.64,-.5,.38),'right_knee_pole':(-.60,-.55,.35),'head_pitch':.04})
        C.set_summer_costume(ctx['rigs'][name],True)
    _pose(ctx,'runner3',{'root':(-.65,.65,.08),'yaw':1.5,'hip_bob':-.96,'torso_pitch':-1.50,'left_foot':(.25,-.15,.54),'right_foot':(-.25,.01,.42),'left_hand':(.32,.32,.52),'right_hand':(-.32,.38,.45),'left_knee_pole':(.4,-.5,.4),'right_knee_pole':(-.4,-.5,.35),'mouth_open':2.0,'blink':1.})
    C.set_summer_costume(ctx['rigs']['runner3'],True)


def evaluate(ctx,source_frame):
    f=int(source_frame);shot=next((row for row in CUTS if row[0]<=f<row[1]),None)
    if shot is None:raise ValueError('Q03 frame outside implemented range: '+str(f))
    a,b,label=shot;t=(f-a)/max(1,b-a-1);ctx['metadata']={'source_frame':f,'subshot':label,'range':[a,b]};_props(ctx)
    for drawing in ctx['insert']['drawings']:H.set_visible(drawing.root,False)
    H.set_visible(ctx['sourceflash'].root,f in (1639,1640));_flash(ctx,2 if f==1640 else 1 if f==1639 else 0)
    track_on=1631<=f<1857 or 2139<=f<2265;H.set_visible(ctx['stage']['track'],track_on)
    H.set_visible(ctx['stage']['markings'],track_on and not 2139<=f<2207)
    H.set_visible(ctx['stage']['reflection_markings'],2139<=f<2207)
    ctx['stage']['academy'].scale=(1,1,1)
    ctx['props']['clock']['root'].scale=(1,1,1);ctx['props']['clock']['root'].rotation_euler=(0,0,0)
    ctx['stage']['academy'].location=(0,150 if f<1631 or 1857<=f<2089 or f>=2139 else 48,0)
    if 1631<=f<1649:
        ctx['stage']['academy'].location=(18,19.5,0);ctx['stage']['academy'].scale=(.75,)*3
    if 2063<=f<2089:ctx['stage']['academy'].location=(20,100,0)
    if 2089<=f<2139:ctx['stage']['academy'].location=(0,15,0)
    H.set_visible(ctx['stage']['academy'],not (1649<=f<1857 or 1874<=f<2042))
    H.set_visible(ctx['stage']['gym'],f<1631 or 1857<=f<1874 or 2139<=f<2323)
    H.set_visible(ctx['stage']['rear_stand'],1649<=f<1693 or 1874<=f<2042)
    bpy.context.scene.view_settings.exposure=0
    if f<1550:
        _select(ctx,['giant','tall','thrower','sprinter']+['crowd'+str(i) for i in range(9)]);_camera(ctx,(0,-6.7,1.21),(0,0,1.21),focus=6.7,fstop=6.)
        _crowd(ctx,f,True);_group(ctx,f,10.2-.026*(f-1500),True)
    elif f<1608:
        _select(ctx,['giant','tall','thrower','sprinter']+['crowd'+str(i) for i in range(9)]);height=C.mix(.45,.65,t);_camera(ctx,(0,-10.4,height),(0,0,height+1.46),focus=10.4-2.7*t,fstop=6.)
        _group(ctx,f,-2.7*t,True);_crowd(ctx,f)
    elif f<1631:
        _select(ctx,['giant','tall','thrower','sprinter']+['crowd'+str(i) for i in range(9)]);_group(ctx,f,2.7,False);_crowd(ctx,f)
        _camera(ctx,(0,-6.2,C.mix(.94,2.15,C.smooth(t))),(0,0,C.mix(.94,2.15,C.smooth(t))),focus=6.2-2.0*t,fstop=5.)
        root=(0,-1.9*t,.10*math.sin(math.pi*t));pose=_walk_pose(ctx['rigs']['sprinter'],f,root,-.086,28,8,.35);pose.update(left_hand=(.13,-.25,1.45),right_hand=(-.12,-.21,1.31),mouth='grin',mouth_open=.3);_pose(ctx,'sprinter',pose)
    elif f<1649:
        _select(ctx,['sprinter','official']+['runner'+str(i) for i in range(5)]);_props(ctx,'blocks','gun','smoke');_camera(ctx,(-3.90,-3.83,.88),(1.28,1.1,.93),lens=39,focus=6.2,fstop=16.)
        _race_actors(ctx,f);ctx['props']['blocks']['root'].location=(0,0,0)
    elif f<1693:
        _select(ctx,['sprinter']+['runner'+str(i) for i in range(5)]);_props(ctx,'blocks','clock');_camera(ctx,(-.8+1.0*t,-4.5,1.20),(C.mix(3.4,4.1,t),1.8,1.28),lens=C.mix(38,48,t),focus=8.8,fstop=10.)
        _race_actors(ctx,f);H.set_visible(ctx['rigs']['official']['root'],False);ctx['props']['clock']['root'].location=(5.7,1.8,-.05);ctx['props']['clock']['root'].scale=(.8,.8,.70)
        ctx['rigs']['sprinter']['root'].location.x+=.40
        for i in range(5):ctx['rigs']['runner'+str(i)]['root'].location+=Vector((-1.0,.5,0))
    elif f<1714:
        _select(ctx,['official','sprinter']+['runner'+str(i) for i in range(5)]);_props(ctx,'blocks','clock','gun','smoke');_camera(ctx,(-3.1,-7.1,1.10),(-.3,14,3.0),lens=31,focus=10.,fstop=16.)
        _race_actors(ctx,1693,wide=True)
        for i in range(5):ctx['rigs']['runner'+str(i)]['root'].location+=Vector((.65,2.5,0))
        ctx['props']['blocks']['root'].location=(.65,2.5,0)
        _pose(ctx,'official',{'root':(-5.,.2,0),'scale':.9,'left_hand':(.17,-.04,2.75),'right_hand':(-.23,-.10,1.24),'mouth_open':.7})
        ctx['props']['gun']['root'].location=(-4.847,.164,2.619);ctx['props']['smoke']['root'].location=(-4.847,.182,2.90);ctx['props']['smoke']['root'].scale=(1.40,)*3
        _pose(ctx,'sprinter',{'root':(.85,6.+.025*(f-1693),0),'left_hand':(.34,-.28,1.55),'right_hand':(-.34,-.05,1.39),'mouth':'closed','left_foot':(.14,-.20,0),'right_foot':(-.14,.18,0)})
        ctx['props']['clock']['root'].location=(-4.35,2.5,0);ctx['props']['clock']['root'].scale=(.54,)*3;ctx['props']['clock']['root'].rotation_euler.z=.90
    elif f<1789:
        _select(ctx,['official']);_props(ctx,'clock','flag');_camera(ctx,(0,-5.9,2.0),(0,0,2.0),focus=6.,fstop=6.)
        phase=math.sin(t*math.pi*1.75);wrist=(1.08-.10*phase,-.02,1.92+.14*phase);pose={'root':(.85,0,0),'left_hand':wrist,'right_hand':(-.23,-.05,1.2),'left_elbow_pole':(.72,-.02,1.91),'head_yaw':-.14,'mouth_open':.5};_pose(ctx,'official',pose)
        flag=ctx['props']['flag']['root'];flag.location=Vector((.85,0,0))+Vector(wrist);flag.rotation_euler=(0,-.60+.22*phase,.05);flag.scale=(.70,)*3;ctx['props']['clock']['root'].location=(-1.52,.7,.32);ctx['props']['clock']['root'].scale=(.88,.88,.87)
    elif f<1857:
        _select(ctx,['sprinter','runner0','runner1','runner2','runner3','runner4']);_camera(ctx,(0,-6.2,1.70),(0,4,1.70),focus=C.mix(8.2,5.6,t),fstop=8.)
        for i,name in enumerate(['runner0','runner1','runner2','runner3','runner4']):
            x=(-1 if i%2==0 else 1)*(1.75 if i<2 else 1.3);y=.75 if i<2 else 4.+i*.5;_pose(ctx,name,{'root':(x,y,0),'yaw':(1.10 if x<0 else -1.10),'head_yaw':(.14 if x<0 else -.14),'left_hand':(.25,-.06,1.2),'right_hand':(-.25,-.06,1.2)})
        pose=_walk_pose(ctx['rigs']['sprinter'],f,(0,C.mix(2,-.7,t),0),-.041,34,0,.35);pose.update(left_hand=(.12,-.25,1.45),right_hand=(-.13,-.24,1.30),mouth='grin',mouth_open=.35,head_pitch=C.mix(0,.12,t));_pose(ctx,'sprinter',pose)
    elif f<1874:
        _select(ctx,['thrower','giant']);_camera(ctx,(0,-3.,2.10),(0,0,2.10),focus=3.,fstop=3.8)
        _pose(ctx,'thrower',{'root':(.28,0,0),'head_yaw':C.mix(.12,-.02,t),'head_pitch':.03,'mouth':'closed','neck_length':.045});_pose(ctx,'giant',{'root':(-1.2,.05,0),'mouth':'closed'})
    elif f<1919:
        _select(ctx,['official','official2']);_props(ctx,'javelin','javelin_gate');_camera(ctx,(0,-9.1,C.mix(3.6,1.0,C.smooth(t))),(0,6,C.mix(4.1,.8,C.smooth(t))),lens=40,focus=12.,fstop=12.)
        _pose(ctx,'official',{'root':(-1.9,5,0),'left_hand':(.25,-.1,1.2),'right_hand':(-.23,-.12,1.2),'head_pitch':-.3*(1-t)});_pose(ctx,'official2',{'root':(1.1,5,0),'left_hand':(.25,-.1,1.2),'right_hand':(-.23,-.12,1.2),'head_pitch':-.3*(1-t)})
        jav=ctx['props']['javelin']['root'];jav.location=(C.mix(-2.5,1.7,t),C.mix(15,0,t),C.mix(10,.03,t)-2.0*math.sin(math.pi*t));direction=Vector((.18,-.5,-1));H.orient_z(jav,direction)
    elif f<1956:
        _select(ctx,['official']);_props(ctx,'javelin','reel');_camera(ctx,(0,-10.2,1.0),(0,4,1.2),lens=40,focus=12.,fstop=8.)
        root=(C.mix(2.7,.3,t),2.,0);pose=_walk_pose(ctx['rigs']['official'],f,root,-.07,30);pose.update(yaw=math.pi*.40,left_hand=(.26,-.21,1.42),right_hand=(-.25,-.2,1.4));_pose(ctx,'official',pose)
        jav=ctx['props']['javelin']['root'];jav.location=(-1.5,1.0,.03);H.orient_z(jav,(.55,.10,1));reel=ctx['props']['reel']['root'];reel.location=Vector(root)+Vector((.3,-.20,1.45));reel.rotation_euler=(0,0,0);reel.scale=(.85,)*3
    elif f<1969:
        _select(ctx,['official']);_props(ctx,'reel','javelin');_camera(ctx,(0,-3.8,1.88),(0,0,1.88),focus=3.8,fstop=4.)
        _pose(ctx,'official',{'root':(.10,0,0),'left_hand':(.28,-.26,1.62),'right_hand':(-.10,-.28,1.38),'left_elbow_pole':(.60,-.10,1.72),'right_elbow_pole':(-.50,-.1,1.58),'mouth_open':C.mix(.6,2.4,C.smooth(t))})
        reel=ctx['props']['reel']['root'];reel.location=(.25,-.28,1.53);reel.scale=(.80,)*3;reel.rotation_euler=(0,0,C.mix(0,.16,t));jav=ctx['props']['javelin']['root'];jav.location=(-1.05,-1.3,1.98);H.orient_z(jav,(.60,0,.80))
    elif f<1981:
        _select(ctx,['hero']);_camera(ctx,(0,-4.1,1.26),(.10,0,1.26),focus=3.56,fstop=4.)
        _pose(ctx,'hero',{'root':(.15,0,0),'yaw':.48,'hip_bob':-.10,'torso_pitch':.68,'head_pitch':-.68,'head_tilt':-.12,'left_foot':(.15,.04,0),'right_foot':(-.15,.14,0),'left_hand':(.20,-.24,.60),'right_hand':(-.20,-.24,.60),'mouth':'O','blink':.25})
    elif f<1998:
        _select(ctx,['tall','crowd4']);_camera(ctx,(.30,-2.1,C.mix(1.20,2.05,t)),(.30,0,C.mix(1.20,2.05,t)),focus=2.1,fstop=4.)
        _pose(ctx,'tall',{'root':(.30,0,0),'left_hand':(.32,-.08,1.32),'right_hand':(-.32,-.08,1.32),'mouth':'closed'});_pose(ctx,'crowd4',{'root':(-1.2,5,0)})
    elif f<2042:
        _select(ctx,['tall','runner0','runner1','runner2','runner3']);_props(ctx,'frame','loose_shoe');ctx['props']['frame']['root'].location=(-.75,0,0);_exercise_sitters(ctx,f)
        if f<2023:
            progress=C.smooth((f-1998)/24);_camera(ctx,(C.mix(3.4,1.5,progress),-C.mix(5.7,2.7,progress),C.mix(1.45,2.72,progress)),(C.mix(-.5,.20,progress),0,C.mix(1.45,2.72,progress)),focus=C.mix(6.5,3.0,progress),fstop=7.)
        else:
            cam=_camera(ctx,(.2,-9.2,1.90),(.2,0,1.90),lens=45.,focus=9.2,fstop=7.)
            cam.rotation_euler=(cam.rotation_euler.to_quaternion()@Quaternion((0,0,1),-.08)).to_euler()
        lift=.162;pose={'root':(.25,0,lift),'right_hand':(-.205,-.015,3.64-lift),'left_hand':(.45,-.06,1.22),'left_elbow_pole':(.50,-.03,1.90),'right_hand_mode':'grip','right_elbow_pole':(-.205,-.015,3.1),'mouth':'closed','left_foot':(.13,.48,.58 if f<2023 else .30),'right_foot':(-.14,.52,.64 if f<2023 else .35),'left_knee_pole':(.16,-.50,.75),'right_knee_pole':(-.17,-.50,.75),'hip_bob':-.04}
        if f>=2028:pose['left_hand']=(.13,-.22,2.22);pose['left_hand_mode']='open'
        _pose(ctx,'tall',pose)
        C.set_tall_exercise_costume(ctx['rigs']['tall'],f>=2023)
        slipper=ctx['props']['loose_shoe']['root'];H.set_visible(slipper,f>=2028);fall=C.clamp((f-2028)/9);slipper.location=(.02,-.25,C.mix(.33,.02,fall*fall));slipper.rotation_euler=(.20*(1-fall),0,.32)
        cable=ctx['props']['frame']['cable'].data.splines[0].bezier_points
        for point,z in zip(cable,(3.65,3.30-.03*math.sin(f*.18),3.20-.03*math.sin(f*.18),3.65)):point.co.z=z;point.handle_left_type='AUTO';point.handle_right_type='AUTO'
    elif f<2063:
        _select(ctx,['giant']);_camera(ctx,(.15,-4.6,1.87),(.1,0,1.87),focus=4.6,fstop=6.)
        pose={'root':(0,0,0),'left_hand':(.56,-.04,1.24),'right_hand':(-.56,-.04,1.24),'mouth':'O','mouth_open':.9,'hair_height':.88}
        if t>.25:pose['right_hand']=(-.12,-.20,C.mix(1.4,2.73,C.smooth((t-.25)/.75)));pose['right_elbow_pole']=(-.65,-.04,2.39)
        _pose(ctx,'giant',pose)
    elif f<2089:
        _select(ctx,['giant']);_props(ctx,'bar','chips');_camera(ctx,(.05,-8.1,.35),(.05,0,1.92),focus=8.1,fstop=9.)
        _lift(ctx,f,height=C.mix(2.55,3.21,C.smooth(t)))
    elif f<2139:
        _select(ctx,['giant']);_props(ctx,'rank','bar','birds');_camera(ctx,(0,-9.2,3.20),(0,6,3.20),focus=15.2,fstop=9.)
        ctx['props']['rank']['root'].location=(0,6.7,4.12);ctx['props']['rank']['root'].scale=(1,1,.88);root=(0,6,0)
        if f<2092:_lift(ctx,f,root,3.21)
        else:
            drop=C.clamp((f-2092)/12);height=C.mix(3.21,.39,drop*drop);height+=.07*abs(math.sin((f-2104)*.7))*math.exp(-max(0,f-2104)/8) if f>=2104 else 0;_bar_straight(ctx,root,height)
            _pose(ctx,'giant',{'root':root,'left_hand':(.99,-.03,2.0),'right_hand':(-.99,-.03,2.0),'hand_mode':'open','mouth':'laugh','laugh_open':.8,'hair_height':.88,'torso_scale_z':.80,'leg_extension':.20,'shorts_fraction':.46,'head_offset':(0,0,-.08)})
        pigeons=ctx['props']['birds'];pigeons['root'].location=(0,5.7,0)
        for i,bird in enumerate(pigeons['birds']):
            age=max(0,f-2103-i%3)/30.;side=-1 if i<3 else 1
            bird['root'].location=((-1.90,-1.30,-.42,1.15,1.90,2.50)[i]+side*age*(1.1+.14*i),-.28+.05*(i%2)+age*.6,age*(2.3+.10*i));bird['root'].rotation_euler=(0,-.13 if age else 0,0 if side>0 else math.pi)
            for j,wing in enumerate(bird['wings']):wing.rotation_euler.x=(-1 if j==0 else 1)*(1.05*math.sin(age*30+i) if age else .02)
        for row in ctx['props']['rank']['rows']:
            u=C.smooth((f-2091-row['row']*4-(0 if row['side']<0 else 2))/5);row['root'].rotation_euler.x=math.pi*u;H.set_visible(row['old'],u<.5);H.set_visible(row['giant'],u>=.5)
    elif f<2207:
        _select(ctx,['giant','tall','thrower','sprinter']);_group(ctx,f,0,False,arms=f>=2174)
        u=C.smooth((f-2139)/50);_camera(ctx,(0,C.mix(-4.6,-6.9,u),C.mix(3.5,1.4,u)),(0,C.mix(-.8,0,u),C.mix(-.7,1.75,u)),lens=40,focus=C.mix(5.3,7.,u),fstop=8.)
    elif f<2265:
        _select(ctx,['giant','tall','thrower','sprinter']);_group(ctx,f,0,False,arms=f<2220);_camera(ctx,(-.46,-3.9,2.02),(-.46,0,2.02),focus=3.9,fstop=5.)
        pose={'root':(-.65,0,0),'mouth':'laugh','laugh_open':.65+.45*math.sin(f*.17)**2,'laugh_width':1.2,'head_yaw':.12*math.sin(t*math.tau),'head_tilt':C.mix(0,-.18,t),'hair_height':.88}
        if f<2220:pose.update(left_hand=(1.02,-.05,2.1),right_hand=(-1.02,-.05,2.1),hand_mode='open')
        _pose(ctx,'giant',pose)
    elif f<2323:
        _select(ctx,['giant','tall','hero']);_props(ctx,'finals');_camera(ctx,(0,-5.9,2.10),(0,0,2.10),focus=4.3,fstop=5.)
        _pose(ctx,'hero',{'root':(-.60,-3.4,0),'yaw':math.pi,'hip_bob':-.10,'torso_pitch':.20,'mouth':'O'})
        _pose(ctx,'tall',{'root':(1.45,1.3,0),'yaw':-.3,'mouth':'closed'})
        hand=(.48,-1.10,1.05) if f<2310 else (.18,-1.35,.9)
        _pose(ctx,'giant',{'root':(.97,-.7,0),'yaw':-.30,'hip_bob':-.05,'torso_pitch':.85,'head_pitch':-.35,'head_yaw':.10,'left_hand':hand,'right_hand':(-.49,-.85,1.0),'mouth':'laugh','laugh_open':.55+.20*math.sin(f*.3),'hair_height':.88})
        final=ctx['props']['finals'];final['root'].location=(-.75,.75,.33);H.set_visible(final['days'],f>=2289)
    elif f<2344:
        _select(ctx,[]);_camera(ctx,(0,-5,1.5),(0,0,1.5),focus=.76,fstop=5.6)
        for drawing in ctx['insert']['drawings']:H.set_visible(drawing.root,True)
        hero=ctx['insert']['hero'];hand=ctx['insert']['hand'];hero.root.location.x=-20*hero.unit*C.smooth(t);hero.root.location.y=0
        reach=-48*math.sin(math.pi*C.clamp(t/.46)) if t<.46 else C.mix(0,62,C.smooth((t-.46)/.54))
        hand.root.location.x=reach*hand.unit;hand.root.location.y=40*hand.unit*C.smooth(t)
        ctx['metadata']['cuff_tap_contact_source_frame']=2327
    else:
        _select(ctx,['hero','giant','tall','sprinter','thrower']);_props(ctx,'finals')
        _pose(ctx,'hero',{'root':(-1.65,-.8,0),'hip_bob':.08,'torso_pitch':.90,'head_pitch':-.85,'yaw':1.0,'left_hand':(.2,-.35,.40),'right_hand':(-.2,-.35,.40),'mouth':'O' if f<2378 else 'closed'})
        # The source continues through2392: camera pushes into the hero while
        # the rivals turn and walk away. 2370 is not a cut or a held endpoint.
        bpy.context.view_layer.update();anchor=ctx['rigs']['hero']['head_control'].matrix_world.translation
        headmarks=[(2344,234.,334.,82.),(2369,265.,300.,115.),(2392,304.,270.,144.)]
        for first,last in zip(headmarks,headmarks[1:]):
            if first[0]<=f<=last[0]:
                u=(f-first[0])/(last[0]-first[0]);hx,hy,rad=[C.mix(x,y,u) for x,y in zip(first[1:],last[1:])];break
        focal=1152.;depth=.310*focal/rad
        eye=(anchor.x-(hx-480)*depth/focal,anchor.y-depth,anchor.z+(hy-270)*depth/focal)
        _camera(ctx,eye,(eye[0],eye[1]+5,eye[2]),focus=depth,fstop=4.5)
        turn=C.smooth((f-2344)/25);late=C.smooth((f-2369)/23);scale=C.mix(1.,.90,late)
        giantroot=(C.mix(.40,.70,turn),C.mix(-.40,3.0,t),0)
        pose=_walk_pose(ctx['rigs']['giant'],f,giantroot,(3.4/48)/scale,24,3,.8,yaw=C.mix(-2.0,-math.pi,turn))
        pose.update(scale=scale,torso_pitch=.28*(1-turn),head_yaw=-.12*(1-turn),mouth='grin',hair_height=.88,hip_bob=-.025)
        _pose(ctx,'giant',pose)
        for i,(name,root) in enumerate([('tall',(-.77,4.1+2.2*t,0)),('sprinter',(2.0,3.5+2.4*t,0)),('thrower',(2.8,4.0+2.4*t,0))]):
            pose=_walk_pose(ctx['rigs'][name],f,root,(2.2 if name=='tall' else 2.4)/48,30,i*7,.7,yaw=math.pi);pose.update(mouth='closed');_pose(ctx,name,pose)
        ctx['props']['finals']['root'].location=(3.3,4,.1);H.set_visible(ctx['props']['finals']['days'],True)
        ctx['metadata']['source_head_camera_targets']={'hero_center_px_960':[hx,hy],'hero_radius_px_960':rad,'next_actual_cut':2393}
    if 2063<=f<2089:
        H.set_visible(ctx['props']['chips']['root'],True)
        for i,item in enumerate(ctx['chips']):
            age=(f-2063)/30.;item['object'].location=Vector(((-.57 if i%2 else .57),0,C.mix(2.55,3.21,C.smooth((f-2063)/25))))+item['velocity']*age*.3;item['object'].scale=(max(.1,1-age*.65),)*3
    # Props whose previous orientation came from another camera cut are reset
    # at their owning shot; evaluated transforms never depend on render order.
    bpy.context.view_layer.update();return ctx['metadata']


def bake(ctx,blender_frame):
    frame=int(blender_frame)
    for rig in ctx['rigs'].values():capture_pose(rig,frame,visibility_immediate=False)
    objects={o.name:o for o in ctx['objects']}
    states={name:{'location':tuple(o.location),'rotation_mode':o.rotation_mode,'rotation_euler':tuple(o.rotation_euler),'rotation_quaternion':tuple(o.rotation_quaternion),'scale':tuple(o.scale),'hide_render':o.hide_render,'hide_viewport':o.hide_viewport} for name,o in objects.items()}
    curves={}
    for object_name in (ctx['bar']['bar'].name,ctx['props']['frame']['cable'].name):
        obj=bpy.data.objects[object_name];curves[object_name]=[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right)) for p in obj.data.splines[0].bezier_points]
    ctx['extra_cache'][frame]={'objects':states,'curves':curves,'camera':(ctx['camera'].data.lens,ctx['camera'].data.dof.focus_distance,ctx['camera'].data.dof.aperture_fstop),'flash_mode':ctx['flash_mode']}
    ctx['baked_frames'].append(frame-1)
    return {'source_frame':frame-1,'rigs':len(ctx['rigs']),'subshot':ctx['metadata']['subshot'],'hand_bar_contacts':ctx['metadata'].get('hand_bar_contacts',0)}


def finalize(ctx):
    cache=sorted(ctx['extra_cache'].items());stats={'extra':sparse_object_keys({f:s['objects'] for f,s in cache}),'rigs':{}}
    for name,rig in ctx['rigs'].items():finalize_bake(rig);stats['rigs'][name]=rig['bake_stats']
    for object_name in (ctx['bar']['bar'].name,ctx['props']['frame']['cable'].name):
        obj=bpy.data.objects[object_name]
        for index,bp in enumerate(obj.data.splines[0].bezier_points):
            bp.handle_left_type='FREE';bp.handle_right_type='FREE'
            for channel,path in enumerate(('co','handle_left','handle_right')):keyframe_samples(bp,path,[(f,s['curves'][object_name][index][channel]) for f,s in cache])
    for index,(target,path) in enumerate([(ctx['camera'].data,'lens'),(ctx['camera'].data.dof,'focus_distance'),(ctx['camera'].data.dof,'aperture_fstop')]):keyframe_samples(target,path,[(f,s['camera'][index]) for f,s in cache])
    for control in ctx['flash_controls']:
        keyframe_samples(control['factor'],'default_value',[(f,1. if s['flash_mode'] else 0.) for f,s in cache])
        for index,element in enumerate(control['elements']):
            keyframe_samples(element,'color',[(f,H.rgba((('#f6e9c4','#171323') if s['flash_mode']==2 else ('#171323','#f6e9c4'))[index])) for f,s in cache])
    ctx['extra_cache'].clear();ctx['bake_stats']=stats;return ctx
