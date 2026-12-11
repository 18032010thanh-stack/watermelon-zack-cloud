"""R01 art direction/prop adapter for the unchanged author renderer.

Reuses original R6 rigs, faces, model importer, materials and lighting helpers.
Task-specific construction is approved for matching the supplied reference.
No source video pixels/audio are used as renderable scene content.
"""
from pathlib import Path
import math, random, sys
import bpy
from mathutils import Vector, Euler
import sets as S

STATE={}
M={}


def material(name,color,rough=.55,emit=0):
    if name not in M:M[name]=S.mat('r01_'+name,color,rough=rough,emit=emit)
    return M[name]


def box(name,loc,size,ma,bevel=.04,parent=None,rot=None):
    ob=S.box(name,loc,size,ma,bevel=bevel)
    if parent:ob.parent=parent
    if rot:ob.rotation_euler=tuple(math.radians(v) for v in rot)
    return ob


def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(o)
    o.location=loc;o.parent=parent;return o


def sphere(name,loc,scale,ma,parent=None,sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale;o.parent=parent
    o.data.materials.append(ma)
    for p in o.data.polygons:p.use_smooth=True
    return o


def cyl(name,loc,radius,depth,ma,parent=None,rot=(0,0,0),vertices=32,r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=radius,
                                  radius2=radius if r2 is None else r2,depth=depth,location=loc)
    o=bpy.context.object;o.name=name;o.rotation_euler=tuple(math.radians(v) for v in rot)
    o.parent=parent;o.data.materials.append(ma)
    be=o.modifiers.new('edge','BEVEL');be.width=.04;be.segments=2
    for p in o.data.polygons:p.use_smooth=True
    return o


def torus(name,loc,R,r,ma,parent=None,rot=(90,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=10,location=loc,
                                   major_radius=R,minor_radius=r)
    o=bpy.context.object;o.name=name;o.rotation_euler=tuple(math.radians(v) for v in rot)
    o.parent=parent;o.data.materials.append(ma)
    for p in o.data.polygons:p.use_smooth=True
    return o


def curve(name,points,r,ma,parent=None):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=2
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    ob=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(ma);ob.parent=parent;return ob


def mesh(name,verts,faces,ma,uvs=None,parent=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    me.materials.append(ma)
    if uvs:
        uv=me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=parent;return o


def image_material(filename):
    k='image_'+filename
    if k in M:return M[k]
    p=STATE['project_root']/'r01_newspaper/graphics'/filename
    if not p.exists():raise FileNotFoundError(p)
    ma=material(k,'#ffffff',.75)
    nt=ma.node_tree;b=nt.nodes.get('Principled BSDF');tx=nt.nodes.new('ShaderNodeTexImage')
    tx.image=bpy.data.images.load(str(p),check_existing=True);tx.interpolation='Linear'
    nt.links.new(tx.outputs['Color'],b.inputs['Base Color'])
    b.inputs['Specular IOR Level'].default_value=.1
    return ma


def sign(filename,loc,w,h,yaw=0,parent=None):
    o=mesh('r01_sign_'+filename,[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],
           [(0,1,2,3)],image_material(filename),[(0,0),(1,0),(1,1),(0,1)],parent)
    o.location=loc;o.rotation_euler[2]=math.radians(yaw);return o


def noise(name,c1,c2,scale=5,rough=.8,bump=.2):
    if name not in M:
        M[name]=S._noise_mat('r01_'+name,c1,c2,scale=scale*100,rough=rough,bump=bump)
        for n in M[name].node_tree.nodes:
            if n.bl_idname=='ShaderNodeBump':n.inputs['Distance'].default_value=.1 if name in ('rock','water') else .045
    return M[name]


def brick(name,c1,c2,mortar='#b8aaa0',scale=.8):
    if name not in M:M[name]=S._brick_mat('r01_'+name,c1,c2,mortar,scale)
    return M[name]


def wood(name,c1,c2):
    ma=noise(name,c1,c2,6,.65,.16)
    nt=ma.node_tree
    if not ma.get('r01_wood'):
        tex=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeTexCoord')
        mp=nt.nodes.new('ShaderNodeVectorMath');mp.operation='MULTIPLY'
        mp.inputs[1].default_value=(4,4,.13);nt.links.new(tex.outputs['Object'],mp.inputs[0])
        for n in nt.nodes:
            if n.bl_idname=='ShaderNodeTexNoise':nt.links.new(mp.outputs['Vector'],n.inputs['Vector'])
        ma['r01_wood']=True
    return ma


def fill_light(loc,target,energy=3500,size=25):
    d=bpy.data.lights.new('r01_soft_fill','AREA');d.energy=energy;d.shape='DISK';d.size=size
    d.color=(1,.97,.9)
    o=bpy.data.objects.new('r01_soft_fill',d);bpy.context.scene.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o


def paving(name='paving',wet=False):
    if name in M:return M[name]
    ma=material(name,'#c8cbd1',.22 if wet else .78)
    nt=ma.node_tree;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord')
    br=nt.nodes.new('ShaderNodeTexBrick');br.inputs['Scale'].default_value=.48
    br.inputs['Brick Width'].default_value=1;br.inputs['Row Height'].default_value=1
    br.inputs['Mortar Size'].default_value=.011
    br.inputs['Color1'].default_value=S.hexcol('#c9d3e2' if not wet else '#6a8d9f')
    br.inputs['Color2'].default_value=S.hexcol('#e7eaf0' if not wet else '#a0bac8')
    br.inputs['Mortar'].default_value=S.hexcol('#9ca6b5')
    nt.links.new(tc.outputs['Object'],br.inputs['Vector']);nt.links.new(br.outputs['Color'],b.inputs['Base Color'])
    bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.20;bu.inputs['Distance'].default_value=.028
    nt.links.new(br.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs['Normal'],b.inputs['Normal'])
    return ma


def water_material():
    ma=noise('water','#087e99','#64cedb',.8,.18,.35)
    b=ma.node_tree.nodes['Principled BSDF'];b.inputs['Metallic'].default_value=.25
    b.inputs['Coat Weight'].default_value=.4
    return ma


def particle_material(kind):
    key='particle_'+kind
    if key in M:return M[key]
    ma=bpy.data.materials.new('r01_'+key);ma.use_nodes=True;M[key]=ma
    nt=ma.node_tree;nt.nodes.clear();N=nt.nodes;L=nt.links.new
    out=N.new('ShaderNodeOutputMaterial');tr=N.new('ShaderNodeBsdfTransparent');em=N.new('ShaderNodeEmission')
    uv=N.new('ShaderNodeTexCoord');v=N.new('ShaderNodeVectorMath');v.operation='SUBTRACT'
    L(uv.outputs['UV'],v.inputs[0]);v.inputs[1].default_value=(.5,.5,0)
    le=N.new('ShaderNodeVectorMath');le.operation='LENGTH';L(v.outputs['Vector'],le.inputs[0])
    edge=N.new('ShaderNodeMapRange');L(le.outputs['Value'],edge.inputs['Value'])
    edge.inputs['From Min'].default_value=.12;edge.inputs['From Max'].default_value=.5
    edge.inputs['To Min'].default_value=1;edge.inputs['To Max'].default_value=0;edge.clamp=True
    nz=N.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=5;nz.inputs['Detail'].default_value=4
    L(uv.outputs['UV'],nz.inputs['Vector'])
    alpha=N.new('ShaderNodeMath');alpha.operation='MULTIPLY';L(edge.outputs['Result'],alpha.inputs[0]);L(nz.outputs['Fac'],alpha.inputs[1])
    gain=N.new('ShaderNodeMath');gain.operation='MULTIPLY';L(alpha.outputs[0],gain.inputs[0]);gain.inputs[1].default_value=2.4 if kind=='fire' else 1.65;gain.use_clamp=True
    ramp=N.new('ShaderNodeValToRGB')
    if kind=='fire':
        sep=N.new('ShaderNodeSeparateXYZ');L(uv.outputs['UV'],sep.inputs[0]);L(sep.outputs['Y'],ramp.inputs[0])
        ramp.color_ramp.elements[0].color=S.hexcol('#ffe97c');ramp.color_ramp.elements[1].color=S.hexcol('#c62a09')
        ramp.color_ramp.elements.new(.45).color=S.hexcol('#ff8715');em.inputs['Strength'].default_value=2
    else:
        L(nz.outputs['Fac'],ramp.inputs[0]);ramp.color_ramp.elements[0].color=S.hexcol('#d5e0df' if kind=='steam' else '#293237');ramp.color_ramp.elements[1].color=S.hexcol('#f8fbf9' if kind=='steam' else '#8b9290');em.inputs['Strength'].default_value=.8
    L(ramp.outputs['Color'],em.inputs['Color'])
    mix=N.new('ShaderNodeMixShader');L(gain.outputs[0],mix.inputs[0]);L(tr.outputs[0],mix.inputs[1]);L(em.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs['Surface'])
    try:ma.surface_render_method='BLENDED'
    except Exception:pass
    ma['no_haze']=True
    return ma


def particle(kind,loc,scale):
    from fx_particles_v7 import create_particle
    return create_particle(__import__(__name__),kind,loc,scale)


def place(mid,loc,scale=1,yaw=0):
    return S._models().place(mid,loc,yaw=yaw,scale=scale)


def glb_asset(name,loc,target,rot=0):
    path=STATE['project_root']/'ep01_gravity/assets'/name
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path))
    obs=[o for o in bpy.data.objects if o not in before];root=empty('reuse_'+name)
    for o in obs:
        if o.parent not in obs:o.parent=root
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box]
    lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
    s=target/(hi.z-lo.z);root.scale=(s,s,s)
    root.location=(loc[0]-(lo.x+hi.x)*s/2,loc[1]-(lo.y+hi.y)*s/2,loc[2]-lo.z*s)
    root.rotation_euler[2]=math.radians(rot);return root


