"""R01 art direction/prop adapter for the unchanged author renderer.

Reuses original R6 rigs, faces, model importer, materials and lighting helpers.
Task-specific construction is approved for matching the supplied reference.
No source video pixels/audio are used as renderable scene content.
"""
from pathlib import Path
import math, random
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


def paving(name='paving',wet=False):
    if name in M:return M[name]
    ma=material(name,'#c8cbd1',.22 if wet else .78)
    nt=ma.node_tree;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord')
    br=nt.nodes.new('ShaderNodeTexBrick');br.inputs['Scale'].default_value=.48
    br.inputs['Brick Width'].default_value=1;br.inputs['Row Height'].default_value=1
    br.inputs['Mortar Size'].default_value=.025
    br.inputs['Color1'].default_value=S.hexcol('#aeb6bf' if not wet else '#6a8d9f')
    br.inputs['Color2'].default_value=S.hexcol('#d6d7d5' if not wet else '#a0bac8')
    br.inputs['Mortar'].default_value=S.hexcol('#757d86')
    nt.links.new(tc.outputs['Object'],br.inputs['Vector']);nt.links.new(br.outputs['Color'],b.inputs['Base Color'])
    bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.4;bu.inputs['Distance'].default_value=.06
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
        L(nz.outputs['Fac'],ramp.inputs[0]);ramp.color_ramp.elements[0].color=S.hexcol('#293237');ramp.color_ramp.elements[1].color=S.hexcol('#8b9290');em.inputs['Strength'].default_value=.8
    L(ramp.outputs['Color'],em.inputs['Color'])
    mix=N.new('ShaderNodeMixShader');L(gain.outputs[0],mix.inputs[0]);L(tr.outputs[0],mix.inputs[1]);L(em.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs['Surface'])
    try:ma.surface_render_method='BLENDED'
    except Exception:pass
    ma['no_haze']=True
    return ma


def particle(kind,loc,scale):
    o=mesh(kind,[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],
           particle_material(kind),[(0,0),(1,0),(1,1),(0,1)])
    o.location=loc;o.scale=scale;return o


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
    box('town_paving',(12,8,-.16),(75,55,.3),paving())
    box('street_road',(12,-11,-.23),(85,11,.28),S.asphalt_mat('r01_asphalt'))
    for x in range(-28,53,8):box('road_mark',(x,-11,-.07),(3.5,.15,.025),material('paint','#ede8bb'))
    for x,col in [(-18,'#a55e48'),(-6,'#a97c5b'),(6,'#a05a48'),(18,'#956c5b'),(30,'#af5c4f'),(42,'#7f6555')]:
        shopfront(x,13,col)
        place('14874085291',(x+3.5,9,0),scale=.75,yaw=180)
        place('15077974482',(x-4.6,7,0),scale=.45)
    for i,x in enumerate([-15,7,26,43]):tree(x,6,scale=1.25,seed=i)
    for x in [-6,17,34]:place('1353190583',(x,11,0),scale=.7)
    # Hydrant and paper bundles give the side reading shot foreground context.
    red=material('hydrant_red','#c92129',.34)
    cyl('hydrant',(-3,-.5,1),.43,1.9,red)
    sphere('hydrant_cap',(-3,-.5,2),(.5,.5,.35),red)
    cyl('hydrant_port',(-3,-.5,1.1),.22,1.4,red,rot=(0,90,0))
    for i in range(4):box('paper_bundle',(-4.9,3.8,.12+i*.12),(2,1.7,.11),material('paper_edge','#e2ddd0'))
    # Breakfast insert: CC0 table/chair/cup from EP01, with a new warm room.
    wood=noise('floorwood','#946641','#c89d6e',5,.75,.08)
    box('room_floor',(100,0,-.2),(21,22,.35),wood)
    box('room_back',(100,-7,6),(21,.3,12),material('wall_peach','#e5ceb0'))
    box('room_side',(109,0,6),(.3,16,12),material('wall_cream','#eee4cc'))
    box('window',(100,-7+.2,7),(10,.12,6),material('window_day','#b2d8cd',.4,.2))
    for xx in [95,100,105]:box('window_trim',(xx,-6.7,7),(.2,.25,6.3),material('white','#f7f0dd'))
    for zz in [4,7,10]:box('window_cross',(100,-6.7,zz),(10.2,.25,.2),material('white','#f7f0dd'))
    glb_asset('table_creativetrio.glb',(100,2,0),2.7)
    for x in [97.5,102.3]:glb_asset('chair_creativetrio.glb',(x,-.5,0),3.8,180)
    for x in [98.7,102]:glb_asset('cup_milkandbanana.glb',(x,2,2.72),.6)
    cyl('breakfast_plate',(100.3,2.7,2.8),.9,.08,material('ceramic','#f8eee0'))
    for j in range(3):sphere('bread',(99.9+j*.35,2.7,3),(.24,.4,.17),material('bread','#c18b49'))
    place('15077805709',(106,-5,0),scale=.7)
    for i in range(3):tree(93+i*6,-12,scale=.7,seed=18+i)
    # Actual house model is the architectural base for the residential insert.
    box('residential_paving',(201,0,-.17),(38,35,.3),paving())
    place('8881398029',(201,13,0),scale=.9,yaw=180)
    # Dress the existing house facade to the reference's white residential frontage.
    white=brick('white_siding','#f0ede3','#e2dfd5','#aaa99f',2)
    box('white_house_front',(201,3.85,5.5),(24,.18,11),white)
    for x in [194,208]:
        box('house_window',(x,3.7,6),(3,.12,4),material('residential_glass','#8aafba',.3))
        for xx in [x-1.6,x+1.6]:box('shutters',(xx,3.6,6),(.6,.2,4.4),material('shutters','#456b63'))
        for z in [4,6,8]:box('house_window_cross',(x,3.55,z),(3,.18,.13),material('white','#f7f0dd'))
    box('house_entry',(201,3.65,3),(3,.2,6),material('house_door','#705d49'))
    for x in [188,215]:tree(x,9,scale=1.4,seed=int(x))
    for x in [188,211]:place('115166383514065',(x,6,0),scale=.65)
    place('9053621191',(193,5,0),scale=.7)


