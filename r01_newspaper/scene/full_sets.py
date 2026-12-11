"""R01 full-film set/prop adapter, separate from the frozen proof scenes.

Original author rigs, animations, importer, models and renderer stay unchanged.
All animation here is an absolute function of the baked frame: shards may start
at any frame without relying on a preceding frame having rendered.
"""
from pathlib import Path
import math
import random
import bpy
from mathutils import Vector, Matrix, Euler
import sets as S
import r01_sets as R


def group(name, builder, loc=(0, 0, 0), yaw=0):
    before = set(bpy.data.objects)
    builder()
    made = set(bpy.data.objects) - before
    root = R.empty(name)
    for ob in made:
        if ob.parent not in made:
            ob.parent = root
    root.location = loc
    root.rotation_euler.z = math.radians(yaw)
    return root


def label(body, loc, size=1, color='#f7e4b4', yaw=0):
    from sets_school import text
    # +Y is the facade front in the full-film coordinate contract.
    return text(body, loc, size, color,
                rot=(math.pi / 2, 0, math.pi + math.radians(yaw)), extrude=.012)


def asset(filename, height=1):
    path = R.STATE['project_root'] / 'r01_newspaper/assets' / filename
    if not path.exists():
        raise FileNotFoundError(f'Required acquired asset absent: {path}')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    obs = set(bpy.data.objects) - before
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' for c in o.bound_box]
    lo = Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    root = R.empty('asset_' + filename)
    transform = R.empty('asset_normalize', parent=root)
    for ob in obs:
        if ob.parent not in obs:
            ob.parent = transform
    fac = height / max(.001, hi.z - lo.z)
    transform.scale = (fac,) * 3
    transform.location = (-(lo.x + hi.x) * fac / 2,
                          -(lo.y + hi.y) * fac / 2, -lo.z * fac)
    return root


def reuse_asset(filename, height):
    return R.glb_asset(filename, (0, 0, 0), height)


def street(scene, data):
    R.box('street_ground', (0, 2, -.19), (100, 72, .35), R.paving('street_paving'))
    R.box('street_road', (0, 13, -.16), (100, 11, .27), S.asphalt_mat('r01_full_road'))
    for x in range(-48, 49, 8):
        R.box('road_dash', (x, 13, -.015), (4, .16, .03), R.material('road_paint', '#e7e0b1'))
    for i, x in enumerate([-30, -18, -6, 6, 18, 30]):
        group('reused_shopfront', lambda i=i: R.shopfront(0, 0, ['#a55e48', '#a97c5b', '#956c5b'][i % 3]),
              (x, -9, 0), 180)
        R.place('15077974482', (x - 4.6, -4, 0), scale=.45)
    for i, x in enumerate([-23, -11, 13, 27]):
        R.tree(x, -3.8, scale=1.1, seed=800 + i)
    for x in [-17, 20]:
        R.place('14874085291', (x, -5.5, 0), scale=.75)
    # A single authored lottery frontage: story-specific signage and shutter.
    R.box('lottery_frame', (0, -8.55, 4), (7.5, .35, 7.5), R.material('shop_teal', '#30665e'))
    shutter = R.box('lottery_shutter', (0, -8.25, 3.5), (6.6, .12, 6.3),
                    R.noise('shutter_metal', '#7e8f8c', '#a6b3af', 9, .6, .1))
    for z in [.6 + j * .38 for j in range(16)]:
        rib=R.box('shutter_rib', (0, -8.13, z), (6.4, .08, .045), R.material('rib', '#5e6e6c'), parent=shutter)
        # These ribs use local positions after parenting.
        rib.location -= shutter.location
    label('CẤM XỔ SỐ', (0, -7.96, 5.8), .72, '#8f241f')
    label('XỔ SỐ', (0, -8.1, 8.3), 1.1)
    clock = R.empty('town_clock', (8.5, -8.0, 11.7))
    R.cyl('clock_face', (0, 0, 0), 1.45, .15, R.material('clock_ivory', '#f6ebce'), clock, rot=(90, 0, 0))
    hour=R.empty('hour_pivot',(0,.12,0),clock);minute=R.empty('minute_pivot',(0,.15,0),clock)
    R.box('hour_hand', (0, 0, .35), (.1, .08, .8), R.material('clock_ink', '#182026'), parent=hour)
    R.box('minute_hand', (0, 0, .55), (.07, .08, 1.2), R.material('clock_ink', '#182026'), parent=minute)
    for i in range(12):
        a=i*math.tau/12
        R.sphere('clock_mark', (math.sin(a)*1.2, .12, math.cos(a)*1.2), (.04,.035,.08), R.material('clock_ink','#182026'), clock, sub=1)
    return {'shutter': shutter, 'clock_hour': hour, 'clock_minute': minute}


