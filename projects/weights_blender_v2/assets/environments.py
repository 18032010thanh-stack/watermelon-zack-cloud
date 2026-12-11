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
        'train':'#4c5854','train_alt':'#596252','train_dark':'#31354d','train_rib':'#414656',
        'train_rust':'#725c58','wheel':'#292e3a','steel':'#646b70','ballast':'#706f70',
        'board':'#dec58a','board_inner':'#d4bc81','board_grid':'#9d8b64','board_text':'#6b654c',
        'blue':'#354d75','blue_light':'#7893b2','gold':'#c1a76b','flag':'#d8cda9','flag_white':'#dedfd4',
        'water_edge':'#adb7bc','house_wood':'#8b6045','house_wood_dark':'#614d3c','soil':'#9c8768',
        'stone':'#8a928b','stone_light':'#a1a697','stone_dark':'#6b746e',
    }
    return {k:material(k,v) for k,v in colors.items()}


def _sky(coll,parent,colors=('#d6d5c8','#8799b2')):
    mat=bpy.data.materials.new('ENV.HandAuthoredOvercastSky');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission')
    tc=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sep.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.45;ramp.color_ramp.elements[0].color=(*rgb(colors[0]),1)
    ramp.color_ramp.elements[1].position=.66;ramp.color_ramp.elements[1].color=(*rgb(colors[1]),1)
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
    panes=[material('AcademyWindowPane'+str(i),c) for i,c in enumerate(('#768a9c','#859bac','#6d859a','#8ba3b1'))]
    for col in range(2):
        for row in range(3):
            xx=x+(col-.5)*w*.5;zz=z+(row-1)*h/3
            batch.box((xx,y-.102,zz),(w*.5-.045,.018,h/3-.045),panes[(col+row+int(x*10))%4])
    batch.poly([(x-w*.35,y-.115,z-h*.46),(x-w*.25,y-.115,z-h*.46),
                (x-w*.08,y-.115,z+h*.46),(x-w*.18,y-.115,z+h*.46)],p['glass_light'])
    for xx in (x-w/2,x,x+w/2):batch.box((xx,y-.12,z),(.035,.03,h),p['cream'])
    for zz in (z-h/2,z-h/6,z+h/6,z+h/2):batch.box((x,y-.12,zz),(w,.03,.035),p['cream'])
    batch.box((x,y-.10,z-h/2-.12),(w+.32,.32,.09),p['cream'])
    batch.box((x,y-.10,z+h/2+.11),(w+.30,.19,.095),p['cream'])
    batch.poly([(x-.085,y-.205,z+h/2+.03),(x+.085,y-.205,z+h/2+.03),
                (x+.12,y-.205,z+h/2+.23),(x-.12,y-.205,z+h/2+.23)],p['cream_shade'])
    lines.add([(x-w/2-.12,y-.02,z-h/2-.10),(x-w/2-.12,y-.02,z+h/2+.10),(x+w/2+.12,y-.02,z+h/2+.10)],p['cream'],.014)


def _school(batch,lines,p,coll,parent):
    yf=45.;xl=4.;xr=28.;wall=9.2;back=54.
    batch.box(((xl+xr)/2,(yf+back)/2,wall/2),(xr-xl,back-yf,wall),p['brick'],p['brick_side'],p['brick_light'])
    for z in (.25,3.36,6.16,9.12):
        batch.box((16,yf-.15,z),(24.4,.32,.11 if z<9 else .22),p['cream'],p['cream_shade'])
        batch.box((xl-.11,49.5,z),(.22,9.3,.11 if z<9 else .22),p['cream_shade'])
    for i in range(64):
        x=xl+.12+i*.377
        batch.box((x,yf-.26,8.985),(.185,.25,.12),p['cream'])
    # Reference F975: the broad left wing has five tall windows; the
    # central-gable wing has smaller upper windows and a door under its clock.
    for x in (4.98,16.81,27.9):
        batch.box((x,yf-.14,4.55),(.35,.28,8.95),p['cream'])
        for zz in (.44,3.36,6.16,8.90):batch.box((x,yf-.20,zz),(.52,.34,.24),p['cream_shade'])
    # Fine horizontal masonry courses are built as shallow geometry.
    for i in range(1,38):
        z=i*.24
        lines.add([(xl+.1,yf-.008,z),(xr-.1,yf-.008,z)],p['brick_mortar'],.006)
    for row,z in enumerate((2.31,5.10,7.81)):
        for x in (7.04,9.26,11.42,13.64,15.80):
            _window(batch,lines,p,x,yf-.15,z,1.02 if row==2 else 1.12,1.58 if row==2 else 1.80)
    for x in (18.39,20.30,24.43,26.36):
        _window(batch,lines,p,x,yf-.15,7.81,.70,1.26)
        _window(batch,lines,p,x,yf-.15,5.10,.92,1.70)
        _window(batch,lines,p,x,yf-.15,2.31,1.14,1.76)
    # Main entry and small staircase, visible behind the race apparatus.
    entry=22.34
    batch.box((entry,yf-.22,1.45),(2.10,.28,2.9),p['cream_shade'])
    batch.box((entry,yf-.39,1.40),(1.85,.09,2.8),p['blue'])
    batch.box((entry,yf-.46,1.40),(.045,.035,2.80),p['cream'])
    for i in range(3):batch.box((entry,yf-.65-i*.25,.075+i*.06),(2.8,.35,.15+i*.12),p['cream_shade'])
    batch.box((entry,yf-.2,6.57),(.82,.16,.61),p['cream_shade'])
    batch.box((entry,yf-.3,6.57),(.61,.06,.43),p['glass_dark'])
    # Hipped grey roof, red central gable, white fascia and copper cupola.
    z=wall+.12
    batch.poly([(xl-.3,yf-.4,z),(xr+.3,yf-.4,z),(xr-1.4,49.5,12.2),(xl+1.4,49.5,12.2)],p['roof'])
    batch.poly([(xl+1.4,49.5,12.2),(xr-1.4,49.5,12.2),(xr+.3,back+.4,z),(xl-.3,back+.4,z)],p['roof_shade'])
    batch.poly([(xl-.3,yf-.4,z),(xl+1.4,49.5,12.2),(xl-.3,back+.4,z)],p['roof_shade'])
    for a in range(1,10):
        t=a/10
        yy=yf-.4+(49.5-yf+.4)*t;zz=z+(12.2-z)*t
        lines.add([(xl-.3+1.7*t,yy,zz+.01),(xr+.3-1.7*t,yy,zz+.01)],p['roof_line'],.008)
    # F975 measured apex x1743 and clock center x1740,y169. The cupola
    # intentionally stands left of the gable apex, as in the source drawing.
    g=22.50;gy=yf-.44;clock_x=22.34;clock_z=10.36
    batch.poly([(g-6.15,gy,9.23),(g,gy,12.15),(g+6.15,gy,9.23)],p['cream'])
    batch.poly([(g-5.53,gy-.035,9.43),(g,gy-.035,11.86),(g+5.53,gy-.035,9.43)],p['brick_light'])
    lines.add([(g-6.15,gy-.07,9.23),(g,gy-.07,12.15),(g+6.15,gy-.07,9.23)],p['cream'],.047)
    batch.cylinder((clock_x,gy-.07,clock_z),(clock_x,gy-.14,clock_z),.63,p['cream_shade'],40)
    batch.cylinder((clock_x,gy-.15,clock_z),(clock_x,gy-.18,clock_z),.49,p['cream'],40)
    # Traditional dormers on the left roof wing.
    dormer_glass=material('AcademyDormerGlass','#707e83')
    for x in (9.32,13.74):
        yy=46.6;zz=10.33
        batch.box((x,yy,zz),(1.0,1.2,1.25),p['cream_shade'])
        batch.box((x,yy-.63,zz),(.68,.06,.90),dormer_glass)
        batch.poly([(x-.72,yy-.74,zz+.64),(x,yy-.74,zz+1.00),(x+.72,yy-.74,zz+.64)],p['cream'])
        batch.poly([(x-.78,yy-.8,zz+.67),(x,yy-.8,zz+1.03),(x,yy+.75,zz+1.03),(x-.78,yy+.75,zz+.67)],p['roof_shade'])
        batch.poly([(x,yy-.8,zz+1.03),(x+.78,yy-.8,zz+.67),(x+.78,yy+.75,zz+.67),(x,yy+.75,zz+1.03)],p['roof'])
    for x in (7.15,15.85,28.20):
        batch.box((x,49.8,12.0),(.70,.90,1.7),p['brick_light'],p['brick_side'])
        batch.box((x,49.8,12.92),(.92,1.08,.17),p['cream_shade'])
    dx,dy=22.15,49.1
    batch.cylinder((dx,dy,12.15),(dx,dy,14.55),.91,p['cream_shade'],16)
    arch=material('AcademyCupolaWindowInterior','#69616c')
    for j in range(10):
        a=(j+.5)*math.tau/10;radial=Vector((math.cos(a),math.sin(a),0));tangent=Vector((-math.sin(a),math.cos(a),0))
        center=Vector((dx,dy,0))+radial*.928
        uv=[(-.245,12.55),(.245,12.55),(.245,13.86)]
        uv += [(.245*math.cos(k*math.pi/12),13.86+.245*math.sin(k*math.pi/12)) for k in range(1,13)]
        batch.poly([tuple(center+tangent*u+Vector((0,0,z))) for u,z in uv],arch)
    for j in range(10):
        a=j*math.tau/10
        x=dx+.91*math.cos(a);y=dy+.91*math.sin(a)
        batch.cylinder((x,y,12.35),(x,y,14.2),.09,p['cream'],6)
    # Dome is an explicit hemisphere mesh, with meridian linework.
    for k in range(7):
        aa=k*math.pi/14;bb=(k+1)*math.pi/14
        for j in range(20):
            a=j*math.tau/20;b=(j+1)*math.tau/20
            batch.poly([(dx+1.18*math.cos(t)*math.cos(v),dy+1.18*math.cos(t)*math.sin(v),14.15+1.30*math.sin(t)) for t,v in ((aa,a),(aa,b),(bb,b),(bb,a))],p['copper'] if j<10 else p['copper_dark'])
    dome_ink=material('AcademyCupolaTileLines','#7c8c86')
    for j in range(10):
        a=j*math.tau/10
        lines.add([(dx+1.19*math.cos(k*math.pi/28)*math.cos(a),dy+1.19*math.cos(k*math.pi/28)*math.sin(a),14.15+1.31*math.sin(k*math.pi/28)) for k in range(15)],dome_ink,.016)
    for a in (math.pi*.12,math.pi*.24,math.pi*.36):
        lines.add([(dx+1.19*math.cos(a)*math.cos(j*math.tau/40),dy+1.19*math.cos(a)*math.sin(j*math.tau/40),14.15+1.31*math.sin(a)) for j in range(40)],dome_ink,.014,True)
    batch.cylinder((dx,dy,15.2),(dx,dy,16.35),.025,p['ink_soft'],8)