def baker_set():
    stone=noise('stepstone','#8a8d90','#c0c1ba',9,.85,.15)
    box('baker_square',(0,1,-.2),(60,65,.35),paving())
    # Eight real treads; actor ground keys follow these elevations.
    for i in range(8):
        h=(8-i)*.4;y=-5+i
        box('tread_%d'%i,(0,y,h/2),(13,1.03,h),stone,bevel=.025)
    box('landing',(0,-6,1.6),(14,2.2,3.2),stone)
    cream=brick('bakery_stucco','#ddd0b4','#cfc2a9','#b7ab95',.7);trim=material('bakery_trim','#eedfbe')
    walls=[]
    walls.append(box('bakery_facade',(0,-7,10),(23,1,20),cream))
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
    for x in [-15,15]:shopfront(x,22,'#a06a53')
    STATE['baker_front']=walls


def pennants(x0,x1,y,z):
    dark=material('rope','#43392f')
    curve('pennant_string',[(x0,y,z),(0,y,z-.7),(x1,y,z)],.025,dark)
    for i,x in enumerate(range(int(x0)+1,int(x1),2)):
        zz=z-.7*(1-abs(x)/max(abs(x0),abs(x1)))
        mesh('pennant',[(x-.6,y,zz),(x+.6,y,zz),(x,y,zz-1.3)],[(0,1,2)],
             material('flag_%d'%(i%4),['#ce4144','#f0bc43','#416ea1','#56a760'][i%4]))


