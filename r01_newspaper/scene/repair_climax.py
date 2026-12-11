"""Approved R01 preview repair: real outlet, open wheel and connected water.

The author renderer remains untouched. All state controls are shared by the
short proof and the full-film adapter; architectural/furniture dressing reuses
the imported asset catalogue. Dam, sluice, spillway and stage are story props.
"""
import math
import random
import bpy
from mathutils import Vector, Euler

STAGE_CENTER = (-19.0, -27.0)
STAGE_TOP = 2.0
WHEEL_CENTER = (-12.0, 4.7, 21.2)
FLOW_START = (0.0, -1.0, 0.0)
FLOW_LENGTH = 49.0


def flow_point(u, v=0.0, t=0.0):
    """Local water top, from the actual sill to the festival centre aisle."""
    spread=max(0,min(1,(u-.67)/.17));spread=spread*spread*(3-2*spread)
    half = 3.2 + 7.7 * (u ** .72) + 16.0*spread
    z = .42 + 5.05 * max(0.0, 1.0-u/.36) ** 1.35
    z += .085 * math.sin(u*39+v*5+t*3) + .045*math.sin(u*81-v*8+t*5)
    z += .025*math.sin(u*151+v*19-t*8)
    return (v*half, -FLOW_LENGTH*u, z)


def stage_wash_point(u,v,layer=0):
    # The thrown torch and burning curtain are on the source's left side.
    # Raise the wash before it crosses the actual right edge of the platform,
    # carry it across the boards, then settle onto the left curtain's foot.
    lift=max(0,min(1,u/.15));lift=lift*lift*(3-2*lift)
    return (-7.6-17.6*u,-31.4+3.8*u+v*(.7+.45*u),
            .6+1.5*lift+1.6*math.sin(math.pi*u)-layer*.24)


