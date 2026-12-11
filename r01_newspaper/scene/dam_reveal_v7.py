"""F4125: a real narrow fracture above the closed outlet, between rock faces.

Call build_dam_reveal(R, data) only after the ordinary dam set is built. The
explicit action guard is also enforced here. No gate transform, opening channel,
wheel, shared water material or physics state is changed by this adapter.
"""
import bpy

from dam_surface_v7 import rock_material, rock_chunk, surface_uv


# Native camera candidates in full_story.camera(target, position, fov) order.
# The source has the crack slightly right of centre and only a lower strip of
# rusty gate. Native image review is still required; these are geometric fits.
CAMERA_START = ((2.03, -.50, 14.25), (1.97, -10.75, 14.37), 42)
CAMERA_END = ((2.05, -.50, 14.27), (1.99, -10.95, 14.39), 42)

# (height, crack centre X, clear width); full header thickness is traversed.
FRACTURE_PROFILE = (
    (11.40, 2.40, .62),
    (12.20, 2.34, .64),
    (13.10, 2.43, .54),
    (14.00, 2.46, .62),
    (14.90, 2.35, .74),
    (15.80, 2.45, .58),
    (16.70, 2.37, .68),
    (18.00, 2.42, .60),
)


def _edge_at(z, side):
    """World X of one edge of the actual empty fracture."""
    if z <= FRACTURE_PROFILE[0][0]:
        _, centre, width = FRACTURE_PROFILE[0]
        return centre + side * width / 2
    for lo, hi in zip(FRACTURE_PROFILE, FRACTURE_PROFILE[1:]):
        if z <= hi[0]:
            u = (z-lo[0])/(hi[0]-lo[0])
            x0 = lo[1]+side*lo[2]/2
            x1 = hi[1]+side*hi[2]/2
            return x0+(x1-x0)*u
    _, centre, width = FRACTURE_PROFILE[-1]
    return centre + side*width/2


def _header_half(R, root, side, material):
    """Closed architectural mesh; no face spans the aperture."""
    outer = -4.50 if side < 0 else 4.50
    vertices, faces = [], []
    for z, centre, width in FRACTURE_PROFILE:
        inner = centre+side*width/2
        left, right = (outer, inner) if side < 0 else (inner, outer)
        # Front and rear rings preserve the original seven-stud wall depth.
        vertices.extend(((left, -.50, z), (right, -.50, z),
                         (right, 6.50, z), (left, 6.50, z)))
    faces.append((3, 2, 1, 0))
    for i in range(len(FRACTURE_PROFILE)-1):
        a = i*4
        for k in range(4):
            n = (k+1)%4
            faces.append((a+k, a+n, a+4+n, a+4+k))
    a = (len(FRACTURE_PROFILE)-1)*4
    faces.append((a, a+1, a+2, a+3))
    ob = R.mesh('dam_reveal_header_left_v7' if side < 0 else
                'dam_reveal_header_right_v7', vertices, faces, material, parent=root)
    surface_uv(ob, 8, (.19 if side < 0 else .47, .23))
    return ob


def _rock_face(R, root, side, row, z, radius_z, material):
    """Irregular rock facings, bounded so they cannot seal the fracture."""
    cx, rx = (-1.18, 3.42) if side < 0 else (3.74, 1.22)
    cy = -.62 if side < 0 else -.81
    ob = rock_chunk(R, 'dam_reveal_fractured_facing_v7', (cx, cy, z),
                    (rx, .94, radius_z), material, 4125+row*13+(side+1)*7)
    ob.parent = root
    # This is deformation of terrain architecture, not a replacement prop.
    # Both the variable structural edge and a conservative front clearance
    # are respected. The centre ray stays entirely empty before the water.
    for vertex in ob.data.vertices:
        world_z = vertex.co.z+z
        world_x = vertex.co.x+cx
        if side < 0:
            bound = min(2.10, _edge_at(world_z, -1)-.025)
            vertex.co.x = min(world_x, bound)-cx
        else:
            bound = max(2.71, _edge_at(world_z, 1)+.025)
            vertex.co.x = max(world_x, bound)-cx
    ob.data.update()
    for polygon in ob.data.polygons:
        polygon.use_smooth = True
    surface_uv(ob, 8, (.23*row+.17, .19*row+.41*(side+1)))
    return ob


