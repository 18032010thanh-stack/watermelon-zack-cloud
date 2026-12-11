"""Rounded, translucent surge-front VFX for the existing absolute flow track.

Only two mesh draws are added: one closed rolling water volume and one batch
of six small foam lobes.  There is no full-width white ribbon, billboard,
subdivision modifier, simulation, external asset or scene-update dependency.
The author renderer and the connected outlet/channel are untouched.
"""
import math


HALF_WIDTH = 9.2
HEIGHT = 2.2
X_SLICES = 41
PROFILE_SAMPLES = 4

# Closed yz contour, from the back foot over the crest, around its curling
# nose and down the inner shoulder. A periodic cubic B-spline rounds every
# control point; the front has a curved undercut instead of an eight-sided lip.
_PROFILE_CONTROLS = (
    (1.70, .025), (1.45, .60), (.85, 1.25), (.20, 1.90),
    (-.45, 2.25), (-1.07, 2.18), (-1.55, 1.85), (-1.67, 1.33),
    (-1.35, 1.02), (-.96, 1.12), (-.88, 1.49), (-.55, 1.54),
    (-.36, 1.18), (-.61, .62), (-1.25, .08), (0.0, .025),
)


def _profile():
    points = []
    count = len(_PROFILE_CONTROLS)
    for i in range(count):
        controls = [_PROFILE_CONTROLS[(i + j - 1) % count] for j in range(4)]
        for j in range(PROFILE_SAMPLES):
            t = j / PROFILE_SAMPLES
            weights = ((1-t)**3, 3*t**3-6*t*t+4,
                       -3*t**3+3*t*t+3*t+1, t**3)
            points.append(tuple(sum(weights[k]*controls[k][axis]
                                    for k in range(4))/6 for axis in (0, 1)))
    low = min(p[1] for p in points)
    high = max(p[1] for p in points)
    return [(y, (z-low)*HEIGHT/(high-low)) for y, z in points]


def _shape(x):
    # Three broad swells rather than many short sawteeth. The footprint closes
    # to rounded endpoints at +/-9.2, so there is no vertical end-cap wall.
    edge = max(0.0, 1.0-(x/HALF_WIDTH)**2)**.25
    peaks = sum(math.exp(-((x-c)/1.95)**2) for c in (-5.7, 0.0, 5.7))
    height = edge*(.61+.39*peaks)
    width = .70+.30*height
    shift = .24*math.sin(x*.52)+.10*math.cos(x*.91)
    return height, width, shift


def surge_geometry():
    """Pure geometry builder, also used by the no-render audit."""
    profile = _profile()
    pcount = len(profile)
    xs = [-HALF_WIDTH*math.cos(math.pi*i/(X_SLICES-1))
          for i in range(X_SLICES)]
    height_norm = max(_shape(x)[0] for x in xs)
    verts = [(-HALF_WIDTH, 0.0, .015)]
    for x in xs[1:-1]:
        height, width, shift = _shape(x)
        for y, z in profile:
            # The small foot remains embedded in the connected flow at z~0.
            verts.append((x, y*width+shift, .015+z*height/height_norm))
    end = len(verts)
    verts.append((HALF_WIDTH, 0.0, .015))
    faces = []
    for j in range(pcount):
        faces.append((0, 1+(j+1) % pcount, 1+j))
    for i in range(X_SLICES-3):
        a = 1+i*pcount
        for j in range(pcount):
            b = a+(j+1) % pcount
            faces.append((a+j, b, b+pcount, a+j+pcount))
    a = 1+(X_SLICES-3)*pcount
    for j in range(pcount):
        faces.append((a+j, a+(j+1) % pcount, end))
    # Normalize the crest's complete height to the update contract's 2.2.
    scale = HEIGHT/max(v[2] for v in verts)
    verts = [(x, y, z*scale) for x, y, z in verts]
    return verts, faces


