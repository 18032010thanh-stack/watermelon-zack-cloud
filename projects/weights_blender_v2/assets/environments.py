"""Source-led, manually authored Blender environments. No AI imagery or plates.

World convention: Z up, track extends +Y, frontal camera looks along +Y.
The 2.02m hero's F975 standing anchor is approximately (-.50,0,0).
"""
from __future__ import annotations
import math
import random
import bpy
from mathutils import Vector
try:
    from .environment_helpers import Batch, Lines, material, collection, empty, text, camera, rgb
except ImportError:
    from environment_helpers import Batch, Lines, material, collection, empty, text, camera, rgb


def palette():
    colors={
        'ink':'#2b2d3e','ink_soft':'#595c67','brick':'#a8756b','brick_side':'#916b63',
        'brick_light':'#b27e70','brick_mortar':'#b38476','cream':'#e4d5c3','cream_shade':'#c7b8a6',
        'roof':'#8f9187','roof_shade':'#787c78','roof_line':'#9c9e94',
        'glass':'#7890a4','glass_dark':'#637f93','glass_light':'#a0b4c4',
        'copper':'#8ba89b','copper_dark':'#708f85','track':'#953f38','track_dark':'#873932',
        'track_mark':'#e7d9c7','ground':'#7b8871','grass':'#779c51','grass_light':'#8dad63',
        'bark':'#918475','bark_dark':'#786b61','leaf_dark':'#7c9968','leaf':'#95af78','leaf_light':'#a9bb8c',
        'train':'#3c4650','train_alt':'#424c4e','train_dark':'#2e3743','train_rib':'#50575a',
        'train_rust':'#65584b','wheel':'#292e3a','steel':'#646b70','ballast':'#706f70',
        'board':'#dec58a','board_inner':'#d4bc81','board_grid':'#9d8b64','board_text':'#6b654c',
        'blue':'#354d75','blue_light':'#7893b2','gold':'#c1a76b','flag':'#d8cda9','flag_white':'#dedfd4',
        'water_edge':'#adb7bc','house_wood':'#8b6045','house_wood_dark':'#614d3c','soil':'#9c8768',
        'stone':'#8a928b','stone_light':'#a1a697','stone_dark':'#6b746e',
    }
    return {k:material(k,v) for k,v in colors.items()}


def _sky(coll,parent):
    mat=bpy.data.materials.new('ENV.HandAuthoredOvercastSky');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission')
    tc=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sep.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.45;ramp.color_ramp.elements[0].color=(*rgb('#d6d5c8'),1)
    ramp.color_ramp.elements[1].position=.66;ramp.color_ramp.elements[1].color=(*rgb('#8799b2'),1)
    l.new(sep.outputs['Z'],ramp.inputs[0])
    mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(3,3,27)
    l.new(tc.outputs['Generated'],mapping.inputs[0]);noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.5
    noise.inputs['Detail'].default_value=1.6;noise.inputs['Roughness'].default_value=.55;l.new(mapping.outputs[0],noise.inputs['Vector'])
    clouds=n.new('ShaderNodeValToRGB');clouds.color_ramp.elements[0].position=.43;clouds.color_ramp.elements[0].color=(0,0,0,1)
    clouds.color_ramp.elements[1].position=.65;clouds.color_ramp.elements[1].color=(.24,.24,.24,1);l.new(noise.outputs['Fac'],clouds.inputs[0])
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[2].default_value=(*rgb('#d4d7d6'),1)
    l.new(clouds.outputs['Color'],mix.inputs[0]);l.new(ramp.outputs['Color'],mix.inputs[1]);l.new(mix.outputs[0],em.inputs[0]);l.new(em.outputs[0],out.inputs[0])
    mesh=Batch('ENV.SkyDome',coll,parent);mesh.ellipsoid((0,0,0),(300,300,300),[mat],48,20)
    return mesh.finish()