def _railway(batch,lines,p):
    cx=-10.60;start=-4.;length=16.5
    rng=random.Random(975044)
    grime=[material('RailwayPigmentStain'+str(i),c) for i,c in enumerate(('#5b5d4e','#62534f','#46504c','#6b6057'))]
    panel_ink=material('RailwayPanelInk','#34354c')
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
            for q in range(6):
                cy=yy+rng.uniform(-.78,.78);top=rng.uniform(2.35,2.94);low=top-rng.uniform(.32,1.42);width=rng.uniform(.008,.032)
                left=[];right=[]
                for k in range(9):
                    z=top+(low-top)*k/8;drift=.028*math.sin(k*1.3+j+q);ww=width*(.60+.45*math.sin(k*1.8+q))
                    left.append((inner+.073,cy+drift-ww,z));right.append((inner+.073,cy+drift+ww,z))
                batch.poly(left+list(reversed(right)),grime[(j+q)%4])
            for q in range(9):
                cy=yy+rng.uniform(-.80,.80);z=rng.uniform(1.18,2.88);ww=rng.uniform(.008,.031);hh=rng.uniform(.014,.075)
                batch.poly([(inner+.074,cy-ww,z),(inner+.074,cy-ww*.4,z+hh),(inner+.074,cy+ww,z+hh*.65),(inner+.074,cy+ww*.6,z-hh*.15)],grime[(w+j+q)%4])
        batch.box((inner+.08,(y0+y1)/2,3.05),(.20,length+.10,.11),p['train_rib'])
        lines.add([(inner+.19,y0,1.0),(inner+.19,y0,3.05),(inner+.19,y1,3.05),(inner+.19,y1,1.0)],panel_ink,.023)
        for j in range(8):
            yy=y0+j*length/8
            lines.add([(inner+.20,yy,1.02),(inner+.20,yy,3.04)],panel_ink,.018)
        for yy in (y0+2.,y0+3.25,y1-3.25,y1-2.):
            for xx in (cx-1.53,cx+1.53):
                batch.cylinder((xx-.13,yy,.52),(xx+.13,yy,.52),.46,p['wheel'],18,p['train_dark'])
                batch.cylinder((xx-.15,yy,.52),(xx+.15,yy,.52),.16,p['steel'],12)
        batch.cylinder((cx,y1,.84),(cx,y1+.7,.84),.13,p['train_dark'],8)
    # Source's near white shield insignia, made from geometry on inner side.
    x=cx+1.74;yc=27.0;zc=2.0
    paper=material('RailwayPlaquePaper','#d1d0dc')
    batch.poly([(x-.005,yc-1.55,zc+.98),(x-.005,yc+1.55,zc+.98),(x-.005,yc+1.55,zc-.98),(x-.005,yc-1.55,zc-.98)],paper)
    badge=[(x,yc-.99,zc+.68),(x,yc,zc+.95),(x,yc+.99,zc+.68),(x,yc+.93,zc-.45),(x,yc,zc-.81),(x,yc-.93,zc-.45)]
    batch.poly(badge,paper);lines.add(badge,p['ink'],.045,True)
    lines.add([(x+.015,yc-.48,zc+.28),(x+.015,yc-.48,zc+.65),(x+.015,yc,zc+.39),(x+.015,yc+.45,zc+.65),(x+.015,yc+.45,zc+.28)],panel_ink,.031)
    red=material('RailwayCrestRed','#ad6052')
    for side in (-1,1):
        lines.add([(x+.015,yc+side*.54,zc+.13),(x+.015,yc+side*.27,zc-.07),(x+.015,yc+side*.52,zc-.28)],red,.031)
        lines.add([(x+.015,yc+side*.66,zc+.10),(x+.015,yc+side*.60,zc-.12),(x+.015,yc+side*.66,zc-.29)],red,.022)
    lines.add([(x+.018,yc,zc+.13),(x+.018,yc,zc-.31)],p['blue'],.034)
    for zz in (zc+.14,zc-.32):lines.add([(x+.018,yc-.15,zz),(x+.018,yc+.15,zz)],p['blue'],.024)
    oval=[(x+.016,yc+.26*math.cos(k*math.tau/20),zc-.56+.19*math.sin(k*math.tau/20)) for k in range(20)]
    lines.add(oval,panel_ink,.025,True)


def _academy_station_steps(batch,lines):
    """The receding blue-grey stepped wall visible above the left train."""
    wall=material('AcademyStationBlueWall','#77839a')
    side=material('AcademyStationBlueShade','#69758d')
    cap=material('AcademyStationStepCap','#b2957f')
    caplight=material('AcademyStationStepEdge','#c5af99')
    chalk=material('AcademyStationOldPaint','#98a0ac')
    x=-16.5
    for i in range(11):
        y=23+i*1.25;h=6.90-i*.16
        batch.box((x-.36,y+.625,h/2),(.72,1.25,h),wall,side)
        batch.box((x-.12,y+.625,h+.065),(1.22,1.25,.13),cap,caplight)
        lines.add([(x+.505,y,h+.13),(x+.505,y+1.25,h+.13)],caplight,.013)
        if i%2:
            for j in range(3):
                yy=y+.20+j*.29;z=h-.42-(j%2)*.13
                lines.add([(x+.01,yy,z),(x+.01,yy+.13,z-.015),(x+.01,yy+.24,z+.018)],chalk,.009)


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


def _closed_contour(points,steps=5):
    """Sample an authored closed contour without converting it to a circle."""
    pts=[Vector(p) for p in points];out=[]
    for i,b in enumerate(pts):
        a=pts[(i-1)%len(pts)];c=pts[(i+1)%len(pts)];d=pts[(i+2)%len(pts)]
        for j in range(steps):
            t=j/steps
            out.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)))
    return out


def _academy_tree(batch,lines,p,x,y,h=7,scale=1,seed=0,canopy_shift=0):
    """F975 foliage: layered contour meshes, retaining the real trunk footprint."""
    rng=random.Random(seed);far=y>60
    colors=('#aabda0','#b6c7a6','#9fb694','#c1cdae') if far else ('#8ca579','#9db680','#7b9c73','#abbd88')
    leaf=[material('AcademyLeafLayer'+('Far' if far else 'Near')+str(i),c) for i,c in enumerate(colors)]
    contour=material('AcademyFoliageContourFar' if far else 'AcademyFoliageContour','#a0b194' if far else '#7a8d6b')
    branch=material('AcademyBranchContour','#82786f')
    batch.cylinder((x,y,0),(x+.1,y,h*.68),.23*scale,p['bark'],9,p['bark_dark'])
    for sx,sy,sz in [(-1.6,-.1,.80),(1.55,.10,.84),(.1,.75,.92)]:
        batch.cylinder((x,y,h*.39),(x+sx*scale,y+sy*scale,h*sz),.125*scale,p['bark'],7,p['bark_dark'])
        lines.add([(x-.04,y-.15,h*.40),(x+sx*scale*.54,y-.17,h*(.40+sz)*.5),
                   (x+sx*scale,y+sy*scale-.12,h*sz)],branch,.012*scale)
    outline=[(-2.51,-.42),(-2.54,.03),(-2.39,.39),(-2.17,.59),(-2.11,.93),(-1.83,1.20),
             (-1.46,1.24),(-1.19,1.44),(-.85,1.45),(-.53,1.34),(-.20,1.42),(.14,1.27),
             (.49,1.31),(.83,1.11),(1.13,1.15),(1.45,.88),(1.52,.60),(1.84,.55),
             (2.10,.31),(2.22,-.03),(2.13,-.32),(1.92,-.57),(1.59,-.69),(1.25,-.88),
             (.84,-.84),(.54,-1.00),(.17,-.96),(-.21,-1.03),(-.55,-.90),(-.96,-1.02),
             (-1.24,-.81),(-1.64,-.86),(-1.88,-.68),(-2.21,-.71)]
    outline=[(u+rng.uniform(-.055,.055),v+rng.uniform(-.045,.045)) for u,v in outline]
    outline=_closed_contour(outline,4)
    cx=x-.28*scale;cz=h*.75+canopy_shift;front=y-1.15*scale
    def point(u,v,depth=0):return (cx+u*scale,front-depth,cz+v*scale)
    face=[point(u,v) for u,v in outline];back=[(xx,yy+.09*scale,zz) for xx,yy,zz in face]
    batch.poly(face,leaf[0]);batch.poly(list(reversed(back)),leaf[2])
    for j in range(len(face)):batch.poly([face[j],back[j],back[(j+1)%len(face)],face[(j+1)%len(face)]],leaf[2])
    lines.add(face,contour,.010*scale,True)
    # Broad hand-placed lobes have different contours and depths. Their internal
    # line breaks make a canopy, instead of a row of identical shaded spheres.
    lobes=[(-1.78,.14,.61,.58,1),(-1.28,.67,.64,.55,1),(-.66,.87,.64,.46,1),
           (.03,.70,.69,.56,1),(.74,.51,.67,.62,0),(1.44,.05,.57,.52,1),
           (-1.70,-.48,.56,.34,2),(-.95,-.47,.73,.39,0),(-.12,-.53,.78,.43,2),(.81,-.40,.68,.36,0)]
    for k,(lx,lz,rx,rz,color) in enumerate(lobes):
        raw=[]
        for j in range(13):
            a=j*math.tau/13;r=.94+.13*math.sin(j*2.2+k)+rng.uniform(-.045,.045)
            raw.append((lx+math.cos(a)*rx*r,lz+math.sin(a)*rz*r))
        pts=[point(u,v,.025+k*.002) for u,v in _closed_contour(raw,3)]
        batch.poly(pts,leaf[color])
        if k%2:lines.add(pts[8:26],contour,.0075*scale)
    # Small grouped marks sit inside the canopy, with deliberately uneven gaps.
    for k in range(190 if not far else 90):
        u=rng.uniform(-2.10,1.80);v=rng.uniform(-.70,1.05)
        if (u/2.2)**2+((v-.1)/1.10)**2>.95:continue
        if math.sin(u*5.2+v*8.4)<-.55:continue
        rr=rng.uniform(.025,.070);depth=.065+(k%5)*.001
        raw=[(u-rr,v),(u-rr*.3,v+rr*.62),(u+rr*.2,v+rr*.78),(u+rr,v+rr*.1),(u+rr*.54,v-rr*.3),(u-rr*.35,v-rr*.4)]
        batch.poly([point(a,b,depth) for a,b in raw],leaf[3 if k%4 else 2])


