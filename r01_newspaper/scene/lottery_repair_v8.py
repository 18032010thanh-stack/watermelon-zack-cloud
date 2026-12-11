"""Reference-observed lottery frontage, using acquired prop meshes.

The reference source .blend and exact Roblox asset IDs are unavailable. The
machine/sign/chain retain licensed acquired topology with explicit adaptations;
the brick facade is the permitted story-specific architectural reconstruction.
No reference pixels, image generators or primitive replacement props are used.
"""
import math
import bpy
from mathutils import Vector, Matrix
import r01_sets as R
import sets as S

MACHINE=(-1.55,-3.5,0)
SIGN=(1.75,-3.1,0)


def _import_preserved(filename,name,loc=(0,0,0)):
    """Import authored stud-space derivatives without renormalizing their pivot."""
    p=R.STATE['project_root']/'r01_newspaper/assets/lottery_v8'/filename
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p))
    made=set(bpy.data.objects)-before;root=R.empty(name,loc)
    for o in made:
        if o.parent not in made:o.parent=root
    root['source_file']='lottery_v8/'+filename
    root['provenance']='assets/lottery_v8/PROVENANCE.json'
    return root


def _wood_material():
    ma=R.wood('lottery_sign_wood_v8','#4b2c1d','#6d442c')
    # The planks' front texture should run horizontally, matching their grain.
    for node in ma.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='MULTIPLY':
            node.inputs[1].default_value=(.11,4,3)
    return ma


def _brick(name,c1,c2):
    ma=R.brick(name,c1,c2,'#b6afa2',scale=1.0)
    nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF')
    brick=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeTexBrick')
    brick.inputs['Brick Width'].default_value=1.0
    brick.inputs['Row Height'].default_value=.36
    brick.inputs['Mortar Size'].default_value=.026
    brick.inputs['Mortar Smooth'].default_value=.016
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=19
    noise.inputs['Detail'].default_value=3.5
    tex=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeTexCoord')
    nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22
    bump.inputs['Distance'].default_value=.055
    old=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeBump' and n!=bump)
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(old.outputs['Normal'],bump.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    import surface_detail_v8
    surface_detail_v8.irregular_brick(ma)
    return ma


def _window(name,x,z,w,h,color='#ffff00',emit=.85):
    trim=R.material('lottery_window_cream','#bab398',.78)
    frame=R.material('lottery_window_green','#073d19',.52)
    pane=R.material('lottery_window_'+color,color,.46,emit=emit)
    # Window and wall members are the architectural exception, not prop proxies.
    R.box(name+'_trim',(x,-6.34,z),(w+.40,.37,h+.40),trim,bevel=.035)
    R.box(name+'_frame',(x,-6.09,z),(w,.19,h),frame,bevel=.018)
    R.box(name+'_panes',(x,-5.96,z),(w-.28,.045,h-.30),pane,bevel=0)
    R.box(name+'_vertical',(x,-5.88,z),(.15,.12,h),frame,bevel=.016)
    R.box(name+'_horizontal',(x,-5.87,z),(w,.13,.17),frame,bevel=.016)


def _fire_escape():
    """Retain acquired platform, tread and rail pieces; omit ground supports."""
    import bmesh
    p=R.STATE['project_root']/'r01_newspaper/assets/lottery_v8/source_fire-escape.glb'
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p))
    imported=set(bpy.data.objects)-before
    for o in list(imported):
        if o.type!='MESH':continue
        mat=o.matrix_world.copy();o.parent=None;o.matrix_world=Matrix.Identity(4)
        for v in o.data.vertices:v.co=mat@v.co
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        bm.to_mesh(o.data);bm.free()
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
    made=set(bpy.data.objects)-before
    root=R.empty('acquired_lottery_fire_escape')
    for o in list(made):
        if o.type!='MESH':
            bpy.data.objects.remove(o,do_unlink=True);continue
        lo=Vector(tuple(min(v.co[i] for v in o.data.vertices) for i in range(3)))
        hi=Vector(tuple(max(v.co[i] for v in o.data.vertices) for i in range(3)))
        platform=lo.x>=.48 and lo.z>=2.80
        # Tall supports run from original ground to the landing. The reference
        # is a wall-mounted assembly, so omit those acquired parts completely.
        ground_support=(hi.z-lo.z>2.5 and hi.x-lo.x<.12 and hi.y-lo.y<.12)
        if ground_support:
            bpy.data.objects.remove(o,do_unlink=True);continue
        for v in o.data.vertices:
            p=v.co.copy()
            if platform:
                v.co=(-4.8+(p.x-.51)*4.2,-4.9+p.y*2.6,10.45+(p.z-2.84)*1.8)
            else:
                # The acquired staircase rises from the lower landing into
                # the upper crop. Vertex topology and tread gaps stay intact.
                v.co=(-2.2+(p.x+2.54)*1.7,-5.5+p.y*1.9,10.6+p.z*2.1)
        o.parent=root;o['source_file']='lottery_v8/source_fire-escape.glb'
    return root


