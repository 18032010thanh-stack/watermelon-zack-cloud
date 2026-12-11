"""Pool-only source fitting of the acquired assets for F1855.

The original GLBs and the author engine are untouched.  All mesh changes are
made on instance copies.  The only procedural objects added here are terrain;
the float, buildings, tree, fence and foliage come from imported assets.
This module also imports without Blender so the author baker can use make_pool.
"""
import math


HILLS = [(-75,4,38,26,26),(-37,-14,38,29,33),(0,0,40,25,26),
         (36,-8,42,28,36),(80,7,38,30,24)]


def make_pool(shot):
    import full_story as F
    d=shot.duration
    hero=shot.person('hero',loc=(0,-7.2,0),face='smug')
    hero.key(0,{'root.ground':0,'arms.swing':82,'arms.twist':16,'arms.raise':8,
                'legs.swing':0,'torso.pitch':-3,'head.nod':8})
    hero.move(d*.20,d*.25,{'arms.swing':88,'head.turn':-8,'head.nod':11},ease='smooth')
    hero.move(d*.54,d*.12,{'arms.swing':82,'head.turn':0,'torso.pitch':-5},ease='smooth')
    hero.move(d*.72,.12,{'arms.swing':108,'arms.raise':17,'head.turn':0,'head.nod':-3},ease='out')
    hero.face(d*.72,'worried')
    # Preserve the final beat: first visible (> .02) at local frame25/source1879.
    shot.action(lambda t:{'pool_splash':F.smooth((t-d*.68)/max(.10,d*.22))})
    F.camera(shot,(-1.1,-4,3.10),(-1.1,10.8,6.3),50,
             (-1.1,-4,3.10),(-1.05,10.6,6.25))


def build_hills():
    import r01_sets as R
    # Terrain is the geographical backing; every visible foliage instance is
    # the genuine author Bush mesh, not a sphere standing in for a tree.
    for i,(x,y,rx,ry,rz) in enumerate(HILLS):
        R.sphere('pool_v7_hill_%02d'%i,(x*1.10,-155+y*1.10,-3),
                 (rx*1.10,ry*1.10,rz*1.10),
                 R.material('pool_v7_terrain_%d'%(i%3),
                            ['#728c21','#879b26','#536d1d'][i%3],.98),sub=3)
    foliage=R.noise('pool_v7_forest_foliage','#4d7f13','#95b72b',3.3,.94,.10)
    for row in range(7):
        for i in range(31):
            x=(i-15)*6.3+(row%2)*3.15; y=-126-row*7.0
            surf=max(0,max(-3+rz*1.10*math.sqrt(max(0,
                1-((x-cx*1.10)/(rx*1.10))**2
                 -((y-(-155+cy*1.10))/(ry*1.10))**2))
                for cx,cy,rx,ry,rz in HILLS))
            bush=R.place('5003870763',(x,y,surf-.65),
                         scale=1.02+.09*((i+row)%4),yaw=(i*31+row*17)%360)
            for ob in bush.children_recursive:
                if ob.type=='MESH':
                    ob.data=ob.data.copy();ob.data.materials.clear()
                    ob.data.materials.append(foliage)


def fit_duck(duck, glasses):
    """Reshape the genuine rubber-duck body into the float's narrower neck.

    The body/head/beak faces and topology remain the imported duck.  Palette
    samples classify the existing orange beak faces before material replacement.
    """
    import bpy
    from mathutils import Vector
    import r01_sets as R
    bpy.context.view_layer.update()
    root_inv=duck.matrix_world.inverted()
    body=R.material('pool_v7_duck_yellow','#f4e82a',.19)
    upper=R.material('pool_v7_duck_upper_bill','#f8d620',.20)
    lower=R.material('pool_v7_duck_lower_bill','#b94c11',.28)
    eye=R.material('pool_v7_duck_original_eye','#1b2315',.30)
    for ma in (body,upper,lower):
        bs=ma.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Coat Weight'].default_value=.44
        bs.inputs['Specular IOR Level'].default_value=.38
    for ob in duck.children_recursive:
        if ob.type!='MESH' or ob is glasses:continue
        ob.data=ob.data.copy()
        to_root=root_inv@ob.matrix_world;to_local=to_root.inverted()
        tex=next((n.image for ma in ob.data.materials if ma and ma.use_nodes
                  for n in ma.node_tree.nodes if n.type=='TEX_IMAGE' and n.image),None)
        uv=ob.data.uv_layers.active
        pixels=list(tex.pixels) if tex else []
        w,h=tex.size if tex else (0,0)
        kinds={};beak_vertices=set()
        for poly in ob.data.polygons:
            color=(1,1,0)
            if tex and uv:
                coords=[uv.data[li].uv for li in poly.loop_indices]
                u=sum(q.x for q in coords)/len(coords);v=sum(q.y for q in coords)/len(coords)
                ix=max(0,min(w-1,int(u*w)));iy=max(0,min(h-1,int(v*h)))
                k=(iy*w+ix)*4;color=pixels[k:k+3]
            if color[0]>.6 and color[1]<.6:
                cz=(to_root@poly.center).z
                kinds[poly.index]=2 if cz<1.72 else 1
                beak_vertices.update(poly.vertices)
            elif max(color)<.3:kinds[poly.index]=3
            else:kinds[poly.index]=0
        for vert in ob.data.vertices:
            p=to_root@vert.co;z=p.z
            u=max(0,min(1,(z-1.20)/.40));u=u*u*(3-2*u)
            fac=.30+.48*u
            xx=p.x*(.88 if vert.index in beak_vertices else fac)
            yy=-.20+(p.y+.35)*fac
            if vert.index in beak_vertices and p.y<-.95:
                yy=-.67+(p.y+.95)*.95
            if z<=1.20:zz=-.40+1.20*z
            elif z<=1.60:zz=1.04+1.15*(z-1.20)
            else:zz=1.50+.70*(z-1.60)
            vert.co=to_local@Vector((xx,yy,zz))
        ob.data.materials.clear()
        for ma in (body,upper,lower,eye):ob.data.materials.append(ma)
        for poly in ob.data.polygons:
            poly.material_index=kinds[poly.index];poly.use_smooth=True
        ob.data.normals_split_custom_set([(0,0,0)]*len(ob.data.loops))
        ob.data.update()
        ob['pool_v7_derivative']='CreativeTrio duck: continuous neck/head fit; original faces'
    # Imported Skye sunglasses stay on the head; this is their local fit only.
    glasses.scale=(1.10,1.10,1.35);glasses.location=(0,-.35,.912)
    fit_glasses(glasses)
    duck['pool_v7_fitted']=True