def _academy_clouds(coll,parent):
    """Low-contrast authored sky contours at distant depth; no image plates."""
    b=Batch('ENV.AcademyPaintedCloudContours',coll,parent)
    pitch=math.atan2(-.13,9.2);cp=math.cos(pitch);sp=math.sin(pitch)
    def xyz(px,py,y):
        dx=(px-960)/(1920*35/36);dz=(540-py)/(1920*35/36)
        t=(y+9.2)/(cp-dz*sp)
        return (dx*t,y,.5+(sp+dz*cp)*t)
    shapes=[
      ([(0,-30),(336,-25),(296,6),(355,21),(288,35),(335,52),(184,70),(115,55),(-50,58)],'#9aa8ba'),
      ([(751,-22),(1083,-23),(1180,14),(1141,29),(1012,35),(953,49),(815,34),(725,30),(781,16)],'#a1adbe'),
      ([(1425,-20),(1960,-20),(1950,56),(1800,51),(1744,68),(1562,55),(1465,42),(1375,22)],'#96a5b9'),
      ([(1200,57),(1400,48),(1581,60),(1530,87),(1397,103),(1308,106),(1186,87),(1101,101),(1079,82),(1155,73)],'#97a0af'),
      ([(54,122),(181,119),(270,105),(345,109),(399,119),(383,134),(290,142),(211,149),(102,140)],'#a6afbf'),
      ([(420,88),(529,78),(662,86),(695,96),(639,110),(548,112),(488,102),(394,102)],'#b3bcc8'),
      ([(898,124),(1042,113),(1166,121),(1222,133),(1185,145),(1074,146),(1001,139),(876,138)],'#b8c0ca'),
      ([(30,188),(186,179),(342,188),(460,181),(559,191),(535,203),(345,207),(236,200),(72,207)],'#c7cbd0'),
      ([(561,159),(697,149),(855,159),(950,154),(1024,164),(971,177),(797,179),(699,172),(561,176)],'#c7cbd0'),
      ([(600,156),(960,140),(1170,153),(1315,176),(1255,191),(1050,209),(870,214),(720,204),(540,198)],'#d1d0ce')]
    def cloud_paint(name,color,alpha):
        m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
        out=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');e.inputs[0].default_value=(*rgb(color),1)
        transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=alpha
        geo=n.new('ShaderNodeNewGeometry');mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.22,.04,.90)
        l.new(geo.outputs['Position'],mapping.inputs[0]);noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.;noise.inputs['Detail'].default_value=2.3;noise.inputs['Roughness'].default_value=.64
        l.new(mapping.outputs[0],noise.inputs['Vector']);mask=n.new('ShaderNodeValToRGB')
        mask.color_ramp.elements[0].position=.24;mask.color_ramp.elements[0].color=(.24,.24,.24,1)
        mask.color_ramp.elements[1].position=.75;mask.color_ramp.elements[1].color=(1,1,1,1)
        l.new(noise.outputs['Fac'],mask.inputs[0]);strength=n.new('ShaderNodeMath');strength.operation='MULTIPLY';strength.inputs[1].default_value=alpha
        l.new(mask.outputs[0],strength.inputs[0]);l.new(strength.outputs[0],mix.inputs[0])
        l.new(transparent.outputs[0],mix.inputs[1]);l.new(e.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0]);return m
    for i,(points,color) in enumerate(shapes):
        curve=_closed_contour(points,3)
        cx=sum(x for x,y in curve)/len(curve);cy=sum(y for x,y in curve)/len(curve)
        for k,(sx,sy,alpha) in enumerate(((1.012,1.14,.12),(1.006,1.07,.20),(1,1,.65))):
            mat=cloud_paint('AcademyCloudPaint%02d.%d'%(i,k),color,alpha)
            b.poly([xyz(cx+(x-cx)*sx,cy+(y-cy)*sy,180+i*.4-k*.02) for x,y in curve],mat)
    return b.finish()


def _academy_surface_paint(p):
    """Subtle native pigment variation on the metal panels and brick facade."""
    for key in ('train','train_alt','train_rib','brick','brick_side','brick_light','roof'):
        mat=p[key];n=mat.node_tree.nodes;l=mat.node_tree.links
        em=next((x for x in n if x.type=='EMISSION'),None)
        if em is None:continue
        geo=n.new('ShaderNodeNewGeometry');mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
        mapping.inputs[1].default_value=(1,6,.35) if key.startswith('train') else (3,3,4)
        l.new(geo.outputs['Position'],mapping.inputs[0]);noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.7;noise.inputs['Detail'].default_value=3.5
        l.new(mapping.outputs[0],noise.inputs['Vector']);r=n.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position=.15;r.color_ramp.elements[0].color=(.70,.74,.82,1)
        r.color_ramp.elements[1].position=.85;r.color_ramp.elements[1].color=(1.10,1.06,.98,1)
        l.new(noise.outputs['Fac'],r.inputs[0]);mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.55 if key.startswith('train') else .24
        mix.inputs[1].default_value=em.inputs[0].default_value;l.new(r.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],em.inputs[0])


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
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');noise=n.new('ShaderNodeTexNoise');geo=n.new('ShaderNodeNewGeometry')
    noise.inputs['Scale'].default_value=310;noise.inputs['Detail'].default_value=2;noise.inputs['Roughness'].default_value=.70
    l.new(geo.outputs['Position'],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.28;ramp.color_ramp.elements[0].color=(*rgb('#6c2a30'),1)
    ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(*rgb('#9e4540'),1)
    middle=ramp.color_ramp.elements.new(.50);middle.color=(*rgb('#8e3737'),1)
    l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs[0]);l.new(em.outputs[0],out.inputs[0])
    batch.box((2,17,-.06),(57,135,.12),trackmat)
    batch.box((23,29,.015),(25,58,.03),p['grass'])
    batch.box((23,1,.04),(25,.11,.08),p['cream_shade'])
    for x in (-9.35,-7.60,-5.85,-4.10,-2.35,-.60,1.15,2.90,4.65,6.40,8.15,9.90):
        batch.box((x,18,.008),(.065,130,.016),p['track_mark'])
    # Curved outer track bends and cross-track start lines.
    for y in (7.5,9.1,10.7):batch.box((-1.5,y,.012),(24,.055,.018),p['track_mark'])
    water=material('StillRainwater','#b7c4d0','water',.035)
    edge=material('ThinWaterMeniscus','#9daab1')
    # Measured source contours are back-projected onto the actual ground plane.
    # These are hand-authored vertices, never a source-image projection/texture.
    def ground_from_reference(px,py):
        f=1920*35/36;theta=math.atan2(.37-.5,9.2)
        v=(540-py)/f;dy=math.cos(theta)-v*math.sin(theta);dz=math.sin(theta)+v*math.cos(theta)
        distance=(.027-.5)/dz
        return (distance*(px-960)/f,-9.2+distance*dy)
    contours=[
        # Left foreground: small inlet at (650,655), bulging water finger, deep S bend.
        [(-180,709),(0,696),(79,688),(206,674),(335,654),(433,640),(528,632),(602,631),(638,632),(657,636),
         (660,642),(652,650),(648,661),(655,672),(673,681),(696,691),(705,701),(701,709),(684,718),
         (665,729),(650,744),(643,762),(641,784),(637,805),(625,833),(606,858),(576,888),(538,919),
         (491,950),(436,983),(379,1018),(320,1058),(270,1100),(-190,1200)],
        # Main right pool: detailed upper fingers and a large dry tongue entering from the right.
        [(1037,592),(1053,590),(1076,595),(1093,603),(1104,617),(1120,628),(1150,640),(1182,648),
         (1210,655),(1236,665),(1271,678),(1312,703),(1356,732),(1391,760),(1418,786),(1442,803),
         (1476,818),(1520,826),(1571,831),(1624,834),(1682,835),(1731,831),(1785,826),(1815,820),
         (1834,811),(1838,801),(1827,782),(1809,764),(1784,743),(1764,727),(1751,713),(1750,703),
         (1757,694),(1774,686),(1801,682),(1843,680),(1880,683),(1942,688),(2020,690),(2010,615),
         (1920,616),(1888,615),(1855,608),(1816,600),(1774,598),(1730,600),(1704,605),(1698,616),
         (1684,626),(1660,630),(1626,635),(1590,632),(1555,625),(1524,621),(1495,614),(1484,607),
         (1469,605),(1456,615),(1443,619),(1415,618),(1401,610),(1391,602),(1377,600),(1366,608),
         (1350,612),(1327,609),(1316,603),(1292,600),(1260,601),(1230,601),(1206,603),(1179,599),
         (1146,595),(1119,590),(1092,587),(1074,581),(1059,579),(1041,581),(1026,586)],
        # Interrupted shallow pools directly behind and under the weighted walk.
        [(410,610),(436,604),(470,599),(482,592),(515,590),(545,588),(587,581),(624,579),(659,580),
         (699,583),(734,584),(760,589),(788,584),(815,587),(838,593),(865,594),(882,598),(912,599),
         (940,601),(959,606),(962,611),(950,616),(934,616),(908,611),(883,612),(865,615),(840,613),
         (813,616),(787,616),(766,621),(737,619),(710,618),(681,614),(657,611),(636,612),(614,614),
         (587,610),(557,611),(530,614),(502,611),(470,613),(440,614)],
        [(-160,607),(-15,591),(111,576),(229,562),(345,553),(480,545),(575,540),(691,539),(703,543),
         (689,551),(605,554),(481,561),(362,571),(238,584),(125,595),(-24,614),(-160,630)],
        # Thin receding strips reflect the building without joining the big foreground pool.
        [(1048,540),(1123,538),(1210,542),(1302,548),(1380,548),(1465,553),(1532,555),(1600,558),
         (1713,565),(1820,575),(1930,585),(1930,593),(1810,583),(1705,574),(1600,570),(1493,564),
         (1372,559),(1287,556),(1190,551),(1116,546)],
        [(1091,565),(1138,566),(1180,571),(1211,576),(1230,578),(1205,580),(1172,577),(1138,574),(1102,570)],
    ]
    def sample_contour(points):
        # Smooth only the tiny corner neighbourhood IN REFERENCE PIXELS. World-space
        # Chaikin smoothing noticeably erased the shallow-water inlets in perspective.
        sampled=[]
        for i,q in enumerate(points):
            a=points[i-1];c=points[(i+1)%len(points)];r=.18
            start=(q[0]+r*(a[0]-q[0]),q[1]+r*(a[1]-q[1]));end=(q[0]+r*(c[0]-q[0]),q[1]+r*(c[1]-q[1]))
            for j in range(4):
                t=j/3
                sampled.append(((1-t)**2*start[0]+2*t*(1-t)*q[0]+t*t*end[0],(1-t)**2*start[1]+2*t*(1-t)*q[1]+t*t*end[1]))
        return sampled
    def meniscus(contour,z=.029):
        # Explicit narrow mesh strips keep projected thickness near 1–2 pixels.
        # A constant bevel in metres had become a broad white band in the foreground.
        count=len(contour)
        for i,(a,c) in enumerate(zip(contour,contour[1:]+contour[:1])):
            dx,dy=c[0]-a[0],c[1]-a[1];length=math.hypot(dx,dy)
            if length<.001:continue
            half=.48+.00055*max(0,(a[1]+c[1])/2-560);nx=-dy/length*half;ny=dx/length*half
            pts=[ground_from_reference(x,y) for x,y in ((a[0]+nx,a[1]+ny),(c[0]+nx,c[1]+ny),(c[0]-nx,c[1]-ny),(a[0]-nx,a[1]-ny))]
            batch.poly([(x,y,z) for x,y in pts],edge)
    for i,contour in enumerate(contours):
        contour=sample_contour(contour);pts=[ground_from_reference(x,y) for x,y in contour]
        batch.poly([(x,y,.027) for x,y in pts],water);meniscus(contour)
    # These dry islands are actual rubber-track faces within the water boundary.
    islands=[[(1355,670),(1371,665),(1405,667),(1450,671),(1501,675),(1546,683),(1587,694),
              (1625,706),(1657,716),(1673,722),(1653,726),(1618,726),(1577,722),(1531,713),
              (1480,702),(1436,690),(1395,679),(1369,676)],
             [(1103,609),(1118,604),(1138,607),(1148,613),(1140,618),(1124,616)],
             [(1018,597),(1030,593),(1048,595),(1057,600),(1045,604),(1029,603)]]
    for contour in islands:
        contour=sample_contour(contour);pts=[ground_from_reference(x,y) for x,y in contour]
        batch.poly([(x,y,.032) for x,y in pts],trackmat);meniscus(contour,.033)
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
    for key,color in {'brick':'#9c6a70','brick_side':'#866371','brick_light':'#a26c70',
                      'cream':'#d2c9c0','cream_shade':'#b9acaa','brick_mortar':'#936d73','bark':'#9c968f','bark_dark':'#8f8983',
                      'train':'#46504e','train_alt':'#50574e','copper':'#9eb1a0','copper_dark':'#8ea295'}.items():
        p[key]=material('Academy'+key,color)
    b=Batch('ENV.Academy.Structures',coll,root);lines=Lines('ENV.Academy.Ink',coll,root)
    _sky(coll,root,('#dadbd1','#99aabd'));_academy_clouds(coll,root);_academy_surface_paint(p)
    _track(b,lines,p,coll,root);_school(b,lines,p,coll,root);_railway(b,lines,p);_academy_station_steps(b,lines)
    _scoreboard(b,lines,p,coll,root);_flags(b,lines,p)
    for j,(x,y,h,s) in enumerate(((-3,42,6.4,1.10),(1.8,44,6.5,1.12),(-6.5,55,6.2,1.0),(0,64,6.2,1.0),(7,67,6.4,1.0),(-9,72,6.0,1.1),(3,83,6.0,1.0),(31,40,8,1.8),(-16.5,55,6.5,1.1),(-10.6,57,6.5,1.0))):
        _academy_tree(b,lines,p,x,y,h,s,5190+j,canopy_shift=-.60 if j==0 else .18 if j==1 else 0)
    structures=b.finish();ink=lines.finish()
    cam=camera('ENV.Camera.F975',(0,-9.2,.50),(0,0,.37),35,coll)
    return {'root':root,'collection':coll,'camera':cam,'structures':structures,'ink':ink,
            'anchors':{'hero':(-.50,0,0),'runner_start':(-.73,4.8,0),'school_front':(16,45,0),
                       'train':(-10.6,10,0),'scoreboard':(16,29,3.40)},
            'source_camera_note':'F975 reference-inspired 35mm perspective; actual visual QA required.'}