def build(scene,data):
    """Return the static scene handles expected by full_sets.street."""
    from full_sets import label
    from imported_props_v7 import fitted_mesh,recolor
    R.box('lottery_tiled_pavement_v8',(0,6,-.16),(55,55,.30),R.paving('lottery_paving_v8'),bevel=.015)
    red=_brick('lottery_red_brick_v8','#995449','#b96d62')
    yellow=_brick('lottery_yellow_brick_v8','#aa7935','#c49a43')
    grey=_brick('lottery_ground_brick_v8','#62594f','#8e8575')
    R.box('lottery_facade_red_v8',(8,-7,16),(13,.8,32),red,bevel=0)
    R.box('lottery_facade_gold_v8',(-7,-7,16),(17,.8,32),yellow,bevel=0)
    R.box('lottery_facade_ground_v8',(-1,-6.54,4.7),(12,.16,9.4),grey,bevel=0)
    cream=R.material('lottery_arch_cream_v8','#b6ad91',.8)
    black=R.material('lottery_arch_black_v8','#171c21',.48)
    for x in (-14.6,1.5,14.3):
        R.box('lottery_facade_pier_v8',(x,-6.34,15),(.23,.28,30),cream,bevel=.025)
    for z in (1.1,10.0,11.8,23.5):
        R.box('lottery_masonry_band_v8',(-.4,-6.21,z),(30,.28,.35),grey,bevel=.035)
        R.box('lottery_band_black_v8',(-.4,-6.02,z+.25),(30,.16,.085),black,bevel=.012)
    _window('lottery_lower_right_window',-4.1,5.1,4.8,7.4)
    _window('lottery_upper_right_window',-1.7,16.0,3.45,7.1)
    _window('lottery_left_window',6.15,5.25,3.6,8.2,'#62b9d0',.05)
    R.box('lottery_lower_door',(0,-6.17,2.7),(2.55,.28,5.4),R.wood('lottery_door','#261a12','#46321f'),bevel=.045)
    _fire_escape()
    # Actual author bench and flowering bushes occupy the far screen-right edge.
    R.place('14874085291',(-5.7,-4.9,0),scale=.58,yaw=0)
    R.place('1353190583',(-7.3,-4.0,0),scale=.65,yaw=35)
    machine=_import_preserved('machine_adapted.glb','lottery_machine_v8',MACHINE)
    machine.scale.x=.965
    for ob in machine.children_recursive:
        if ob.type!='MESH':continue
        if ob.name.startswith('acquired_gumball_'):
            for face in ob.data.polygons:face.use_smooth=True
        for ma in ob.data.materials:
            if not ma or not ma.use_nodes:continue
            bs=ma.node_tree.nodes.get('Principled BSDF')
            if not bs:continue
            if ma.name.startswith('R01_ball_'):
                bs.inputs['Roughness'].default_value=.70
                bs.inputs['Specular IOR Level'].default_value=.16
            elif ma.name.startswith('R01_acquired_clear_machine_glass'):
                # Keep the acquired enclosure; its front pane must not read
                # as a blue-grey veil over the source's opaque colored balls.
                bs.inputs['Base Color'].default_value=(1,1,1,1)
                bs.inputs['Alpha'].default_value=.035
                bs.inputs['Transmission Weight'].default_value=0
    R.fill_light((3,6,10),(-1,-3,5.5),1100,6)
    sign=_import_preserved('wood_sign_adapted.glb','lottery_wood_sign_v8',SIGN)
    recolor(R,sign,_wood_material())
    # The reference uses a heavy comic face with tall Vietnamese accents.
    # Acquired OFL Bangers matches those shapes much more closely than the
    # thin sans-serif used by gate 2; it remains an observed-font approximation.
    font=R.STATE['project_root']/'r01_newspaper/graphics/fonts/Bangers-Regular.ttf'
    for body,z,width,size,xoff in [('CẤM',9.21,1.90,2.43,-.025),('XỔ SỐ',8.137,3.00,2.0,0)]:
        t=label(body,(SIGN[0]+xoff,SIGN[1]+.34,z),size,'#f5edcb')
        t.name='lottery_sign_text_'+body;t.data.font=bpy.data.fonts.load(str(font),check_existing=True)
        t.data.extrude=.009;t.data.space_character=1.0
        bpy.context.view_layer.update()
        if t.dimensions.x>0:t.scale.x=width/t.dimensions.x
        t['role']='Story typography on acquired wooden sign'
    chains=[]
    for i,angle in enumerate((-17,17)):
        root=_import_preserved('chain_adapted.glb','lottery_chain_%s_v8'%i,(-2.05,-2.35+i*.075,3.95))
        root.scale.x=5.3/5.9
        root.rotation_euler.y=math.radians(angle);chains.append(root)
    lock=fitted_mesh(R,'padlock_quaternius.glb','lottery_long_yellow_lock_v8',(.62,.28,1.80),
                     loc=(-1.95,-1.97,2.32))
    recolor(R,lock,R.material('lottery_padlock_yellow_v8','#edda4b',.40))
    lock['source_creator']='Quaternius';lock['source_license']='CC0'
    lock['adaptation']='Existing acquired padlock stretched vertically, recolored pale yellow.'
    return {'lottery_machine':machine,'lottery_sign':sign,'lottery_chains':chains,'lottery_lock':lock}


