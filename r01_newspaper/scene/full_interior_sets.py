"""R01 full-film interior/factory sets, built with the existing author and R01 helpers.

Factories add geometry to the provided Blender scene and return named object handles.
They do not initialize R.STATE, change actor animation, or edit the three proof sets/bakes.
Coordinate contract: +Y is the principal camera side. Room rear walls are at negative Y.
Home table top=3.1, seated actor feet-base=.2, seat target=2.2.
Newsroom press center=(-5,-2,0); editor=(4,0,.2), tea-table=(4,3), hero=(-1.7,3,0).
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


def _asset(name,model_id,loc,scale=1,yaw=0):
    root=R.place(model_id,loc,scale=scale,yaw=yaw)
    root.name=name;root['r01_reuse_source']='author/assets/models/'+str(model_id)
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
    """Reuse the supplied native food-tray model and EP01 mug, with served-food dressing.
    The simple served-food forms follow the author's dining_room set dressing, not a claimed downloaded asset.
    """
    tray=_asset(name+'_tray',FOOD_TRAY,(x,y,z),scale=.63,yaw=0)
    cup=_glb(name+'_mug','cup_milkandbanana.glb',(x+1.15,y+.1,z),.65)
    # Existing author dining-room vocabulary: flat served-food/plate geometry, adapted to breakfast colors.
    plate=R.material('full_breakfast_plate','#fff7e5',.35)
    egg=R.material('full_breakfast_egg','#fff8c9',.5)
    yolk=R.material('full_breakfast_yolk','#f2bc32',.42)
    toast=R.material('full_breakfast_toast','#b87734',.65)
    dish=R.cyl(name+'_plate',(x,y,z+.11),.68,.06,plate,vertices=40)
    R.sphere(name+'_egg',(x+.13,y,z+.2),(.38,.3,.055),egg,sub=2)
    R.sphere(name+'_yolk',(x+.18,y,z+.25),(.15,.15,.055),yolk,sub=2)
    R.box(name+'_toast',(x-.38,y+.12,z+.22),(.42,.5,.08),toast,bevel=.045,rot=(0,0,-9))
    return tray,cup,dish


def home_room(scene,data):
    dressing=data.get('r01',{}).get('source_action') or data.get('r01',{}).get('set_dressing','breakfast')
    if dressing=='hero_pack':
        before=_capture()
        # Reuse the complete native bedroom and its bed/furniture, not a newly invented bed.
        K.bedroom(random.Random(731),{'lights':.75,'night':False})
        made=[ob for ob in bpy.data.objects if ob not in before]
        beds=[ob for ob in made if ob.name.startswith('bed_') or ob.name=='bed']
        return _tag_new('home_bedroom',before,{'native_bed_parts':beds,'hero_pack_mark':R.empty('hero_pack_mark',(0,0,0))},
                        {'source':'unchanged author sets_school.bedroom','dressing':'hero_pack','native_bed_center':[-8.6,-3,0],'hero':[0,0,0],'camera_side':'+Y'})
    before=_capture();handles={}
    wood=R.wood('full_home_wood','#89562f','#bc8652')
    floor=R.wood('full_home_floor','#a26942','#cf9c68')
    wall=R.noise('full_home_plaster','#e4c995','#f3ddb0',3,.9,.06)
    trim=R.material('full_home_trim','#efe1bd',.7)
    R.box('home_floor',(0,1,-.18),(28,24,.35),floor,bevel=.01)
    # Rear window is open to planted exterior rather than an opaque flat sky rectangle.
    rear=[]
    b=_capture()
    R.box('home_back_lower',(0,-7.25,1.5),(24,.5,3),wall)
    R.box('home_back_upper',(0,-7.25,10.1),(24,.5,2.4),wall)
    for x in [-9.4,9.4]:R.box('home_back_pier',(x,-7.25,6),(5.2,.5,6),wall)
    _window_back('home_picture_window',0,-7.0,3.1,13.5,5.8,wood)
    R.box('home_window_ledge',(0,-6.7,3.0),(14.2,.8,.25),wood)
    for x in [-7.3,7.3]:R.box('home_curtain',(x,-6.65,6.0),(.8,.25,6.0),R.material('full_home_curtain','#bd512f',.9),bevel=.06)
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
        handles['baker_armchair']=_glb('baker_wait_armchair','chair_creativetrio.glb',(0,-.35,0),4.4,yaw=180,width=3.0,depth=2.9)
        handles['baker_seat_mark']=R.empty('baker_seat_mark',(0,0,2.2))
        # Waiting room has a small side table; the breakfast table and three seats are absent.
        handles['waiting_side_table']=_glb('waiting_side_table','table_creativetrio.glb',(3.4,.7,0),2.3,width=2.9,depth=2.4)
        handles['waiting_cup']=_glb('waiting_cup','cup_milkandbanana.glb',(3.4,.7,2.33),.65)
    else:
        # The three main furniture objects are imported assets already used/credited in EP01.
        table=_glb('breakfast_table','table_creativetrio.glb',(0,2.5,0),3.1,width=11,depth=5.4)
        handles['breakfast_table']=table
        # Keep source geometry; use a wood surface material so the table matches the breakfast reference.
        for ob in _all_children(table):
            if ob.type=='MESH':ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(wood)
        chairs=[]
        for label,x,y in [('hero',0,0),('mom',-3.5,.2),('dad',3.5,.2)]:
            chair=_glb('breakfast_'+label+'_chair','chair_creativetrio.glb',(x,y-.5,0),4.4,yaw=180,width=2.65,depth=2.65)
            chairs.append(chair)
            mark=R.empty(label+'_seat_mark',(x,y,2.2));handles[label+'_seat_mark']=mark
        handles['breakfast_chairs']=chairs
        # Foreground/side settings leave the newspaper and hands unobstructed in the center.
        for name,x,y in [('mom',-3.65,2.0),('dad',3.65,2.0),('hero',-2.4,4.0)]:
            tray,cup,plate=_breakfast_place_setting(name,x,y,3.13)
            if name=='hero':handles['breakfast_cup']=cup
        handles['breakfast_paper_table']=_flat_page('breakfast_paper_table','news_hero_headline.png',(0,2.25,3.19),3.8,3.05)
    handles['newspaper_stack']=_paper_stack('home_newspaper_stack',(8.6,-3.4,2.95),2.2,1.7,4)
    side_table=_glb('home_side_table','table_creativetrio.glb',(8.6,-3.4,0),2.95,width=4.2,depth=3.1)
    shelf=_asset('home_bookshelf',BOOKSHELF,(-9.5,-4.9,0),scale=.7,yaw=180)
    # Exterior depth visible through the window.
    R.box('home_garden_grass',(0,-16,-.18),(31,18,.2),R.noise('full_home_grass','#526c30','#8a984e',5,.95,.12))
    for i,(x,y,s) in enumerate([(-9,-13,1.0),(-3,-16,1.3),(5,-14,1.1),(10,-19,1.6)]):R.tree(x,y,scale=s,seed=310+i)
    R.fill_light((0,6,10),(0,1,3.8),2100,10)
    R.fill_light((-4,-5,9),(0,2,3.5),1300,8)
    return _tag_new('home_room',before,handles,{'table_center':[0,2.5,0],'table_top_z':3.1,'window_y':-7,'hero':[0,0,.2],'mom':[-3.5,.2,.2],'dad':[3.5,.2,.2],'seat_target_z':2.2,'camera_side':'+Y','paper_table_handle':'breakfast_paper_table; hide when actor-held paper is shown'})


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
    handles['sign_fifty_years']=R.sign('sign_fifty_years_exterior.png',(0,-5.66,10.2),3.6,4.8,yaw=180)
    R.box('news_roof_sign_support',(0,-6.0,22.6),(15,.35,4.3),stone)
    handles['newsroom_sign']=R.sign('sign_newsroom.png',(0,-5.76,22.6),14.5,7.9,yaw=180)
    for i,(x,y) in enumerate([(-20,-7),(20,-8),(-25,-14),(25,-15)]):R.tree(x,y,scale=1.4,seed=420+i)
    _asset('news_street_bench','14874085291',(-18,-2.5,0),scale=.8,yaw=0)
    _asset('news_street_lamp','15077974482',(17.5,-2.8,0),scale=.55)
    handles['newspaper_stack']=_paper_stack('news_door_paper_bundle',(4,-4.4,0),2.8,2.0,10)
    R.fill_light((3,12,21),(0,-5,10),2400,16)
    return _tag_new('newsroom_exterior',before,handles,{'facade_y':-6,'hero':[0,1,0],'claim_sign':[0,-5.66,10.2],'camera_side':'+Y','door_hinge':[-2.4,-5.67,0],'door_rotation_channel':'absolute rotation_euler.z in radians from door_open_deg'})


def _gear(name,loc,radius,teeth,parent,metal):
    root=R.empty(name,loc,parent)
    R.cyl(name+'_disc',(0,0,0),radius*.77,.34,metal,parent=root,rot=(90,0,0),vertices=48)
    R.torus(name+'_rim',(0,0,0),radius*.78,.13,metal,parent=root,rot=(90,0,0))
    for i in range(teeth):
        a=i*math.tau/teeth
        ob=R.box(name+'_tooth',(math.sin(a)*radius,0,math.cos(a)*radius),(radius*.23,.5,radius*.30),metal,bevel=.035,parent=root)
        ob.rotation_euler[1]=a
    R.cyl(name+'_hub',(0,.30,0),radius*.18,.54,metal,parent=root,rot=(90,0,0),vertices=20)
    # Dark inset sectors make rotation readable, not an untextured disk that appears stationary.
    dark=R.material('full_press_gear_insets','#4a3525',.5)
    for i in range(5):
        a=i*math.tau/5
        R.cyl(name+'_inset',(math.sin(a)*radius*.42,.186,math.cos(a)*radius*.42),radius*.11,.015,dark,parent=root,rot=(90,0,0),vertices=12)
    return root


def _roller(name,loc,radius,length,parent,material):
    root=R.empty(name,loc,parent)
    R.cyl(name+'_barrel',(0,0,0),radius,length,material,parent=root,rot=(0,90,0),vertices=48)
    for x in [-length/2,length/2]:R.cyl(name+'_shaft',(x,0,0),radius*.34,.55,_metal('press_axle','#787e7d'),parent=root,rot=(0,90,0),vertices=24)
    stripe=R.material('full_press_roller_mark','#534332',.4)
    R.box(name+'_registration_mark',(0,-radius*.98,0),(length*.83,.035,.14),stripe,bevel=.01,parent=root)
    return root


def newsroom_interior(scene,data):
    before=_capture();handles={}
    floor=R.brick('full_news_floor','#995e37','#b57948','#d1ab7b',.88)
    wall=R.brick('full_news_inside','#9b6038','#b5824c','#d0a56e',.78)
    beam=R.wood('full_news_beams','#5c3b23','#91643d')
    R.box('pressroom_floor',(0,1,-.2),(30,26,.4),floor)
    def back_dress():
        for x in [-12,-6,0,6,12]:R.box('pressroom_back_post',(x,-7.64,8),(.35,.6,16),beam)
        for z in [.25,5.3,10.7,15.6]:R.box('pressroom_back_rail',(0,-7.62,z),(28,.38,.3),beam)
    _wall('pressroom_back',(0,-8.15,8),(28,.3,16),wall,(0,-8,0),(0,1,0),back_dress)
    for side in [-1,1]:
        def side_dress(side=side):
            for y in [-6,1,8]:R.box('pressroom_side_post',(side*13.73,y,8),(.4,.4,16),beam)
        _wall('pressroom_side',(side*14,1,8),(.35,18,16),wall,(side*14,0,0),(-side,0,0),side_dress)
    _wall('pressroom_front',(0,10.3,8),(28,.3,16),wall,(0,10,0),(0,-1,0))
    _room_ceiling('pressroom_ceiling',(0,1,16.2),(28,18,.4),beam)
    bronze=_metal('press_bronze','#b2844d',.36);steel=_metal('press_steel','#a7aaa2',.30);iron=_metal('press_iron','#3a4142',.44)
    press=R.empty('press_root',(-5,-2,0));handles['press_root']=press
    R.box('press_foundation',(0,0,.35),(9.2,5.6,.7),iron,parent=press)
    for x in [-3.9,3.9]:
        R.box('press_main_column',(x,0,5.7),(.75,3.3,10.8),bronze,parent=press)
        R.box('press_column_foot',(x,0,.92),(1.4,4.3,.5),steel,parent=press)
        R.box('press_column_cap',(x,0,10.8),(1.4,3.8,.5),steel,parent=press)
        for z in [1.6,3.4,5.2,7,8.8,10.1]:
            for yy in [-1.72,1.72]:R.sphere('press_rivet',(x,yy,z),(.12,.10,.12),steel,press,sub=1)
    R.box('press_crossbeam',(0,0,10.9),(9.1,3.3,.55),bronze,parent=press)
    R.cyl('press_vertical_piston',(0,-1.12,6.1),1.05,5.9,steel,parent=press,vertices=48)
    for z in [3.3,8.7]:R.cyl('press_piston_collar',(0,-1.12,z),1.23,.35,bronze,parent=press,vertices=40)
    for z in [3.9,7.9]:
        for i in range(8):
            a=i*math.tau/8;R.sphere('piston_fastener',(math.sin(a)*1.08,-1.12+math.cos(a)*1.08,z),(.11,.11,.11),bronze,press,sub=1)
    rollers=[_roller('press_roller_1',(0,.45,5.2),.72,6.3,press,steel),_roller('press_roller_2',(0,.32,3.8),.64,6.3,press,iron)]
    feed_roll=_roller('press_feed_roll',(0,.18,9.4),1.14,5.5,press,R.material('full_paper_roll','#e6ddc5',.88))
    gears=[_gear('press_gear_1',(-3.0,1.98,4.55),1.95,16,press,bronze),_gear('press_gear_2',(-1.85,1.98,7.25),1.03,12,press,bronze),_gear('press_gear_3',(2.75,1.98,5.5),1.33,14,press,bronze)]
    for i,o in enumerate(rollers,1):handles['press_roller_'+str(i)]=o
    for i,o in enumerate(gears,1):handles['press_gear_'+str(i)]=o
    handles['press_rollers']=rollers+[feed_roll];handles['press_gears']=gears;handles['press_feed_roll']=feed_roll
    # Bent paper web through the rollers, plus a separately animated printed output leaf.
    verts=[]
    for y,z in [(.95,9.5),(.95,6.4),(1.18,4.4),(2.45,2.5),(4.05,2.5)]:verts.extend([(-2.35,y,z),(2.35,y,z)])
    web=R.mesh('press_paper_web',verts,[(0,1,3,2),(2,3,5,4),(4,5,7,6),(6,7,9,8)],R.material('full_press_web','#eee5cd',.92),parent=press)
    handles['press_paper_web']=web
    output=_flat_page('press_paper_exit','news_opening.png',(0,3.45,2.53),4.6,2.8,parent=press)
    handles['press_paper_exit']=output;handles['press_paper']=output
    R.box('press_output_tray',(0,3.2,2.36),(5.3,3.3,.2),iron,parent=press)
    for x in [-2.5,2.5]:R.box('press_output_leg',(x,4,1.2),(.25,.25,2.3),iron,parent=press)
    R.box('press_motor_housing',(2.7,-1.8,2.1),(1.8,1.7,2.8),iron,parent=press)
    R.curve('press_motor_pipe',[(3,-1.9,3.6),(3,-2.3,5.5),(.9,-2.3,5.5)],.11,bronze,parent=press)
    R.box('press_control_panel',(3.9,1.85,7),(1.25,.32,2.6),iron,parent=press)
    lights=[]
    for i,(color,strength) in enumerate([('#c65c37',.15),('#d6ab3b',.2),('#75bb75',.8)]):
        ma=R.material('full_motor_lamp_'+str(i),color,.32,emit=strength)
        lamp=R.sphere('press_motor_light_'+str(i),(3.9,2.07,7.8-i*.72),(.21,.11,.21),ma,press,sub=2);lights.append(lamp)
    handles['press_motor_lights']=lights;handles['motor_light']=lights[-1]
    # Editor and tea reuse the credited furniture and mug models from EP01.
    handles['editor_chair']=_glb('editor_chair','chair_creativetrio.glb',(4,-.35,0),4.4,yaw=180,width=3.0,depth=2.9)
    handles['tea_table']=_glb('editor_tea_table','table_creativetrio.glb',(4,3,0),2.3,width=3.8,depth=3.2)
    handles['teacup']=_glb('editor_teacup','cup_milkandbanana.glb',(4,3,2.34),.65)
    if any(p.get('kind')=='cup' for p in data.get('r01',{}).get('props',[])):
        R.hide_tree(handles['teacup'],True)
    handles['newspaper_stack']=_paper_stack('editor_newspaper_stack',(2.1,2.8,0),2.5,1.9,11)
    _paper_stack('press_spare_stack',(-9,3.2,0),3.1,2.1,14)
    _asset('pressroom_bookshelf',BOOKSHELF,(10.9,-5.3,0),scale=.82,yaw=180)
    # The mounted placard sits in front of the timber rails/posts rather than behind them.
    R.box('press_record_sign_backing',(6.1,-7.31,7.0),(4.7,.08,6.3),R.material('full_sign_board','#c7b78d',.8),bevel=.02)
    handles['sign_fifty_years']=R.sign('sign_fifty_years.png',(6.1,-7.24,7.0),4.5,6.1,yaw=180)
    handles['editor_seat_mark']=R.empty('editor_seat_mark',(4,0,2.2))
    R.fill_light((0,7,13),(-2,0,5),2500,11)
    R.fill_light((-9,2,12),(-5,-1,5),1700,7)
    R.fill_light((8,3,10),(4,0,4),1200,6)
    return _tag_new('newsroom_interior',before,handles,{'press_center':[-5,-2,0],'press_height':11.2,'editor':[4,0,.2],'editor_seat_z':2.2,'tea_table':[4,3,2.3],'hero_stand':[-1.7,3,0],'hero_kneel':[-.5,2,0],'camera_side':'+Y','press_spin_axis':'gears.rotation_euler.y; rollers.rotation_euler.x','paper_feed_axis':'press_paper_exit.location.y, local to press_root; baseline3.45'})


def _paper_boat(name,loc):
    root=R.empty(name,loc);ma=R.material('full_folded_paper','#efe9d8',.9)
    verts=[(-.8,0,0),(.8,0,0),(-.5,-.3,.22),(.5,-.3,.22),(-.5,.3,.22),(.5,.3,.22),(0,0,.82)]
    R.mesh(name+'_fold',verts,[(0,1,3,2),(1,0,4,5),(0,2,6,4),(1,5,6,3),(2,3,6),(4,6,5)],ma,parent=root)
    return root


def classroom(scene,data):
    before=_capture();handles={}
    floor=R.wood('full_class_parquet','#8d482e','#bd7449')
    cream=R.noise('full_class_wall','#d5c1a1','#e9d6b7',4,.92,.05)
    timber=R.wood('full_class_panels','#75472c','#a26c46')
    trim=R.material('full_class_trim','#eadcc5',.7)
    R.box('class_floor',(0,-5,-.16),(25,34,.3),floor)
    # Alternate small slat directions to read as the reference's wooden parquet, not stone tiles.
    rng=random.Random(73014)
    palettes=[('#7f402b','#aa613f'),('#915035','#b86f4b'),('#88452e','#ac5c3c'),('#9c563a','#be7950')]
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
        R.mesh('class_parquet_slats_'+str(i),vertices,faces,R.wood('full_parquet_slat_'+str(i),c1,c2))
    def wood_panels(y):
        R.box('class_wainscot',(0,y+.2,1.9),(23.5,.14,3.8),timber)
        for x in range(-11,12,3):R.box('class_panel_stile',(x,y+.31,1.9),(.11,.1,3.8),trim,bevel=.01)
        R.box('class_wainscot_cap',(0,y+.32,3.85),(24,.17,.18),timber)
    _wall('class_back',(0,-19.2,6),(24,.4,12),cream,(0,-19,0),(0,1,0),lambda:wood_panels(-19))
    _wall('class_front',(0,9.2,6),(24,.4,12),cream,(0,9,0),(0,-1,0))
    for side in [-1,1]:
        x=side*12
        def dressing(side=side,x=x):
            R.box('class_side_wainscot',(x-side*.3,-5,1.9),(.18,28,3.8),timber)
            for y in [-14,-7,0,6]:R.box('class_side_stile',(x-side*.42,y,1.9),(.1,.12,3.8),trim,bevel=.01)
            if side==-1:
                for y in [-11,-2,6]:
                    sky=R.material('full_class_window','#c7d8c0',.6,emit=.1)
                    R.box('class_side_window',(x+.25,y,7),(.12,6.3,4.9),sky)
                    for yy in [y-3.2,y,y+3.2]:R.box('class_window_frame',(x+.35,yy,7),(.18,.12,5.2),trim,bevel=.01)
                    for yy in [y-3.7,y+3.7]:R.box('class_red_curtain',(x+.5,yy,7),(.28,.65,5.5),R.material('full_class_curtain','#9d2e2f',.9),bevel=.06)
                    for z in [4.5,9.5]:R.box('class_window_sill',(x+.4,y,z),(.4,6.8,.14),trim,bevel=.01)
        _wall('class_side',(x,-5,6),(.4,28,12),cream,(x,0,0),(-side,0,0),dressing)
    _room_ceiling('class_ceiling',(0,-5,12.2),(24,28,.35),trim)
    handles['hero_desk']=_asset('classroom_hero_desk',DESK,(0,.8,0),yaw=180)
    desks=[]
    for y in [-5,-10,-15]:
        for x in [-5,5]:desks.append(_asset('classroom_background_desk',DESK,(x,y,0),yaw=180))
    desks.append(_asset('bestfriend_desk',DESK,(4,1.3,0),yaw=180))
    handles['classroom_desks']=desks
    _asset('class_bookshelf',BOOKSHELF,(8.5,-17.1,0),scale=.72,yaw=180)
    _asset('class_clock',CLOCK,(0,-18.77,10.5),scale=.9,yaw=90)
    # Wall boards echo the colored source classroom dressing, without new readable story claims.
    for i,(x,c) in enumerate([(-7,'#b8d1ce'),(-2,'#c4b49c'),(3,'#ad6960')]):
        R.box('class_noticeboard',(x,-18.77,7.1),(3.6,.09,3.8),R.material('full_class_poster_'+str(i),c,.9),bevel=.015)
    handles['paper_boats']=[_paper_boat('paper_boat_'+str(i),(x,2.2,3.05)) for i,x in enumerate([-.7,0,.7])]
    if any(p.get('kind')=='paperboat' for p in data.get('r01',{}).get('props',[])):
        for boat in handles['paper_boats']:R.hide_tree(boat,True)
    R.fill_light((1,4,11),(0,-3,3.6),2600,12)
    R.fill_light((-10,-3,9),(0,-4,4),1500,8)
    return _tag_new('classroom',before,handles,{'hero':[0,0,.2],'hero_desk_root':[0,.8,0],'desk_yaw_deg':180,'bully_marks':[[-4,-3,0],[0,-3,0],[4,-3,0]],'bestfriend':[4,.5,0],'back_rows_y':[-5,-10,-15],'camera_side':'+Y','paper_boats':'Three custom folded newspaper props; root runtime owns their world/held animation.'})


def corridor(scene,data):
    before=_capture();handles={};cut_start=len(S.CUTAWAYS)
    native_before=_capture()
    # Full native author hallway supplies lockers, doors, mounted fittings and light panels.
    K.school_hall(random.Random(730),{'lights':.75,'night':False})
    native_objects=[o for o in bpy.data.objects if o not in native_before]
    root=R.empty('native_school_corridor_transform',(0,44,0));root.rotation_euler[2]=math.pi/2
    for o in native_objects:
        if o.parent not in native_objects:o.parent=root
    transform=Matrix.Translation(Vector((0,44,0)))@Matrix.Rotation(math.pi/2,4,'Z')
    for group in S.CUTAWAYS[cut_start:]:
        group['p']=tuple(transform@Vector(group['p']))
        group['n']=tuple(transform.to_3x3()@Vector(group['n']))
    # Recolor copies by slot so the architecture is recognizably the warm hallway in the source.
    floor=R.noise('full_corridor_floor','#b9ac8d','#d4c7a5',5,.82,.09)
    plaster=R.noise('full_corridor_plaster','#b7ae98','#d3c6ab',3,.85,.04)
    locker=R.material('full_corridor_locker','#2a3b53',.6)
    door=R.material('full_corridor_door','#306859',.55)
    for o in native_objects:
        if o.type!='MESH':continue
        for slot in o.material_slots:
            if not slot.material:continue
            name=slot.material.name
            if name.startswith('hall_floor'):slot.material=floor
            elif name.startswith(('wall_lower_s','wall_lower_n')):slot.material=plaster
            elif name.startswith(('locker_s','locker_n')) and 'dark' not in name:slot.material=locker
            elif name.startswith('end_door'):slot.material=door
    handles['corridor_architecture']=root
    handles['corridor_desk']=_asset('corridor_isolated_desk',DESK,(0,.8,0),yaw=180)
    handles['hero_desk']=handles['corridor_desk']
    # A readable school notice board close enough to break the long wall rhythm.
    R.box('corridor_noticeboard_frame',(-7.25,-10,6.1),(.2,5.3,4.3),R.material('full_corridor_notice_trim','#695139'))
    R.box('corridor_noticeboard',(-7.11,-10,6.1),(.08,4.9,3.9),R.material('full_corridor_cork','#b78a57'))
    for i in range(5):
        y=-11.8+i*.85;R.box('corridor_notice_paper',(-7.03,y,6.2+(i%2)*.45),(.025,.65,1.3),R.material('full_corridor_paper_'+str(i),['#e7d9aa','#cddbd6','#d9c5b8','#eadcbf','#c9d2b3'][i]),bevel=.005)
    handles['paper_boats']=[]
    R.fill_light((0,4,11),(0,-3,3.8),1300,9)
    return _tag_new('corridor',before,handles,{'hero':[0,0,.2],'hero_desk_root':[0,.8,0],'teacher':[-3.5,1.5,0],'distant_students_y':[-10,-16],'rear_end_door_y':-20,'hallway_axis':'Y','native_reuse':'sets_school.school_hall, rotated+90deg aboutZ andtranslatedY+44; cutaway planes transformed with geometry','camera_side':'+Y'})
