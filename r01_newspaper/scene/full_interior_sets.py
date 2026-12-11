"""R01 full-film interior/factory sets, built with the existing author and R01 helpers.

Factories add geometry to the provided Blender scene and return named object handles.
They do not initialize R.STATE, change actor animation, or edit the three proof sets/bakes.
Coordinate contract: +Y is the principal camera side. Room rear walls are at negative Y.
Home table top=3.1, seated actor feet-base=.2, seat target=2.2.
Newsroom press center=(3.5,-2,0); editor=(-3,0,.2), tea-table=(-6.1,1.45), hero=(.2,3.8,.123).
Classroom/corridor hero desk root=(0,.8,0), yaw180, hero=(0,0,.2).
"""
from pathlib import Path
import math
import json
import random
import importlib.util

import bpy
from mathutils import Vector, Matrix
import sets as S
import sets_school as K
import r01_sets as R

DESK='13060448511'
BOOKSHELF='15077805709'
FOOD_TRAY='14281230139'
CLOCK='116789605263815'


def _capture():
    return set(bpy.data.objects)


def _all_children(root):
    out=[root]
    for child in root.children:out.extend(_all_children(child))
    return out


def _bounds(root):
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in _all_children(root) if o.type=='MESH' for c in o.bound_box]
    if not pts:raise ValueError('Asset has no mesh: '+root.name)
    return Vector(tuple(min(p[k] for p in pts) for k in range(3))),Vector(tuple(max(p[k] for p in pts) for k in range(3)))


def _fit_footprint(root,loc,width=None,depth=None):
    """Fit an imported reusable asset without replacing its geometry with a box."""
    lo,hi=_bounds(root)
    if width:root.scale.x*=width/max(.001,hi.x-lo.x)
    if depth:root.scale.y*=depth/max(.001,hi.y-lo.y)
    bpy.context.view_layer.update();lo,hi=_bounds(root)
    root.location.x+=loc[0]-(lo.x+hi.x)/2
    root.location.y+=loc[1]-(lo.y+hi.y)/2
    root.location.z+=loc[2]-lo.z
    return root


def _glb(name,filename,loc,height,yaw=0,width=None,depth=None):
    root=R.glb_asset(filename,loc,height,rot=yaw)
    root.name=name
    root['r01_reuse_source']='ep01_gravity/assets/'+filename
    if width or depth:_fit_footprint(root,loc,width,depth)
    return root


def acquired_asset(filename,height=1,name=None,loc=(0,0,0),yaw=0,width=None,depth=None):
    """Import a credited R01 asset, normalise its true floor and facing, then place it.

    The Google tea cup is published lying on its side; that correction belongs to
    the imported child transform so animated root rotations remain predictable.
    """
    path=R.STATE['project_root']/'r01_newspaper/assets'/filename
    if not path.exists():raise FileNotFoundError(path)
    before=_capture();bpy.ops.import_scene.gltf(filepath=str(path))
    imported=[o for o in bpy.data.objects if o not in before]
    root=R.empty(name or 'interior_asset_'+filename)
    normalizer=R.empty('interior_asset_normalizer',parent=root)
    for o in imported:
        if o.parent not in imported:o.parent=normalizer
    if filename=='teacup_google.glb':normalizer.rotation_euler.x=-math.pi/2
    lo,hi=_bounds(root);fac=height/max(.001,hi.z-lo.z)
    normalizer.scale=(fac,fac,fac)
    lo,hi=_bounds(root)
    normalizer.location+=Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z))
    root.location=loc;root.rotation_euler.z=math.radians(yaw)
    if width or depth:_fit_footprint(root,loc,width,depth)
    root['r01_reuse_source']='r01_newspaper/assets/'+filename
    root['r01_asset_credits']='r01_newspaper/assets/INTERIOR_REPAIR_ASSET_CREDITS.md'
    # Furniture is wood/ceramic, not bare metallic material. Preserve texture/mesh.
    for ob in imported:
        if ob.type!='MESH':continue
        for slot in ob.material_slots:
            if not slot.material or not slot.material.use_nodes:continue
            ma=slot.material.copy();slot.material=ma
            bs=ma.node_tree.nodes.get('Principled BSDF')
            if bs:
                bs.inputs['Metallic'].default_value=0
                bs.inputs['Roughness'].default_value=max(.5,bs.inputs['Roughness'].default_value)
    return root


def teacup_asset(name='editor_teacup',loc=(0,0,0),height=.65,saucer=True):
    """Light ceramic cup and actual imported plate; root base is saucer underside."""
    root=R.empty(name,loc)
    cup=acquired_asset('teacup_google.glb',height,name+'_cup',loc=(0,0,.08 if saucer else 0))
    cup.parent=root
    ceramic=R.material('repair_warm_ceramic','#e7dfcb',.42)
    for ob in _all_children(cup):
        if ob.type=='MESH':ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(ceramic)
    # Tea is a fluid surface inside the acquired cup, not substitute cup geometry.
    R.cyl(name+'_tea_surface',(0,0,height*.76+(.08 if saucer else 0)),height*.72,.018,R.material('repair_tea','#65401f',.24),parent=root,vertices=40)
    if saucer:
        plate=acquired_asset('plate_isalousberg.glb',.10,name+'_saucer',width=height*2.18,depth=height*2.18)
        plate.parent=root
        for ob in _all_children(plate):
            if ob.type=='MESH':ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(ceramic)
    return root


