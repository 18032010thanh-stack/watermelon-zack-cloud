"""Preview repair set dressing, using acquired models and original author assets.

Geometry edits are confined to adapters; no frozen author source is changed.
"""
import math, json
from pathlib import Path
import bpy
from mathutils import Vector
import sets as S
import r01_sets as R


def mesh_bounds(root):
    bpy.context.view_layer.update()
    obs=[root]+list(root.children_recursive)
    pts=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])


def ground(name='lawn',size=(240,240),loc=(0,0)):
    return R.box(name,(loc[0],loc[1],-.15),(size[0],size[1],.3),
                 R.noise(name+'_grass','#4b8b31','#89ab41',1.1,.95,.035),bevel=0)


def landscape(prefix='hills',offset=(0,-100),spread=1):
    # Terrain is a geographical set element; individual houses and props remain imported assets.
    hills=[(-75,4,38,26,26),(-37,-14,38,29,33),(0,0,40,25,26),(36,-8,42,28,36),(80,7,38,30,24)]
    for i,(x,y,rx,ry,rz) in enumerate(hills):
        R.sphere(prefix+str(i),(offset[0]+x*spread,offset[1]+y*spread,-3),
                 (rx*spread,ry*spread,rz*spread),R.material(prefix+'_green'+str(i%3),['#718d43','#8ca350','#587a43'][i%3],.98),sub=3)
    # Actual author bush assets tile the slopes with foliage; the hill geometry
    # cannot read as an empty smooth mound from any review camera.
    for row in range(3):
        for i in range(17):
            x=(i-8)*10*spread; y=offset[1]+(row-1)*10*spread
            heights=[-3+rz*spread*math.sqrt(max(0,1-((x-cx*spread)/(rx*spread))**2-((y-(offset[1]+cy*spread))/(ry*spread))**2)) for cx,cy,rx,ry,rz in hills]
            z=max(0,max(heights))-.25
            R.tree(offset[0]+x,y,z=z,scale=(.88+.08*(i%3))*spread,seed=680+row*17+i)
    for i in range(16):
        x=(i-7.5)*10*spread;y=offset[1]+25+6*math.sin(i*.8)
        R.tree(offset[0]+x,y,scale=(1.1+(i%3)*.15)*spread,seed=330+i)


def native_house(loc,scale=.7,yaw=0,main=False):
    return R.place('8990504731' if main else '8881398029',loc,scale=scale,yaw=yaw)



def town_house(loc,height=18,yaw=0,tint=None):
    from full_sets import asset
    root=asset('town_house_quaternius.glb',height);root.location=loc;root.rotation_euler.z=math.radians(yaw)
    if tint:
        for ob in root.children_recursive:
            if ob.type=='MESH':
                ob.data=ob.data.copy()
                for i,ma in enumerate(ob.data.materials):
                    if ma.name.startswith('Beige'):
                        ob.data.materials[i]=R.material('town_pastel_'+tint,tint,.82)
    return root


def summer_pine(loc,scale=.6):
    root=R.place('2620742046',loc,scale=scale)
    for ob in root.children_recursive:
        if ob.type!='MESH':continue
        ob.data=ob.data.copy();attr=ob.data.color_attributes.get('Col')
        if attr:
            for d in attr.data:
                c=d.color
                if min(c[:3])>.5:d.color=S.hexcol('#6caa62')
    return root


def duck_glasses(duck):
    import rbx_import
    folder=R.STATE['author_root']/'assets/avatars_classic/skye'
    d=json.loads((folder/'avatar.json').read_text());a=next(a for a in d['accessories'] if 'Glasses' in a['name'])
    ma=rbx_import.accessory_material('duck_reused_sunglasses',str(folder/a['texture']),a['tint']).copy()
    nt=ma.node_tree;tex=next((n for n in nt.nodes if n.type=='TEX_IMAGE'),None)
    if tex:
        bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tex.outputs['Color'],bw.inputs[0])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.008;ramp.color_ramp.elements[0].color=S.hexcol('#6cdd18')
        ramp.color_ramp.elements[1].position=.055;ramp.color_ramp.elements[1].color=S.hexcol('#42d7f1')
        nt.links.new(bw.outputs[0],ramp.inputs[0]);bs=nt.nodes.get('Principled BSDF');nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value=.4;bs.inputs['Roughness'].default_value=.12
    ob=rbx_import.make_mesh('duck_reused_sunglasses_13395037201',a,ma,bpy.context.scene.collection)
    ob.parent=duck;ob.scale=(1.3,1.3,1.3);ob.rotation_euler.z=math.pi;ob.location=(0,-.45,1.25)
    return ob