def tree(x,y,z=0,scale=1,seed=0):
    r=random.Random(seed);wood=noise('bark','#49372a','#8d7356',5,.9,.2)
    cyl('tree_trunk',(x,y,z+4*scale),.5*scale,8*scale,wood,r2=.28*scale,vertices=10)
    for j in range(5):
        a=j*1.26+r.random()*.4
        dx=math.cos(a)*2.1*scale;dy=math.sin(a)*2.1*scale
        curve('branch',[(x,y,z+5*scale),(x+dx,y+dy,z+8*scale)],.22*scale,wood)
        sphere('canopy',(x+dx,y+dy,z+(8+r.random())*scale),
               (3.4*scale,2.9*scale,2.6*scale),noise('leaf%d'%(j%3),'#256338','#568341',4,.9,.3),sub=2)


def rail(x0,x1,y,z):
    ma=material('iron','#18232b',.28)
    for x in range(math.ceil(x0),math.floor(x1)+1,2):
        cyl('rail_post',(x,y,z+1.7),.08,3.4,ma,vertices=12)
        sphere('post_cap',(x,y,z+3.4),(.14,.14,.14),ma,sub=1)
    for h in [.4,2.9]:box('railing',(x0/2+x1/2,y,z+h),(x1-x0,.1,.12),ma,bevel=.015)