def _bamboo_forest(b,lines,colors,count=85,seed=812):
    rng=random.Random(seed)
    bamboo=[material('Bamboo'+str(i),c) for i,c in enumerate(colors)]
    leaf=material('BambooLeaf','#8b9a69');node=material('BambooNode','#b2ac82')
    for i in range(count):
        x=rng.uniform(-23,13);y=rng.uniform(15,34);h=rng.uniform(8,16);r=rng.uniform(.045,.115)
        bend=rng.uniform(-1.0,1.0);base=(x,y,.0);tip=(x+bend,y+rng.uniform(-.3,.4),h)
        b.cylinder(base,tip,r,bamboo[i%len(bamboo)],7)
        for k in range(1,int(h/.48)):
            zz=k*.48;u=zz/h;xx=x+bend*u
            b.cylinder((xx,y,zz-.025),(xx,y,zz+.025),r*1.08,node,7)
            if k%5==0:
                side=-1 if (i+k)%2 else 1
                branch=[(xx,y,zz),(xx+side*.4,y-.07,zz+.17),(xx+side*.8,y-.10,zz+.25)]
                lines.add(branch,bamboo[(i+1)%len(bamboo)],.008)
                for j in range(4):
                    lx=xx+side*(.22+.14*j);lz=zz+.12+.035*j
                    b.poly([(lx,y-.14,lz),(lx+side*.18,y-.17,lz+.18),(lx+side*.31,y-.14,lz+.22),(lx+side*.10,y-.13,lz+.03)],leaf)


def _well(b,lines,p,wx=-4.8,wy=-.8):
    dark=material('WellVoid','#252734');wood=material('WellRoof','#8e765b')
    wooddark=material('WellRoofDark','#51474a');mortar=material('WellMortar','#5f6770')
    b.cylinder((wx,wy,.91),(wx,wy,.94),1.05,dark,28)
    for row in range(3):
        z=.2+row*.32
        for j in range(12):
            aa=(j+(row%2)*.5)*math.tau/12;bb=aa+math.tau/12-.012
            pts=[(wx+r*math.cos(a),wy+r*math.sin(a),zz) for zz,r,a in ((z-.15,1.12,aa),(z-.15,1.12,bb),(z+.15,1.12,bb),(z+.15,1.12,aa))]
            b.poly(pts,p['stone'] if j%3 else p['stone_light']);lines.add(pts,mortar,.013,True)
            b.poly([(wx+rr*math.cos(a),wy+rr*math.sin(a),z+.15) for rr,a in ((1.12,aa),(1.12,bb),(.88,bb),(.88,aa))],p['stone_light'])
    for dx in (-1.1,1.1):
        b.box((wx+dx,wy,1.6),(.17,.21,3.2),wooddark)
        lines.add([(wx+dx-.04,wy-.12,.05),(wx+dx-.04,wy-.12,3.18)],wood,.018)
    b.box((wx,wy,2.9),(2.6,.19,.17),wooddark)
    for sy in (-1,1):
        b.poly([(wx-1.5,wy,3.6),(wx+1.5,wy,3.6),(wx+1.5,wy+sy*1.1,2.95),(wx-1.5,wy+sy*1.1,2.95)],wood)
        for j in range(9):
            xx=wx-1.5+j*.375;lines.add([(xx,wy,3.62),(xx,wy+sy*1.1,2.97)],wooddark,.021)
    b.cylinder((wx,wy-.04,.48),(wx,wy-.04,2.95),.015,p['cream_shade'],7)
    for dx,dy in ((1.55,-.8),(.8,.0)):
        b.cylinder((wx+dx,wy+dy,.06),(wx+dx,wy+dy,.49),.23,wood,12,wooddark)
        for zz in (.13,.38):
            path=[(wx+dx+.235*math.cos(j*math.tau/16),wy+dy+.235*math.sin(j*math.tau/16),zz) for j in range(16)]
            lines.add(path,wooddark,.019,True)
        lines.add([(wx+dx-.21,wy+dy,.45),(wx+dx-.17,wy+dy,.70),(wx+dx+.17,wy+dy,.70),(wx+dx+.21,wy+dy,.45)],wooddark,.016)


def _native_pigment(mats,scale=14,amount=.30,axis=(1,1,1)):
    """World-space paint variation, using Blender nodes and no image textures."""
    for mat in mats:
        if mat.get('native_pigment'):continue
        mat['native_pigment']=True
        n=mat.node_tree.nodes;l=mat.node_tree.links
        for em in list(n):
            if em.type!='EMISSION':continue
            geo=n.new('ShaderNodeNewGeometry');mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
            mapping.inputs[1].default_value=axis;l.new(geo.outputs['Position'],mapping.inputs[0])
            noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale
            noise.inputs['Detail'].default_value=3.2;noise.inputs['Roughness'].default_value=.72
            l.new(mapping.outputs[0],noise.inputs['Vector'])
            ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.50,.53,.60,1)
            ramp.color_ramp.elements[1].color=(1.16,1.12,1.06,1);l.new(noise.outputs['Fac'],ramp.inputs[0])
            mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=amount
            old=list(em.inputs['Color'].links)
            if old:l.new(old[0].from_socket,mix.inputs[1])
            else:mix.inputs[1].default_value=em.inputs['Color'].default_value
            l.new(ramp.outputs['Color'],mix.inputs[2]);l.new(mix.outputs[0],em.inputs['Color'])


def _branch_volume(batch,points,radius,mat,shade,steps=7):
    """A tapered, genuinely curved branch with a continuous polygon surface."""
    pp=[Vector(p) for p in points];path=[]
    for j in range(len(pp)-1):
        a=pp[max(0,j-1)];b=pp[j];c=pp[j+1];d=pp[min(len(pp)-1,j+2)]
        for k in range(steps):
            t=k/steps;path.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    path.append(pp[-1]);rings=[]
    for j,p in enumerate(path):
        tangent=(path[min(len(path)-1,j+1)]-path[max(0,j-1)]).normalized()
        h=Vector((0,1,0)) if abs(tangent.y)<.9 else Vector((1,0,0))
        u=tangent.cross(h).normalized();v=tangent.cross(u).normalized();r=radius*(1-.82*j/(len(path)-1))
        rings.append([p+r*(math.cos(k*math.tau/9)*u+math.sin(k*math.tau/9)*v) for k in range(9)])
    for j in range(len(rings)-1):
        for k in range(9):batch.poly([rings[j][k],rings[j][(k+1)%9],rings[j+1][(k+1)%9],rings[j+1][k]],mat if k<5 else shade)
    batch.poly(list(reversed(rings[0])),shade);batch.poly(rings[-1],mat)
    return path