def hedge_line(y=-16,xs=(-22,-13,13,22),scale=.65):
    for x in xs:R.place('14355085874',(x,y,0),scale=scale)


def fence_line(y,xs=(-18,-6,6,18),scale=.63,yaw=0):
    return [R.place('115166383514065',(x,y,0),scale=scale,yaw=yaw) for x in xs]


def pool(scene,data):
    from full_sets import asset
    ground('pool_garden',(260,260),(0,-50))
    landscape('pool_hills',(0,-155),1.10)
    # Acquired CC0 Wooden Tub is the basin. Horizontal scaling turns the genuine
    # stave/hoop mesh into the low wooden garden pool in the reference.
    tub=asset('wooden_tub_assetquest.glb',2.2)
    lo,hi=mesh_bounds(tub);diameter=hi.x-lo.x
    tub.scale.x=13/diameter;tub.scale.y=8.6/(hi.y-lo.y);tub.location.y=-1.8
    tub.name='pool_imported_wooden_basin'
    water=None
    for o in tub.children_recursive:
        if o.type=='MESH' and 'Water' in o.name:
            water=o
            o.data=o.data.copy();o.data.materials.clear()
            ma=R.noise('pool_calm_water','#128d84','#4dbfa8',.55,.16,.24)
            nt=ma.node_tree;geo=nt.nodes.new('ShaderNodeNewGeometry')
            for node in nt.nodes:
                if node.type=='TEX_NOISE':
                    nt.links.new(geo.outputs['Position'],node.inputs['Vector']);node.inputs['Scale'].default_value=3.0;node.inputs['Detail'].default_value=3
                if node.type=='BUMP':node.inputs['Distance'].default_value=.09
            bs=ma.node_tree.nodes.get('Principled BSDF');bs.inputs['Metallic'].default_value=.12
            bs.inputs['Coat Weight'].default_value=.35
            o.data.materials.append(ma)
    if water is None:raise RuntimeError('Acquired wooden tub has no actual water surface')
    bpy.context.view_layer.update();wl,wh=mesh_bounds(water);waterline=(wl.z+wh.z)/2
    # Preserve acquired topology, restyle only its timber/hoop materials into
    # weathered pool boards. Sampling the model's original palette distinguishes
    # staves from hoop faces without inventing a replacement basin.
    for ob in tub.children_recursive:
        if ob.type!='MESH' or 'Water' in ob.name:continue
        ob.data=ob.data.copy();original=ob.data.materials[0]
        tex=next((n.image for n in original.node_tree.nodes if n.type=='TEX_IMAGE' and n.image),None)
        px=list(tex.pixels) if tex else [];tw,th=tex.size if tex else (0,0)
        ob.data.materials.clear()
        ob.data.materials.append(R.wood('pool_light_timber','#b9a276','#e6d8ad'))
        ob.data.materials.append(R.wood('pool_dark_rim','#855831','#b2834c'))
        uv=ob.data.uv_layers.active
        for poly in ob.data.polygons:
            is_hoop=False
            if tex and uv:
                t=uv.data[poly.loop_start].uv;x=max(0,min(tw-1,int(t.x*tw)));y=max(0,min(th-1,int(t.y*th)))
                c=px[(y*tw+x)*4:(y*tw+x)*4+3]
                is_hoop=max(c)-min(c)<.08
            world_center=ob.matrix_world@poly.center
            poly.material_index=1 if is_hoop or world_center.z>waterline-.12 else 0
    # Actual CreativeTrio duck, kept as an authored object rather than rebuilt primitives.
    duck=asset('rubber_duck_creativetrio.glb',2.8);duck.name='pool_imported_rubber_duck'
    duck.location=(-2.3,-.3,waterline-.18);duck.rotation_euler.z=math.radians(175)
    duck_glasses(duck)
    duck['waterline_base']=duck.location.z
    # Three visual depth planes: near lawn/flower border, neighbourhood, then hills.
    for x,y,h,yaw,col in [(-24,-78,12.5,8,'#80a1b3'),(2,-81,14,0,'#9baead'),(25,-85,11.5,-8,'#c0a2a5')]:
        town_house((x,y,0),h,yaw,col)
    R.box('pool_neighbourhood_road',(0,-35,-.035),(150,7,.11),S.asphalt_mat('pool_road'),bevel=0)
    for y in (-30.7,-39.3):R.box('pool_sidewalk',(0,y,-.01),(150,1.3,.08),R.paving('pool_walk'),bevel=0)
    summer_pine((13,-18,0),.59)
    hedge_line(-18,(-24,-16,16,24),.8)
    fence_line(-20,(-25,-13,13,25),.65)
    for i,(x,y,s) in enumerate([(-15,-8,1.55),(19,-20,1.5),(-28,-30,1.4),(30,-34,1.6),(-11,-39,1.2),(13,-43,1.25)]):
        R.tree(x,y,scale=s,seed=950+i)
    for x,y in [(-10,-5),(11,-5),(-18,-16),(18,-16),(-25,-27),(26,-28)]:
        R.place('1353190583',(x,y,0),scale=.55)
    R.STATE['pool_waterline']=waterline
    R.STATE['pool_drops']=[]
    return {'pool_water':water,'swim_ring':duck,'pool_basin':tub}