def shopfront(x,y,color,w=12,h=17):
    bricks=brick('brick_'+color,color,'#795246')
    cream=material('trim','#e5dfcf');dark=material('window_frame','#183d43',.4)
    glass=material('warm_window','#e7ed72',.26,.25)
    box('shop_wall',(x,y+1,h/2),(w,2,h),bricks)
    for z in [.35,h-1,h+.2]:box('cornice',(x,y-.2,z),(w+.4,1,.5),cream)
    for wx in [x-w*.31,x+w*.31]:
        box('shop_window',(wx,y-.2,8),(3.1,.15,9.5),glass)
        for xx in [wx-1.6,wx,wx+1.6]:box('window_vertical',(xx,y-.35,8),(.15,.2,9.8),dark)
        for zz in [3.2,8,12.8]:box('window_horizontal',(wx,y-.35,zz),(3.3,.2,.14),dark)
    box('door',(x,y-.25,3),(2.4,.2,6),material('door_teal','#397c67'))
    box('door_glass',(x,y-.4,4),(1.5,.1,2.4),glass)
    box('awning',(x,y-1.1,6.6),(4,2,.2),material('awning','#714a8b'),rot=(8,0,0))
    sphere('handle',(x+.75,y-.55,2.7),(.1,.1,.1),material('brass','#cda748'))