def _window(batch,lines,p,x,y,z,w=1.05,h=1.7):
    batch.box((x,y,z),(w+.22,.12,h+.20),p['cream_shade'])
    batch.box((x,y-.075,z),(w,.045,h),p['glass'])
    batch.box((x-w*.35,y-.105,z+.05),(w*.15,.014,h-.05),p['glass_light'])
    for xx in (x-w/2,x,x+w/2):batch.box((xx,y-.12,z),(.035,.03,h),p['cream'])
    for zz in (z-h/2,z,z+h/2):batch.box((x,y-.12,zz),(w,.03,.035),p['cream'])
    batch.box((x,y-.10,z-h/2-.12),(w+.32,.32,.09),p['cream'])
    lines.add([(x-w/2-.12,y-.02,z-h/2-.10),(x-w/2-.12,y-.02,z+h/2+.10),(x+w/2+.12,y-.02,z+h/2+.10)],p['cream'],.014)


def _school(batch,lines,p,coll,parent):
    yf=45.;xl=4.;xr=28.;wall=9.2;back=54.
    batch.box(((xl+xr)/2,(yf+back)/2,wall/2),(xr-xl,back-yf,wall),p['brick'],p['brick_side'],p['brick_light'])
    for z in (.25,2.9,5.9,9.12):
        batch.box((16,yf-.15,z),(24.4,.32,.11 if z<9 else .22),p['cream'],p['cream_shade'])
        batch.box((xl-.11,49.5,z),(.22,9.3,.11 if z<9 else .22),p['cream_shade'])
    for x in (4,11.2,22.7,27.9):batch.box((x,yf-.10,4.55),(.16,.18,8.95),p['cream_shade'])
    # Fine horizontal masonry courses are built as shallow geometry.
    for i in range(1,38):
        z=i*.24
        lines.add([(xl+.1,yf-.008,z),(xr-.1,yf-.008,z)],p['brick_mortar'],.006)
    for row,z in enumerate((1.50,4.40,7.42)):
        for j,x in enumerate((5.8,8.4,11.0,13.6,16.2,18.8,21.4,24.0,26.6)):
            if row==0 and 14<x<17:continue
            _window(batch,lines,p,x,yf-.15,z,1.00 if row==2 else 1.12,1.70 if row==2 else 1.85)
    # Main entry and small staircase, visible behind the race apparatus.
    batch.box((15.7,yf-.22,1.1),(1.9,.28,2.2),p['cream_shade'])
    batch.box((15.7,yf-.39,1.05),(1.6,.09,2.05),p['blue'])
    batch.box((15.7,yf-.46,1.1),(.045,.035,2.10),p['cream'])
    for i in range(3):batch.box((15.7,yf-.65-i*.25,.075+i*.06),(2.8,.35,.15+i*.12),p['cream_shade'])
    # Hipped grey roof, red central gable, white fascia and copper cupola.
    z=wall+.12
    batch.poly([(xl-.3,yf-.4,z),(xr+.3,yf-.4,z),(xr-1.4,49.5,12.2),(xl+1.4,49.5,12.2)],p['roof'])
    batch.poly([(xl+1.4,49.5,12.2),(xr-1.4,49.5,12.2),(xr+.3,back+.4,z),(xl-.3,back+.4,z)],p['roof_shade'])
    batch.poly([(xl-.3,yf-.4,z),(xl+1.4,49.5,12.2),(xl-.3,back+.4,z)],p['roof_shade'])
    for a in range(1,10):
        t=a/10
        yy=yf-.4+(49.5-yf+.4)*t;zz=z+(12.2-z)*t
        lines.add([(xl-.3+1.7*t,yy,zz+.01),(xr+.3-1.7*t,yy,zz+.01)],p['roof_line'],.008)
    g=21.3;gy=yf-.44
    batch.poly([(g-6.4,gy,9.23),(g,gy,13.35),(g+6.4,gy,9.23)],p['cream'])
    batch.poly([(g-5.75,gy-.035,9.43),(g,gy-.035,12.96),(g+5.75,gy-.035,9.43)],p['brick_light'])
    lines.add([(g-6.4,gy-.07,9.23),(g,gy-.07,13.35),(g+6.4,gy-.07,9.23)],p['cream'],.047)
    batch.cylinder((g,gy-.07,10.55),(g,gy-.14,10.55),.57,p['cream_shade'],32)
    batch.cylinder((g,gy-.15,10.55),(g,gy-.18,10.55),.43,p['cream'],32)
    # Traditional dormers on the left roof wing.
    for x in (6.4,12.5):
        yy=46.6;zz=10.15
        batch.box((x,yy,zz),(1.15,1.2,1.45),p['cream_shade'])
        batch.box((x,yy-.63,zz),(.68,.06,1.0),p['glass_dark'])
        batch.poly([(x-.72,yy-.74,zz+.74),(x,yy-.74,zz+1.37),(x+.72,yy-.74,zz+.74)],p['cream'])
        batch.poly([(x-.78,yy-.8,zz+.77),(x,yy-.8,zz+1.4),(x,yy+.75,zz+1.40),(x-.78,yy+.75,zz+.77)],p['roof_shade'])
        batch.poly([(x,yy-.8,zz+1.4),(x+.78,yy-.8,zz+.77),(x+.78,yy+.75,zz+.77),(x,yy+.75,zz+1.4)],p['roof'])
    for x in (5.9,28.):
        batch.box((x,49.8,12.35),(.70,.90,2.7),p['brick_light'],p['brick_side'])
        batch.box((x,49.8,13.72),(.92,1.08,.17),p['cream_shade'])
    dx,dy=20.8,49.1
    batch.cylinder((dx,dy,12.15),(dx,dy,14.55),.91,p['cream_shade'],16)
    for j in range(10):
        a=j*math.tau/10
        x=dx+.91*math.cos(a);y=dy+.91*math.sin(a)
        batch.cylinder((x,y,12.35),(x,y,14.2),.09,p['cream'],6)
    # Dome is an explicit hemisphere mesh, with meridian linework.
    for k in range(7):
        aa=k*math.pi/14;bb=(k+1)*math.pi/14
        for j in range(20):
            a=j*math.tau/20;b=(j+1)*math.tau/20
            batch.poly([(dx+1.12*math.cos(t)*math.cos(v),dy+1.12*math.cos(t)*math.sin(v),14.15+1.15*math.sin(t)) for t,v in ((aa,a),(aa,b),(bb,b),(bb,a))],p['copper'] if j<10 else p['copper_dark'])
    for j in range(10):
        a=j*math.tau/10
        lines.add([(dx+1.13*math.cos(k*math.pi/28)*math.cos(a),dy+1.13*math.cos(k*math.pi/28)*math.sin(a),14.15+1.16*math.sin(k*math.pi/28)) for k in range(15)],p['copper_dark'],.014)
    batch.cylinder((dx,dy,15.2),(dx,dy,16.35),.025,p['ink_soft'],8)


