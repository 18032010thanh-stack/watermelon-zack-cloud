"""R01 full-film set/prop adapter, separate from the frozen proof scenes.

Original author rigs, animations, importer, models and renderer stay unchanged.
All animation here is an absolute function of the baked frame: shards may start
at any frame without relying on a preceding frame having rendered.
"""
from pathlib import Path
import math
import random
import json
import bpy
from mathutils import Vector, Matrix, Euler
import sets as S
import r01_sets as R
import repair_exterior_sets as E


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
    ob=text(body, loc, size, color,
            rot=(math.pi / 2, 0, math.pi + math.radians(yaw)), extrude=.012)
    font=R.STATE['project_root']/'r01_newspaper/graphics/fonts/LiberationSans-Bold.ttf'
    ob.data.font=bpy.data.fonts.load(str(font),check_existing=True)
    return ob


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
    action=data['r01'].get('source_action')
    if action in ('rain_readers','traffic_walk','festival_procession','hero_left_out'):
        return E.long_street(scene,data)
    if action=='community_read':return E.community_plaza(scene,data)
    E.add_street_depth()
    R.box('street_ground', (0, 2, -.19), (100, 72, .35), R.paving('street_paving'))
    rainy=data['r01'].get('source_action')=='rain_readers'
    road_y=1 if action=='five_oclock' else 0 if rainy else 13
    road_mat=S.asphalt_mat('r01_full_road')
    if rainy:
        bs=road_mat.node_tree.nodes.get('Principled BSDF')
        if bs:bs.inputs['Roughness'].default_value=.32
    R.box('street_road', (0, road_y, -.05), (100, 14 if rainy else 11, .12), road_mat)
    for x in range(-48, 49, 8):
        R.box('road_dash', (x, road_y, .026), (4, .16, .02), R.material('road_paint', '#e7ce67'))
    for x,col in [(-36,'#b78e7c'),(0,'#c3bca5'),(36,'#8eacb5')]:
        # Acquired full-volume houses replace the previous shallow wall strips.
        E.town_house((x,-14.33,0),19,0,col)
    for x in (-30,-17,17,30):R.place('15077974482',(x,-4,0),scale=.45)
    for i, x in enumerate([-27,-18,24,35] if action=='five_oclock' else [-23, -11, 13, 27]):
        R.tree(x, -3.8, scale=1.1, seed=800 + i)
    for x in [-17, 20]:
        R.place('14874085291', (x, -5.5, 0), scale=.75)
    if data['r01'].get('show_fountain'):
        fountain=asset('fountain.glb',5.8);fountain.location=(16,-2.0,0)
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
    handles={'shutter': shutter, 'clock_hour': hour, 'clock_minute': minute}
    if action not in ('lottery_closed','lottery_hero'):
        for ob in list(bpy.data.objects):
            if ob.name.startswith(('lottery_','shutter_rib')) or (ob.type=='FONT' and ob.data.body in ('XỔ SỐ','CẤM XỔ SỐ')):
                bpy.data.objects.remove(ob,do_unlink=True)
        handles.pop('shutter',None)
    if action=='five_oclock':
        clock.location=(6.5,4.7,8.0)
        R.place('15077974482',(8.7,4.7,0),scale=.64)
        R.curve('clock_bracket',[(8.7,4.7,8.8),(8.1,4.7,9.2),(6.5,4.7,9.2)],.09,R.material('clock_bracket','#26332c'))
    return handles


def home_front(scene, data):
    return E.home_front(scene,data)


def grocery(scene, data):
    return E.grocery(scene,data)


def pool(scene, data):
    return E.pool(scene,data)


