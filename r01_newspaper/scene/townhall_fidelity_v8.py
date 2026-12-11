"""Reference-specific civic architecture and an acquired wooden lectern.

The building is story-specific architecture: complete wall thickness, actual
window/door apertures, side returns, floors and roof. Props remain acquired
assets; the lectern is the uncut CC0 Grab3D podium mesh with its native texture.
"""
import math
import bpy
from mathutils import Vector
import r01_sets as R
import sets as S


def leader_costume(rig):
    """Costume material fitting on the existing native body, not new props."""
    for name,ob in rig['parts'].items():
        if name=='Head':continue
        if 'Arm' in name:
            # Fit the broad sleeves of the source costume while retaining
            # the acquired body topology and the original shoulder anchor.
            ob.data=ob.data.copy()
            top=max(v.co.z for v in ob.data.vertices)
            for vertex in ob.data.vertices:vertex.co.z=top+(vertex.co.z-top)*1.20
            ob.data.update()
        ma=R.material('civic_v8_mayor_'+name,'#bd1523',.58)
        nt=ma.node_tree;bs=nt.nodes['Principled BSDF']
        tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'],sp.inputs[0])
        ramp=nt.nodes.new('ShaderNodeValToRGB');cr=ramp.color_ramp;cr.interpolation='CONSTANT'
        if 'Leg' in name:
            stops=[(0,'#f4f0e9'),(.21,'#f1e5ce'),(.82,'#17171b'),(.92,'#0b0b0e')]
        elif 'Arm' in name:
            stops=[(0,'#f1e5ce'),(.20,'#191a20'),(.28,'#ddc776'),(.30,'#bd1523')]
        else:stops=[(0,'#a90d20'),(.12,'#bd1523')]
        cr.elements[0].position=stops[0][0];cr.elements[0].color=S.hexcol(stops[0][1])
        cr.elements[1].position=stops[-1][0];cr.elements[1].color=S.hexcol(stops[-1][1])
        for pos,c in stops[1:-1]:cr.elements.new(pos).color=S.hexcol(c)
        nt.links.new(sp.outputs['Z'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        ob.data.materials.clear();ob.data.materials.append(ma)


def leader_trim(rig):
    torso=rig['parts']['Torso'];gold=R.material('civic_v8_mayor_gold','#e9cd59',.34)
    gold.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.55
    # Native body embroidery: three curved cords and double-breasted buttons.
    for i in range(3):
        points=[]
        for j in range(15):
            u=j/14;x=.46+.35*u;z=.52-.30*math.sin(math.pi*u)-.12*i
            points.append((x,.59,z))
        R.curve('civic_mayor_gold_cord',points,.018,gold,torso)
    for x in (-.35,.35):
        for z in (-.35,-.64,-.87):R.sphere('civic_mayor_gold_button',(x,.60,z),(.032,.025,.032),gold,torso,sub=1)
    for x in (-.70,-.88):
        R.box('civic_mayor_medal_ribbon',(x,.585,.46),(.075,.018,.22),R.material('civic_mayor_medal_ribbon','#952434'),parent=torso,bevel=.002)
        R.sphere('civic_mayor_medal',(x,.61,.30),(.055,.022,.07),gold,torso,sub=1)


def style_crowd(rig,name,data):
    if data.get('r01',{}).get('source_action') not in ('mayor_wide','mayor_declare','festival_banner','mayor_bans'):
        return False
    if name not in ('citizen_0','citizen_1','citizen_2','citizen_3'):
        return False
    import repair_exterior_sets as E
    import opening_fidelity_v8 as O
    index=int(name.rsplit('_',1)[1]);before=set(bpy.data.objects)
    E.remove_native_accessories(rig)
    E.attach_native_accessory(rig,'ben','hair','#151719' if index<2 else '#5b3821',name+'_civic_acquired_hair')
    E.set_head_skin(rig,'#e4ba59')
    cloth=('#b91524','#f0efea','#e8b927','#dc7027')[index]
    for part,ob in rig['parts'].items():
        if part=='Head':continue
        arm='Arm' in part
        if 'Leg' in part:ma=R.material(name+'_civic_trousers','#4a352b' if index==0 else '#344351',.84)
        elif index==0:ma=O.plaid(name+'_civic_'+part,cloth,skin=arm,red=True)
        else:ma=E.sleeve_material(name+'_civic_'+part,cloth,skin='#e4ba59') if arm else R.material(name+'_civic_'+part,cloth,.82)
        ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(ma)
    R.STATE['actor_additions'].setdefault(name,[]).extend(o for o in bpy.data.objects if o not in before)
    return True


def build(scene, data):
    import repair_exterior_sets as E
    from full_sets import asset, label
    E.ground('townhall_lawn',(220,220),(0,-36))
    stone=R.noise('civic_v8_pale_stone','#c4c4bc','#e7e4d6',.13,.88,.05)
    R.box('townhall_square',(0,6,-.06),(95,90,.20),R.paving('townhall_square'))
    brick=R.brick('civic_v8_red_brick','#ad1731','#ce2941','#b4baa0',1.05)
    nt=brick.node_tree
    for n in nt.nodes:
        if n.type=='TEX_BRICK':
            n.inputs['Brick Width'].default_value=1.16
            n.inputs['Row Height'].default_value=.47
            n.inputs['Mortar Size'].default_value=.022
        if n.type=='BUMP':
            n.inputs['Strength'].default_value=.55
            n.inputs['Distance'].default_value=.05
    import surface_detail_v8
    surface_detail_v8.irregular_brick(brick)
    trim=R.noise('civic_v8_cream_pilaster','#c4c4b3','#e7e4d8',.18,.82,.025)
    black=R.material('civic_v8_iron','#111419',.44)
    glass=R.material('civic_v8_windows','#727d86',.19)
    glass.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.35
    front=-6.7; back=-32.7; half=32.4; floor1=11.5; top=33.0
    # Front wall is assembled around genuine openings; no facade image or
    # opaque plane is used to imply a building. Four return walls enclose it.
    R.box('civic_v8_return_left',(-half,(front+back)/2,top/2),(.75,front-back,top),brick)
    R.box('civic_v8_return_right',(half,(front+back)/2,top/2),(.75,front-back,top),brick)
    R.box('civic_v8_rear',(0,back,top/2),(half*2,.75,top),brick)
    R.box('civic_v8_roof',(0,(front+back)/2,top),(half*2+1.2,front-back+1.2,.55),trim)
    for z in (1.8,floor1,22.2):
        R.box('civic_v8_floor',(0,(front+back)/2,z),(half*2,front-back,.35),stone)
    bay=9.2; centers=[i*bay for i in range(-3,4)]
    door_w=4.8; door_bottom=2.0; shoulder=7.9; apex=10.4
    for x in centers:
        # Sides of the pointed ground-floor glazed opening.
        for side in (-1,1):
            R.box('civic_v8_ground_pier',(x+side*(door_w/2+(bay-door_w)/4),front,5.65),((bay-door_w)/2,.70,11.3),stone)
        R.box('civic_v8_ground_header',(x,front,(apex+floor1)/2),(door_w,.70,floor1-apex),stone)
        for side in (-1,1):
            verts=[(x,front-.35,apex),(x+side*door_w/2,front-.35,shoulder),
                   (x+side*door_w/2,front-.35,apex),
                   (x,front+.35,apex),(x+side*door_w/2,front+.35,shoulder),
                   (x+side*door_w/2,front+.35,apex)]
            R.mesh('civic_v8_pointed_masonry',verts,[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],stone)
        R.mesh('civic_v8_glazed_door',[(x-door_w/2,front-.14,door_bottom),
                   (x+door_w/2,front-.14,door_bottom),(x+door_w/2,front-.14,shoulder),
                   (x,front-.14,apex),(x-door_w/2,front-.14,shoulder)],[(0,1,2,3,4)],glass)
        R.curve('civic_v8_door_frame',[(x-door_w/2,front+.40,door_bottom),
                   (x-door_w/2,front+.40,shoulder),(x,front+.40,apex),
                   (x+door_w/2,front+.40,shoulder),(x+door_w/2,front+.40,door_bottom)],.065,black)
        R.box('civic_v8_door_transom',(x,front+.40,shoulder),(door_w,.10,.08),black)
        # Two floors of inset glass with pale frames and real masonry around.
        for z in (17.3,27.3):
            w=3.65;h=5.8; lower=11.5 if z<20 else 22.2; upper=22.2 if z<20 else top
            for side in (-1,1):
                R.box('civic_v8_upper_pier',(x+side*(w/2+(bay-w)/4),front,(lower+upper)/2),((bay-w)/2,.65,upper-lower),brick)
            for lo,hi in ((lower,z-h/2),(z+h/2,upper)):
                R.box('civic_v8_window_spandrel',(x,front,(lo+hi)/2),(w,.65,hi-lo),brick)
            R.box('civic_v8_window_glass',(x,front-.15,z),(w,.06,h),glass,bevel=0)
            for xx in (x-w/2,x+w/2):R.box('civic_v8_window_frame',(xx,front+.38,z),(.10,.16,h+.18),trim,bevel=.008)
            for zz in (z-h/2,z-h*.23,z+h*.23,z+h/2):R.box('civic_v8_window_frame',(x,front+.39,zz),(w+.12,.16,.10),trim,bevel=.008)
            R.box('civic_v8_window_mullion',(x,front+.40,z),(.09,.15,h*.46),trim,bevel=.008)
            R.box('civic_v8_window_sill',(x,front+.40,z-h/2-.22),(w+.28,.45,.34),trim)
            if z<20:
                R.box('civic_v8_balcony_plinth',(x,front+.65,12.0),(w+1.1,1.25,.60),trim)
                for xx in [x-(w+.9)/2+i*(w+.9)/10 for i in range(11)]:
                    R.box('civic_v8_balcony_bar',(xx,front+1.23,13.25),(.10,.12,2.0),black,bevel=.005)
                for zz in (13.62,13.92):R.box('civic_v8_balcony_rail',(x,front+1.23,zz),(w+1.15,.13,.11),black,bevel=.008)
    for x in [(i+.5)*bay for i in range(-4,4)]:
        R.box('civic_v8_pilaster',(x,front+.42,(floor1+top)/2),(.72,.40,top-floor1),trim)
        for z in (floor1+.10,top-.20):R.box('civic_v8_pilaster_cap',(x,front+.49,z),(1.04,.52,.20),trim)
    R.box('civic_v8_entablature',(0,front+.22,floor1),(half*2+.8,1.05,.48),trim)
    # Fine horizontal courses on the ground-floor stone, confined to piers.
    joint=R.material('civic_v8_stone_joint','#a7a89e',.9)
    for z in (3.2,4.8,6.4,8.0,9.6):
        for x in centers:
            for side in (-1,1):R.box('civic_v8_stone_course',(x+side*(door_w/2+(bay-door_w)/4),front+.361,z),((bay-door_w)/2,.014,.035),joint,bevel=0)
    R.box('civic_rear_dais',(0,-4.60,1.03),(22,4.80,1.94),stone)
    R.box('civic_landing',(0,-.15,.6965),(9.2,4.10,1.273),stone)
    for i in range(4):
        h=(4-i)*.2666
        R.box('civic_step',(0,2.4+i,(h+.06)/2),(9.2,1.25,h-.06),stone)
    podium=asset('townhall_v8/podium.glb',4.8)
    podium.name='civic_acquired_podium_v8';podium.location=(-1.521,-1.599,1.333)
    podium.rotation_euler.z=math.pi;podium.scale.x=1.1253;podium.scale.z=.9027
    # The acquired lectern has an unusually tall gooseneck. Fit the existing
    # stand vertices above the wooden top, preserving every face and UV.
    for ob in podium.children_recursive:
        if ob.type!='MESH':continue
        ob.data=ob.data.copy()
        for vertex in ob.data.vertices:
            if vertex.co.z>1.09:vertex.co.z=1.09+(vertex.co.z-1.09)*.52
        ob.data.update()
        for ma in ob.data.materials:
            if ma:surface_detail_v8.podium_wood(ma)
    podium['source_url']='https://grab3d.com/models/furniture/podium/'
    podium['license']='CC0-1.0';podium['geometry_origin']='Acquired mesh, original topology/UV; gooseneck height and overall width fitted'
    banner_root=R.empty('civic_v8_banner_animation')
    banner_objects=[]
    board=R.box('festival_notice_back',(.50,front+1.55,15.7),(9.0,.28,3.67),R.wood('civic_v8_banner_red','#9a0e20','#bd172f'),bevel=.055)
    banner_objects.append(board)
    gold=R.material('civic_v8_banner_trim','#dbc364',.48)
    for z in (13.98,17.42):banner_objects.append(R.box('civic_v8_banner_trim',(.50,front+1.71,z),(8.74,.05,.055),gold,bevel=.006))
    banner_objects.append(R.sphere('civic_v8_banner_pin',(.50,front+1.75,17.69),(.18,.10,.18),gold,sub=2))
    title=label('LỄ HỘI THỊ TRẤN\nNGÀY MAI',(.50,front+1.73,15.7),.88,'#fff0b0')
    banner_objects.append(title)
    font=R.STATE['project_root']/'r01_newspaper/graphics/fonts/Bangers-Regular.ttf'
    if font.exists():title.data.font=bpy.data.fonts.load(str(font),check_existing=True)
    title.data.space_line=1.05
    bpy.context.view_layer.update()
    # The original source is condensed comic lettering with a high first-line
    # accent. Fit the complete text, including those real font contours.
    xs=[v[0] for v in title.bound_box];ys=[v[1] for v in title.bound_box]
    title.scale.x=6.95/(max(xs)-min(xs))
    title.scale.y=2.72/(max(ys)-min(ys))
    for ob in banner_objects:ob.parent=banner_root
    R.STATE['civic_banner_v8']={'root':banner_root,'objects':banner_objects}
    update(R,0,data)
    for x,y,s in [(-44,-26,.75),(44,-29,.8)]:E.native_house((x,y,0),s,0)
    for i,x in enumerate((-30,30)):
        R.tree(x,-2,scale=1.6,seed=600+i);R.place('15077974482',(x*.8,3,0),scale=.55)
    E.landscape('townhall_hills',(0,-104),1)
    return {'podium':podium,'civic_banner':board}


def update(R,t,data):
    """Absolute reveal timing: invisible12f, drop6f, rebound, settle at25f."""
    state=R.STATE.get('civic_banner_v8')
    if not state:return
    action=data['r01'].get('source_action')
    visible=action=='crowd_shout' or (action=='festival_banner' and t>=12/30-1e-7)
    dz=0.0
    if action=='festival_banner':
        if t<18/30:
            u=max(0,min(1,(t-12/30)/(6/30)));dz=5.5*(1-u*u)
        elif t<25/30:
            u=(t-18/30)/(7/30);dz=.72*math.sin(math.pi*u)*(1-u)
    state['root'].location.z=dz
    for ob in state['objects']:ob.hide_render=not visible