def _railway(batch,lines,p):
    cx=-10.60;start=-4.;length=16.5
    batch.box((cx,40,.035),(5.6,95,.07),p['ballast'])
    for y in range(-8,90):batch.box((cx,y,.12),(3.6,.17,.14),p['train_rust'])
    for x in (cx-1.12,cx+1.12):batch.box((x,40,.24),(.10,96,.16),p['steel'])
    for w in range(5):
        y0=start+w*(length+.65);y1=y0+length
        inner=cx+1.55;outer=cx-1.55
        batch.box((cx,(y0+y1)/2,.93),(3.24,length,.30),p['train_dark'])
        batch.box((cx,(y0+y1)/2,2.01),(3.10,length,2.08),p['train'],p['train_alt'])
        # Steel wall panels are modeled with framed recesses and open-top lip.
        for j in range(8):
            yy=y0+(j+.5)*length/8
            panel=p['train_alt'] if j%3 else p['train']
            batch.box((inner+.028,yy,2.01),(.07,length/8-.13,1.97),panel)
            batch.box((inner+.105,yy-length/16,2.01),(.18,.075,2.08),p['train_rib'])
            batch.box((inner+.112,yy,1.13),(.18,length/8,.07),p['train_rib'])
            for z in (1.23,2.89):
                batch.cylinder((inner+.19,yy-length/16+.10,z),(inner+.20,yy-length/16+.10,z),.023,p['train_rust'],6)
            # Narrow weathering marks use deliberate geometry, not textures.
            if j%3==1:
                lines.add([(inner+.074,yy-.33,2.88),(inner+.075,yy-.38,2.38),(inner+.074,yy-.31,2.09)],p['train_rust'],.011)
        batch.box((inner+.08,(y0+y1)/2,3.05),(.20,length+.10,.11),p['train_rib'])
        lines.add([(inner+.19,y0,1.0),(inner+.19,y0,3.05),(inner+.19,y1,3.05),(inner+.19,y1,1.0)],p['ink_soft'],.013)
        for yy in (y0+2.,y0+3.25,y1-3.25,y1-2.):
            for xx in (cx-1.53,cx+1.53):
                batch.cylinder((xx-.13,yy,.52),(xx+.13,yy,.52),.46,p['wheel'],18,p['train_dark'])
                batch.cylinder((xx-.15,yy,.52),(xx+.15,yy,.52),.16,p['steel'],12)
        batch.cylinder((cx,y1,.84),(cx,y1+.7,.84),.13,p['train_dark'],8)
    # Source's near white shield insignia, made from geometry on inner side.
    x=cx+1.74;yc=27.0;zc=2.0
    badge=[(x,yc-.45,zc+.68),(x,yc,zc+.95),(x,yc+.45,zc+.68),(x,yc+.42,zc-.45),(x,yc,zc-.81),(x,yc-.42,zc-.45)]
    batch.poly(badge,p['cream']);lines.add(badge,p['ink'],.023,True)
    lines.add([(x+.015,yc-.18,zc+.5),(x+.015,yc-.18,zc+.15),(x+.015,yc,zc+.4),(x+.015,yc+.17,zc+.15),(x+.015,yc+.17,zc+.5)],p['blue'],.023)
    lines.add([(x+.015,yc-.15,zc-.05),(x+.015,yc+.16,zc-.35),(x+.015,yc+.15,zc+.03),(x+.015,yc-.15,zc-.31)],p['brick_light'],.023)


