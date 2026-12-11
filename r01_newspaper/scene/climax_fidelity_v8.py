"""Reference-measured reconstruction confined to the independent climax proof.

The source project is unavailable. This is an explicit proof-specific layout,
not a claim of the original scene. All acquired furniture/props retain their
source meshes; only story architecture, water VFX and cameras are reconstructed.
The regular F3832/F3927 stage and the F4125 close fracture are untouched.
"""
import math

STAGE_OLD=(-19.0,-27.0)
STAGE_NEW=(-3.1094,-25.6907)
STAGE_X_SCALE=1.20
STAGE_TOP=3.80
STAGE_LIFT=STAGE_TOP-2.0
INSERT_CAMERA=dict(pos=[-2.8116415265,-48.3399352129,22.1852493746],
                   target=[-5.2010505428,-26.0,2.6587850116],
                   roll=-2.7269021469,fov=45.0,sx=0.,sy=0.)
CURTAIN_FIT=((-7.2383934,3.8013527),(1.9799969,3.8013527))
CURTAIN_BOTTOM=3.9168294
CURTAIN_TOP=9.6548889
WHEEL_DX=5.5
OUTLETS=(-2.2,5.5,13.2)
OVERVIEW=dict(tx=-3.9069,ty=-29.0,tz=7.0,dist=136.0,az=180.0,
              el=51.9094,fov=37.6274,sy=-.13096)
CROWD_MARKS=[
 (-.641,-42.554,'teacher'),(-8.686,-42.771,'dad'),(4.500,-43.959,'mom'),
 (-15.190,-48.939,'ben'),(-22.069,-43.150,'fogg'),(8.795,-41.679,'lunchlady'),
 (-13.758,-42.390,'skye'),(14.252,-47.340,'gary'),(-9.870,-39.853,'dad'),
 (-16.947,-44.388,'mom'),(-7.533,-48.168,'ben'),(.732,-48.887,'skye'),
 (5.917,-48.682,'fogg'),(11.574,-50.613,'mom'),(3.525,-54.124,'gary'),
 (-7.053,-53.049,'lunchlady'),(-15.688,-52.606,'ben'),(-4.359,-46.243,'dad')]


def stage_point(p,scale_x=True):
    return (STAGE_NEW[0]+(p[0]-STAGE_OLD[0])*(STAGE_X_SCALE if scale_x else 1),
            STAGE_NEW[1]+p[1]-STAGE_OLD[1],p[2])


def _camera(values):
    az,el=map(math.radians,(values['az'],values['el']))
    target=[values[k] for k in ('tx','ty','tz')];dist=values['dist']
    return dict(pos=[target[0]-dist*math.sin(az)*math.cos(el),
                     target[1]+dist*math.cos(az)*math.cos(el),
                     target[2]+dist*math.sin(el)],target=target,roll=0.,
                fov=values['fov'],sx=values.get('sx',0.),sy=values.get('sy',0.))