def _grain_wood(name,c1,c2,axis='X',rough=.62,coords='Object'):
    """Long restrained grain, avoiding the previous high-frequency orange noise."""
    key='repair_'+name
    if key in R.M:return R.M[key]
    ma=R.material(key,c1,rough);nt=ma.node_tree;bs=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord');mapping=nt.nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=(.18,7,3) if axis=='X' else (7,.18,3)
    nt.links.new(tc.outputs[coords],mapping.inputs[0])
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=2.6;tex.inputs['Detail'].default_value=3.0;tex.inputs['Roughness'].default_value=.65
    nt.links.new(mapping.outputs['Vector'],tex.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=S.hexcol(c1);ramp.color_ramp.elements[1].position=.78;ramp.color_ramp.elements[1].color=S.hexcol(c2)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=.012
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    bs.inputs['Specular IOR Level'].default_value=.24
    return ma


def _plank_floor(name,center,size,c1='#68422b',c2='#9b6947'):
    x0=center[0]-size[0]/2;y0=center[1]-size[1]/2
    seam=R.material('repair_floor_seam','#382c23',.9)
    R.box(name+'_base',(center[0],center[1],-.10),(size[0],size[1],.40),seam,bevel=0)
    wood=_grain_wood(name+'_grain',c1,c2)
    # Planks are architectural floor finish; furniture remains acquired models.
    for row in range(math.ceil(size[1]/1.25)):
        y=y0+row*1.25
        for col in range(-1,math.ceil(size[0]/6.0)+1):
            start=x0+col*6+(row%2)*3;end=min(start+6,x0+size[0]);start=max(start,x0)
            if end-start>.1:
                R.box(name+'_plank',((start+end)/2,y+.615,.112),(end-start-.035,1.21,.022),wood,bevel=.006)


def _translate_set(handles,origin,cut_start):
    offset=Vector(origin)
    if offset.length:
        handles['set_root'].location+=offset
        for group in S.CUTAWAYS[cut_start:]:group['p']=tuple(Vector(group['p'])+offset)
    return handles


def _asset(name,model_id,loc,scale=1,yaw=0):
    root=R.place(model_id,loc,scale=scale,yaw=yaw)
    root.name=name;root['r01_reuse_source']='author/assets/models/'+str(model_id)
    return root



def _school_desk(name,loc,yaw=180,footprint=(1,1)):
    root=_asset(name,DESK,loc,yaw=yaw)
    # Preserve the acquired model's geometry; assign wood only to its original brown-colored panels.
    cache=R.STATE.setdefault('full_school_desk_mesh_copies',{})
    for ob in _all_children(root):
        if ob.type!='MESH':continue
        source_name=ob.data.name
        if source_name not in cache:
            me=ob.data.copy();colors=me.color_attributes.get('Col')
            if colors:
                wood=_grain_wood('native_desk_wood','#5b3424','#9a6443',coords='Generated')
                me.materials.append(wood);index=len(me.materials)-1
                for face in me.polygons:
                    color=colors.data[face.loop_start].color
                    if color[0]>.20 and color[0]>color[1]*1.2 and color[1]>color[2]*1.4:face.material_index=index
            cache[source_name]=me
        ob.data=cache[source_name]
    # A measured XY fit preserves every acquired desk/chair component and its
    # seat/table height. Corridor callers retain the same native footprint.
    root.scale.x*=footprint[0];root.scale.y*=footprint[1]
    return root


def _tag_new(name,before,handles,notes):
    created=[o for o in bpy.data.objects if o not in before]
    root=R.empty(name+'_set_root')
    for o in created:
        if o.parent not in created:o.parent=root
    root['r01_set_name']=name
    root['r01_set_contract']=json.dumps(notes,ensure_ascii=False)
    root['r01_visual_status']='BUILT_NOT_AUTOMATICALLY_VISUALLY_APPROVED'
    handles['set_root']=root
    return handles


def _wall(name,loc,size,ma,p,n,extra=None):
    before=_capture();R.box(name,loc,size,ma,bevel=.02)
    if extra:extra()
    objects=[o for o in bpy.data.objects if o not in before]
    S.cutaway(objects,p,n)
    return objects


def _metal(name,color,rough=.35):
    ma=R.material('full_'+name,color,rough)
    ma.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.72
    return ma


def _flat_page(name,filename,loc,w=3.7,h=3.0,yaw=0,parent=None):
    ob=R.sign(filename,loc,w,h,yaw=yaw,parent=parent)
    ob.name=name;ob.rotation_euler[0]=-math.pi/2
    return ob


def _paper_stack(name,loc,w=2.8,d=2.1,layers=9,filename='news_opening.png'):
    root=R.empty(name,loc)
    paper=R.material('full_paper_edges','#e9e5d9',.9)
    for i in range(layers):
        p=R.box(name+'_sheet',(0,0,.055+i*.085),(w,d,.065),paper,bevel=.012,parent=root)
        p.rotation_euler[2]=math.radians((i%3-1)*.7)
    top=_flat_page(name+'_printed_top',filename,(0,0,.06+(layers-1)*.085+.036),w-.02,d-.02,parent=root)
    return root


def _room_ceiling(name,loc,size,ma):
    return _wall(name,loc,size,ma,(0,0,loc[2]-.15),(0,0,-1))


def _window_back(name,x,y,bottom,w,h,wood,exterior=True):
    # True opening and window bars; outside foliage is new scene geometry, never a source-frame backdrop.
    R.box(name+'_sill',(x,y+.1,bottom-.15),(w+.5,.7,.3),wood)
    R.box(name+'_lintel',(x,y,bottom+h+.15),(w+.5,.4,.3),wood)
    for dx in [-w/2,0,w/2]:R.box(name+'_mullion',(x+dx,y,bottom+h/2),(.15,.24,h),wood,bevel=.012)
    R.box(name+'_crossbar',(x,y,bottom+h*.55),(w,.24,.13),wood,bevel=.012)


def _breakfast_place_setting(name,x,y,z):
    """Actual imported breakfast: plate, eggs, bacon, toast, cup and cutlery."""
    meal=acquired_asset('breakfast_jarlanperez.glb',.65,name+'_served_breakfast',(x,y,z),width=3.0,depth=1.78)
    # Preserve all original food geometry. Only turquoise tablecloth is warmed to linen.
    for ob in _all_children(meal):
        if ob.type!='MESH':continue
        for slot in ob.material_slots:
            ma=slot.material
            if ma and ma.name.startswith('mat4'):
                bs=ma.node_tree.nodes.get('Principled BSDF')
                if bs:bs.inputs['Base Color'].default_value=S.hexcol('#b8a27c')
    return meal,meal,meal


def home_room(scene,data,origin=(0,0,0)):
    cut_start=len(S.CUTAWAYS)
    dressing=data.get('r01',{}).get('source_action') or data.get('r01',{}).get('set_dressing','breakfast')
    if dressing=='hero_pack':
        before=_capture()
        # Reuse the complete native bedroom and its bed/furniture, not a newly invented bed.
        K.bedroom(random.Random(731),{'lights':.75,'night':False})
        made=[ob for ob in bpy.data.objects if ob not in before]
        beds=[ob for ob in made if ob.name.startswith('bed_') or ob.name=='bed']
        return _translate_set(_tag_new('home_bedroom',before,{'native_bed_parts':beds,'hero_pack_mark':R.empty('hero_pack_mark',(0,0,0))},
                        {'source':'unchanged author sets_school.bedroom','dressing':'hero_pack','native_bed_center':[-8.6,-3,0],'hero':[0,0,0],'camera_side':'+Y'}),origin,cut_start)
    before=_capture();handles={}
    wood=_grain_wood('home_wood','#72472d','#a7794c',coords='Generated')
    wall=R.noise('full_home_plaster','#e4c995','#f3ddb0',3,.9,.06)
    trim=R.material('full_home_trim','#efe1bd',.7)
    _plank_floor('home_floor',(0,1),(28,24),'#744c33','#a07751')
    # Rear window is open to planted exterior rather than an opaque flat sky rectangle.
    rear=[]
    b=_capture()
    R.box('home_back_lower',(0,-7.25,1.5),(24,.5,3),wall)
    R.box('home_back_upper',(0,-7.25,10.1),(24,.5,2.4),wall)
    wide_window=dressing.startswith('breakfast_') or dressing=='opening_breakfast'
    window_x,window_w=(0,15) if wide_window else (-6,7)
    left_width=window_x-window_w/2+12;right_width=12-window_x-window_w/2
    for x,width in [(-12+left_width/2,left_width),(12-right_width/2,right_width)]:R.box('home_back_pier',(x,-7.25,6),(width,.5,6),wall)
    _window_back('home_picture_window',window_x,-7.0,3.1,window_w,5.8,wood)
    R.box('home_window_ledge',(window_x,-6.7,3.0),(window_w+.7,.8,.25),wood)
    for x in [window_x-window_w/2-.5,window_x+window_w/2+.5]:R.box('home_curtain',(x,-6.65,6.0),(.8,.25,6.0),R.material('full_home_curtain','#e1d1a7' if wide_window else '#bd512f',.9),bevel=.06)
    rear=[o for o in bpy.data.objects if o not in b];S.cutaway(rear,(0,-7,0),(0,1,0))
    for side in [-1,1]:
        x=side*12
        def dress_side(side=side,x=x):
            for z in [.3,3.2,10.6]:R.box('home_side_wood_trim',(x-side*.28,1,z),(.13,16,.2),wood,bevel=.01)
            for y in [-4.5,.5,5.5]:R.box('home_wall_rail',(x-side*.26,y,1.7),(.12,.11,2.8),wood,bevel=.01)
        _wall('home_side_wall',(x,1,5.5),(.45,16,11),wall,(x,0,0),(-side,0,0),dress_side)
    _wall('home_front_wall',(0,9.2,5.5),(24,.4,11),wall,(0,9,0),(0,-1,0))
    _room_ceiling('home_ceiling',(0,1,11.3),(24,16,.3),trim)
    if dressing=='baker_wait':
        handles['baker_armchair']=_glb('baker_wait_armchair','chair_creativetrio.glb',(0,-.35,.123),4.277,yaw=180,width=3.0,depth=2.9)
        handles['baker_seat_mark']=R.empty('baker_seat_mark',(0,0,2.2))
        # Waiting room has a small side table; the breakfast table and three seats are absent.
        handles['waiting_side_table']=_glb('waiting_side_table','table_creativetrio.glb',(3.4,.7,.123),2.177,width=2.9,depth=2.4)
        handles['waiting_cup']=teacup_asset('waiting_cup',(3.4,.7,2.33),.6)
    else:
        # The three main furniture objects are imported assets already used/credited in EP01.
        table=_glb('breakfast_table','table_creativetrio.glb',(0,2.5,.123),2.977,width=11,depth=5.4)
        handles['breakfast_table']=table
        # Keep source geometry; use a wood surface material so the table matches the breakfast reference.
        for ob in _all_children(table):
            if ob.type=='MESH':ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(wood)
        chairs=[]
        for label,x,y in [('hero',0,0),('mom',-3.5,.2),('dad',3.5,.2)]:
            chair=acquired_asset('wooden_chair_voxeldev.glb',4.277,'breakfast_'+label+'_chair',(x,y-.5,.123),yaw=180,width=2.65,depth=2.5)
            chairs.append(chair)
            mark=R.empty(label+'_seat_mark',(x,y,2.2));handles[label+'_seat_mark']=mark
        handles['breakfast_chairs']=chairs
        # Foreground/side settings leave the newspaper and hands unobstructed in the center.
        for name,x,y in [('mom',-3.8,2.35),('dad',3.8,2.35),('hero',.3,4.25)]:
            setting_before=_capture();tray,cup,plate=_breakfast_place_setting(name,x,y,3.13)
            setting_parts=[o for o in bpy.data.objects if o not in setting_before]
            setting=R.empty('breakfast_setting_'+name)
            for ob in setting_parts:
                if ob.parent not in setting_parts:ob.parent=setting
            handles['breakfast_setting_'+name]=setting
            if name=='hero':handles['breakfast_cup']=cup
            if dressing=='traffic_reader' and name=='mom':setting.location=(3.3,.15,0)
        handles['breakfast_paper_table']=_flat_page('breakfast_paper_table','news_hero_headline.png',(0,2.25,3.19),3.8,3.05)
        if dressing=='breakfast_parents':
            chairs[0].location=(-2.2,5.7,.123);chairs[0].rotation_euler.z=0
            handles['hero_seat_mark'].location=(-2.2,5.2,2.2)
            chairs[1].location.x=-.8;chairs[2].location.x=2.6
            handles['breakfast_setting_mom'].location.x+=2.7
            handles['breakfast_setting_dad'].location.x-=.9
            handles['breakfast_setting_hero'].location.x-=2.5
    handles['newspaper_stack']=_paper_stack('home_newspaper_stack',(8.6,-3.4,2.95),2.2,1.7,4)
    side_table=_glb('home_side_table','table_creativetrio.glb',(8.6,-3.4,.123),2.827,width=4.2,depth=3.1)
    shelf=_asset('home_bookshelf',BOOKSHELF,(-9.5,-4.9,.123),scale=.7,yaw=180)
    # Exterior depth visible through the window.
    R.box('home_garden_grass',(0,-55,-.18),(160,110,.2),R.noise('full_home_grass','#526c30','#8a984e',5,.95,.12))
    R.sphere('home_garden_hill',(0,-68,-4),(64,28,25),R.material('home_hill_green','#608143',.96),sub=3)
    for i,(x,y,s) in enumerate([(-9,-13,1.0),(-3,-16,1.3),(5,-14,1.1),(10,-19,1.6)]):R.tree(x,y,scale=s,seed=310+i)
    for i,x in enumerate(range(-28,29,7)):R.tree(x,-32-(i%3)*4,scale=1.5+(i%3)*.16,seed=320+i)
    R.fill_light((-5,5,10),(-2,1,3.8),850,7)
    R.fill_light((-4,-5,9),(0,2,3.5),500,6)
    return _translate_set(_tag_new('home_room',before,handles,{'table_center':[0,2.5,0],'table_top_z':3.1,'window_y':-7,'hero':[0,0,.2],'mom':[-3.5,.2,.2],'dad':[3.5,.2,.2],'seat_target_z':2.2,'camera_side':'+Y','paper_table_handle':'breakfast_paper_table; hide when actor-held paper is shown'}),origin,cut_start)


def _facade_window(name,x,y,z,w,h,frame,glass):
    R.box(name+'_glass',(x,y,z),(w,.12,h),glass,bevel=.01)
    for xx in [x-w/2,x+w/2]:R.box(name+'_side',(xx,y+.1,z),(.2,.24,h+.25),frame,bevel=.015)
    for zz in [z-h/2,z+h/2,z]:R.box(name+'_cross',(x,y+.1,zz),(w+.2,.24,.18),frame,bevel=.01)
    R.box(name+'_mullion',(x,y+.13,z),(.13,.17,h),frame,bevel=.01)


def newsroom_exterior(scene,data):
    before=_capture();handles={}
    bricks=R.brick('full_news_facade','#9c513a','#b87453','#baa68e',.72)
    stone=R.material('full_news_facade_trim','#cec7b4',.8)
    black=R.material('full_news_frame','#222e32',.5)
    glass=R.material('full_news_glass','#aeb9c2',.38)
    R.box('news_sidewalk',(0,1,-.16),(48,27,.3),R.paving('full_news_sidewalk'))
    R.box('news_road',(0,13,-.23),(62,11,.27),S.asphalt_mat('full_news_road'))
    for x in range(-27,30,6):R.box('news_road_mark',(x,13,-.08),(3.5,.13,.02),R.material('full_road_mark','#e9d985'),bevel=0)
    # Back and side volume, with front opening for the actual hinged entrance.
    R.box('news_building_rear',(0,-13,10),(27,.7,20),bricks)
    for x in [-13.5,13.5]:R.box('news_building_side',(x,-9.6,10),(.6,7.2,20),bricks)
    for x,w in [(-8.1,10.8),(8.1,10.8)]:R.box('news_front_ground',(x,-6.25,4),(w,.5,8),bricks)
    R.box('news_front_upper',(0,-6.25,14.1),(27,.5,12.2),bricks)
    for z in [.35,8.3,19.75,20.35]:R.box('news_cornice',(0,-5.94,z),(28,.95,.4),stone)
    for x in [-13,-4.6,4.6,13]:R.box('news_brick_pilaster',(x,-5.83,14),(.42,.4,11),bricks)
    for x in [-8.6,0,8.6]:_facade_window('news_upper_window',x,-5.82,14.0,5.3,7.2,black,glass)
    for x in [-8.2,8.2]:_facade_window('news_lower_window',x,-5.82,4.3,7.3,6.7,black,glass)
    R.box('news_door_shadow',(0,-6.75,3.9),(5.2,.12,7.8),R.material('full_news_door_dark','#111c1c'))
    door=R.empty('newsroom_front_door',(-2.4,-5.67,0))
    leaf=R.box('newsroom_door_leaf',(2.4,0,3.9),(4.8,.22,7.8),R.wood('full_news_door','#513b2a','#7c5937'),parent=door)
    R.box('newsroom_door_glass',(2.4,.14,5.1),(3.7,.07,3.5),glass,parent=door)
    R.sphere('newsroom_door_handle',(4.1,.28,3.2),(.13,.13,.13),R.material('full_brass','#b1914b',.3),door)
    handles['door']=door
    # Ground-level sign near z10 as agreed; roof plaque supplies the large readable establishing landmark.
    R.box('news_claim_sign_backing',(0,-5.27,10.2),(3.72,.12,4.92),stone,bevel=.02)
    handles['sign_fifty_years']=R.sign('sign_fifty_years_exterior.png',(0,-5.19,10.2),3.6,4.8,yaw=180)
    R.box('news_roof_sign_support',(0,-6.0,22.6),(15,.35,4.3),stone)
    handles['newsroom_sign']=R.sign('sign_newsroom.png',(0,-5.76,22.6),14.5,7.9,yaw=180)
    for i,(x,y) in enumerate([(-20,-7),(20,-8),(-25,-14),(25,-15)]):R.tree(x,y,scale=1.4,seed=420+i)
    _asset('news_street_bench','14874085291',(-18,-2.5,0),scale=.8,yaw=0)
    _asset('news_street_lamp','15077974482',(17.5,-2.8,0),scale=.55)
    handles['newspaper_stack']=_paper_stack('news_door_paper_bundle',(4,-4.4,0),2.8,2.0,10)
    R.fill_light((3,12,21),(0,-5,10),2400,16)
    return _tag_new('newsroom_exterior',before,handles,{'facade_y':-6,'hero':[0,1,0],'claim_sign':[0,-5.19,10.2],'camera_side':'+Y','door_hinge':[-2.4,-5.67,0],'door_rotation_channel':'absolute rotation_euler.z in radians from door_open_deg'})


def _gear(name,loc,radius,teeth,parent,metal):
    root=R.empty(name,loc,parent)
    # The source mechanism uses open spoked wheels. The previous filled disc
    # hid the mechanics behind it and read as a decorative plastic gear.
    n=48;verts=[];faces=[]
    for y,r in [(-.18,radius*.88),(-.18,radius*.66),(.18,radius*.88),(.18,radius*.66)]:
        verts.extend([(math.sin(i*math.tau/n)*r,y,math.cos(i*math.tau/n)*r) for i in range(n)])
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                      (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
    R.mesh(name+'_open_rim',verts,faces,metal,parent=root)
    for i in range(6):
        a=i*math.tau/6
        ob=R.box(name+'_spoke',(math.sin(a)*radius*.42,0,math.cos(a)*radius*.42),
                 (radius*.12,.32,radius*.64),metal,bevel=.012,parent=root)
        ob.rotation_euler[1]=a
    for i in range(teeth):
        a=i*math.tau/teeth
        ob=R.box(name+'_tooth',(math.sin(a)*radius,0,math.cos(a)*radius),(radius*.23,.5,radius*.30),metal,bevel=.035,parent=root)
        ob.rotation_euler[1]=a
    R.cyl(name+'_hub',(0,.30,0),radius*.18,.54,metal,parent=root,rot=(90,0,0),vertices=20)
    return root


def _roller(name,loc,radius,length,parent,material):
    root=R.empty(name,loc,parent)
    R.cyl(name+'_barrel',(0,0,0),radius,length,material,parent=root,rot=(0,90,0),vertices=48)
    for x in [-length/2,length/2]:R.cyl(name+'_shaft',(x,0,0),radius*.34,.55,_metal('press_axle','#787e7d'),parent=root,rot=(0,90,0),vertices=24)
    stripe=R.material('full_press_roller_mark','#534332',.4)
    R.box(name+'_registration_mark',(0,-radius*.98,0),(length*.83,.035,.14),stripe,bevel=.01,parent=root)
    return root


def newsroom_rocker_low_arms(root,drop=1.0):
    """Lower only the acquired rocker's two rails and matching front posts.

    Components are recovered through UV-split vertices without changing their
    topology. The seat, back, rockers, footprint and original GLB stay intact.
    This same derivative is used in every newsroom cut for chair continuity.
    """
    if root.get('r01_rocker_arm_drop')==drop:return root
    if 'r01_rocker_arm_drop' in root:raise ValueError('Reimport rocker before changing its derivative fit')
    bpy.context.view_layer.update();changed=[]
    for ob in _all_children(root):
        if ob.type!='MESH':continue
        ob.data=ob.data.copy();mesh=ob.data
        points=[ob.matrix_world@v.co for v in mesh.vertices]
        parent=list(range(len(points)))
        def find(i):
            while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
            return i
        def union(a,b):parent[find(a)]=find(b)
        coincident={}
        for i,p in enumerate(points):
            k=tuple(round(x,5) for x in p)
            if k in coincident:union(i,coincident[k])
            else:coincident[k]=i
        for poly in mesh.polygons:
            for j in poly.vertices[1:]:union(poly.vertices[0],j)
        groups={}
        for i in range(len(points)):groups.setdefault(find(i),[]).append(i)
        inverse=ob.matrix_world.inverted()
        for ids in groups.values():
            lo=Vector(tuple(min(points[i][k] for i in ids) for k in range(3)))
            hi=Vector(tuple(max(points[i][k] for i in ids) for k in range(3)))
            span=hi-lo;kind=None
            if 3.0<lo.z<3.1 and 3.5<hi.z<3.6 and .5<span.x<.65 and 2.6<span.y<2.9:kind='arm_rail'
            elif .6<lo.z<.7 and 3.4<hi.z<3.5 and .15<span.x<.25 and .5<span.y<.65:kind='front_post'
            if kind is None:continue
            for i in ids:
                p=points[i].copy()
                p.z-=drop if kind=='arm_rail' else drop*(p.z-lo.z)/(hi.z-lo.z)
                mesh.vertices[i].co=inverse@p
            changed.append({'part':kind,'vertices':len(ids),'before_min':list(lo),'before_max':list(hi),'drop':drop})
        mesh.update()
    if sorted(x['part'] for x in changed)!=['arm_rail','arm_rail','front_post','front_post']:
        raise ValueError('Expected exactly two imported rocker rails and two front posts')
    root['r01_derivative']='Original imported chair: rails translated down; front posts shortened from their fixed lower ends.'
    root['r01_derivative_parts']=json.dumps(changed,sort_keys=True)
    root['r01_derivative_credit']='r01_newspaper/assets/NEWSROOM_CHAIR_DERIVATIVE.md'
    root['r01_rocker_arm_drop']=drop
    return root


def newsroom_interior(scene,data):
    before=_capture();handles={}
    # The camera now looks +Y -> -Y at a source-aligned arrangement: press
    # world +X / editor world -X. This places press left and editor right.
    # The supplied source shows broad warm masonry courses below a timber
    # pitched roof. Horizontal wood cladding erased the source's brick joints.
    wall=R.brick('newsroom_sandstone_v8','#a86b37','#c18b51',mortar='#b58c68',scale=.33)
    beam=_grain_wood('news_beams_native_review','#382719','#65452e')
    roofwood=_grain_wood('news_roof_wood','#3b2418','#6e4228',coords='Generated')
    _plank_floor('pressroom_floor',(0,9),(38,42),'#80502e','#b57944')
    def back_dress():
        for x in [-17.7,-10.5,0,10.5,17.7]:R.box('pressroom_back_post',(x,-9.65,8.7),(.42,.48,17.4),beam)
        R.box('pressroom_back_tie',(0,-9.56,12.1),(36,.5,.4),beam)
    _wall('pressroom_back',(0,-10,9.2),(36.8,.5,18.4),wall,(0,-9.75,0),(0,1,0),back_dress)
    for side in [-1,1]:
        x=side*18
        def side_dress(side=side,x=x):
            for y in [-9.7,0,10,20,29.7]:R.box('pressroom_side_post',(x-side*.31,y,6.5),(.5,.4,13),beam)
        _wall('pressroom_side',(x,10,6.5),(.6,40.6,13),wall,(x-side*.3,0,0),(-side,0,0),side_dress)
    _wall('pressroom_front',(0,30.2,9.2),(36.8,.6,18.4),wall,(0,30,0),(0,-1,0))
    # Roof extends beyond every working camera, so an interior cut never sees
    # sky past an undersized roof or through 0.2-unit corner gaps.
    roof_before=_capture()
    for side in [-1,1]:
        R.mesh('pressroom_pitched_roof',[(0,-10.5,17.8),(side*18.5,-10.5,12.8),(side*18.5,31,12.8),(0,31,17.8)],[(0,1,2,3)],roofwood)
    for y in [-8,0,8,16,24]:
        for side in [-1,1]:
            beam_ob=R.box('pressroom_roof_rafter',(side*9.1,y,15.25),(18.9,.32,.32),beam,bevel=.02)
            beam_ob.rotation_euler.y=side*math.atan2(5,18.5)
    # Reuse the native author's architectural fluorescent panel construction
    # (sets_school.school_hall); its supports reach the actual pitched roof.
    lamps=K.Batch('pressroom_native_ceiling_panels')
    housing=K.mat('pressroom_lamp_housing','#8a8172',.58)
    luminous=K.emit_mat('pressroom_lamp_panel','#fff3d8',1.15)
    for x in [-5.0,5.0]:
        lamps.box((x,1.0,14.4),(5.8,1.4,.16),luminous)
        lamps.box((x,1.0,14.57),(6.05,1.65,.18),housing)
        for dx in [-2.4,2.4]:
            xx=x+dx;top=17.8-abs(xx)*5/18.5
            lamps.box((xx,1.0,(top+14.66)/2),(.065,.065,top-14.66),housing)
    lamps.build(shadows=False)
    S.cutaway([o for o in bpy.data.objects if o not in roof_before],(0,0,17.9),(0,0,-1))
    bronze=_metal('press_bronze','#aa7a3f',.38);steel=_metal('press_steel','#ab8e73',.40);iron=_metal('press_iron','#342e28',.46)
    press=R.empty('press_root',(3.5,-2,0));handles['press_root']=press
    R.box('press_foundation',(0,0,.35),(9.2,5.6,.7),iron,parent=press)
    for x in [-3.9,3.9]:
        R.box('press_main_column',(x,0,5.7),(.65,1.15,10.8),bronze,parent=press)
        R.box('press_column_foot',(x,0,.92),(1.2,2.1,.5),steel,parent=press)
        R.box('press_column_cap',(x,0,10.8),(1.3,2.0,.45),steel,parent=press)
        for z in [1.6,3.4,5.2,7,8.8,10.1]:
            for yy in [-.65,.65]:R.sphere('press_rivet',(x,yy,z),(.10,.09,.10),steel,press,sub=1)
    R.box('press_crossbeam',(0,-.25,11.25),(9.1,1.3,.48),iron,parent=press)
    # Three riveted printing cylinders restore the mechanical mass in the
    # reference. They sit in front of the narrow feed web, not behind it.
    for i,(x,z,h,r) in enumerate([(-2.2,9.0,3.8,1.02),(0,9.1,4.4,1.08),(2.2,8.7,3.6,.92)]):
        R.cyl('press_vertical_piston_'+str(i),(x,.15,z),r,h,steel,parent=press,vertices=48)
        for zz in [z-h/2,z+h/2]:R.cyl('press_piston_collar',(x,.15,zz),r*1.12,.32,iron,parent=press,vertices=40)
        for zz in [z-h*.32,z+h*.32]:
            for j in range(10):
                a=j*math.tau/10;R.sphere('piston_fastener',(x+math.sin(a)*r*.99,.15+math.cos(a)*r*.99,zz),(.085,.085,.085),bronze,press,sub=1)
    rollers=[_roller('press_roller_1',(0,.45,5.2),.72,6.3,press,steel),_roller('press_roller_2',(0,.32,3.8),.64,6.3,press,iron)]
    feed_roll=_roller('press_feed_roll',(0,-1.55,12.55),.82,3.4,press,R.material('full_paper_roll','#efe5ce',.88))
    gears=[_gear('press_gear_1',(3.0,1.98,4.55),1.95,16,press,bronze),_gear('press_gear_2',(1.85,1.98,7.25),1.03,12,press,bronze),_gear('press_gear_3',(-2.75,1.98,5.5),1.33,14,press,bronze)]
    for i,o in enumerate(rollers,1):handles['press_roller_'+str(i)]=o
    for i,o in enumerate(gears,1):handles['press_gear_'+str(i)]=o
    handles['press_rollers']=rollers+[feed_roll];handles['press_gears']=gears;handles['press_feed_roll']=feed_roll
    verts=[]
    for y,z in [(-1.55,13.37),(-.72,12.55),(-.65,8.0),(-.65,6.0),(1.19,5.2),(.98,3.8),(2.45,2.53),(4.05,2.53)]:verts.extend([(-1.55,y,z),(1.55,y,z)])
    web=R.mesh('press_paper_web',verts,[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)],R.material('full_press_web','#e9dfc6',.92),parent=press)
    handles['press_paper_web']=web
    output=_flat_page('press_paper_exit','news_opening.png',(0,3.45,2.56),3.0,3.8,yaw=180,parent=press)
    handles['press_paper_exit']=output;handles['press_paper']=output
    if any(p.get('id')=='fresh_paper' for p in data.get('r01',{}).get('props',[])):R.hide_tree(output,True)
    handles['printed_stack']=_paper_stack('press_printed_stack',(3.5,6.7,.123),3.0,3.8,16)
    handles['printed_stack'].rotation_euler.z=math.pi
    R.box('press_output_tray',(0,3.2,2.36),(5.3,3.3,.2),iron,parent=press)
    for x in [-2.5,2.5]:R.box('press_output_leg',(x,4,1.2),(.25,.25,2.3),iron,parent=press)
    ivory=R.material('press_motor_ivory','#d5d1bd',.55)
    R.box('press_motor_housing',(3.0,-.5,2.1),(1.7,1.7,2.8),ivory,parent=press)
    R.curve('press_motor_pipe',[(3,-1.9,3.6),(3,-2.3,5.5),(.9,-2.3,5.5)],.11,bronze,parent=press)
    R.box('press_control_panel',(-4.15,.1,5.8),(1.05,.32,2.4),ivory,parent=press)
    lights=[]
    for i,(color,strength) in enumerate([('#c65c37',.15),('#d6ab3b',.2),('#75bb75',.6)]):
        ma=R.material('full_motor_lamp_'+str(i),color,.32,emit=strength)
        lamp=R.sphere('press_motor_light_'+str(i),(-4.15,.32,6.5-i*.65),(.18,.10,.18),ma,press,sub=2);lights.append(lamp)
    handles['press_motor_lights']=lights;handles['motor_light']=lights[-1]
    handles['editor_chair']=newsroom_rocker_low_arms(acquired_asset('rocking_chair_creativetrio.glb',4.977,'editor_rocking_chair',(-3,-.35,.123),yaw=180,width=3.5,depth=4.7),drop=0)
    handles['tea_table']=_glb('editor_tea_table','table_creativetrio.glb',(-6.1,1.45,.123),2.3,width=2.3,depth=2.3)
    handles['teacup']=teacup_asset('editor_teacup',(-6.1,1.45,2.46),.49)
    tablewood=_grain_wood('editor_table','#674328','#9b7046',coords='Generated')
    for ob in _all_children(handles['tea_table']):
        if ob.type=='MESH':ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(tablewood)
    if any(p.get('kind')=='cup' for p in data.get('r01',{}).get('props',[])):R.hide_tree(handles['teacup'],True)
    handles['newspaper_stack']=_paper_stack('editor_newspaper_stack',(-.7,2.8,.123),2.3,1.9,11)
    handles['newspaper_stack'].rotation_euler.z=math.pi
    spare=_paper_stack('press_spare_stack',(8.5,3.2,.123),2.7,3.4,14);spare.rotation_euler.z=math.pi
    _asset('pressroom_bookshelf',BOOKSHELF,(-13.8,-7.3,0),scale=.82,yaw=180)
    R.box('press_record_sign_backing',(-4.6,-9.28,6.6),(3.1,.12,4.3),R.material('full_sign_board','#e0c98c',.8),bevel=.02)
    handles['sign_fifty_years']=R.sign('sign_fifty_years.png',(-4.6,-9.20,6.6),2.95,4.15,yaw=180)
    handles['editor_seat_mark']=R.empty('editor_seat_mark',(-3,0,2.2))
    action=data.get('r01',{}).get('source_action')
    if action in ('editor_sips','editor_side','editor_final'):
        # This close diagonal cut places the existing machine behind the
        # rocker. Keep its output tray clear of the chair's rear footprint.
        press.location=(3,-7.7,0)
        R.hide_tree(handles['tea_table'],True)
    if action in ('editor_sips','editor_side','editor_front','editor_final'):
        R.hide_tree(handles['sign_fifty_years'],True)
        for ob in bpy.data.objects:
            if ob.name.startswith('press_record_sign_backing'):
                ob.hide_render=True
    R.fill_light((0,7,12),(0,0,5),1050,7)
    R.fill_light((8,2,11),(4,-1,6),750,5)
    R.fill_light((-7,3,9),(-3,0,4),720,4)
    return _tag_new('newsroom_interior',before,handles,{'press_center':[3.5,-2,0],'press_height':13.37,'editor':[-3,0,.2],'editor_seat_z':2.2,'tea_table':[-6.1,1.45,2.46],'hero_stand':[.2,3.8,.123],'hero_dialogue':[-1,6.5,.123],'hero_kneel':[-1,6.5,-1.3518214235664938],'camera_side':'+Y','press_spin_axis':'gears.rotation_euler.y; rollers.rotation_euler.x','paper_feed_axis':'press_paper_exit.location.y, local to press_root; baseline3.45'})


def _paper_boat(name,loc):
    from imported_props_v7 import paperboat
    return paperboat(R,name=name,loc=loc)


def classroom(scene,data):
    before=_capture();handles={}
    floor=_grain_wood('class_parquet','#793f3d','#b17066')
    cream=R.noise('full_class_wall','#d5c1a1','#e9d6b7',4,.92,.05)
    timber=_grain_wood('class_panels','#633d27','#8e5e3d')
    trim=R.material('full_class_trim','#eadcc5',.7)
    R.box('class_floor',(0,-5,-.16),(25,34,.3),floor)
    # Alternate small slat directions to read as the reference's wooden parquet, not stone tiles.
    rng=random.Random(73014)
    palettes=[('#793e3d','#ae6d65'),('#874c46','#bb7c70'),('#7e4540','#b37168'),('#8b514d','#be8177')]
    meshes=[([],[]) for _ in palettes]
    block=3.0;slat=block/4;gap=.026
    for ix in range(8):
        for iy in range(10):
            bx=-12+ix*block;by=-20+iy*block
            for j in range(4):
                if (ix+iy)%2:x0,x1=bx+j*slat+gap,bx+(j+1)*slat-gap;y0,y1=by+gap,by+block-gap
                else:x0,x1=bx+gap,bx+block-gap;y0,y1=by+j*slat+gap,by+(j+1)*slat-gap
                vertices,faces=meshes[rng.randrange(len(meshes))];n=len(vertices)
                vertices.extend([(x0,y0,.004),(x1,y0,.004),(x1,y1,.004),(x0,y1,.004)]);faces.append((n,n+1,n+2,n+3))
    for i,((vertices,faces),(c1,c2))in enumerate(zip(meshes,palettes)):
        R.mesh('class_parquet_slats_'+str(i),vertices,faces,_grain_wood('parquet_slat_'+str(i),c1,c2))
    def wood_panels(y):
        # Source lower wall has broad timber rails framing cream infill.
        for x in range(-12,13,3):R.box('class_panel_stile',(x,y+.27,2.05),(.25,.30,4.1),timber,bevel=.012)
        for z in (.15,1.95,3.9):R.box('class_wainscot_rail',(0,y+.28,z),(24,.31,.25),timber,bevel=.012)
    _wall('class_back',(0,-19.2,6),(24,.4,12),cream,(0,-19,0),(0,1,0),lambda:wood_panels(-19))
    _wall('class_front',(0,9.2,6),(24,.4,12),cream,(0,9,0),(0,-1,0))
    for side in [-1,1]:
        x=side*12
        def dressing(side=side,x=x):
            R.box('class_side_wainscot',(x-side*.3,-5,1.9),(.18,28,3.8),timber)
            for y in [-14,-7,0,6]:R.box('class_side_stile',(x-side*.42,y,1.9),(.1,.12,3.8),trim,bevel=.01)
            if side==-1:
                for y in [-11,-2,6]:
                    for yy in [y-3.2,y,y+3.2]:R.box('class_window_frame',(x+.35,yy,7),(.18,.12,5.2),trim,bevel=.01)
                    for yy in [y-3.7,y+3.7]:R.box('class_red_curtain',(x+.5,yy,7),(.28,.65,5.5),R.material('full_class_curtain','#9d2e2f',.9),bevel=.06)
                    for z in [4.5,9.5]:R.box('class_window_sill',(x+.4,y,z),(.4,6.8,.14),trim,bevel=.01)
        if side==1:
            _wall('class_side',(x,-5,6),(.4,28,12),cream,(x,0,0),(-side,0,0),dressing)
        else:
            # Actual window apertures replace the opaque green rectangles.
            win_before=_capture()
            R.box('class_window_wall_lower',(x,-5,2.25),(.4,28,4.5),cream)
            R.box('class_window_wall_upper',(x,-5,10.75),(.4,28,2.5),cream)
            for lo,hi in [(-19,-14.2),(-7.8,-5.2),(1.2,2.8)]:
                R.box('class_window_wall_pier',(x,(lo+hi)/2,7),(.4,hi-lo,5),cream)
            dressing()
            S.cutaway([o for o in bpy.data.objects if o not in win_before],(x,0,0),(1,0,0))
    _room_ceiling('class_ceiling',(0,-5,12.1),(40,44,.4),trim)
    # Native reusable foliage supplies real parallax through the windows.
    R.box('class_window_ground',(-80,-5,-.15),(135.5,180,.25),R.material('class_window_grass','#80a14e',.95))
    hills=R.noise('class_window_hills','#54713a','#7c9754',2,.95,.10)
    for i,(xx,yy,sx,sy,sz) in enumerate([(-80,-20,30,45,18),(-115,25,32,40,23),(-90,-55,35,38,20)]):
        R.sphere('class_window_hill_'+str(i),(xx,yy,-3),(sx,sy,sz),hills,sub=2)
    for i,(xx,yy,sc) in enumerate([(-21,-14,1.5),(-26,-5,1.7),(-20,8,1.3),(-36,15,2.2),(-38,-20,2.0),(-49,-10,2.1),(-56,24,2.4),(-58,-37,2.1),(-42,40,2.0)]):
        R.tree(xx,yy,scale=sc,seed=817+i)
    handles['hero_desk']=_school_desk('classroom_hero_desk',(0,1.4535,0),footprint=(1.212,1.0215))
    desks=[]
    for y in [-5,-10,-15]:
        for x in [-4.5,0,4.5]:desks.append(_school_desk('classroom_background_desk',(x,y,0),footprint=(1.212,1.0215)))
    desks.append(_school_desk('bestfriend_desk',(4,1.9535,0),footprint=(1.212,1.0215)))
    handles['classroom_desks']=desks
    _asset('class_bookshelf',BOOKSHELF,(8.5,-17.1,0),scale=.72,yaw=180)
    _asset('class_clock',CLOCK,(0,-18.77,10.5),scale=.9,yaw=90)
    # Wall boards echo the colored source classroom dressing, without new readable story claims.
    for i,(x,c) in enumerate([(-8,'#82928c'),(-2.6,'#a7977c'),(8,'#98635a')]):
        R.box('class_noticeboard_frame',(x,-18.77,7.1),(3.5,.12,3.8),timber,bevel=.015)
        R.box('class_noticeboard',(x,-18.69,7.1),(3.25,.03,3.55),R.material('full_class_poster_'+str(i),c,.9),bevel=.005)
    handles['paper_boats']=[_paper_boat('paper_boat_'+str(i),(x,2.2,3.05)) for i,x in enumerate([-.7,0,.7])]
    action=data.get('r01',{}).get('source_action')
    if action=='friend_turns':
        handles['paper_boats'][0].location=(4,2.2,3.05)
        for boat in handles['paper_boats'][1:]:R.hide_tree(boat,True)
    elif action=='bullies_laugh':
        for boat in handles['paper_boats']:R.hide_tree(boat,True)
    if any(p.get('kind')=='paperboat' for p in data.get('r01',{}).get('props',[])):
        for boat in handles['paper_boats']:R.hide_tree(boat,True)
    R.fill_light((1,4,11),(0,-3,3.6),1100,8)
    R.fill_light((-10,-3,9),(0,-4,4),850,6)
    for ob in bpy.data.objects:
        if ob not in before and ob.type=='LIGHT':ob.data.color=(1.0,.92,.80)
    return _tag_new('classroom',before,handles,{'hero':[0,0,.2],'hero_desk_root':[0,1.4535,0],'desk_yaw_deg':180,'desk_xy_fit':[1.212,1.0215],'bully_marks':[[-1.62,-.88,0],[.01,-2.32,0],[2,-1.58,0]],'bestfriend':[4,.5,0],'back_rows_y':[-5,-10,-15],'camera_side':'+Y','paper_boats':'Three acquired vinish.dev folded meshes; root runtime owns their world/held animation.'})


def corridor(scene,data):
    before=_capture();handles={};cut_start=len(S.CUTAWAYS)
    native_before=_capture()
    # Full native author hallway supplies lockers, doors, mounted fittings and light panels.
    K.school_hall(random.Random(730),{'lights':.32,'night':False})
    native_objects=[o for o in bpy.data.objects if o not in native_before]
    root=R.empty('native_school_corridor_transform',(0,-44,0));root.rotation_euler[2]=math.pi/2
    for o in native_objects:
        if o.parent not in native_objects:o.parent=root
    transform=Matrix.Translation(Vector((0,-44,0)))@Matrix.Rotation(math.pi/2,4,'Z')
    for group in S.CUTAWAYS[cut_start:]:
        group['p']=tuple(transform@Vector(group['p']))
        group['n']=tuple(transform.to_3x3()@Vector(group['n']))
    # Recolor copies by slot so the architecture is recognizably the warm hallway in the source.
    floor=R.noise('full_corridor_floor','#bda678','#e0cc9f',7,.82,.09)
    plaster=R.noise('full_corridor_plaster','#b7ae98','#d3c6ab',3,.85,.04)
    locker=R.material('full_corridor_locker','#214375',.6)
    ceiling=R.noise('corridor_ceiling_warm','#c7bea2','#e1d5b8',38,.9,.025)
    grid=R.material('repair_corridor_grid','#aaa38e',.78)
    door=R.material('full_corridor_door','#306859',.55)
    for o in native_objects:
        if o.type!='MESH':continue
        for slot in o.material_slots:
            if not slot.material:continue
            name=slot.material.name
            if name.startswith('hall_floor'):slot.material=floor
            elif name.startswith(('wall_lower_s','wall_lower_n')):slot.material=plaster
            elif name.startswith(('wall_upper','end_wall')):slot.material=R.material('corridor_upper_warm','#e1d4b4',.85)
            elif name=='ceiling':slot.material=ceiling
            elif name=='grid':slot.material=grid
            elif name.startswith(('locker_s','locker_n')) and 'dark' not in name:slot.material=locker
            elif name.startswith('end_door'):slot.material=door
            elif name.startswith('end_window'):
                slot.material=R.material('repair_corridor_end_glass','#aec6c4',.6,emit=.12)
            elif name.startswith('door_glass'):
                slot.material=R.material('repair_corridor_door_glass','#96aba9',.6,emit=.05)
    # Complete the native longitudinal ceiling grid with cross rails. These are
    # building finish members, while all locker and furniture meshes remain native.
    ceiling_before=_capture()
    for y in range(-108,21,3):R.box('corridor_ceiling_crossrail',(0,y,11.96),(18,.08,.045),grid,bevel=0)
    for x in range(-9,10,3):R.box('corridor_ceiling_longrail',(x,-44,11.94),(.08,128,.045),grid,bevel=0)
    S.cutaway([o for o in bpy.data.objects if o not in ceiling_before],(0,0,12),(0,0,-1))
    handles['corridor_architecture']=root
    action=data.get('r01',{}).get('source_action')
    desk_loc=(-5.5,.8,0) if action in ('friends_doubt','friends_disbelieve','hero_defends') else (0,.8,0)
    handles['corridor_desk']=_school_desk('corridor_isolated_desk',desk_loc)
    handles['hero_desk']=handles['corridor_desk']
    # A readable school notice board close enough to break the long wall rhythm.
    R.box('corridor_noticeboard_frame',(-7.25,-10,6.1),(.2,5.3,4.3),R.material('full_corridor_notice_trim','#695139'))
    R.box('corridor_noticeboard',(-7.11,-10,6.1),(.08,4.9,3.9),R.material('full_corridor_cork','#b78a57'))
    for i in range(5):
        y=-11.8+i*.85;R.box('corridor_notice_paper',(-7.03,y,6.2+(i%2)*.45),(.025,.65,1.3),R.material('full_corridor_paper_'+str(i),['#e7d9aa','#cddbd6','#d9c5b8','#eadcbf','#c9d2b3'][i]),bevel=.005)
    handles['paper_boats']=[]
    R.fill_light((0,4,10),(0,-3,3.8),550,8)
    for ob in bpy.data.objects:
        if ob not in before and ob.type=='LIGHT':ob.data.color=(1.0,.94,.84)
    return _tag_new('corridor',before,handles,{'hero':[0,0,.2],'hero_desk_root':[0,.8,0],'teacher':[-3.5,1.5,0],'distant_students_y':[-10,-16],'rear_end_door_y':-108,'hallway_axis':'Y','native_reuse':'sets_school.school_hall, rotated+90deg aboutZ andtranslatedY-44; cutaway planes transformed with geometry. Long axis now recedes behind the teacher, not behind the camera.','camera_side':'+Y'})
