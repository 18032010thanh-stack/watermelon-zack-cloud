"""Hero recollection return and the marshal's podium invitation,18919..18994.

The academy, podium, rivals and foreground characters are authored Blender
geometry. The short blink and arm invitation are editable native animation.
"""
import math,random
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.environment_helpers import Batch,Lines,material,empty,collection
from assets.environments import palette,_school,_sky
from assets.characters import build_hero,pose_hero,bake_pose,finalize_bake
from assets.rivals import build_giant,pose_giant,build_tall,build_thrower,build_sprinter,pose_athlete,_hand,hand_pose
from assets.bake_helpers import keyframe_samples,capture_pose
from shots import train,train_props as P,train_entry
from shots.cloud_curves import build_reaction_cloud
from shots.train_audience import person

SUPPORTED_RANGES=((18919,18995),)
def show_rig(rig,on):
    for obj in rig['objects']:
        value=rig['base_visibility'][obj.name] if on else True
        obj.hide_render=value;obj.hide_viewport=value

def close_palette(hero):
    """Shot-local palette, with native keyable shader colors at the cut."""
    copies={};controls=[]
    for obj in hero['objects']:
        if obj.type!='MESH':continue
        for slot,original in enumerate(list(obj.data.materials)):
            if original is None:continue
            targets=None
            if original.name.startswith('Hero porcelain white'):targets=('#999bb4','#78758f')
            elif original.name.startswith('Tank ochre yellow'):targets=('#9a824d','#766039')
            elif original.name.startswith(('Tank highlights','Tank broad golden highlight')):targets=('#927c49','#927c49')
            elif original.name.startswith('Tank narrow neck fold'):targets=('#71603d','#71603d')
            elif original.name.startswith('Hero anatomy contour'):targets=('#66667e','#66667e')
            elif original.name.startswith('Lavender accents'):targets=('#797891','#797891')
            elif original.name.startswith(('Tank neck shadow','Tank dark')):targets=('#74603c','#74603c')
            if targets is None:continue
            if original.name not in copies:
                copied=original.copy();copied.name=original.name+' award shot palette';copies[original.name]=copied
                bright=H.rgba(targets[0]);dark=H.rgba(targets[1])
                for node in copied.node_tree.nodes:
                    if node.bl_idname=='ShaderNodeValToRGB':
                        for element in node.color_ramp.elements:
                            base=tuple(element.color);weight=max(0,min(1,(sum(base[:3])/3-.38)/.50));value=tuple(dark[k]*(1-weight)+bright[k]*weight for k in range(3))+(base[3],)
                            if original.name.startswith('Hero porcelain white'):
                                wb=H.rgba('#dddce7');wd=H.rgba('#9e99b3');base=tuple(wd[k]*(1-weight)+wb[k]*weight for k in range(3))+(base[3],)
                            controls.append((element,'color',base,value))
                    elif node.bl_idname=='ShaderNodeEmission' and not node.inputs['Color'].is_linked:
                        inp=node.inputs['Color'];controls.append((inp,'default_value',tuple(inp.default_value),bright))
            obj.data.materials[slot]=copies[original.name]
    return controls