def _tree(batch,p,x,y,h=7,scale=1,seed=0):
    rng=random.Random(seed)
    toon=bpy.data.materials.get('ENV.FoliagePaintedNormals')
    if toon is None:
        toon=bpy.data.materials.new('ENV.FoliagePaintedNormals');toon.use_nodes=True
        n=toon.node_tree.nodes;n.clear();l=toon.node_tree.links
        out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');geo=n.new('ShaderNodeNewGeometry')
        dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(-.25,-.50,.83)
        l.new(geo.outputs['Normal'],dot.inputs[0]);r=n.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position=.10;r.color_ramp.elements[0].color=(*rgb('#849e6b'),1)
        r.color_ramp.elements[1].position=.85;r.color_ramp.elements[1].color=(*rgb('#adbd8b'),1)
        mid=r.color_ramp.elements.new(.50);mid.color=(*rgb('#9caf7d'),1)
        l.new(dot.outputs['Value'],r.inputs[0]);l.new(r.outputs['Color'],em.inputs[0]);l.new(em.outputs[0],out.inputs[0])
    batch.cylinder((x,y,0),(x+.1,y,h*.68),.23*scale,p['bark'],9,p['bark_dark'])
    for sx,sy,sz in [(-1.6,-.1,.80),(1.55,.10,.84),(.1,.75,.92)]:
        batch.cylinder((x,y,h*.39),(x+sx*scale,y+sy*scale,h*sz),.125*scale,p['bark'],7,p['bark_dark'])
    for j in range(11):
        a=j*2.4;r=(.4+(j%3)*.7)*scale
        xx=x+math.cos(a)*r;yy=y+math.sin(a)*r*.60;zz=h*.75+rng.uniform(-.35,.6)*scale
        rad=scale*rng.uniform(1.05,1.75)
        batch.ellipsoid((xx,yy,zz),(rad,rad*.72,rad*.72),[toon],18,10)
    # Small authored foliage clumps supply the painted silhouette/detail density.
    foliage=[material('LeafDetail'+str(i),c) for i,c in enumerate(('#8ba773','#91ac79','#9bb582','#a1b988','#8fa575','#a8bd8d'))]
    for j in range(49):
        a=rng.uniform(0,math.tau);r=math.sqrt(rng.random())*2.4*scale
        xx=x+math.cos(a)*r;yy=y-1.1*scale+math.sin(a)*r*.25
        zz=h*.75+rng.uniform(-.7,.7)*scale
        radius=rng.uniform(.17,.40)*scale
        mat=foliage[j%len(foliage)]
        batch.ellipsoid((xx,yy,zz),(radius,radius*.35,radius*.65),[mat],9,4)


