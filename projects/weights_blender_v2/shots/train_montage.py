"""Source-indexed counter/reaction montage at frames18267..18472.

Cut boundaries were checked against adjacent decoded source frames. Number
changes and the passing wagon at18308 are events inside shots, not extra cuts.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.environment_helpers import Batch,material,empty
from assets.characters import pose_hero,bake_pose,finalize_bake
from assets.rivals import build_tall,build_thrower,build_sprinter,pose_athlete,pose_giant
from shots import train_props as P

CUTS=[18267,18277,18284,18291,18301,18315,18327,18339,18344,18352,18364,18384,18400,18415,18441,18473]

def aim(cam,location,target,lens):
    cam.location=location;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens

def build(coll):
    official=P.official()
    spectators=[P.spectator('Foreground white-shirt boy','#eee6d6','#9d6847','#314b79',True),
                P.spectator('Foreground green-shirt boy','#6b9a58','#ebd9c3','#d5c88c'),
                P.spectator('Foreground teal-shirt spectator','#438f82','#d3b296','#e1d9b6',skirt=True)]
    people={k:fn('Rail event '+k) for k,fn in [('tall',build_tall),('thrower',build_thrower),('sprinter',build_sprinter)]}
    for rig in people.values():rig['base_visibility']={o.name:o.hide_render for o in rig['objects']}
    board=P.scoreboard(coll);ranking=P.ranking(coll)
    backdrop=empty('Results board school wall layout',coll)
    b=Batch('Results facade brick window geometry',coll,backdrop)
    wall=material('Results facade old red','#873f50');white=material('Results window cream','#c7c1bb');glass=material('Results window blue','#405c80')
    b.box((0,2.5,3.4),(18,.25,8),wall)
    for x in (-6,-3,0,3,6):
        for z in (1.7,4.2,6.7):
            b.box((x,2.33,z),(1.10,.12,1.65),white);b.box((x,2.25,z),(.93,.08,1.46),glass)
            for dz in (-.27,.27):b.box((x,2.19,z+dz),(.96,.025,.035),white)
            b.box((x,2.18,z),(.035,.025,1.46),white)
    b.finish()
    landscape=empty('Counter shot opposite track layout',coll)
    b=Batch('Counter shot field and wall',coll,landscape)
    b.box((-16,15,.005),(20.4,160,.05),material('Counter red running track','#9f4f47'))
    b.box((-30,15,.03),(12,160,.06),material('Counter field green','#77a23c'))
    for x in (-6,-8,-10,-12,-14,-16,-18):b.box((x,15,.04),(.045,160,.008),white)
    b.box((-15,35,1.7),(30,.25,3.4),material('Counter tiled cream wall','#d3c6ae'))
    for z in (.6,1.2,1.8,2.4,3.0):b.box((-15,34.85,z),(30,.018,.018),material('Counter wall joints','#b7ac97'))
    for x in range(-29,0):b.box((x,34.84,1.7),(.015,.018,3.4),material('Counter wall joints','#b7ac97'))
    for j in range(16):b.box((-4,9,j*.45),(.13,.13,.45),white if j%2 else material('Counter pole navy','#2b528d'))
    b.finish()
    confetti=P.confetti(coll)
    belt=empty('Released harness belt near feet',coll)
    leather=H.material('Dropped harness leather','#986241','#674239')
    points=[(.32*math.cos(i*math.tau/32),.10*math.sin(i*math.tau/32),.02+.018*math.sin(i*math.tau/16)) for i in range(32)]
    H.stroke('Dropped harness curved band',points,leather,belt,.035,True)
    H.box('Dropped harness buckle',(.30,0,.035),(.08,.075,.025),H.material('Dropped harness buckle metal','#bfc0c6'),belt,.005,.002)
    return {'board':board,'ranking':ranking,'backdrop':backdrop,'landscape':landscape,'official':official,'spectators':spectators,
            'people':people,'confetti':confetti,'belt':belt,
            'roots':[board['root'],ranking,backdrop,landscape,confetti[0],belt]}

def hide_rig(rig):
    for obj in rig['objects']:obj.hide_render=True;obj.hide_viewport=True

def show_person(rig,pose):
    for obj in rig['objects']:
        obj.hide_render=rig['base_visibility'][obj.name];obj.hide_viewport=obj.hide_render
    pose_athlete(rig,pose)

def reset(ctx):
    m=ctx['montage']
    for root in m['roots']:H.set_visible(root,False)
    hide_rig(m['official'])
    for rig in m['spectators']:hide_rig(rig)
    for rig in m['people'].values():hide_rig(rig)
    ctx['crowd'].location=(0,0,0);ctx['crowd'].rotation_euler=(0,0,0)
    board=m['board']['root'];board.location=(-14,28,4.6);board.rotation_euler=(0,0,0);board.scale=(1,1,1)

def show_board(m,value):
    H.set_visible(m['board']['root'],True);P.counter(m['board'],value)

def crowd_reaction(ctx,f):
    """Source foreground group, independent of the distant crowd mesh."""
    m=ctx['montage'];H.set_visible(ctx['field'],False)
    for index,(rig,y) in enumerate(zip(m['spectators'],(11.45,12.55,14.0))):
        root=(-2.8 if index<2 else -3.7,y,.04)
        settings=dict(root=root,scale=.98 if index<2 else .80,yaw=math.pi/2)
        if index==0:settings.update(left_hand=(.22,-.21,1.36),right_hand=(-.22,-.21,1.36))
        elif index==1:settings.update(left_hand=(.03,-.21,1.53+.025*math.sin((f-17828)*.18)),right_hand=(-.30,-.01,1.02))
        else:settings.update(left_hand=(.04,-.21,1.26),right_hand=(-.18,-.20,1.24))
        P.pose_spectator(rig,settings)
    aim(ctx['camera'],(2.2,12.35,1.72),(-3.5,12.35,1.48),48)
    ctx['camera'].data.dof.use_dof=True;ctx['camera'].data.dof.focus_distance=5.1;ctx['camera'].data.dof.aperture_fstop=2.4

def pose_walk(ctx,f,start,side_view=False):
    t=f-start;phase=t*math.tau/20
    def foot(side):
        cycle_start=math.floor((t+(10 if side<0 else 0))/20)*20-(10 if side<0 else 0)
        u=(t-cycle_start)/20;contact=-.055*cycle_start-.23
        if u>.58:
            v=(u-.58)/.42;contact=contact+(-1.10)*(v*v*(3-2*v))
            z=.055*math.sin(math.pi*v)
        else:z=0
        return (side*.13,contact+.055*t,z)
    pose_hero(ctx['hero'],dict(root=(0,-.055*t,.10),mouth='closed',hip_bob=.010*math.cos(phase*2),
        left_hand=(.275,-.01,.732),right_hand=(-.275,-.01,.732),left_foot=foot(1),right_foot=foot(-1)))

def stand_straight(hero):
    for side,label in ((1,'left'),(-1,'right')):
        hip=(side*.13,.015,.670);knee=(side*.13,.020,.455);end=(side*.13,.025,.252)
        H.update_tube(hero['legs'][label],hip,knee,end);hero['knee_details'][label].location=knee

def reaction_pair(ctx,f):
    m=ctx['montage'];cam=ctx['camera']
    pose_giant(ctx['giant'],dict(root=(13,5,.70),yaw=-.10,body_profile=None,
        left_hand=(.95,-.36,1.96),right_hand=(-.60,-.05,1.55),mouth_open=.10+.35*max(0,(f-18234)/5),expression='neutral'))
    show_person(m['people']['tall'],dict(root=(15.15,5.45,.05),head_pitch=.04,mouth_open=.32))
    aim(cam,(13.3,.60,2.35),(13.7,5,2.55),34)

def evaluate(ctx,f):
    m=ctx['montage'];cam=ctx['camera'];hero=ctx['hero'];train=ctx['train'];crowd=ctx['crowd']
    H.set_visible(ctx['reaction_set'],False);H.set_visible(ctx['root'],True)
    hide_rig(ctx['giant'])
    for obj in hero['objects']:obj.hide_render=True
    for link in ctx['chain']:H.set_visible(link,False)
    H.set_visible(m['landscape'],True)
    train.location.y=0
    if 18267<=f<18277 or 18284<=f<18291:
        value=(1 if f>=18274 else 0) if f<18277 else (3 if f>=18289 else 2)
        show_board(m,value);crowd.scale.x=-1
        train.location.y=-1.0*(f-18267)
        aim(cam,(-3.5,-2,.32),(-2.2,15,.60),28)
    elif 18277<=f<18284 or 18339<=f<18344:
        H.set_visible(m['landscape'],False);crowd.scale.x=1
        H.set_visible(train,False);H.set_visible(ctx['school'],False)
        crowd_reaction(ctx,f)
        if f>=18339:aim(cam,(1.0,12.52,1.75),(-2.8,12.52,1.72),65)
    elif 18291<=f<18301:
        H.set_visible(ctx['root'],False);H.set_visible(ctx['reaction_set'],True)
        pose_giant(ctx['giant'],dict(root=(13,5,.70),yaw=-.35,body_profile=None,expression='neutral',mouth_open=.18))
        # Restore only the pose-selected costume after the context-wide hide.
        for obj in ctx['giant']['objects']:
            if obj.name in ctx['giant']['base_visibility']:obj.hide_render=ctx['giant']['base_visibility'][obj.name]
        pose_giant(ctx['giant'],dict(root=(13,5,.70),yaw=-.35,body_profile=None,expression='neutral',mouth_open=.18))
        aim(cam,(13.4,.7,2.75),(13.1,5,2.85),42)
    elif 18301<=f<18315:
        for obj in hero['objects']:obj.hide_render=hero['base_visibility'][obj.name]
        pose_walk(ctx,f,18301)
        for link in ctx['chain']:H.set_visible(link,True)
        ctx['hero']['root'].rotation_euler.x=math.radians(10)
        train.location.y=-.055*(f-18301)
        board=m['board']['root'];board.location=(12,-24,4.6);board.rotation_euler.z=math.pi
        show_board(m,3 if f<18304 else 4 if f<18311 else 5)
        dy=-.055*(f-18301)
        aim(cam,(-2.4,2.8+dy,1.8),(0,-.2+dy,1.45),45)
    elif 18315<=f<18327:
        H.set_visible(m['landscape'],False);crowd.scale.x=1
        H.set_visible(train,False);H.set_visible(ctx['school'],False)
        P.pose_official(m['official'],dict(root=(-2,12,0),scale=1.1,yaw=math.pi/2))
        H.set_visible(ctx['field'],False)
        aim(cam,(2,12.4,1.75),(-2,12.4,1.65),48)
    elif 18327<=f<18339:
        show_board(m,min(9,5+(f-18327+1)//3));crowd.scale.x=-1
        train.location.y=-1.1*(f-18327)
        aim(cam,(-19,-12,10),(-10,35,2.2),28)
    elif 18344<=f<18352:
        H.set_visible(train,False);H.set_visible(crowd,False);H.set_visible(ctx['school'],False)
        show_board(m,11 if f<18346 else 12)
        aim(cam,(-14,17,4.25),(-14,28,4.6),43)
    elif 18352<=f<18364:
        H.set_visible(m['landscape'],False)
        H.set_visible(train,False);H.set_visible(ctx['school'],False)
        crowd.rotation_euler.z=-math.pi/2;crowd.location=(-9,18,0);crowd.scale.x=1
        for obj in ctx['giant']['objects']:obj.hide_render=ctx['giant']['base_visibility'][obj.name]
        pose_giant(ctx['giant'],dict(root=(13,5,.70),expression='neutral',body_profile=None))
        for key,x,z in [('sprinter',10.8,.35),('tall',12,.35),('thrower',15.1,.05)]:
            show_person(m['people'][key],dict(root=(x,5,z)))
        aim(cam,(13,-42,3.3),(13,17,3.3),38)
    elif 18364<=f<18384:
        for obj in hero['objects']:obj.hide_render=hero['base_visibility'][obj.name]
        pose_walk(ctx,min(f,18376),18364)
        for link in ctx['chain']:H.set_visible(link,True)
        train.location.y=-.06*(min(f,18376)-18364)
        H.set_visible(m['confetti'][0],True);P.pose_confetti(m['confetti'],f)
        aim(cam,(7,1.2,1.4),(0,1.2,1.4),44)
    elif 18384<=f<18400:
        H.set_visible(ctx['root'],False);H.set_visible(m['landscape'],False)
        H.set_visible(m['ranking'],True);H.set_visible(m['backdrop'],True)
        aim(cam,(0,-7,3.3),(0,2,3.2),46-(f-18384)*.20)
    elif 18400<=f<18415:
        H.set_visible(train,False);H.set_visible(crowd,False);H.set_visible(ctx['school'],False)
        show_board(m,12)
        P.pose_official(m['official'],dict(root=(-14,21,0),scale=1.3))
        aim(cam,(-14,14,2),(-14,28,3),50)
    elif 18415<=f<18441:
        for obj in hero['objects']:obj.hide_render=hero['base_visibility'][obj.name]
        pose_hero(hero,dict(root=(0,0,.10),mouth='closed',left_hand=(.275,-.01,.732),right_hand=(-.275,-.01,.732)))
        stand_straight(hero)
        aim(cam,(.30,-2.8,.46),(.10,0,.46),56)
        if f>=18429:
            H.set_visible(m['belt'],True);u=min(1,(f-18429)/6)
            m['belt'].location=(-.2,-.25,.70*(1-u*u));m['belt'].rotation_euler=(0,.25*(1-u),.2)
    elif 18441<=f<18473:
        for obj in hero['objects']:obj.hide_render=hero['base_visibility'][obj.name]
        pose_hero(hero,dict(root=(0,0,.10),mouth='closed',left_hand=(.275,-.01,.732),right_hand=(-.275,-.01,.732)))
        stand_straight(hero)
        H.set_visible(m['confetti'][0],True);P.pose_confetti(m['confetti'],f)
        aim(cam,(2.8,3.1,1.65),(0,0,1.35),45)
    else:raise ValueError('Montage frame is outside the authored cut list')
    if f>=18415:
        for obj in hero['objects']:
            if obj.name.startswith(('Harness shoulder','Harness rear','Harness chest','Chest buckle')):obj.hide_render=True

def bake(ctx,frame):
    m=ctx['montage']
    bake_pose(m['official'],frame)
    for rig in m['spectators']:bake_pose(rig,frame)
    for rig in m['people'].values():bake_pose(rig,frame)
    if 'props_native' not in m:
        m['props_native']={'objects':[obj for root in m['roots'] for obj in [root,*root.children_recursive]],'deform_meshes':[],'pose_cache':{}}
    bake_pose(m['props_native'],frame)

def finalize(ctx):
    m=ctx['montage'];finalize_bake(m['official'])
    for rig in m['spectators']:finalize_bake(rig)
    for rig in m['people'].values():finalize_bake(rig)
    if 'props_native' in m:finalize_bake(m['props_native'])