def _courtyard_bamboo(b,lines,ruins=False):
    rng=random.Random(11025 if ruins else 3825)
    colors=('#727779','#89908c','#9b9d95','#687174','#a5a69c') if ruins else ('#77735f','#8b876d','#9a9575','#686859','#a49a78')
    stalk=[material('CourtBamboo'+str(ruins)+str(i),c) for i,c in enumerate(colors)]
    leaves=[material('CourtBambooLeaf'+str(ruins)+str(i),c) for i,c in enumerate(('#6c7a70','#8b9279','#a6a488') if ruins else ('#858c59','#9c9d68','#686e49'))]
    node=material('CourtBambooJoints','#a6a796' if ruins else '#b6aa7c')
    for i in range(235):
        x=rng.uniform(-29,0.0 if ruins else 5.5);y=rng.uniform(17,46)
        h=rng.uniform(11,21);r=rng.uniform(.035,.10);bend=rng.uniform(-1.0,1.0)
        b.cylinder((x,y,-.3),(x+bend,y+.15,h),r,stalk[i%5],7)
        for j in range(1,int(h/.64)):
            z=j*.64;xx=x+bend*z/h;b.cylinder((xx,y,z-.020),(xx,y,z+.020),r*1.14,node,7)
            if j%4:continue
            sign=-1 if (i+j)%2 else 1
            points=[(xx,y-.02,z),(xx+sign*.33,y-.13,z+.18),(xx+sign*.82,y-.17,z+.31)]
            lines.add(points,stalk[(i+1)%5],.008)
            for k in range(7):
                lx=xx+sign*(.14+k*.105);lz=z+.07+k*.033;flip=1 if k%2 else -1
                # Thin lanceolate leaves have a bent midrib and sharp tip.
                b.poly([(lx,y-.18,lz),(lx+sign*.07,y-.20,lz+flip*.16),
                        (lx+sign*.18,y-.20,lz+flip*.29),(lx+sign*.13,y-.19,lz+flip*.07)],leaves[(i+k)%3])


def _cottage_cherry(b,lines,ruins=False):
    bark=material('CourtCherryBark','#474252' if ruins else '#55404d')
    shade=material('CourtCherryShade','#383544' if ruins else '#3d3042')
    groove=material('CourtCherryGroove','#656071' if ruins else '#79535d')
    bud=material('CourtCherryBud','#b58a9c')
    # The ruin layout is measured separately from F11025. It retains the
    # house/well/stone footprint; the burned silhouette is a shot-specific state.
    ox,oy=(1.35,10.15) if ruins else (5.4,14.0)
    paths=[[(0,0,0),(-.25,-.1,1.8),(.3,0,3.0),(-.2,.1,4.6),(.5,.4,6.1),(.1,.7,8.1)],
           [(.1,0,2.8),(-1.3,0,3.9),(-2.5,-.2,4.7),(-4.6,-.1,5.4),(-6.6,0,6.3)],
           [(-.1,.1,4.6),(-1.2,0,5.8),(-2.7,.2,6.7),(-4.1,.3,7.9)],
           [(.1,-.1,2.8),(1.5,.3,3.9),(2.3,.7,5.4),(3.0,.9,6.4)],
           [(.4,.3,5.8),(1.4,.9,6.9),(2.7,1.4,8.0)],
           [(-2.5,-.2,4.7),(-3.3,-.2,5.8),(-4.5,-.1,6.3)]]
    for i,pts in enumerate(paths):
        sz=.64 if ruins else 1.0
        path=[(ox+x*(.70 if ruins else 1),oy+y,z*sz) for x,y,z in pts]
        samples=_branch_volume(b,path,.34 if ruins and i==0 else .53 if i==0 else .18 if ruins else .285,bark,shade)
        for side in (-1,0,1):
            lines.add([(p.x+side*.055,p.y-.20*(1-k/len(samples)),p.z) for k,p in enumerate(samples)],groove,.008)
        if ruins:continue
        for j in range(1,len(path)):
            a=Vector(path[j-1]);c=Vector(path[j])
            for k in range(3):
                p=a.lerp(c,(k+.5)/3);sg=-1 if (j+k)%2 else 1
                tip=p+Vector((sg*.55,-.04,.42))
                lines.add([tuple(p),tuple(p.lerp(tip,.6)+Vector((0,0,-.08))),tuple(tip)],bark,.019)
                for q in range(3):
                    rr=.048;center=tip+Vector((rr*math.cos(q*2.1),0,rr*math.sin(q*2.1)))
                    b.ellipsoid(tuple(center),(.055,.025,.038),[bud],7,4)


def _courtyard_ground_detail(b,lines,ruins=False):
    rng=random.Random(11125 if ruins else 3847)
    colors=('#a6a0a1','#929399','#b6acaa','#8b8b93') if ruins else ('#af8d78','#c19b7e','#967b72','#c8a58b')
    patches=[material('CourtSoilPatch'+str(ruins)+str(i),c) for i,c in enumerate(colors)]
    petals=[material('CourtPetal'+str(ruins)+str(i),c) for i,c in enumerate(('#c1b9bf','#d4c6cb','#aba8af') if ruins else ('#bc829c','#d9a0b2','#d1a4b0'))]
    grass=[material('CourtGrass'+str(ruins)+str(i),c) for i,c in enumerate(('#7f8b71','#a3ad80','#606c5c'))]
    for i in range(1100):
        x=rng.uniform(-18,18);y=rng.uniform(-13,9.5 if ruins else 19);w=rng.uniform(.08,.65);h=rng.uniform(.015,.095)
        b.poly([(x-w,y,.013),(x-.1*w,y+h,.014),(x+w,y+.3*h,.013),(x+.2*w,y-h,.013)],patches[i%4])
    for i in range(650 if ruins else 1800):
        x=rng.uniform(-14,14);y=rng.uniform(-8,9.5 if ruins else 18);r=rng.uniform(.025,.09);ang=rng.uniform(0,math.tau)
        a=Vector((math.cos(ang),math.sin(ang),0))*r;c=Vector((-math.sin(ang),math.cos(ang),0))*r*.45;p=Vector((x,y,.026))
        b.poly([tuple(p-a),tuple(p+c),tuple(p+a),tuple(p-c*.75)],petals[i%3])
    for i in range(270):
        x=rng.uniform(-15,15) if ruins else rng.uniform(-8.5,6.5)
        y=rng.uniform(-5,9.5) if ruins else rng.uniform(5.5,15)
        if -8<x<3 and 7<y<15:continue
        for j in range(4):
            zz=rng.uniform(.07,.26);xx=x+j*.035;dx=rng.uniform(-.09,.09)
            b.poly([(xx-.015,y,.02),(xx+.015,y,.02),(xx+dx,y+.01,zz),(xx+dx*.25,y,.06)],grass[(i+j)%3])
    shadow=material('CourtLongShadow','#80747e' if ruins else '#8c737d')
    for pts in [[(-10,7,.018),(6,7.7,.018),(14,2.9,.018),(12.8,2.75,.018),(5.9,7.15,.018),(-10,6.7,.018)],[(5.4,14,.019),(5.9,14,.019),(13,-6,.019),(12.6,-6,.019)]]:
        if not ruins:b.poly(pts,shadow)


def _cottage_surface_detail(b,lines):
    rng=random.Random(3826);wood=material('CourtWoodGrain','#8d6559');dark=material('CourtWoodGroove','#4d394a')
    straw=material('CourtStrawFine','#b39d6d');strawdark=material('CourtStrawShadow','#66564b')
    for x in (-7.25,-5.15,-2.9,.1,2.25):
        for j in range(7):
            dx=(j-3)*.027
            lines.add([(x+dx,7.695,.7),(x+dx+.014*math.sin(j),7.69,2),(x+dx-.015,7.695,3.98)],wood if j%3 else dark,.007)
    for j in range(12):
        z=.53+j*.022;lines.add([(-7.5,7.05,z),(-3.1,7.04,z+.012),(2.55,7.05,z-.006)],wood if j%2 else dark,.006)
    def roofz(x,t):
        u=max(t,0,(-4.1-x)/4.1,(x+.9)/4.1);return 6.2-2.05*u+.18*u**5
    for sy in (-1,1):
        for j in range(850):
            x=rng.uniform(-8.1,3.1);t=rng.uniform(.02,.94);length=rng.uniform(.025,.12)
            lines.add([(x+.018*math.sin(k*1.6+j),11+sy*(t+k*length/3)*4.1,roofz(x,t+k*length/3)+.035) for k in range(4)],straw if j%3 else strawdark,.006)
    # Radial straw fan and bundled reeds on the plaster beside the main shoji.
    fan=material('CourtReedFan','#bca18c');cx,cy,cz=1.93,7.71,3.01
    for j in range(16):
        a=-math.pi*.4+j*math.pi*1.45/15
        lines.add([(cx,cy,cz),(cx+.43*math.cos(a),cy,cz+.43*math.sin(a))],fan,.012)
    lines.add([(cx+.43*math.cos(-math.pi*.4+j*math.pi*1.45/32),cy,cz+.43*math.sin(-math.pi*.4+j*math.pi*1.45/32)) for j in range(33)],dark,.012)
    for j in range(24):
        xx=cx+(j-12)*.027;lines.add([(cx,cy,cz-.15),(xx,cy,1.90+.03*math.sin(j))],fan,.009)


def _ruin_rubble(b,lines):
    rng=random.Random(110253);char=material('RuinBurntTimber','#3e394c');edge=material('RuinCharEdge','#696373')
    chunks=[material('RuinFragment'+str(i),c) for i,c in enumerate(('#716d7d','#858190','#595968','#a29b9e'))]
    # Buckled hip rafters, burned purlins and broken ends at the original house.
    for i,x in enumerate((-7.1,-5.4,-3.6,-1.7,.4,2.1)):
        pts=[(x,7.8,.3),(x-.14,8.0,3.15),(x+.06,10.4,4.8-i*.13),(x+.34,12.6,3.5),(x+.65,14,1.1)]
        _branch_volume(b,pts,.08 if i%2 else .11,char,edge,5)
    for z,y in ((.5,8),(2.9,8.1),(4.7,10.5)):
        lines.add([(-7.2,y,z),(-3.8,y+.15,z-.04),(-.8,y-.05,z-.24),(1.2,y,z-.55)],char,.085)
    for i in range(135):
        x=rng.uniform(-7.8,2.5);y=rng.uniform(7.3,14.5);z=rng.uniform(.06,.36)
        w=rng.uniform(.18,1.0);d=rng.uniform(.15,.6);h=rng.uniform(.10,.48)
        pts=[(x-w,y-d,z),(x+w,y-d*.7,z),(x+w*.6,y+d,z),(x-w*.8,y+d,z),
             (x-w*.75,y-d*.7,z+h),(x+w*.65,y-d*.5,z+h*.8),(x+w*.45,y+d*.8,z+h*.5),(x-w*.6,y+d*.7,z+h*.7)]
        for ids in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)):
            b.poly([pts[j] for j in ids],chunks[(i+ids[0])%4])
        if i%3==0:lines.add([pts[4],pts[5],pts[6]],char,.012)
    # Fragments around the rock and scattered foundation stumps.
    for i in range(42):
        x=rng.uniform(2.5,7.4);y=rng.uniform(2.8,6.6)
        b.box((x,y,.065),(.12+rng.random()*.25,.11+rng.random()*.18,.07+rng.random()*.07),chunks[i%4],char)
    for i in range(26):
        x,y,z=_ruins_ground_at(620+i*56,704+8*math.sin(i*.7))
        b.box((x,y,.07),(.25,.23,.14),chunks[i%4],char)