def style_actor(rig,actor_name,data):
    """Source-observed black coat, grey cuffs, brown pants and acquired white hair."""
    if data.get('r01',{}).get('cast_roles',{}).get(actor_name)!='lottery_mayor':return False
    import repair_exterior_sets as E
    before=set(bpy.data.objects);E.remove_native_accessories(rig)
    E.set_head_skin(rig,'#eee3c8')
    from acquired_hair_v8 import attach as attach_combed_hair
    hair=attach_combed_hair(rig,'lottery_mayor_acquired_white_hair','#f2f0df',height_scale=.92)
    hair.location=(0,-.035,.035)
    for pname,o in rig['parts'].items():
        if pname=='Head':continue
        if 'Arm' in pname:
            ma=R.material('lottery_mayor_arm_v8_'+pname,'#17181a',.78)
            nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF')
            tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ')
            ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
            cr=ramp.color_ramp;cr.elements[0].position=0;cr.elements[0].color=S.hexcol('#eee3c8')
            cr.elements[1].position=.24;cr.elements[1].color=S.hexcol('#898b88')
            cr.elements.new(.34).color=S.hexcol('#17181a')
            nt.links.new(tc.outputs['Generated'],sep.inputs[0]);nt.links.new(sep.outputs['Z'],ramp.inputs[0])
            nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        else:ma=R.material('lottery_mayor_'+pname,'#554033' if 'Leg' in pname else '#141518',.8)
        o.data.materials.clear();o.data.materials.append(ma)
    R.STATE['actor_additions'][actor_name]=[o for o in bpy.data.objects if o not in before]
    return True
