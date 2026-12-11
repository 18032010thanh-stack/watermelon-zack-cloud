"""Real CC0 bitmap particles for the R01 festival and torch props.

This scene adapter does not change the renderer or its final quality settings.
PNG bytes are Kenney originals. Convex support meshes avoid shading the empty
corners of each particle image. Existing scene tracks still control placement,
scale, visibility, extinguishing, and camera-facing orientation.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy


ASSET_ROOT = Path(__file__).resolve().parent.parent / "assets" / "fx_particles_v7"
VARIANTS = {
    "fire": ("flame_05.png", "flame_06.png"),
    "smoke": ("blackSmoke00.png", "blackSmoke03.png"),
    "steam": ("whitePuff00.png", "whitePuff03.png"),
}
_MANIFEST = None


def _manifest():
    global _MANIFEST
    if _MANIFEST is None:
        _MANIFEST = json.loads((ASSET_ROOT / "manifest.json").read_text())
        for name, row in _MANIFEST["files"].items():
            if hashlib.sha256((ASSET_ROOT / name).read_bytes()).hexdigest() != row["sha256"]:
                raise RuntimeError("Frozen CC0 particle image differs: " + name)
    return _MANIFEST


def _linear_hex(value):
    rgb = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in rgb) + (1,)


def particle_material(kind, variant=0):
    """One image sample and alpha mix; no procedural noise or extra FX layer."""
    filename = VARIANTS[kind][variant % len(VARIANTS[kind])]
    info = _manifest()["files"][filename]
    name = "r01_v7_bitmap_" + kind + "_" + filename[:-4]
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    ma = bpy.data.materials.new(name)
    ma.use_nodes = True
    ma.surface_render_method = "BLENDED"
    # Each support mesh is a single planar surface, so overlap is unnecessary.
    ma.use_transparency_overlap = False
    ma.use_transparent_shadow = True
    ma["r01_fx_source"] = filename
    ma["r01_fx_source_sha256"] = info["sha256"]
    ma["r01_fx_license"] = "CC0-1.0"
    ma["no_haze"] = True
    nt = ma.node_tree
    nt.nodes.clear()
    nodes, link = nt.nodes, nt.links.new
    out = nodes.new("ShaderNodeOutputMaterial")
    image = nodes.new("ShaderNodeTexImage")
    image.name = "Kenney original bitmap"
    image.image = bpy.data.images.load(str(ASSET_ROOT / filename), check_existing=True)
    image.image.alpha_mode = "STRAIGHT"
    image.image.colorspace_settings.name = "sRGB"
    image.extension = "CLIP"
    image.interpolation = "Linear"
    uv = nodes.new("ShaderNodeTexCoord")
    link(uv.outputs["UV"], image.inputs["Vector"])
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = 1.05 if kind == "fire" else .9
    if kind == "fire":
        # Source flames read as orange tongues, with a warm base and dark tips.
        separate = nodes.new("ShaderNodeSeparateXYZ")
        link(uv.outputs["UV"], separate.inputs[0])
        height = nodes.new("ShaderNodeMapRange")
        height.clamp = True
        height.inputs["From Min"].default_value = info["uv_bbox"][1]
        height.inputs["From Max"].default_value = info["uv_bbox"][3]
        link(separate.outputs["Y"], height.inputs["Value"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = _linear_hex("#ffb343")
        ramp.color_ramp.elements[1].color = _linear_hex("#b83208")
        ramp.color_ramp.elements.new(.28).color = _linear_hex("#ff7012")
        ramp.color_ramp.elements.new(.68).color = _linear_hex("#ed4b08")
        link(height.outputs["Result"], ramp.inputs[0])
        link(ramp.outputs["Color"], emission.inputs["Color"])
    else:
        # Keep the supplied cloud's shaded lobes instead of a flat grey disc.
        link(image.outputs["Color"], emission.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    link(image.outputs["Alpha"], mix.inputs[0])
    link(transparent.outputs[0], mix.inputs[1])
    link(emission.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs["Surface"])
    return ma


def create_particle(R, kind, loc, scale):
    """Drop-in constructor for r01_sets.particle(kind, loc, scale)."""
    if kind not in VARIANTS:
        raise ValueError("Unsupported bitmap particle kind: " + kind)
    seed_bytes = hashlib.sha256((kind + "|" + ",".join(f"{float(v):.6f}" for v in (*loc, *scale))).encode()).digest()
    variant = seed_bytes[0] % len(VARIANTS[kind])
    filename = VARIANTS[kind][variant]
    info = _manifest()["files"][filename]
    u0, v0, u1, v1 = info["uv_bbox"]
    uv = info["convex_hull_uv"]
    verts = []
    for u, v in uv:
        x = 2 * (u-u0) / (u1-u0) - 1
        height = (v-v0) / (v1-v0)
        # Existing flame placement uses center = base + .88 * scale.y.
        # Preserve that grounded base while filling the supplied flame mask.
        y = -.88 + 1.76 * height if kind == "fire" else 2 * height - 1
        verts.append((x, y, 0))
    ob = R.mesh(kind, verts, [tuple(range(len(verts)))], particle_material(kind, variant), uv)
    ob.location = loc
    ob.scale = scale
    # Flames and steam have no intended dark cast shadow in the reference.
    # Smoke retains its shadow contribution, including when outside the camera.
    ob.visible_shadow = kind == "smoke"
    ob["r01_fx_bitmap"] = filename
    ob["r01_fx_kind"] = kind
    ob["r01_fx_shadow_policy"] = "smoke_kept" if kind == "smoke" else "emissive_fire_or_steam_no_shadow"
    ob["r01_fx_hull_area_ratio"] = info["hull_area_ratio_to_alpha_bbox"]
    if kind == "fire":
        phase = int.from_bytes(seed_bytes[1:5], "little") / 2**32 * 2 * math.pi
        R.STATE.setdefault("bitmap_flames_v7", []).append((ob, tuple(verts), phase))
    R.STATE.setdefault("bitmap_particles_v7", []).append(ob)
    return ob


def update(R, t):
    """Bend the real flame mask from absolute bake time; never accumulate motion.

    Call once after the existing particle pose update. Current scene scale
    modulation remains intact. This adds no image nodes, cards, or random time
    state, and consecutive jobs reproduce the same local frame exactly.
    """
    for ob, base, phase in R.STATE.get("bitmap_flames_v7", []):
        for vertex, (x, y, z) in zip(ob.data.vertices, base):
            height = max(0.0, min(1.0, (y + .88) / 1.76))
            bend = .13 * height * height * math.sin(float(t) * 11 + phase + height * 2.4)
            vertex.co = (x + bend, y, z)
        ob.data.update()
