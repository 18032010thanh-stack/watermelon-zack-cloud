"""Independent flat 2.5-D fire hallway, with imported CC0 furniture.

World convention: X right, Z up, camera on negative Y. Every furniture
mesh comes from the recorded original Kenney GLB files. Only architecture
and transient fire/embers are generated here. No V3 or Town dependency.
"""
from pathlib import Path
import math
import bpy
from mathutils import Matrix, Vector

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'models'
LANES = {'madness': 55.8, 'obsession': 49.3, 'discipline': 68.3, 'motivation': 17.6}


def _linear(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def emission(name, rgb):
    key = 'env_' + name
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    rgba = tuple(_linear(float(v)) for v in rgb[:3]) + (1.,)
    mat.diffuse_color = rgba
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    sh = nodes.new('ShaderNodeEmission')
    sh.inputs['Color'].default_value = rgba
    sh.inputs['Strength'].default_value = 1.
    mat.node_tree.links.new(sh.outputs[0], out.inputs['Surface'])
    return mat


def _hex(s):
    return tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))


def polygon(name, points, mat, y=.8):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, y, z) for x, z in points], [], [tuple(range(len(points)))])
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def rectangle(name, x, z, width, height, mat, y=.8):
    return polygon(name, [(x-width/2,z-height/2),(x+width/2,z-height/2),
                          (x+width/2,z+height/2),(x-width/2,z+height/2)], mat, y)


def _empty(name):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    return ob


def _descendants(root):
    return [root] + list(root.children_recursive)


def _visible(root, value):
    for ob in _descendants(root):
        ob.hide_render = not value


def import_asset(model, name, x=0, z=0, y=.25, height=None, width=None,
                 tint='76645A', rotation=0, origin='bottom'):
    """Import, uniformly scale and recolor genuine GLB geometry.

    All nested transforms are evaluated into mesh coordinates once. Geometry
    proportions are retained. Returns one empty with all meshes as children.
    """
    path = ASSETS / (model + '.glb')
    if not path.exists():
        raise FileNotFoundError(f'Required existing asset missing: {path}')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == 'MESH']
    if not meshes:
        raise ValueError(f'GLB has no meshes: {path}')
    coords = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    lo = Vector(tuple(min(v[i] for v in coords) for i in range(3)))
    hi = Vector(tuple(max(v[i] for v in coords) for i in range(3)))
    dims = hi - lo
    scale = (height / dims.z) if height is not None else ((width / dims.x) if width else 1.)
    base = Vector(((lo.x+hi.x)/2, (lo.y+hi.y)/2, lo.z if origin=='bottom' else (lo.z+hi.z)/2))
    root = _empty(name)
    root['source_asset'] = str(path.name)
    root['source_bbox'] = list(dims)
    root['source_scale_uniform'] = scale
    rgb = _hex(tint)
    mats = [emission(name+'_face',rgb), emission(name+'_top',tuple(min(1,v*1.15) for v in rgb)),
            emission(name+'_side',tuple(v*.78 for v in rgb))]
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.data = ob.data.copy()
        ob.data.transform(Matrix.Scale(scale,4) @ Matrix.Translation(-base) @ world)
        ob.matrix_world = Matrix.Identity(4)
        ob.parent = root
        ob.data.materials.clear()
        for m in mats:
            ob.data.materials.append(m)
        ob.data.update()
        for face in ob.data.polygons:
            face.material_index = 1 if face.normal.z > .5 else (2 if abs(face.normal.x)>.5 else 0)
    for ob in added:
        if ob not in meshes:
            bpy.data.objects.remove(ob, do_unlink=True)
    root.location = (x,y,z)
    root.rotation_euler[2] = rotation
    return root


def _duplicate(root, name, x, z=0):
    other = _empty(name)
    other.location = (x,root.location.y,z)
    other.rotation_euler = root.rotation_euler
    for ch in root.children:
        ob = ch.copy()
        ob.data = ch.data
        bpy.context.collection.objects.link(ob)
        ob.parent = other
    return other


def _architecture_slab(name, width=1.8, height=.44, color='68625E'):
    root = _empty(name)
    outline = [(-width/2,-height/2),(width/2-.12,-height/2),
               (width/2,height/2-.06),(width/2-.05,height/2),
               (-width/2+.13,height/2),(-width/2,height/2-.1)]
    ob = polygon(name+'_fragment',outline,emission('slab_'+color,_hex(color)),y=-.15)
    ob.parent = root
    line = polygon(name+'_edge', [(-width/2+.12,height/2-.025),(width/2-.06,height/2-.025),
                                (width/2-.05,height/2),(-width/2+.13,height/2)],
                   emission('slab_edge',_hex('8D8279')),y=-.17)
    line.parent = root
    return root