def busroad(scene, data):
    dry=data['r01'].get('source_action') not in ('ticket_buy','ticket_show')
    E.add_busroad_depth(dry=dry)
    R.box('road_land',(0,0,-.35),(130,180,.6),R.noise('road_grass','#d0c9ad' if dry else '#5b7836','#e8dfc5' if dry else '#9c9e4b',2,.9,.10))
    R.box('busroad',(0,0,-.06),(24,180,.15),R.noise('dusty_busroad','#b6ac94','#e1d7bb',2,.94,.05) if dry else S.asphalt_mat('r01_busroad'))
    for y in range(-84,85,9):R.box('center_dash',(0,y,.025),(.18,4,.03),R.material('road_paint','#e7e0b1'))
    if not dry:
        for i in range(14):R.tree((-1 if i%2 else 1)*(23+i%3*3),-65+i*10,scale=.9+i%3*.12,seed=200+i)
    R.place('14874085291',(11,-10,0),scale=.75,yaw=90)
    # Same road world; the ticket-office shot enables the station frontage.
    if any(p.get('kind')=='ticket' for p in data['r01'].get('props',[])):
        R.place('8881398029',(0,-15,0),scale=.4)
        R.box('ticket_counter',(0,-6,3),(7,1.6,.35),R.wood('counterwood','#765331','#af895b'))
        label('VÉ XE',(0,-6.8,6.5),1.0,'#f5df9c')
        R.box('ticket_sign_backing',(0,-6.92,6.5),(7,.22,1.8),R.wood('ticket_sign_wood','#713f32','#9d6250'))
        for x in (-3.4,3.4):R.box('ticket_booth_post',(x,-6.95,3.2),(.24,.3,6.4),R.wood('ticket_sign_wood','#713f32','#9d6250'))
    sign=label('RỜI THỊ TRẤN',(8.5,16,5.0),.72,'#f6eed4')
    R.box('road_sign_back',(8.5,15.86,5.0),(7.8,.22,2.15),R.material('road_sign','#376f5d'))
    for x in [5.0,12.0]:R.cyl('sign_post',(x,16,2.4),.12,4.8,R.material('post','#a6a9a1'))
    return {'road_sign':sign}


def townhall(scene, data):
    return E.townhall(scene,data)