def _flags(batch,lines,p):
    for i,y in enumerate((17.5,23.9,31.3,37.3,43.1,50.4)):
        x=-13.45;h=7.9
        batch.cylinder((x,y,.10),(x,y,h),.042,p['ink_soft'],8)
        batch.cylinder((x,y,h-.15),(x+.85,y,h-.15),.025,p['ink_soft'],8)
        col=p['flag'] if i%3 else p['flag_white']
        if i==3:col=p['leaf_dark']
        pts=[(x+.08,y-.04,h-.23),(x+.77,y-.05,h-.23),(x+.72,y-.02,h-2.45),(x+.10,y-.04,h-2.54)]
        batch.poly(pts,col);lines.add(pts,p['cream_shade'],.025,True)
        # Small running athlete emblem in vector curves attached to cloth.
        bx=x+.42;by=y-.07;bz=h-1.05
        batch.ellipsoid((bx,by,bz+.25),(.07,.025,.07),[p['blue']],10,4)
        lines.add([(bx,by,bz+.15),(bx+.12,by,bz-.13),(bx+.30,by,bz-.35)],p['blue'],.026)
        lines.add([(bx+.10,by,bz-.08),(bx-.12,by,bz-.31),(bx-.20,by,bz-.48)],p['blue'],.026)
        lines.add([(bx+.04,by,bz+.03),(bx-.15,by,bz+.11),(bx-.28,by,bz-.06)],p['blue'],.023)


def _scoreboard(batch,lines,p,coll,parent):
    x,y,z=16.0,29.0,3.40;w,h=5.75,2.35
    for dx in (-2.35,2.35):batch.box((x+dx,y,.5+z/2),(.11,.13,z+1.),p['steel'])
    batch.box((x,y,z),(w+.22,.20,h+.22),p['cream_shade'])
    batch.box((x,y-.13,z),(w,.07,h),p['board'])
    batch.box((x,y-.18,z),(w-.18,.035,h-.18),p['board_inner'])
    for j in range(9):
        zz=z-h/2+.13+j*(h-.26)/8
        lines.add([(x-w/2+.10,y-.22,zz),(x+w/2-.10,y-.22,zz)],p['board_grid'],.011)
    for i in range(13):
        xx=x-w/2+.1+i*(w-.2)/12
        lines.add([(xx,y-.22,z-h/2+.10),(xx,y-.22,z+h/2-.10)],p['board_grid'],.009)
    for row,label in enumerate(('4   S P R I N T E R   ↑','3   T H R O W E R   ↑','2   T A L L  O N E  ↑','1   G I A N T       ↑')):
        text('ENV.Scoreboard.Row'+str(row+1),label,(x,y-.245,z+h/2-.24-row*.259),.235,p['board_text'],coll,parent)
    # Hurdles around the right grass border. Actual 3D U frames and striped bars.
    for i in range(5):
        xx=10.7+i*2.1;yy=18.3+i*.35
        for dx in (-.65,.65):
            batch.box((xx+dx,yy,.72),(.045,.055,1.44),p['steel'])
            batch.box((xx+dx,yy+.13,.04),(.055,.45,.06),p['steel'])
        batch.box((xx,yy,1.44),(1.4,.11,.09),p['cream'])
        for j in range(4):batch.box((xx-.6+j*.38,yy-.006,1.445),(.19,.125,.10),p['blue'])