def home_front(scene, data):
    R.box('residential_ground', (0, 0, -.18), (78, 60, .32), R.paving())
    # Existing author Small House is the architectural base, with matching siding.
    R.place('8881398029', (0, -15, 0), scale=.9)
    siding = R.brick('home_siding', '#eeeae0', '#e0ded4', '#b2b2a6', 2)
    R.box('home_facade', (0, -6.0, 5.5), (25, .25, 11), siding)
    door=R.box('home_door', (0, -5.75, 3.2), (3.2,.23,6.4), R.wood('home_doorwood','#5d4630','#947951'))
    shutters=[]
    for x in [-8, 8]:
        R.box('home_window', (x, -5.7, 6.1), (3.3,.14,4.5), R.material('home_window_glass','#91bbca',.25))
        for side in [-1,1]:
            hinge=R.empty('home_shutter_hinge',(x+side*1.7,-5.48,6.1))
            hinge['shutter_side']=side
            R.box('home_shutter',(side*.83,0,0),(1.67,.22,4.8),R.material('home_shutter','#527b68'),parent=hinge)
            for z in [-1.5,-.75,0,.75,1.5]:
                R.box('shutter_slat',(side*.83,.14,z),(1.5,.07,.1),R.material('home_shutter_dark','#395b4a'),parent=hinge)
            shutters.append(hinge)
        for z in [3.9,6.1,8.3]:
            R.box('home_window_trim',(x,-5.45,z),(3.5,.18,.13),R.material('home_trim','#f4f0dc'))
        R.box('home_window_trim',(x,-5.45,6.1),(.13,.18,4.6),R.material('home_trim','#f4f0dc'))
    for i,x in enumerate([-17,17]):
        R.tree(x,-4,scale=1.35,seed=910+i)
        R.place('115166383514065',(x,-2,0),scale=.7)
        R.place('9053621191',(x*.8,-3.8,0),scale=.7)
    accusation=label('KẺ HỦY DIỆT\nTHỊ TRẤN',(0,-5.5,4.1),.63,'#8f1f20')
    return {'home_door':door,'accusation':accusation,'home_shutters':shutters}


def grocery(scene, data):
    R.box('grocery_floor',(0,0,-.17),(26,25,.3),R.paving())
    R.box('grocery_back',(0,-7,6),(26,.35,12),R.material('grocery_wall','#b9c6b1'))
    for x in [-9,0,9]:
        R.place('15077805709',(x,-6,0),scale=.65)
    counter=R.glb_asset('table_creativetrio.glb',(0,2,0),3.1)
    counter.scale.x *= 1.65
    label('TẠP HÓA',(0,-6.7,10.7),1.35,'#873b29')
    # Reused author can asset supplies shelf goods without manufacturing tiny props.
    import proplib
    for x in range(-10,11,2):
        for z in [1.7,3.6,5.6]:
            o=proplib.build('soda');o.location=(x,-5.5,z)
    return {'counter':counter}