def fit_glasses(glasses):
    """Fit the retained Skye lenses into broad green mirrored sunglasses."""
    import r01_sets as R
    import sets as S
    # The acquired glasses retain all 2,621 original faces and their UVs.
    # Add only lens camber so the mirror catches a shaped real reflection.
    for vertex in glasses.data.vertices:
        x,y,z=vertex.co
        if y>.45 and z>.65 and abs(x)<.60:
            dx=(abs(x)-.323)/.245;dz=(z-.832)/.157
            vertex.co.y+=.065*max(0.0,1-dx*dx-dz*dz)
    glasses.data.normals_split_custom_set_from_vertices([(0,0,0)]*len(glasses.data.vertices))
    glasses.data.update()
    ma=R.material('pool_v8_green_mirrored_glasses','#167eaa',.10)
    nt=ma.node_tree;bs=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'],sp.inputs[0])
    def math_node(op,a,b=None):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        if isinstance(a,(int,float)):n.inputs[0].default_value=a
        else:nt.links.new(a,n.inputs[0])
        if b is not None:
            if isinstance(b,(int,float)):n.inputs[1].default_value=b
            else:nt.links.new(b,n.inputs[1])
        return n.outputs[0]
    xx=math_node('DIVIDE',math_node('SUBTRACT',math_node('ABSOLUTE',sp.outputs['X']),.323),.245)
    zz=math_node('DIVIDE',math_node('SUBTRACT',sp.outputs['Z'],.832),.157)
    radius=math_node('ADD',math_node('POWER',math_node('ABSOLUTE',xx),4),math_node('POWER',math_node('ABSOLUTE',zz),4))
    lens=math_node('LESS_THAN',radius,.54)
    color=nt.nodes.new('ShaderNodeMixRGB')
    color.inputs[1].default_value=S.hexcol('#65e714');color.inputs[2].default_value=S.hexcol('#167eaa')
    nt.links.new(lens,color.inputs[0]);nt.links.new(color.outputs[0],bs.inputs['Base Color'])
    nt.links.new(math_node('MULTIPLY',lens,.86),bs.inputs['Metallic'])
    bs.inputs['Coat Weight'].default_value=.65;bs.inputs['Coat Roughness'].default_value=.08
    glasses.data.materials.clear();glasses.data.materials.append(ma)
    glasses['geometry_origin']='Skye 13395037201; original topology/UV; convex mirror fit and green frame material'


def fit_house(root,height,tint,index):
    """Compress and flatten the acquired neighbourhood house, on its instance."""
    import bpy
    import r01_sets as R
    bpy.context.view_layer.update()
    to_root=root.matrix_world.inverted()
    for ob in root.children_recursive:
        if ob.type!='MESH':continue
        ob.data=ob.data.copy();m=to_root@ob.matrix_world;inv=m.inverted()
        for v in ob.data.vertices:
            p=m@v.co
            if p.z>height*.72:p.z=height*.72+(p.z-height*.72)*.07
            v.co=inv@p
        for k,ma in enumerate(ob.data.materials):
            if ma.name.startswith(('Beige','town_pastel')):
                ob.data.materials[k]=R.material('pool_v7_house_wall_'+str(index),tint,.83)
            elif ma.name.startswith('DarkRed'):
                ob.data.materials[k]=R.material('pool_v7_flat_roof','#c6c6b0',.83)
            elif ma.name.startswith('DarkGrey'):
                ob.data.materials[k]=R.material('pool_v7_windows_'+str(index),
                    ['#e1de6b','#64999f','#e4cf83'][index],.30,.10)
        ob.data.update()
    root['pool_v7_derivative']='Quaternius house: original roof flattened and facade narrowed'