def opening_set():
    # Existing house models supply roofs, returns and actual building volume.
    # The oblique camera reads a street continuing behind the newspaper.
    # OP02 looks past x=-39.5 behind the left trees. Continue the paving under
    # the outer houses, with lower terrain so no camera ray falls into sky.
    box('opening_town_ground',(18,40,-.46),(340,240,.3),
        noise('opening_town_grass','#4b8b31','#89ab41',1.1,.95,.035),bevel=0)
    box('town_paving',(18,8,-.16),(210,110,.3),paving())
    box('street_road',(18,-10,-.23),(230,11,.28),S.asphalt_mat('r01_asphalt'))
    for x in range(-38,79,8):box('road_mark',(x,-10,-.07),(3.5,.15,.025),material('paint','#ede8bb'))
    for mid,loc,scale,yaw in [
        ('9870718323',(-21,24,0),.72,180),
        ('8881398029',(7,23,0),.85,180),
        ('8990504731',(42,28,0),.58,180),
        ('8881398029',(70,26,0),.75,180),
        ('8881398029',(-48,25,0),.82,180)]:
        place(mid,loc,scale=scale,yaw=yaw)
    for i,x in enumerate([-28,-8,17,39,61]):
        place('14874085291',(x+4,10.6,0),scale=.78,yaw=180)
        place('15077974482',(x-3,8.2,0),scale=.48)
        place('1353190583',(x+6,15,0),scale=.46)
    for i,(x,y,sc) in enumerate([(-11,5,1.18),(27,10,1.25),(56,11,1.35),(-37,10,1.35)]):
        tree(x,y,scale=sc,seed=400+i)
    red=material('hydrant_red','#c92129',.34)
    cyl('hydrant',(-3,-.5,1),.43,1.9,red)
    sphere('hydrant_cap',(-3,-.5,2),(.5,.5,.35),red)
    cyl('hydrant_port',(-3,-.5,1.1),.22,1.4,red,rot=(0,90,0))
    for i in range(4):box('paper_bundle',(-4.9,3.8,.12+i*.12),(2,1.7,.11),material('paper_edge','#e2ddd0'))
    # Reuse the repaired full-film room and house so proof inserts cannot drift.
    import full_interior_sets as I
    # The repaired gardens extend far beyond the actors. Isolate the inserts
    # so another set's expanded terrain/buildings cannot enter their windows.
    interior=I.home_room(bpy.context.scene,{'r01':{'source_action':'opening_breakfast'}},origin=(1000,0,0))
    hide_tree(interior['breakfast_chairs'][0],True)
    hide_tree(interior['breakfast_setting_hero'],True)
    hide_tree(interior['breakfast_paper_table'],True)
    interior['breakfast_table'].scale.x*=.82
    interior['breakfast_chairs'][1].location.x+=1.7
    interior['breakfast_chairs'][2].location.x-=1.7
    interior['breakfast_setting_mom'].location.x+=2.0
    interior['breakfast_setting_dad'].location.x-=2.0
    import opening_fidelity_v8
    opening_fidelity_v8.dress_opening(interior)
    import repair_exterior_sets as E
    # Reuse the acquired house assets, but place this insert explicitly.  The
    # complete home-front set also contains opposite-side houses; rotating that
    # whole set put one of those houses between this camera and the readers.
    E.ground('residential_insert_lawn',(180,200),(2001,50))
    E.town_house((2002,42,0),16,135,'#d9d4c4')
    E.native_house((1970,49,0),.65,155)
    E.native_house((2035,47,0),.68,145)
    for j,(x,y,sc) in enumerate([(1984,15,1.4),(2018,14,1.5),(2027,29,1.5),(1981,39,1.6)]):
        tree(x,y,scale=sc,seed=970+j)
    E.landscape('residential_insert_hills',(2001,110),1.0)
    for x in (1988,2001,2014):place('115166383514065',(x,11,0),scale=.63,yaw=180)
    box('residential_readers_pavement',(2001,1,.025),(23,8,.08),paving('residential_readers_paving'))


def baker_set():
    stone=noise('stepstone','#8a8d90','#c0c1ba',9,.85,.15)
    box('baker_square',(0,8,-.2),(130,140,.35),paving())
    # Eight real treads; actor ground keys follow these elevations.
    for i in range(8):
        h=(8-i)*.4;y=-5+i
        box('tread_%d'%i,(0,y,h/2),(13,1.03,h),stone,bevel=.025)
    box('landing',(0,-6,1.6),(14,2.2,3.2),stone)
    cream=brick('bakery_stucco','#ddd0b4','#cfc2a9','#b7ab95',.7);trim=material('bakery_trim','#eedfbe')
    walls=[]
    walls.append(place('9870718323',(0,-23,0),scale=.82,yaw=0))
    for x in [-8,8]:walls.append(box('bakery_entry_pier',(x,-7,8.5),(5,1,11),cream))
    doorwood=wood('bakery_door','#553924','#9a7044')
    walls.append(box('bakery_door',(0,-6.4,7.5),(6.8,.25,8.5),doorwood))
    for x in [-3.5,3.5]:walls.append(box('door_jamb',(x,-6.1,7.5),(.45,.8,9),trim))
    walls.append(box('lintel',(0,-6.1,12),(7.5,.8,.6),trim))
    for x in [-1.7,1.7]:
        for z in [5.7,9.1]:walls.append(box('door_panel',(x,-6.18,z),(2.5,.1,2.4),doorwood))
        walls.append(sphere('knob',(x*.32,-5.98,7),(.12,.12,.12),material('brass','#cda748')))
    for x in [-7.8,7.8]:
        cyl('column',(x,-6,7.8),.75,9.2,trim,vertices=20)
        for z in [3.5,12.3]:box('column_cap',(x,-6,z),(1.9,1.9,.6),trim)
    for i,x in enumerate([-19,19]):
        tree(x,5,scale=1.6,seed=i+40)
        place('14874085291',(x,9,0),scale=.8)
        place('15077974482',(x-3,11,0),scale=.5)
    for mid,x,y,sc in [('8881398029',-17,25,.75),('8990504731',18,31,.45),('8881398029',-39,49,.7),('8881398029',42,48,.72)]:
        place(mid,(x,y,0),scale=sc,yaw=180)
    for i,(x,y) in enumerate([(-33,31),(33,39),(-8,47),(13,56)]):tree(x,y,scale=1.45,seed=720+i)
    sphere('bakery_far_landscape',(0,91,3),(85,22,12),noise('bakery_hill','#4a7036','#7b9351',2,.95,.2),sub=2)
    STATE['baker_front']=walls