def fit_bake(data):
    """Absolute camera/cast adapter, called after the native wheel contact fit."""
    if data.get('r01',{}).get('proof')!='climax':return data
    if data['r01'].get('climax_layout_v8'):return data
    for i,frame in enumerate(data['frames']):
        frame['cam']['pos']=list(frame['cam']['pos'])
        frame['cam']['target']=list(frame['cam']['target'])
        hero=frame.get('actors',{}).get('hero')
        if hero:hero['loc'][0]+=WHEEL_DX
        if i<102:
            frame['cam']['pos'][0]+=WHEEL_DX
            frame['cam']['target'][0]+=WHEEL_DX
        elif i<124:
            u=(i-102)/21
            frame['cam']=dict(pos=[5.40,-8.7+.25*u,3.50],target=[5.5,-.6,3.0],
                              roll=0.,fov=50.,sx=0.,sy=0.)
        elif i<150:
            # The source side cut follows the water through the downstream
            # basin. This is a measured-layout estimate awaiting native QA.
            u=(i-124)/25
            frame['cam']=_camera(dict(tx=-1.2,ty=-17.0,tz=5.5,
                dist=91.-2*u,az=223.-2*u,el=42.,fov=49.,sy=-.045))
        elif i<192:
            u=(i-150)/41;v=dict(OVERVIEW)
            v['dist']=141.-5*u;v['sy']=-.112-.01896*u
            frame['cam']=_camera(v)
        elif i<225:
            # Local210 source: four board corners, curtain endpoints and floor
            # depth constrain this lens. The source insert is almost locked.
            frame['cam']={k:list(v) if isinstance(v,list) else v
                          for k,v in INSERT_CAMERA.items()}
        else:
            # Preserve the reaction lens relative to the relocated leader.
            for key in ('pos','target'):
                frame['cam'][key][0]+=CROWD_MARKS[0][0]+2
                frame['cam'][key][1]+=CROWD_MARKS[0][1]+42
    data['r01']['climax_layout_v8']={
        'scope':'climax proof only; source project unavailable; NOT_EXACT',
        'stage_center':list(STAGE_NEW),'stage_width_scale':STAGE_X_SCALE,
        'stage_top':STAGE_TOP,'curtain_insert':'local210 landmarks; native QA required',
        'outlet_centers':list(OUTLETS),'wheel_translation_x':WHEEL_DX,
        'overview_source_landmarks':'local190 wall and clear stage; local160 flood front',
        'crowd_count':len(CROWD_MARKS)}
    data['r01']['wheel_center']=[-12+WHEEL_DX,4.7,21.2]
    placement=data['r01'].get('wheel_hero_placement')
    if placement:
        placement['xy']=list(placement['xy']);placement['xy'][0]+=WHEEL_DX
    return data