def _water_material(R):
    # Copy the real reservoir material; the shared source remains untouched.
    reservoir = bpy.data.objects.get('reservoir')
    if reservoir is None or not reservoir.data.materials:
        raise RuntimeError('Build the original dam reservoir before dam_reveal_v7')
    material = reservoir.data.materials[0].copy()
    material.name = 'dam_reveal_reservoir_depth_v7'
    nt = material.node_tree
    bs = nt.nodes.get('Principled BSDF')
    if bs is not None and bs.inputs['Base Color'].is_linked:
        original = bs.inputs['Base Color'].links[0].from_socket
        position = nt.nodes.new('ShaderNodeNewGeometry')
        separate = nt.nodes.new('ShaderNodeSeparateXYZ')
        depth = nt.nodes.new('ShaderNodeMapRange')
        depth.inputs['From Min'].default_value = 11.4
        depth.inputs['From Max'].default_value = 17.55
        depth.inputs['To Min'].default_value = .23
        depth.inputs['To Max'].default_value = 1.0
        depth.clamp = True
        tint = nt.nodes.new('ShaderNodeMixRGB')
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1
        nt.links.new(position.outputs['Position'], separate.inputs['Vector'])
        nt.links.new(separate.outputs['Z'], depth.inputs['Value'])
        nt.links.new(original, tint.inputs[1])
        nt.links.new(depth.outputs['Result'], tint.inputs[2])
        nt.links.new(tint.outputs[0], bs.inputs['Base Color'])
    material['r01_scope'] = 'F4125 dam_reveal only'
    return material


def build_dam_reveal(R, data):
    meta = data.get('r01', {})
    if meta.get('source_action') != 'dam_reveal' or meta.get('set_variant') != 'festival_dam':
        return {}
    if R.STATE.get('proof') != 'story':
        return {}
    if 'dam_reveal_v7' in R.STATE:
        return R.STATE['dam_reveal_v7']

    material = rock_material(R).copy()
    material.name = 'dam_reveal_soft_grey_moss_v8'
    hidden = []
    for ob in list(bpy.data.objects):
        if ob.name.startswith(('dam_outlet_header', 'outlet_header_fractured_rock',
                               'outlet_rock_arch', 'gate_guides')):
            hidden.append(ob.name)
            R.hide_tree(ob, True)

    root = R.empty('dam_reveal_fracture_v7')
    structural = [_header_half(R, root, side, material) for side in (-1, 1)]
    facings = []
    # The lowest right stone extends slightly below the header, masking the
    # closed panel's top-right corner as in the source. The gate itself stays
    # at the same transform and keeps its existing update state.
    for row, (z, radius) in enumerate(((11.88,.83),(13.20,.78),
                                      (14.55,.84),(15.90,.78),(17.24,.83))):
        for side in (-1, 1):
            facings.append(_rock_face(R, root, side, row, z, radius, material))

    # A closed water body with thickness behind the through-opening, rather
    # than a colored screen or a metal guide used to simulate a crack.
    water = R.box('dam_reveal_reservoir_volume_v7', (2.4, 4.875, 14.45),
                  (4.6, 8.65, 6.2), _water_material(R), bevel=0, parent=root)
    # Water occupies the actual recess.  A depth tint and soft surface
    # emission preserve the source's blue opening under the shaded stones.
    nt=water.data.materials[0].node_tree;bs=nt.nodes.get('Principled BSDF')
    if bs is not None:
        geo=nt.nodes.new('ShaderNodeNewGeometry');sep=nt.nodes.new('ShaderNodeSeparateXYZ')
        depth=nt.nodes.new('ShaderNodeMapRange')
        depth.inputs['From Min'].default_value=11.4
        depth.inputs['From Max'].default_value=17.55
        depth.clamp=True
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        import sets as S
        ramp.color_ramp.elements[0].color=S.hexcol('#092f39')
        ramp.color_ramp.elements[1].color=S.hexcol('#4faec4')
        ramp.color_ramp.elements.new(.68).color=S.hexcol('#235b6e')
        nt.links.new(geo.outputs['Position'],sep.inputs['Vector'])
        nt.links.new(sep.outputs['Z'],depth.inputs['Value'])
        nt.links.new(depth.outputs['Result'],ramp.inputs[0])
        ripple=nt.nodes.new('ShaderNodeTexNoise');ripple.inputs['Scale'].default_value=2.8
        ripple.inputs['Detail'].default_value=3.0;ripple.inputs['Roughness'].default_value=.6
        nt.links.new(geo.outputs['Position'],ripple.inputs['Vector'])
        values=nt.nodes.new('ShaderNodeMapRange')
        values.inputs['To Min'].default_value=.55;values.inputs['To Max'].default_value=1.25
        nt.links.new(ripple.outputs['Fac'],values.inputs['Value'])
        color=nt.nodes.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY';color.inputs[0].default_value=1
        nt.links.new(ramp.outputs['Color'],color.inputs[1]);nt.links.new(values.outputs['Result'],color.inputs[2])
        nt.links.new(color.outputs[0],bs.inputs['Base Color'])
        nt.links.new(color.outputs[0],bs.inputs['Emission Color'])
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.12
        nt.links.new(ripple.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        bs.inputs['Emission Strength'].default_value=.16
        bs.inputs['Metallic'].default_value=.14
        bs.inputs['Roughness'].default_value=.07
        bs.inputs['Coat Weight'].default_value=.8
        bs.inputs['Transmission Weight'].default_value=.18
    result = {'root': root, 'structural': structural, 'facings': facings,
              'water': water, 'hidden_original_names': hidden,
              'scope': 'dam_reveal only', 'gate_transform_changed': False,
              'physics_channels_changed': False}
    R.STATE['dam_reveal_v7'] = result
    return result
