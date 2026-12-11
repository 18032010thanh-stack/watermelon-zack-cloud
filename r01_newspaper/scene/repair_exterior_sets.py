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


def _native_door_parts():
    """Select an existing leaf and its knobs from the acquired bakery house."""
    import numpy as np
    d=np.load(R.STATE['author_root']/'assets/models/9870718323/model.npz')
    v,f,c=d['solid_v'],d['solid_f'],d['solid_c']
    q=v[f]
    leaf=np.all((q>np.array([-2.851,10.153,3.998]))&(q<np.array([3.483,10.937,13.672])),axis=(1,2))
    leaf &= np.all(np.isclose(c,[90/255,76/255,66/255],atol=.001),axis=1)
    knob=np.all((q>np.array([-1.991,9.013,8.638]))&(q<np.array([-.917,12.137,9.746])),axis=(1,2))
    knob &= np.all(np.isclose(c,[185/255,196/255,177/255],atol=.001),axis=1)
    if leaf.sum()!=12 or knob.sum()!=160:
        raise RuntimeError('Acquired door component boundaries changed')
    return v,f,c,leaf,knob


def reused_closed_door(loc,dimensions=(4.45,.18,6.3)):
    """Fit an acquired door leaf into the existing SmallHouse doorway."""
    import numpy as np
    v,f,c,leaf,knob=_native_door_parts()
    q=v[f[leaf].reshape(-1)];lo=q.min(0);hi=q.max(0)
    verts=(v-(lo+hi)/2)*(np.array(dimensions)/(hi-lo))+np.array(loc)
    root=R.empty('home_reused_door_9870718323')
    for name,mask,ma in [('leaf',leaf,R.wood('home_closed_door','#34777c','#598c91')),
                         ('knob',knob,R.material('home_reused_door_knob','#b9c4b1',.25))]:
        ids,indices=np.unique(f[mask].reshape(-1),return_inverse=True)
        R.mesh('acquired_door_'+name,verts[ids].tolist(),indices.reshape(-1,3).tolist(),ma,parent=root)
    return root


def open_bakery_inner_door():
    """Open only the duplicate acquired inner leaf, preserving its house frame."""
    import props as P
    import numpy as np
    v,f,c,leaf,knob=_native_door_parts()
    house=R.STATE['baker_front'][0]
    target=next(o for o in house.children_recursive if o.type=='MESH' and o.data.name.startswith('9870718323_solid'))
    q=v[f]
    panels=np.all((q>np.array([-2.28,9.76,4.66]))&(q<np.array([2.90,11.35,13.13])),axis=(1,2))
    panels &= np.all(np.isclose(c,[108/255,88/255,75/255],atol=.001),axis=1)
    if panels.sum()!=24:raise RuntimeError('Acquired door panel boundaries changed')
    keep=~(leaf|knob|panels);me=P._mesh('bakery_native_inner_door_open',v,f[keep],colors=c[keep])
    for ma in target.data.materials:me.materials.append(ma)
    target.data=me
    # The shallow porch and the native doorway are separate depths. This floor
    # is architectural support for the character's full route between them.
    R.box('bakery_entry_walk',(0,-10.6,3.10),(5.2,7.0,.20),R.paving('bakery_entry_walk'),bevel=0)