def pennants(x0,x1,y,z):
    dark=material('rope','#43392f')
    curve('pennant_string',[(x0,y,z),(0,y,z-.7),(x1,y,z)],.025,dark)
    for i,x in enumerate(range(int(x0)+1,int(x1),2)):
        zz=z-.7*(1-abs(x)/max(abs(x0),abs(x1)))
        mesh('pennant',[(x-.6,y,zz),(x+.6,y,zz),(x,y,zz-1.3)],[(0,1,2)],
             material('flag_%d'%(i%4),['#ce4144','#f0bc43','#416ea1','#56a760'][i%4]))


def climax_set():
    import repair_climax
    repair_climax.build(__import__(__name__))


def update_climax_state(scene,t,gate_open,flow_u,flood_u,fire,smoke,stage_fire=0):
    """Shared proof/full-film gate, connected flow, dry→wet and fire state."""
    import repair_climax
    repair_climax.update(__import__(__name__),scene,t,gate_open,flow_u,flood_u,fire,smoke,stage_fire)


def build(name,scene,look,data):
    STATE.clear();M.clear()
    rt=data['_r01_runtime'];STATE['author_root']=Path(rt['author_root'])
    task_root=Path(rt['project_root'])
    STATE['project_root']=task_root.parent if task_root.name=='r01_newspaper' else task_root
    STATE.update(actor_additions={},paper_objects={},cake={},proof=data.get('r01',{}).get('proof',rt.get('proof')))
    import lighting_v8
    light_profile=lighting_v8.apply(scene,look,'climax' if name=='r01_climax' else 'day')
    if name=='r01_opening':opening_set()
    elif name=='r01_baker':baker_set()
    elif name=='r01_climax':
        climax_set()
        STATE['variant']='festival_dam'
        import festival_fidelity_v8
        festival_fidelity_v8.build(sys.modules[__name__],data)
        import climax_fidelity_v8
        climax_fidelity_v8.build(sys.modules[__name__],data)
    else:raise ValueError('Unimplemented R01 set '+name)
    if name=='r01_opening':
        fill_light((10,-12,28),(0,5,2),4500,30)
        fill_light((1000,3,15),(1000,0,2),1800,12)
        fill_light((2001,-7,20),(2001,5,3),2600,18)
    elif name=='r01_baker':fill_light((7,12,21),(0,-1,3),3600,20)
    else:
        fill_light((12,-8,40),(0,3,20),4500,25)
        fill_light((0,-45,24),(0,-30,3),3500,30)
    lighting_v8.balance_fills(scene,light_profile)
    if name=='r01_opening':
        # The breakfast insert is enclosed at z11.3; the old fill above its
        # ceiling could not light the faces. This real key sits inside the
        # room and illuminates the acquired characters and table together.
        lamp=fill_light((1003.5,5.3,8.1),(1000.0,.2,4.2),1900,5.5)
        lamp.name='r01_breakfast_interior_key_v8';lamp.data.color=(1.0,.945,.84)
    return dict(night=False,look=look)


def body_material(name,role,part):
    key=f'{role}_{part}'
    if key in M:return M[key]
    skin='#ebc766'
    ma=material(key,'#f6f0da');nt=ma.node_tree;b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Generated'],sp.inputs[0])
    def mathnode(op,a,bv):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        if hasattr(a,'node'):nt.links.new(a,n.inputs[0])
        else:n.inputs[0].default_value=a
        n.inputs[1].default_value=bv;return n.outputs[0]
    def mix(f,a,bv):
        n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type='MIX';nt.links.new(f,n.inputs[0])
        for i,c in [(1,a),(2,bv)]:
            if hasattr(c,'node'):nt.links.new(c,n.inputs[i])
            else:n.inputs[i].default_value=S.hexcol(c)
        return n.outputs[0]
    if role=='hero':
        stripe=mathnode('GREATER_THAN',mathnode('PINGPONG',mathnode('MULTIPLY',sp.outputs['Z'],50),1),.5)
        color=mix(stripe,'#f8f8f3','#142c62')
        if 'Arm' in part:
            color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.38),color,skin)
        if 'Leg' in part:
            color=mix(mathnode('GREATER_THAN',sp.outputs['Z'],.5),skin,'#968257')
            color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.24),color,'#f4f3e5')
    elif role=='baker':
        color='#eee8cf'
        if 'Torso'==part:color='#f5efd9'
        if 'Leg' in part:
            ck=nt.nodes.new('ShaderNodeTexChecker');ck.inputs['Color1'].default_value=S.hexcol('#544839');ck.inputs['Color2'].default_value=S.hexcol('#b2a384');ck.inputs['Scale'].default_value=12
            nt.links.new(tc.outputs['Generated'],ck.inputs['Vector']);color=ck.outputs['Color']
            color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.24),color,'#548557')
            color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.065),color,'#ebe8d7')
        if 'Arm' in part:color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.25),'#eee8cf',skin)
    else:
        color='#e3b02a' if role=='courier' else '#a22e33'
        if 'Leg' in part:color='#474a4f'
        if 'Arm' in part:color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.25),color,skin)
    if hasattr(color,'node'):nt.links.new(color,b.inputs['Base Color'])
    else:b.inputs['Base Color'].default_value=S.hexcol(color)
    return ma