def _track(batch,lines,p,coll,parent):
    trackmat=bpy.data.materials.new('ENV.ManualRubberTrack');trackmat.use_nodes=True
    n=trackmat.node_tree.nodes;n.clear();l=trackmat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');noise=n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=1300;noise.inputs['Detail'].default_value=1;noise.inputs['Roughness'].default_value=.5
    mix=n.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(*rgb('#903b35'),1);mix.inputs[2].default_value=(*rgb('#9c453d'),1)
    l.new(noise.outputs['Fac'],mix.inputs[0]);l.new(mix.outputs[0],em.inputs[0]);l.new(em.outputs[0],out.inputs[0])
    batch.box((2,17,-.06),(57,135,.12),trackmat)
    batch.box((23,29,.015),(25,58,.03),p['grass'])
    batch.box((23,1,.04),(25,.11,.08),p['cream_shade'])
    for x in (-9.35,-7.60,-5.85,-4.10,-2.35,-.60,1.15,2.90,4.65,6.40,8.15,9.90):
        batch.box((x,18,.008),(.065,130,.016),p['track_mark'])
    # Curved outer track bends and cross-track start lines.
    for y in (7.5,9.1,10.7):batch.box((-1.5,y,.012),(24,.055,.018),p['track_mark'])
    water=material('StillRainwater','#b7c4d0','water',.035)
    edge=p['water_edge']
    # Measured source contours are back-projected onto the actual ground plane.
    # These are hand-authored vertices, never a source-image projection/texture.
    def ground_from_reference(px,py):
        f=1920*35/36;theta=math.atan2(.37-.5,9.2)
        v=(540-py)/f;dy=math.cos(theta)-v*math.sin(theta);dz=math.sin(theta)+v*math.cos(theta)
        distance=(.027-.5)/dz
        return (distance*(px-960)/f,-9.2+distance*dy)
    contours=[
        [(-150,785),(10,722),(171,671),(336,634),(472,610),(604,618),(657,651),(586,695),(550,748),(477,800),(414,867),(346,946),(273,1080),(-150,1190)],
        [(1036,568),(1097,548),(1237,543),(1410,569),(1616,581),(1808,607),(2000,620),(2010,750),(1880,793),(1860,844),(1740,850),(1617,808),(1462,781),(1320,723),(1230,680),(1157,645),(1092,624),(1068,604)],
        [(471,577),(568,564),(704,567),(804,583),(941,587),(1006,612),(949,631),(800,631),(704,619),(594,611),(515,599)],
        [(-150,607),(230,560),(482,543),(691,538),(704,552),(479,560),(214,584),(-100,628)],
        [(1073,532),(1208,529),(1402,534),(1478,544),(1317,550),(1188,544)],
    ]
    puddles=[[ground_from_reference(x,y) for x,y in contour] for contour in contours]
    for i,pts in enumerate(puddles):
        smooth=[]
        # Two Chaikin passes smooth a drawn polygon without generating imagery.
        for _ in range(2):
            smooth=[]
            for a,b in zip(pts,pts[1:]+pts[:1]):smooth.extend(((.75*a[0]+.25*b[0],.75*a[1]+.25*b[1]),(.25*a[0]+.75*b[0],.25*a[1]+.75*b[1])))
            pts=smooth
        batch.poly([(x,y,.027) for x,y in pts],water)
        lines.add([(x,y,.031) for x,y in pts],edge,.017,True)
    footprint_ink=material('WetFootprintInk','#43364f')
    footprint_fill=material('WetFootprintHighlight','#d1d7df')
    shoe=[(-.45,-.50),(.10,-.53),(.46,-.35),(.63,-.02),(.47,.20),(.09,.23),(-.08,.43),(-.45,.35),(-.56,.07)]
    footprints=[(937,575,20,8,-.12),(991,608,28,11,.12),(1041,642,35,14,-.1),
                (1090,681,43,17,.14),(1142,714,51,23,.18),(1126,764,57,29,-.08),
                (1248,814,80,32,.27),(1264,886,92,42,-.12),(1442,974,131,62,.35),(1465,1090,156,78,.17)]
    for i,(px,py,sx,sy,a) in enumerate(footprints):
        pts=[]
        for u,v in shoe:
            xx=u*sx;yy=v*sy
            pts.append(ground_from_reference(px+xx*math.cos(a)-yy*math.sin(a),py+xx*math.sin(a)+yy*math.cos(a)))
        if i<6:batch.poly([(x,y,.036) for x,y in pts],water)
        depth=max(.8,math.hypot(pts[0][0],pts[0][1]+9.2))
        lines.add([(x,y,.040) for x,y in pts],footprint_ink,depth/1866*1.55,True)
        if i<6:
            center=ground_from_reference(px,py)
            inner=[(center[0]+(x-center[0])*.53,center[1]+(y-center[1])*.46,.042) for x,y in pts]
            batch.poly(inner,footprint_fill)
    # Small abandoned hurdles/equipment boxes retain recognizable color notes.
    for x,col in ((6.5,p['train_dark']),(7,p['blue']),(7.5,p['brick_light'])):
        batch.box((x,24,.23),(.55,.45,.46),col)