def climax_set():
    rock=noise('rock','#555c5b','#999d8c',4,.95,.65)
    stone=brick('dam_stone','#778078','#a7ac9c','#414a48',.32)
    grass=noise('bank','#426c31','#8a9a48',1.5,.9,.2)
    box('valley',(0,-27,-1.1),(130,145,2),grass)
    box('dam',(0,3,9),(45,7,18),stone)
    box('dam_walkway',(0,4,17.8),(46,8,.4),noise('damtop','#727d67','#b3b48c',5,.85,.2))
    water=water_material();box('reservoir',(0,25,16.5),(92,40,.3),water,bevel=0)
    for i in range(11):
        x=-53+i*10;r=random.Random(i)
        sphere('mountain',(x,39+r.uniform(0,8),21+r.uniform(0,6)),(14,14,20+r.uniform(0,9)),rock,sub=2)
    for x in [-36,-25,25,36]:sphere('rockwall',(x,3,12),(9,12,20),rock,sub=2)
    rail(-22,22,.3,18);rail(-22,22,8,18)
    for x in [-15,14]:place('15077974482',(x,4,18),scale=.5)
    # A real opening behind the lifting sluice, with a dark cavity.
    box('outlet_dark',(0,-.61,8),(8.8,.12,6.8),material('outlet','#131c21'),bevel=0)
    rust=noise('rust','#8d3526','#d1844a',8,.78,.32)
    gate=box('sluice_gate',(0,-.8,8.2),(8.5,.35,6.3),rust)
    STATE['gate']=gate
    for x in [-4.7,4.7]:box('gate_guides',(x,-.85,10),(.4,.7,11),material('steel','#4e5656',.4))
    wheel=empty('valve_wheel',(0,4.7,21.2));STATE['wheel']=wheel
    torus('rusty_wheel',(0,0,0),3.2,.28,rust,wheel)
    cyl('hub',(0,0,0),.55,.75,rust,wheel,rot=(90,0,0))
    for a in [0,60,120]:
        ob=box('wheel_spoke',(0,0,0),(.24,.24,6.2),rust,parent=wheel)
        ob.rotation_euler[1]=math.radians(a)
    cyl('valve_axle',(0,5.2,21.2),.25,3,material('steel','#4e5656'),rot=(90,0,0))
    cyl('valve_backplate',(0,6,21.2),3.1,.55,rust,rot=(90,0,0))
    box('valve_base',(0,6.2,19),(1.8,1.6,2),rust)
    # Festival below: central stage, stalls, trees, reused benches and lamps.
    box('festival_cobble',(0,-39,-.12),(61,49,.24),paving('wet_cobble',True))
    timber=noise('stagewood','#6d3b28','#a96037',6,.7,.1)
    box('stage',(0,-27,1),(23,12,2),timber)
    box('stage_back',(0,-22,6),(23,.3,10),timber)
    for x in [-10,10]:box('stage_post',(x,-27,6),(.7,10,10),material('stage_red','#7a2631'))
    box('stage_roof',(0,-27,11.3),(24,13,.7),material('stage_red','#7a2631'))
    for x in [-8,8]:box('curtain',(x,-27,6),(4,.35,8),material('curtain','#f0d9ab'),bevel=.15)
    # Name matched by graphics manifest; fallback is explicit native font text.
    sign_candidates=list((STATE['project_root']/'r01_newspaper/graphics').glob('sign_festival_today.png'))
    if sign_candidates:sign(sign_candidates[0].name,(0,-27.6,9.6),10,4)
    else:
        from sets_school import text
        text('LỄ HỘI\nTHỊ TRẤN',(0,-27.5,9.5),1.2,'#f5d771',rot=(math.pi/2,0,0),extrude=.02)
    for y in [-35,-47]:pennants(-25,25,y,9)
    for i,(x,y) in enumerate([(-20,-30),(20,-30),(-21,-43),(21,-43)]):
        box('stall_body',(x,y,2.2),(7,6,4.4),timber)
        box('stall_counter',(x,y-3,3),(7.8,1.8,.4),material('stall_top','#e6c989'))
        roof=box('stall_roof',(x,y,6),(9,8,.5),material('stallroof%d'%i,['#be394b','#4584a0','#658d35','#c09936'][i]),rot=(8,0,0))
        for xx in [-3,3]:box('stall_post',(x+xx,y-2.5,4.4),(.25,.25,3.2),timber)
    for i,(x,y) in enumerate([(-29,-18),(29,-18),(-31,-40),(31,-45),(-20,-61),(20,-61)]):
        tree(x,y,scale=1.6,seed=i+70)
        place('15077974482',(x*.82,y,0),scale=.48)
    for x in [-12,12]:place('14874085291',(x,-52,0),scale=.8,yaw=180)
    for x in [-10,10]:
        box('speaker',(x,-33,2.8),(1.6,1.6,3),material('speaker','#141b22'))
        for z in [2,3.2]:cyl('speaker_cone',(x,-33.85,z),.5,.08,material('speaker_cone','#353d46'),rot=(90,0,0))
    STATE['flow_root']=empty('water_flow',(0,-1,0))
    foamma=material('foam','#e6f8f7',.28,.15)
    # Deliberately authored flow geometry: no unvalidated fluid cache dependency.
    pts=[];faces=[]
    for j in range(25):
        u=j/24;y=-36*u;z=5.4*(1-u)**1.1+.32
        half=3+5*u
        for k in range(9):
            v=k/8;pts.append(((2*v-1)*half,y,z+.22*math.sin(u*31+v*8)))
    for j in range(24):
        for k in range(8):a=j*9+k;faces.append((a,a+1,a+10,a+9))
    flow=mesh('spillway_flow',pts,faces,water,parent=STATE['flow_root']);STATE['flow']=flow
    foam=[];rng=random.Random(27)
    for i in range(85):
        u=rng.random();v=rng.uniform(-.92,.92)
        o=sphere('whitewater',(v*(3+5*u),-36*u,5.4*(1-u)**1.1+.55),
                 (rng.uniform(.12,.5),rng.uniform(.2,.85),rng.uniform(.08,.2)),
                 foamma,STATE['flow_root'],sub=1)
        foam.append((o,u,v))
    STATE['foam']=foam
    STATE['flood']=box('plaza_water',(0,-39,.24),(59,46,.13),water,bevel=0)
    fires=[];smokes=[];steam=[];rng=random.Random(51)
    for j,(x,y) in enumerate([(-20,-30),(20,-30),(-21,-43),(21,-43),(0,-26)]):
        for i in range(7):
            xx=x+rng.uniform(-2.8,2.8);yy=y+rng.uniform(-2.5,2.5)
            o=particle('fire',(xx,yy,4+rng.random()*2),(1.9,3.8,1))
            fires.append((o,tuple(o.location),tuple(o.scale),i+j*7))
            o=particle('smoke',(xx,yy,9+rng.random()*5),(3.8,4.3,1))
            smokes.append((o,tuple(o.location),tuple(o.scale),i+j*7))
        for i in range(4):
            o=sphere('steam',(x+rng.uniform(-2,2),y+rng.uniform(-2,2),3+i),(1.4,1.4,1.2),material('steam','#e4e9dd',.95))
            steam.append((o,tuple(o.location),i+j*4))
    STATE.update(fires=fires,smokes=smokes,steam=steam)