def build(R):
    from dam_surface_v7 import rock_material,rust_material,rock_chunk,surface_uv,festival_paving
    rock=rock_material(R)
    stone=R.brick('dam_stone','#75847a','#a9ad98','#3d4943',.28)
    grass=R.noise('bank','#486d35','#82934c',1.8,.88,.2)
    rust=rust_material(R)
    steel=R.material('valve_steel','#4b5953',.35)
    # Separate the rushing-water look from the pool's material. The source
    # shows pale translucent blue, not a dark metallic turquoise sheet.
    water=R.noise('climax_water_v7','#479eb7','#b2e3e9',1.5,.16,.16)
    wb=water.node_tree.nodes['Principled BSDF']
    wb.inputs['Metallic'].default_value=.025
    if 'Coat Weight' in wb.inputs:wb.inputs['Coat Weight'].default_value=.24
    if 'Transmission Weight' in wb.inputs:wb.inputs['Transmission Weight'].default_value=.14
    proof_only=R.STATE.get('proof')=='climax'
    # The proof's aerial and stage lenses see beyond the old x=-80 bank edge.
    # Keep story adapters unchanged; their shot-specific dressing is separate.
    R.box('valley',(0,-27,-1.1),(800,900,2) if proof_only else (160,180,2),grass)
    if proof_only:
        # Continue the western valley with slopes, exposed rock and imported
        # bushes, rather than replacing the void with an empty flat field.
        banks=[(-72,-8,-10,36,68,28),(-104,54,-9,44,50,31)]
        for i,(x,y,z,rx,ry,rz) in enumerate(banks):
            R.sphere('proof_west_bank_'+str(i),(x,y,z),(rx,ry,rz),grass,sub=3)
        for i,(x,y,z,rx,ry,rz) in enumerate([(-75,20,10,15,22,18),(-98,55,13,18,24,19),(-103,-27,7,17,22,17)]):
            ob=R.sphere('proof_west_rock_'+str(i),(x,y,z),(rx,ry,rz),rock,sub=2)
            for face in ob.data.polygons:face.use_smooth=False
        for i,(x,y) in enumerate([(-57,-18),(-66,3),(-85,10),(-52,15),(-72,35),(-92,46),(-110,60),(-92,-25)]):
            heights=[z+rz*math.sqrt(max(0,1-((x-cx)/rx)**2-((y-cy)/ry)**2))
                     for cx,cy,z,rx,ry,rz in banks]
            R.place('5003870763',(x,y,max(-.1,max(heights))-.65),scale=1.05+(i%3)*.12,yaw=i*37)

    # The central aperture and two smaller source-visible side apertures are
    # real openings through the entire dam, with independent moving gates.
    from side_outlets_v7 import build_wall as build_side_wall
    build_side_wall(R,rock,rust,steel,rock_chunk)
    R.box('dam_outlet_header',(0,3,14.7),(9,7,6.6),rock,bevel=.12)
    R.box('dam_outlet_sill',(0,3,2.2),(9,7,4.4),rock,bevel=.12)
    rng=random.Random(814)
    for col,x in enumerate((-20.1,-15.9,-11.7,-7.6,7.6,11.7,15.9,20.1)):
        for row,(z,rz) in enumerate(((2.1,2.15),(6.35,2.22),(10.65,2.25),(15.05,2.95))):
            if row in (1,2) and abs(x) in (11.7,15.9):continue
            ob=rock_chunk(R,'dam_facing_fractured_rock',
                          (x+rng.uniform(-.15,.15),-.48-rng.uniform(0,.18),z+rng.uniform(-.13,.13)),
                          (2.12,.78+rng.uniform(-.08,.1),rz),rock,col*11+row)
            ob.rotation_euler.y=rng.uniform(-.055,.055)
    for i,x in enumerate((-3.02,0,3.02)):
        rock_chunk(R,'outlet_header_fractured_rock',(x,-.48,14.88),(1.53,.8,3.18),rock,92+i)
        rock_chunk(R,'outlet_sill_fractured_rock',(x,-.48,2.15),(1.53,.8,2.2),rock,102+i)
    R.box('outlet_tunnel_floor',(0,4,4.45),(8.9,12,.2),rock,bevel=.04)
    R.box('tunnel_rear_shadow',(0,9.05,8),(8.8,.08,7.2),R.material('tunnel_dark','#111d20'),bevel=0)
    R.box('dam_walkway',(0,4,17.85),(46,8,.5),R.noise('damtop','#697c53','#adb37c',4,.84,.15))
    R.box('crest_observation_ledge',(-5.5,-1.3,17.75),(5,2.8,.5),stone,bevel=.10)
    R.box('reservoir',(0,29,16.4),(98,49,.38),water,bevel=0)
    # Layered cliffs give the close wheel view a lake and mountain horizon.
    for i in range(13):
        rng=random.Random(700+i);x=-66+i*11
        ob=R.sphere('far_cliff',(x,49+rng.uniform(-3,6),24+rng.uniform(-2,6)),
                 (14,16,22+rng.uniform(0,12)),rock,sub=2)
        for face in ob.data.polygons:face.use_smooth=False
    for i,x in enumerate((-48,-35,-27,27,35,48)):
        ob=R.sphere('near_rock_wall',(x,6+(i%2)*7,13),(9,15,21),rock,sub=2)
        for face in ob.data.polygons:face.use_smooth=False
        R.sphere('cliff_grass_cap',(x,9+(i%2)*7,29),(8,12,2.0),grass,sub=2)
    for x in (-25,25):
        R.sphere('spillway_bank',(x,-9,1.6),(7,10,3),rock,sub=2)
    # Visible shallow channel supports the downhill sheet of water.
    bed=[];faces=[];nx,nz=13,31
    for j in range(nz):
        u=j/(nz-1)*.38
        for i in range(nx):
            v=-1.12+2.24*i/(nx-1);p=flow_point(u,v)
            ridge=.18*math.sin(v*8+u*37)+.12*math.sin(v*21-u*52)
            bed.append((p[0],p[1]-1,p[2]-.72+ridge))
    for j in range(nz-1):
        for i in range(nx-1):
            a=j*nx+i;faces.extend([(a,a+1,a+nx+1),(a,a+nx+1,a+nx)])
    R.mesh('spillway_stone_channel',bed,faces,rock)
    R.rail(-22,22,.3,18);R.rail(-22,22,8,18)
    for x in (-16,15):R.place('15077974482',(x,5,18),scale=.48)
    gate=R.box('sluice_gate',(0,-1.42,8.0),(7.8,.45,7.2),rust,bevel=.09)
    for x in (-4.8,4.8):R.box('gate_guides',(x,-1.4,11.9),(.16,.33,15.2),steel)
    for x in (-3.9,3.9):
        for z in (5.1,7.9,10.9):R.sphere('gate_rivet',(x,-.28,z-8.0),(.12,.075,.12),steel,gate,sub=1)
    R.STATE['gate']=gate
    for x,z,sx,sz in [(-4.2,5.4,.65,1.0),(4.15,6.6,.72,1.2),(-4.2,9.8,.7,1.0),(3.9,10.6,.7,.9)]:
        R.box('outlet_bonded_jamb',(-4.95 if x<0 else 4.95,.2,z),(1.05,2.3,sz*2),rock,bevel=.22)
    # Irregular rock around the opening gives a real uneven contour. Keep
    # the clear water aperture and gate's travel path physically open.
    for side in (-1,1):
        for i,z in enumerate((5.35,7.55,9.8)):
            ob=rock_chunk(R,'outlet_rock_edge',(side*5.50,-.34,z),(.82,.90,1.25),rock,131+i+(side+1)*7)
            ob.rotation_euler.y=side*(.10+i*.03)
    for x,z in ((-2.8,11.58),(0,11.95),(2.8,11.58)):
        rock_chunk(R,'outlet_rock_arch',(x,-.24,z),(1.4,.85,.62),rock,156+int(x*2))
    # Irregular lower edge of the real header: the source mouth has a rough
    # arched rock silhouette beneath its raised gate, not a square lintel.
    edge=[(-4.5,7.1),(-3.7,8.0),(-2.6,8.15),(-1.6,8.95),(-.4,9.30),
          (.8,8.75),(2.0,8.95),(3.65,8.30),(4.5,7.15)]
    av=[];af=[]
    for y in (-.48,6.50):
        for x,z in edge:av.extend([(x,y,z),(x,y,11.50)])
    count=2*len(edge)
    for j in range(len(edge)-1):
        a=2*j;b=count+a
        af.extend([(a,a+2,a+3,a+1),(b+1,b+3,b+2,b),
                   (a,b,b+2,a+2),(a+1,a+3,b+3,b+1)])
    af.extend([(0,1,count+1,count),(count-2,2*count-2,2*count-1,count-1)])
    R.mesh('outlet_rock_arch_lower_header_v7',av,af,rock)
    for side in (-1,1):
        rock_chunk(R,'outlet_rock_arch_lower_jamb_v7',(side*4.12,-.50,6.45),
                   (.80,.88,1.95),rock,183+side)
    # Pressure water sits within the real outlet, behind the narrow gate seams.
    # This lets the source's close inspection reveal a water barrier before it opens.
    R.STATE['pressure_seams']=[R.box('reservoir_pressure_seam',(x,-.98,8.0),(.35,.38,6.85),water,bevel=.02)
                               for x in (-4.15,4.15)]
    wheel=R.empty('valve_wheel',WHEEL_CENTER);R.STATE['wheel']=wheel
    R.torus('open_valve_rim',(0,0,0),3.2,.23,rust,wheel)
    R.cyl('valve_hub',(0,0,0),.47,.68,rust,wheel,rot=(90,0,0))
    for a in (0,60,120):
        o=R.box('open_valve_spoke',(0,0,0),(.20,.24,6.16),rust,parent=wheel)
        o.rotation_euler[1]=math.radians(a)
    R.cyl('valve_axle',(-12,5.3,21.2),.20,1.3,steel,rot=(90,0,0))
    # Small bearing only: former radius3.1 backplate obscured every spoke.
    R.cyl('valve_bearing',(-12,6.0,21.2),.58,.45,steel,rot=(90,0,0))
    R.box('valve_pedestal',(-12,6.1,19.45),(1.25,1.4,2.9),steel)
    from wheel_view_v7 import add_backplate
    add_backplate(R,rust)

    for ob in bpy.data.objects:
        if ob.type!='MESH':continue
        if rock in list(ob.data.materials) and not ob.data.uv_layers.get('R01_surface_uv_v7'):
            surface_uv(ob,8)
        elif rust in list(ob.data.materials):surface_uv(ob,6)

    dry=festival_paving(R)
    cobble=R.box('festival_cobble',(0,-40,-.12),(69,54,.24),dry)
    surface_uv(cobble,6.0)
    b=dry.node_tree.nodes['Principled BSDF'];nt=dry.node_tree
    original=b.inputs['Base Color'].links[0].from_socket
    wet=nt.nodes.new('ShaderNodeMixRGB');wet.name='R01_WET_STATE';wet.blend_type='MULTIPLY'
    wet.inputs[0].default_value=0;wet.inputs[2].default_value=(.48,.67,.72,1)
    nt.links.new(original,wet.inputs[1]);nt.links.new(wet.outputs[0],b.inputs['Base Color'])
    rough=nt.nodes.new('ShaderNodeMath');rough.name='R01_WET_ROUGHNESS_V7';rough.operation='MULTIPLY'
    nt.links.new(b.inputs['Roughness'].links[0].from_socket,rough.inputs[0])
    rough.inputs[1].default_value=1.0
    nt.links.new(rough.outputs[0],b.inputs['Roughness'])
    R.STATE['wet_controls']=(wet,b)
    R.STATE['wet_roughness_v7']=rough
    R.STATE['festival_ground']=cobble
    R.STATE['stage_center']=STAGE_CENTER
    sx,sy=STAGE_CENTER
    timber=R.wood('stagewood','#6d432d','#a96e44')
    for node in timber.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='MULTIPLY':
            node.inputs[1].default_value=(4,.13,4)
    R.box('stage',(sx,sy,1),(17,12,2),timber)
    for j in range(17):
        R.box('stage_floor_board',(sx-8+j,sy,2.015),(.965,11.96,.06),timber,bevel=.018)
    R.box('stage_front_step',(sx,sy-6.8,.52),(9,1.6,1.04),timber,bevel=.04)
    from stage_structure_v7 import build as build_open_stage
    stage_back=build_open_stage(R,sx,sy,timber,steel)
    # The source has hanging cloth, not a featureless solid rectangular slab.
    # These folds retain the same curtain footprint and ignition coordinates.
    for x in (sx-6.1,sx+6.1):
        cv=[];cf=[];nx,nz=41,9
        for j in range(nz):
            v=j/(nz-1)
            for i in range(nx):
                u=i/(nx-1);fold=math.cos(u*math.tau*5)
                cv.append((x-1.5+3*u,sy-.3+.18*fold,2+8*v+.055*fold*(1-v)))
        for j in range(nz-1):
            for i in range(nx-1):
                a=j*nx+i;cf.append((a,a+1,a+nx+1,a+nx))
        curtain=R.mesh('stage_curtain_folds',cv,cf,R.material('curtain','#efd9ae'))
        for face in curtain.data.polygons:face.use_smooth=True
        solid=curtain.modifiers.new('cloth_thickness','SOLIDIFY');solid.thickness=.045
        R.cyl('curtain_rod',(x,sy-.3,10.16),.065,3.35,steel,rot=(0,90,0),vertices=12)
        # Physical hangers meet the roof underside; the rod must not float
        # in the open span between the four corner posts.
        for dx in (-1.48,1.48):
            R.cyl('curtain_roof_hanger',(x+dx,sy-.3,10.61),.055,.95,steel,vertices=12)
    R.STATE['wet_stage_controls']=[]
    for ma in (timber,stage_back,R.material('curtain','#efd9ae')):
        nt=ma.node_tree;bs=nt.nodes['Principled BSDF'];mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=0;mix.inputs[2].default_value=(.55,.66,.73,1)
        if bs.inputs['Base Color'].is_linked:nt.links.new(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
        else:mix.inputs[1].default_value=bs.inputs['Base Color'].default_value
        nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        R.STATE['wet_stage_controls'].append((mix,bs,float(bs.inputs['Roughness'].default_value)))
    if R.STATE.get('proof')=='climax':
        from imported_props_v7 import torch as imported_torch
        fallen=imported_torch(R,name='fallen_torch_imported')
        fallen.rotation_euler.y=-math.pi/2;fallen.location=(-23.2,-27.55,2.19)
    # Banner is behind the performer/torch flight envelope, not in front of it.
    R.sign('sign_festival_today.png',(sx,sy-.08,12.95),6.5,3.70)
    from stage_assets_v7 import spotlight,folding_chair
    for i,dx in enumerate((-6.5,-2.2,2.2,6.5)):
        spotlight(R,'stage_spotlight_%d_v7'%i,(sx+dx,sy-5.65,2.04),height=2.4)
    for y in (-38,-53):
        height=18.0 if y==-53 else 15.8
        R.pennants(-31,31,y,height)
        for x in (-31,31):R.place('15077974482',(x,y,0),scale=.65*height/13.2)
    stalls=[(-25,-46),(20,-33),(23,-46)]
    for i,(x,y) in enumerate(stalls):
        # Existing wooden table asset is the counter, with story tent canopy.
        table=R.glb_asset('table_creativetrio.glb',(x,y,0),3.1 if i==1 else 2.8)
        if i==1:
            cloth=R.noise('pie_counter_cloth','#9e313b','#c84b51',18,.84,.06)
            for ob in table.children_recursive:
                if ob.type=='MESH':
                    ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(cloth)
            # Small real pies dress the remaining side of the real counter.
            from full_sets import asset as story_asset
            for dx in (-2.4,-1.25):
                pastry=story_asset('pie_kenney.glb',.18)
                pastry.location=(x+dx,y-1.05,3.13)
        R.box('festival_canopy',(x,y,8.5 if i==1 else 6),(8.5,7,.36),R.material('canopy%d'%i,['#bb414e','#47829a','#b6a44d'][i]),rot=(9,0,0))
        for dx in (-3.5,3.5):
            for dy in (-2.6,2.6):R.cyl('canopy_pole',(x+dx,y+dy,4.25 if i==1 else 3),.09,8.5 if i==1 else 6,steel,vertices=12)
        R.place('14281230139',(x-.7,y,2.82),scale=.65)

    # The wide fire beat needs visible fuel. Reuse the acquired wooden chair
    # and approved newspaper graphics, keeping the elephant aisle unobstructed.
    R.STATE['festival_fuel_controls']=[]
    def fuel_materials(root,charred=True):
        for ob in [root]+list(root.children_recursive):
            if ob.type!='MESH':continue
            ob.data=ob.data.copy();sources=list(ob.data.materials);ob.data.materials.clear()
            for source in sources:
                ma=source.copy();ma.name=source.name+'_festival_fuel';ob.data.materials.append(ma)
                if not ma.use_nodes:continue
                for bs in [n for n in ma.node_tree.nodes if n.type=='BSDF_PRINCIPLED']:
                    nt=ma.node_tree;mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
                    mix.inputs[0].default_value=0;mix.inputs[2].default_value=(.10,.085,.065,1)
                    if bs.inputs['Base Color'].is_linked:nt.links.new(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
                    else:mix.inputs[1].default_value=bs.inputs['Base Color'].default_value
                    nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
                    R.STATE['festival_fuel_controls'].append((mix,bs,float(bs.inputs['Roughness'].default_value),charred))
    for i,x in enumerate((-3.2,3.2)):
        chair=folding_chair(R,'festival_folding_fuel_%d_v7'%i,height=3.3)
        chair.location=(x,-52.5,0);chair.rotation_euler=(math.radians(18 if i else -12),0,math.radians(25 if i else -20))
        bpy.context.view_layer.update()
        floor=min((ob.matrix_world@Vector(c)).z for ob in chair.children_recursive if ob.type=='MESH' for c in ob.bound_box)
        chair.location.z+=.02-floor;fuel_materials(chair)
    chairs=[];support_points=None
    for row in range(3):
        for col in range(5):
            x=sx+(col-2)*2.4;y=-36-row*3.2
            chair=folding_chair(R,'stage_audience_chair_%d_%d_v7'%(row,col),
                                (x,y,.03),height=3.6,yaw=180)
            fuel_materials(chair,False)
            bpy.context.view_layer.update()
            if support_points is None:
                # The support hull is derived from the imported vertices;
                # it is only a calculation aid and is never rendered.
                import bmesh
                inv=chair.matrix_world.inverted();bm=bmesh.new()
                for ob in chair.children_recursive:
                    if ob.type=='MESH':
                        for vertex in ob.data.vertices:bm.verts.new(inv@ob.matrix_world@vertex.co)
                bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
                support_points=[v.co.copy() for v in {v for face in bm.faces for v in face.verts}]
                bm.free()
                if not support_points:raise RuntimeError('Acquired folding chair has no support hull')
            chairs.append((chair,(x,y),row*5+col,support_points))
    R.STATE['stage_chairs_v7']=chairs
    for x in (-4.8,4.8):
        for i in range(3):
            page=R.sign('news_hero_headline.png',(x+(i-1)*.32,-43+(i-1)*.27,.025+i*.014),2.5,1.85)
            page.rotation_euler=(math.radians(-90),0,math.radians(-16+i*18))
            fuel_materials(page)
    for i,(x,y) in enumerate([(-34,-15),(34,-16),(-36,-41),(36,-44),(-24,-66),(25,-66)]):
        R.tree(x,y,scale=1.5,seed=75+i);R.place('15077974482',(x*.9,y,0),scale=.47)
    for x in (-17,17):R.place('14874085291',(x,-59,0),scale=.8,yaw=180)
    for x,y,yaw in [(-45,-58,30),(46,-63,180),(-46,-84,15),(44,-88,195)]:
        R.place('8881398029',(x,y,0),scale=.72,yaw=yaw)
    from repair_exterior_sets import town_house
    for x,y,h,yaw,tint in [(-14,-99,17,0,'#c8b8a1'),(9,-108,19,15,'#a8b6b2'),(-3,-133,20,0,'#bda9a2')]:
        town_house((x,y,0),h,yaw,tint)
    for i,(x,y) in enumerate([(-28,-89),(-3,-110),(25,-96)]):
        R.tree(x,y,scale=1.6,seed=130+i)

    flowroot=R.empty('water_flow',FLOW_START);R.STATE['flow_root']=flowroot
    # Closed 3D sheet: top, two sidewalls, floor and thick rounded surge front.
    n=81;m=25;pts=[];faces=[]
    for j in range(n):
        u=j/(n-1)
        for k in range(m):pts.append(flow_point(u,(2*k/(m-1)-1)))
    for j in range(n-1):
        for k in range(m-1):a=j*m+k;faces.append((a,a+1,a+1+m,a+m))
    base=len(pts)
    for j in range(n):
        u=j/(n-1)
        for k in range(m):
            x,y,z=flow_point(u,2*k/(m-1)-1);pts.append((x,y,max(.08,z-.62)))
    for j in range(n-1):
        for k in range(m-1):a=base+j*m+k;faces.append((a+m,a+m+1,a+1,a))
        a=j*m;bb=base+a;faces.append((a,a+m,bb+m,bb))
        a=j*m+m-1;bb=base+a;faces.append((a,bb,bb+m,a+m))
    for j in (0,n-1):
        for k in range(m-1):a=j*m+k;bb=base+a;faces.append((a,bb,bb+1,a+1))
    flowma=water.copy();flowma.name='r01_connected_flow_water'
    try:flowma.surface_render_method='BLENDED'
    except Exception:
        try:flowma.blend_method='BLEND'
        except Exception:pass
    R.STATE['flow_material']=flowma
    from side_outlets_v7 import build_flow as build_side_flow
    build_side_flow(R,flowma,rock)
    flow=R.mesh('connected_water_volume',pts,faces,flowma,parent=flowroot);R.STATE['flow']=flow;R.STATE['flow_grid']=(n,m)
    for p in flow.data.polygons:p.use_smooth=True
    # Extend the same water volume through the visible tunnel. Starting only
    # at the outside lip left a dry strip between the dark mouth and the flow.
    inletverts=[];inletfaces=[]
    for layer in range(2):
        for y in (0.0,10.3):
            for k in range(m):
                x,_,z=flow_point(0,2*k/(m-1)-1)
                inletverts.append((x,y,z if layer==0 else 4.44))
    for k in range(m-1):
        inletfaces.append((k,k+1,m+k+1,m+k))
        inletfaces.append((2*m+k,3*m+k,3*m+k+1,2*m+k+1))
        inletfaces.append((k,2*m+k,2*m+k+1,k+1))
        inletfaces.append((m+k,m+k+1,3*m+k+1,3*m+k))
    inletfaces.extend([(0,m,3*m,2*m),(m-1,3*m-1,4*m-1,2*m-1)])
    inlet=R.mesh('connected_tunnel_water',inletverts,inletfaces,flowma,parent=flowroot)
    R.STATE['inlet_water']=inlet
    foam=[];rng=random.Random(27);foamma=R.material('foam','#d9f5f0',.34,.08)
    for i in range(135):
        u=rng.random();v=rng.uniform(-.96,.96);p=flow_point(u,v)
        o=R.sphere('whitewater_foam',(p[0],p[1],p[2]+.025),(rng.uniform(.035,.11),rng.uniform(.12,.42),rng.uniform(.015,.035)),foamma,flowroot,sub=1)
        foam.append((o,u,v))
    R.STATE['foam']=foam
    from water_surge_v7 import build_surge
    crest=build_surge(R,flowroot,water,foamma)
    puddle=water.copy();puddle.name='r01_shallow_flood_water'
    pbs=puddle.node_tree.nodes['Principled BSDF'];pbs.inputs['Alpha'].default_value=.33
    try:puddle.surface_render_method='BLENDED'
    except Exception:
        try:puddle.blend_method='BLEND'
        except Exception:pass
    # Shallow plaza water has one optical top plus perimeter skirts. Its
    # submerged bottom is hidden by the opaque paving; drawing a second
    # translucent full-screen face doubled blending and muddied the stones.
    fv=[(-32.5,-26,-.11),(32.5,-26,-.11),(32.5,26,-.11),(-32.5,26,-.11),
        (-32.5,-26,.11),(32.5,-26,.11),(32.5,26,.11),(-32.5,26,.11)]
    flood=R.mesh('plaza_water',fv,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],puddle)
    flood.location=(0,-40,.18);R.STATE['flood']=flood

    # Short connected side wash clears the stage lip before reaching the fire.
    # It travels through the open side between the actual corner posts.
    washroot=R.empty('stage_side_wash');R.STATE['stage_wash']=washroot
    washma=water.copy();washma.name='r01_stage_wash_water'
    try:washma.surface_render_method='BLENDED'
    except Exception:pass
    R.STATE['stage_wash_material']=washma
    wn,wm=19,5;wv=[];wf=[]
    for layer in range(2):
        for j in range(wn):
            u=j/(wn-1)
            for k in range(wm):
                v=2*k/(wm-1)-1
                wv.append(stage_wash_point(u,v,layer))
    for j in range(wn-1):
        for k in range(wm-1):
            a=j*wm+k;wf.append((a,a+1,a+wm+1,a+wm))
            b=wn*wm+a;wf.append((b+wm,b+wm+1,b+1,b))
        for k in (0,wm-1):
            a=j*wm+k;b=wn*wm+a;wf.append((a,b,b+wm,a+wm))
    for j in (0,wn-1):
        for k in range(wm-1):a=j*wm+k;b=wn*wm+a;wf.append((a,a+1,b+1,b))
    wash=R.mesh('stage_connected_wash',wv,wf,washma,parent=washroot)
    for face in wash.data.polygons:face.use_smooth=True
    R.STATE['stage_wash_grid']=(wash,wn,wm)

    fires=[];smokes=[];steam=[];rng=random.Random(51)
    clusters=[(-25,-46),(20,-33),(23,-46),(sx-5.3,sy-.55),
              (-3.1,-52.5),(3.1,-52.5),(-4.8,-43),(4.8,-43),(-19,-36)]
    for j,(x,y) in enumerate(clusters):
        for i in range(6):
            spread=.6 if j>=4 else 2.0
            xx=x+rng.uniform(-spread,spread);yy=y+rng.uniform(-1.3,1.3)
            base=2.0 if j==3 else 2.8 if j<3 else 0.0
            h=(4.4 if j==3 else 3.8 if j<3 else 2.5)+rng.random()*.85
            o=R.particle('fire',(xx,yy,base+h*.88),(1.45 if j>=4 else 2.1,h,1))
            fires.append((o,tuple(o.location),tuple(o.scale),i+j*6))
            o=R.particle('smoke',(xx,yy,8+rng.random()*4.4),(2.8,3.8,1))
            smokes.append((o,tuple(o.location),tuple(o.scale),i+j*6))
        for i in range(3):
            o=R.particle('steam',(x+rng.uniform(-2,2),y+rng.uniform(-2,2),2+i),(1.3,1.5,1))
            steam.append((o,tuple(o.location),i+j*3))
    if proof_only:
        # Match the dense ring at the preceding full-film fire aerial. Store
        # the old scale so the last small curtain embers retain their size.
        R.STATE['proof_fire_base_scales']={i:(loc,sc) for _,loc,sc,i in fires}
        boosted=[]
        for ob,loc,sc,i in fires:
            h=sc[1]*1.55;base=loc[2]-sc[1]*.88
            boosted.append((ob,(loc[0],loc[1],base+h*.88),(sc[0]*1.35,h,sc[2]),i))
        fires=boosted
        ring=[(-25,-28,2),(-20,-27,2),(-15,-27,2),(-28,-39,0),(-24,-50,0),
              (-13,-56,0),(1,-59,0),(16,-54,0),(27,-42,0),(23,-29,0)]
        for j,(x,y,base) in enumerate(ring):
            for k in range(3):
                h=5.8+(j%3)*.65+k*.25
                ob=R.particle('fire',(x+(k-1)*1.45,y+(.65 if k%2 else -.45),base+h*.88),(2.7,h,1))
                fires.append((ob,tuple(ob.location),tuple(ob.scale),70+j*3+k))
            ob=R.particle('smoke',(x,y,base+12+j%3),(4.6,6,1))
            smokes.append((ob,tuple(ob.location),tuple(ob.scale),80+j))
    R.STATE.update(fires=fires,smokes=smokes,steam=steam)
    # Actual CC0 bitmap masks are animated from absolute time in update.



def _wet_cast(R,amount):
    if not R.STATE.get('rigs'):return
    if 'wet_actor_controls' not in R.STATE:
        controls=[]
        for name,rig in R.STATE.get('rigs',{}).items():
            if name=='hero':continue  # Hero is standing high on the dry dam.
            for part,ob in rig['parts'].items():
                if part=='Head' or ob.type!='MESH':continue
                ob.data=ob.data.copy();originals=list(ob.data.materials);ob.data.materials.clear()
                for source in originals:
                    ma=source.copy();ma.name=source.name+'_R01_WET';ob.data.materials.append(ma)
                    if not ma.use_nodes:continue
                    for bs in [n for n in ma.node_tree.nodes if n.type=='BSDF_PRINCIPLED']:
                        nt=ma.node_tree;mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
                        mix.inputs[0].default_value=0;mix.inputs[2].default_value=(.68,.76,.81,1)
                        if bs.inputs['Base Color'].is_linked:
                            nt.links.new(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
                        else:mix.inputs[1].default_value=bs.inputs['Base Color'].default_value
                        nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
                        controls.append((mix,bs,float(bs.inputs['Roughness'].default_value)))
        R.STATE['wet_actor_controls']=controls
    for mix,bs,rough in R.STATE['wet_actor_controls']:
        mix.inputs[0].default_value=amount
        bs.inputs['Roughness'].default_value=rough*(1-amount)+.33*amount
        if 'Coat Weight' in bs.inputs:bs.inputs['Coat Weight'].default_value=.22*amount


def update(R,scene,t,gate_open,flow_u,flood_u,fire,smoke,stage_fire=0):
    clamp=lambda x:max(0.0,min(1.0,float(x)))
    gate_open=clamp(gate_open);flow_u=clamp(flow_u);flood_u=clamp(flood_u)
    from side_outlets_v7 import update as update_side_flow
    update_side_flow(R,t,gate_open,flow_u,flood_u)
    R.STATE['gate'].location.z=8.0+gate_open*7.45
    for seam in R.STATE.get('pressure_seams',[]):seam.hide_render=gate_open>.15
    root=R.STATE['flow_root'];R.hide_tree(root,gate_open<.015 or flow_u<.005)
    root.scale=(1,1,1)
    # Extend over the physical channel rather than scaling a sloped surface.
    n,m=R.STATE['flow_grid'];vertices=R.STATE['flow'].data.vertices
    retreat=clamp((flood_u-.70)/.25);retreat=retreat*retreat*(3-2*retreat)
    visible_flow_u=flow_u*(1-retreat)+min(flow_u,.40)*retreat
    for j in range(n):
        u=j/(n-1)*max(.01,visible_flow_u)
        for k in range(m):
            x,y,z=flow_point(u,2*k/(m-1)-1,t)
            vertices[j*m+k].co=(x,y,z)
            buried=clamp((u-.34)/.04)
            bottom=max(.08,z-.62)*(1-buried)-.02*buried
            vertices[n*m+j*m+k].co=(x,y,bottom)
    R.STATE['flow'].data.update()
    inlet=R.STATE['inlet_water']
    for j in range(2):
        for k in range(m):
            x,_,z=flow_point(0,2*k/(m-1)-1,t)
            inlet.data.vertices[j*m+k].co=(x,10.3*j,z)
    inlet.data.update()
    front=flow_point(max(.01,flow_u),0,t);crest=R.STATE['wave_front']
    crest.location=(0,front[1],front[2]-.1)
    half=flow_point(max(.01,flow_u),1,t)[0]
    crest.scale=(half/9.2,1,(.24+2.25*min(1,flow_u*1.35))*(1-flood_u))
    settle=clamp((flood_u-.70)/.05);settle=settle*settle*(3-2*settle)
    grounded_crest=.28-.014898*crest.scale.z
    crest.location.z=crest.location.z*(1-settle)+grounded_crest*settle
    R.hide_tree(crest,flood_u>.92 or flow_u<.005 or gate_open<.015)
    for o,phase,v in R.STATE['foam']:
        u=((phase+t*.31)%1)*max(.01,flow_u);p=flow_point(u,v,t)
        o.location=(p[0],p[1],p[2]+.025)
        o.hide_render=(gate_open<.015 or flow_u<.005 or (flood_u>.7 and (phase>.45 or u>visible_flow_u)))
    wash=R.STATE['stage_wash'];reach=clamp((flow_u-.61)/.16)
    washfade=1-clamp((flood_u-.35)/.5)
    R.hide_tree(wash,reach<.015 or washfade<.015 or gate_open<.015)
    washmesh,wn,wm=R.STATE['stage_wash_grid']
    for layer in range(2):
        for j in range(wn):
            u=j/(wn-1)*max(.01,reach)
            for k in range(wm):
                v=2*k/(wm-1)-1
                washmesh.data.vertices[layer*wn*wm+j*wm+k].co=stage_wash_point(u,v,layer)
    washmesh.data.update()
    R.STATE['stage_wash_material'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=washfade
    flood=R.STATE['flood'];flood.hide_render=flood_u<.01
    flood.scale.y=max(.01,flood_u);flood.location.y=-14-26*flood_u
    R.STATE['flow_material'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=1-.78*clamp((flood_u-.55)/.45)
    _wet_cast(R,flood_u)
    wet,bsdf=R.STATE['wet_controls'];wet.inputs[0].default_value=flood_u
    bsdf.inputs['Roughness'].default_value=.78-.54*flood_u
    if 'wet_roughness_v7' in R.STATE:
        R.STATE['wet_roughness_v7'].inputs[1].default_value=1-.68*flood_u
    if 'Coat Weight' in bsdf.inputs:bsdf.inputs['Coat Weight'].default_value=.32*flood_u
    for mix,bs,rough in R.STATE.get('wet_stage_controls',[]):
        mix.inputs[0].default_value=flood_u;bs.inputs['Roughness'].default_value=rough*(1-flood_u)+.38*flood_u
    for mix,bs,rough,charred in R.STATE.get('festival_fuel_controls',[]):
        mix.inputs[0].default_value=.84*max(clamp(fire),flood_u) if charred else .28*flood_u
        bs.inputs['Roughness'].default_value=rough*(1-flood_u)+.40*flood_u
    for chair,(x,y),i,corners in R.STATE.get('stage_chairs_v7',[]):
        tip=clamp((flood_u-.12-.025*(i%3))/.52);tip=tip*tip*(3-2*tip)
        rot=Euler((math.radians(-(72+(i%4)*5)*tip),math.radians((i%3-1)*9*tip),
                   math.pi+math.radians((i%5-2)*10*tip)),'XYZ')
        chair.rotation_euler=rot
        lower=min((rot.to_matrix()@p).z for p in corners)
        chair.location=(x+(i%3-1)*.55*tip,y-(.7+(i%4)*.35)*tip,.03-lower)
    for o,loc,sc,i in R.STATE['fires']:
        is_stage=loc[0]<-8 and loc[1]>-35
        if R.STATE.get('proof')=='climax':
            # New ring flames stop with the advancing water; they must not
            # become extra persistent curtain embers in the final close-up.
            if i>=70:is_stage=False
            original=R.STATE.get('proof_fire_base_scales',{}).get(i)
            if original:
                oldloc,oldsc=original;boost=clamp(fire)
                sc=tuple(oldsc[j]+(sc[j]-oldsc[j])*boost for j in range(3))
                loc=(loc[0],loc[1],oldloc[2]-oldsc[1]*.88+sc[1]*.88)
        k=clamp(max(fire,stage_fire if is_stage else 0))
        o.hide_render=k<.02
        base=loc[2]-sc[1]*.88
        o.location.z=base+sc[1]*k*.88
        o.scale=(sc[0]*(.88+.15*math.sin(t*13+i))*k,sc[1]*(.90+.19*math.sin(t*16+i*.7))*k,1)
        o.rotation_euler=(scene.camera.location-o.location).to_track_quat('Z','Y').to_euler()
    for o,loc,sc,i in R.STATE['smokes']:
        k=clamp(smoke);o.hide_render=k<.025
        o.location=(loc[0]+math.sin(t+i)*.35,loc[1],loc[2]+(t*.55+i*.21)%1.6)
        o.scale=tuple(v*k*(1+.12*math.sin(t*2+i)) for v in sc)
        o.rotation_euler=(scene.camera.location-o.location).to_track_quat('Z','Y').to_euler()
    for o,loc,i in R.STATE['steam']:
        k=clamp(flood_u*1.6)*(1-clamp(flood_u*1.25-.2));o.hide_render=k<.025
        if loc[0]<-8 and loc[1]>-35:k=max(k,clamp(stage_fire*4))
        o.hide_render=k<.025
        o.location=(loc[0]+.2*math.sin(t*3+i),loc[1],loc[2]+flood_u*1.4)
        is_stage=loc[0]<-8 and loc[1]>-35
        o.scale=((4.2 if is_stage else 1.3)*k,(3.4 if is_stage else 1.5)*k,1)
        o.rotation_euler=(scene.camera.location-o.location).to_track_quat('Z','Y').to_euler()

    from fx_particles_v7 import update as update_bitmap_fx
    update_bitmap_fx(R,t)