def build_academy_track(collection_name='Academy',detail='final'):
    coll=collection(collection_name);root=empty('ENV.Academy.Root',coll);p=palette()
    b=Batch('ENV.Academy.Structures',coll,root);lines=Lines('ENV.Academy.Ink',coll,root)
    _sky(coll,root);_track(b,lines,p,coll,root);_school(b,lines,p,coll,root);_railway(b,lines,p)
    _scoreboard(b,lines,p,coll,root);_flags(b,lines,p)
    for j,(x,y,h,s) in enumerate(((-3,42,6.4,1.10),(1.8,44,6.5,1.12),(-6.5,55,6.2,1.0),(0,64,6.2,1.0),(7,67,6.4,1.0),(-9,72,6.0,1.1),(3,83,6.0,1.0),(31,40,8,1.8))):
        _tree(b,p,x,y,h,s,5190+j)
    structures=b.finish();ink=lines.finish()
    cam=camera('ENV.Camera.F975',(0,-9.2,.50),(0,0,.37),35,coll)
    return {'root':root,'collection':coll,'camera':cam,'structures':structures,'ink':ink,
            'anchors':{'hero':(-.50,0,0),'runner_start':(-.73,4.8,0),'school_front':(16,45,0),
                       'train':(-10.6,10,0),'scoreboard':(16,29,3.40)},
            'source_camera_note':'F975 reference-inspired 35mm perspective; actual visual QA required.'}