def _stage_layout(R):
    import bpy
    from mathutils import Matrix,Vector
    selected=[]
    prefixes=('stage','curtain','festival_sign_','r01_sign_sign_festival_today',
              'fallen_torch_imported')
    for ob in list(bpy.data.objects):
        if ob.name.startswith(prefixes):
            if ob.name.startswith(('stage_side_wash','stage_connected_wash')):continue
            selected.append(ob)
    roots=[o for o in selected if o.parent not in selected]
    matrix=Matrix.Translation(Vector((STAGE_NEW[0],STAGE_NEW[1],0)))@Matrix.Diagonal((STAGE_X_SCALE,1,1,1))@Matrix.Translation(Vector((19,27,0)))
    for ob in roots:ob.matrix_world=matrix@ob.matrix_world
    # The platform top also constrains the clear source wide, where the old
    # two-unit floor projected about twenty pixels too low. Its body still
    # meets the ground; the later water covers the bottom of the fascia.
    stage=bpy.data.objects.get('stage')
    if stage:stage.scale.z*=STAGE_TOP/2.;stage.location.z=STAGE_TOP/2.
    for ob in roots:
        if ob.name.startswith(('stage_floor_board','stage_terracotta_floor_v8',
                               'fallen_torch_imported')):ob.location.z+=STAGE_LIFT
    step=bpy.data.objects.get('stage_front_step')
    if step:
        step.scale.x*=17./9.;step.scale.y*=2.2/1.6
        step.scale.z*=2.1/1.04;step.location.y=STAGE_NEW[1]-7.1
        step.location.z=1.05
    # The four real acquired footlights are evenly spaced in the clear source
    # proof wide. Their topology is unchanged; only their placements differ.
    for ob in roots:
        if ob.name.startswith('stage_spotlight_') and ob.type=='EMPTY':
            i=int(ob.name.split('_')[2]);ob.location.x=STAGE_NEW[0]+(-7.5,-3.2,3.2,7.5)[i]
            ob.location.y=STAGE_NEW[1]-6.55;ob.location.z=2.10
            ob.scale=(1.15,1.15,1.15)
    # Fit the original cloth vertices, preserving all folds and topology.
    # The top remains attached to a real rod; the lower edge meets the deck.
    curtains=sorted((o for o in roots if o.name.startswith('stage_curtain_folds')),
                    key=lambda o:sum((o.matrix_world@v.co).x for v in o.data.vertices))
    for ob,(cx,width) in zip(curtains,CURTAIN_FIT):
        verts=[ob.matrix_world@v.co for v in ob.data.vertices]
        lo=min(v.x for v in verts);hi=max(v.x for v in verts)
        inv=ob.matrix_world.inverted()
        for vertex,p in zip(ob.data.vertices,verts):
            u=(p.x-lo)/max(.001,hi-lo);v=(p.z-2.)/8.
            p.x=cx+(u-.5)*width;p.z=CURTAIN_BOTTOM+v*(CURTAIN_TOP-CURTAIN_BOTTOM)
            vertex.co=inv@p
    for ob in roots:
        if ob.name.startswith(('curtain_rod','curtain_roof_hanger')):R.hide_tree(ob,True)
    rodmat=R.material('climax_curtain_brass_v8','#c4ab30',.35,.32)
    for cx,width in CURTAIN_FIT:
        R.cyl('climax_curtain_rod_v8',(cx,STAGE_NEW[1]-.3,CURTAIN_TOP+.10),
              .065,width+.45,rodmat,rot=(0,90,0),vertices=12)
        for dx in (-width/2,width/2):
            R.cyl('climax_curtain_hanger_v8',(cx+dx,STAGE_NEW[1]-.3,10.28),
                  .045,1.03,rodmat,vertices=10)
    chairs=[]
    for ob,xy,i,corners in R.STATE.get('stage_chairs_v7',[]):
        p=stage_point((*xy,0));chairs.append((ob,p[:2],i,corners))
    R.STATE['stage_chairs_v7']=chairs
    stage_ids=set()
    for key in ('fires','smokes'):
        rows=[]
        for ob,loc,scale,i in R.STATE.get(key,[]):
            if loc[0]<-8 and loc[1]>-35:
                loc=stage_point(loc);loc=(loc[0]+2.23,loc[1],loc[2]+STAGE_LIFT)
                if key=='fires':stage_ids.add(i)
            # Source-visible foreground fire anchors, back-projected from
            # local160 onto the plaza rather than placed at the old close lens.
            anchors={3:(-23.097,-39.958),4:(-26.080,-60.111),
                     5:(-12.810,-56.174),6:(.626,-57.668),7:(15.994,-67.105),
                     8:(18.438,-42.834),9:(18.409,-27.669)}
            j=(i-70)//3 if key=='fires' else i-80
            if (key=='fires' and i>=70 or key=='smokes' and i>=80) and j in anchors:
                x,y=anchors[j]
                loc=(x+(((i-70)%3)-1)*1.45 if key=='fires' else x,y,loc[2])
            rows.append((ob,loc,scale,i))
        R.STATE[key]=rows
    R.STATE['climax_stage_fire_ids_v8']=stage_ids
    steam=[]
    for ob,loc,i in R.STATE.get('steam',[]):
        if loc[0]<-8 and loc[1]>-35:
            loc=stage_point(loc);loc=(loc[0]+2.23,loc[1],loc[2]+STAGE_LIFT)
        steam.append((ob,loc,i))
    R.STATE['steam']=steam
    R.STATE['stage_center']=STAGE_NEW
    # Use the licensed, unmodified comic font acquired for the lottery sign.
    font=bpy.data.fonts.load(str(R.STATE['project_root']/'r01_newspaper/graphics/fonts/Bangers-Regular.ttf'),check_existing=True)
    for ob in roots:
        if ob.name.startswith('festival_sign_text_v8'):
            ob.data.font=font;ob.data.shear=0;ob.data.size=1.72
            ob.scale.x=1.;bpy.context.view_layer.update()
            ob.scale.x=4.55/max(.001,ob.dimensions.x)
        if ob.name.startswith(('festival_sign_back_v8','festival_sign_board_seam_v8')):
            ob.scale.x*=.67
    return roots