def pool(scene, data):
    tiles=R.paving('pool_tiles')
    R.box('pool_deck',(0,0,-.3),(50,50,.6),tiles)
    for x in [-12,12]:
        R.box('pool_rim',(x,0,.2),(.6,30,.4),R.material('pool_rim','#e9e1cb'))
    for y in [-15,15]:
        R.box('pool_rim',(0,y,.2),(24,.6,.4),R.material('pool_rim','#e9e1cb'))
    water=R.box('pool_water',(0,0,.7),(23.6,29.6,.12),R.water_material(),bevel=0)
    for x in [-8,-4,0,4,8]:
        for j in range(20):
            R.sphere('lane_float',(x,-13+j*1.35,.83),(.12,.32,.12),R.material('float_%d'%(j%2),['#d13738','#f0ede0'][j%2]),sub=1)
    for i,x in enumerate([-19,19]):
        R.tree(x,-17,scale=1.3,seed=950+i)
        R.place('14874085291',(x,-4,0),scale=.8,yaw=90)
    ring=R.torus('swim_ring',(0,0,.8),1.45,.32,R.material('ring_orange','#ef9d23'),rot=(0,0,0))
    return {'pool_water':water,'swim_ring':ring}


def busroad(scene, data):
    R.box('road_land',(0,0,-.35),(130,180,.6),R.noise('road_grass','#5b7836','#9c9e4b',2,.9,.15))
    R.box('busroad',(0,0,-.06),(24,180,.15),S.asphalt_mat('r01_busroad'))
    for y in range(-84,85,9):R.box('center_dash',(0,y,.025),(.18,4,.03),R.material('road_paint','#e7e0b1'))
    for i in range(14):R.tree((-1 if i%2 else 1)*(19+i%3*3),-65+i*10,scale=1.1+i%3*.12,seed=200+i)
    R.place('14874085291',(11,-10,0),scale=.75,yaw=90)
    # Same road world; the ticket-office shot enables the station frontage.
    if any(p.get('kind')=='ticket' for p in data['r01'].get('props',[])):
        R.place('8881398029',(0,-15,0),scale=.4)
        R.box('ticket_counter',(0,-6,3),(7,1.6,.35),R.wood('counterwood','#765331','#af895b'))
        label('VÉ XE',(0,-6.8,6.5),1.0,'#f5df9c')
    sign=label('HẸN GẶP LẠI',(10,16,8.5),.85,'#f6eed4')
    R.box('road_sign_back',(10,16.2,8.5),(10,.3,3),R.material('road_sign','#376f5d'))
    for x in [6,14]:R.cyl('sign_post',(x,16,4),.12,8,R.material('post','#a6a9a1'))
    return {'road_sign':sign}


def townhall(scene, data):
    R.box('townhall_square',(0,2,-.18),(70,55,.3),R.paving())
    R.place('9870718323',(0,-20,0),scale=1.1)
    cream=R.brick('townhall_stone','#d2ccb5','#ece5ce','#9d9989',.6)
    R.box('townhall_front',(0,-8,10),(37,1,20),cream)
    R.box('townhall_roof',(0,-8,20),(39,2,1),R.material('civic_trim','#e5dcc4'))
    R.box('townhall_door',(0,-7.3,6.5),(6,.3,11),R.wood('civic_door','#70462b','#956742'))
    for x in [-14,-8,8,14]:
        R.cyl('civic_column',(x,-6.5,9),.65,15,R.material('civic_trim','#e5dcc4'))
        R.box('civic_cap',(x,-6.5,16.5),(2,2,.55),R.material('civic_trim','#e5dcc4'))
    for i in range(4):
        h=(4-i)*.5
        R.box('civic_step',(0,-4.5+i,h/2),(34,1.1,h),cream)
    label('TÒA THỊ CHÍNH',(0,-7.15,18),1.2,'#68593e')
    podium=R.box('podium',(0,-.5,2.8),(3.5,2.1,2.4),R.wood('podiumwood','#68442b','#8b663b'))
    R.box('podium_top',(0,-.5,4.05),(4,2.5,.22),R.material('podiumtop','#a77e48'),rot=(8,0,0))
    import proplib
    mic=proplib.build('microphone');mic.location=(0,-.5,4.2);mic.scale=(.8,)*3
    for i,x in enumerate([-25,25]):
        R.tree(x,-5,scale=1.5,seed=600+i)
        R.place('15077974482',(x*.8,0,0),scale=.48)
    return {'podium':podium}


