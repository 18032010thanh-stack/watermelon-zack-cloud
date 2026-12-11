"""Festival reference corrections on top of the frozen author renderer.

The costume uses a real Roblox accessory through the original importer. Stage
changes are task-specific architecture/materials. No source-video pixels are
renderable assets, and no renderer, engine or quality policy is changed here.
"""
from pathlib import Path
import json
import math

import bpy
import sets as S


ASSET_DIR = Path(__file__).resolve().parents[1] / 'assets' / 'festival_v8'


def _body_stripes(R, arm=False):
    name = 'juggler_sleeve_v8' if arm else 'juggler_stripes_v8'
    ma = R.material(name, '#f5ede0', .77)
    if ma.get('r01_stripes_v8'):
        return ma
    nt = ma.node_tree
    bs = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], xyz.inputs[0])
    repeat = nt.nodes.new('ShaderNodeMath'); repeat.operation = 'MULTIPLY'
    repeat.inputs[1].default_value = 5.0
    nt.links.new(xyz.outputs['Z'], repeat.inputs[0])
    frac = nt.nodes.new('ShaderNodeMath'); frac.operation = 'FRACT'
    nt.links.new(repeat.outputs[0], frac.inputs[0])
    band = nt.nodes.new('ShaderNodeMath'); band.operation = 'LESS_THAN'
    band.inputs[1].default_value = .47
    nt.links.new(frac.outputs[0], band.inputs[0])
    color = nt.nodes.new('ShaderNodeMixRGB')
    color.inputs[1].default_value = S.hexcol('#f5ede0')
    color.inputs[2].default_value = S.hexcol('#d21426')
    nt.links.new(band.outputs[0], color.inputs[0])
    output = color.outputs[0]
    if arm:
        hand = nt.nodes.new('ShaderNodeMath'); hand.operation = 'LESS_THAN'
        hand.inputs[1].default_value = .25
        nt.links.new(xyz.outputs['Z'], hand.inputs[0])
        skin = nt.nodes.new('ShaderNodeMixRGB')
        skin.inputs[2].default_value = S.hexcol('#f2dcb7')
        nt.links.new(hand.outputs[0], skin.inputs[0])
        nt.links.new(output, skin.inputs[1]); output = skin.outputs[0]
    nt.links.new(output, bs.inputs['Base Color'])
    bs.inputs['Specular IOR Level'].default_value = .18
    ma['r01_stripes_v8'] = True
    return ma


def style_actor(R, rig, actor_name, data):
    """Return True only when this module owns the clown costume."""
    if data.get('r01', {}).get('cast_roles', {}).get(actor_name) != 'clown':
        return False
    import rbx_import
    import repair_exterior_sets as E
    before = set(bpy.data.objects)
    E.remove_native_accessories(rig)
    E.set_head_skin(rig, '#f2dcb7')
    for name, ob in rig['parts'].items():
        if name == 'Head':
            continue
        ma = (_body_stripes(R, 'Arm' in name) if name == 'Torso' or 'Arm' in name
              else R.material('juggler_black_trousers_v8', '#101515', .73))
        ob.data.materials.clear(); ob.data.materials.append(ma)
    asset_file = ASSET_DIR / 'jester_accessory.json'
    if not asset_file.exists():
        asset_file = ASSET_DIR / 'jester_cap_1037673.json'
    accessory = json.loads(asset_file.read_text())
    texture = str(ASSET_DIR / accessory['texture'])
    ma = rbx_import.accessory_material('juggler_acquired_jester_v8', texture, accessory['tint'])
    if accessory.get('r01_palette') == 'four_color_reference_v8':
        # Retain the acquired UV texture, including seam/fabric variation;
        # only its purple/green palette changes to the source's four colours.
        nt = ma.node_tree; bs = nt.nodes['Principled BSDF']
        image = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
        rgb = nt.nodes.new('ShaderNodeSeparateColor'); rgb.mode = 'RGB'
        nt.links.new(image.outputs['Color'], rgb.inputs[0])
        green = nt.nodes.new('ShaderNodeMath'); green.operation = 'GREATER_THAN'
        nt.links.new(rgb.outputs['Green'], green.inputs[0]); green.inputs[1].default_value = .07
        tc = nt.nodes.new('ShaderNodeTexCoord'); xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], xyz.inputs[0])
        side = nt.nodes.new('ShaderNodeMath'); side.operation = 'GREATER_THAN'
        nt.links.new(xyz.outputs['X'], side.inputs[0]); side.inputs[1].default_value = .5
        palette = []
        for colors in (('#e91a27', '#f4e02c'), ('#2638cb', '#38c52d')):
            node = nt.nodes.new('ShaderNodeMixRGB')
            nt.links.new(green.outputs[0], node.inputs[0])
            node.inputs[1].default_value = S.hexcol(colors[0])
            node.inputs[2].default_value = S.hexcol(colors[1]); palette.append(node)
        pick = nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(side.outputs[0], pick.inputs[0])
        nt.links.new(palette[0].outputs[0], pick.inputs[1]); nt.links.new(palette[1].outputs[0], pick.inputs[2])
        value = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(image.outputs['Color'], value.inputs[0])
        remap = nt.nodes.new('ShaderNodeMapRange'); remap.clamp = True
        remap.inputs['From Min'].default_value = .015; remap.inputs['From Max'].default_value = .40
        remap.inputs['To Min'].default_value = .46; remap.inputs['To Max'].default_value = 1.0
        nt.links.new(value.outputs[0], remap.inputs['Value'])
        shaded = nt.nodes.new('ShaderNodeMixRGB'); shaded.blend_type = 'MULTIPLY'
        shaded.inputs[0].default_value = 1.0
        nt.links.new(pick.outputs[0], shaded.inputs[1]); nt.links.new(remap.outputs['Result'], shaded.inputs[2])
        nt.links.new(shaded.outputs[0], bs.inputs['Base Color'])
    hat = rbx_import.make_mesh('juggler_acquired_jester_v8', accessory, ma, rig['collection'])
    hat.parent = rig['parts']['Head']
    hat.scale = tuple(accessory.get('r01_fit_scale', (1, 1, 1)))
    hat.location = tuple(accessory.get('r01_fit_offset', (0, 0, 0)))
    hat['source_asset_id'] = str(accessory['id'])
    hat['source_geometry'] = 'Original Roblox accessory; original importer conversion'
    R.STATE['actor_additions'][actor_name] = [o for o in bpy.data.objects if o not in before]
    return True


