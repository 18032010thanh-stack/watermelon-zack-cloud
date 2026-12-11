"""Shot-specific rocky descent using the existing cliff's visual vocabulary.

This is terrain architecture, not a furniture/prop replacement. It leaves the
shared dam/outlet and every other shot unchanged.
"""
import math
import random
import bpy


def build_look_down_cliff(R):
    rock = R.noise('lookdown_layered_rock_v7', '#505763', '#a8adb2', 15, .95, .40)
    nt = rock.node_tree
    bs = nt.nodes.get('Principled BSDF')
    fine = nt.nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 96
    fine.inputs['Detail'].default_value = 5
    fine.inputs['Roughness'].default_value = .78
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .28
    bump.inputs['Distance'].default_value = .075
    nt.links.new(fine.outputs['Fac'], bump.inputs['Height'])
    if bs.inputs['Normal'].is_linked:
        nt.links.new(bs.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])

    # A tall escarpment replaces the three broad dome-shaped apron pieces.
    # The top is at the real crest; the base meets the valley at z=-.05.
    nx, nz = 43, 31
    vertices, faces = [], []
    rng = random.Random(409907)
    for j in range(nz):
        h = j/(nz-1)
        z0 = -.05 + 18.05*h
        for i in range(nx):
            x = -29 + 36*i/(nx-1)
            edge = math.sin(math.pi*h)
            seam = .44*math.sin(x*1.9+math.floor(h*11)*.8)
            chip = rng.uniform(-.23, .23)*edge
            y = -3.55 - (1-h)*7.0 + edge*(seam+chip)
            z = z0 + edge*(.32*math.sin(x*2.2+h*35)+rng.uniform(-.13,.13))
            vertices.append((x,y,z))
    for j in range(nz-1):
        for i in range(nx-1):
            a=j*nx+i
            if (i+j)%2:
                faces.extend([(a,a+1,a+nx),(a+1,a+nx+1,a+nx)])
            else:
                faces.extend([(a,a+1,a+nx+1),(a,a+nx+1,a+nx)])
    wall=R.mesh('look_down_steep_layered_cliff_v7',vertices,faces,rock)
    # Keep fractures readable instead of smoothing the whole wall into domes.
    for p in wall.data.polygons:p.use_smooth=False

    # Reuse the existing set rock mesh for irregular ledges embedded into the
    # continuous wall. Each overlaps the face instead of leaving floating rocks.
    source=next(o for o in bpy.data.objects if o.name.startswith('near_rock_wall'))
    for i in range(32):
        h=.10+.78*(i//8)/3
        x=-27+(i%8)*4.6+rng.uniform(-.65,.65)
        z=18*h+rng.uniform(-.35,.35)
        y=-3.55-(1-h)*7-.05
        ob=source.copy();ob.data=source.data.copy()
        ob.name='look_down_embedded_rock_v7_%02d'%i
        ob.location=(x,y,z)
        ob.rotation_euler=(rng.uniform(-.18,.18),rng.uniform(-.12,.12),rng.uniform(-.2,.2))
        ob.scale=(rng.uniform(1.8,3.0),rng.uniform(.60,1.15),rng.uniform(.45,.95))
        ob.data.materials.clear();ob.data.materials.append(rock)
        bpy.context.collection.objects.link(ob)

    # The source looks across a grass-covered lip, without an iron railing
    # passing across the boy's torso. Only this lens omits the front crest rail.
    for ob in bpy.data.objects:
        if ob.name.startswith(('railing','rail_post','post_cap')) and abs(ob.location.y-.3)<.22:
            ob.hide_render=True
    grass=R.noise('lookdown_crest_grass_v7','#4b7732','#98ae57',8,.92,.18)
    R.box('look_down_grass_lip_v7',(-11,-1.25,17.97),(36,4.6,.16),grass,bevel=.06)
    return wall