def festival_dam(scene, data):
    R.climax_set()
    stone=R.noise('stairs_stone','#82887d','#b8b8a0',6,.8,.2)
    # Route agreed with animation: 18 one-stud rises, x=-12, y=-25 -> -7.
    for i in range(18):
        h=i+1
        R.box('dam_access_step',(-12,-24.5+i,h/2),(4,1.04,h),stone,bevel=.025)
    R.box('dam_stair_landing',(-12,-3.5,17.8),(5,7,.4),stone)
    for x in [-14.1,-9.9]:
        R.curve('stair_handrail',[(x,-25,2.5),(x,-7,20.5),(x,0,20.5)],.08,R.material('iron','#18232b'))
        for y in [-25,-21,-17,-13,-9]:
            z=y+25
            R.cyl('stair_post',(x,y,z+1.2),.075,2.4,R.material('iron','#18232b'))
    return {'wheel':R.STATE['wheel'],'gate':R.STATE['gate']}


def build(name, scene, look, data):
    R.STATE.clear();R.M.clear()
    rt=data['_r01_runtime'];p=Path(rt['project_root'])
    R.STATE.update(author_root=Path(rt['author_root']),project_root=p.parent if p.name=='r01_newspaper' else p,
                   actor_additions={},paper_objects={},cake={},proof='story',props={},set_handles={})
    look['haze']=None;look['dof']=None;look['bloom']=.07;look['sat']=1.02;look['contrast']=.01
    look['ambient']=dict(color='#c5d9e8',strength=.7)
    S.sky(scene,'day',look);S.sun(2.1,52,-35,'#fff2dc',3.5)
    variant=data['r01']['set_variant'];R.STATE['variant']=variant
    if variant in ('home_room','newsroom_exterior','newsroom_interior','classroom','corridor'):
        import full_interior_sets
        handles=getattr(full_interior_sets,variant)(scene,data)
    elif variant=='baker_front':
        R.baker_set();handles={}
    else:
        factories={'street':street,'home_front':home_front,'grocery':grocery,'pool':pool,
                   'busroad':busroad,'townhall':townhall,'festival_dam':festival_dam}
        handles=factories[variant](scene,data)
    R.STATE['set_handles']=handles or {}
    for ob in R.STATE['set_handles'].values():
        if isinstance(ob,bpy.types.Object):
            ob['r01_base_loc']=list(ob.location)
            ob['r01_base_rot']=list(ob.rotation_euler)
    if variant=='festival_dam':
        R.fill_light((12,-8,40),(0,3,20),4500,25)
        R.fill_light((0,-45,24),(0,-30,3),3500,30)
    elif variant not in ('home_room','newsroom_interior','classroom','corridor'):
        R.fill_light((6,10,23),(0,-1,3),3400,20)
    return dict(night=False,look=look)


def style_actor(rig, actor_name, data):
    role=data.get('r01',{}).get('cast_roles',{}).get(actor_name)
    native_role={'editor':'leader','mayor':'leader'}.get(role,role)
    if native_role in ('hero','baker','courier','leader'):
        R.style_actor(rig,native_role,data)
        added=R.STATE['actor_additions'].pop(native_role,[])
        if actor_name in data.get('r01',{}).get('hide_backpack_for',[]):
            unwanted=[ob for ob in added if ob.name.startswith(('backpack','strap'))]
            for ob in unwanted:
                added.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
        R.STATE['actor_additions'][actor_name]=added