def _pile(name):
    root = _empty(name)
    pieces = [(-.52,.18,1.1,.37,-.10),(.38,.2,1.0,.42,.18),
              (-.26,.58,1.25,.4,.16),(.48,.68,.68,.5,-.24),
              (-.2,1.02,1.3,.42,-.1),(.2,1.4,.8,.42,.32),
              (-.33,1.75,1.0,.4,.1),(.3,2.05,.9,.4,-.25),
              (-.08,2.43,1.25,.4,.08)]
    for i,(x,z,w,h,a) in enumerate(pieces):
        piece = _architecture_slab(name+str(i),w,h,'625B56' if i%2 else '746B61')
        piece.parent = root
        piece.location = (x,0,z)
        piece.rotation_euler[1] = -a
    return root


def _fire(name,x,z,size,phase):
    root = _empty(name)
    root.location = (x,-.035,z)
    colors = ['B52A0C','F56208','FFAE13','FFE576']
    profiles = [(-.52,0),(-.46,.25),(-.3,.55),(-.2,.24),(-.1,.88),
                (.08,.61),(.16,1.13),(.32,.76),(.41,.35),(.52,.12),(.5,0)]
    children=[]
    for i,color in enumerate(colors):
        fac=1-i*.20
        pts=[(a*size*fac,b*size*fac) for a,b in profiles]
        ob=polygon(name+str(i),pts,emission('fire_'+color,_hex(color)),y=-.02*i)
        ob.parent=root
        children.append(ob)
    return {'root':root,'children':children,'phase':phase,'base':(x,z),'size':size}


def build_environment(lane_id, config=None):
    """Build reusable scene once; root renderer owns camera and image settings."""
    lane = str(lane_id).lower()
    if lane in ['0','1','2','3']:
        lane=['madness','obsession','discipline','motivation'][int(lane)]
    config = config or {}
    exit_x = LANES[lane]
    env={'lane':lane,'props':{},'fires':[],'embers':[],'exit_x':exit_x}
    wall=emission('wall',_hex('432F24')); low=emission('lowwall',_hex('35281E'))
    dark=emission('windowframe',_hex('231712')); glass=emission('windowglass',_hex('453641'))
    trim=emission('trim',_hex('69513A'))
    # Long wall and floor are architecture. Outside is separate from hallway.
    rectangle('outside',40,1.3,110,8,emission('outside',_hex('17131B')),y=3)
    rectangle('hallwall',(exit_x-12)/2,1.65,exit_x+12,3.3,wall,y=2)
    rectangle('wainscot',(exit_x-12)/2,.42,exit_x+12,.84,low,y=1.9)
    rectangle('wall_molding',(exit_x-12)/2,.84,exit_x+12,.022,trim,y=1.85)
    for i in range(16):
        z=-.025-i*.067
        k=max(0,1-i/15)
        rgb=tuple(v*k+.017*(1-k) for v in _hex('503C31'))
        rectangle('floor_band_'+str(i),40,z,110,.07,emission('floor_band_'+str(i),rgb),y=-.8)
    rectangle('floor_top',40,.0,110,.025,emission('floorlight',_hex('9C8D77')),y=-.9)
    for i in range(-2,math.ceil(exit_x/4.65)):
        x=1.8+i*4.65
        if x>exit_x-1.1:continue
        rectangle('window_frame_'+str(i),x,1.55,1.6,1.27,dark,y=1.8)
        rectangle('window_pane_'+str(i),x,1.55,1.43,1.12,glass,y=1.77)
        rectangle('window_mullion_v_'+str(i),x,1.55,.035,1.12,trim,y=1.74)
        rectangle('window_mullion_h_'+str(i),x,1.55,1.43,.025,trim,y=1.74)
    # Genuine imported furnishings, normalised uniformly and instanced.
    table=import_asset('table','table_master',x=.7,height=.59,tint='765235')
    chair=import_asset('chair','chair_master',x=1.65,height=.68,tint='807C72',rotation=math.pi/2)
    cabinet=import_asset('cabinetBedDrawer','cabinet_master',x=2.84,height=.58,tint='858184')
    _duplicate(cabinet,'cabinet_upper_0',2.84,.58)
    shelves=import_asset('bookcaseOpen','shelf_master',x=7.6,height=1.37,tint='5F4C3C')
    for n in range(-2,math.ceil(exit_x/6.4)):
        if n==0:continue
        x=.7+n*6.4
        if x>exit_x-2.5:continue
        _duplicate(table,'table_'+str(n),x)
        _duplicate(chair,'chair_'+str(n),x+.95)
        _duplicate(cabinet,'cabinet_'+str(n),x+2.14)
        _duplicate(cabinet,'cabinet_upper_'+str(n),x+2.14,.58)
        if n%2==0:_duplicate(shelves,'shelf_'+str(n),x+4.1)
    # Door opening and its jambs remain architectural, label is screen text.
    rectangle('exit_opening',exit_x,1.25,1.5,2.5,emission('dooroutside',_hex('18131D')),y=.9)
    rectangle('exit_jamb',exit_x-.82,1.45,.13,2.9,emission('jamb',_hex('21150F')),y=.5)
    rectangle('exit_lintel',exit_x,2.79,1.8,.15,emission('jamb',_hex('21150F')),y=.5)
    # Exterior skyline is built architecture, muted so figures remain readable.
    for i,(w,h) in enumerate([(1.8,2.6),(2.3,3.0),(1.4,2.3),(2.2,3.2)]):
        bx=exit_x+2.8+i*2.4
        rectangle('outside_building_'+str(i),bx,h/2,w,h,emission('outsidebuilding',_hex('211F2B')),y=2.2)
        for r in range(3):
            rectangle('outside_window_'+str(i)+'_'+str(r),bx,.65+r*.68,w*.6,.22,
                      emission('outsidewindow',_hex('353043')),y=2.1)
    # Dynamic architectural fragments; names mapped in updater for timeline.
    if lane=='madness':
        env['props']['slab']=_architecture_slab('madness_slab',1.8,.4)
    elif lane=='obsession':
        env['props']['pile_first']=_pile('first_pile')
        env['props']['pile_second']=_pile('second_pile')
    elif lane=='discipline':
        env['props']['slab']=_architecture_slab('discipline_slab',1.8,.4)
        env['props']['fulcrum']=_architecture_slab('fulcrum',.33,.3)
        for child in env['props']['fulcrum'].children:
            child.location.z=-.15
        # Lever is a real imported plank. A missing file is never replaced by
        # a primitive prop. Early environment proof can omit this object.
        if (ASSETS/'lever_plank.glb').exists():
            env['props']['lever']=import_asset('lever_plank','lever',width=2.1,tint='A38865',origin='center')
    else:
        env['props']['slab']=_architecture_slab('purpose_slab',1.8,.4)
        env['props']['beam']=_architecture_slab('ceiling_beam',3.7,.35,'534D45')
    for obj in env['props'].values():_visible(obj,False)
    # Animated stylized flames; absolute-time evaluation, no physics reset.
    positions=[(.9,.6,.51),(5.2,.0,.68),(9.0,.0,.45),(13.0,.0,.65),(17.4,.0,.52),
               (22.1,.0,.57),(26.0,.0,.63),(30.2,.0,.50),(34.8,.0,.65),
               (39.8,.0,.48),(44.4,.0,.67),(48.0,.0,.54),(52.6,.0,.6),
               (57.0,.0,.64),(62.0,.0,.56),(66.2,.0,.61)]
    for i,(x,z,s) in enumerate(positions):
        if x<exit_x-1.0:env['fires'].append(_fire('flame_'+str(i),x,z,s,i*1.93))
    embermat=emission('ember',_hex('E9B88A'))
    for i in range(60):
        ob=rectangle('ember_'+str(i),0,0,.018,.018,embermat,y=-.08)
        env['embers'].append(ob)
    return env