def style_actor(rig,actor_name,data):
    if data.get('r01',{}).get('proof')=='opening':
        import opening_fidelity_v8
        if opening_fidelity_v8.style_actor(rig,actor_name,data):return
    if actor_name.startswith('residential_'):
        import repair_exterior_sets as E
        parts=rig['parts'];E.set_head_skin(rig,'#ebc766')
        green=actor_name=='residential_1'
        if green:E.remove_native_accessories(rig)
        shirt='#326236' if green else '#ece9dd'
        trousers='#b29b75' if green else '#524b42' if actor_name=='residential_0' else '#515558'
        for pname,ob in parts.items():
            if pname=='Head':continue
            ma=E.sleeve_material('residential_'+actor_name+'_'+pname,shirt) if 'Arm' in pname else material('residential_'+actor_name+'_'+pname,trousers if 'Leg' in pname else shirt,.8)
            ob.data.materials.clear();ob.data.materials.append(ma)
        STATE['actor_additions'][actor_name]=[]
        return
    if data.get('r01',{}).get('cast_roles',{}).get(actor_name)=='mom':
        import repair_exterior_sets as E
        E.style_mom(rig,actor_name);return
    role='hero' if actor_name=='hero' else actor_name if actor_name in ('baker','courier','leader') else None
    if role is None:return
    before=set(bpy.data.objects)
    parts=rig['parts'];head=parts['Head'];torso=parts['Torso']
    for name,ob in parts.items():
        if name=='Head':
            for ma in ob.data.materials:
                if ma.use_nodes:
                    for n in ma.node_tree.nodes:
                        if n.bl_idname=='ShaderNodeMix':n.inputs[6].default_value=S.hexcol('#ebc766')
        else:ob.data.materials.clear();ob.data.materials.append(body_material(actor_name,role,name))
    # Remove original costume-specific accessories, keeping grey hair/glasses on leader.
    if role!='leader':
        for ob in list(rig['collection'].objects):
            if ob.type=='MESH' and ob not in parts.values():
                if role=='hero' and 'BuzzCutBase' in ob.name:
                    ob.data.materials.clear();ob.data.materials.append(material('hair','#121619',.55))
                else:bpy.data.objects.remove(ob,do_unlink=True)
    if role in ('hero','courier'):
        black=material('hair','#15191c',.52)
        if role=='courier':sphere('short_hair',(0,0,.64),(.91,.54,.37),black,head,sub=3)
        # Hairline leaves the face visible and gives a rounded short-cut silhouette.
        if role=='courier':
            box('cap_brim',(0,.6,.65),(1.8,.7,.14),black,parent=head,bevel=.12)
        else:
            # F1855/F3270: a shallow fabric sailor collar and two hanging cloth
            # ends. Fit garment surfaces to the native torso; no rope/pendant.
            blue=material('hero_sailor_navy','#132465',.84)
            red=material('hero_neckerchief_cloth','#c91425',.86)
            white=material('hero_collar_piping','#f8f8f3',.85)
            skin=material('hero_neck_opening','#ebc766',.82)
            def fabric(name,verts,faces,ma):
                direction=-1 if name.startswith('back_') else 1
                faces=[tuple(reversed(f)) if (Vector(verts[f[1]])-Vector(verts[f[0]])).cross(Vector(verts[f[2]])-Vector(verts[f[0]])).y*direction<0 else f for f in faces]
                ob=mesh(name,verts,faces,ma,parent=torso)
                solid=ob.modifiers.new('cloth_edge_thickness','SOLIDIFY');solid.thickness=.006;solid.offset=0
                ob['r01_garment_fit']='Native R6 torso surface; source-observed sailor cloth silhouette'
                return ob
            def ribbon(name,path,width,depth,ma):
                verts=[(x,depth,z+side*width/2) for x,z in path for side in (-1,1)]
                return fabric(name,verts,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(len(path)-1)],ma)
            collar=[(-.98,.95),(-.74,.78),(-.46,.63),(-.18,.54),(0,.53),(.18,.54),(.46,.63),(.74,.78),(.98,.95)]
            # The small exposed neck opening sits beneath the real head mesh.
            fabric('sailor_neck_opening',[(-.78,.523,1.02),(.78,.523,1.02),(.38,.523,.77),(0,.523,.61),(-.38,.523,.77)],[(0,1,2,3,4)],skin)
            ribbon('sailor_collar_front',collar,.18,.535,blue)
            ribbon('sailor_collar_white_piping',[(x,z-.015) for x,z in collar],.022,.543,white)
            ribbon('neckerchief_folded_band',[(-.67,.61),(-.50,.46),(-.27,.40),(0,.405),(.27,.40),(.50,.46),(.67,.61)],.085,.552,red)
            fabric('neckerchief_knot',[(-.085,.563,.48),(.075,.563,.48),(.09,.568,.355),(-.065,.568,.35),(0,.584,.415)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],red)
            fabric('neckerchief_tail_left',[(-.055,.563,.41),(-.12,.566,.20),(-.15,.558,-.05),(-.075,.554,-.13),(.005,.563,.05),(.035,.566,.39),(-.04,.578,.15)],[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)],red)
            fabric('neckerchief_tail_right',[(.025,.568,.405),(.13,.568,.20),(.19,.559,-.14),(.115,.554,-.32),(.04,.562,-.20),(-.025,.566,.39),(.075,.581,.12)],[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)],red)
            # Back sailor collar and two straps stay attached to torso motion.
            fabric('back_collar',[(-.88,-.52,1.015),(.88,-.52,1.015),(.88,-.52,.42),(-.88,-.52,.42)],[(0,1,2,3)],blue)
            fabric('back_collar_white_piping',[(-.81,-.528,.99),(-.79,-.528,.99),(-.79,-.528,.48),(.79,-.528,.48),(.79,-.528,.99),(.81,-.528,.99),(.81,-.528,.46),(-.81,-.528,.46)],[(0,1,2,7),(2,3,6,7),(3,4,5,6)],white)
            from imported_props_v7 import backpack as imported_backpack
            imported_backpack(sys.modules[__name__],loc=(0,-.88,-.95),parent=torso)
    if role=='baker':
        hat=material('beret','#612537');sphere('beret',(0,0,.73),(.78,.66,.22),hat,head,sub=3)
        cyl('beret_pin',(0,0,.99),.075,.12,hat,head)
        black=material('mustache','#382922')
        for x in [-.21,.21]:sphere('mustache',(x,.52,-.18),(.28,.11,.09),black,head,sub=2)
        brown=material('apron','#85643e')
        box('apron',(0,.54,-.05),(1.55,.06,1.8),brown,parent=torso,bevel=.02)
        for x in [-.55,.55]:box('apron_strap',(x,.56,.75),(.18,.07,.55),brown,parent=torso)
        box('apron_pocket',(0,.59,-.32),(.9,.05,.52),material('apron_dark','#705036'),parent=torso)
    if role=='leader' and STATE.get('proof')=='climax':
        # The independent climax proof must retain the same mayor costume
        # and acquired hair as the full-story adapter.
        import repair_exterior_sets as E
        E.style_leader_details(rig,actor_name)
    additions=[o for o in bpy.data.objects if o not in before]
    STATE['actor_additions'][actor_name]=additions