def festival_dam(scene, data):
    R.climax_set()
    action=data['r01'].get('source_action')
    if action in ('festival_establish','fire_aerial'):
        # Only the aerial lenses need this distant ground continuation.
        # Keep the same terrain material and avoid an exposed set boundary.
        ground=next(o for o in bpy.data.objects if o.name=='valley')
        ground.scale.x*=5;ground.scale.y*=5
    if action=='hero_looks_down':
        # Reuse the actual cliff mesh as a steep rock apron below the left
        # crest. This view looks down the cliff, away from the broad spillway.
        source=next(o for o in bpy.data.objects if o.name.startswith('near_rock_wall'))
        for i,x in enumerate((-15,-10,-5)):
            cliff=source.copy();cliff.name='look_down_existing_cliff_apron_%d'%i
            cliff.data=source.data.copy()
            # Flatten the broad crest of the existing set rock and shear its
            # lower face outward. The result is one continuous steep face,
            # not three rounded low ridges pointing at the camera.
            for v in cliff.data.vertices:
                xx,yy,zz=v.co;zz=min(1,(zz+1)/1.25*2-1)
                rough=max(0,1-zz*zz)
                v.co=(xx,zz+.30*yy+.055*math.sin(xx*8+zz*11+i)*rough,
                       zz+.075*math.sin(xx*11+zz*9+i*2)*rough)
            bpy.context.collection.objects.link(cliff)
            # Apply the shear in vertex coordinates: an Object TRS matrix
            # cannot retain this affine transform without decomposition.
            # Keep normalized local coordinates so the original cliff shader
            # retains its rock-scale variation instead of tiny gravel speckle.
            cliff.location=(x,-14.5,8.95);cliff.rotation_euler=(0,0,0)
            cliff.scale=(4.6,14,9);cliff.data.update()
    if action=='fire_aerial':
        # A ring of burning stalls and stage fuel, leaving the central people
        # visible. These are custom VFX, using the existing fire/smoke shader.
        boosted=[]
        for o,loc,sc,i in R.STATE.get('fires',[]):
            h=sc[1]*1.55;base=loc[2]-sc[1]*.88
            boosted.append((o,(loc[0],loc[1],base+h*.88),(sc[0]*1.35,h,1),i))
        R.STATE['fires']=boosted
        clusters=[(-25,-28,2),(-20,-27,2),(-15,-27,2),
                  (-28,-39,0),(-24,-50,0),(-13,-56,0),
                  (1,-59,0),(16,-54,0),(27,-42,0),(23,-29,0)]
        for j,(x,y,base) in enumerate(clusters):
            for k in range(3):
                xx=x+(k-1)*1.45;yy=y+(.65 if k%2 else -.45)
                h=5.8+(j%3)*.65+k*.25
                loc=(xx,yy,base+h*.88);sc=(2.7,h,1)
                ob=R.particle('fire',loc,sc)
                R.STATE['fires'].append((ob,loc,sc,70+j*3+k))
            loc=(x,y,base+12.0+(j%3));sc=(4.6,6.0,1)
            ob=R.particle('smoke',loc,sc)
            R.STATE['smokes'].append((ob,loc,sc,80+j))
    stone=R.noise('stairs_stone','#82887d','#b8b8a0',6,.8,.2)
    # Route agreed with animation: 18 one-stud rises, x=+12, y=-25 -> -7.
    for i in range(18):
        h=i+1
        if action=='dam_climb_upper' and i>=15:
            # The final worn treads stop below the lip being pulled onto.
            # Their tops follow the hanging feet instead of passing through
            # the legs while both hands remain fixed to the high landing.
            h=15+.4*(i-15)
        R.box('dam_access_step',(12,-24.5+i,h/2),(4,1.04,h),stone,bevel=.025)
    R.box('dam_stair_landing',(12,-3.5,17.8),(5,7,.4),stone)
    for x in [9.9,14.1]:
        rail_points=([(x,-25,2.5),(x,-12,15.5)] if action=='dam_climb_upper'
                     else [(x,-25,2.5),(x,-7,20.5),(x,0,20.5)])
        R.curve('stair_handrail',rail_points,.08,R.material('iron','#18232b'))
        for y in [-25,-21,-17,-13,-9]:
            if action=='dam_climb_upper' and y>-12:continue
            z=y+25
            R.cyl('stair_post',(x,y,z+1.2),.075,2.4,R.material('iron','#18232b'))
    return {'wheel':R.STATE['wheel'],'gate':R.STATE['gate']}


def build(name, scene, look, data):
    R.STATE.clear();R.M.clear()
    rt=data['_r01_runtime'];p=Path(rt['project_root'])
    R.STATE.update(author_root=Path(rt['author_root']),project_root=p.parent if p.name=='r01_newspaper' else p,
                   actor_additions={},paper_objects={},cake={},proof='story',props={},set_handles={})
    variant=data['r01']['set_variant'];R.STATE['variant']=variant
    rainy=any(f.get('channels',{}).get('rain',0)>0 for f in data['r01'].get('action_frames',[]))
    indoor=variant in ('home_room','newsroom_interior','classroom','corridor','grocery')
    look['haze']=None;look['dof']=None;look['bloom']=.025;look['sat']=1.02;look['contrast']=.015
    look['exposure']=0
    look['ambient']=dict(color='#cbdce7',strength=.40 if indoor else .52 if rainy else .62)
    if rainy:
        look['sky']=[(0,'#c3cbd0'),(.12,'#919da7'),(.6,'#687783')]
        look['clouds']=[(.5,'#85909b'),(.75,'#b0b8be')]
    S.sky(scene,'day',look)
    if not indoor:S.sun(.65 if rainy else 1.65,52,-35,'#d6e0e7' if rainy else '#fff2dc',12 if rainy else 4.5)
    if variant in ('home_room','newsroom_exterior','newsroom_interior','classroom','corridor'):
        import full_interior_sets
        handles=getattr(full_interior_sets,variant)(scene,data)
        if variant=='newsroom_exterior':
            # The establishing camera sees beyond the original sidewalk tile.
            # Continuous ground/road avoids an exposed sky void below the set.
            baseground=E.ground('newsroom_neighbourhood_ground',(240,240),(0,0));baseground.location.z=-.5
            R.box('news_road_extension',(0,16,-.18),(200,20,.20),S.asphalt_mat('full_news_road'))
    elif variant=='baker_front':
        R.baker_set();E.open_bakery_inner_door()
        hinge=R.empty('baker_retreat_door_hinge',(-3.4,-6.4,3.2))
        bpy.context.view_layer.update()
        for ob in list(bpy.data.objects):
            if ob.name.startswith(('bakery_door','door_panel','knob')) and ob.type=='MESH':
                matrix=ob.matrix_world.copy();ob.parent=hinge;ob.matrix_world=matrix
        handles={'door':hinge}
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
    elif variant not in ('home_room','newsroom_interior','classroom','corridor','grocery'):
        R.fill_light((6,10,23),(0,-1,3),900 if rainy else 1200,20)
    return dict(night=False,look=look)