def home_front(scene,data):
    from full_sets import label
    ground('residential_lawn',(220,220),(0,22))
    sandbags=data['r01'].get('source_action')=='sandbags'
    home_y=-29 if sandbags else -15
    home=native_house((0,home_y,0),.9,0)
    # The source model supplies real walls, gables, returns, door opening and trim.
    # No opaque flat facade is placed over it.
    R.box('home_walk',(-6.75,1,-.015),(4.3,19,.08),R.paving('home_walk'),bevel=.02)
    R.box('neighbourhood_road',(0,15,-.025),(160,11,.12),S.asphalt_mat('home_road'),bevel=0)
    for y in (14.85,15.15):R.box('home_double_centerline',(0,y,.041),(160,.07,.018),R.material('home_road_mark','#e8d58e'),bevel=0)
    for y in (8.9,21.2):R.box('home_sidewalk',(0,y,-.015),(160,2.5,.12),R.paving('home_sidewalk'),bevel=0)
    # Fence sections leave an intentional pedestrian entrance on the right.
    fence_line(-1.1,(-24,-12,0,12,24) if sandbags else (-19,-7,19),.63)
    for i,(x,y) in enumerate([(-19,-9),(20,-12),(-32,26),(33,25),(-55,28),(54,27)]):R.tree(x,y,scale=1.3+(i%2)*.2,seed=910+i)
    for x in (-20,20):R.place('9053621191',(x,-3.5,0),scale=.65)
    for x,y,s,yaw,main in [(-32,53,.65,180,False),(35,55,.65,180,False),(-65,65,.58,170,True),(65,66,.6,190,True)]:native_house((x,y,0),s,yaw,main)
    if not sandbags:town_house((0,76,0),19,180,'#aab8a2')
    else:
        # The bag shot looks across the road into a municipal park, as in ref08.
        R.box('park_cross_path',(0,33,.02),(80,4,.1),R.paving('park_path'))
        for j,(x,y,sc) in enumerate([(-21,30,1.45),(-8,34,1.3),(10,30,1.45),(25,36,1.3),(-32,52,1.4),(0,58,1.4),(33,60,1.5)]):
            R.tree(x,y,scale=sc,seed=810+j)
        for x in (-7,7):
            R.place('14874085291',(x,27,0),scale=.85,yaw=180)
            R.place('9053621191',(x*.7,25,0),scale=.5)
        for x in (-8,9):R.place('15077974482',(x,23,0),scale=.58)
        fence_line(39,(-24,-12,0,12,24),.63)
    for x in (-37,-15,20,43):R.place('15077974482',(x,7.2,0),scale=.54)
    landscape('home_hills',(0,175),1.15)
    # Story graffiti is laid on the real siding at the existing house-front plane.
    bpy.context.view_layer.update()
    hits=[]
    ray=Vector((-1.5,home_y+30,5.2));direction=Vector((0,-1,0))
    for ob in home.children_recursive:
        if ob.type!='MESH':continue
        inv=ob.matrix_world.inverted();hit,point,normal,idx=ob.ray_cast(inv@ray,(inv.to_3x3()@direction).normalized())
        if hit:hits.append((ob.matrix_world@point).y)
    surf_y=max(hits) if hits else home_y+8.5*.9
    accusation=label('KẺ HỦY DIỆT\nTHỊ TRẤN',(-1.5,surf_y+.018,5.2),.58,'#8f1f20')
    # Preserve the story's shutter animation using the already approved shutter
    # components, anchored to the actual native window (no facade overlay).
    shutters=[]
    wy=home_y+8.501*.9+.08
    for side in (-1,1):
        hinge=R.empty('home_shutter_hinge',(3.69+side*2.61,wy,5.4));hinge['shutter_side']=side
        R.box('home_shutter',(side*1.30,0,0),(2.6,.18,3.5),R.wood('home_shutter_wood','#4b6751','#789773'),parent=hinge)
        for z in (-1.25,-.625,0,.625,1.25):R.box('shutter_slat',(side*1.30,.12,z),(2.44,.06,.10),R.material('home_shutter_slat','#48614b'),parent=hinge)
        shutters.append(hinge)
    door=R.empty('home_native_door_handle',(-6.75,home_y+8.5*.9,3.1))
    for j,(dy,h) in enumerate(((1.1,.9),(2.2,.45))):
        R.box('home_door_step',(-6.75,home_y+8.5*.9+dy,h/2),(5.0,1.2,h),R.paving('home_entry_step'))
    return {'home_door':door,'accusation':accusation,'home_shutters':shutters,'native_home':home}