def paper(actor_name,rig,filename):
    torso=rig['parts']['Torso']
    low=actor_name.startswith(('breakfast_','residential_'))
    crowd=actor_name.startswith('reader_')
    r=empty('paper_'+actor_name,(0,1.8,-.35 if low else .55 if crowd else 1.4),torso)
    # Two gently folded panels, UV aligned across a single square layout.
    w,h=(3.3,2.4) if low else (3.0,2.65) if crowd else (4.0,3.7)
    verts=[(-w/2,0,-h/2),(0,-.13,-h/2),(w/2,0,-h/2),
           (-w/2,0,h/2),(0,-.13,h/2),(w/2,0,h/2)]
    ob=mesh('newspaper_'+actor_name,verts,[(0,1,4,3),(1,2,5,4)],image_material(filename),
            [(0,0),(.5,0),(1,0),(0,1),(.5,1),(1,1)],r)
    ma=image_material(filename);ma.use_backface_culling=True
    back=mesh('newspaper_back_'+actor_name,[(x,y+.018,z) for x,y,z in verts],
              [(3,4,1,0),(4,5,2,1)],ma,
              [(1,0),(.5,0),(0,0),(1,1),(.5,1),(0,1)],r)
    if STATE.get('proof')=='opening':
        import opening_fidelity_v8
        opening_fidelity_v8.adjust_paper(actor_name,r,ob,back)
    STATE['paper_objects'][actor_name]=[r,ob,back]