def build_scene():
    coll=collection('TRAIN_AWARDS');root=empty('Award field environment',coll)
    hero=build_hero('Award hero');train._harness(hero)
    for obj in hero['root'].children_recursive:
        if obj.name.startswith(('Harness waist belt','Long pink training sash','Short gold training sash')):obj.hide_render=True;obj.hide_viewport=True
    wrap=H.material('Award burgundy waist wrap','#4c2944','#30213a');rim=H.material('Award pink waist seam','#805273')
    vertices=[];faces=[]
    for z in (.756,.820):
        for i in range(64):
            angle=i*math.tau/64;vertices.append((.239*math.cos(angle),.155*math.sin(angle),z))
    for i in range(64):faces.append((i,(i+1)%64,(i+1)%64+64,i+64))
    H.mesh_object('Award cloth waist wrap',vertices,faces,wrap,hero['body'])
    for z in (.766,.805):H.stroke('Award waist wrap seam',[(.241*math.cos(i*math.tau/64),.157*math.sin(i*math.tau/64),z) for i in range(64)],rim,hero['body'],.004,True)
    brow=H.empty('Award hero determined brow',hero['head_control']);brows=[]
    for side in (-1,1):
        control=H.empty('Award brow pivot '+str(side),brow,(side*.11,0,.110));brows.append((side,control))
        pts=[]
        for x,z in ((side*.145,.125),(side*.075,.094)):
            y=-.283*math.sqrt(max(.05,1-(x/.303)**2-(z/.303)**2))-.015;pts.append((x-side*.11,y,z-.110))
        H.stroke('Award focused brow',pts,H.material('Award brow ink','#292431'),control,.006)
    blink_root=H.empty('Award fully closed eyelids',hero['head_control'])
    for side in (-1,1):
        pts=[]
        for x,z in ((side*.16,.024),(side*.12,.013),(side*.08,.024)):
            y=-.283*math.sqrt(max(.05,1-(x/.303)**2-(z/.303)**2))-.015;pts.append((x,y,z))
        H.stroke('Award closed eyelid arc',pts,H.material('Award brow ink','#292431'),blink_root,.0045)
    H.set_visible(blink_root,False)
    for obj in hero['head_control'].children_recursive:
        if obj.name.startswith(('Tired eyebrow','Pink cheek','Sweat drop')):obj.hide_render=True
    hero['objects']=[hero['root'],*hero['root'].children_recursive]
    grade=close_palette(hero)
    giant=build_giant('Award podium giant');official=P.official('Award red cap marshal')
    marshal_hand=_hand(official['hands']['right'].parent,'Award marshal open invitation hand',H.material('Award invitation hand skin','#d8c8b2','#a4a1a9'),.78)
    official['objects']=[official['root'],*official['root'].children_recursive]
    rivals={'tall':build_tall('Award tall rival'),'thrower':build_thrower('Award thrower rival'),'sprinter':build_sprinter('Award sprinter rival')}
    rigs=[hero,giant,official,*rivals.values()]
    for rig in rigs:rig['base_visibility']={obj.name:obj.hide_render for obj in rig['objects']}
    sky=_sky(coll,root,('#63add5','#267cb9'))
    for node in sky.data.materials[0].node_tree.nodes:
        if node.bl_idname=='ShaderNodeValToRGB' and abs(node.color_ramp.elements[0].position-.43)<1e-4:node.color_ramp.elements[1].color=(0,0,0,1)
        elif node.bl_idname=='ShaderNodeValToRGB':
            for element,color in zip(node.color_ramp.elements,('#bdc6ca','#a5b7c4')):grade.append((element,'color',tuple(element.color),H.rgba(color)))
    ground=Batch('Award grass and running track',coll,root)
    grass=material('Award grass green','#65a13c');gshadow=material('Award grass dark','#4c822d');line=material('Award field pale lines','#d8d9b4')
    for node in grass.node_tree.nodes:
        if node.bl_idname=='ShaderNodeEmission' and not node.inputs['Color'].is_linked:grade.append((node.inputs['Color'],'default_value',tuple(node.inputs['Color'].default_value),H.rgba('#7e9e4a')))
    ground.box((0,20,-.10),(85,100,.16),grass)
    for x in (-22,22):ground.box((x,20,-.01),(7,100,.055),material('Award red track','#a45246'))
    for x in (-18.0,18.0):ground.box((x,20,.025),(.06,100,.009),line)
    ground.box((0,20,.027),(.06,100,.009),line)
    for y in (4,20,36):ground.box((0,y,.027),(36,.06,.009),line)
    ground.finish()
    school=empty('Return close long academy wing',coll,root)
    b=Batch('Award soft focus academy wing geometry',coll,school)
    wall_close=material('Award close academy muted brick','#999097');window_close=material('Award close academy blue glass','#72788e');trim_close=material('Award close academy pale stone','#b1adb0')
    b.box((25,57,5.1),(72,5,8.2),wall_close)
    b.box((25,54.4,9.25),(72.5,.25,.22),trim_close)
    b.box((25,54.4,1.12),(72.5,.25,.24),trim_close)
    b.box((25,54.7,.25),(73,.25,1.6),grass)
    for x in range(-10,62,4):
        b.box((x,54.35,3.9),(.72,.20,3.2),window_close)
        b.box((x,54.32,7.4),(.58,.22,.85),window_close)
    b.finish()
    podium=empty('Award blue gold podium and wall',coll,root);podium.location.x=-.55;b=Batch('Award podium native geometry',coll,podium)
    blue=material('Award podium blue','#29588e');gold=material('Award podium gold','#edca2b');cream=material('Award podium cream face','#e6d6bb');ink=material('Award podium outline','#354258')
    for x,width,height in [(0,2.2,.72),(-2.13,2.0,.45),(2.18,2.08,.30)]:
        b.box((x,8,height/2),(width,2.0,height),blue,ink);b.box((x,8,height+.025),(width,.0+2.0,.05),gold)
        b.box((x,6.99,height*.50),(width-.22,.025,max(.12,height-.18)),cream)
    for i in range(3):
        y=6.55+i*.27;h=.18+i*.18;b.box((-.25,y,h/2),(.90,.31,h),cream,blue)
    wall=material('Award tiled stadium wall','#d8cbb6');joint=material('Award tiled mortar','#b2a798')
    b.box((0,25,1.70),(64,.4,3.4),wall)
    for yrow in range(7):
        z=.25+yrow*.5;b.box((0,24.79,z),(64,.02,.018),joint)
        for x in range(-31,32,3):b.box((x+(1.5 if yrow%2 else 0),24.78,z+.25),(.018,.02,.49),joint)
    for x in (-9,14):
        b.cylinder((x,20,0),(x,20,8),.045,joint,10);b.box((x+.55,20,7.25),(1.1,.06,.75),cream)
        for k in range(6):b.box((x+.10+k*.18,19.96,7.25),(.018,.02,.75),joint)
    b.finish()
    board=P.scoreboard(coll);board['root'].parent=podium;board['root'].location=(9.2,19,5.2);board['root'].scale=(1.30,)*3;P.counter(board,12)
    cloud=empty('Award cloud group',coll,root);cloud.location=(-14.0,0,-.30);build_reaction_cloud(coll,cloud)
    far=empty('Award left grandstand',coll,root);b=Batch('Award distant spectators',coll,far);l=Lines('Award distant spectator contours',coll)
    rng=random.Random(18953);pants=material('Award far trousers','#536279');seat=material('Award stand concrete','#a3a6ae')
    shirts=[material('Award far shirt '+str(i),c) for i,c in enumerate(('#c7d1c3','#69a197','#b66f79','#68869e','#dbc7a3'))]
    skins=[material('Award far skin '+str(i),c) for i,c in enumerate(('#dbc2a8','#b5917e','#e1c6af'))]
    hair=material('Award far hair','#4b4247')
    for row in range(12):
        x=-9-row*.72;z=.45+row*.54;b.box((x,17,z-.15),(.8,30,.3),seat)
        for col in range(33):person(b,l,x,2.5+col*.9,z,.72+rng.random()*.15,rng,shirts[(row*3+col)%5],skins[(row+col)%3],hair,pants,row*33+col)
    b.finish()
    for obj in l.finish():obj.parent=far
    camera=bpy.data.objects.new('Award matched camera',bpy.data.cameras.new('Award matched camera'));coll.objects.link(camera);camera.data.sensor_width=36;camera.data.sensor_fit='HORIZONTAL';camera.data.clip_start=.02;camera.data.clip_end=1000
    # A native transparent layer reproduces the brief return from memory.
    fade=H.mesh_object('Memory return white veil',[(-2,-2,-1),(2,-2,-1),(2,2,-1),(-2,2,-1)],[(0,1,2,3)],H.material('Memory return white','#e8eaf2'),camera)
    mat=fade.data.materials[0];n=mat.node_tree.nodes;links=mat.node_tree.links;em=next(v for v in n if v.bl_idname=='ShaderNodeEmission');out=next(v for v in n if v.bl_idname=='ShaderNodeOutputMaterial');clear=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=0.;links.new(clear.outputs[0],mix.inputs[1]);links.new(em.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],out.inputs[0])
    props={'objects':[root,*root.children_recursive,camera,fade],'deform_meshes':[],'pose_cache':{}}
    ctx={'root':root,'hero':hero,'giant':giant,'official':official,'marshal_hand':marshal_hand,'rivals':rivals,'rigs':rigs,'camera':camera,'school':school,'podium':podium,'cloud':cloud,'far':far,'board':board,'fade':mix.inputs[0],'brows':brows,'blink_root':blink_root,'grade':grade,'props':props,'camera_cache':{},'supported_ranges':SUPPORTED_RANGES}
    evaluate(ctx,18919);return ctx