def build_near_garden():
    import bpy
    import bmesh
    import r01_sets as R
    import repair_exterior_sets as E
    # Left foreground uses the same actual pine, now entirely inside the frame.
    pine=E.summer_pine((5.5,-28,0),.42)
    pine.scale.x*=.65;pine.scale.y*=.80
    # The right tree reuses the actual pine trunk and actual bush foliage.  The
    # brown component is selected from the imported vertex colours; no trunk,
    # branch, leaf or furniture stand-in is generated.
    trunk=R.place('2620742046',(-8.2,-16,0),scale=.73,yaw=12)
    trunk.name='pool_v7_right_tree_trunk'
    # Native9bbc showed a broad brown column. Keep the acquired trunk tall,
    # but narrow its footprint and place it at the image edge like the source.
    trunk.scale.x*=.32;trunk.scale.y*=.32
    bark=R.noise('pool_v7_tree_bark','#47311b','#7c5127',2,.92,.08)
    for ob in trunk.children_recursive:
        if ob.type!='MESH':continue
        ob.data=ob.data.copy();attr=ob.data.color_attributes.get('Col')
        if not attr:raise RuntimeError('Acquired pine lacks trunk colour classification')
        keep=[]
        for poly in ob.data.polygons:
            col=attr.data[poly.loop_start if attr.domain=='CORNER' else poly.vertices[0]].color
            keep.append(col[0]>col[1]*1.25 and col[1]>col[2]*1.20)
        bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep[f.index]],context='FACES')
        loose=[v for v in bm.verts if not v.link_faces]
        if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
        bm.to_mesh(ob.data);bm.free();ob.data.materials.clear();ob.data.materials.append(bark)
        for poly in ob.data.polygons:poly.material_index=0
        if not ob.data.polygons:raise RuntimeError('Acquired pine trunk extraction was empty')
    canopy=R.noise('pool_v7_near_canopy','#244f1d','#578b2c',3,.92,.08)
    # The old canopy started above the camera's top edge. Lower its imported
    # foliage and spread the layers inward, keeping the boy's face clear.
    for i,(dx,dy,z,scale) in enumerate([(0,0,7.5,.90),(1.8,0,9.0,1.00),(3.2,-1,11.1,.88),
                                      (-1,1,10.4,1.00),(1,0,12.7,.90)]):
        bush=R.place('5003870763',(-8.2+dx,-16+dy,z),scale=scale,yaw=i*47)
        bush.name='pool_v7_right_canopy_%02d'%i
        bush.scale.z*=.68
        for ob in bush.children_recursive:
            if ob.type=='MESH':
                ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(canopy)
    fence_ma=R.wood('pool_v7_brown_fence','#513c27','#90673c')
    for y in (-14,-26):
        fence=R.place('115166383514065',(-7.4,y,0),scale=.68,yaw=90)
        for ob in fence.children_recursive:
            if ob.type=='MESH':
                ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(fence_ma)
    for x,y,s in [(-6.4,-10,.38),(-7.8,-17,.40),(-8.0,-24,.45),(14,-22,.36)]:
        flower=R.place('1353190583',(x,y,0),scale=s)
        for ob in flower.children_recursive:
            if ob.type!='MESH':continue
            ob.data=ob.data.copy();attr=ob.data.color_attributes.get('Col')
            if attr:
                for c in attr.data:
                    r,g,b,_=c.color
                    if r>g*1.2 and r>b*.9:c.color=(.75,.18,.55,1)
    E.hedge_line(-22,(-19,16,23),.58)
    for x in (1.5,-2.5,-6.5,-10.5):E.summer_pine((x,-37.5,0),.115)


def animate_float(scene,data,root):
    """Absolute drift: arbitrary render shards evaluate the same position."""
    n=len(data['frames']);fps=data['fps']
    for frame in range(1,n+1):
        u=(frame-1)/max(1,n-1)
        # Source F1855 begins with the duck heavily cropped at image right.
        # Its 1.5-stud entry is preserved; V8 moves the whole drift 0.27 right.
        root.location.x=-3.72+1.50*u
        root.location.y=-1.30+.05*u
        root.rotation_euler.z=math.radians(-1.0+3.0*u)
        root.keyframe_insert(data_path='location',index=0,frame=frame)
        root.keyframe_insert(data_path='location',index=1,frame=frame)
        root.keyframe_insert(data_path='rotation_euler',index=2,frame=frame)
    root['pool_v7_motion']='absolute 33-frame entry from image right; native update retains Z bob'
    scene.frame_set(1)