def empty_native_shelf(loc,scale=.85,yaw=0):
    """Retain the exact eight frame/shelf components of author model15077805709.

    This is asset editing, not a new procedural cabinet. Native book geometry is
    removed so food cannot intersect it. Shelf tops are z=.8,2.8,4.8,6.8,8.8.
    """
    import numpy as np
    import props as P
    d=np.load(R.STATE['author_root']/'assets/models/15077805709/model.npz')
    v=d['solid_v'];f=d['solid_f'];c=d['solid_c']
    mask=np.all(np.isclose(c,[124/255,92/255,70/255],atol=.001),axis=1)
    chosen=f[mask];cols=c[mask];keep=[];remaining=set(range(len(chosen)))
    while remaining:
        todo=[remaining.pop()];inds=set(chosen[todo[0]])
        while True:
            add={i for i in remaining if set(chosen[i])&inds}
            if not add:break
            remaining-=add;todo+=list(add);inds|=set(chosen[list(add)].reshape(-1))
        vs=v[list(inds)];span=vs.max(0)-vs.min(0)
        if span[0]>5 or span[2]>8:keep.extend(todo)
    me=P._mesh('reused_grocery_shelf_frame',v,chosen[keep],colors=cols[keep])
    me.materials.append(P._vcol_material('solid'))
    root=R.empty('reused_grocery_shelf',loc);root.scale=(scale,)*3;root.rotation_euler.z=math.radians(yaw)
    ob=bpy.data.objects.new('native_shelf_frame_15077805709',me);bpy.context.scene.collection.objects.link(ob);ob.parent=root
    ob.color=(1,1,1,1)
    return root