def _ellipsoid(verts, faces, center, radii, lean):
    """Append one softly rounded foam pocket to a shared, low-cost mesh."""
    segments, rings = 16, 6
    base = len(verts)
    cx, cy, cz = center
    rx, ry, rz = radii
    cosine, sine = math.cos(lean), math.sin(lean)

    def point(x, y, z):
        return (cx+x, cy+y*cosine-z*sine, cz+y*sine+z*cosine)

    verts.append(point(0, 0, -rz))
    for j in range(1, rings):
        latitude = -math.pi/2+math.pi*j/rings
        for k in range(segments):
            theta = 2*math.pi*k/segments
            verts.append(point(rx*math.cos(latitude)*math.cos(theta),
                               ry*math.cos(latitude)*math.sin(theta),
                               rz*math.sin(latitude)))
    top = len(verts)
    verts.append(point(0, 0, rz))
    for k in range(segments):
        faces.append((base, base+1+(k+1) % segments, base+1+k))
    for j in range(rings-2):
        a = base+1+j*segments
        for k in range(segments):
            b = a+(k+1) % segments
            faces.append((a+k, b, b+segments, a+k+segments))
    a = base+1+(rings-2)*segments
    for k in range(segments):
        faces.append((a+k, a+(k+1) % segments, top))


def foam_geometry():
    verts, faces = [], []
    height_norm = max(_shape(-HALF_WIDTH*math.cos(math.pi*i/(X_SLICES-1)))[0]
                      for i in range(X_SLICES))
    for index, center in enumerate((-5.7, 0.0, 5.7)):
        for side in (0, 1):
            x = center+(.57 if side else -.16)
            height, width, shift = _shape(x)
            height /= height_norm
            # Embed each pocket partway into the front outer roll. Small,
            # separated pairs read as aerated curls, never a continuous stripe.
            y = (-1.23 if side == 0 else -1.51)*width+shift
            z = (1.86 if side == 0 else 1.52)*height
            _ellipsoid(verts, faces, (x, y, z),
                       ((.86, .36, .22*height) if side == 0
                        else (.59, .28, .21*height)),
                       -.24 if (index+side) % 2 else .18)
    return verts, faces


def _translucent_copy(source, name, alpha, transmission, roughness):
    material = source.copy()
    material.name = name
    bs = material.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Alpha'].default_value = alpha
        bs.inputs['Roughness'].default_value = roughness
        bs.inputs['Metallic'].default_value = 0.0
        if 'Transmission Weight' in bs.inputs:
            bs.inputs['Transmission Weight'].default_value = transmission
        if 'Coat Weight' in bs.inputs:
            bs.inputs['Coat Weight'].default_value = .18
        if 'IOR' in bs.inputs:
            bs.inputs['IOR'].default_value = 1.333
    # Dithered transparency avoids a stack of large sorted BLENDED surfaces.
    try:
        material.surface_render_method = 'DITHERED'
    except (AttributeError, TypeError):
        try:
            material.blend_method = 'HASHED'
        except (AttributeError, TypeError):
            pass
    return material


def build_surge(R, flowroot, water, foamma):
    """Return the front root; repair_climax.update keeps absolute ownership.

    Basis: X[-9.2,9.2], height2.2, base close to0, local forward=-Y.
    Existing update may set location and scale=(half/9.2,1,height_factor).
    """
    crest = R.empty('wave_front', parent=flowroot)
    R.STATE['wave_front'] = crest
    watermat = _translucent_copy(water, 'r01_surge_rounded_water_v7', .74, .32, .13)
    # Large, low-contrast surface variation allows the rolled silhouette to
    # dominate instead of turning the crest into a noisy blue wall.
    for node in watermat.node_tree.nodes:
        if node.type == 'TEX_NOISE':
            node.inputs['Scale'].default_value = .58
            node.inputs['Detail'].default_value = 2.0
        elif node.type == 'BUMP':
            node.inputs['Strength'].default_value = .06
            node.inputs['Distance'].default_value = .025
    foammat = _translucent_copy(foamma, 'r01_surge_soft_foam_v7', .46, .18, .28)
    waterverts, waterfaces = surge_geometry()
    foamverts, foamfaces = foam_geometry()
    wave = R.mesh('rounded_surge_volume_v7', waterverts, waterfaces, watermat, parent=crest)
    foam = R.mesh('rounded_surge_foam_lobes_v7', foamverts, foamfaces, foammat, parent=crest)
    for ob in (wave, foam):
        for face in ob.data.polygons:
            face.use_smooth = True
    foam.visible_shadow = False
    crest['v7_surge_kind'] = 'closed rounded roll plus six translucent foam pockets'
    crest['v7_surge_basis_width'] = HALF_WIDTH*2
    crest['v7_surge_basis_height'] = HEIGHT
    crest['v7_surge_draw_meshes'] = 2
    crest['v7_surge_no_full_width_foam_ribbon'] = True
    return crest