def hero_tears_material(rig):
    """Use the author's blue tear pixels over the separately selected sad face.

    The extra image is inside a node group so the author's frame handler keeps
    swapping only its original top-level face image node.
    """
    for ma in rig['parts']['Head'].data.materials:
        if not ma.use_nodes:continue
        nt=ma.node_tree
        bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        skin=bsdf.inputs['Base Color'].links[0].from_socket
        group=bpy.data.node_groups.new('r01_hero_tears_only','ShaderNodeTree')
        group.interface.new_socket(name='Base',in_out='INPUT',socket_type='NodeSocketColor')
        group.interface.new_socket(name='Color',in_out='OUTPUT',socket_type='NodeSocketColor')
        n=group.nodes;l=group.links.new
        entry=n.new('NodeGroupInput');out=n.new('NodeGroupOutput')
        tears=n.new('ShaderNodeTexImage')
        tears.image=bpy.data.images.load(str(R.STATE['author_root']/'assets/generated/faces/cry.png'),check_existing=True)
        tears.interpolation='Cubic';tears.extension='CLIP'
        rgb=n.new('ShaderNodeSeparateColor');rgb.mode='RGB';l(tears.outputs['Color'],rgb.inputs['Color'])
        blue=n.new('ShaderNodeMath');blue.operation='SUBTRACT';l(rgb.outputs['Blue'],blue.inputs[0]);l(rgb.outputs['Red'],blue.inputs[1])
        mask=n.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.10;l(blue.outputs[0],mask.inputs[0])
        alpha=n.new('ShaderNodeMath');alpha.operation='MULTIPLY';l(mask.outputs[0],alpha.inputs[0]);l(tears.outputs['Alpha'],alpha.inputs[1])
        mix=n.new('ShaderNodeMixRGB');l(alpha.outputs[0],mix.inputs[0]);l(entry.outputs['Base'],mix.inputs[1]);l(tears.outputs['Color'],mix.inputs[2]);l(mix.outputs[0],out.inputs['Color'])
        overlay=nt.nodes.new('ShaderNodeGroup');overlay.node_tree=group
        nt.links.new(skin,overlay.inputs['Base']);nt.links.new(overlay.outputs['Color'],bsdf.inputs['Base Color'])


