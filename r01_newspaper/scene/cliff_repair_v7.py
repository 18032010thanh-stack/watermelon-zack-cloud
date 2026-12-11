"""Shot-specific rocky descent using the existing cliff's visual vocabulary.

This is terrain architecture, not a furniture/prop replacement. It leaves the
shared dam/outlet and every other shot unchanged.
"""
import math
import random
import bpy


# For full_story.hero_looks_down only.  The root-owned story builder applies
# these values when it rebakes F4099; this module never moves the camera/actor.
HERO_POSITION = (-11.0, -1.25, 18.05)
HERO_YAW = 205.0
CAMERA_START = ((-8.147326733, -7.367577562, 8.0),
                (-10.964781812, -1.325525649, 38.0), 40.0)
CAMERA_END = ((-8.041672168, -7.594154509, 7.8),
              (-10.953042415, -1.350700866, 37.8), 40.0)
HERO_INITIAL_POSE = {'root.yaw': 205.0}


def _front_edge(x):
    return -3.55 + .14*math.sin(x*1.15) + .07*math.sin(x*3.4)


def _descent_run(x):
    # The visible rightward view needs a broad downhill face.  Keep the far
    # western return compact so it does not bury the stage behind this lens.
    u = max(0.0, min(1.0, (x+20.0)/8.0))
    return 7.0 + 7.0*u*u*(3.0-2.0*u)


def build_look_down_cliff(R):
    if R.STATE.get('proof') != 'story':
        return None
    if R.STATE.get('look_down_cliff_v7'):
        return R.STATE['look_down_cliff_v7']
    from dam_surface_v7 import rock_material,surface_uv,rock_chunk
    rock=rock_material(R).copy();rock.name='lookdown_acquired_rock_v7'
    nt = rock.node_tree
    bs = nt.nodes.get('Principled BSDF')
    source=bs.inputs['Base Color'].links[0].from_socket
    color=nt.nodes.new('ShaderNodeHueSaturation')
    color.inputs['Saturation'].default_value=.35
    color.inputs['Value'].default_value=1.18
    nt.links.new(source,color.inputs['Color']);nt.links.new(color.outputs['Color'],bs.inputs['Base Color'])

    # At the former seven-stud run the view vector nearly followed the face;
    # the entire eighteen-stud drop collapsed to a thin line in the image.
    # A continuous 14-stud run (about52deg) in the visible region projects between
    # the close mossy lip and the distant valley, rather than exposing stage.
    nx, nz = 61, 31
    vertices, faces = [], []
    rng = random.Random(409907)
    for j in range(nz):
        h = j/(nz-1)
        z0 = -.05 + 18.05*h
        for i in range(nx):
            x = -35 + 60*i/(nx-1)
            edge = math.sin(math.pi*h)
            seam = .60*math.sin(x*1.9+math.floor(h*11)*.8)
            chip = rng.uniform(-.30, .30)*edge
            y = _front_edge(x) - (1-h)*_descent_run(x) + edge*(seam+chip)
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
    surface_uv(wall,8)
    # Keep fractures readable instead of smoothing the whole wall into domes.
    for p in wall.data.polygons:p.use_smooth=False

    # Architectural rock ledges use the same irregular squared terrain helper
    # and acquired rock PBR as the shared dam.  Their centres overlap the face.
    for i in range(40):
        h=.10+.78*(i//10)/3
        x=-30+(i%10)*5.5+rng.uniform(-.65,.65)
        z=18*h+rng.uniform(-.35,.35)
        y=_front_edge(x)-(1-h)*_descent_run(x)-.05
        ob=rock_chunk(R,'look_down_embedded_rock_v7_%02d'%i,(x,y,z),
                      (rng.uniform(1.65,2.7),rng.uniform(.45,.80),
                       rng.uniform(.38,.65)),rock,40990+i)
        ob.rotation_euler=(rng.uniform(-.18,.18),rng.uniform(-.12,.12),rng.uniform(-.2,.2))
        surface_uv(ob,8,(i*.113,i*.271))

    # The source looks across a grass-covered lip, without an iron railing
    # passing across the boy's torso. Only this lens omits the front crest rail.
    for ob in bpy.data.objects:
        if ob.name.startswith(('railing','rail_post','post_cap')) and abs(ob.location.y-.3)<.22:
            ob.hide_render=True
    # Continue the same real rock into the crest.  The central support patch
    # beneath both feet is flat at18.05; the perimeter has a rocky outline.
    crest=rock_material(R).copy();crest.name='lookdown_mossy_crest_v7'
    cv,cf=[],[];ny=9
    for j in range(ny):
        u=j/(ny-1)
        for i in range(nx):
            x=-35+60*i/(nx-1)
            y=_front_edge(x)*(1-u)+1.2*u
            supported=(-13.1<=x<=-8.9 and -2.8<=y<=.25)
            z=18.05 if supported else 18.05+.07*math.sin(x*2.7+y*2.1)*math.sin(math.pi*u)
            if j==0:z=18.0
            cv.append((x,y,z))
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i;cf.extend([(a,a+1,a+nx+1),(a,a+nx+1,a+nx)])
    lip=R.mesh('look_down_mossy_crest_v7',cv,cf,crest)
    surface_uv(lip,7.5)
    # Low ridges flank the boy without entering his two-foot support patch.
    for i,(x,y) in enumerate(((-14.6,-1.4),(-7.5,-1.1),(-13.8,-3.25),(-7.9,-3.5))):
        rock_chunk(R,'look_down_crest_edge_v7_%02d'%i,(x,y,17.80),
                   (1.15,1.15,.42),crest,41100+i)

    # Source-visible distant ground is a path between grassy verges. Preserve
    # the actual festival paving as the path and add only thin terrain cover
    # beside it, beyond the toe of this shot-specific descent.
    grass=R.noise('lookdown_valley_grass_v7','#427734','#85a64d',2.6,.93,.10)
    direction=(math.sin(math.radians(25)),-math.cos(math.radians(25)))
    side=(math.cos(math.radians(25)),math.sin(math.radians(25)))
    for index,(a,b) in enumerate(((-25,-2.4),(2.4,25))):
        gv=[]
        for distance,lateral in ((17,a),(17,b),(65,b),(65,a)):
            gv.append((-11+direction[0]*distance+side[0]*lateral,
                       -1.25+direction[1]*distance+side[1]*lateral,.025))
        R.mesh('look_down_far_grass_v7_%02d'%index,gv,[(3,2,1,0)],grass)
    R.STATE['look_down_cliff_v7']=wall
    return wall