PROP_ALIASES={'first_pile':'pile_first','second_pile':'pile_second','rubble_first':'pile_first',
              'rubble_second':'pile_second','slab_madness':'slab','slab_discipline':'slab',
              'slab_motivation':'slab','bar':'lever','overhead_beam':'beam'}


def update_environment(env, pose, t):
    """Update every dynamic transform from absolute time; safe for shards."""
    for ob in env['props'].values():_visible(ob,False)
    for key,state in pose.get('props',{}).items():
        key=PROP_ALIASES.get(key,key)
        ob=env['props'].get(key)
        if ob is None:continue
        visible=state.get('visible',True)
        _visible(ob,visible)
        ob.location=(float(state.get('x',0)),float(state.get('y',-.18)),float(state.get('z',0)))
        ob.rotation_euler[1]=-float(state.get('angle',0))
        scale=state.get('scale',1.)
        ob.scale=(scale,scale,scale) if isinstance(scale,(int,float)) else tuple(scale)
        if key=='lever':
            length=state.get('length',2.1)
            pivot=state.get('pivot_fraction',.5)
            for child in ob.children:
                child.location.x=(.5-pivot)*length
        if key.startswith('pile_'):
            amount=float(state.get('destruction',0))
            for i,child in enumerate(ob.children):
                if '_rest_x' not in child:
                    child['_rest_x']=child.location.x
                    child['_rest_z']=child.location.z
                    child['_rest_angle']=child.rotation_euler[1]
                child.location.x=child['_rest_x']+(1 if i%2 else -1)*amount*(.7+i*.08)
                child.location.z=max(.1,child['_rest_z']*(1-amount))
                child.rotation_euler[1]=child['_rest_angle']+amount*(i%3-1)*.7
    for fire in env['fires']:
        phase=fire['phase']
        root=fire['root']
        root.scale=(.94+.08*math.sin(t*13+phase),1.,.90+.15*math.sin(t*11+phase))
        for i,ch in enumerate(fire['children']):
            ch.rotation_euler[1]=.07*math.sin(t*8+phase+i*.8)
    for i,ob in enumerate(env['embers']):
        fire=env['fires'][i%len(env['fires'])]
        age=(t*.67+(i*.61803398875)%1)%1
        x,z=fire['base']; wobble=math.sin(t*2.2+i*1.73)*.14
        ob.location=(x+wobble+(i%5-2)*.08,0,z+.3+age*1.5)
        ob.scale=(1.,1.,1.) if age<.8 else (.5,.5,.5)
    return env
