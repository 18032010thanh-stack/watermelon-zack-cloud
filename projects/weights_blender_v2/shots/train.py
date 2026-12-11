"""Source-directed railway pull shots; authored Blender geometry, no plates.

Conformed ranges are deliberately explicit. A missing reaction cut must never
be replaced by stretching a neighbouring rendered shot.
"""
from __future__ import annotations
import math
import random
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.environment_helpers import Batch,Lines,material,collection,empty,rgb
from assets.environments import palette,_school,_sky
from assets.characters import build_hero,pose_hero,bake_pose,finalize_bake
from assets.bake_helpers import keyframe_samples
from assets.rivals import build_giant,pose_giant

SUPPORTED_RANGES=((17712,18473),)

def ease(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)

def aim(camera,location,target,lens=35):
    camera.location=location
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=lens

def _crowd(coll,parent):
    b=Batch('Railway grandstand and audience',coll,parent)
    outlines=Lines('Audience clothing and face contours',coll)
    from shots.train_audience import person
    steel=material('Grandstand steel','#6c7797');ivory=material('Grandstand panels','#a9acc3')
    blue=material('Grandstand blue','#21498b');shadow=material('Seat shadow','#484d71')
    tops=[material('Audience shirt '+str(i),c) for i,c in enumerate(('#e2ddc9','#4f9dbd','#5da487','#9a4051','#cec589','#345b86','#b36e56','#75617f'))]
    skins=[material('Audience skin '+str(i),c) for i,c in enumerate(('#e6b996','#bf896f','#986950','#e5cbb2','#d9a882'))]
    hairs=[material('Audience hair '+str(i),c) for i,c in enumerate(('#3e3440','#695047','#c5b284','#a38966'))]
    pants=[material('Audience trousers '+str(i),c) for i,c in enumerate(('#586580','#49605b','#696577','#bcac84'))]
    rng=random.Random(100018060)
    for row in range(16):
        x=-5.0-row*.72;z=.65+row*.52
        b.box((x,22,z-.16),(.85,74,.32),ivory,shadow)
        for col in range(82):
            y=-14+col*.88+rng.uniform(-.1,.1);h=rng.uniform(.88,1.12)
            shirt=tops[rng.randrange(len(tops))];skin=skins[rng.randrange(len(skins))];hair=hairs[rng.randrange(len(hairs))]
            person(b,outlines,x,y,z,h,rng,shirt,skin,hair,pants[(row+col)%len(pants)],row*82+col)
    for y in range(-14,61,3):
        b.box((-3.65,y,.72),(.09,.09,1.44),steel)
    for z in (.38,.96,1.38):b.box((-3.65,22,z),(.08,74,.07),steel)
    b.box((-4,22,.30),(.16,74,.60),ivory);b.box((-3.90,22,.42),(.025,74,.15),blue)
    for i,y in enumerate((-2.,5.,14.,24.,39.,52.)):
        b.cylinder((-3.90,y,.1),(-3.90,y,5.8),.035,steel,8)
        if i%3==0:
            for row in range(6):
                for col in range(5):
                    b.box((-3.86,y+.10+col*.19,5.65-row*.19),(.025,.19,.19),blue if (row+col)%2 else ivory)
        else:b.box((-3.86,y+.44,4.6),(.025,.78,2.35),blue if i%3==1 else material('Train gold flag','#bda24e'))
    mesh=b.finish()
    for obj in outlines.finish():obj.parent=mesh
    return mesh