def crowd_shout_material(rig):
    """Keep the angry brows and reuse the author's open talk mouth for a shout."""
    for ma in rig['parts']['Head'].data.materials:
        if not ma.use_nodes:continue
        nt=ma.node_tree
        bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        base=bsdf.inputs['Base Color'].links[0].from_socket
        skin=next(n for n in nt.nodes if n.type=='MIX').inputs[6].default_value[:]
        group=bpy.data.node_groups.new('r01_crowd_shout_mouth','ShaderNodeTree')
        group.interface.new_socket(name='Base',in_out='INPUT',socket_type='NodeSocketColor')
        group.interface.new_socket(name='Color',in_out='OUTPUT',socket_type='NodeSocketColor')
        n=group.nodes;l=group.links.new
        entry=n.new('NodeGroupInput');out=n.new('NodeGroupOutput')
        uv=n.new('ShaderNodeTexCoord');parts=n.new('ShaderNodeSeparateXYZ');l(uv.outputs['UV'],parts.inputs[0])
        lower=n.new('ShaderNodeMath');lower.operation='LESS_THAN';lower.inputs[1].default_value=.38;l(parts.outputs['Y'],lower.inputs[0])
        clear=n.new('ShaderNodeMixRGB');clear.inputs[2].default_value=skin;l(lower.outputs[0],clear.inputs[0]);l(entry.outputs['Base'],clear.inputs[1])
        center=n.new('ShaderNodeVectorMath');center.operation='SUBTRACT';center.inputs[1].default_value=(.5,.25,0);l(uv.outputs['UV'],center.inputs[0])
        size=n.new('ShaderNodeVectorMath');size.operation='MULTIPLY';size.inputs[1].default_value=(.625,2/3,1);l(center.outputs[0],size.inputs[0])
        place=n.new('ShaderNodeVectorMath');place.operation='ADD';place.inputs[1].default_value=(.5,.25,0);l(size.outputs[0],place.inputs[0])
        mouth=n.new('ShaderNodeTexImage');mouth.image=bpy.data.images.load(str(R.STATE['author_root']/'assets/generated/faces/talk.png'),check_existing=True)
        mouth.interpolation='Cubic';mouth.extension='CLIP';l(place.outputs[0],mouth.inputs['Vector'])
        alpha=n.new('ShaderNodeMath');alpha.operation='MULTIPLY';l(lower.outputs[0],alpha.inputs[0]);l(mouth.outputs['Alpha'],alpha.inputs[1])
        mix=n.new('ShaderNodeMixRGB');l(alpha.outputs[0],mix.inputs[0]);l(clear.outputs[0],mix.inputs[1]);l(mouth.outputs['Color'],mix.inputs[2]);l(mix.outputs[0],out.inputs['Color'])
        overlay=nt.nodes.new('ShaderNodeGroup');overlay.node_tree=group
        nt.links.new(base,overlay.inputs['Base']);nt.links.new(overlay.outputs['Color'],bsdf.inputs['Base Color'])