def build(name,scene,look,data):
    STATE.clear();M.clear()
    rt=data['_r01_runtime'];STATE['author_root']=Path(rt['author_root'])
    task_root=Path(rt['project_root'])
    STATE['project_root']=task_root.parent if task_root.name=='r01_newspaper' else task_root
    STATE.update(actor_additions={},paper_objects={},cake={},proof=data.get('r01',{}).get('proof',rt.get('proof')))
    look['haze']=None;look['dof']=None
    look['bloom']=.08;look['sat']=1.02;look['contrast']=.01
    look['ambient']=dict(color='#c4d6e8',strength=.72)
    S.sky(scene,'day',look)
    S.sun(2.15,52,-35,'#fff2dc',3.5)
    if name=='r01_opening':opening_set()
    elif name=='r01_baker':baker_set()
    elif name=='r01_climax':climax_set()
    else:raise ValueError('Unimplemented R01 set '+name)
    if name=='r01_opening':
        fill_light((10,-12,28),(0,5,2),4500,30)
        fill_light((100,3,15),(100,0,2),1800,12)
        fill_light((201,-7,20),(201,5,3),2600,18)
    elif name=='r01_baker':fill_light((7,12,21),(0,-1,3),3600,20)
    else:
        fill_light((12,-8,40),(0,3,20),4500,25)
        fill_light((0,-45,24),(0,-30,3),3500,30)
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
        stripe=mathnode('GREATER_THAN',mathnode('PINGPONG',mathnode('MULTIPLY',sp.outputs['Z'],30),1),.5)
        color=mix(stripe,'#f8f3dd','#142c62')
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
        if 'Arm' in part:color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.25),'#eee8cf',skin)
    else:
        color='#e3b02a' if role=='courier' else '#a22e33'
        if 'Leg' in part:color='#474a4f'
        if 'Arm' in part:color=mix(mathnode('LESS_THAN',sp.outputs['Z'],.25),color,skin)
    if hasattr(color,'node'):nt.links.new(color,b.inputs['Base Color'])
    else:b.inputs['Base Color'].default_value=S.hexcol(color)
    return ma


def style_actor(rig,actor_name,data):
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
            blue=material('collar','#162a62');red=material('neckerchief','#bd242b')
            mesh('sailor_collar',[(-1,.52,.95),(1,.52,.95),(.45,.54,.25),(-.45,.54,.25)],[(0,1,2,3)],blue,parent=torso)
            mesh('neckerchief',[(0,.58,.7),(-.24,.58,-.55),(0,.59,-.85),(.24,.58,-.55)],[(0,1,2,3)],red,parent=torso)
            # Back sailor collar and two straps stay attached to torso motion.
            box('back_collar',(0,-.54,.65),(1.75,.08,.6),blue,parent=torso)
            yellow=material('backpack','#f1df1d',.43)
            box('backpack',(0,-.88,-.1),(1.55,.6,1.7),yellow,parent=torso,bevel=.28)
            box('backpack_pocket',(0,-1.22,-.4),(1.25,.17,.7),yellow,parent=torso,bevel=.16)
            for x in [-.68,.68]:box('strap',(x,.54,.2),(.17,.13,1.6),yellow,parent=torso,bevel=.04)
    if role=='baker':
        hat=material('beret','#612537');sphere('beret',(0,0,.77),(1.12,.72,.28),hat,head,sub=3)
        cyl('beret_pin',(0,0,1.05),.1,.15,hat,head)
        black=material('mustache','#382922')
        for x in [-.21,.21]:sphere('mustache',(x,.52,-.18),(.28,.11,.09),black,head,sub=2)
        brown=material('apron','#85643e')
        box('apron',(0,.54,-.05),(1.55,.06,1.8),brown,parent=torso,bevel=.02)
        for x in [-.55,.55]:box('apron_strap',(x,.56,.75),(.18,.07,.55),brown,parent=torso)
        box('apron_pocket',(0,.59,-.32),(.9,.05,.52),material('apron_dark','#705036'),parent=torso)
    additions=[o for o in bpy.data.objects if o not in before]
    STATE['actor_additions'][actor_name]=additions