def _dam_front(R):
    import bpy,random
    from dam_surface_v7 import rock_material,rock_chunk,rust_material,surface_uv
    old=[]
    hidden_prefixes=('dam_side_pier','dam_outlet_header','dam_outlet_sill',
        'dam_facing_fractured_rock','outlet_header_fractured_rock','outlet_sill_fractured_rock',
        'outlet_tunnel_floor','tunnel_rear_shadow','side_outlet_header','side_outlet_sill',
        'side_outlet_tunnel','side_outlet_rear','side_outlet_rock','side_sluice_',
        'sluice_gate','gate_guides','gate_rivet','outlet_bonded_jamb','outlet_rock_',
        'reservoir_pressure_seam','rail_post','post_cap','railing','crest_observation_ledge')
    for ob in list(bpy.data.objects):
        if ob.name.startswith(hidden_prefixes):R.hide_tree(ob,True);old.append(ob)
        if ob.name.startswith('model_15077974482') and ob.parent is None and ob.location.z>15:
            R.hide_tree(ob,True);old.append(ob)
    root=R.empty('climax_dam_front_v8')
    rock=rock_material(R);rust=rust_material(R)
    mortar=R.material('climax_dam_deep_joints_v8','#29352f',.95)
    # An architectural wall with three actual small through-openings, observed
    # on the right half of the source dam. No facade plane covers the mouths.
    R.box('climax_dam_lower_header_structure_v8',(0,3,5.85),(46,7,4.3),mortar,parent=root,bevel=0)
    # A real narrow water fracture crosses the upper wall, as visible in the
    # wide source. Both the structural backing and face courses stop at it.
    for a,b in ((-23,-.83),(-.20,23)):
        R.box('climax_dam_upper_header_structure_v8',((a+b)/2,3,13),(b-a,7,10),mortar,parent=root,bevel=0)
    edges=[-23]
    for x in OUTLETS:edges.extend((x-1.5,x+1.5))
    edges.append(23)
    piers=[]
    for a,b in zip(edges[::2],edges[1::2]):
        R.box('climax_dam_lower_pier_v8',((a+b)/2,3,1.85),(b-a,7,3.7),mortar,parent=root,bevel=0)
        piers.append((a,b))
    rng=random.Random(4347)
    for row in range(9):
        z=1.0+row*2.0
        spans=piers if z<3.7 else [(-23,23)] if z<8 else [(-23,-.83),(-.20,23)]
        for span,(left,right) in enumerate(spans):
            x=left
            while x<right-.05:
                width=min(rng.uniform(3.0,5.1),right-x)
                if width<.2:break
                ob=rock_chunk(R,'climax_dam_course_v8',(x+width/2,-.53,z+rng.uniform(-.08,.08)),
                              (width*.49,.65,1.01),rock,4347+row*37+int(x*7))
                if z>=8:
                    for vertex in ob.data.vertices:
                        world_x=vertex.co.x+ob.location.x
                        if right<=-.83:vertex.co.x=min(world_x,-.83)-ob.location.x
                        if left>=-.20:vertex.co.x=max(world_x,-.20)-ob.location.x
                ob.parent=root;x+=width
    seam=R.material('climax_wide_fracture_water_v8','#3a8ca3',.18,emit=.22)
    R.box('climax_through_fracture_water_v8',(-.515,1.8,13),(.61,3.6,9.95),seam,parent=root,bevel=.05)
    moss=R.noise('climax_crest_moss_v8','#465524','#879847',.9,.94,.12)
    for i in range(23):
        ob=rock_chunk(R,'climax_dam_moss_cap_v8',(-22+i*2,-.48,18.05),(1.10,.95,.55),moss,7300+i)
        ob.parent=root
    gates=[]
    for i,x in enumerate(OUTLETS):
        gate=R.box('climax_small_sluice_v8',(x,-1.40,2.15),(3.5,.38,4.3),rust,parent=root,bevel=.08)
        surface_uv(gate,3.8);gates.append(gate)
        # Individual rear darkness retains true recess depth behind each mouth.
        R.box('climax_mouth_depth_v8',(x,6.6,1.8),(2.95,.08,3.6),R.material('climax_mouth_dark_v8','#0b1b1e'),parent=root,bevel=0)
    signma=R.wood('climax_dam_plaque_v8','#624c31','#826448')
    R.box('climax_dam_name_plaque_v8',(5.5,-1.61,8.4),(3.8,.12,2.1),signma,parent=root,bevel=.03)
    font=bpy.data.fonts.load(str(R.STATE['project_root']/'r01_newspaper/graphics/fonts/Bangers-Regular.ttf'),check_existing=True)
    for body,z in (('ĐẬP HỒ',8.91),('THỊ TRẤN',8.03)):
        curve=bpy.data.curves.new('climax_dam_name_v8','FONT');curve.body=body
        curve.font=font;curve.size=.78;curve.align_x='CENTER';curve.align_y='CENTER'
        ob=bpy.data.objects.new('climax_dam_name_v8',curve);bpy.context.scene.collection.objects.link(ob)
        ob.location=(5.5,-1.685,z);ob.rotation_euler.x=math.pi/2;ob.parent=root
        curve.materials.append(R.material('climax_dam_letters_v8','#e9d8ad',.85))
    # Narrow, treaded masonry stairs seen descending diagonally from left.
    stepmat=R.material('climax_stair_stone_v8','#a1a8a5',.9)
    for j in range(43):
        u=j/42
        R.box('climax_dam_stair_v8',(-22.7+18.5*u,-2.05,17.9*(1-u)),(.60,1.12,.22),stepmat,parent=root,bevel=.02)
    for x in (-20,-9,9,20):R.place('15077974482',(x,5,18),scale=.34)
    # Preserve the original actual wheel assembly and its continuous contact
    # solution: translate wheel, hero and both wheel cameras together.
    wheel_names=('valve_wheel','valve_axle','valve_bearing','valve_pedestal','valve_rusted_backplate')
    for ob in list(bpy.data.objects):
        if ob.parent is None and ob.name.startswith(wheel_names):ob.location.x+=WHEEL_DX
    R.STATE['climax_dam_front_v8']={'root':root,'gates':gates,'hidden':old}


def build(R,data):
    if data.get('r01',{}).get('proof')!='climax' or R.STATE.get('climax_fidelity_v8'):return
    import bpy
    _stage_layout(R);_dam_front(R)
    ground=R.STATE.get('festival_ground')
    if ground:ground.scale.y*=1.9;ground.location.y=-53.
    # Real pre-acquired elephant, missing entirely from the old proof crowd.
    from full_sets import asset
    elephant=asset('elephant_google.glb',8.5)
    elephant.name='climax_acquired_elephant_v8';elephant.location=(-19,-52.5,0)
    elephant.rotation_euler.z=math.pi*1.5
    elephant['scope']='climax proof; retained acquired Google elephant mesh'
    import climax_water_v8
    climax_water_v8.build(R)
    R.STATE['climax_fidelity_v8']=True


def update(R,scene,t,data):
    if not R.STATE.get('climax_fidelity_v8'):return
    info=R.STATE['climax_dam_front_v8']
    gate=max(0.,min(1.,(t-3.5)/.55))
    for o in info['hidden']:R.hide_tree(o,True)
    for o in info['gates']:o.location.z=2.15+4.55*gate
    import climax_water_v8
    climax_water_v8.update(R,scene,float(t))