def style_actor(rig, actor_name, data):
    role=data.get('r01',{}).get('cast_roles',{}).get(actor_name)
    native_role={'mayor':'leader'}.get(role,role)
    if native_role in ('hero','baker','courier','leader'):
        R.style_actor(rig,native_role,data)
        added=R.STATE['actor_additions'].pop(native_role,[])
        if actor_name in data.get('r01',{}).get('hide_backpack_for',[]):
            unwanted=[ob for ob in added if ob.name.startswith(('backpack','strap'))]
            for ob in unwanted:
                added.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
        R.STATE['actor_additions'][actor_name]=added
        if native_role=='leader':E.style_leader_details(rig,actor_name)
        if native_role=='hero' and data.get('r01',{}).get('source_action')=='hero_tears':
            hero_tears_material(rig)
    elif role=='shopkeeper':
        E.style_shopkeeper(rig,actor_name)
    elif role=='mom':
        E.style_mom(rig,actor_name)
    elif role in ('firefighter','driver'):
        E.style_service_worker(rig,actor_name,role)
    elif role in ('pupil_redcap','pupil_greencap','pupil_denim','pupil_blond'):
        E.style_pupil(rig,actor_name,role)
    elif role in ('editor','teacher','clown','stilt_performer'):
        before=set(bpy.data.objects);parts=rig['parts'];head=parts['Head'];torso=parts['Torso']
        for pname,ob in parts.items():
            if pname=='Head':continue
            if role=='editor':color='#e0d7bc' if 'Arm' in pname else '#60442d' if pname=='Torso' else '#514b40'
            elif role=='teacher':color='#24384e' if 'Leg' not in pname else '#202b3b'
            else:color='#d92b3d' if pname=='Torso' else '#f0c638' if 'Arm' in pname else '#3554a3'
            ob.data.materials.clear();ob.data.materials.append(E.sleeve_material('costume_'+role+'_'+pname,color) if role in ('teacher','editor') and 'Arm' in pname else R.material('costume_'+role+'_'+pname,color,.75))
        if role=='editor':
            E.style_editor_head(rig,actor_name)
            cream=R.material('editor_shirt','#e8dec4')
            R.mesh('editor_open_v',[(-.35,.53,1),(.35,.53,1),(0,.55,.48)],[(0,1,2)],cream,parent=torso)
            bow=R.material('editor_bow_tie','#332b23')
            for side in (-1,1):R.mesh('editor_bow_tie',[(0,.59,.79),(side*.22,.59,.91),(side*.22,.59,.67)],[(0,1,2)],bow,parent=torso)
            for x in (-.28,.28):
                for z in [.15,-.3,-.7]:R.sphere('vest_button',(x,.58,z),(.045,.028,.045),R.material('vest_button','#d9c9a5'),torso,sub=1)
        elif role=='teacher':
            E.style_teacher_head(rig,actor_name)
            # Reuse the author's actual converted glasses mesh, preserving provenance.
            import rbx_import
            folder=R.STATE['author_root']/'assets/avatars_classic/teacher'
            source=json.loads((folder/'avatar.json').read_text())
            accessory=next(a for a in source['accessories'] if 'round glasses' in a['name'])
            tex=str(folder/accessory['texture']) if accessory['texture'] else None
            ma=rbx_import.accessory_material('teacher_reused_glasses',tex,accessory['tint'])
            ob=rbx_import.make_mesh('teacher_reused_round_glasses',accessory,ma,rig['collection']);ob.parent=head
            cream=R.material('teacher_blouse','#eee8d4')
            R.mesh('teacher_blouse',[(-.65,.54,1),(.65,.54,1),(.38,.55,-.5),(-.38,.55,-.5)],[(0,1,2,3)],cream,parent=torso)
        else:
            for ob in list(rig['collection'].objects):
                if ob.type=='MESH' and ob not in parts.values():bpy.data.objects.remove(ob,do_unlink=True)
            red=R.material('clown_nose','#d93035',.4)
            R.sphere('clown_nose',(0,.58,.0),(.17,.13,.17),red,head,sub=2)
            R.cyl('clown_hat_brim',(0,0,.75),.95,.12,red,head)
            R.cyl('clown_hat',(0,0,1.15),.64,.75,red,head,r2=.5)
            for z in [.5,-.1,-.7]:R.sphere('clown_button',(0,.61,z),(.16,.1,.16),R.material('clown_button','#f6edd7'),torso,sub=2)
            if role=='stilt_performer':
                wood=R.wood('stilts','#78502c','#b98a4f')
                for side in ['Left Leg','Right Leg']:
                    leg=parts[side]
                    R.cyl('stilt_shaft',(0,0,-3.5),.13,5,wood,leg)
                    R.box('stilt_footrest',(0,.08,-1.03),(1.2,.9,.15),wood,parent=leg)
        R.STATE['actor_additions'][actor_name]=[o for o in bpy.data.objects if o not in before]
    if role=='citizen' and data.get('r01',{}).get('source_action')=='crowd_shout':
        crowd_shout_material(rig)