def build_cottage_courtyard(collection_name='Cottage',state='intact'):
    """Reusable real geometry set; shot matching still requires per-shot camera QA."""
    coll=collection(collection_name);root=empty('ENV.Cottage.Root',coll);p=palette()
    b=Batch('ENV.Cottage.Structures',coll,root);lines=Lines('ENV.Cottage.Ink',coll,root)
    b.box((0,5,-.12),(32,35,.24),p['soil'])
    if state!='ruins':
        b.box((-3,10,1.9),(8,5.3,3.8),p['house_wood'],p['house_wood_dark'])
        for x in [i*.42-7 for i in range(20)]:lines.add([(x,7.32,.1),(x,7.32,3.78)],p['house_wood_dark'],.018)
        for z in (.15,3.6):b.box((-3,7.27,z),(8.3,.18,.14),p['house_wood_dark'])
        b.box((-2,7.20,1.25),(1.4,.15,2.50),p['house_wood_dark'])
        for x in (-5.2,.0):
            b.box((x,7.19,2.2),(1.3,.12,1.1),p['cream_shade'])
            b.box((x,7.10,2.2),(1.1,.05,.9),p['glass_dark'])
        b.poly([(-7.6,6.75,3.9),(1.6,6.75,3.9),(1.6,10,5.65),(-7.6,10,5.65)],p['roof'])
        b.poly([(-7.6,10,5.65),(1.6,10,5.65),(1.6,13.25,3.9),(-7.6,13.25,3.9)],p['roof_shade'])
        for x in [i*.5-7.4 for i in range(18)]:lines.add([(x,6.75,3.92),(x,10,5.67),(x,13.25,3.92)],p['roof_line'],.012)
    else:
        rng=random.Random(2003)
        for i in range(60):
            x=rng.uniform(-7,1);y=rng.uniform(7,13);z=rng.uniform(.08,.5)
            a=(x,y,z);end=(x+rng.uniform(-1.5,1.5),y+rng.uniform(-1.5,1.5),z+rng.uniform(0,.35))
            b.cylinder(a,end,rng.uniform(.05,.14),p['house_wood_dark'],6)
    # Broken training monolith, a real irregular stone with seam curves.
    pts=[(2.5,5.3,.03),(4.1,5.2,.03),(4.4,6.5,.03),(2.7,6.6,.03),
         (2.6,5.4,3.5),(4.0,5.3,3.1),(4.2,6.3,3.45),(2.9,6.45,3.65)]
    for ids,m in [((0,1,5,4),p['stone']),((1,2,6,5),p['stone_dark']),((2,3,7,6),p['stone']),((3,0,4,7),p['stone_dark']),((4,5,6,7),p['stone_light'])]:b.poly([pts[i] for i in ids],m)
    lines.add([(3.2,5.29,3.4),(3.0,5.25,2.7),(3.4,5.23,2.0),(3.2,5.21,1.2),(3.55,5.19,.3)],p['stone_dark'],.022)
    b.cylinder((-6,3,.0),(-6,3,1),.85,p['stone'],16,p['stone_dark'])
    for j,(x,y) in enumerate(((6,10),(-11,8),(8,17),(-9,17))):_tree(b,p,x,y,7,1.5,300+j)
    _sky(coll,root);o=b.finish();lines.finish()
    return {'root':root,'collection':coll,'structures':o,'state':state,
            'anchors':{'hero':(0,0,0),'door':(-2,7,0),'monolith':(3.4,5.2,0)}}


def build_corridor(collection_name='Corridor',state='intact'):
    coll=collection(collection_name);root=empty('ENV.Corridor.Root',coll);p=palette()
    b=Batch('ENV.Corridor.Structures',coll,root);lines=Lines('ENV.Corridor.Ink',coll,root)
    b.box((0,12,-.08),(7,32,.16),p['cream_shade'])
    for x in (-3.5,3.5):b.box((x,12,2.4),(.22,32,4.8),p['cream'])
    b.box((0,12,4.85),(7,32,.15),p['cream_shade'])
    for y in range(-3,28,3):
        for x in (-3.32,3.32):
            b.box((x,y,1.3),(.14,1.9,2.6),p['blue_light'])
            for j in range(4):b.box((x,y-.72+j*.48,1.3),(.20,.035,2.6),p['blue'])
            for j in range(4):b.box((x+(-.13 if x>0 else .13),y-.6+j*.48,1.5),(.02,.04,.17),p['steel'])
        b.box((0,y,4.75),(1.2,.22,.07),p['cream'])
        lines.add([(-3.4,y,.015),(3.4,y,.015)],p['stone'],.014)
    if state=='damaged':
        rng=random.Random(4002)
        for i in range(45):
            x=rng.uniform(-3,3);y=rng.uniform(0,18)
            b.box((x,y,.06+rng.random()*.1),(.15+rng.random()*.3,.1+rng.random()*.35,.12+rng.random()*.15),p['stone'])
        for x in (-3.38,3.38):
            lines.add([(x,4,.2),(x,4.3,1),(x,3.7,2),(x,4.6,3),(x,4.4,4.3)],p['ink_soft'],.025)
    o=b.finish();lines.finish();return {'root':root,'collection':coll,'structures':o,'state':state}