def _tile_material(R):
    ma = R.material('stage_terracotta_v8', '#a54b31', .67)
    if ma.get('r01_tiles_v8'):
        return ma
    nt = ma.node_tree; bs = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.inputs['Scale'].default_value = .52
    brick.inputs['Brick Width'].default_value = 1.0
    brick.inputs['Row Height'].default_value = 1.6
    brick.inputs['Mortar Size'].default_value = .014
    brick.inputs['Mortar Smooth'].default_value = .008
    brick.inputs['Color1'].default_value = S.hexcol('#a4482e')
    brick.inputs['Color2'].default_value = S.hexcol('#c16a46')
    brick.inputs['Mortar'].default_value = S.hexcol('#cf9f79')
    brick.offset = .5
    nt.links.new(tc.outputs['Object'], brick.inputs['Vector'])
    nt.links.new(brick.outputs['Color'], bs.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .22
    bump.inputs['Distance'].default_value = .035
    nt.links.new(brick.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    ma['r01_tiles_v8'] = True
    return ma


def _stage_sign(R):
    for ob in list(bpy.data.objects):
        if ob.name.startswith('r01_sign_sign_festival_today'):
            ob.hide_render = True
    backing = R.wood('festival_sign_red_v8', '#5c0b10', '#88191d')
    R.box('festival_sign_back_v8', (-18.4, -27.10, 13.0), (6.3, .20, 3.10), backing, bevel=.025)
    for i in range(5):
        R.box('festival_sign_board_seam_v8', (-18.4, -27.215, 11.55+i*.58),
              (6.25, .012, .015), R.material('festival_sign_seam_v8', '#5e1115'), bevel=0)
    font_path = R.STATE['project_root'] / 'r01_newspaper/graphics/fonts/LiberationSans-Bold.ttf'
    font = bpy.data.fonts.load(str(font_path), check_existing=True)
    for text, z in [('LỄ HỘI', 13.74), ('THỊ TRẤN', 12.33)]:
        curve = bpy.data.curves.new('festival_sign_text_v8', 'FONT')
        curve.body = text; curve.align_x = 'CENTER'; curve.align_y = 'CENTER'
        curve.font = font; curve.size = 1.46; curve.shear = .23
        curve.space_character = .92; curve.extrude = .005
        ob = bpy.data.objects.new('festival_sign_text_v8', curve)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (-18.4, -27.235, z); ob.rotation_euler.x = math.pi/2
        ob.data.materials.append(R.material('festival_sign_gold_v8', '#f0ce54', .8))
        bpy.context.view_layer.update()
        if ob.dimensions.x > 5.75:
            ob.scale.x *= 5.75 / ob.dimensions.x


def _particles():
    """Thin smoke and luminous flame masks; keep real Kenney source images."""
    for ma in bpy.data.materials:
        if not ma.name.startswith('r01_v7_bitmap_') or ma.get('festival_v8_alpha'):
            continue
        smoke = ma.name.startswith('r01_v7_bitmap_smoke_')
        fire = ma.name.startswith('r01_v7_bitmap_fire_')
        if not (smoke or fire):
            continue
        nt = ma.node_tree
        image = nt.nodes.get('Kenney original bitmap')
        mix = next((n for n in nt.nodes if n.type == 'MIX_SHADER'), None)
        emission = next((n for n in nt.nodes if n.type == 'EMISSION'), None)
        if image is None or mix is None:
            continue
        alpha = nt.nodes.new('ShaderNodeMath'); alpha.operation = 'MULTIPLY'
        alpha.name = 'Festival reference opacity V8'
        alpha.inputs[1].default_value = .40 if smoke else .84
        nt.links.new(image.outputs['Alpha'], alpha.inputs[0])
        nt.links.new(alpha.outputs[0], mix.inputs[0])
        if smoke and emission:
            tint = nt.nodes.new('ShaderNodeMixRGB')
            tint.inputs[0].default_value = .36
            tint.inputs[2].default_value = S.hexcol('#a7aaa6')
            nt.links.new(image.outputs['Color'], tint.inputs[1])
            nt.links.new(tint.outputs[0], emission.inputs['Color'])
            emission.inputs['Strength'].default_value = 1.0
        if fire and emission:
            emission.inputs['Strength'].default_value = 1.65
        ma['festival_v8_alpha'] = True


def build(R, data):
    if (data.get('r01', {}).get('set_variant') != 'festival_dam'
            and R.STATE.get('variant') != 'festival_dam'
            and data.get('r01', {}).get('proof') != 'climax'):
        return
    masonry = R.brick('stage_masonry_v8', '#777c7b', '#a4a6a1', '#66706c', .39)
    front = R.brick('stage_terracotta_front_v8', '#88432f', '#b56b4d', '#bc9272', .29)
    for ob in list(bpy.data.objects):
        if ob.name.startswith(('stage_back_center_plank_v7', 'stage_back_side_plank_v7')):
            ob.data.materials.clear(); ob.data.materials.append(masonry)
        if ob.name.startswith('stage_floor_board'):
            ob.hide_render = True
        if ob.name.startswith('stage_curtain_folds') and ob.type == 'MESH':
            center = sum(v.co.x for v in ob.data.vertices) / len(ob.data.vertices)
            if center < -19:
                for vertex in ob.data.vertices:
                    vertex.co.x = center + (vertex.co.x-center)*1.70
        if ob.name in ('stage', 'stage_front_step'):
            ob.data.materials.clear(); ob.data.materials.append(front)
        if ob.name.startswith('stage_spotlight_') and ob.type == 'EMPTY' and ob.get('floor_anchor'):
            ob.scale = (.42, .42, .42)
            # Source fixtures sit at the far left/right lip, below the subject.
            index = int(ob.name.split('_')[2])
            ob.location.x = -19 + (-8.05, -7.15, 7.15, 8.05)[index]
            ob.location.y = -33.10
    tile = _tile_material(R)
    R.box('stage_terracotta_floor_v8', (-19, -27, 2.061), (16.98, 11.97, .035), tile, bevel=.012)
    for material in (masonry, front, tile):
        nt = material.node_tree; bs = nt.nodes['Principled BSDF']
        wet = nt.nodes.new('ShaderNodeMixRGB'); wet.blend_type = 'MULTIPLY'
        wet.inputs[0].default_value = 0
        wet.inputs[2].default_value = (.55, .66, .73, 1)
        if bs.inputs['Base Color'].is_linked:
            nt.links.new(bs.inputs['Base Color'].links[0].from_socket, wet.inputs[1])
        else:
            wet.inputs[1].default_value = bs.inputs['Base Color'].default_value
        nt.links.new(wet.outputs[0], bs.inputs['Base Color'])
        R.STATE.setdefault('wet_stage_controls', []).append((wet, bs, float(bs.inputs['Roughness'].default_value)))
    _stage_sign(R)
    _particles()
    R.STATE['festival_fidelity_v8'] = True
    import wet_lookup_v8
    wet_lookup_v8.build(R,data)


def update(R, scene, t, data):
    if not R.STATE.get('festival_fidelity_v8'):
        return
    action = data.get('r01', {}).get('source_action')
    # The torch ignites dry curtain: opaque white steam before any water was
    # physically and visually wrong. Smoke remains controlled independently.
    if action == 'torch_curtain':
        for ob, _loc, _index in R.STATE.get('steam', []):
            ob.hide_render = True
    # Props are constructed after build(), so configure their real imported
    # geometry once at the first absolute-frame update, independent of shard.
    if not R.STATE.get('festival_torches_v8'):
        for ob in bpy.data.objects:
            if ob.type == 'EMPTY' and ob.get('source_file') == 'torch_wooden_quaternius.glb':
                ob.scale.x *= 1.85; ob.scale.y *= 1.85
        _particles()
        R.STATE['festival_torches_v8'] = True
    import wet_lookup_v8
    wet_lookup_v8.update(R,t,data)