def paper(actor_name,rig,filename):
    torso=rig['parts']['Torso']
    low=actor_name.startswith(('breakfast_','residential_'))
    crowd=actor_name.startswith('reader_')
    r=empty('paper_'+actor_name,(0,1.8,-.35 if low else .85 if crowd else 1.65),torso)
    # Two gently folded panels, UV aligned across a single square layout.
    w,h=(3.3,2.4) if low else (3.6,3.4) if crowd else (4.4,4.2)
    verts=[(-w/2,0,-h/2),(0,-.13,-h/2),(w/2,0,-h/2),
           (-w/2,0,h/2),(0,-.13,h/2),(w/2,0,h/2)]
    ob=mesh('newspaper_'+actor_name,verts,[(0,1,4,3),(1,2,5,4)],image_material(filename),
            [(0,0),(.5,0),(1,0),(0,1),(.5,1),(1,1)],r)
    ma=image_material(filename);ma.use_backface_culling=True
    back=mesh('newspaper_back_'+actor_name,[(x,y+.018,z) for x,y,z in verts],
              [(3,4,1,0),(4,5,2,1)],ma,
              [(1,0),(.5,0),(0,0),(1,1),(.5,1),(0,1)],r)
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
    if proof=='baker':
        for ob in STATE['baker_front']:ob.hide_render=f<30
        cf=data.get('r01',{}).get('cake_frames',[])
        if cf:
            for tier in cf[f]['tiers']:
                root=STATE['cake'][tier['id']];root.location=tier['loc']
                root.rotation_euler=tuple(math.radians(v) for v in tier['rot_deg'])
                hide_tree(root,not tier.get('visible',True))
    if proof=='climax':
        # Turn the wheel in its own vertical plane; show gate and water causally afterwards.
        STATE['wheel'].rotation_euler[1]=math.radians(20*math.sin(t*5)+max(0,t-2.6)*160)
        gate_u=max(0,min(1,(t-3.5)/.55));STATE['gate'].location.z=8.2+gate_u*5.7
        hide_tree(STATE['flow_root'],t<3.62)
        u=max(0,min(1,(t-4.05)/.88));STATE['flow_root'].scale=(1,max(.02,u),1)
        for o,phase,v in STATE['foam']:
            uflow=(phase+t*.85)%1
            o.location=(v*(3+5*uflow),-36*uflow,5.4*(1-uflow)**1.1+.55)
        flood_u=max(0,min(1,(t-5.12)/1.12))
        STATE['flood'].hide_render=flood_u<=0
        STATE['flood'].scale.y=max(.01,flood_u)
        STATE['flood'].location.y=-16-23*flood_u
        for o,loc,sc,i in STATE['fires']:
            k=max(0,1-flood_u*1.25);o.hide_render=k<.015
            o.scale=(sc[0]*(.8+.18*math.sin(t*13+i))*k,sc[1]*(.85+.3*math.sin(t*16+i*.7))*k,1)
            o.rotation_euler=(scene.camera.location-o.location).to_track_quat('Z','Y').to_euler()
        for o,loc,sc,i in STATE['smokes']:
            k=max(0,1-flood_u*1.25);o.hide_render=k<.04
            o.location=(loc[0]+math.sin(t+i)*.4,loc[1],loc[2]+(t*.6+i*.2)%2)
            o.scale=tuple(v*k*(1+.13*math.sin(t*2+i)) for v in sc)
            o.rotation_euler=(scene.camera.location-o.location).to_track_quat('Z','Y').to_euler()
        for o,loc,i in STATE['steam']:
            k=max(0,min(1,(t-5.7)*2))*max(0,1-(t-6.5)*.75)
            o.hide_render=k<.03;o.scale=(k,k,k)
            o.location=(loc[0]+.25*math.sin(t*3+i),loc[1],loc[2]+max(0,t-6)*1.2)