def newspaper(spec):
    root=R.empty('prop_'+spec['id']);w,h=spec.get('size',[3.4,2.5])[:2]
    verts=[(-w/2,0,-h/2),(0,-.1,-h/2),(w/2,0,-h/2),(-w/2,0,h/2),(0,-.1,h/2),(w/2,0,h/2)]
    ma=R.image_material(spec.get('texture','news_opening.png'));ma.use_backface_culling=True
    R.mesh('newspaper_front',verts,[(0,1,4,3),(1,2,5,4)],ma,[(0,0),(.5,0),(1,0),(0,1),(.5,1),(1,1)],root)
    R.mesh('newspaper_reverse',[(x,y+.018,z) for x,y,z in verts],[(3,4,1,0),(4,5,2,1)],ma,[(1,0),(.5,0),(0,0),(1,1),(.5,1),(0,1)],root)
    return root


def story_prop(spec):
    kind=spec['kind'];root=R.empty('prop_'+spec['id'])
    if kind=='newspaper':
        bpy.data.objects.remove(root,do_unlink=True);return newspaper(spec)
    if kind in ('firetruck','elephant','umbrella','sandbag','binoculars','watergun'):
        files={'firetruck':('firetruck_ivan_klus.glb',6.0),'elephant':('elephant_google.glb',8.5),
               'umbrella':('umbrella.glb',5.2),'sandbag':('sandbag.glb',.65),
               'binoculars':('binoculars.glb',.8),'watergun':('watergun.glb',1.1)}
        fn,height=files[kind];a=asset(spec.get('asset_file',fn),spec.get('height',height));a.parent=root
        if kind=='firetruck':a.rotation_euler.z=math.pi/2
        if kind=='elephant':a.rotation_euler.z=math.pi
        if kind=='watergun':a.rotation_euler.z=math.pi/2
        if kind=='binoculars':a.rotation_euler.z=math.pi
        if kind=='sandbag':
            burlap=R.noise('burlap','#8d7856','#b3a17b',18,.98,.15)
            for ob in a.children_recursive:
                if ob.type=='MESH':
                    ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(burlap)
    elif kind=='bus':
        a=R.place('9680600452',(0,0,0));a.parent=root;a.scale=(6/9.8168484,16/45.8361313,6.5/11.8820551)
        # Source model has integrated wheels; frame state moves the complete model.
        hood=R.empty('bus_hood_hinge',(0,6.3,3.8),root)
        R.box('bus_hood',(0,.8,0),(5.3,1.7,.15),R.material('bus_hood','#e6ad22'),parent=hood)
        R.STATE['set_handles']['bus_hood']=hood
    elif kind=='cup':
        a=reuse_asset('cup_milkandbanana.glb',.68);a.parent=root
    elif kind=='bottle':
        a=asset('bottle.glb',1.2);a.parent=root
    elif kind=='ticket':
        import proplib
        a=proplib.build('ticket');a.parent=root
    elif kind=='book':
        import proplib
        a=proplib.build('homework');a.parent=root
    elif kind=='pie':
        # Reuse the approved bakery cake geometry for the festival cake stall.
        ident='festival_'+spec['id'];R.cake_tier(ident,1.1,.65)
        a=R.STATE['cake'].pop(ident);a.parent=root
    elif kind=='paperboat':
        # Specific story fold; its silhouette must read as a paper boat.
        white=R.material('folded_paper','#f2edda')
        verts=[(-1.25,0,0),(0,-.55,0),(1.25,0,0),(0,.55,0),(0,0,.95)]
        R.mesh('folded_paperboat',verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2,1)],white,parent=root)
    elif kind=='backpack':
        yellow=R.material('backpack','#f1df1d',.43)
        R.box('yellow_backpack',(0,0,.85),(1.55,.65,1.7),yellow,parent=root,bevel=.25)
        R.box('pack_pocket',(0,.4,.55),(1.25,.18,.65),yellow,parent=root,bevel=.12)
        for x in [-.65,.65]:R.curve('pack_strap',[(x,-.3,.3),(x,-.65,1.6),(x,-.3,1.65)],.07,yellow,root)
    elif kind=='torch':
        R.cyl('torch_stick',(0,0,.8),.11,1.6,R.wood('torch_wood','#684329','#b3824a'),root)
        R.cyl('torch_head',(0,0,1.65),.23,.4,R.material('torch_cloth','#4b3526'),root)
        flame=R.particle('fire',(0,0,2.12),(.3,.65,1));flame.parent=root
        R.STATE.setdefault('torch_flames',[]).append(flame)
    elif kind=='padlock':
        R.box('padlock_body',(0,0,0),(.7,.25,.65),R.material('lock_brass','#a28239'),parent=root)
        R.torus('lock_shackle',(0,0,.4),.24,.06,R.material('lock_metal','#656d70'),root)
    else:raise ValueError('Unsupported full-story prop '+kind)
    return root