def cake_tier(name,r,h):
    root=empty('cake_'+name);cream=material('icing','#fff3d6',.5)
    cyl('cake_body',(0,0,h/2),r,h,cream,root)
    for z in [.05,h-.04]:
        torus('cake_icing_rim',(0,0,z),r+.015,.075,cream,root,rot=(0,0,0))
        for j in range(24):
            a=j*math.tau/24
            sphere('piped_cream',(math.cos(a)*r,math.sin(a)*r,z),(.11,.11,.09),cream,root,sub=1)
    for j in range(4):
        a=j*math.tau/4+.4;x=math.cos(a)*r*.75;y=math.sin(a)*r*.75
        for k in range(4):
            b=k*math.tau/4
            sphere('rose',(x+.09*math.cos(b),y+.09*math.sin(b),h+.07),(.13,.13,.11),material('rose','#be233f'),root,sub=2)
        sphere('leaf',(x+.22,y,h),(.22,.1,.045),material('cake_leaf','#416d35'),root)
    STATE['cake'][name]=root


def setup_props(rigs,data):
    for n in data.get('r01',{}).get('readers',[]):
        paper(n,rigs[n],data['r01'].get('newspapers',{}).get(n,'news_opening.png'))
    if STATE['proof']=='opening':
        # OP03 source hand prop is a blue/white gable-top milk carton.
        import breakfast_repair_v8
        STATE['breakfast_drinking_cup']=breakfast_repair_v8.carton()
    if STATE['proof']=='baker':
        for n,r,h in [('bottom',1.55,.95),('middle',1.15,.8),('top',.72,.65)]:cake_tier(n,r,h)
    STATE['rigs']=rigs


def hide_tree(root,hide):
    root.hide_render=hide
    for c in root.children_recursive:c.hide_render=hide


def update(scene,rigs,data):
    f=max(0,min(len(data['frames'])-1,scene.frame_current-1));t=f/data['fps'];fr=data['frames'][f]
    for n,obs in STATE['actor_additions'].items():
        for o in obs:o.hide_render=not fr['actors'][n].get('vis',True)
    for n,obs in STATE['paper_objects'].items():
        for o in obs:o.hide_render=not fr['actors'][n].get('vis',True)
    proof=STATE['proof']
    if proof=='opening' and 'breakfast_drinking_cup' in STATE:
        import opening_fidelity_v8
        opening_fidelity_v8.update_paper(f)
        cup=STATE['breakfast_drinking_cup']
        hand=rigs['breakfast_0']['parts']['Right Arm']
        import breakfast_repair_v8
        breakfast_repair_v8.update_carton(cup,hand)
    if proof=='baker':
        for ob in STATE['baker_front']:hide_tree(ob,f<30)
        cf=data.get('r01',{}).get('cake_frames',[])
        if cf:
            for tier in cf[f]['tiers']:
                root=STATE['cake'][tier['id']];root.location=tier['loc']
                root.rotation_euler=tuple(math.radians(v) for v in tier['rot_deg'])
                # Impact leaves visible compression in the reused cake geometry.
                # Correct side-tier height by its compressed radius so it remains
                # supported by the pavement instead of floating after squashing.
                damage=max(0,min(1,(t-2.60)/.12))
                if tier['id']=='top':
                    root.scale=(1+.08*damage,1+.04*damage,1-.28*damage)
                else:
                    root.scale=(1+.05*damage,1-.12*damage,1-.10*damage)
                    root.location.z-={'bottom':1.55,'middle':1.15}[tier['id']]*.12*damage
                hide_tree(root,not tier.get('visible',True))
    if proof=='climax':
        STATE['wheel'].rotation_euler[1]=math.radians(20*math.sin(t*5)+max(0,t-2.6)*160)
        gate_u=max(0,min(1,(t-3.5)/.55))
        flow_u=max(0,min(1,(t-3.62)/2.10))
        flood_u=max(0,min(1,(t-5.6)/1.1))
        fire=max(0,1-flood_u*1.3)
        stage_tail=.18*max(0,1-(t-6.4)/1.45) if t>=6.4 else 0
        update_climax_state(scene,t,gate_u,flow_u,flood_u,fire,fire,stage_tail)
        import festival_fidelity_v8
        festival_fidelity_v8.update(sys.modules[__name__],scene,t,data)
        import climax_fidelity_v8
        climax_fidelity_v8.update(sys.modules[__name__],scene,t,data)