def _railway(coll,parent):
    b=Batch('Sleepers ballast and rail fasteners',coll,parent)
    ballast=material('Rail gravel','#5c5c72');stone=[material('Ballast facet '+str(i),c) for i,c in enumerate(('#777383','#58576d','#98908f','#6b687c'))]
    n=ballast.node_tree.nodes;l=ballast.node_tree.links
    coord=n.new('ShaderNodeTexCoord');vor=n.new('ShaderNodeTexVoronoi');vor.voronoi_dimensions='2D';vor.feature='DISTANCE_TO_EDGE';vor.inputs['Scale'].default_value=8
    l.new(coord.outputs['Object'],vor.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.018;ramp.color_ramp.elements[0].color=(*rgb('#4b485a'),1)
    ramp.color_ramp.elements[1].position=.11;ramp.color_ramp.elements[1].color=(*rgb('#817a7e'),1)
    l.new(vor.outputs['Distance'],ramp.inputs[0]);em=next(v for v in n if v.bl_idname=='ShaderNodeEmission');l.new(ramp.outputs[0],em.inputs['Color'])
    sleeper=material('Sleeper wood','#745e4b');sleeperedge=material('Sleeper end','#9b7e5c')
    rail=material('Rail polished strip','#dad5d9');raildark=material('Rail web','#5c596c');bolt=material('Rail bolts','#393f59')
    b.box((0,0,-.09),(120,360,.16),ballast)
    for i in range(-220,221):
        y=i*.72
        b.box((0,y,.018),(2.7,.28,.10),sleeper,sleeperedge)
        for x in (-.72,.72):
            b.box((x,y,.095),(.36,.29,.06),raildark)
            for dx in (-.13,.13):b.box((x+dx,y,.148),(.075,.075,.07),bolt)
    for x in (-.72,.72):
        b.box((x,0,.11),(.07,320,.22),raildark)
        b.box((x,0,.215),(.11,320,.035),rail)
    # Large shaded area under the carriage: a native mesh surface following
    # the source's broad painted shadow, with the gravel pattern preserved.
    shaded=ballast.copy();shaded.name='Rail gravel in carriage shadow'
    shade_ramp=next(v for v in shaded.node_tree.nodes if v.bl_idname=='ShaderNodeValToRGB')
    shade_ramp.color_ramp.elements[0].color=(*rgb('#202039'),1)
    shade_ramp.color_ramp.elements[1].color=(*rgb('#3f3f59'),1)
    b.poly([(-5.4,-.95,-.004),(1.5,-1.5,-.004),(1.5,110,-.004),(-5.4,110,-.004)],shaded)
    rng=random.Random(18060)
    for j in range(900):
        x=rng.uniform(-3.3,3.3);y=rng.uniform(-12,70)
        if abs(x)<1.35 and abs(y/.72-round(y/.72))<.22:continue
        r=rng.uniform(.014,.038);b.ellipsoid((x,y,r*.45),(r,r*.7,r*.65),[stone[j%4]],7,3)
    return b.finish()

def _wagons(coll,parent):
    p=palette();root=empty('Movable train consist',coll,parent)
    wheels=[]
    b=Batch('Freight wagon steel body panels',coll,root);lines=Lines('Freight seams',coll,root)
    for w in range(12):
        y=2.10+w*7.70;end=y+7.15
        b.box((0,(y+end)/2,.60),(2.50,7.15,.27),p['train_dark'])
        for x in (-1.21,1.21):
            b.box((x,(y+end)/2,1.93),(.15,7.15,2.16),p['train'],p['train_dark'])
            for k in range(10):
                yy=y+.1+k*.77;b.box((x*1.035,yy,1.93),(.10,.08,2.22),p['train_rib'])
                for zz in (.95,1.6,2.35,2.92):b.ellipsoid((x*1.085,yy,zz),(.025,.025,.025),[p['train_dark']],8,4)
        for yy in (y,end):
            b.box((0,yy,1.89),(2.50,.12,2.34),p['train'])
            for x in (-1.14,0,1.14):b.box((x,yy-.085,1.89),(.11,.07,2.4),p['train_rib'])
            for z in (.78,1.79,3.03):b.box((0,yy-.09,z),(2.53,.08,.09),p['train_rib'])
            for x in (-1.05,.1,1.05):
                for z in (1.,1.2,1.4,1.6,2.,2.2,2.4,2.6,2.8):b.ellipsoid((x,yy-.135,z),(.022,.018,.022),[p['steel']],8,4)
            for x in (-.94,.94):
                b.cylinder((x,yy-.12,.96),(x,yy-.36,.96),.08,p['steel'],10)
                b.cylinder((x,yy-.34,.96),(x,yy-.41,.96),.25,p['wheel'],18,p['train_rib'])
            # End ladders and octagonal valve housings are visible during
            # the source lateral reveal and cannot be replaced by a blank box.
            for x in (-.39,-.03):b.cylinder((x,yy-.17,.78),(x,yy-.17,2.89),.026,p['steel'],8)
            for z in (.92,1.18,1.44,1.70,1.96,2.22,2.48,2.74):b.cylinder((-.40,yy-.18,z),(-.02,yy-.18,z),.024,p['steel'],8)
            ring=[(.64+.25*math.cos(k*math.tau/8),yy-.17,1.75+.25*math.sin(k*math.tau/8)) for k in range(8)]
            lines.add(ring,p['steel'],.018,True)
            lines.add([(.64+.21*math.cos(k*math.tau/8),yy-.19,1.75+.21*math.sin(k*math.tau/8)) for k in range(8)],p['train_rib'],.012,True)
        for yy in (y+.70,end-.70):
            b.cylinder((-.72,yy,.1025),(.72,yy,.1025),.055,p['train_dark'],12)
            for x in (-.72,.72):
                wheel=empty(f'Rolling wheel {w} {yy:.2f} {x:+.2f}',coll,root)
                wheel.location=(x,yy,.7025);wheels.append(wheel)
                wb=Batch('Spoked rail wheel',coll,wheel)
                # A ring with a recessed centre and six slim spokes.  The tread
                # centres sit on the actual rail gauge, not the wagon corners.
                for k in range(48):
                    a=k*math.tau/48;aa=(k+1)*math.tau/48
                    for xx in (-.065,.065):
                        wb.poly([(xx,.47*math.sin(a),.47*math.cos(a)),(xx,.47*math.sin(aa),.47*math.cos(aa)),(xx,.405*math.sin(aa),.405*math.cos(aa)),(xx,.405*math.sin(a),.405*math.cos(a))],p['train_dark'])
                    wb.poly([(-.065,.47*math.sin(a),.47*math.cos(a)),(.065,.47*math.sin(a),.47*math.cos(a)),(.065,.47*math.sin(aa),.47*math.cos(aa)),(-.065,.47*math.sin(aa),.47*math.cos(aa))],p['wheel'])
                wb.cylinder((-.05,0,0),(.05,0,0),.397,p['wheel'],48)
                wb.cylinder((-.075,0,0),(.075,0,0),.068,p['train_rib'],16)
                for k in range(6):
                    a=k*math.tau/6
                    for xx in (-.071,.071):
                        wb.cylinder((xx,.055*math.sin(a),.055*math.cos(a)),(xx,.414*math.sin(a),.414*math.cos(a)),.009,p['train_rib'],6)
                wb.finish()
            # Small axle housing and vertical spring assembly, visible in the
            # source under the green body panels.
            for x in (-1.12,1.12):
                b.box((x,yy,.68),(.16,.35,.22),p['train_dark'])
                b.box((x*1.04,yy,.79),(.07,.24,.17),material('Axle red spring','#aa6650'))
        # Streaks and rust are small mesh patches on the actual steel panels.
        for j in range(18):
            yy=y+.2+(j*.393)%6.8;zz=.96+(j*.371)%1.90
            for sign in (-1,1):
                b.poly([(sign*1.294,yy,zz),(sign*1.296,yy+.13,zz+.04),(sign*1.296,yy+.20,zz-.16),(sign*1.294,yy+.08,zz-.23)],p['train_rust'])
    body=b.finish();body.location.z=.60
    for obj in lines.finish():obj.location.z=.60
    return root,wheels

def _harness(hero):
    parent=hero['body'];brown=H.material('Pull harness worn leather','#926545','#694b3f');steel=H.material('Harness silver buckle','#c5c6ce','#606473')
    for x in (-.14,.14):
        H.box('Harness shoulder strap',(x,-.152,1.055),(.050,.024,.40),brown,parent,.007,.003)
        H.box('Harness rear strap',(x,.153,1.055),(.050,.022,.40),brown,parent,.007,.003)
    H.box('Harness chest belt',(0,-.173,1.075),(.37,.026,.060),brown,parent,.008,.003)
    H.box('Chest buckle',(0,-.196,1.075),(.07,.022,.078),steel,parent,.008,.003)
    H.box('Buckle dark opening',(0,-.210,1.075),(.034,.006,.052),brown,parent,.002,0)
    H.box('Harness waist belt',(0,-.148,.79),(.42,.027,.055),brown,parent,.008,.003)
    rose=H.material('Training belt rose','#a65873','#633e58');gold=H.material('Training belt yellow','#ceb34d','#927631')
    H.profile('Long pink training sash',[(.14,.80),(.20,.80),(.23,.27),(.16,.24),(.12,.33)],.028,rose,parent,.007,.004).location.y=-.18
    H.profile('Short gold training sash',[(.20,.80),(.24,.80),(.29,.39),(.24,.35)],.022,gold,parent,.005,.003).location.y=-.15
    back=H.profile('Yellow shirt rear cloth',[(-.215,1.20),(-.13,1.24),(-.105,1.17),(0,1.145),(.105,1.17),(.13,1.24),(.215,1.20),(.19,.80),(-.19,.80)],.040,H.material('Hero rear shirt cloth','#d7ad42','#ad792f'),parent,.006,.003)
    back.location.y=.17

def build_scene(early_props=None):
    coll=collection('TRAIN_C04');root=empty('Railway set root',coll)
    hero=build_hero('Rail pull hero');_harness(hero)
    determined=H.empty('Rail hero determined brows',hero['head_control'])
    for side in (-1,1):
        points=[]
        for x,z in ((side*.173,.141),(side*.072,.091)):
            y=-.283*math.sqrt(max(.08,1-(x/.303)**2-(z/.303)**2))-.018
            points.append((x,y,z))
        H.stroke('Rail hero slanted brow',points,H.material('Rail brow ink','#171724'),determined,.008)
    profile=H.empty('Rail pull profile facial drawing',hero['head_control'])
    ink=H.material('Profile face ink','#171724')
    H.patch('Profile half closed eye',[(.291,-.190,.040),(.291,-.115,.040),(.291,-.124,-.005),(.291,-.146,-.021),(.291,-.168,-.019),(.291,-.185,.006)],ink,profile)
    H.stroke('Profile brow',[(.290,-.205,.112),(.299,-.165,.121),(.294,-.120,.120)],ink,profile,.007)
    H.stroke('Profile calm mouth',[(.286,-.220,-.088),(.293,-.166,-.088)],ink,profile,.006)
    for obj in hero['head_control'].children_recursive:
        if obj.name.startswith('Tired eyebrow'):obj.hide_render=True
    hero['objects']=[hero['root'],*hero['root'].children_recursive]
    hero['base_visibility']={o.name:o.hide_render for o in hero['objects']}
    giant=build_giant('Train reaction giant')
    giant['base_visibility']={o.name:o.hide_render for o in giant['objects']}
    from shots import train_montage
    montage=train_montage.build(coll)
    from shots import train_entry
    entry=train_entry.build(coll,montage)
    extra=early_props(coll,hero,montage) if early_props else None
    p=palette();sky=_sky(coll,root,('#62a7d5','#277cb9'))
    for node in sky.data.materials[0].node_tree.nodes:
        if node.bl_idname=='ShaderNodeValToRGB' and abs(node.color_ramp.elements[0].position-.43)<1e-4:
            node.color_ramp.elements[1].color=(0,0,0,1)
    ground=Batch('Training stadium ground',coll,root)
    ground.box((10,0,-.12),(27,360,.18),material('Dry track red','#a44d47'))
    ground.box((17,0,-.01),(12,360,.07),material('Stadium green','#75a43e'))
    for x in (4.,5.5,7,8.5,10):ground.box((x,0,.035),(.055,360,.008),material('Dry track lines','#e8dfcc'))
    ground.finish();railway=_railway(coll,root);crowd=_crowd(coll,root)
    # Separate field for reaction cuts: podium, tiled cream wall and cloud mass.
    field=Batch('Giant podium and stadium wall',coll,root)
    cream=material('Stadium wall cream','#d5c8b2');line=material('Wall block joints','#b5aa99');gold=material('Podium top yellow','#edc72f');blue=material('Podium blue','#275590')
    field.box((13,5,.32),(3.1,2.3,.64),blue);field.box((13,5,.66),(3.1,2.3,.06),gold)
    field.box((13,3.84,.32),(2.65,.02,.42),material('Podium front panel','#ebdabc'))
    field.box((13,22,1.70),(39,.25,3.4),cream)
    for z in (.3,.8,1.3,1.8,2.3,2.8,3.3):field.box((13,21.86,z),(39,.012,.014),line)
    for x in range(-5,33):field.box((x,21.85,1.7),(.012,.012,3.4),line)
    field_mesh=field.finish()
    from shots.cloud_curves import build_reaction_cloud
    build_reaction_cloud(coll,root)
    schoolroot=empty('School far right',coll,root);schoolroot.scale=(.65,.65,.65);schoolroot.location=(7.,-8.,0)
    sb=Batch('School distant',coll,schoolroot);sl=Lines('School distant lines',coll,schoolroot);_school(sb,sl,p,coll,schoolroot);sb.finish();sl.finish()
    train,wheels=_wagons(coll,root)
    chain=[];chainmat=H.material('Steel pulling chain','#a7aaba','#575b76')
    for i in range(22):
        pts=[(.102*math.cos(a*math.tau/16),0,.044*math.sin(a*math.tau/16)) for a in range(16)]
        link=H.empty('Chain link '+str(i))
        H.stroke('Chain dark rim',pts,H.material('Chain rim ink','#2f2a42'),link,.024,True)
        H.stroke('Chain silver centre',[(x,-.010,z) for x,y,z in pts],chainmat,link,.017,True)
        chain.append(link)
    cam=bpy.data.objects.new('Train matched camera',bpy.data.cameras.new('Train matched camera'));bpy.context.scene.collection.objects.link(cam)
    cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.025;cam.data.clip_end=1000
    from shots.train_reaction_set import build as build_reaction_set
    reaction_set=build_reaction_set(coll)
    ctx={'camera':cam,'root':root,'reaction_set':reaction_set,'school':schoolroot,'field':field_mesh,'railway':railway,'crowd':crowd,'train':train,'wheels':wheels,'hero':hero,'giant':giant,'profile_face':profile,'determined_brows':determined,'chain':chain,'montage':montage,'entry':entry,'supported_ranges':SUPPORTED_RANGES,'bake_frames':[]}
    ctx['extra_props']=extra
    evaluate(ctx,18060);return ctx

def _chain(ctx,a,b,sag):
    # Arc-length resampling keeps consecutive ring centres evenly spaced.
    pts=[a.lerp(b,i/160)+Vector((0,0,-4*sag*(i/160)*(1-i/160))) for i in range(161)]
    distances=[0.]
    for q,r in zip(pts,pts[1:]):distances.append(distances[-1]+(r-q).length)
    length=distances[-1];targets=[];k=0
    for i in range(len(ctx['chain'])):
        target=length*i/(len(ctx['chain'])-1)
        while k+1<len(distances)-1 and distances[k+1]<target:k+=1
        t=(target-distances[k])/max(1e-8,distances[k+1]-distances[k]);targets.append(pts[k].lerp(pts[k+1],t))
    for i,(obj,point) in enumerate(zip(ctx['chain'],targets)):
        direction=targets[min(i+1,len(targets)-1)]-targets[max(0,i-1)]
        obj.location=point;obj.rotation_mode='QUATERNION';obj.rotation_quaternion=direction.to_track_quat('X','Z')
        from mathutils import Quaternion
        obj.rotation_quaternion=obj.rotation_quaternion@Quaternion((1,0,0),math.pi/2 if i%2 else 0)
        obj.scale=(length/2.75,1,1)

def evaluate(ctx,source_frame):
    f=source_frame
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError('Train reaction cut not authored for frame '+str(f))
    hero=ctx['hero'];cam=ctx['camera'];train=ctx['train']
    ctx['railway'].location.x=0.;cam.data.dof.use_dof=False
    from shots import train_montage
    train_montage.reset(ctx)
    # No shutter samples cross a source edit. Neighbour frames are baked for
    # each requested interior frame so the native file reproduces the blur.
    bpy.context.scene.render.use_motion_blur=True
    bpy.context.scene.render.motion_blur_shutter=.28 if 18160<=f<=18226 else 0.
    ctx['crowd'].scale.x=-1 if 18159<=f<18228 else 1
    for obj in hero['objects']:obj.hide_render=hero['base_visibility'][obj.name]
    pose_hero(hero,dict(root=(0,0,.10),mouth='closed',left_hand=(.275,-.01,.732),right_hand=(-.275,-.01,.732)))
    # The standing/profile drawing uses straight short legs, unlike the crouched
    # weighted walk. These explicit anchors follow that shot's visible anatomy.
    for side,label in ((1,'left'),(-1,'right')):
        hip=(side*.13,.015,.670);knee=(side*.13,.020,.455);end=(side*.13,.025,.252)
        H.update_tube(hero['legs'][label],hip,knee,end)
        hero['knee_details'][label].location=knee
    profile_shot=18136<=f<18159
    H.set_visible(ctx['profile_face'],profile_shot)
    H.set_visible(ctx['determined_brows'],not profile_shot)
    for obj in hero['head_control'].children_recursive:
        if obj.name.startswith(('Sweat drop','Pink cheek','Tired eyebrow')):obj.hide_render=True
        if profile_shot and obj.name.startswith(('Tired eyebrow','Eyelids','Half closed black eye','Upper eyelid','Closed mouth')):obj.hide_render=True
    for link in ctx['chain']:H.set_visible(link,True)
    lean=0.;train.location=(0,0,0)
    reaction=(18105<=f<18136 or 18228<=f<18240)
    H.set_visible(ctx['root'],not reaction)
    H.set_visible(ctx['reaction_set'],reaction)
    for obj in ctx['giant']['objects']:obj.hide_render=ctx['giant']['base_visibility'][obj.name]
    pose_giant(ctx['giant'],dict(root=(13,5,.70),left_foot=(.32,0,0),right_foot=(-.32,0,0),
        expression='laugh' if f>=18131 else 'neutral',laugh_width=1.10,laugh_open=1.0,
        hair_height=.50 if reaction else 1.0,head_scale=(.88,1.,1.10),head_offset=(0,0,-.025),
        body_profile='train_front' if reaction and (f>=18128) else None,
        mouth_width=.85,mouth_open=.2))
    ctx['school'].location=(-12,20,0) if reaction else (7,-8,0)
    if not reaction:
        for obj in ctx['giant']['objects']:obj.hide_render=True
    if f<18058:
        from shots import train_entry
        train_entry.evaluate(ctx,f)
    elif f>=18267:
        train_montage.evaluate(ctx,f)
    elif f<18105 or 18251<=f<18267:
        aim(cam,(.04,-5.20,.40),(.04,5.20,2.13),34.5)
        if f>=18251:train.location.y=-.15*(f-18251)
    elif reaction:
        for obj in hero['objects']:obj.hide_render=True
        for link in ctx['chain']:H.set_visible(link,False)
        u=ease((f-18105)/30) if f<18136 else 1.
        z=.90+u*2.20
        aim(cam,(12.90,.60,z),(12.90,5,z),50)
        if f>=18228:train_montage.reaction_pair(ctx,f)
    elif 18136<=f<18159:
        u=ease((f-18141)/16);lean=math.radians(28)*u
        hero['root'].location.y=.37*u;hero['root'].rotation_euler.x=lean
        hero['head_control'].rotation_euler.x=-lean
        aim(cam,(6.70,1.00,1.30),(0,1.00,1.36),46)
        train.location.y=-.06*ease((f-18154)/5)
    elif 18159<=f<18228:
        for obj in hero['objects']:obj.hide_render=True
        for link in ctx['chain']:H.set_visible(link,False)
        elapsed=f-18159
        distance=1.52*elapsed*elapsed/12 if elapsed<6 else 1.52*(elapsed-3)
        train.location.y=-.09-distance
        # The source camera stands on the opposite side of the rail from the
        # first prototype, then pans after the passing wagons near the cut end.
        turn=ease((f-18206)/21)
        target=Vector((1.25,7.48,2.55)).lerp(Vector((.20,-7.5,1.15)),turn)
        aim(cam,(-3.00,-1.66,.55),target,26.12)
    elif 18240<=f<18251:
        lean=math.radians(22);hero['root'].rotation_euler.x=lean
        hero['root'].location.y=-.04*(f-18240)
        aim(cam,(2.0,-3.2,.46),(0,-.05,.60),53)
        train.location.y=-.12*(f-18240)
    bpy.context.view_layer.update()
    for wheel in ctx['wheels']:
        wheel.rotation_euler.x=-train.location.y/.47
    skin=hero['features']['head'].data.materials[0]
    for node in skin.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='DOT_PRODUCT':
            direction=(.50,.40,-1.) if skin.get('hero_screen_light') else (.80,-.35,.9) if profile_shot else (.65,-.8,1.) if f<17783 else (-.55,-.8,1.)
            node.inputs[1].default_value=Vector(direction).normalized()
    a=hero['root'].matrix_world@Vector((0,.17,1.14))
    b=train.matrix_world@Vector((0,1.72,1.56))
    _chain(ctx,a,b,.90 if lean==0 else .90-.65*min(1,lean/math.radians(28)))
    bpy.context.view_layer.update()
    return {'frame':f,'lean_degrees':math.degrees(lean),'visual_approved':False}

def bake(ctx,blender_frame):
    from shots import train_montage
    bake_pose(ctx['hero'],blender_frame)
    bake_pose(ctx['giant'],blender_frame)
    train_montage.bake(ctx,blender_frame)
    if 'native_props' not in ctx:
        objects=[ctx['camera']]
        for root in (ctx['root'],ctx['reaction_set'],*ctx['chain']):objects.extend((root,*root.children_recursive))
        objects=list({o.name:o for o in objects}.values())
        ctx['native_props']={'objects':objects,'deform_meshes':[],'pose_cache':{}}
        ctx['native_controls']={}
    bake_pose(ctx['native_props'],blender_frame)
    skin=ctx['hero']['features']['head'].data.materials[0]
    direction=[]
    for node in skin.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='DOT_PRODUCT':direction.append((node.inputs[1],tuple(node.inputs[1].default_value)))
    d=ctx['camera'].data.dof
    ctx['native_controls'][blender_frame]=(ctx['camera'].data.lens,bpy.context.scene.render.motion_blur_shutter,direction,d.use_dof,d.focus_distance,d.aperture_fstop)
    ctx['bake_frames'].append(blender_frame)

def finalize(ctx):
    from shots import train_montage
    finalize_bake(ctx['hero'])
    finalize_bake(ctx['giant'])
    train_montage.finalize(ctx)
    if 'native_props' in ctx:
        finalize_bake(ctx['native_props']);states=ctx['native_controls']
        keyframe_samples(ctx['camera'].data,'lens',[(f,s[0]) for f,s in states.items()])
        keyframe_samples(bpy.context.scene.render,'motion_blur_shutter',[(f,s[1]) for f,s in states.items()])
        for i,name in enumerate(('use_dof','focus_distance','aperture_fstop'),3):
            keyframe_samples(ctx['camera'].data.dof,name,[(f,s[i]) for f,s in states.items()],interpolation='CONSTANT' if i==3 else 'LINEAR')
        first=next(iter(states.values()))
        for i,(inp,value) in enumerate(first[2]):
            keyframe_samples(inp,'default_value',[(f,s[2][i][1]) for f,s in states.items()])

def bake_frame_selection(frames):
    selected=set(frames)
    for f in frames:
        if 18160<=f<=18226:
            selected.update((f-1,f+1))
    return sorted(selected)