def setup_props(rigs,data):
    R.STATE['rigs']=rigs
    for spec in data['r01'].get('props',[]):
        if spec['id'] in R.STATE['props']:raise ValueError('Duplicate prop '+spec['id'])
        ob=story_prop(spec);R.STATE['props'][spec['id']]=ob;R.hide_tree(ob,True)
    if any(p.get('kind')=='newspaper' for p in data['r01'].get('props',[])):
        for key in ('breakfast_paper_table',):
            ob=R.STATE['set_handles'].get(key)
            if ob is not None:R.hide_tree(ob,True)
    actions=data['r01'].get('action_frames',[])
    if any(f.get('channels',{}).get('rain',0)>0 for f in actions):
        rain=[];rng=random.Random(780)
        for i in range(120):
            loc=(rng.uniform(-12,12),rng.uniform(-10,10),rng.uniform(0,17))
            o=R.curve('rain_streak',[(0,0,0),(.1,0,-.5)],.012,R.material('rain','#9cc4d8',.18,.2))
            rain.append((o,loc))
        R.STATE['rain']=rain


def apply_prop_state(root, st, rigs):
    R.hide_tree(root,not st.get('visible',True))
    rot=Euler(tuple(math.radians(v) for v in st.get('rot_deg',[0,0,0])),'XYZ')
    scale=Vector(st.get('scale',[1,1,1]))
    if st.get('mode','world')=='held':
        rig=rigs[st['attach_actor']];joint=st.get('attach_joint','hands')
        if joint=='hands':
            pos=sum((rig['parts'][n].matrix_world @ Vector((0,0,-1.0)) for n in ['Left Arm','Right Arm']),Vector())/2
            basis=rig['parts']['Torso'].matrix_world.copy();basis.translation=pos
        else:basis=rig['parts'][joint].matrix_world.copy()
        offset=Matrix.Translation(Vector(st.get('offset',[0,0,0])))
        root.matrix_world=basis@offset@rot.to_matrix().to_4x4()@Matrix.Diagonal((*scale,1))
    else:
        root.location=st.get('loc',[0,0,0]);root.rotation_euler=rot;root.scale=scale