def newspaper(spec):
    root=R.empty('prop_'+spec['id']);w,h=spec.get('size',[3.4,2.5])[:2]
    verts=[(-w/2,0,-h/2),(0,-.1,-h/2),(w/2,0,-h/2),(-w/2,0,h/2),(0,-.1,h/2),(w/2,0,h/2)]
    ma=R.image_material(spec.get('texture','news_opening.png'));ma.use_backface_culling=True
    R.mesh('newspaper_front',verts,[(0,1,4,3),(1,2,5,4)],ma,[(0,0),(.5,0),(1,0),(0,1),(.5,1),(1,1)],root)
    reverse=R.image_material(spec['reverse_texture']) if spec.get('reverse_texture') else ma
    reverse.use_backface_culling=True
    R.mesh('newspaper_reverse',[(x,y+.018,z) for x,y,z in verts],[(3,4,1,0),(4,5,2,1)],reverse,[(1,0),(.5,0),(0,0),(1,1),(.5,1),(0,1)],root)
    return root


def story_prop(spec):
    kind=spec['kind'];root=R.empty('prop_'+spec['id'])
    if kind=='newspaper':
        bpy.data.objects.remove(root,do_unlink=True);return newspaper(spec)
    if kind in ('firetruck','deliverytruck','elephant','umbrella','sandbag','binoculars','watergun'):
        files={'firetruck':('firetruck_ivan_klus.glb',6.0),'elephant':('elephant_google.glb',8.5),
               'umbrella':('umbrella.glb',5.2),'sandbag':('sandbag.glb',.65),
               'binoculars':('binoculars.glb',.8),'watergun':('watergun.glb',1.1),
               'deliverytruck':('deliverytruck.glb',6.0)}
        fn,height=files[kind]
        a=E.handheld_umbrella(spec.get('height',height),spec.get('color',['#346795','#9477a5','#326f45','#ac4646','#c2a465'][sum(map(ord,spec['id']))%5])) if kind=='umbrella' else asset(spec.get('asset_file',fn),spec.get('height',height))
        a.parent=root
        if kind=='firetruck':a.rotation_euler.z=math.pi/2
        if kind=='deliverytruck':a.rotation_euler.z=math.pi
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
        # Restore paint continuity on the acquired bonnet's pale conversion
        # patches. Existing body topology, headlights and windows are retained.
        for ob in a.children_recursive:
            if ob.type!='MESH' or 'solid' not in ob.name:continue
            ob.data=ob.data.copy()
            # Two disconnected, rotated pale cuboids were embedded in the
            # converted bonnet. Locate their broad faces by shape
            # after Blender validates the source, which can renumber polygons.
            # The horizontal bumper, lamps and actual yellow hood stay intact.
            attr=ob.data.color_attributes.get('Col');bad=[]
            if attr:
                for poly in ob.data.polygons:
                    c=attr.data[poly.loop_start].color
                    zs=[ob.data.vertices[vi].co.z for vi in poly.vertices]
                    tilted=(poly.center.y>18.3 and 1<poly.center.z<6 and .05<abs(poly.normal.z)<.99)
                    flat_stray=(poly.center.y>17.5 and min(zs)>3.27 and max(zs)<3.87)
                    if poly.area>.45 and min(c[:3])>.75 and (tilted or flat_stray):bad.append(poly.index)
            if bad:
                import bmesh
                bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm,geom=[bm.faces[i] for i in bad],context='FACES')
                bm.to_mesh(ob.data);bm.free();ob.data.update()
            attr=ob.data.color_attributes.get('Col')
            if not attr:continue
            for poly in ob.data.polygons:
                if poly.center.y<16.3 or poly.center.z<6.7 or poly.center.z>9.1:continue
                c=attr.data[poly.loop_start].color
                if min(c[:3])>.62:
                    for li in poly.loop_indices:attr.data[li].color=(1.0,.69,0,1)
        # Source model has integrated wheels; frame state moves the complete model.
        hood=R.empty('bus_hood_hinge',(0,6.3,3.8),root)
        # The native bus already supplies a supported closed hood.  The old
        # added slab sliced into it when animated and is removed.
        R.STATE['set_handles']['bus_hood']=hood
        R.STATE['bus_engine_smoke']=[]
        for i in range(6):
            ma=R.noise('bus_engine_smoke_'+str(i),'#38454b','#849093',3.0,1,.15)
            bs=ma.node_tree.nodes.get('Principled BSDF');bs.inputs['Alpha'].default_value=.42
            cloud=R.sphere('bus_engine_smoke_'+str(i),(0,7,4.4),(.4,.33,.27),ma,root,sub=2)
            cloud.visible_shadow=False
            R.STATE['bus_engine_smoke'].append(cloud)
    elif kind=='cup':
        import full_interior_sets as I
        a=I.teacup_asset('animated_teacup',(0,0,0),height=.65,saucer=True);a.parent=root
    elif kind=='bottle':
        a=asset('bottle.glb',1.2);a.parent=root
    elif kind=='ticket':
        import proplib
        a=proplib.build('ticket');a.parent=root
    elif kind=='book':
        import proplib
        a=proplib.build('homework');a.parent=root
    elif kind=='pie':
        # Kenney's acquired shallow lattice pie, CC0.  Diameter 2.222, height .35
        # before a baked prop scale; no icing/rose wedding-cake decorations.
        a=asset('pie_kenney.glb',.35);a.parent=root
    elif kind=='balloon':
        a=asset('balloon_google.glb',5.2);a.parent=root
        for ob in a.children_recursive:
            if ob.type=='MESH':
                ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(R.material('balloon_'+spec.get('color','#db3337'),spec.get('color','#db3337'),.22))
    elif kind=='paperboat':
        # Share the approved folded hull with the classroom's supported prop.
        import full_interior_sets as I
        a=I._paper_boat('animated_paperboat',(0,0,0));a.parent=root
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
    for i,ob in enumerate(R.STATE.get('bus_engine_smoke',[])):
        amount=ch.get('smoke',0);ob.hide_render=amount<=0
        u=(i/6+t*.25)%1
        ob.location=(.18*math.sin(i*2.1+t),7.0,4.1+4.2*u)
        sc=.26+.62*u;ob.scale=(sc,sc*.8,sc*.55)
    if R.STATE['variant']=='corridor' and 'hero_desk' in H:
        H['hero_desk'].location.y=H['hero_desk']['r01_base_loc'][1]+ch.get('corridor_desk_dy',0)
    if 'wheel' in H:H['wheel'].rotation_euler.y=math.radians(ch.get('wheel_deg',0))
    for ob,loc in R.STATE.get('rain',[]):
        ob.hide_render=ch.get('rain',0)<=0
        ob.location=(loc[0]+(t*3)%3,loc[1],(loc[2]-t*18)%17)
    if 'swim_ring' in H:H['swim_ring'].location.z=H['swim_ring'].get('waterline_base',.8)+.035*math.sin(t*3)
    for ob,xspread,phase,speed in R.STATE.get('pool_drops',[]):
        intensity=ch.get('pool_splash',0);u=(phase+t*speed)%1
        ob.hide_render=intensity<=.02
        ox,oy,oz=R.STATE['pool_drop_origin']
        ob.location=(ox+xspread*(.5+.5*u),oy-.65*u,oz+2.75*math.sin(u*math.pi)*intensity)
    for jet,phase in R.STATE.get('pool_splash_jets',[]):
        intensity=ch.get('pool_splash',0)
        jet.hide_render=intensity<=.02
        jet.scale.z=intensity*(.94+.06*math.sin(t*11+phase))
    for ob in R.STATE.get('torch_flames',[]):
        if scene.camera:
            q=(scene.camera.location-ob.matrix_world.translation).to_track_quat('Z','Y')
            if ob.parent:q=ob.parent.matrix_world.to_quaternion().inverted()@q
            ob.rotation_euler=q.to_euler()
    if R.STATE['variant']=='festival_dam':
        R.update_climax_state(scene,t,ch.get('gate_open',0),ch.get('flow_u',ch.get('gate_open',0)),
                             ch.get('flood',0),ch.get('fire',0),ch.get('smoke',ch.get('fire',0)),ch.get('stage_fire',0))
