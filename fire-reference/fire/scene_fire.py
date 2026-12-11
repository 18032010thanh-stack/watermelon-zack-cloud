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
LANES = {'madness': 55.8, 'obsession': 49.3, 'discipline': 79.840540541, 'motivation': 24.0}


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


def vertical_grade(name, stops, z_min=0., z_max=2.75):
    """Soft wall/window value variation in world Z, independent of actor color."""
    mat=emission(name,_hex(stops[0][1]))
    nodes=mat.node_tree.nodes
    if nodes.get('ArchitectureHeight'):
        return mat
    geo=nodes.new('ShaderNodeNewGeometry')
    xyz=nodes.new('ShaderNodeSeparateXYZ');xyz.name='ArchitectureHeight'
    map_z=nodes.new('ShaderNodeMapRange');map_z.clamp=True
    map_z.inputs['From Min'].default_value=z_min
    map_z.inputs['From Max'].default_value=z_max
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation='EASE'
    while len(ramp.color_ramp.elements)>1:ramp.color_ramp.elements.remove(ramp.color_ramp.elements[-1])
    for i,(position,color) in enumerate(stops):
        element=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(position)
        element.position=position
        element.color=tuple(_linear(v) for v in _hex(color))+(1.,)
    links=mat.node_tree.links
    links.new(geo.outputs['Position'],xyz.inputs[0])
    links.new(xyz.outputs['Z'],map_z.inputs['Value'])
    links.new(map_z.outputs[0],ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'],next(n for n in nodes if n.type=='EMISSION').inputs['Color'])
    return mat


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
    # Child door/drawer matrices must be captured before their parent mesh is
    # changed, otherwise a parent's baked transform can be applied twice/lost.
    worlds={o:o.matrix_world.copy() for o in meshes}
    coords = [worlds[o] @ v.co for o in meshes for v in o.data.vertices]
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
        world = worlds[ob]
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
    """Broken structural concrete with beveled edges and hairline fractures."""
    root = _empty(name)
    # Both underside corners are real vertices: the load solver uses the
    # right underside corner as its ground pivot, not an imaginary bbox point.
    outline = [(-width/2,-height/2),(width/2,-height/2),
               (width/2,height/2-.06),(width/2-.05,height/2),
               (-width/2+.13,height/2),(-width/2,height/2-.1)]
    ob = polygon(name+'_fragment',outline,emission('slab_'+color,_hex(color)),y=-.15)
    ob.parent = root
    line = polygon(name+'_edge', [(-width/2+.12,height/2-.025),(width/2-.06,height/2-.025),
                                (width/2-.05,height/2),(-width/2+.13,height/2)],
                   emission('slab_edge',_hex('8D8279')),y=-.17)
    line.parent = root
    face = polygon(name+'_upper_facet',
                   [(-width/2+.13,height/2-.03),(width/2-.05,height/2-.03),
                    (width/2-.12,height*.11),(-width/2+.04,height*.14)],
                   emission('slab_facet',_hex('746D63')),y=-.155)
    face.parent=root
    lower = polygon(name+'_lower_edge',
                    [(-width/2,-height/2),(width/2-.12,-height/2),
                     (width/2-.10,-height/2+.025),(-width/2+.025,-height/2+.025)],
                    emission('slab_lower_edge',_hex('30261D')),y=-.175)
    lower.parent=root
    # These are cracks in structural concrete, not small freestanding props.
    for i,fx in enumerate([-.19,.27]):
        x=width*fx
        pts=[(x-.035,height*.48),(x+.025,height*.16),(x-.02,-height*.06),
             (x+.03,-height*.45)]
        _line_path(name+'_crack_'+str(i),pts,.012,root,emission('crack',_hex('30271F')),y=-.19)
    return root


def _line_path(name, points, width, parent, mat, y=-.19):
    """Narrow planar segments so fracture width stays stable at a side camera."""
    for i,(a,b) in enumerate(zip(points[:-1],points[1:])):
        dx,dz=b[0]-a[0],b[1]-a[1]
        length=max(.0001,math.hypot(dx,dz))
        nx,nz=-dz/length*width/2,dx/length*width/2
        ob=polygon(name+'_'+str(i),[(a[0]+nx,a[1]+nz),(b[0]+nx,b[1]+nz),
                                   (b[0]-nx,b[1]-nz),(a[0]-nx,a[1]-nz)],mat,y=y)
        ob.parent=parent


def _stone_fragment(name,width,height,index):
    """Irregular architectural rubble, repeatable without random process state."""
    root=_empty(name)
    jitter=.035*math.sin(index*2.17)
    outline=[(-.50,-.24),(-.31,-.50),(.24+jitter,-.46),(.49,-.18),
             (.44,.28),(.14-jitter,.50),(-.32,.43),(-.51,.12)]
    points=[(x*width,z*height) for x,z in outline]
    tones=['65605A','57514B','746E66','4A4742','605A53','82796B']
    base=_hex(tones[index%len(tones)])
    border=polygon(name+'_outline',points,emission('stone_outline',_hex('352A21')),y=-.13)
    border.parent=root
    front=polygon(name+'_face',[(x*.95,z*.95)for x,z in points],
                  emission('stone_'+str(index%6),base),y=-.145)
    front.parent=root
    facet=polygon(name+'_facet',[points[0],points[6],points[7],(-width*.20,height*.05)],
                  emission('stone_dark_'+str(index%6),tuple(c*.81 for c in base)),y=-.155)
    facet.parent=root
    _line_path(name+'_rim',[points[4],points[5],points[6]],.012,root,
               emission('stone_rim',_hex('9B8A73')),y=-.16)
    fracture=[(points[5][0],points[5][1]),(-width*.03,height*.12),
              (width*.07,-height*.05),(points[1][0],points[1][1])]
    _line_path(name+'_fracture',fracture,.014,root,emission('crack',_hex('30271F')),y=-.17)
    root['fragment_half_height']=height*.50
    root['fragment_half_width']=width*.51
    return root


def _pile(name):
    root = _empty(name)
    if name=='first_pile':
        pieces=[(-.43,.15,.76,.25,.15),(.35,.21,.84,.27,-.12),
                (-.22,.63,.85,.30,.15),(.38,.76,.68,.31,-.28),
                (-.21,1.18,.79,.35,-.08),(.40,1.34,.58,.33,.31),
                (-.15,1.77,.65,.32,-.31),(.47,1.92,.53,.29,-.17),
                (-.12,2.30,.68,.32,.22),(.31,2.66,.70,.33,-.28)]
    else:
        pieces=[(-.77,.13,.55,.31,.26),(.55,.15,.49,.31,-.28),
                (-.37,.43,.55,.42,-.25),(.22,.55,.51,.34,.38),
                (.52,.78,.45,.34,.22),(-.49,.98,.67,.44,-.23),
                (.10,1.10,.52,.40,.30),(.43,1.34,.49,.37,-.18),
                (-.29,1.53,.69,.41,-.32),(.28,1.78,.60,.38,.23),
                (-.30,2.03,.62,.40,.23),(.32,2.28,.66,.44,-.24),
                (-.16,2.59,.58,.38,.12),(.48,2.78,.59,.35,-.25)]
    for i,(x,z,w,h,a) in enumerate(pieces):
        piece = _stone_fragment(name+'_stone_'+str(i),w,h,i)
        piece.parent = root
        piece.location = (x,.025*(i%3),z)
        piece.rotation_euler[1] = -a
        if name=='first_pile':
            piece.location.x*=1.30
            piece.scale.x=1.30
    # Short brick courses embedded within the collapsed wall, preserving the
    # source's mixture of concrete and red masonry instead of uniform bars.
    for i,(x,z,a) in enumerate([(-.24,.25,.12),(-.16,.88,-.22),(.24,1.57,.13),(-.29,2.24,-.16),(.18,2.51,.24),(-.52,.54,-.31),(.35,1.12,.28)]):
        group=_empty(name+'_brick_course_'+str(i));group.parent=root
        group.location=(x,.11,z);group.rotation_euler[1]=-a
        group['fragment_half_height']=.1
        group['fragment_half_width']=.375
        for j in range(3):
            bx=(j-1)*.25
            brick=rectangle(name+'_brick_'+str(i)+'_'+str(j),bx,0,.235,.17,
                            emission('masonry_'+str(j%2),_hex('82462E' if j%2 else '985A3A')),y=-.14)
            brick.parent=group
            rim=rectangle(name+'_mortar_'+str(i)+'_'+str(j),bx,.08,.235,.012,
                          emission('mortar',_hex('BB9771')),y=-.16)
            rim.parent=group
    if name=='first_pile':
        # Architectural wreckage at the actual first ram contact. The source
        # hits this diagonal beam end, not the upper face of a uniform pile.
        length=2.65;angle=.55
        endpoint=(-1.404444444,1.295555556)
        beam=_empty(name+'_diagonal_beam');beam.parent=root
        beam.location=(endpoint[0]+length*.5*math.cos(angle),-.03,
                       endpoint[1]+length*.5*math.sin(angle))
        beam.rotation_euler[1]=-angle
        beam['fragment_half_height']=.075
        beam['fragment_half_width']=length*.5
        for part,z,height,color,y in [('border',0,.15,'21180F',-.18),
                                      ('face',0,.108,'65472E',-.195),
                                      ('edge',.041,.015,'AA8256',-.205),
                                      ('groove',-.017,.014,'302116',-.21)]:
            ob=rectangle(name+'_beam_'+part,0,z,length,height,emission('beam_'+part,_hex(color)),y=y)
            ob.parent=beam
        cap=rectangle(name+'_beam_end',-length*.5+.022,0,.044,.15,
                      emission('beam_end',_hex('24180E')),y=-.215)
        cap.parent=beam
    return root


def _fire(name,x,z,size,phase):
    root = _empty(name)
    root.location = (x,-.035,z)
    colors = ['B52A0C','F56208','FFAE13','FFE576']
    profiles = [(-.57,0),(-.54,.22),(-.43,.47),(-.36,.30),(-.24,.72),
                (-.15,.52),(-.08,.95),(.08,.72),(.10,.48),(.22,.86),
                (.38,.61),(.42,.34),(.56,.16),(.57,0)]
    children=[]
    for i,color in enumerate(colors):
        fac=1-i*.20
        pts=[(a*size*fac,b*size*fac) for a,b in profiles]
        ob=polygon(name+str(i),pts,emission('fire_'+color,_hex(color)),y=-.02*i)
        ob.parent=root
        children.append(ob)
    return {'root':root,'children':children,'phase':phase,'base':(x,z),'size':size}



def masonry_surface(name, brick=False):
    """World-space tiled/brick architecture, not substitute furniture."""
    mat=emission(name,_hex('3E352E'));nodes=mat.node_tree.nodes
    if nodes.get('R9WallGrid'):return mat
    links=mat.node_tree.links
    geo=nodes.new('ShaderNodeNewGeometry');xyz=nodes.new('ShaderNodeSeparateXYZ');xy=nodes.new('ShaderNodeCombineXYZ')
    links.new(geo.outputs['Position'],xyz.inputs[0])
    links.new(xyz.outputs['X'],xy.inputs['X']);links.new(xyz.outputs['Z'],xy.inputs['Y'])
    tex=nodes.new('ShaderNodeTexBrick');tex.name='R9WallGrid';links.new(xy.outputs[0],tex.inputs['Vector'])
    tex.inputs['Scale'].default_value=1.
    tex.inputs['Brick Width'].default_value=.53 if brick else .67
    tex.inputs['Row Height'].default_value=.21 if brick else .40
    tex.inputs['Mortar Size'].default_value=.008 if brick else .004
    tex.inputs['Mortar Smooth'].default_value=.004
    tex.offset=.5 if brick else 0.;tex.offset_frequency=2
    palette=('5A3C2A','493126','382A22') if brick else ('423B33','37332D','2D2A25')
    for key,col in zip(('Color1','Color2','Mortar'),palette):
        tex.inputs[key].default_value=tuple(_linear(v) for v in _hex(col))+(1.,)
    noise=nodes.new('ShaderNodeTexNoise');links.new(geo.outputs['Position'],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=3.8;noise.inputs['Detail'].default_value=2.
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.24
    links.new(tex.outputs['Color'],mix.inputs[1]);links.new(noise.outputs['Fac'],mix.inputs[2])
    links.new(mix.outputs[0],next(n for n in nodes if n.type=='EMISSION').inputs['Color'])
    return mat

def atmosphere_material(name,color,opacity):
    """Localized radial haze and warm glow behind actors and furniture."""
    mat=emission(name,_hex(color));nodes=mat.node_tree.nodes
    if nodes.get('R9Atmosphere'):return mat
    links=mat.node_tree.links;emit=next(n for n in nodes if n.type=='EMISSION')
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    uv=nodes.new('ShaderNodeTexCoord');sep=nodes.new('ShaderNodeSeparateXYZ');links.new(uv.outputs['Generated'],sep.inputs[0])
    xy=nodes.new('ShaderNodeCombineXYZ')
    links.new(sep.outputs['X'],xy.inputs['X']);links.new(sep.outputs['Z'],xy.inputs['Y'])
    dist=nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
    links.new(xy.outputs[0],dist.inputs[0]);dist.inputs[1].default_value=(.5,.5,0.)
    fall=nodes.new('ShaderNodeMapRange');fall.clamp=True
    fall.inputs['From Min'].default_value=0.;fall.inputs['From Max'].default_value=.50
    fall.inputs['To Min'].default_value=opacity;fall.inputs['To Max'].default_value=0.
    links.new(dist.outputs['Value'],fall.inputs['Value'])
    transparent=nodes.new('ShaderNodeBsdfTransparent');blend=nodes.new('ShaderNodeMixShader');blend.name='R9Atmosphere'
    links.new(fall.outputs[0],blend.inputs[0]);links.new(transparent.outputs[0],blend.inputs[1]);links.new(emit.outputs[0],blend.inputs[2])
    links.new(blend.outputs[0],output.inputs['Surface']);mat.surface_render_method='BLENDED'
    return mat

def build_environment(lane_id, config=None):
    """Build reusable scene once; root renderer owns camera and image settings."""
    lane = str(lane_id).lower()
    if lane in ['0','1','2','3']:
        lane=['madness','obsession','discipline','motivation'][int(lane)]
    config = config or {}
    exit_x = LANES[lane]
    env={'lane':lane,'props':{},'fires':[],'embers':[],'impact_chips':[],'exit_x':exit_x}
    wall=vertical_grade('wall',[(0.,'332C26'),(.32,'3C342D'),(.65,'3C332C'),(1.,'211E1A')])
    low=vertical_grade('lowwall',[(0.,'272420'),(.45,'302B25'),(1.,'3B342C')],0.,.85)
    dark=emission('windowframe',_hex('231712'))
    glass=vertical_grade('windowglass',[(0.,'49373D'),(.55,'453641'),(1.,'342936')],.9,2.25)
    trim=emission('trim',_hex('69513A'))
    # Long wall and floor are architecture. Outside is separate from hallway.
    rectangle('outside',40,1.3,110,8,emission('outside',_hex('17131B')),y=3)
    rectangle('hallwall',(exit_x-12)/2,1.65,exit_x+12,3.3,wall,y=2)
    rectangle('wainscot',(exit_x-12)/2,.42,exit_x+12,.84,low,y=1.9)
    rectangle('wall_molding',(exit_x-12)/2,.84,exit_x+12,.022,trim,y=1.85)
    tiled=masonry_surface('r9_tile',False);brick=masonry_surface('r9_brick',True)
    for i in range(math.ceil((exit_x+10)/5.4)):
        x=-7.3+i*5.4
        if x-2.7>=exit_x-.8:continue
        lo=x-2.7;hi=min(x+2.7,exit_x-.8)
        if lane=='motivation' and 7.4<x<18.7:continue
        material=brick if i%3==2 else tiled
        if lane=='obsession' and lo<10.6 and hi>3.8:material=tiled
        rectangle('r9_wall_bay_'+str(i),(lo+hi)/2,2.04,hi-lo,2.52,material,y=1.96)
        rectangle('r9_column_'+str(i),lo,1.63,.12,3.26,emission('r9_column',_hex('29221D')),y=1.82)
    rectangle('r9_ceiling_shadow',(exit_x-12)/2,3.14,exit_x+12,.30,emission('r9_top',_hex('211B17')),y=1.76)
    for i in range(16):
        z=-.025-i*.067
        k=max(0,1-i/15)
        rgb=tuple(v*k+.017*(1-k) for v in _hex('503C31'))
        rectangle('floor_band_'+str(i),40,z,110,.07,emission('floor_band_'+str(i),rgb),y=-.8)
    rectangle('floor_top',40,.0,110,.025,emission('floorlight',_hex('9C8D77')),y=-.9)
    for i in range(0,math.ceil(exit_x/4.65)):
        x=2.05+i*4.65
        if x>exit_x-1.1:continue
        # The bench/rescue/beam bay in the reference has a plain wall, not the
        # repeating window bay of the opening run.
        if lane=='motivation' and 9.<x<21.:continue
        if lane=='obsession' and (3.6<x<11.2 or x>exit_x-4.0):continue
        if i%4==3:continue
        rectangle('window_frame_'+str(i),x,1.55,1.6,1.27,dark,y=1.8)
        rectangle('window_pane_'+str(i),x,1.55,1.43,1.12,glass,y=1.77)
        rectangle('window_mullion_v_'+str(i),x,1.55,.035,1.12,trim,y=1.74)
        rectangle('window_mullion_h_'+str(i),x,1.55,1.43,.025,trim,y=1.74)
    # Genuine imported furnishings, normalised uniformly and instanced.
    table=import_asset('table','table_master',x=1.05,height=.59,tint='765235')
    chair=import_asset('chair','chair_master',x=2.0,height=.68,tint='807C72',rotation=math.pi/2)
    cabinet=import_asset('kitchenCabinetDrawer','cabinet_master',x=3.19,height=.58,tint='858184')
    _duplicate(cabinet,'cabinet_upper_0',3.19,.58)
    _duplicate(table,'table_right_0',4.4)
    shelves=import_asset('bookcaseOpen','shelf_master',x=7.95,height=1.37,tint='5F4C3C')
    for n in range(0,math.ceil(exit_x/6.4)):
        if n==0:continue
        x=1.05+n*6.4
        if x>exit_x-2.5:continue
        _duplicate(table,'table_'+str(n),x)
        _duplicate(chair,'chair_'+str(n),x+.95)
        _duplicate(cabinet,'cabinet_'+str(n),x+2.14)
        _duplicate(cabinet,'cabinet_upper_'+str(n),x+2.14,.58)
        if n%2==0:_duplicate(shelves,'shelf_'+str(n),x+4.1)
    # Respect the actual imported mesh bounds at the doorway. A shelf's
    # offset within the repeating bay must never leak into the exterior.
    bpy.context.view_layer.update()
    for root in list(bpy.context.scene.objects):
        if root.type!='EMPTY' or not root.name.startswith(('table_','chair_','cabinet_','shelf_')):
            continue
        vertices=[child.matrix_world @ vertex.co for child in root.children_recursive
                  if child.type=='MESH' for vertex in child.data.vertices]
        if vertices:
            min_x=min(v.x for v in vertices);max_x=max(v.x for v in vertices)
            if max_x>exit_x-.92 or (lane=='motivation' and min_x<10.1 and max_x>7.6) or (lane=='obsession' and ((min_x<10.8 and max_x>3.6) or max_x>exit_x-2.7)):
                _visible(root,False)
    if lane=='motivation':
        bench=import_asset('benchCushionLow','rest_bench',x=8.955,height=.49,tint='6B4A2E',y=.5)
        # Existing backless bench geometry is resized along its length only;
        # no modeled replacement parts. Seat height stays at the source target.
        bench.scale.x=1.35/(.420000026*.49/.2)
        rectangle('rest_bay_pillar_left',7.45,1.55,.13,3.1,emission('restpillar',_hex('30231D')),y=1.8)
        rectangle('rest_bay_pillar_right',10.0,1.55,.32,3.1,emission('restpillar',_hex('30231D')),y=1.8)
    # Door opening and its jambs remain architectural, label is screen text.
    rectangle('exit_opening',exit_x,1.25,1.5,2.5,emission('dooroutside',_hex('18131D')),y=.9)
    rectangle('exit_jamb',exit_x-.82,1.45,.13,2.9,emission('jamb',_hex('21150F')),y=.5)
    rectangle('exit_lintel',exit_x,2.79,1.8,.15,emission('jamb',_hex('21150F')),y=.5)
    rectangle('outside_road',exit_x+20,-.30,40,.60,emission('outside_road',_hex('24212A')),y=-.85)
    rectangle('outside_road_edge',exit_x+20,0.,40,.025,emission('road_edge',_hex('777079')),y=-.91)
    for i in range(20):
        rectangle('road_dash_'+str(i),exit_x+.5+i*1.6,-.28,.54,.023,
                  emission('road_marking',_hex('454049')),y=-.9)
    # Exterior skyline is built architecture, muted so figures remain readable.
    for i,(w,h) in enumerate([(1.8,2.6),(2.3,3.0),(1.4,2.3),(2.2,3.2)]):
        bx=exit_x+2.8+i*2.4
        rectangle('outside_building_'+str(i),bx,h/2,w,h,emission('outsidebuilding',_hex('211F2B')),y=2.2)
        for r in range(5):
            for c in range(5):
                if (i*5+c*3+r)%7 not in (0,2):continue
                wx=bx+(c-2)*w/6
                wz=.35+r*.36
                rectangle('outside_window_'+str(i)+'_'+str(r)+'_'+str(c),wx,wz,
                          .022+.004*(c%2),.028+.008*(r%2),
                          emission('outsidewindow',_hex('88765D')),y=2.1)
    # Dynamic architectural fragments; names mapped in updater for timeline.
    if lane=='madness':
        env['props']['slab']=_architecture_slab('madness_slab',1.8,.4)
    elif lane=='obsession':
        env['props']['pile_first']=_pile('first_pile')
        env['props']['pile_second']=_pile('second_pile')
        env['props']['ignored_slab']=_architecture_slab('ignored_slab',1.6,.32,'67625D')
        for i in range(8):
            chip=_stone_fragment('impact_chip_'+str(i),.035+(i%3)*.015,.035+(i%2)*.02,i)
            env['impact_chips'].append(chip)
            _visible(chip,False)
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
        env['props']['beam']=_architecture_slab('ceiling_beam',6.5,.35,'534D45')
    for obj in env['props'].values():_visible(obj,False)
    # Animated stylized flames; absolute-time evaluation, no physics reset.
    positions=[(1.25,.6,.51),(5.2,.0,.68),(9.0,.0,.45),(13.0,.0,.65),(17.4,.0,.52),
               (22.1,.0,.57),(26.0,.0,.63),(30.2,.0,.50),(34.8,.0,.65),
               (39.8,.0,.48),(44.4,.0,.67),(48.0,.0,.54),(52.6,.0,.6),
               (57.0,.0,.64),(62.0,.0,.56),(66.2,.0,.61),(71.0,.0,.56),(75.8,.0,.60)]
    for i,(x,z,s) in enumerate(positions):
        # The reference bench/rest spot remains clear. Keep this existing
        # source-derived safe bay free of a floor fire under the seated feet.
        if lane=='motivation' and 8.28<=x<=9.63:continue
        if x<exit_x-1.0:env['fires'].append(_fire('flame_'+str(i),x,z,s,i*1.93))
    # Fire positions correspond to actual imported furniture elevations.
    for n in range(1,math.ceil(exit_x/6.4)):
        x=1.05+n*6.4
        if x>exit_x-3.5:continue
        if lane=='obsession' and 3.6<x<11.2:continue
        if lane=='motivation' and 7.4<x<18.7:continue
        if n%3!=1:env['fires'].append(_fire('r9_table_fire_'+str(n),x,.59,.52,n*1.6))
        if n%2==0 and x+2.14<exit_x-3.2:
            env['fires'].append(_fire('r9_cabinet_fire_'+str(n),x+2.14,1.16,.47,n*2.2))
    glow=atmosphere_material('r9_warm_glow','C47D41',.20)
    haze=atmosphere_material('r9_haze','201D1B',.17)
    for i,fire in enumerate(env['fires']):
        x,z=fire['base'];s=fire['size']
        rectangle('r9_glow_'+str(i),x,z+.58,2.3*s+1.,1.8*s+1.,glow,y=1.35)
        rectangle('r9_smoke_'+str(i),x+.13,z+1.30,1.8*s+1.,2.2*s+1.1,haze,y=1.30)
    embermat=emission('ember',_hex('E9B88A'))
    for i in range(60):
        ob=rectangle('ember_'+str(i),0,0,.018,.018,embermat,y=-.08)
        env['embers'].append(ob)
    # Source MANIA transition changes the environment, while the outlined
    # actor and action rubble remain visible. Build shader links once so the
    # absolute-time update can fade back without replacing materials.
    env['mania_background_nodes']=[]
    env['mania_fragment_nodes']=[]
    if lane in ('obsession','motivation'):
        retained=('env_stone','env_crack','env_masonry','env_mortar','env_slab','env_beam')
        for mat in bpy.data.materials:
            if not mat.name.startswith('env_'):continue
            fragment=mat.name.startswith(retained)
            if fragment and lane!='obsession':continue
            if not mat.use_nodes:continue
            emit=next((n for n in mat.node_tree.nodes if n.type=='EMISSION'),None)
            if emit is None:continue
            color=emit.inputs['Color'];links=mat.node_tree.links
            mix=mat.node_tree.nodes.new('ShaderNodeMixRGB')
            mix.name='ManiaEnvironmentFade';mix.blend_type='MIX'
            mix.inputs[0].default_value=0.
            mix.inputs[1].default_value=color.default_value
            mix.inputs[2].default_value=(0.,0.,0.,1.)
            if color.is_linked:
                previous=color.links[0].from_socket
                links.remove(color.links[0]);links.new(previous,mix.inputs[1])
            links.new(mix.outputs[0],color)
            env['mania_fragment_nodes' if fragment else 'mania_background_nodes'].append(mix)
    return env


PROP_ALIASES={'first_pile':'pile_first','second_pile':'pile_second','rubble_first':'pile_first',
              'rubble_second':'pile_second','slab_madness':'slab','slab_discipline':'slab',
              'slab_motivation':'slab','bar':'lever','overhead_beam':'beam'}


def update_environment(env, pose, t):
    """Update every dynamic transform from absolute time; safe for shards."""
    frame=round(t*60)
    white=frame in (685,686)
    if env['lane']=='motivation':
        white=2034<=frame<2115
        blend=1. if 2034<=frame<=2092 else max(0.,(2115-frame)/23.) if 2093<=frame<2115 else 0.
    elif white or 687<=frame<=743:blend=1.
    elif 744<=frame<768:
        u=(frame-743)/25.
        visibility=(u*u*(3.-2.*u))**2
        blend=1.-visibility
    else:blend=0.
    for node in env.get('mania_background_nodes',[]):
        node.inputs[0].default_value=blend
        node.inputs[2].default_value=(1.,1.,1.,1.) if white else (0.,0.,0.,1.)
    # The actual source keeps debris visible but very dark on the black
    # MANIA stage. White flash uses dim rubble, not a glowing pile.
    for node in env.get('mania_fragment_nodes',[]):
        node.inputs[0].default_value=.68*blend if not white else .25
        node.inputs[2].default_value=(0.,0.,0.,1.)
    for ob in env['props'].values():_visible(ob,False)
    for key,state in pose.get('props',{}).items():
        key=PROP_ALIASES.get(key,key)
        ob=env['props'].get(key)
        if ob is None:continue
        visible=state.get('visible',True)
        # Keep the first pile's fallen structural pieces as persistent debris;
        # the second pile has an independent state and never inherits this.
        if key=='pile_first' and state.get('destruction',0)>=.999:
            visible=True
        _visible(ob,visible)
        ob.location=(float(state.get('x',0))+float(state.get('impact_dx',0)),float(state.get('y',-.18)),
                     float(state.get('z',0))+float(state.get('drop',0)))
        ob.rotation_euler[1]=-float(state.get('angle',0))-float(state.get('impact_turn',0))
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
                turn=child['_rest_angle']+amount*(i%5-2)*.46
                half_w=child.get('fragment_half_width',.3)
                half_h=child.get('fragment_half_height',.2)
                resting_z=abs(math.sin(turn))*half_w+abs(math.cos(turn))*half_h+.015*(i%3)
                child.location.x=child['_rest_x']+(1 if i%2 else -1)*amount*(.45+i*.08)
                child.location.z=child['_rest_z']*(1-amount)+resting_z*amount+(.65+.10*(i%4))*math.sin(math.pi*amount)
                if key=='pile_first':
                    flight=max(0.,float(state.get('flight_age',0.)))
                    launch=min(1.,flight/.42)
                    settle=max(0.,min(1.,(flight-.42)/.80))
                    settle=settle*settle*(3-2*settle)
                    # Fragments fly ahead of the charge, then settle;
                    # no slab hovering around the actor at F720.
                    shift=launch*(.72+.055*i)
                    child.location.x=child['_rest_x']+shift+settle*(.32+.06*i)
                    child.location.z=(1-settle)*(child['_rest_z']+.26*launch*math.sin(i*1.7))+settle*resting_z
                    child.rotation_euler[1]=child['_rest_angle']+launch*(i%5-2)*.34+settle*(i%3-1)*.25
                child.rotation_euler[1]=turn
    impact=pose.get('events',{}).get('ram',{})
    active=impact.get('active',False) and 'point' in impact
    for i,chip in enumerate(env['impact_chips']):
        _visible(chip,active)
        if active:
            age=max(0.,float(impact['age_s']))
            x,z=impact['point'];direction=-impact['facing']
            strength=impact.get('strength',1.)
            # Out of the surface toward the actor, with each root in FRONT
            # of the rubble (camera is at negativeY). Old chips went inward
            # and behind the wall, so the impact reaction was invisible.
            chip.location=(x+direction*(.018+age*(.65+.22*i)*strength),-.42,
                           z+.025+age*(.55+.24*(i%4))-4.9*age*age)
            chip.rotation_euler[1]=age*(i-3)*1.15
            s=max(.25,1-age*1.9)
            chip.scale=(s,s,s)
    for fire in env['fires']:
        phase=fire['phase']
        root=fire['root']
        # The first source frame has a small tabletop flame; the larger floor
        # fire enters later as the runners progress down the hallway.
        _visible(root,not (abs(fire['base'][0]-5.2)<.01 and t<1.))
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