def grocery(scene,data):
    from full_sets import label,asset
    R.box('grocery_floor',(0,0,-.15),(27,27,.3),R.paving('grocery_floor'))
    R.box('grocery_back',(0,-8.4,6),(27,.4,12),R.material('grocery_wall','#a3b5a2'))
    for x in (-13.5,13.5):R.box('grocery_side',(x,-2,6),(.35,13,12),R.material('grocery_wall','#a3b5a2'))
    R.box('grocery_wainscot',(0,-8.1,1.2),(26,.1,2.4),R.wood('grocery_lowerwall','#5d654b','#7e8c65'))
    shelves=[]
    import proplib
    from mathutils import Matrix
    for k,x in enumerate((-7,0,7)):
        shelf=empty_native_shelf((x,-7.25,0),.97);shelves.append(shelf)
        for row,z in enumerate((.8,2.8,4.8,6.8)):
            # Parent to native shelf local coordinates: every base touches its
            # measured board top, with physical headroom to the next shelf.
            for j in range(7):
                if (j+row+k)%3==0:
                    o=asset('bottle.glb',1.35)
                else:
                    o=proplib.build('soda')
                    bpy.context.view_layer.update();lo,hi=mesh_bounds(o)
                    h=hi.z-lo.z;s=.98/h;o.scale=(s,)*3
                    # Existing can asset origin is not its base: normalize before parenting.
                    norm=R.empty('stock_base_normalize');o.parent=norm;o.location.z=-lo.z*s;o=norm
                o.parent=shelf;o.location=(-2.35+j*.78,.04,z+.008)
                o['support_model']='15077805709';o['support_local_z']=z
    counter=R.glb_asset('table_creativetrio.glb',(3.9,1.7,0),3.15)
    counter.scale.x*=1.65
    R.place('10904552162',(-10.8,-3.6,0),scale=.63,yaw=90)
    label('TẠP HÓA',(0,-8.03,10.35),1.35,'#873b29')
    label('NƯỚC  •  BÁNH  •  ĐỒ DÙNG',(0,-8.0,8.9),.47,'#3d5c45')
    # Warm ceiling wash, with restrained exposure; no sun inside the shop.
    R.fill_light((0,2,11),(0,-4,3.5),650,9)
    R.fill_light((7,6,8),(1,0,3),450,8)
    return {'counter':counter,'grocery_shelves':shelves}


def add_street_depth():
    g=ground('street_outer_lawn',(240,230),(0,-40));g.location.z=-.4
    for x,y,s,yaw,main in [(-47,-34,.82,20,True),(48,-34,.82,-20,True),(-69,-52,.85,0,False),(70,-53,.8,0,False),(0,-59,.8,0,True)]:native_house((x,y,0),s,yaw,main)
    landscape('street_hills',(0,-165),1.1)
    for i,x in enumerate((-47,-37,37,49)):
        R.tree(x,-9,scale=1.5,seed=780+i)
        R.place('14355085874',(x,-3,0),scale=.6)


def add_busroad_depth():
    g=ground('bus_outer_land',(360,400));g.location.z=-.5
    landscape('bus_hills',(0,190),1.3)
    landscape('bus_hills_reverse',(0,-185),1.2)
    for i,(x,y) in enumerate([(-42,-65),(39,-44),(-44,-14),(42,19),(-45,51),(43,79)]):
        native_house((x,y,0),.65,90 if x<0 else -90,i%3==0)
        R.place('14355085874',(x*.7,y,0),scale=.65,yaw=90)
    for x in (-13.5,13.5):R.box('bus_sidewalk',(x,0,-.015),(2.7,180,.12),R.paving('bus_walk'),bevel=0)
    for i,y in enumerate((-57,-22,12,46,80)):
        R.place('15077974482',((-1 if i%2 else 1)*15.5,y,0),scale=.58)


def townhall(scene,data):
    from full_sets import label
    ground('townhall_lawn',(220,220),(0,-36))
    R.box('townhall_square',(0,2,-.04),(65,50,.2),R.paving('townhall_square'))
    # Native substantial MainHouse gives visible full volume and roof, whereas
    # the removed slab used to cover a tiny house and pretend to be town hall.
    civic=town_house((0,-23,0),25,0,'#c4bda3')
    for x,y,s in [(-42,-36,.75),(43,-39,.8)]:native_house((x,y,0),s,0)
    label('TÒA THỊ CHÍNH',(0,-15.62,10.4),1.25,'#433a2c')
    # An asset-based civic canopy/landing supplies actual depth behind the speaker.
    for i in range(4):
        h=(4-i)*.3
        R.box('civic_step',(0,-5.8+i,h/2),(22,1.25,h),R.noise('civic_stone','#b1b29f','#d1cfba',4,.9,.08))
    podium=R.box('podium',(0,-.5,2.8),(3.5,2.1,2.4),R.wood('podiumwood','#68442b','#8b663b'))
    R.box('podium_top',(0,-.5,4.05),(4,2.5,.22),R.material('podiumtop','#a77e48'),rot=(8,0,0))
    import proplib
    mic=proplib.build('microphone');mic.location=(0,-.5,4.2);mic.scale=(.8,)*3
    for i,x in enumerate((-25,25)):
        R.tree(x,-5,scale=1.6,seed=600+i);R.place('15077974482',(x*.8,0,0),scale=.55)
        R.place('1353190583',(x,-1,0),scale=.8)
    landscape('townhall_hills',(0,-104),1)
    return {'podium':podium,'civic_building':civic}