def evaluate(ctx,frame):
    f=int(frame)
    if not 18919<=f<18995:raise ValueError('Outside the hero and podium invitation cuts')
    close=f<18953;hero=ctx['hero'];cam=ctx['camera'];show_rig(hero,True)
    for rig in ctx['rigs'][1:]:show_rig(rig,not close)
    H.set_visible(ctx['school'],close);H.set_visible(ctx['podium'],not close);H.set_visible(ctx['cloud'],not close);H.set_visible(ctx['far'],not close)
    for target,field,base,value in ctx['grade']:setattr(target,field,value if close else base)
    H.set_visible(ctx['blink_root'],False)
    if close:
        blink=1. if 18925<=f<=18931 else .45 if f in (18924,18932) else 0.;relax=train.ease((f-18934)/4);step=train.ease((f-18942)/10)
        pose_hero(hero,dict(root=(.12*step,-.12*step,-.098*step),yaw=.14+.06*step,scale=1+.045*step,mouth='closed',blink=blink,eye_tilt=.15*(1-relax),eye_squint=.90,left_hand=(.30,-.01,.70),right_hand=(-.30,-.01,.70)))
        for side,control in ctx['brows']:control.rotation_euler.y=side*.417*relax
        if blink>.9:H.set_visible(hero['features']['eyes'],False);H.set_visible(ctx['blink_root'],True)
        train.aim(cam,(-1.65,-4.25,1.20),(.30,0,1.36),64)
        cam.data.dof.use_dof=True;cam.data.dof.focus_distance=4.66;cam.data.dof.aperture_fstop=2.4
        ctx['fade'].default_value=0.
    else:
        t=f-18953;u=train.ease((t-5)/19)
        for side,control in ctx['brows']:control.rotation_euler.y=0.
        pose_hero(hero,dict(root=(-1.31,-8.5,0),yaw=math.pi,scale=1.30,mouth='closed',left_hand=(.32,-.01,.78),right_hand=(-.32,-.01,.78)))
        pose_giant(ctx['giant'],dict(root=(-.55,8,.75),expression='neutral',left_hand=(.56,-.04,1.28),right_hand=(-.56,-.04,1.28),hair_height=.70,head_scale=(.93,1,1)))
        for name,root in [('sprinter',(-2.90,8,.48)),('tall',(-1.91,6.9,0)),('thrower',(1.68,8,.33))]:pose_athlete(ctx['rivals'][name],dict(root=root,expression='neutral',mouth_open=0,scale=.89 if name=='tall' else 1.0))
        pose=dict(root=(1.12+.11*u,-7.7-.9*u,0),yaw=-.55+.20*u,scale=1.22+.08*u,costume='red',left_hand=(.28,-.03,1.10),right_hand=tuple(Vector((-.26,-.05,1.05)).lerp(Vector((-.85,-.15,1.16)),u)))
        P.pose_official(ctx['official'],pose)
        hand=ctx['marshal_hand'];old=ctx['official']['hands']['right'];hand['root'].location=old.location;hand['root'].rotation_euler=old.rotation_euler
        hand['root'].rotation_euler.z+=math.pi*.5*u;hand_pose(hand,'open' if u>.25 else 'relaxed');H.set_visible(old,False);H.set_visible(hand['root'],True)
        train.aim(cam,(0,-14.5,2.60),(0,8,2.40),48)
        cam.data.dof.use_dof=False;cam.data.dof.focus_distance=4.66;cam.data.dof.aperture_fstop=2.4;ctx['fade'].default_value=0.
        P.counter(ctx['board'],12)
    train_entry.hide_harness(hero)
    skin=hero['features']['head'].data.materials[0]
    for node in skin.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='DOT_PRODUCT':node.inputs[1].default_value=Vector((.50,.40,-1)).normalized()
    bpy.context.view_layer.update();return {'frame':f,'visual_approved':False,'cut':'hero_return' if close else 'marshal_invitation'}

def bake(ctx,frame):
    for rig in ctx['rigs']:capture_pose(rig,frame,visibility_immediate=False)
    capture_pose(ctx['props'],frame,visibility_immediate=False);c=ctx['camera'];d=c.data.dof
    ctx['camera_cache'][frame]=(c.data.lens,d.use_dof,d.focus_distance,d.aperture_fstop,ctx['fade'].default_value)
def finalize(ctx):
    for rig in ctx['rigs']:finalize_bake(rig)
    finalize_bake(ctx['props']);values=ctx['camera_cache'];cam=ctx['camera']
    for target,name,index in [(cam.data,'lens',0),(cam.data.dof,'use_dof',1),(cam.data.dof,'focus_distance',2),(cam.data.dof,'aperture_fstop',3),(ctx['fade'],'default_value',4)]:keyframe_samples(target,name,[(f,v[index]) for f,v in values.items()],interpolation='CONSTANT' if index==1 else 'LINEAR')
    for target,name,base,value in ctx['grade']:keyframe_samples(target,name,[(f,value if f-1<18953 else base) for f in values],interpolation='CONSTANT')