def update(scene,rigs,data):
    f=max(0,min(len(data['frames'])-1,scene.frame_current-1));t=f/data['fps']
    fr=data['frames'][f];r01=data['r01'];H=R.STATE['set_handles']
    for n,obs in R.STATE['actor_additions'].items():
        for ob in obs:ob.hide_render=not fr['actors'].get(n,{}).get('vis',True)
    bpy.context.view_layer.update()
    pframes=r01.get('prop_frames',[])
    if pframes:
        entries=pframes[f]['props'];seen=set()
        for st in entries:
            seen.add(st['id']);apply_prop_state(R.STATE['props'][st['id']],st,rigs)
        for ident,ob in R.STATE['props'].items():
            if ident not in seen:R.hide_tree(ob,True)
    actions=r01.get('action_frames',[]);ch=actions[f].get('channels',{}) if actions else {}
    for key,obj in H.items():
        if key.startswith('press_gear_') and isinstance(obj,bpy.types.Object):
            direction=-1 if key.endswith('_2') else 1
            obj.rotation_euler.y=math.radians(ch.get('press_spin_deg',0))*direction
        elif key.startswith('press_roller_') and isinstance(obj,bpy.types.Object):
            obj.rotation_euler.x=math.radians(ch.get('press_spin_deg',0))
    if 'press_feed_roll' in H:H['press_feed_roll'].rotation_euler.x=math.radians(ch.get('press_spin_deg',0))*.65
    if 'press_paper' in H:H['press_paper'].location.y=H['press_paper']['r01_base_loc'][1]+ch.get('press_paper_feed',0)
    if 'door' in H:H['door'].rotation_euler.z=math.radians(ch.get('door_open_deg',0))
    if 'shutter' in H:H['shutter'].location.z=3.5+6.5*ch.get('shutter_open',0)
    for ob in H.get('home_shutters',[]):
        ob.rotation_euler.z=ob['shutter_side']*math.pi*(1-ch.get('shutter_open',1))
    if 'accusation' in H:R.hide_tree(H['accusation'],not bool(ch.get('accusation_visible',0)))
    if 'clock_hour' in H:H['clock_hour'].rotation_euler.y=math.radians(ch.get('clock_hour_deg',150))
    if 'clock_minute' in H:H['clock_minute'].rotation_euler.y=math.radians(ch.get('clock_minute_deg',0))
    if 'bus_hood' in H:H['bus_hood'].rotation_euler.x=math.radians(ch.get('bus_hood_open_deg',0))
    if 'wheel' in H:H['wheel'].rotation_euler.y=math.radians(ch.get('wheel_deg',0))
    if 'gate' in H:H['gate'].location.z=8.2+5.7*ch.get('gate_open',0)
    for ob,loc in R.STATE.get('rain',[]):
        ob.hide_render=ch.get('rain',0)<=0
        ob.location=(loc[0]+(t*3)%3,loc[1],(loc[2]-t*18)%17)
    for ob in R.STATE.get('torch_flames',[]):
        if scene.camera:
            q=(scene.camera.location-ob.matrix_world.translation).to_track_quat('Z','Y')
            if ob.parent:q=ob.parent.matrix_world.to_quaternion().inverted()@q
            ob.rotation_euler=q.to_euler()
    if R.STATE['variant']=='festival_dam':
        fire=ch.get('fire',0);smoke=ch.get('smoke',fire);flood=ch.get('flood',0)
        R.hide_tree(R.STATE['flow_root'],ch.get('gate_open',0)<=.01)
        R.STATE['flow_root'].scale=(1,max(.02,ch.get('gate_open',0)),1)
        for ob,phase,v in R.STATE['foam']:
            u=(phase+t*.85)%1;ob.location=(v*(3+5*u),-36*u,5.4*(1-u)**1.1+.55)
        R.STATE['flood'].hide_render=flood<=.01;R.STATE['flood'].scale.y=max(.01,flood)
        for ob,loc,sc,i in R.STATE['fires']:
            k=max(fire,ch.get('stage_fire',0) if abs(loc[0])<8 else 0)
            ob.hide_render=k<=.01;ob.scale=(sc[0]*k*(.9+.15*math.sin(t*13+i)),sc[1]*k*(.9+.2*math.sin(t*16+i*.7)),1)
            ob.rotation_euler=(scene.camera.location-ob.location).to_track_quat('Z','Y').to_euler()
        for ob,loc,sc,i in R.STATE['smokes']:
            ob.hide_render=smoke<=.01;ob.location=(loc[0]+math.sin(t+i)*.4,loc[1],loc[2]+(t*.6+i*.2)%2)
            ob.scale=tuple(s*smoke for s in sc);ob.rotation_euler=(scene.camera.location-ob.location).to_track_quat('Z','Y').to_euler()
        for ob,loc,i in R.STATE['steam']:ob.hide_render=True
