"""Small-scale relief on reconstructed masonry and an acquired podium mesh.

This changes native Blender shaders only. It does not sample the source video,
generate image assets, or replace the acquired object's geometry or UVs.
"""


def irregular_brick(ma):
    if ma.get('r01_v8_irregular_brick'):
        return ma
    nt=ma.node_tree;N=nt.nodes;L=nt.links.new
    bs=N.get('Principled BSDF')
    br=next(n for n in N if n.bl_idname=='ShaderNodeTexBrick')
    coord=br.inputs['Vector'].links[0].from_socket
    # Broad, low-amplitude warping makes the mortar follow the irregular
    # clay edges while leaving the measured course spacing intact.
    warp=N.new('ShaderNodeTexNoise');warp.inputs['Scale'].default_value=5.8
    warp.inputs['Detail'].default_value=3.2;L(coord,warp.inputs['Vector'])
    centered=N.new('ShaderNodeVectorMath');centered.operation='SUBTRACT'
    L(warp.outputs['Color'],centered.inputs[0]);centered.inputs[1].default_value=(.5,.5,.5)
    amp=N.new('ShaderNodeVectorMath');amp.operation='SCALE'
    L(centered.outputs[0],amp.inputs[0]);amp.inputs['Scale'].default_value=.065
    added=N.new('ShaderNodeVectorMath');added.operation='ADD'
    L(coord,added.inputs[0]);L(amp.outputs[0],added.inputs[1]);L(added.outputs[0],br.inputs['Vector'])
    br.inputs['Mortar Smooth'].default_value=.015
    fine=N.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=26
    fine.inputs['Detail'].default_value=4;fine.inputs['Roughness'].default_value=.76
    L(coord,fine.inputs['Vector'])
    tint=N.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].position=.24;tint.color_ramp.elements[0].color=(.58,.58,.58,1)
    tint.color_ramp.elements[1].position=.76;tint.color_ramp.elements[1].color=(1,1,1,1)
    L(fine.outputs['Fac'],tint.inputs[0])
    mix=N.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.52
    L(br.outputs['Color'],mix.inputs[1]);L(tint.outputs['Color'],mix.inputs[2])
    L(mix.outputs[0],bs.inputs['Base Color'])
    old_normal=bs.inputs['Normal'].links[0].from_socket if bs.inputs['Normal'].links else None
    relief=N.new('ShaderNodeBump');relief.inputs['Strength'].default_value=.38
    relief.inputs['Distance'].default_value=.045
    L(fine.outputs['Fac'],relief.inputs['Height'])
    if old_normal:L(old_normal,relief.inputs['Normal'])
    L(relief.outputs['Normal'],bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value=.86
    ma['r01_v8_irregular_brick']=True
    return ma


def podium_wood(ma):
    """Keep the native microphone texture; fit wood to existing lower surfaces."""
    if ma.get('r01_v8_podium_wood'):
        return
    import sets as S
    nt=ma.node_tree;N=nt.nodes;L=nt.links.new;bs=N.get('Principled BSDF')
    original=bs.inputs['Base Color'].links[0].from_socket
    tc=N.new('ShaderNodeTexCoord');sep=N.new('ShaderNodeSeparateXYZ')
    L(tc.outputs['Object'],sep.inputs[0])
    mic=N.new('ShaderNodeMath');mic.operation='GREATER_THAN'
    L(sep.outputs['Z'],mic.inputs[0]);mic.inputs[1].default_value=1.09
    stretch=N.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
    L(tc.outputs['Object'],stretch.inputs[0]);stretch.inputs[1].default_value=(1.1,1.1,28)
    grain=N.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=4.0
    grain.inputs['Detail'].default_value=3.8;grain.inputs['Roughness'].default_value=.72
    L(stretch.outputs[0],grain.inputs['Vector'])
    ramp=N.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.30
    ramp.color_ramp.elements[0].color=S.hexcol('#493024')
    ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=S.hexcol('#a47a54')
    L(grain.outputs['Fac'],ramp.inputs[0])
    mix=N.new('ShaderNodeMixRGB');L(mic.outputs[0],mix.inputs[0])
    L(ramp.outputs['Color'],mix.inputs[1]);L(original,mix.inputs[2]);L(mix.outputs[0],bs.inputs['Base Color'])
    bump=N.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.20
    bump.inputs['Distance'].default_value=.009;L(grain.outputs['Fac'],bump.inputs['Height'])
    L(bump.outputs[0],bs.inputs['Normal'])
    for link in list(bs.inputs['Roughness'].links):nt.links.remove(link)
    bs.inputs['Roughness'].default_value=.70
    ma['r01_v8_podium_wood']=True