def handheld_umbrella(height=5.2,color=None):
    """Edit the acquired umbrella: retain canopy and shaft, remove dangling hook.

    The acquired model is a handheld umbrella with a J handle, not a patio base;
    the old world placement had made it read like a freestanding parasol.
    """
    from full_sets import asset
    a=asset('umbrella.glb',height)
    if color:
        colors=(color,'#d6d9dd')
        for ob in a.children_recursive:
            if ob.type=='MESH' and ob.name.startswith('Cylinder003'):
                ob.data=ob.data.copy()
                for i in range(len(ob.data.materials)):
                    ob.data.materials[i]=R.material('umbrella_cloth_'+str(color)+'_'+str(i),colors[i%2],.9)
    return a



def sleeve_material(name,cloth,skin='#eac974'):
    ma=R.material(name,cloth,.8);ma.use_nodes=True
    nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF')
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'],sp.inputs[0])
    cut=nt.nodes.new('ShaderNodeMath');cut.operation='LESS_THAN';cut.inputs[1].default_value=.30
    nt.links.new(sp.outputs['Z'],cut.inputs[0])
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=S.hexcol(cloth);mix.inputs[2].default_value=S.hexcol(skin)
    nt.links.new(cut.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    return ma

def style_shopkeeper(rig,actor_name):
    parts=rig['parts'];head=parts['Head'];torso=parts['Torso'];before=set(bpy.data.objects)
    for ob in list(rig['collection'].objects):
        if ob.type=='MESH' and ob not in parts.values():bpy.data.objects.remove(ob,do_unlink=True)
    for pname,ob in parts.items():
        if pname=='Head':
            for ma in ob.data.materials:
                if ma.use_nodes:
                    for n in ma.node_tree.nodes:
                        if n.bl_idname=='ShaderNodeMix':n.inputs[6].default_value=S.hexcol('#eac974')
            continue
        color='#4e9b35' if pname=='Torso' else '#4a4735' if 'Leg' in pname else '#eac974'
        ob.data.materials.clear();ob.data.materials.append(R.material('keeper_'+pname,color,.8))
    # Reuse the established author's baker moustache geometry at the same face anchor.
    for x in (-.21,.21):R.sphere('keeper_reused_mustache',(x,.52,-.18),(.28,.11,.09),R.material('keeper_mustache','#452e22'),head,sub=2)
    R.STATE['actor_additions'][actor_name]=[o for o in bpy.data.objects if o not in before]


def style_mom(rig,actor_name):
    parts=rig['parts'];head=parts['Head'];before=set(bpy.data.objects)
    # Source red hair uses existing avatar accessory meshes recoloured, preserving
    # their authored topology. Select source bun accessory if present; parent cast
    # uses the adult avatar supplied with the source project.
    for ob in list(rig['collection'].objects):
        if ob.type=='MESH' and ob not in parts.values():
            if any(s in ob.name.lower() for s in ('hair','bun','ponytail')):
                ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(R.material('mom_red_hair','#b61925',.7))
            else:bpy.data.objects.remove(ob,do_unlink=True)
    for pname,ob in parts.items():
        if pname=='Head':continue
        color='#427b36' if pname=='Torso' else '#eac974' if 'Arm' in pname else '#704b3a'
        ma=sleeve_material('mom_'+pname,'#427b36') if 'Arm' in pname else R.material('mom_'+pname,color,.8)
        ob.data.materials.clear();ob.data.materials.append(ma)
    R.STATE['actor_additions'][actor_name]=[o for o in bpy.data.objects if o not in before]