def pool(scene,data):
    from full_sets import asset
    import bmesh

    def timber(name,light,dark,cap=False):
        """Horizontal wood grain on the acquired boards, in world-sized units."""
        ma=R.material(name,light,.64)
        nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF')
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        stretch=nt.nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=(.45,16,2.0) if cap else (.65,.65,22)
        nt.links.new(geo.outputs['Position'],stretch.inputs[0])
        grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=1.7
        grain.inputs['Detail'].default_value=3;grain.inputs['Roughness'].default_value=.72
        nt.links.new(stretch.outputs[0],grain.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position=.25;ramp.color_ramp.elements[0].color=S.hexcol(dark)
        ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=S.hexcol(light)
        nt.links.new(grain.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.022
        nt.links.new(grain.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
        bs.inputs['Specular IOR Level'].default_value=.24
        return ma

    def remove_faces(ob,predicate,seal=False):
        """Keep selected original asset faces; never synthesize a replacement prop."""
        ob.data=ob.data.copy();bm=bmesh.new();bm.from_mesh(ob.data)
        # GLTF splits coincident vertices at UV/normal seams. Weld geometry
        # before smoothing, or subdivision shrinks each face into a hole.
        if bm.verts:
            lo=Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
            hi=Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=max(1e-10,(hi-lo).length*1e-5))
        bad=[f for f in bm.faces if predicate([ob.matrix_world@v.co for v in f.verts])]
        bmesh.ops.delete(bm,geom=bad,context='FACES')
        loose=[v for v in bm.verts if not v.link_faces]
        if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
        if seal:
            # Close only the two narrow cuts left by the carry handles.
            # Never cap a basin-sized boundary or the open water cavity.
            pending={e for e in bm.edges if e.is_boundary}
            while pending:
                seed=pending.pop();component={seed};stack=[seed]
                while stack:
                    edge=stack.pop()
                    for vertex in edge.verts:
                        linked={e for e in vertex.link_edges if e in pending}
                        pending.difference_update(linked);component.update(linked);stack.extend(linked)
                pts=[ob.matrix_world@v.co for e in component for v in e.verts]
                lo=Vector([min(p[i] for p in pts) for i in range(3)])
                hi=Vector([max(p[i] for p in pts) for i in range(3)])
                span=hi-lo
                if span.x<1.2 and span.y<3.2 and span.z<.12 and lo.z>1.65:
                    bmesh.ops.holes_fill(bm,edges=list(component),sides=0)
        bm.normal_update()
        bm.to_mesh(ob.data);bm.free();ob.data.update()

    ground('pool_garden',(260,260),(0,-50))
    landscape('pool_hills',(0,-155),1.10)
    # Acquired CC0 Wooden Tub is the basin. Horizontal scaling turns the genuine
    # stave/hoop mesh into the low wooden garden pool in the reference.
    tub=asset('wooden_tub_assetquest.glb',2.2)
    lo,hi=mesh_bounds(tub);diameter=hi.x-lo.x
    tub.scale.x=13/diameter;tub.scale.y=8.6/(hi.y-lo.y);tub.location.y=-1.8
    tub.name='pool_imported_wooden_basin'
    # Straighten the tub's tapered sides and omit its raised carrying handles.
    # Re-form the original stave/hoop/water meshes together, preserving the
    # acquired topology while giving the reference's small rectangular pool.
    bpy.context.view_layer.update()
    for ob in tub.children_recursive:
        if ob.type!='MESH':continue
        if 'Water' not in ob.name:
            # Native rim tops out at y.631 (normalized z1.790); only the two
            # carry handles rise above z1.80. Keep the genuine rim below them.
            remove_faces(ob,lambda pts:max(p.z for p in pts)>1.80,seal=True)
        ob.data=ob.data.copy();to_world=ob.matrix_world.copy();to_local=to_world.inverted()
        for v in ob.data.vertices:
            p=to_world@v.co
            if 'Water' not in ob.name:
                # Original outer radius grows .419 -> .530 from foot to rim.
                # Undo that taper; the original inner/outer thickness remains.
                h=min(1,max(0,p.z/1.84));straight=.530/(.419+.111*h)
                p.x*=straight;p.y=-1.8+(p.y+1.8)*straight
            xx=p.x/6.5;yy=(p.y+1.8)/4.3
            rr=math.hypot(xx,yy)
            if rr>1e-6:
                c,s=xx/rr,yy/rr;fac=(abs(c)**12+abs(s)**12)**(-1/12)
                p.x=xx*fac*6.5;p.y=-1.8+yy*fac*4.3
            v.co=to_local@p
        ob.data.update()
    water=None
    for o in tub.children_recursive:
        if o.type=='MESH' and 'Water' in o.name:
            water=o
            o.data=o.data.copy();o.data.materials.clear()
            ma=R.noise('pool_calm_water','#109f96','#29c9b7',.55,.16,.12)
            nt=ma.node_tree;geo=nt.nodes.new('ShaderNodeNewGeometry')
            for node in nt.nodes:
                if node.type=='TEX_NOISE':
                    nt.links.new(geo.outputs['Position'],node.inputs['Vector']);node.inputs['Scale'].default_value=.85;node.inputs['Detail'].default_value=2
                if node.type=='BUMP':node.inputs['Distance'].default_value=.035
            bs=ma.node_tree.nodes.get('Principled BSDF');bs.inputs['Metallic'].default_value=0
            bs.inputs['Coat Weight'].default_value=.32;bs.inputs['IOR'].default_value=1.333
            bs.inputs['Transmission Weight'].default_value=.22
            o.data.materials.append(ma)
    if water is None:raise RuntimeError('Acquired wooden tub has no actual water surface')
    bpy.context.view_layer.update();wl,wh=mesh_bounds(water);waterline=(wl.z+wh.z)/2
    # Original metal hoops use the same pale timber as the walls, removing the
    # barrel-band silhouette; only the actual top lip gets reddish wood grain.
    wall_ma=timber('pool_horizontal_pale_boards','#f0dfb8','#ad9068')
    rim_ma=timber('pool_horizontal_cedar_rim','#d5a06c','#8b4e2e',True)
    for ob in tub.children_recursive:
        if ob.type!='MESH' or 'Water' in ob.name:continue
        ob.data=ob.data.copy()
        ob.data.materials.clear()
        ob.data.materials.append(wall_ma)
        ob.data.materials.append(rim_ma)
        ob.data.materials.append(R.material('pool_inner_liner','#d6eee5',.32))
        for poly in ob.data.polygons:
            world_center=ob.matrix_world@poly.center
            poly.material_index=1 if world_center.z>waterline+.07 else 0
            world_normal=(ob.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
            radial=Vector((world_center.x,world_center.y+1.8,0))
            if world_normal.dot(radial)<-.15 and world_center.z>waterline-.65:
                poly.material_index=2
    # The source prop is a SWIM RING with a duck head, not a solid bath duck.
    # Extract the genuine torus from the acquired CC0 flamingo pool toy, then
    # reuse the head/beak of the CC0 CreativeTrio duck. Its original lower body
    # sits below water/inside the tube, so no cut neck edge is exposed.
    float_root=R.empty('pool_acquired_duck_swim_ring',(-1.65,-1.8,waterline))
    ring=asset('pool_ring_hatmyguy.glb',3.0)
    bpy.context.view_layer.update()
    for ob in ring.children_recursive:
        if ob.type!='MESH':continue
        # GLTF original torus has z in [-.006007,.006007], full toy top .025195.
        # Normalization to height3 puts the last torus vertex at z1.1552.
        remove_faces(ob,lambda pts:max(p.z for p in pts)>1.17)
        ob.data.materials.clear();ob.data.materials.append(R.material('pool_inflatable_yellow','#ecf32a',.25))
        for poly in ob.data.polygons:poly.material_index=0;poly.use_smooth=True
        sub=ob.modifiers.new('soft_inflated_acquired_ring','SUBSURF');sub.levels=1;sub.render_levels=1
    ring.parent=float_root;ring.location=(0,0,-.23);ring.scale=(.82,.90,.42)
    duck=asset('rubber_duck_creativetrio.glb',2.8);duck.name='pool_acquired_duck_head_beak'
    bpy.context.view_layer.update()
    for ob in duck.children_recursive:
        if ob.type!='MESH':continue
        remove_faces(ob,lambda pts:False)
        for poly in ob.data.polygons:poly.use_smooth=True
        ob.data.normals_split_custom_set([(0,0,0)]*len(ob.data.loops))
        for i,ma in enumerate(ob.data.materials):
            ma=ma.copy();ob.data.materials[i]=ma
            bs=ma.node_tree.nodes.get('Principled BSDF')
            if bs:
                bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.25
                bs.inputs['Coat Weight'].default_value=.28
        ob.data.update()
    duck_glasses(duck)
    duck.parent=float_root;duck.location=(-.65,1.5,-1.10);duck.scale=(1.12,1.12,1.12)
    duck.rotation_euler.z=math.radians(175)
    float_root['waterline_base']=float_root.location.z
    # Three visual depth planes: near lawn/flower border, neighbourhood, then hills.
    for x,y,h,yaw,col in [(-22,-55,7.6,16,'#c0a2a5'),(-7,-48,8.0,22,'#d1cba5'),(8,-52,9.0,-10,'#80a1b3')]:
        town_house((x,y,0),h,yaw,col)
    # Tile the acquired author Bush meshes directly on the actual hill surface.
    # This low foliage fills the visible slopes without raising tree trunks off
    # the ground or leaving the skyline as a row of isolated lollipops.
    hills=[(-75,4,38,26,26),(-37,-14,38,29,33),(0,0,40,25,26),(36,-8,42,28,36),(80,7,38,30,24)]
    for row in range(6):
        for i in range(31):
            x=(i-15)*6.3+(row%2)*3.15;y=-128-row*7.2
            surf=max(0,max(-3+rz*1.10*math.sqrt(max(0,1-((x-cx*1.10)/(rx*1.10))**2-((y-(-155+cy*1.10))/(ry*1.10))**2)) for cx,cy,rx,ry,rz in hills))
            bush=R.place('5003870763',(x,y,surf-.6),scale=.90+.09*((i+row)%4),yaw=(i*31+row*17)%360)
            for ob in bush.children_recursive:
                if ob.type=='MESH':
                    ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(R.noise('pool_forest_foliage','#28643a','#64923a',3.3,.96,.12))
    tub.rotation_euler.z=math.radians(12)
    tub.scale.x*=.76;tub.location.x=-1.6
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
    R.STATE['pool_drop_origin']=(0,-6.7,.18)
    drops=[]
    for i in range(12):
        ma=R.material('pool_splash_drop_'+str(i%2),'#c4faff' if i%2 else '#3edce5',.16)
        ob=R.sphere('pool_late_splash_drop',(0,0,-3),(.075,.075,.18),ma,sub=1)
        ob.hide_render=True
        drops.append((ob,-1.0+2.0*(i%5)/4,(i*.137)%1,1.7+.11*(i%3)))
    R.STATE['pool_drops']=drops
    # Custom water VFX: the reference's white burst rises around the feet,
    # above the back rim. This is an effect, not a substitute furniture asset.
    splash_ma=R.material('pool_white_splash_burst','#f0ffff',.24,.16)
    jets=[]
    for i,(x,y,h,lean) in enumerate([(-1.65,-7.0,2.25,-.18),(-1.20,-6.65,2.7,-.2),
                                    (-.73,-6.85,2.1,.08),(-.30,-6.60,2.5,.12),
                                    (.24,-6.64,2.15,-.10),(.70,-6.85,2.6,.15),
                                    (1.24,-6.68,2.35,.22),(1.65,-7.0,2.0,.20)]):
        width=.55 if i%2 else .42
        jet=R.mesh('pool_late_white_splash_%02d'%i,[(-width/2,0,0),(width/2,0,0),(lean,0,h*1.30)],[(0,1,2)],splash_ma)
        jet.location=(x,y,.03);jet.hide_render=True;jet.visible_shadow=False
        jets.append((jet,i*.7))
    R.STATE['pool_splash_jets']=jets
    return {'pool_water':water,'swim_ring':float_root,'pool_basin':tub}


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
    fence_xs=(-24,-12,0,12,24) if sandbags else (-25,-15,19)
    fence_line(-1.1,fence_xs,.63)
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
    # The story's painted accusation belongs on a continuous closed door, not
    # behind moving shutter slats. Reuse an actual acquired leaf for this beat.
    door_front=home_y+8.92*.9
    if data['r01'].get('source_action') in ('accusation_high','accusation_near'):
        reused_closed_door((-6.75,door_front,4.05))
    accusation=label('KẺ HỦY DIỆT\nTHỊ TRẤN',(-6.75,door_front+.105,6.0),1.02,'#801d22')
    bpy.context.view_layer.update()
    accusation.scale.x*=min(1,4.05/max(.01,accusation.dimensions.x))
    # Preserve the story's shutter animation using the already approved shutter
    # components, anchored to the actual native window (no facade overlay).
    shutters=[]
    wy=home_y+8.501*.9+.38
    for side in (-1,1):
        hinge=R.empty('home_shutter_hinge',(3.69+side*2.61,wy,5.4));hinge['shutter_side']=side
        R.box('home_shutter',(side*1.30,0,0),(2.6,.18,3.5),R.wood('home_shutter_wood','#4b6751','#789773'),parent=hinge)
        for z in (-1.25,-.625,0,.625,1.25):R.box('shutter_slat',(side*1.30,.12,z),(2.44,.06,.10),R.material('home_shutter_slat','#48614b'),parent=hinge)
        shutters.append(hinge)
    door=R.empty('home_native_door_handle',(-6.75,home_y+8.5*.9,3.1))
    for j,(dy,h) in enumerate(((1.1,.9),(2.2,.45))):
        R.box('home_door_step',(-7.7,home_y+8.5*.9+dy,h/2),(10.0,1.2,h),R.paving('home_entry_step'))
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


def add_busroad_depth(dry=False):
    if dry:
        land=R.box('dry_bus_outer_land',(0,0,-.7),(360,440,.4),R.noise('dry_bus_land','#c8b992','#e7dfbc',.4,.98,.035),bevel=0)
        for i,(x,y,rz) in enumerate([(-74,142,22),(-28,161,15),(37,157,25),(84,153,18),(-67,-150,21),(47,-158,26)]):
            R.sphere('dry_bus_distant_hill',(x,y,-4),(42,34,rz),R.noise('dry_rock','#8f9583','#b4b69d',2,.98,.10),sub=2)
        for side in (-1,1):
            for j,y in enumerate(range(-75,90,22)):
                R.box('rural_boundary_post',(side*18,y,4),(.65,.65,8),R.wood('rural_post','#805632','#b0824d'),bevel=.04)
                if j%3==0:
                    bush=R.place('5003870763',(side*27,y+9,0),scale=.38,yaw=j*31)
        return
    g=ground('bus_outer_land',(360,400));g.location.z=-.5
    landscape('bus_hills',(0,190),1.3)
    landscape('bus_hills_reverse',(0,-185),1.2)
    for i,(x,y) in enumerate([(-42,-65),(39,-44),(-44,-14),(42,19),(-45,51),(43,79)]):
        native_house((x,y,0),.65,90 if x<0 else -90,i%3==0)
        R.place('14355085874',(x*.7,y,0),scale=.65,yaw=90)
    for x in (-13.5,13.5):R.box('bus_sidewalk',(x,0,-.015),(2.7,180,.12),R.paving('bus_walk'),bevel=0)
    for i,y in enumerate((-57,-22,12,46,80)):
        R.place('15077974482',((-1 if i%2 else 1)*15.5,y,0),scale=.58)


def long_street(scene,data):
    """Open longitudinal road for front crowd and rear procession cameras."""
    ground('long_street_land',(350,420))
    R.box('long_street_road',(0,5,-.035),(22,230,.12),S.asphalt_mat('long_street_road'),bevel=0)
    for x in (-.16,.16):R.box('long_street_centerline',(x,5,.03),(.09,230,.018),R.material('long_street_yellow','#edd568'),bevel=0)
    for side in (-1,1):
        R.box('long_street_sidewalk',(side*13.5,5,.01),(4.8,230,.18),R.paving('long_street_walk'),bevel=0)
        for j,y in enumerate((-85,-49,-13,23,59,95)):
            town_house((side*(24.5+(j%2)*1.5),y,0),17.5+(j%3),90*side,['#b99580','#a3b4ab','#aca3bb'][j%3])
        for j,y in enumerate((-72,-35,7,44,81)):
            R.tree(side*17.2,y,scale=.84+(j%2)*.12,seed=1600+20*side+j)
            R.place('15077974482',(side*12.8,y+8,0),scale=.47)
            if j%2==0:R.place('14874085291',(side*15.1,y+12,0),scale=.65,yaw=side*90)
    landscape('long_street_hills_front',(0,167),1.1)
    landscape('long_street_hills_back',(0,-164),1.1)
    town_house((0,105,0),20,180,'#ad8c75')
    town_house((0,-112,0),20,0,'#a28a82')
    # Fill camera-facing hill slopes with actual author foliage, not a flat
    # green end-wall at the road's vanishing point.
    for side in (-1,1):
        for row in range(3):
            y=side*(125+row*8)
            for i in range(19):
                x=(i-9)*8.2+(row%2)*3.1
                off=167 if side>0 else -164
                z=max(0,max(-3+rz*1.1*math.sqrt(max(0,1-((x-cx*1.1)/(rx*1.1))**2-((y-(off+cy*1.1))/(ry*1.1))**2)) for cx,cy,rx,ry,rz in [(-75,4,38,26,26),(-37,-14,38,29,33),(0,0,40,25,26),(36,-8,42,28,36),(80,7,38,30,24)]))-.3
                bush=R.place('5003870763',(x,y,z),scale=.85+.12*((i+row)%3),yaw=i*23)
    return {}


def community_plaza(scene,data):
    from full_sets import asset
    ground('plaza_lawn',(240,240),(0,-45))
    R.box('plaza_stone',(0,-2,-.01),(48,32,.2),R.paving('plaza_stone'))
    R.box('plaza_road',(0,17,-.025),(130,10,.12),S.asphalt_mat('plaza_road'))
    for y in (16.8,17.1):R.box('plaza_road_line',(0,y,.04),(130,.08,.02),R.material('plaza_line','#e7d997'))
    fountain=asset('fountain.glb',9.0);fountain.location=(0,-8.5,.08)
    for side in (-1,1):
        town_house((side*39,-34,0),18.5,side*12,'#b9a79f' if side<0 else '#9eafb8')
        for j,(x,y) in enumerate(((11,-17),(20,-24),(27,-8))):
            R.tree(side*x,y,scale=1.05+j*.15,seed=1750+side*10+j)
        R.place('14874085291',(side*11,-5,0),scale=.8)
        R.place('15077974482',(side*14,4,0),scale=.55)
        R.place('9053621191',(side*11,-11,0),scale=.65)
    landscape('plaza_hills',(0,-108),1.0)
    return {'plaza_fountain':fountain}


def townhall(scene,data):
    from full_sets import label
    ground('townhall_lawn',(220,220),(0,-36))
    R.box('townhall_square',(0,2,-.04),(65,50,.2),R.paving('townhall_square'))
    # Native substantial MainHouse gives visible full volume and roof, whereas
    # the removed slab used to cover a tiny house and pretend to be town hall.
    civic=town_house((0,-23,0),25,0,'#c4bda3')
    for x,y,s in [(-42,-36,.75),(43,-39,.8)]:native_house((x,y,0),s,0)
    label('TÒA THỊ CHÍNH',(0,-15.58,11.2),1.05,'#433a2c')
    R.box('festival_notice_back',(0,-15.52,15.4),(13.0,.18,4.3),R.material('festival_notice_red','#9d1826'),bevel=.06)
    label('LỄ HỘI THỊ TRẤN\nNGÀY MAI',(0,-15.38,15.5),1.15,'#fff1d2')
    # A continuous architectural landing physically supports both the speaker
    # and lectern at z2; the old separate rear steps left them floating.
    stone=R.noise('civic_stone','#b1b29f','#d1cfba',4,.9,.08)
    R.box('civic_landing',(0,-2.55,1.03),(22,8.9,1.94),stone)
    for i in range(4):
        top=(4-i)*.4
        R.box('civic_step',(0,2.4+i,(top+.06)/2),(22,1.25,top-.06),stone)
    podium=R.box('podium',(0,-.5,3.0),(3.5,2.1,2.0),R.wood('podiumwood','#68442b','#8b663b'))
    R.box('podium_top',(0,-.5,4.05),(4,2.5,.22),R.material('podiumtop','#a77e48'),rot=(8,0,0))
    import proplib
    mic=proplib.build('microphone');mic.location=(-1.0,-.85,4.18);mic.scale=(.29,)*3
    mic.rotation_euler.x=math.radians(16)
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


def set_head_skin(rig,color):
    for ma in rig['parts']['Head'].data.materials:
        if ma.use_nodes:
            for node in ma.node_tree.nodes:
                if node.bl_idname=='ShaderNodeMix':node.inputs[6].default_value=S.hexcol(color)


def remove_native_accessories(rig,keep=()):
    for ob in list(rig['collection'].objects):
        if ob.type=='MESH' and ob not in rig['parts'].values() and not any(k.lower() in ob.name.lower() for k in keep):
            bpy.data.objects.remove(ob,do_unlink=True)


def attach_native_accessory(rig,avatar,contains,color=None,name=None):
    import rbx_import
    folder=R.STATE['author_root']/'assets/avatars_classic'/avatar
    d=json.loads((folder/'avatar.json').read_text());a=next(a for a in d['accessories'] if contains.lower() in a['name'].lower())
    ma=rbx_import.accessory_material('reused_'+str(a['id'])+'_'+str(color),str(folder/a['texture']) if a['texture'] else None,a['tint'])
    if color:
        ma=ma.copy();nt=ma.node_tree;tex=next((n for n in nt.nodes if n.type=='TEX_IMAGE'),None)
        bs=nt.nodes.get('Principled BSDF')
        if tex:
            bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tex.outputs['Color'],bw.inputs[0])
            ramp=nt.nodes.new('ShaderNodeValToRGB');base=S.hexcol(color)
            ramp.color_ramp.elements[0].color=tuple(v*.34 for v in base[:3])+(1,)
            ramp.color_ramp.elements[1].position=.75;ramp.color_ramp.elements[1].color=tuple(min(1,v*1.15) for v in base[:3])+(1,)
            nt.links.new(bw.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        else:bs.inputs['Base Color'].default_value=S.hexcol(color)
    ob=rbx_import.make_mesh(name or 'reused_'+a['name'],a,ma,rig['collection']);ob.parent=rig['parts']['Head']
    return ob


def style_editor_head(rig,actor_name):
    before=set(bpy.data.objects);remove_native_accessories(rig,keep=('round glasses',))
    # Use the acquired, connected native short hair mesh. Pal Hair is made of
    # separated broad strips and reads as dangling paper when recolored silver.
    hair=attach_native_accessory(rig,'teacher','Horn.002Accessory','#a7aaa8','editor_reused_swept_hair')
    hair.data=hair.data.copy()
    for v in hair.data.vertices:
        if v.co.z>.30:v.co.z=.30+(v.co.z-.30)*.55
    hair.location=(0,-.10,.12)
    moustache=attach_native_accessory(rig,'principal','GrayOfficerStache','#deded7','editor_reused_officer_moustache')
    moustache.location.z=-.20
    set_head_skin(rig,'#f4cb54')
    R.STATE['actor_additions'].setdefault(actor_name,[]).extend(o for o in bpy.data.objects if o not in before)


def style_teacher_head(rig,actor_name):
    before=set(bpy.data.objects);remove_native_accessories(rig,keep=('round glasses',))
    hair=attach_native_accessory(rig,'mom','Hair Bun','#704329','teacher_reused_neat_bun')
    hair.data=hair.data.copy();hair.location.y=-.12
    # Lift only hanging front strands so the existing bun does not cover eyes.
    for v in hair.data.vertices:
        if v.co.y>.15 and v.co.z<.20:v.co.z=.20+(v.co.z-.20)*.30
    set_head_skin(rig,'#f4cb54')
    R.STATE['actor_additions'].setdefault(actor_name,[]).extend(o for o in bpy.data.objects if o not in before)


def style_leader_details(rig,actor_name):
    before=set(bpy.data.objects);remove_native_accessories(rig)
    hair=attach_native_accessory(rig,'teacher','Horn.002Accessory','#989b9c','mayor_reused_silver_hair')
    hair.data=hair.data.copy()
    for v in hair.data.vertices:
        if v.co.z>.35:v.co.z=.35+(v.co.z-.35)*.72
    hair.location=(0,-.07,.10)
    set_head_skin(rig,'#eddbaf')
    torso=rig['parts']['Torso'];black=R.material('mayor_black_tuxedo','#171b22');cream=R.material('mayor_tuxedo_shirt','#efe3c8')
    R.mesh('mayor_black_lapels',[(-.9,.55,1),(-.4,.56,1),(0,.57,-.35),(-.6,.56,-.8),(.9,.55,1),(.4,.56,1),(.6,.56,-.8)],[(0,1,2,3),(4,6,2,5)],black,parent=torso)
    R.mesh('mayor_cream_shirt',[(-.36,.58,.95),(.36,.58,.95),(0,.58,-.32)],[(0,1,2)],cream,parent=torso)
    for side in (-1,1):R.mesh('mayor_bow_tie',[(0,.61,.78),(side*.26,.61,.95),(side*.26,.61,.64)],[(0,1,2)],black,parent=torso)
    R.STATE['actor_additions'].setdefault(actor_name,[]).extend(o for o in bpy.data.objects if o not in before)


def uniform_material(name,part,cloth,reflective=False):
    ma=sleeve_material(name,cloth,skin='#edc75d') if 'Arm' in part else R.material(name,cloth,.82)
    if not reflective:return ma
    nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Generated'],sp.inputs[0])
    bands=nt.nodes.new('ShaderNodeValToRGB');cr=bands.color_ramp;cr.interpolation='CONSTANT'
    cr.elements[0].position=0;cr.elements[0].color=S.hexcol(cloth);cr.elements[1].position=1;cr.elements[1].color=S.hexcol(cloth)
    for v,c in ((.18,'#c4ea27'),(.22,'#e9e8d8'),(.25,'#c4ea27'),(.29,cloth),(.56,'#c4ea27'),(.60,'#e9e8d8'),(.63,'#c4ea27'),(.67,cloth)):
        cr.elements.new(v).color=S.hexcol(c)
    nt.links.new(sp.outputs['Z'],bands.inputs[0]);nt.links.new(bands.outputs['Color'],bs.inputs['Base Color'])
    return ma


def style_service_worker(rig,actor_name,role):
    before=set(bpy.data.objects);remove_native_accessories(rig);set_head_skin(rig,'#edc75d')
    parts=rig['parts'];head=parts['Head']
    for pname,ob in parts.items():
        if pname=='Head':continue
        cloth='#9b895b' if role=='firefighter' else '#e4e9e5' if 'Leg' not in pname else '#24345e'
        ob.data.materials.clear();ob.data.materials.append(uniform_material(role+'_'+pname,pname,cloth,role=='firefighter'))
    if role=='firefighter':
        from full_sets import asset
        temp=asset('fireman_benmitchell.glb',5)
        keep=next(o for o in temp.children_recursive if o.type=='MESH' and o.name.split('.')[0]=='Part' and o.name.split('.')[1]=='7')
        bpy.context.view_layer.update();lo,hi=mesh_bounds(keep);world=keep.matrix_world.copy();mid=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));fac=2.3/(hi.x-lo.x)
        keep.data=keep.data.copy()
        for v in keep.data.vertices:
            p=(world@v.co-mid)*fac;p.z*=.78;v.co=p
        doomed=[o for o in temp.children_recursive if o is not keep]
        keep.parent=head;keep.matrix_parent_inverse.identity();keep.location=(0,-.10,.47);keep.rotation_euler=(0,0,math.pi);keep.scale=(1,1,1)
        keep.data.materials.clear();keep.data.materials.append(R.material('firefighter_acquired_helmet_red','#c51d2f',.5))
        for ob in doomed:bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.objects.remove(temp,do_unlink=True)
    else:
        cap=attach_native_accessory(rig,'pizza_guy','Red Cap','#273d69','driver_reused_blue_cap')
        tie=R.material('driver_tie','#1d2b3f')
        R.mesh('driver_shirt_tie',[(0,.56,.82),(-.16,.56,.65),(0,.56,-.75),(.16,.56,.65)],[(0,1,2,3)],tie,parent=parts['Torso'])
    R.STATE['actor_additions'][actor_name]=[o for o in bpy.data.objects if o not in before]


def style_pupil(rig,actor_name,role):
    before=set(bpy.data.objects);parts=rig['parts']
    if role in ('pupil_redcap','pupil_greencap'):
        remove_native_accessories(rig,keep=('Red Cap',))
        for ob in rig['collection'].objects:
            if ob.type=='MESH' and ob not in parts.values():
                ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(R.material(role+'_cap','#171b23' if role=='pupil_redcap' else '#347647'))
    elif role=='pupil_blond':
        for ob in rig['collection'].objects:
            if ob.type=='MESH' and ob not in parts.values():
                ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(R.material('pupil_blond_hair','#d5ae52'))
    for pname,ob in parts.items():
        if pname=='Head':continue
        cloth='#bd252e' if role in ('pupil_redcap','pupil_greencap') else '#263e58' if role=='pupil_denim' else '#886245'
        if 'Leg' in pname:cloth='#18212b' if role=='pupil_redcap' else '#294366'
        ob.data.materials.clear();ob.data.materials.append(sleeve_material(role+'_'+pname,cloth) if 'Arm' in pname else R.material(role+'_'+pname,cloth,.8))
    if role=='pupil_denim':
        R.mesh('denim_white_tshirt',[(-.38,.54,1),(.38,.54,1),(.32,.55,-1),(-.32,.55,-1)],[(0,1,2,3)],R.material('denim_white','#e8e6d5'),parent=parts['Torso'])
    if role=='pupil_blond':
        for z in (-.65,-.15,.35,.85):R.box('pupil_shirt_stripe',(0,.555,z),(1.95,.018,.10),R.material('pupil_brown_stripe','#d7bd88'),parent=parts['Torso'],bevel=0)
    R.STATE['actor_additions'][actor_name]=[o for o in bpy.data.objects if o not in before]