def _ruins_ground_at(px,py,z=0):
    origin=Vector((-7.23088374,-15.08918874,4.88017309));yaw=.39904776;pitch=-.09895179
    forward=Vector((math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    right=Vector((math.cos(yaw),-math.sin(yaw),0));up=right.cross(forward)
    ray=forward+right*((px-960)/2200)+up*((540-py)/2200)
    return tuple(origin+ray*((z-origin.z)/ray.z))


def _ruins_backdrop(b):
    """F11025 native contour layers, projected to actual distant world depths."""
    origin=Vector((-7.23088374,-15.08918874,4.88017309));yaw=.39904776;pitch=-.09895179
    forward=Vector((math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    right=Vector((math.cos(yaw),-math.sin(yaw),0));up=right.cross(forward)
    def at(px,py,depth):
        ray=forward+right*((px-960)/2200)+up*((540-py)/2200)
        return tuple(origin+ray*((depth-origin.y)/ray.y))
    layers=[
      (68,'#b6aeba',[(-100,640),(350,599),(630,589),(815,551),(994,586),(1160,578),(1320,617),(1490,595),(1710,625),(2020,599),(2020,850),(-100,850)]),
      (62,'#a5a3b2',[(-100,694),(295,643),(520,657),(810,627),(1007,672),(1200,649),(1400,681),(1580,660),(1765,690),(2020,667),(2020,850),(-100,850)]),
      (58,'#c2bdc7',[(1490,688),(1530,638),(1580,618),(1630,616),(1670,632),(1730,638),(1790,662),(1870,662),(1980,694),(1980,765),(1490,765)])]
    for depth,color,pts in layers:b.poly([at(x,y,depth) for x,y in _closed_contour(pts,4)],material('RuinDistantLayer'+str(depth),color))
    cloud=material('RuinCloudShadow','#a4a1b0');cloudlight=material('RuinCloudLight','#b7acb9')
    contours=[[(430,208),(493,159),(656,137),(830,132),(726,153),(617,164),(581,180),(671,190),(648,213),(510,224)],
              [(739,280),(928,214),(1044,198),(978,188),(1040,172),(1109,181),(1065,197),(1150,191),(1231,210),(1370,209),(1502,177),(1705,167),(1564,190),(1490,225),(1360,247),(1224,242),(1090,233),(1084,249),(985,257),(906,273)],
              [(1180,153),(1314,113),(1430,98),(1570,60),(1797,41),(1635,75),(1497,107),(1378,130)],
              [(1018,319),(1144,293),(1258,280),(1400,287),(1353,303),(1490,316),(1693,301),(1860,289),(1980,291),(1980,335),(1760,352),(1575,341),(1400,354),(1220,338)],
              [(371,346),(482,319),(681,310),(845,329),(728,342),(669,348),(708,366),(554,364),(490,351)],
              [(485,413),(690,388),(897,378),(1024,391),(901,403),(775,414),(718,433),(620,427)],
              [(1170,450),(1415,418),(1580,423),(1740,408),(1980,415),(1980,431),(1744,432),(1575,446),(1437,442)],
              [(220,484),(383,463),(521,475),(605,469),(706,484),(535,493),(420,488)]]
    for i,pts in enumerate(contours):b.poly([at(x,y,140+i*.2) for x,y in _closed_contour(pts,4)],cloud if i%3 else cloudlight)


def _monolith_paint(b,lines,mx,my):
    rng=random.Random(6374);moss=material('MonolithLichen','#6e7d66');light=material('MonolithLichenLight','#889278')
    edge=material('MonolithCrackDark','#484956');lit=material('MonolithCrackEdge','#93969a')
    for i in range(50):
        x=mx+rng.uniform(-1.2,1.3);z=rng.choice([rng.uniform(.02,.35),rng.uniform(3.55,3.88)])
        if z>3.55 and abs(x-mx)>1.15:continue
        w=rng.uniform(.05,.25);h=rng.uniform(.025,.13)
        b.poly([(x-w,my-1.214,z),(x-w*.6,my-1.215,z+h),(x,my-1.216,z+h*.8),(x+w,my-1.215,z+h*.4),(x+w*.7,my-1.214,z-h*.5)],moss if i%3 else light)
    for i in range(16):
        x=mx+rng.uniform(-.9,.9);y=my+rng.uniform(-.6,.7);r=rng.uniform(.08,.25)
        b.poly([(x-r,y,4.257),(x-r*.4,y+r*.6,4.258),(x+r,y+r*.3,4.257),(x+r*.7,y-r*.5,4.257)],moss)
    paths=[[(mx-1.30,my-1.21,3.71),(mx-.78,my-1.218,3.48),(mx-.30,my-1.22,3.50),(mx+.25,my-1.22,3.62)],
           [(mx-.78,my-1.223,3.48),(mx-.91,my-1.223,2.94),(mx-.73,my-1.223,2.47),(mx-.83,my-1.223,.21)],
           [(mx+1.15,my-1.215,3.66),(mx+1.28,my-1.213,3.02),(mx+1.17,my-1.214,2.64)],
           [(mx+1.31,my-1.214,1.22),(mx+1.14,my-1.216,.87),(mx+1.09,my-1.217,.16)]]
    for pts in paths:
        lines.add(pts,edge,.012)
        lines.add([(x+.025,y-.003,z) for x,y,z in pts],lit,.006)


def build_cottage_courtyard(collection_name='Cottage',state='intact'):
    """Japanese timber/plaster cottage, bamboo, stone well and training monolith.

    Asset geometry is source-led. Per-shot camera/motion matching is a separate gate.
    state='burning' deliberately retains structure; the shot supplies fire FX/bakes.
    """
    if state not in ('intact','burning','ruins'):raise ValueError('Unknown cottage state')
    coll=collection(collection_name);root=empty('ENV.Cottage.Root',coll);p=palette()
    b=Batch('ENV.Cottage.Structures',coll,root);lines=Lines('ENV.Cottage.Ink',coll,root)
    timber=material('CottageTimber','#6e4b44');timberdark=material('CottageTimberShadow','#473446')
    plaster=material('CottagePlaster','#b294a0');thatch=material('MossyThatch','#979160')
    straw=material('ThatchStraw','#baa272');moss=material('RoofMoss','#7d8457')
    pane=material('WarmShoji','#f4cc94');char=material('CharredTimber','#3c3a45')
    ground=material('CourtyardSoil','#b79a83' if state=='intact' else '#aa9078' if state=='burning' else '#a29b9f')
    if state=='ruins':
        edge=[(-600,865),(-100,799),(400,751),(780,694),(1000,696),(1240,709),(1600,715),(2060,741),(2500,1600),(-600,1600)]
        b.poly([_ruins_ground_at(x,y,-.005) for x,y in edge],ground)
    else:b.box((0,7,-.10),(55,45,.2),ground)
    rng=random.Random(812)
    for i in range(70):
        x=rng.uniform(-17,17);y=rng.uniform(-8,23)
        c=p['soil'] if i%2 else p['cream_shade']
        points=[(x,y,.009),(x+rng.uniform(.2,1.3),y-.1,.009),(x+rng.uniform(.4,1.4),y+.05,.009),(x+.1,y+.13,.009)]
        b.poly(points,c)
    if state=='burning':_bamboo_forest(b,lines,('#6f7655','#858966','#949071','#72745f'),100)
    else:_courtyard_bamboo(b,lines,state=='ruins')
    cx,fy,back=-2.5,8.,14.
    b.box((cx,11,.3),(10.1,7.4,.60),timberdark)
    if state!='ruins':
        # Real open passage through the cottage. Separate wall volumes leave a
        # doorway, rather than covering the opening with a flat dark rectangle.
        for yy in (fy,back):
            b.box((-5.12,yy,2.35),(4.26,.14,3.5),plaster)
            b.box((.48,yy,2.35),(3.54,.14,3.5),plaster)
            b.box((-2.10,yy,3.91),(1.78,.16,.39),plaster)
        b.box((-7.25,11,2.35),(.16,6,3.5),plaster)
        b.box((2.25,11,2.35),(.16,6,3.5),plaster)
        inside=material('CottageInteriorWood','#594347')
        for j in range(19):
            b.box((-2.1,8.05+j*.31,.65),(1.80,.29,.06),inside,timberdark)
            if j%3==0:lines.add([(-2.9,8.04+j*.31,.686),(-1.30,8.04+j*.31,.686)],timberdark,.008)
        for x in (-2.98,-1.23):
            b.box((x,fy-.17,2.22),(.11,.27,3.23),timber,timberdark)
            lines.add([(x-.05,fy-.32,.65),(x-.03,fy-.32,2.1),(x-.06,fy-.32,3.83)],timberdark,.012)
        b.box((-2.10,fy-.17,3.80),(1.87,.27,.13),timberdark)
        b.box((cx,fy-.28,.58),(10.4,1.25,.15),timber)
        for i in range(26):b.box((cx-5+i*.4,fy-.28,.67),(.37,1.3,.035),timber)
        for x in (-7.25,-5.15,-2.9,.1,2.25):
            for y in (fy-.18,back):
                b.cylinder((x,y,.1),(x-.07,y,4.2),.12,timber,7,timberdark)
                lines.add([(x-.09,y-.13,.7),(x-.08,y-.13,2.1),(x-.17,y-.13,3.5)],timberdark,.018)
        for z in (.8,1.55,3.85,4.15):
            if z<3.8:
                b.box((-5.2,fy-.1,z),(4.3,.21,.14),timberdark)
                b.box((.56,fy-.1,z),(3.6,.21,.14),timberdark)
            else:b.box((cx,fy-.1,z),(9.8,.21,.14),timberdark)
        for x in (-7.25,2.25):
            b.box((x,11,2.3),(.16,6.2,3.8),plaster)
            b.box((x,11,1.1),(.19,6.2,.8),timber)
            for yy in (8,11,14):b.box((x,yy,2.3),(.22,.16,3.8),timberdark)
            for zz in (.8,3.85):b.box((x,11,zz),(.22,6.2,.16),timberdark)
        # Wooden lower wainscot and warm gridded shoji panes.
        for x in [-7.1+i*.23 for i in range(41)]:
            if -3.08<x<-1.12:continue
            b.box((x,fy-.13,1.12),(.20,.055,.72),timber)
        for x in (-4.6,.55):
            w=2.05 if state=='intact' else 1.8;h=1.93 if state=='intact' else 2.70;z=2.35
            b.box((x,fy-.21,z),(w+.18,.12,h+.17),timberdark)
            b.box((x,fy-.29,z),(w,.035,h),pane)
            count_x=7 if state=='intact' else 5;count_z=7 if state=='intact' else 9
            for j in range(count_x):b.box((x-w/2+j*w/(count_x-1),fy-.32,z),(.042,.045,h),timberdark)
            for j in range(count_z):b.box((x,fy-.32,z-h/2+j*h/(count_z-1)),(w,.045,.042),timberdark)
        # Small left window with draped cloth, plus the rolled/shoved panel and
        # piled books visible inside the open passage in the fire views.
        wx=-6.33;b.box((wx,fy-.21,2.90),(1.46,.12,1.72),timberdark)
        b.box((wx,fy-.29,2.90),(1.27,.035,1.53),pane)
        for j in range(5):b.box((wx-.635+j*.3175,fy-.32,2.90),(.035,.045,1.53),timberdark)
        for j in range(5):b.box((wx,fy-.32,2.135+j*.3825),(1.27,.045,.035),timberdark)
        cloth=material('CottageDrapedCloth','#7e808a');clothshade=material('CottageDrapedClothShade','#5e6573')
        for side in (-1,1):
            for j in range(12):
                u0=j/12;u1=(j+1)/12
                x0=wx+side*(.11+u0*.66);x1=wx+side*(.11+u1*.66)
                y0=fy-.41+.025*math.sin(u0*math.pi*6);y1=fy-.41+.025*math.sin(u1*math.pi*6)
                low0=2.10+.22*(1-u0)**2;low1=2.10+.22*(1-u1)**2
                b.poly([(x0,y0,3.76),(x1,y1,3.76),(x1,y1,low1),(x0,y0,low0)],cloth if j%4<2 else clothshade)
        b.box((-2.72,8.37,1.57),(.45,.10,1.75),clothshade,timberdark)
        for k in range(6):lines.add([(-2.94+k*.075,8.306,.71),(-2.92+k*.075,8.306,2.43)],cloth,.012)
        bookpaper=material('CottageBookPaper','#d7bea1');bookcover=material('CottageBookCover','#8a6858')
        for j in range(5):
            x=-1.38+.04*math.sin(j);z=.73+j*.105
            b.box((x,8.39,z),(.49,.36,.075),bookpaper)
            b.box((x,8.39,z+.04),(.54,.39,.025),bookcover)
        # Thick moss-and-straw hipped roof with an authored curved eave profile.
        roof_x0,roof_x1=-8.2,3.2;ridge_y=11.;ridge_z=6.2
        ridge_x0,ridge_x1=-4.1,-.9
        def cottage_roof_z(x,t):
            hip=max(0,(ridge_x0-x)/4.1,(x-ridge_x1)/4.1)
            u=max(t,hip)
            return ridge_z-2.05*u+.18*u**5
        for sy in (-1,1):
            for i in range(38):
                x0=roof_x0+(roof_x1-roof_x0)*i/38;x1=roof_x0+(roof_x1-roof_x0)*(i+1)/38
                for j in range(16):
                    t0=j/16;t1=(j+1)/16
                    y0=ridge_y+sy*t0*4.1;y1=ridge_y+sy*t1*4.1
                    b.poly([(x0,y0,cottage_roof_z(x0,t0)),(x1,y0,cottage_roof_z(x1,t0)),
                            (x1,y1,cottage_roof_z(x1,t1)),(x0,y1,cottage_roof_z(x0,t1))],thatch if (i+j)%5 else moss)
        for xx in (roof_x0,roof_x1):
            b.box((xx,ridge_y,4.20),(.28,8.25,.32),moss)
            for j in range(80):
                yy=ridge_y-4.1+j*8.2/80
                lines.add([(xx,yy,4.26),(xx+(-.10 if xx<0 else .10),yy+.03,3.91+rng.uniform(-.09,.07))],straw,.008)
        for sy in (-1,1):
            ey=ridge_y+sy*4.1
            b.box((cx,ey,4.20),(11.5,.28,.32),moss)
            underside=material('CottageThatchUnderside','#584747')
            for i in range(150):
                x0=roof_x0+i*11.4/150;x1=x0+11.4/150+.009
                bottom=3.84+rng.uniform(-.09,.13)
                b.poly([(x0,ey+sy*.15,4.24),(x1,ey+sy*.15,4.24),(x1,ey+sy*.17,bottom),(x0,ey+sy*.17,bottom-.05)],underside)
            for i in range(135):
                x=roof_x0+.08+i*(11.35/135);drop=rng.uniform(.16,.45)
                lines.add([(x,ey-.04*sy,4.22),(x+rng.uniform(-.05,.05),ey+.13*sy,4.02-drop)],straw,.010)
            for i in range(34):
                x=roof_x0+i*.345
                rx=max(ridge_x0,min(ridge_x1,x));mx=x*.42+rx*.58
                lines.add([(x,ey,4.32),(mx,ridge_y+sy*1.7,cottage_roof_z(mx,1.7/4.1)+.03),(rx,ridge_y,6.23)],straw,.012)
        # Lantern: real ribbed vessel with emissive paper, not an image card.
        lx,ly,lz=1.3,fy-.6,3.30
        lines.add([(lx,ly,4.15),(lx,ly,3.70)],timberdark,.013)
        b.ellipsoid((lx,ly,lz),(.32,.32,.47),[pane],18,10)
        for k in range(5):
            z=lz-.38+k*.19;radius=.32*math.sqrt(max(0,1-((z-lz)/.47)**2))
            lines.add([(lx+radius*math.cos(j*math.tau/18),ly+radius*math.sin(j*math.tau/18),z) for j in range(18)],timberdark,.016,True)
        for j in range(8):
            a=j*math.tau/8
            lines.add([(lx+.32*math.cos(t)*math.cos(a),ly+.32*math.cos(t)*math.sin(a),lz+.47*math.sin(t)) for t in [-math.pi/2+k*math.pi/16 for k in range(17)]],timberdark,.012)
        # Bound reeds hanging beneath the lantern; their fan silhouette is
        # visible alongside the shoji in both the warm and burning reference.
        reeds=material('CottageBoundReeds','#8c7466')
        for j in range(21):
            u=(j-10)/10
            lines.add([(1.45,fy-.61,2.9),(1.45+u*.05,fy-.62,2.5),(1.45+u*.26,fy-.62,1.74+.04*math.cos(j))],reeds,.010)
        for zz in (2.56,2.66):lines.add([(1.38,fy-.64,zz),(1.52,fy-.64,zz)],timberdark,.018)
        # Split logs run across the side wall, exposing their long grain to the
        # courtyard. Irregular polygon ends replace the conspicuous round rings
        # of the early block-in; source logs are split, offset and tightly stacked.
        logend=material('CottageSplitWoodEnd','#aa8d77')
        logedge=material('CottageSplitWoodGrain','#56424a')
        logmats=[material('CottageStackedWood%02d'%i,c) for i,c in enumerate(('#785a56','#82675d','#695153','#917269'))]
        for row in range(11):
            for j in range(6):
                yy=8.50+j*.245+(row%2)*.10;zz=.19+row*.205
                xa=2.58+rng.uniform(-.10,.08);xb=4.66+rng.uniform(-.14,.20)
                ry=rng.uniform(.105,.124);rz=rng.uniform(.082,.103)
                ring=[(yy+ry*math.cos(k*math.tau/7)*(1+rng.uniform(-.12,.12)),
                       zz+rz*math.sin(k*math.tau/7)*(1+rng.uniform(-.13,.13))) for k in range(7)]
                # One side is a flat split rather than a regular circular trunk.
                ring[1]=(ring[1][0],zz+rz*.62);ring[2]=(ring[2][0],zz+rz*.62)
                b.poly([(xa,y,z) for y,z in reversed(ring)],logend)
                b.poly([(xb,y,z) for y,z in ring],logend)
                for k in range(7):
                    y0,z0=ring[k];y1,z1=ring[(k+1)%7]
                    b.poly([(xa,y0,z0),(xb,y0,z0),(xb,y1,z1),(xa,y1,z1)],logmats[(row+j+k)%4])
                if j==0:
                    for k in range(2):
                        z=zz+(k-.5)*rz*.72
                        lines.add([(xa+.06,yy-ry-.008,z),(xa+.65,yy-ry-.011,z+.015),
                                   (xb-.07,yy-ry-.008,z-.008)],logedge,.006)
                # Short split cracks are seen on the end face; no concentric disc.
                lines.add([(xb+.004,yy-ry*.65,zz+rz*.36),(xb+.004,yy,zz-rz*.08),
                           (xb+.004,yy+ry*.41,zz-rz*.35)],logedge,.007)
        b.box((4.82,8.34,1.16),(.085,.12,2.33),timberdark)
        # Petal geometry and grasses remain separate from the characters.
        petal=material('FallenPetal','#c38c9e')
        for i in range(100):
            x=rng.uniform(-11,10);y=rng.uniform(-5,13);r=rng.uniform(.025,.06)
            b.poly([(x-r,y,.02),(x,y+r*.6,.02),(x+r,y,.02),(x,y-r*.6,.02)],petal)
    else:
        for i in range(85):
            x=rng.uniform(-7,2);y=rng.uniform(8,14);z=rng.uniform(.08,.40)
            b.cylinder((x,y,z),(x+rng.uniform(-1.8,1.8),y+rng.uniform(-1.8,1.8),z+rng.uniform(0,.28)),rng.uniform(.06,.13),char,6)
        for x,z in ((-7.2,3.7),(-5.1,4.1),(-2.8,3.4),(.1,3.1),(2.2,2.4)):
            b.cylinder((x,8,.15),(x+.15,8.1,z),.11,char,7)
        _ruin_rubble(b,lines)
        _cottage_cherry(b,lines,True)
        _ruins_backdrop(b)
    # Broad, chipped monolith with a major fissure and subsidiary fractures.
    mx,my=6.4,8.;ring=[(-1.45,-1.15),(1.15,-1.2),(1.65,-.72),(1.7,.8),(.95,1.35),(-1.3,1.3),(-1.7,.6),(-1.7,-.65)]
    levels=[(.0,1.0),(.6,1.0),(3.75,.93),(4.25,.73)]
    stone=material('MonolithGrey','#77818d');stone_dark=material('MonolithShade','#65707c');stone_top=material('MonolithTop','#8b9697')
    for k in range(len(levels)-1):
        z0,s0=levels[k];z1,s1=levels[k+1]
        for j in range(8):
            a=ring[j];c=ring[(j+1)%8]
            b.poly([(mx+a[0]*s0,my+a[1]*s0,z0),(mx+c[0]*s0,my+c[1]*s0,z0),(mx+c[0]*s1,my+c[1]*s1,z1),(mx+a[0]*s1,my+a[1]*s1,z1)],stone if j<3 else stone_dark)
    b.poly([(mx+x*.73,my+y*.73,4.25) for x,y in ring],stone_top)
    crack=[(mx+.3,my-1.18,3.93),(mx+.25,my-1.20,3.55),(mx-.02,my-1.21,3.19),(mx+.01,my-1.21,2.85),(mx-.4,my-1.20,2.32),(mx-.39,my-1.20,2.1),(mx-.65,my-1.18,1.6)]
    lines.add(crack,p['ink_soft'],.024)
    lines.add([(mx-1.30,my-1.15,3.75),(mx-.8,my-1.22,3.40),(mx-.75,my-1.23,2.7),(mx-.25,my-1.23,2.2)],stone_dark,.014)
    _well(b,lines,p)
    if state=='burning':_tree(b,p,5.4,14.,8,1.6,300)
    elif state=='intact':
        _cottage_cherry(b,lines)
        _cottage_surface_detail(b,lines)
    if state!='burning':
        _courtyard_ground_detail(b,lines,state=='ruins')
        _monolith_paint(b,lines,mx,my)
        _native_pigment([ground,stone,stone_dark,stone_top,plaster,thatch,straw,moss,timber,timberdark,p['stone'],p['stone_light'],p['stone_dark']],18,.37,(1.0,1.0,2.0))
    _sky(coll,root,('#ddbdc4','#aea7b5') if state=='ruins' else ('#ddd1b3','#aa9c8c'))
    monolith_objects=[]
    if state!='burning':
        rock=Batch('ENV.Cottage.Monolith',coll,root);keep_faces=[];keep_indices=[]
        for face,index in zip(b.faces,b.indices):
            mat=b.materials[index]
            if mat.name.startswith('ENV.Monolith'):rock.poly([b.vertices[j] for j in face],mat)
            else:keep_faces.append(face);keep_indices.append(index)
        b.faces=keep_faces;b.indices=keep_indices;monolith_objects.append(rock.finish())
    o=b.finish();ink_objects=lines.finish()
    if state!='burning':
        monolith_objects.extend(obj for obj in ink_objects if any(mat and mat.name.startswith(('ENV.Monolith','ENV.ink_soft')) for mat in obj.data.materials))
    cam=camera('ENV.Camera.Cottage',(10,-12,2.0),(-1,8,2.0),42,coll)
    if state=='intact':
        cam.location=(8,-4,.5);cam.rotation_euler=(Vector((-1.6,8,1.42))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=37
    elif state=='ruins':
        cam.location=(-7.23088374,-15.08918874,4.88017309);cam.rotation_euler=(Vector((.5019254,3.2492912,2.9043654))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=41.25
    return {'root':root,'collection':coll,'structures':o,'state':state,
            'anchors':{'hero':(0,0,0),'door':(-2.1,7.7,.65),'teacher':(-4.2,7.2,.65),
                       'monolith_front':(6.4,6.8,0),'well':(-4.8,-.8,0)},
            'camera':cam,
            'reference_frame':11025 if state=='ruins' else 3825 if state=='intact' else 8175,
            'monolith_objects':monolith_objects,
            'reference_hidden_objects':monolith_objects if state=='intact' else [],
            'qa_status':'Geometry built from source features; per-shot composition not approved.'}


def build_corridor(collection_name='Corridor',state='intact'):
    if state not in ('intact','damaged'):raise ValueError('Unknown corridor state')
    ctx=build_locker_room(collection_name,open_locker=22,state=state)
    cam=ctx['camera'];cam.location=(-6,4.5,2.8)
    cam.rotation_euler=(Vector((.3,8,.3))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=34
    ctx.update(state=state,reference_frame=25425,anchors={'hero':(-2.8,3.8,0),'sprinter':(-.5,5.8,0),'hand_foreground':(-4.2,3.5,2.7)})
    ctx['qa_status']='Native locker/corridor geometry, measured F25425 layout; visual review still required.'
    return ctx


def build_locker_room(collection_name='LockerRoom',open_locker=22,state='intact'):
    """Long grey-blue ventilated locker wall and cream/blue checker floor."""
    coll=collection(collection_name);root=empty('ENV.LockerRoom.Root',coll);p=palette()
    b=Batch('ENV.LockerRoom.Structures',coll,root);lines=Lines('ENV.LockerRoom.Ink',coll,root)
    wall=material('LockerWall','#d7c9a8');door=material('LockerDoor','#9aabbc')
    side=material('LockerSide','#7c8e9f');recess=material('LockerRecess','#414c61')
    label=material('LockerLabel','#e7e2d4');floorblue=material('FloorBlue','#b7c1d0')
    floorgold=material('FloorGold','#d6c8a4');floorcream=material('FloorCream','#e8e1ca')
    b.box((0,8.50,2.6),(27,.3,5.2),wall)
    b.box((0,8.30,2.98),(27,.08,.08),p['blue'])
    b.box((0,8.18,.065),(27,.11,.13),recess)
    for ix in range(-15,16):
        for iy in range(-12,10):
            mat=(floorcream,floorgold,floorblue)[(ix+2*iy)%3]
            b.box((ix*1.35,iy*1.35,-.035),(1.346,1.346,.07),mat)
    stripe=material('LockerPaintReflection','#9eafbf');seam=material('LockerWallJoint','#c0b59e')
    for x in (-2.2,-1.65,-1.1,-.55,0,.55,1.1,1.65):
        b.box((x,8.315,4.2),(.026,.03,2.55),seam)
    for i in range(42):
        x=-12.8+i*.61;w=.58;h=3.45 if state=='damaged' else 2.7;y=8.08
        handle_z=1.90 if state=='damaged' else 1.36
        b.box((x,y+.08,h/2+.12),(w,.43,h),side,recess)
        if i==open_locker:
            b.box((x,y-.15,h/2+.12),(w-.04,.08,h-.06),recess)
            doorbatch=Batch('ENV.LockerRoom.OpenDoor',coll,root)
            # Local hinge at left edge, real door rotated out into the room.
            doorbatch.box((w/2,-.025,h/2),(.57,.05,h-.03),door,side)
            for z in (h-.18,h-.225,h-.27,h-.315,h-.36,.18,.225,.27,.315,.36):doorbatch.box((w/2,-.055,z),(.35,.025,.022),recess)
            doorbatch.box((w/2,-.055,h-.52),(.33,.025,.085),label)
            doorbatch.box((w-.08,-.065,handle_z-.11),(.045,.045,.25),recess)
            obj=doorbatch.finish();obj.location=(x-w/2,y-.19,.12);obj.rotation_euler.z=-.95
        else:
            b.box((x,y-.18,h/2+.12),(w-.045,.055,h-.035),door,side)
            b.poly([(x-w*.30,y-.210,.20),(x-w*.13,y-.211,.20),(x+w*.05,y-.211,h+.07),(x-w*.13,y-.210,h+.07)],stripe)
            for z in (h-.18,h-.225,h-.27,h-.315,h-.36,.18,.225,.27,.315,.36):b.box((x,y-.225,z+.12),(.35,.025,.022),recess)
            b.box((x,y-.224,h-.40),(.37,.024,.115),side)
            b.box((x,y-.24,h-.40),(.33,.024,.075),label if i%9 else p['gold'])
            b.box((x+w/2-.10,y-.235,handle_z),(.045,.035,.25),recess)
            b.box((x+w/2-.10,y-.258,handle_z),(.015,.025,.20),label)
            lines.add([(x-w/2+.02,y-.216,.14),(x-w/2+.02,y-.216,h+.10)],recess,.010)
    b.box((0,4,6.1),(28,13,.15),floorcream)
    for x in (-8,-3,2,7):
        b.box((x,4.5,5.98),(2.5,.24,.09),label)
        b.box((x,4.5,6.05),(2.7,.35,.08),side)
    _native_pigment([wall,door,side,floorblue,floorgold,floorcream],1.7,.16,(.5,1,2.0))
    if state=='damaged':
        rng=random.Random(25425);brick=material('CorridorLooseBrick','#954e66');brickside=material('CorridorBrickShade','#6c3d59')
        plaster=material('CorridorBrokenPlaster','#b5a5bc');plasterside=material('CorridorPlasterEdge','#7f738f');edge=material('CorridorDamageInk','#46425c')
        for i in range(82):
            x=rng.uniform(-5,11);y=rng.uniform(-1,7.5);a=rng.uniform(0,math.tau)
            w=rng.uniform(.11,.35);d=rng.uniform(.075,.20);h=rng.uniform(.065,.19)
            pts=[]
            for z in (.035,.035+h):
                for u,v in ((-w,-d),(w,-d),(w,d),(-w,d)):
                    pts.append((x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),z))
            for ids in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)):
                b.poly([pts[j] for j in ids],brick if ids[0] in (0,4) else brickside)
            lines.add([pts[4],pts[5],pts[6],pts[7]],edge,.011,True)
        for i in range(16):
            x=rng.uniform(-2,10);y=rng.uniform(-1,6);r=rng.uniform(.35,1.1);a=rng.random()*math.tau
            top=[]
            for j in range(6):
                t=a+j*math.tau/6;rr=r*rng.uniform(.72,1.1)
                top.append((x+rr*math.cos(t),y+rr*math.sin(t),.05+.08*(j%2)))
            b.poly(top,plaster);lines.add(top,edge,.014,True)
            for j in range(6):
                aa=top[j];cc=top[(j+1)%6]
                b.poly([aa,cc,(cc[0],cc[1],.025),(aa[0],aa[1],.025)],plasterside)
        # Exposed brick jamb and damaged low wall beyond the locker bank.
        wallbrick=material('CorridorExposedBrick','#b4a4a7');mortar=material('CorridorBrickMortar','#d0bdba')
        b.box((13.05,4.8,2.6),(.25,7.4,5.2),wall)
        b.box((12.895,5.1,1.45),(.035,1.65,2.9),p['blue_light'])
        b.box((13.0,7.7,2.8),(.18,2.4,5.6),mortar)
        for j in range(28):
            z=.1+j*.2
            for k in range(4):
                yy=6.65+k*.55+(j%2)*.275
                if yy<8.8:b.box((12.895,yy,z),(.02,.515,.17),wallbrick)
    o=b.finish();lines.finish()
    return {'root':root,'collection':coll,'structures':o,'open_locker_index':open_locker,
            'camera':camera('ENV.Camera.LockerReference',(-4,.5,.3),(0,7.5,1.65),35,coll),
            'anchors':{'giant':(-1.75,3.75,0),'thrower':(4.0,5.5,0)},'state':state,'reference_frame':14325,
            'qa_status':'Actual vented locker geometry and open door; camera and actors not yet matched.'}
