"""Rock architecture and weathered metal for the observed dam close views."""
import math
import bpy


def _pbr_material(R,name,prefix,metallic,normal_strength):
    ma=R.material(name,'#777777',.9)
    if ma.get('r01_acquired_pbr'):return ma
    nt=ma.node_tree;bs=nt.nodes['Principled BSDF']
    root=R.STATE['project_root']/'r01_newspaper/assets/textures_v7'
    textures={}
    for channel in ('diff','nor_gl','rough'):
        path=root/(prefix+'_'+channel+'_1k.jpg')
        if not path.exists():raise FileNotFoundError(path)
        node=nt.nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(path),check_existing=True)
        node.image.colorspace_settings.name='sRGB' if channel=='diff' else 'Non-Color'
        node.interpolation='Linear';node.extension='REPEAT'
        textures[channel]=node
    nt.links.new(textures['diff'].outputs['Color'],bs.inputs['Base Color'])
    nt.links.new(textures['rough'].outputs['Color'],bs.inputs['Roughness'])
    normal=nt.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=normal_strength
    nt.links.new(textures['nor_gl'].outputs['Color'],normal.inputs['Color'])
    nt.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    bs.inputs['Metallic'].default_value=metallic
    ma['r01_acquired_pbr']=prefix
    ma['source']='Poly Haven, CC0; see ROCK_RUST_V7_CREDITS.md and COBBLESTONE_V7_CREDITS.md'
    return ma


def rock_material(R):
    ma=_pbr_material(R,'dam_acquired_mossy_rock_v7','mossy_rock',0,.43)
    if not ma.get('r01_grey_moss_v8'):
        nt=ma.node_tree;bs=nt.nodes['Principled BSDF']
        source=bs.inputs['Base Color'].links[0].from_socket
        hsv=nt.nodes.new('ShaderNodeHueSaturation')
        hsv.inputs['Saturation'].default_value=.28
        hsv.inputs['Value'].default_value=1.10
        nt.links.new(source,hsv.inputs['Color'])
        import sets as S
        grey=nt.nodes.new('ShaderNodeMixRGB');grey.inputs[0].default_value=.68
        grey.inputs[2].default_value=S.hexcol('#737b80')
        nt.links.new(hsv.outputs['Color'],grey.inputs[1])
        # The source has broad green growth in sheltered joints, rather than
        # the ungraded scan's strong salt-and-pepper colour over every face.
        # Keep its photographed relief/UVs and add world-stable moss coverage.
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.62
        noise.inputs['Detail'].default_value=3.5;noise.inputs['Roughness'].default_value=.7
        nt.links.new(geo.outputs['Position'],noise.inputs['Vector'])
        coverage=nt.nodes.new('ShaderNodeValToRGB')
        coverage.color_ramp.elements[0].position=.49
        coverage.color_ramp.elements[1].position=.65
        nt.links.new(noise.outputs['Fac'],coverage.inputs[0])
        moss=nt.nodes.new('ShaderNodeValToRGB')
        moss.color_ramp.elements[0].color=S.hexcol('#26371a')
        moss.color_ramp.elements[1].color=S.hexcol('#6b802a')
        nt.links.new(noise.outputs['Fac'],moss.inputs[0])
        mixed=nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(coverage.outputs['Color'],mixed.inputs[0])
        nt.links.new(grey.outputs[0],mixed.inputs[1]);nt.links.new(moss.outputs[0],mixed.inputs[2])
        nt.links.new(mixed.outputs[0],bs.inputs['Base Color'])
        ma['r01_grey_moss_v8']=True
    return ma


def rust_material(R):
    return _pbr_material(R,'dam_acquired_patchy_rust_v7','rusty_metal_04',.22,.50)


def festival_paving(R):
    return _pbr_material(R,'festival_acquired_cobblestone_v7','cobblestone_floor_08',0,.60)


def surface_uv(ob,repeat_studs=8.0,offset=(0,0)):
    """Project each actual face with a tangent-consistent UV basis in stud units."""
    if ob.type!='MESH':return
    uv=ob.data.uv_layers.get('R01_surface_uv_v7') or ob.data.uv_layers.new(name='R01_surface_uv_v7')
    ob.data.uv_layers.active=uv
    for polygon in ob.data.polygons:
        normal=polygon.normal
        axis=max(range(3),key=lambda i:abs(normal[i]))
        axes=((1,2),(0,2),(0,1))[axis]
        flip=-1 if (normal[axis]<0 if axis!=1 else normal[axis]>0) else 1
        for li in polygon.loop_indices:
            point=ob.data.vertices[ob.data.loops[li].vertex_index].co
            scaled=[point[i]*ob.scale[i] for i in range(3)]
            uv.data[li].uv=(flip*scaled[axes[0]]/repeat_studs+offset[0],
                            scaled[axes[1]]/repeat_studs+offset[1])


def rock_chunk(R,name,loc,radii,material,seed=0):
    """Rounded uneven boulder; custom terrain keeps the real opening clear."""
    ob=R.sphere(name,loc,(1,1,1),material,sub=3)
    phase=seed*.713
    for vertex in ob.data.vertices:
        p=vertex.co.copy()
        q=[math.copysign(abs(v)**.64,v) for v in p]
        warp=.065*math.sin(p.x*9.7+p.y*5.4+p.z*7.2+phase)
        warp+=.028*math.sin(p.x*19-p.y*11+p.z*14+phase*1.7)
        for axis in range(3):
            q[axis]=(q[axis]*(1+warp)+.035*math.sin(p[(axis+1)%3]*7+phase+axis))*radii[axis]
        vertex.co=q
    for face in ob.data.polygons:face.use_smooth=True
    ob.data.update()
    surface_uv(ob,8,(seed*.173,seed*.231))
    return ob
