"""Approved R01 preview repair: real outlet, open wheel and connected water.

The author renderer remains untouched. All state controls are shared by the
short proof and the full-film adapter; architectural/furniture dressing reuses
the imported asset catalogue. Dam, sluice, spillway and stage are story props.
"""
import math
import random
import bpy
from mathutils import Vector

STAGE_CENTER = (-19.0, -27.0)
STAGE_TOP = 2.0
WHEEL_CENTER = (-12.0, 4.7, 21.2)
FLOW_START = (0.0, -1.0, 0.0)
FLOW_LENGTH = 49.0


def flow_point(u, v=0.0, t=0.0):
    """Local water top, from the actual sill to the festival centre aisle."""
    spread=max(0,min(1,(u-.67)/.17));spread=spread*spread*(3-2*spread)
    half = 3.8 + 7.1 * (u ** .72) + 16.0*spread
    z = .42 + 5.05 * max(0.0, 1.0-u/.36) ** 1.35
    z += .085 * math.sin(u*39+v*5+t*3) + .045*math.sin(u*81-v*8+t*5)
    z += .025*math.sin(u*151+v*19-t*8)
    return (v*half, -FLOW_LENGTH*u, z)


def build(R):
    rock=R.noise('rock','#565c66','#a7adb1',12,.94,.38)
    stone=R.brick('dam_stone','#75847a','#a9ad98','#3d4943',.28)
    grass=R.noise('bank','#486d35','#82934c',1.8,.88,.2)
    rust=R.noise('rust','#8b3925','#bd7240',8,.72,.28)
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

    # Four structural pieces leave a genuinely empty 9 x 7.0 outlet through
    # the entire 7-stud dam thickness. No black rectangle pasted on a wall.
    for x in (-13.5,13.5):
        R.box('dam_side_pier',(x,3,9),(18,7,18),stone,bevel=.15)
    R.box('dam_outlet_header',(0,3,14.7),(9,7,6.6),stone,bevel=.12)
    R.box('dam_outlet_sill',(0,3,2.2),(9,7,4.4),stone,bevel=.12)
    rng=random.Random(814)
    for row in range(10):
        z=.9+row*1.72
        for col in range(14):
            x=-22.3+col*3.35+(1.65 if row%2 else 0)
            if abs(x)>21.3 or (abs(x)<6.2 and 4.0<z<12.2):continue
            ob=R.sphere('dam_facing_rock',(x,-.70-rng.uniform(0,.14),z),
                        (1.82+rng.uniform(-.18,.18),.64+rng.uniform(-.10,.12),1.03+rng.uniform(-.15,.12)),rock,sub=2)
            ob.rotation_euler.y=rng.uniform(-.16,.16)
            ob.rotation_euler.z=rng.uniform(-.10,.10)
            for face in ob.data.polygons:face.use_smooth=False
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
    bed=[];faces=[]
    for j in range(19):
        u=j/18*.38
        for v in (-1.12,1.12):
            p=flow_point(u,v);bed.append((p[0],p[1]-1,p[2]-.65))
    for j in range(18):a=j*2;faces.append((a,a+1,a+3,a+2))
    R.mesh('spillway_stone_channel',bed,faces,rock)
    R.rail(-22,22,.3,18);R.rail(-22,22,8,18)
    for x in (-16,15):R.place('15077974482',(x,5,18),scale=.48)
    gate=R.box('sluice_gate',(0,-1.42,8.0),(7.8,.45,7.2),rust,bevel=.09)
    for x in (-4.8,4.8):R.box('gate_guides',(x,-1.4,11.9),(.45,.75,15.2),steel)
    for x in (-3.9,3.9):
        for z in (5.1,7.9,10.9):R.sphere('gate_rivet',(x,-.28,z-8.0),(.12,.075,.12),steel,gate,sub=1)
    R.STATE['gate']=gate
    for x,z,sx,sz in [(-4.2,5.4,.65,1.0),(4.15,6.6,.72,1.2),(-4.2,9.8,.7,1.0),(3.9,10.6,.7,.9)]:
        R.box('outlet_bonded_jamb',(-4.95 if x<0 else 4.95,.2,z),(1.05,2.3,sz*2),rock,bevel=.22)
    # Irregular rock around the opening gives a real uneven contour. Keep
    # the clear water aperture and gate's travel path physically open.
    for side in (-1,1):
        for i,z in enumerate((5.35,7.55,9.8)):
            ob=R.sphere('outlet_rock_edge',(side*5.30,-.34,z),(1.05,.90,1.35),rock,sub=2)
            ob.rotation_euler.y=side*(.10+i*.03)
    for x,z in ((-2.8,11.58),(0,11.95),(2.8,11.58)):
        R.sphere('outlet_rock_arch',(x,-.24,z),(2.0,.95,.92),rock,sub=2)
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

    dry=R.paving('festival_dry',False)
    cobble=R.box('festival_cobble',(0,-40,-.12),(69,54,.24),dry)
    b=dry.node_tree.nodes['Principled BSDF'];nt=dry.node_tree
    original=b.inputs['Base Color'].links[0].from_socket
    wet=nt.nodes.new('ShaderNodeMixRGB');wet.name='R01_WET_STATE';wet.blend_type='MULTIPLY'
    wet.inputs[0].default_value=0;wet.inputs[2].default_value=(.48,.67,.72,1)
    nt.links.new(original,wet.inputs[1]);nt.links.new(wet.outputs[0],b.inputs['Base Color'])
    R.STATE['wet_controls']=(wet,b)
    R.STATE['festival_ground']=cobble
    R.STATE['stage_center']=STAGE_CENTER
    sx,sy=STAGE_CENTER
    timber=R.wood('stagewood','#6d432d','#a96e44')
    for node in timber.node_tree.nodes:
        if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='MULTIPLY':
            node.inputs[1].default_value=(4,.13,4)
    red=R.material('stage_red','#90333a',.6)
    R.box('stage',(sx,sy,1),(17,12,2),timber)
    for j in range(17):
        R.box('stage_floor_board',(sx-8+j,sy,2.015),(.965,11.96,.06),timber,bevel=.018)
    R.box('stage_front_step',(sx,sy-6.8,.52),(9,1.6,1.04),timber,bevel=.04)
    R.box('stage_back',(sx,sy+5.7,6),(17,.35,10),stone)
    for x in (sx-7.6,sx+7.6):
        for y in (sy-5.6,sy+5.6):R.box('stage_post',(x,y,6),(.5,.5,10),red)
    R.box('stage_roof',(sx,sy,11.3),(18,13,.55),red)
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
    for ma in (timber,R.material('curtain','#efd9ae')):
        nt=ma.node_tree;bs=nt.nodes['Principled BSDF'];mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=0;mix.inputs[2].default_value=(.55,.66,.73,1)
        if bs.inputs['Base Color'].is_linked:nt.links.new(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
        else:mix.inputs[1].default_value=bs.inputs['Base Color'].default_value
        nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        R.STATE['wet_stage_controls'].append((mix,bs,float(bs.inputs['Roughness'].default_value)))
    if R.STATE.get('proof')=='climax':
        R.cyl('fallen_torch_wood',(-14,-29,2.15),.11,1.6,R.wood('torch_wood','#684329','#b3824a'),rot=(0,90,0))
        R.cyl('fallen_torch_head',(-13.1,-29,2.21),.23,.4,R.material('burned_torch','#292926'),rot=(0,90,0))
    # Banner is behind the performer/torch flight envelope, not in front of it.
    R.sign('sign_festival_today.png',(sx,sy+5.48,10.0),10,2.15)
    for x in (sx-6.7,sx+6.7):
        R.box('speaker',(x,sy-6.5,3.25),(1.5,1.4,2.5),R.material('speaker','#182126'))
        for z in (2.7,3.7):R.cyl('speaker_cone',(x,sy-7.23,z),.43,.1,R.material('speaker_cone','#35434b'),rot=(90,0,0))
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
        chair=story_asset('wooden_chair_voxeldev.glb',3.3)
        chair.location=(x,-52.5,0);chair.rotation_euler=(math.radians(18 if i else -12),0,math.radians(25 if i else -20))
        bpy.context.view_layer.update()
        floor=min((ob.matrix_world@Vector(c)).z for ob in chair.children_recursive if ob.type=='MESH' for c in ob.bound_box)
        chair.location.z+=.02-floor;fuel_materials(chair)
    for x in (-26,-23,-20,-17):
        chair=story_asset('wooden_chair_voxeldev.glb',3.6)
        chair.location=(x,-36,0);chair.rotation_euler.z=math.pi
        fuel_materials(chair,False)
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
    crest=R.empty('wave_front',parent=flowroot);R.STATE['wave_front']=crest
    profile=[(1.5,.05),(1.25,.8),(.65,1.65),(.1,2.2),(-.6,1.9),(-1.1,1.1),(-1.35,.12),(0,.025)]
    crestverts=[];crestfaces=[];ribverts=[];ribfaces=[]
    for i in range(41):
        x=-9.2+i*18.4/40;h=.83+.11*math.sin(i*.77)+.06*math.sin(i*1.71)
        shift=.22*math.sin(i*.61)
        for y,z in profile:crestverts.append((x,y+shift,z*h))
        for y,z in [(.45,1.9),(.1,2.22),(-.2,2.17)]:ribverts.append((x,y+shift,z*h+.045))
    for i in range(40):
        for j in range(8):
            a=i*8+j;b=i*8+(j+1)%8;crestfaces.append((a,b,b+8,a+8))
        for j in range(2):a=i*3+j;ribfaces.append((a,a+1,a+4,a+3))
    crestfaces.append(tuple(range(7,-1,-1)));crestfaces.append(tuple(320+j for j in range(8)))
    wave=R.mesh('continuous_surge_volume',crestverts,crestfaces,water,parent=crest)
    ribbon=R.mesh('continuous_surge_foam',ribverts,ribfaces,foamma,parent=crest)
    for ob in (wave,ribbon):
        for face in ob.data.polygons:face.use_smooth=True
    puddle=water.copy();puddle.name='r01_shallow_flood_water'
    pbs=puddle.node_tree.nodes['Principled BSDF'];pbs.inputs['Alpha'].default_value=.33
    try:puddle.surface_render_method='BLENDED'
    except Exception:
        try:puddle.blend_method='BLEND'
        except Exception:pass
    R.STATE['flood']=R.box('plaza_water',(0,-40,.18),(65,52,.22),puddle,bevel=0)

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
                x=-7.6-6.1*u;y=-31.4+3.8*u+v*(.7+.45*u)
                z=.6+1.5*u+1.6*math.sin(math.pi*u)-layer*.24
                wv.append((x,y,z))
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
    clusters=[(-25,-46),(20,-33),(23,-46),(sx+5.3,sy-.55),
              (-3.1,-52.5),(3.1,-52.5),(-4.8,-43),(4.8,-43)]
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
    # Use a different noise phase per particle and animate it from absolute
    # time. This removes the synchronized, identical static flame silhouettes.
    phases=[]
    for kind in ('fire','smoke'):
        material=R.particle_material(kind)
        nt=material.node_tree
        noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
        noise.noise_dimensions='4D'
        noise.inputs['Scale'].default_value=8.0 if kind=='fire' else 5.5
        noise.inputs['Detail'].default_value=5
        noise.inputs['Roughness'].default_value=.72
        obj=nt.nodes.new('ShaderNodeObjectInfo')
        random_phase=nt.nodes.new('ShaderNodeMath');random_phase.operation='MULTIPLY'
        random_phase.inputs[1].default_value=17.0
        nt.links.new(obj.outputs['Random'],random_phase.inputs[0])
        time_node=nt.nodes.new('ShaderNodeValue');time_node.name='R01_V7_FX_TIME'
        phase=nt.nodes.new('ShaderNodeMath');phase.operation='ADD'
        nt.links.new(random_phase.outputs[0],phase.inputs[0]);nt.links.new(time_node.outputs[0],phase.inputs[1])
        nt.links.new(phase.outputs[0],noise.inputs['W']);phases.append((time_node,2.7 if kind=='fire' else .38))
        if kind=='fire':
            emission=next(n for n in nt.nodes if n.type=='EMISSION')
            emission.inputs['Strength'].default_value=1.45
    R.STATE['fx_phase_nodes_v7']=phases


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
    for node,speed in R.STATE.get('fx_phase_nodes_v7',[]):
        node.outputs[0].default_value=t*speed
    gate_open=clamp(gate_open);flow_u=clamp(flow_u);flood_u=clamp(flood_u)
    R.STATE['gate'].location.z=8.0+gate_open*7.45
    for seam in R.STATE.get('pressure_seams',[]):seam.hide_render=gate_open>.15
    root=R.STATE['flow_root'];R.hide_tree(root,gate_open<.015 or flow_u<.005)
    root.scale=(1,1,1)
    # Extend over the physical channel rather than scaling a sloped surface.
    n,m=R.STATE['flow_grid'];vertices=R.STATE['flow'].data.vertices
    for j in range(n):
        u=j/(n-1)*max(.01,flow_u)
        for k in range(m):
            x,y,z=flow_point(u,2*k/(m-1)-1,t)
            vertices[j*m+k].co=(x,y,z)
            vertices[n*m+j*m+k].co=(x,y,max(.08,z-.62))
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
    R.hide_tree(crest,flood_u>.92 or flow_u<.005 or gate_open<.015)
    for o,phase,v in R.STATE['foam']:
        u=((phase+t*.31)%1)*max(.01,flow_u);p=flow_point(u,v,t)
        o.location=(p[0],p[1],p[2]+.025)
        o.hide_render=(gate_open<.015 or flow_u<.005 or (flood_u>.7 and phase>.45))
    wash=R.STATE['stage_wash'];reach=clamp((flow_u-.61)/.16)
    washfade=1-clamp((flood_u-.35)/.5)
    R.hide_tree(wash,reach<.015 or washfade<.015 or gate_open<.015)
    washmesh,wn,wm=R.STATE['stage_wash_grid']
    for layer in range(2):
        for j in range(wn):
            u=j/(wn-1)*max(.01,reach)
            for k in range(wm):
                v=2*k/(wm-1)-1
                x=-7.6-6.1*u;y=-31.4+3.8*u+v*(.7+.45*u)
                z=.6+1.5*u+1.6*math.sin(math.pi*u)-layer*.24
                washmesh.data.vertices[layer*wn*wm+j*wm+k].co=(x,y,z)
    washmesh.data.update()
    R.STATE['stage_wash_material'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=washfade
    flood=R.STATE['flood'];flood.hide_render=flood_u<.01
    flood.scale.y=max(.01,flood_u);flood.location.y=-14-26*flood_u
    R.STATE['flow_material'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=1-.78*clamp((flood_u-.55)/.45)
    _wet_cast(R,flood_u)
    wet,bsdf=R.STATE['wet_controls'];wet.inputs[0].default_value=flood_u
    bsdf.inputs['Roughness'].default_value=.78-.54*flood_u
    if 'Coat Weight' in bsdf.inputs:bsdf.inputs['Coat Weight'].default_value=.32*flood_u
    for mix,bs,rough in R.STATE.get('wet_stage_controls',[]):
        mix.inputs[0].default_value=flood_u;bs.inputs['Roughness'].default_value=rough*(1-flood_u)+.38*flood_u
    for mix,bs,rough,charred in R.STATE.get('festival_fuel_controls',[]):
        mix.inputs[0].default_value=.84*max(clamp(fire),flood_u) if charred else .28*flood_u
        bs.inputs['Roughness'].default_value=rough*(1-flood_u)+.40*flood_u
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
        o.scale=(1.3*k,1.5*k,1)
        o.rotation_euler=(scene.camera.location-o.location).to_track_quat('Z','Y').to_euler()
