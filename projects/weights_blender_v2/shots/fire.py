"""C03 five-shot sequence: authored Blender sets, actors and flame deformation.

Source [7980,8190), five measured cuts. Actor rigs are built lazily when A/B/D
is first requested. Meshes, props, camera, focus and shaders are editable keys.
"""
from __future__ import annotations
import math
import random
import bpy
import bmesh
from mathutils import Vector
from assets.environments import build_cottage_courtyard
from assets.environment_helpers import Batch, Lines, material, rgb, camera, look_at

FPS=30
SUPPORTED_RANGES=((7980,8190),)
ENVIRONMENT_RANGES=((8076,8133),(8155,8190))
ACTOR_RANGES=((7980,8021),(8021,8076),(8133,8155))
CONFORM={
    'source_start_frame':7980,'source_end_exclusive':8190,'fps':30,
    'cuts':[8021,8076,8133,8155],
    'supported_ranges':[list(r) for r in SUPPORTED_RANGES],
    'actor_ranges':[list(r) for r in ACTOR_RANGES],
    'unbuilt_actor_ranges':[],
    'notes':'Exact adjacent-frame cut review; 7994–8000 and8166–8174 changes are motion, not extra cuts.'
}


def clamp(x,a=0.,b=1.):return min(b,max(a,x))
def smooth(x):
    x=clamp(x);return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t


def _drop_env_parts(env):
    """Remove incompatible leafy tree/monolith from this shot instance only."""
    removed=[]
    for obj in env['collection'].objects:
        if obj.type=='MESH':
            ids=set()
            for i,m in enumerate(obj.data.materials):
                if m and (m.name.startswith(('ENV.FoliagePaintedNormals','ENV.LeafDetail','ENV.Monolith','ENV.bark'))):ids.add(i)
            if ids:
                bm=bmesh.new();bm.from_mesh(obj.data)
                bad=[f for f in bm.faces if f.material_index in ids]
                bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(obj.data);bm.free();obj.data.update()
                removed.append((obj.name,len(bad)))
            bamboo_ids={i for i,m in enumerate(obj.data.materials) if m and m.name.startswith('ENV.Bamboo')}
            if bamboo_ids:
                bm=bmesh.new();bm.from_mesh(obj.data)
                bad=[f for f in bm.faces if f.material_index in bamboo_ids and f.calc_center_median().x>6.9]
                bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(obj.data);bm.free();obj.data.update()
        elif obj.type=='CURVE':
            if any(m and m.name.startswith(('ENV.Monolith','ENV.ink_soft')) for m in obj.data.materials):obj.hide_render=True
    return removed


def _night_palette(env):
    seen=set();glow_nodes=[]
    for obj in env['collection'].objects:
        for mat in getattr(obj.data,'materials',[]):
            if not mat or mat.name in seen:continue
            seen.add(mat.name)
            if 'HandAuthoredOvercastSky' in mat.name:
                for node in mat.node_tree.nodes:
                    if node.type=='VALTORGB' and len(node.color_ramp.elements)==2 and node.color_ramp.elements[1].position>.6:
                        node.color_ramp.elements[0].color=(*rgb('#3c5184'),1)
                        node.color_ramp.elements[1].color=(*rgb('#1e2852'),1)
                    if node.type=='MIX_RGB':node.inputs[2].default_value=(*rgb('#44537a'),1)
                continue
            for node in mat.node_tree.nodes:
                if node.type!='EMISSION':continue
                c=list(node.inputs['Color'].default_value)
                c=[c[0]*.23+.006,c[1]*.16+.003,c[2]*.40+.014,1]
                node.inputs['Color'].default_value=c
                if 'WarmShoji' in mat.name:node.inputs['Color'].default_value=(*rgb('#5d456e'),1)
                if 'CottagePlaster' in mat.name:node.inputs['Color'].default_value=(*rgb('#685273'),1)
                if 'MossyThatch' in mat.name:node.inputs['Color'].default_value=(*rgb('#565243'),1)
                if 'RoofMoss' in mat.name:node.inputs['Color'].default_value=(*rgb('#454d3e'),1)
                if 'CottageTimber' in mat.name:node.inputs['Color'].default_value=(*rgb('#3e253d' if 'Shadow' in mat.name else '#57364c'),1)
                if 'CottageStackedWood' in mat.name:node.inputs['Color'].default_value=(*rgb(('#5f5260','#695867','#514958','#706071')[int(mat.name[-2:])%4] if mat.name[-2:].isdigit() else '#5f5260'),1)
                if 'CottageSplitWoodEnd' in mat.name:node.inputs['Color'].default_value=(*rgb('#706475'),1)
                if 'CottageSplitWoodGrain' in mat.name:node.inputs['Color'].default_value=(*rgb('#3c354a'),1)
                if any(s in mat.name for s in ('Cottage','Shoji','Thatch','RoofMoss')) and not any(s in mat.name for s in ('CottageStackedWood','CottageSplitWood')):
                    nodes=mat.node_tree.nodes;links=mat.node_tree.links
                    geo=nodes.new('ShaderNodeNewGeometry')
                    dist=nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(3.2,7.0,3.0)
                    links.new(geo.outputs['Position'],dist.inputs[0])
                    fall=nodes.new('ShaderNodeMapRange');fall.inputs['From Min'].default_value=0;fall.inputs['From Max'].default_value=10
                    fall.inputs['To Min'].default_value=1;fall.inputs['To Max'].default_value=0;fall.clamp=True;links.new(dist.outputs['Value'],fall.inputs['Value'])
                    strength=nodes.new('ShaderNodeMath');strength.operation='MULTIPLY';strength.inputs[1].default_value=.55;links.new(fall.outputs['Result'],strength.inputs[0])
                    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[1].default_value=node.inputs['Color'].default_value
                    warm='#ad5c35' if 'Timber' not in mat.name else '#5d2e2b'
                    mix.inputs[2].default_value=(*rgb(warm),1);links.new(strength.outputs[0],mix.inputs[0]);links.new(mix.outputs[0],node.inputs['Color'])
                    glow_nodes.append(strength)
    world=bpy.context.scene.world
    if world and world.use_nodes:
        bg=world.node_tree.nodes.get('Background')
        if bg:bg.inputs['Color'].default_value=(*rgb('#182244'),1);bg.inputs['Strength'].default_value=.2
    return glow_nodes


def _catmull(points,steps=5):
    p=[Vector(v) for v in points];result=[]
    for i in range(len(p)-1):
        a=p[max(0,i-1)];b=p[i];c=p[i+1];d=p[min(len(p)-1,i+2)]
        for j in range(steps):
            t=j/steps
            result.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    result.append(p[-1]);return result


def _tapered_branch(batch,path,radius,mat,shade):
    pts=_catmull(path,7);rings=[];sides=12;offset=len(batch.vertices)
    for k,p in enumerate(pts):
        tangent=(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)]).normalized()
        helper=Vector((0,1,0));u=tangent.cross(helper).normalized();v=tangent.cross(u).normalized()
        rad=radius*(1-.78*k/max(1,len(pts)-1))
        rings.append([p+rad*(math.cos(j*math.tau/sides)*u+math.sin(j*math.tau/sides)*v) for j in range(sides)])
    for ring in rings:batch.vertices.extend([tuple(v) for v in ring])
    for k in range(len(rings)-1):
        for j in range(sides):
            batch.faces.append((offset+k*sides+j,offset+k*sides+(j+1)%sides,offset+(k+1)*sides+(j+1)%sides,offset+(k+1)*sides+j))
            batch.indices.append(batch.mat(shade if j<4 else mat));batch.smooth_faces.add(len(batch.faces)-1)


def _tree(coll):
    b=Batch('FIRE.BareTree',coll);lines=Lines('FIRE.BarkAndTwigs',coll)
    bark=material('FireTreeBark','#49415e');edge=material('FireTreeLitEdge','#6b5771')
    dark=material('FireTreeShadow','#322a48');groove=material('FireTreeBarkGroove','#332b46')
    bud=material('NightCherryBud','#775175')
    paths=[
        [(5.3,5.5,0),(5.05,5.4,1.8),(5.6,5.5,3.0),(5.1,5.6,4.6),(5.8,5.9,6.1),(5.4,6.2,8.1)],
        [(5.4,5.5,2.8),(4.0,5.5,3.9),(2.8,5.3,4.7),(.7,5.4,5.4),(-1.3,5.5,6.3)],
        [(5.2,5.6,4.6),(4.1,5.5,5.8),(2.6,5.7,6.7),(1.2,5.8,7.9)],
        [(5.4,5.4,2.8),(6.8,5.8,3.9),(7.6,6.2,5.4),(8.3,6.4,6.4)],
        [(5.7,5.8,5.8),(6.7,6.4,6.9),(8.0,6.9,8.0)],
        [(2.8,5.3,4.7),(2.0,5.3,5.8),(.8,5.4,6.3)],
        [(4.1,5.5,5.8),(3.8,5.8,7.6),(4.1,5.9,8.7)]
    ]
    rng=random.Random(30311)
    twigs=[]
    for i,path in enumerate(paths):
        trunk_radius=.53 if i==0 else .285
        _tapered_branch(b,path,trunk_radius,bark,dark)
        # Raised and incised bark follows the curved branch surface. It remains
        # coherent through the reverse camera instead of becoming a painted card.
        pts=_catmull(path,12)
        for strand in range(19 if i==0 else 11):
            a0=strand*math.tau/(19 if i==0 else 11)
            curve=[]
            for k,p in enumerate(pts):
                t=k/max(1,len(pts)-1)
                tangent=(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)]).normalized()
                u=tangent.cross(Vector((0,1,0))).normalized();v=tangent.cross(u).normalized()
                angle=a0+.13*math.sin(t*18+i+strand*.8)+.045*math.sin(t*43+strand)
                rad=trunk_radius*(1-.78*t)+.006
                curve.append(tuple(p+rad*(math.cos(angle)*u+math.sin(angle)*v)))
            # Small gaps and forks break the regular longitudinal striping.
            start=(strand*3)%5;end=len(curve)-((strand+i)%4)
            lines.add(curve[start:end],groove if strand%3 else edge,.009 if i==0 else .006)
            if strand%3==0 and end-start>12:
                k=start+int((end-start)*.58)
                fork=[Vector(curve[k+j])+Vector((.018*j,-.003*j,.006*j)) for j in range(min(6,end-k))]
                lines.add([tuple(p) for p in fork],groove,.005)
        for j,(a,c) in enumerate(zip(path,path[1:])):
            radius=(.49 if i==0 else .25)*(1-j/(len(path)+1)*.72)
            aa=Vector(a);cc=Vector(c)
            lit=[tuple(aa+Vector((-.03,-radius*.8,0))),tuple(cc+Vector((-.02,-radius*.8,0)))]
            lines.add(lit,edge,.018)
            for k in range(5):
                start=aa.lerp(cc,(k+.6)/6)
                side=-1 if (i+j+k)%2 else 1
                end=start+Vector((side*rng.uniform(.4,1.2),rng.uniform(-.2,.2),rng.uniform(.35,.9)))
                middle=start.lerp(end,.6)+Vector((side*.16,0,-.12))
                twigs.append([start,middle,end])
                lines.add([tuple(p) for p in _catmull([start,middle,end])],bark,.024)
                tip=end+Vector((side*.20,.03,.26))
                lines.add([tuple(end),tuple(tip)],dark,.012)
                for q in range(3):
                    a=middle.lerp(tip,(q+.5)/3)
                    c=a+Vector((-side*.27,0,.21+(q%2)*.15))
                    lines.add([tuple(a),tuple(a.lerp(c,.6)+Vector((.04,0,-.03))),tuple(c)],bark,.011)
                    if (i+j+k+q)%2==0:
                        for petal in range(3):b.ellipsoid(tuple(c+Vector((.03*math.cos(petal*2.1),0,.03*math.sin(petal*2.1)))),(.037,.018,.026),[bud],7,4)
    b.finish();lines.finish()
    return paths


def _courtyard_detail(coll):
    rng=random.Random(303712);b=Batch('FIRE.CourtyardPetalsAndGrasses',coll)
    petals=[material('NightPetal%02d'%i,c) for i,c in enumerate(('#86657f','#a47a97','#70576e','#b58b9d','#785c78'))]
    ground=[material('NightGroundPatch%02d'%i,c) for i,c in enumerate(('#53415b','#65576a','#73576d','#7b687c'))]
    grass=[material('NightGrass%02d'%i,c) for i,c in enumerate(('#575f58','#74745d','#444a49'))]
    for i in range(2100):
        x=rng.uniform(-10,15);y=rng.uniform(-4,11);r=rng.uniform(.025,.10)
        a=rng.uniform(-math.pi,math.pi);u=Vector((math.cos(a),math.sin(a),0))*r;v=Vector((-math.sin(a),math.cos(a),0))*r*.53
        p=Vector((x,y,.026+rng.uniform(0,.004)))
        b.poly([tuple(p-u),tuple(p+v+u*.12),tuple(p+u),tuple(p-v*.7)],petals[i%len(petals)])
    for i in range(850):
        x=rng.uniform(-10,15);y=rng.uniform(-4,11);w=rng.uniform(.10,.50);h=rng.uniform(.012,.06)
        b.poly([(x-w,y,.014),(x-.2*w,y+h,.014),(x+w,y+.5*h,.014),(x+.1*w,y-h,.014)],ground[i%len(ground)])
    for i in range(120):
        x=rng.uniform(-8,14);y=rng.uniform(3,13)
        if -7.5<x<2.4 and y>7.3:continue
        for k in range(4):
            h=rng.uniform(.06,.24);dx=rng.uniform(-.11,.11);a=rng.uniform(0,math.tau)
            w=.022;ox=k*.026
            b.poly([(x+ox-w,y,.03),(x+ox+w,y,.03),(x+ox+dx,y+.02,h),(x+ox+dx*.3,y+.01,h*.60)],grass[(i+k)%3])
    b.finish()


def _forest_and_roof(coll,env):
    """Geometry detail: bamboo depth, leaves, curved straw and grain strokes."""
    rng=random.Random(303400);b=Batch('FIRE.ForestAndThatchDetail',coll);lines=Lines('FIRE.PaintedDetailCurves',coll)
    stalk=[material('NightBamboo%02d'%i,c) for i,c in enumerate(('#3c435a','#4c5161','#5c5b67','#687171','#424858'))]
    leaf=[material('NightBambooLeaf%02d'%i,c) for i,c in enumerate(('#41455b','#555b66','#657068','#3f4659'))]
    nodes=material('NightBambooNodes','#737780')
    for i in range(420):
        x=rng.uniform(-30,6.6);y=rng.uniform(16,42);h=rng.uniform(13,22);r=rng.uniform(.035,.085);bend=rng.uniform(-1.3,1.3)
        b.cylinder((x,y,-.5),(x+bend,y,h),r,stalk[i%5],7)
        for k in range(1,int(h/.65)):
            z=k*.65;xx=x+bend*z/h
            b.cylinder((xx,y,z-.025),(xx,y,z+.025),r*1.13,nodes,7)
            if k%3:continue
            side=-1 if (i+k)%2 else 1
            branch=[(xx,y,z),(xx+side*.45,y-.1,z+.22),(xx+side*1.05,y-.15,z+.32)]
            lines.add(branch,stalk[(i+2)%5],.009)
            for j in range(7):
                lx=xx+side*(.12+j*.14);lz=z+.05+j*.04;dy=-.16
                flip=1 if j%2 else -1
                b.poly([(lx,y+dy,lz),(lx+side*.09,y+dy,lz+flip*.28),(lx+side*.22,y+dy,lz+flip*.42),(lx+side*.18,y+dy,lz+flip*.12)],leaf[(i+j)%4])
    thatch=[material('FireThatch%02d'%i,c) for i,c in enumerate(('#696449','#777050','#5c6046','#84805a','#64694b'))]
    straw=material('FireStrawFine','#8b775e');shadow=material('FireStrawShadow','#493e46')
    def roof_z(x,t):
        u=max(t,0,(-4.1-x)/4.1,(x+.9)/4.1)
        return 6.2-2.05*u+.18*u**5+.09*math.sin(x*1.35+1)*u**3+.018*math.sin(x*13+t*11)
    for obj in env['collection'].objects:
        if obj.type=='CURVE' and any(m and 'ThatchStraw' in m.name for m in obj.data.materials):obj.hide_render=True
    for sy in (-1,1):
        for ix in range(88):
            x0=-8.2+11.4*ix/88;x1=x0+11.4/88
            for iy in range(22):
                t0=iy/22;t1=(iy+1)/22
                material_index=int(2.4+1.4*math.sin(x0*1.1+t0*5.2)+.6*math.sin(x0*3.7-t0*8.1))%5
                b.poly([(x0,11+sy*t0*4.1,roof_z(x0,t0)+.025),(x1,11+sy*t0*4.1,roof_z(x1,t0)+.025),(x1,11+sy*t1*4.1,roof_z(x1,t1)+.025),(x0,11+sy*t1*4.1,roof_z(x0,t1)+.025)],thatch[material_index])
        for j in range(1100):
            x=rng.uniform(-8.15,3.15);t=rng.random();length=rng.uniform(.04,.25)
            path=[(x+.025*math.sin(k*1.4+j),11+sy*(t+k*length/3)*4.1,roof_z(x,t+k*length/3)+.055) for k in range(4)]
            lines.add(path,straw if j%3 else shadow,.006)
        for j in range(340):
            x=-8.2+j*11.4/340;z=roof_z(x,1)
            lines.add([(x,11+sy*4.08,z),(x+.02*math.sin(j),11+sy*4.15,z-.18),(x+.06*math.sin(j),11+sy*4.20,z-rng.uniform(.25,.48))],straw if j%4 else shadow,.007)
    wood=material('FireRidgeTimber','#453044');edge=material('FireRidgeTimberEdge','#795044')
    b.cylinder((-4.25,11,6.38),(-.75,11,6.38),.10,wood,10,edge)
    for x in (-3.8,-2.55,-1.25):
        b.cylinder((x,10.65,6.12),(x,11.25,6.75),.07,wood,8,edge)
        b.cylinder((x,11.4,6.12),(x,10.75,6.75),.06,wood,8,edge)
    paper=material('NightLanternPaper','#c8c1cf')
    b.ellipsoid((1.3,7.37,3.3),(.305,.305,.455),[paper],28,16)
    for k in range(7):
        z=2.93+k*.12;radius=.308*math.sqrt(max(0,1-((z-3.3)/.46)**2))
        lines.add([(1.3+radius*math.cos(j*math.tau/28),7.37+radius*math.sin(j*math.tau/28),z) for j in range(28)],wood,.014,True)
    for j in range(10):
        a=j*math.tau/10
        lines.add([(1.3+.31*math.cos(t)*math.cos(a),7.37+.31*math.cos(t)*math.sin(a),3.3+.46*math.sin(t)) for t in [-math.pi/2+k*math.pi/20 for k in range(21)]],wood,.014)
    b.finish();lines.finish()


def _paint_grain(collections):
    seen=set()
    for coll in collections:
        for obj in coll.objects:
            for mat in getattr(obj.data,'materials',[]):
                if not mat or mat.name in seen or any(s in mat.name for s in ('FireOuter','FireMiddle','FireInner','Smoke','Spark','Sky')):continue
                seen.add(mat.name)
                for em in list(mat.node_tree.nodes):
                    if em.type!='EMISSION':continue
                    n=mat.node_tree.nodes;l=mat.node_tree.links
                    geo=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=24;noise.inputs['Detail'].default_value=3.2;noise.inputs['Roughness'].default_value=.7
                    l.new(geo.outputs['Position'],noise.inputs['Vector'])
                    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.48,.48,.48,1);ramp.color_ramp.elements[1].color=(1,1,1,1)
                    l.new(noise.outputs['Fac'],ramp.inputs[0]);mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.48
                    old=list(em.inputs['Color'].links)
                    if old:l.new(old[0].from_socket,mix.inputs[1])
                    else:mix.inputs[1].default_value=em.inputs['Color'].default_value
                    l.new(ramp.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],em.inputs['Color'])


def _roof_fireglow(coll):
    """Painted surface response to the tree fire, animated with ignition."""
    seen=set();controls=[]
    warm_colors=['#bd8556','#cc945f','#ad784b','#d99a65','#bf8a54']
    for obj in coll.objects:
        for mat in getattr(obj.data,'materials',[]):
            if not mat or mat.name in seen or not any(s in mat.name for s in ('FireThatch','FireStraw','FireRidge')):continue
            seen.add(mat.name)
            for em in list(mat.node_tree.nodes):
                if em.type!='EMISSION':continue
                n=mat.node_tree.nodes;l=mat.node_tree.links
                geo=n.new('ShaderNodeNewGeometry');dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(3.0,5.2,5.0)
                l.new(geo.outputs['Position'],dist.inputs[0]);fall=n.new('ShaderNodeMapRange')
                fall.inputs['From Max'].default_value=15;fall.inputs['To Min'].default_value=1;fall.inputs['To Max'].default_value=.55;fall.clamp=True
                l.new(dist.outputs['Value'],fall.inputs[0]);strength=n.new('ShaderNodeMath');strength.operation='MULTIPLY';l.new(fall.outputs['Result'],strength.inputs[0])
                mix=n.new('ShaderNodeMixRGB');mix.inputs[1].default_value=em.inputs[0].default_value
                if 'FireThatch' in mat.name:color=warm_colors[int(mat.name.split('FireThatch')[1][:2])%5]
                elif 'Shadow' in mat.name:color='#7c4e3d'
                elif 'Ridge' in mat.name:color='#754332'
                else:color='#d7a275'
                mix.inputs[2].default_value=(*rgb(color),1);l.new(strength.outputs[0],mix.inputs[0]);l.new(mix.outputs[0],em.inputs[0]);controls.append(strength)
    return controls


def _foreground_stone(coll):
    """The source's cropped, cracked blue-violet foreground occluder."""
    b=Batch('FIRE.ForegroundMonolithEdge',coll);lines=Lines('FIRE.ForegroundStoneCrack',coll)
    face=material('NightStoneFace','#242341');side=material('NightStoneFireEdge','#57424d');ink=material('NightStoneCrack','#0d1025')
    b.poly([(6.8,-2.4,-1),(8.8,-2.15,-1),(8.7,-2.05,12),(7.20,-2.45,12)],face)
    b.poly([(6.8,-2.4,-1),(7.20,-2.45,12),(6.89,-1.70,12),(6.5,-1.65,-1)],side)
    lines.add([(7.9,-2.44,4.8),(7.6,-2.47,5.2),(7.7,-2.48,5.7),(7.50,-2.50,6.2),(7.72,-2.48,6.8)],ink,.035)
    objects=[b.finish(),*lines.finish()]
    for obj in objects:obj.location.x=.24
    return objects


def _draw_profile(start,commands):
    """Sample manually drawn cubic contours; no image tracing or texture input."""
    points=[start];p=start
    for command in commands:
        if command[0]=='L':p=command[1:];points.append(p);continue
        _,ax,az,bx,bz,cx,cz=command;a=(ax,az);b=(bx,bz);c=(cx,cz)
        for i in range(1,8):
            t=i/7;q=1-t
            points.append((q*q*q*p[0]+3*q*q*t*a[0]+3*q*t*t*b[0]+t*t*t*c[0],q*q*q*p[1]+3*q*q*t*a[1]+3*q*t*t*b[1]+t*t*t*c[1]))
        p=c
    return points


FLAME_PROFILES=[
    _draw_profile((-.15,-.02),[
        ('C',-.45,-.12,-.68,.05,-.48,.28),('C',-.38,.40,-.52,.47,-.83,.58),('L',-.39,.53),
        ('C',-.50,.71,-.80,.82,-1.02,.94),('C',-.43,.85,-.16,.71,.03,.70),
        ('C',.12,.70,.18,.76,.10,.85),('C',.48,.83,.60,.63,.31,.49),('L',.65,.57),
        ('C',.70,.43,.47,.30,.38,.29),('C',.66,.34,.59,.11,.32,.08),('C',.31,-.07,.08,-.10,-.15,-.02)]),
    _draw_profile((-.05,-.03),[
        ('C',-.34,-.13,-.61,.02,-.48,.24),('C',-.33,.46,-.57,.60,-.91,.78),('L',-.40,.70),
        ('C',-.45,.93,-.73,1.02,-.97,1.06),('C',-.43,1.00,-.08,.88,.13,.72),
        ('C',.30,.61,.50,.67,.41,.83),('C',.76,.68,.67,.40,.35,.38),
        ('C',.52,.29,.57,.12,.34,.07),('C',.23,-.05,.06,-.10,-.05,-.03)]),
    _draw_profile((0,-.03),[
        ('C',-.32,-.09,-.56,.03,-.45,.25),('C',-.30,.45,-.70,.68,-.97,.85),('L',-.30,.64),
        ('C',-.27,.78,-.53,.90,-.65,1.03),('C',-.11,.93,.08,.79,.09,.55),('L',.48,.80),
        ('C',.60,.58,.45,.34,.29,.25),('L',.66,.34),('C',.63,.17,.40,-.06,.18,-.04),
        ('C',.11,-.07,.04,-.04,0,-.03)])
]
CORE_TEAR=_draw_profile((-.06,-.015),[
    ('C',-.28,-.03,-.43,.08,-.31,.28),('C',-.21,.42,-.36,.53,-.62,.69),
    ('C',-.17,.55,.10,.40,.15,.25),('C',.29,.09,.13,-.04,-.06,-.015)])
CORE_HOOK=_draw_profile((-.02,.01),[
    ('C',-.31,-.09,-.46,.13,-.26,.30),('C',-.11,.43,-.22,.61,-.45,.71),
    ('C',-.02,.64,.21,.44,.10,.30),('C',.06,.25,.15,.17,.23,.26),
    ('C',.38,.09,.14,-.08,-.02,.01)])
CORE_FORK=_draw_profile((0,0),[
    ('C',-.13,-.10,-.33,-.06,-.38,.07),('C',-.47,.20,-.25,.31,-.37,.43),('L',-.58,.59),
    ('C',-.23,.50,-.06,.37,.03,.23),('C',.08,.14,.12,.11,.16,.15),
    ('C',.23,.25,.18,.34,.12,.39),('C',.43,.32,.47,.14,.30,.06),
    ('C',.26,-.06,.10,-.09,0,0)])
_curl_angles=[math.radians(-70+i*330/38) for i in range(39)]
CURL=[(.1+.44*math.cos(a),.15+.44*math.sin(a)) for a in _curl_angles]
CURL.extend([(.1+.245*math.cos(a),.15+.245*math.sin(a)) for a in reversed(_curl_angles)])


def _flame_components(variant):
    profile=FLAME_PROFILES[variant%3]
    # profile, scale x/z, offset x/z, depth, material, deformation phase.
    parts=[(profile,1,1,0,0,0,0,0),
           (profile,.86,.91,.025,.015,-.085,1,.35),
           ((CORE_HOOK if variant%2 else CORE_FORK),1.04,.76,-.055,.015,-.15,2,1.0),
           (CORE_TEAR,.34,.32,.32,.25,-.17,2,2.3)]
    if variant%3==0:
        parts.extend([(CORE_HOOK,.29,.38,-.15,.52,-.18,2,3.4),
                      (CORE_TEAR,.34,.35,.57,.58,.02,0,4.1),(CORE_TEAR,.25,.27,.57,.60,-.06,1,4.1)])
    elif variant%3==1:
        parts.extend([(CORE_TEAR,.23,.36,.08,.63,-.17,2,3.8),
                      (CURL,.63,.48,.25,.56,-.01,0,4.0),(CURL,.49,.37,.25,.56,-.09,1,4.0)])
    else:
        parts.extend([(CORE_TEAR,.31,.42,.37,.56,.02,0,4.9),
                      (CORE_TEAR,.23,.32,.38,.59,-.05,1,4.9)])
    return parts


def _flame_mesh(name,coll,colors,components):
    verts=[];faces=[];indices=[]
    for profile,sx,sz,ox,oz,depth,layer,phase in components:
        n=len(profile);off=len(verts);verts.extend([(0,0,0)]*(n*2))
        faces.extend([tuple(off+i for i in range(n-1,-1,-1)),tuple(off+n+i for i in range(n))]);indices.extend([layer,layer])
        for j in range(n):faces.append((off+j,off+(j+1)%n,off+n+(j+1)%n,off+n+j));indices.append(layer)
    mesh=bpy.data.meshes.new(name+'.Geometry');mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);coll.objects.link(obj)
    for mat in colors:mesh.materials.append(mat)
    for p,i in zip(mesh.polygons,indices):p.material_index=i
    return obj


def _flame_coords(item,t,growth):
    # Analytic absolute-time deformation: every arbitrary frame is reproducible.
    phase=item['phase'];h=item['height']*growth*(1+.085*math.sin(7.1*t+phase)+.035*math.sin(13.4*t+phase*1.7))
    w=item['width']*(.95+.10*math.sin(8.3*t+phase+.4))*max(.08,growth**.6)
    wind=1 if (t*FPS+7980)>=8155 else -1
    lean=item['lean']*growth*(1+.10*math.sin(5.6*t+phase))
    x,y,z=item['origin'];coords=[]
    for profile,sx,sz,ox,oz,depth,layer,part_phase in item['components']:
        for back in (False,True):
            for u,v in profile:
                vv=max(0,v*sz+oz)
                flicker=.045*h*vv**1.2*math.sin(9.0*t+phase+vv*7+part_phase)+.020*h*vv*math.sin(t*16.7+phase*1.8+vv*12)
                local_lean=lean*(.78 if layer==2 else 1)
                px=wind*((u*sx+ox)*w-local_lean*vv**1.18+flicker)
                pz=(v*sz+oz)*h+.025*h*vv*math.sin(t*8+phase+u*4+part_phase)
                angle=item['angle']*wind;px,pz=px*math.cos(angle)-pz*math.sin(angle),px*math.sin(angle)+pz*math.cos(angle)
                py=.075*math.sin(vv*3.3+phase+t*2.4)*vv+depth+(.025 if back else 0)
                # Flame sheets are thick, curved solids, not textured image cards.
                coords.extend((x+px,y+py,z+pz))
    return coords


def _smoke_material():
    mat=bpy.data.materials.new('FIRE.SmokePaintedVolumeSurface');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');geo=n.new('ShaderNodeNewGeometry')
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';l.new(geo.outputs['Normal'],dot.inputs[0]);l.new(geo.outputs['Incoming'],dot.inputs[1])
    absn=n.new('ShaderNodeMath');absn.operation='ABSOLUTE';l.new(dot.outputs['Value'],absn.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.05;ramp.color_ramp.elements[0].color=(*rgb('#d28049'),1)
    ramp.color_ramp.elements[1].position=.80;ramp.color_ramp.elements[1].color=(*rgb('#3e2c49'),1)
    mid=ramp.color_ramp.elements.new(.32);mid.color=(*rgb('#875464'),1)
    l.new(absn.outputs[0],ramp.inputs[0]);l.new(ramp.outputs['Color'],em.inputs[0])
    alpha=n.new('ShaderNodeMapRange');alpha.inputs['From Min'].default_value=.04;alpha.inputs['From Max'].default_value=.42;alpha.clamp=True
    l.new(absn.outputs[0],alpha.inputs['Value']);transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
    l.new(alpha.outputs['Result'],mix.inputs[0]);l.new(transparent.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
    return mat


def build_scene():
    env=build_cottage_courtyard(collection_name='C03.Cottage',state='burning')
    removed=_drop_env_parts(env);glow_nodes=_night_palette(env)
    coll=bpy.data.collections.new('C03.FireFX');bpy.context.scene.collection.children.link(coll)
    _tree(coll);_courtyard_detail(coll);occluder=_foreground_stone(coll);_forest_and_roof(coll,env);roof_glow=_roof_fireglow(coll)
    flame_colors=[material('FireOuterOrange','#ef471b'),material('FireMiddleGold','#ffb844'),material('FireInnerCream','#fff8be')]
    emitters=[
        (3.0,7.9,.7,.55,1.2,.35,'pile'),(3.4,7.7,1.1,.6,1.6,.5,'pile'),(3.8,7.5,1.5,.55,1.3,.5,'pile'),
        (3.1,7.7,2.1,.43,1.3,.4,'pile'),(3.6,7.7,2.4,.6,1.7,.6,'pile'),
        (5.20,5.24,1.4,.65,2.2,2.0,'branch'),(5.10,5.18,2.5,.72,2.0,2.2,'branch'),
        (4.75,5.16,3.4,.63,2.4,2.3,'branch'),(4.00,5.13,3.9,.57,2.25,2.5,'branch'),
        (3.00,5.03,4.5,.68,2.5,2.8,'branch'),(1.80,5.06,5.0,.62,2.1,2.8,'branch'),
        (5.5,5.32,4.9,.75,2.65,2.3,'branch'),(4.5,5.20,5.7,.58,2.0,2.3,'branch'),
        (3.4,5.35,6.2,.65,2.4,2.5,'branch'),(2.5,5.40,6.8,.55,2.0,2.6,'branch'),
        (5.7,5.48,6.2,.65,2.5,2.4,'branch'),(5.4,5.71,7.1,.57,2.6,2.5,'branch'),
        (6.3,5.50,3.8,.60,2.2,1.3,'branch'),(7.0,5.80,4.5,.62,2.6,2.0,'branch'),
        (7.5,5.96,5.6,.62,2.8,2.0,'branch'),(6.5,6.15,6.7,.65,2.4,2.1,'branch'),
        (7.1,6.36,7.2,.65,2.2,2.0,'branch'),(7.9,6.60,7.7,.57,2.3,2.4,'branch'),
        (1.05,5.10,5.20,.50,1.60,2.60,'branch'),(.3,5.14,5.48,.44,1.30,2.3,'branch'),
        (3.8,5.08,4.55,.50,1.55,2.3,'branch'),(4.8,5.10,4.00,.47,1.40,2.3,'branch'),
        (6.4,5.6,5.8,.43,1.7,2.4,'branch'),(7.3,5.9,6.6,.42,1.8,2.1,'branch')
    ]
    rng=random.Random(3032026);flames=[]
    for i,(x,y,z,w,h,lean,kind) in enumerate(emitters):
        parts=_flame_components((i*2+i//3)%3)
        obj=_flame_mesh('FIRE.Flame.%02d'%i,coll,flame_colors,parts)
        angle=math.radians((0,-11,16,-18,9,2,-7,19,-13,7,15,-19,4,-10,12,0,-14,8,16,-8,3,13,-16,6,-9,11,-4,8,-11)[i]) if kind=='branch' else 0
        flames.append(dict(object=obj,origin=(x,y,z),width=w*(1.68 if kind=='branch' else 1.1)*(1+.10*math.sin(i*2.7)),height=h*(1+.10*math.sin(i*1.8)),
                           lean=lean*(.51+.12*math.sin(i*2.4)),phase=rng.random()*math.tau,kind=kind,components=parts,angle=angle))
    smoke=[];smat=_smoke_material()
    for i in range(9):
        b=Batch('FIRE.Smoke.%02d'%i,coll);b.ellipsoid((0,0,0),(1,1,1),[smat],48,28)
        obj=b.finish()
        for vert in obj.data.vertices:
            p=vert.co;amount=1+.055*math.sin(p.x*7.7+i)*math.cos(p.z*6.1+i*.3)+.035*math.sin(p.y*9.3+p.x*5+i)
            p*=amount
        smoke.append(dict(object=obj,index=i,phase=rng.random()*math.tau))
    sparks=[];sparkmats=[material('FireSparkCream','#fff1b5'),material('FireSparkOrange','#f8a14d')]
    for i in range(70):
        b=Batch('FIRE.Spark.%02d'%i,coll);b.ellipsoid((0,0,0),(.05,.017,.014),[sparkmats[i%2]],8,4)
        obj=b.finish();sparks.append(dict(object=obj,phase=rng.random(),speed=rng.uniform(.6,1.3),x=rng.uniform(2.5,8),y=rng.uniform(4.8,8.2),z=rng.uniform(1.2,6.5)))
    lights=[]
    for i,(pos,power,size) in enumerate((((3.3,6.8,2.0),650,.8),((4.6,4.9,5.4),1000,1.3))):
        data=bpy.data.lights.new('FIRE.Glow'+str(i),'POINT');data.color=(1,.25,.025);data.energy=power;data.shadow_soft_size=size
        obj=bpy.data.objects.new(data.name,data);coll.objects.link(obj);obj.location=pos;lights.append((obj,power))
    cam=camera('C03.Camera',(7,-6,3),(2,8,4),40,coll);cam.data.clip_end=1000
    ctx=dict(camera=cam,environment=env,collection=coll,flames=flames,smoke=smoke,sparks=sparks,lights=lights,
             supported_ranges=SUPPORTED_RANGES,conform=CONFORM,removed_environment_parts=removed,baked=False,glow_nodes=glow_nodes,roof_glow_nodes=roof_glow,occluder=occluder,actors=None)
    _paint_grain([env['collection'],coll])
    bpy.context.scene.camera=cam
    evaluate(ctx,8100)
    return ctx


def evaluate(ctx,source_frame):
    f=float(source_frame)
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):
        raise ValueError('C03 source range is [7980,8190)')
    from . import fire_actors
    actor_frame=any(a<=f<b for a,b in ACTOR_RANGES)
    if actor_frame and ctx.get('actors') is None:
        ctx['actors']=fire_actors.build(ctx)
        fire_actors.key_prior_environment_frames(ctx['actors'],sorted(ctx.get('baked_frames',set())),ctx.get('pre_actor_static_states',{}))
    if ctx.get('baked') or int(f) in ctx.get('baked_frames',set()):
        bpy.context.scene.frame_set(int(f)+1,subframe=f-int(f))
        if ctx.get('actors') and not ctx['actors'].get('finalized'):fire_actors.evaluate(ctx,ctx['actors'],f)
        return
    if ctx.get('actors'):fire_actors.restore_environment(ctx['actors'])
    t=(f-7980)/FPS
    e=f>=8155
    growth=1.0 if e else smooth((f-8123)/5)
    for item in ctx['flames']:
        amount=(.75+.2*math.sin(2.3*t+item['phase'])) if item['kind']=='pile' else (1.0 if e else smooth((f-(8122.5+1.2*math.sin(item['phase'])))/4.0))
        item['object'].hide_render=amount<.008
        item['object'].data.vertices.foreach_set('co',_flame_coords(item,t,max(.001,amount)))
        item['object'].data.update()
    for item in ctx['smoke']:
        obj=item['object'];i=item['index'];phase=item['phase']
        if e or f>=8128:
            obj.location=(.8+i*1.2+.15*math.sin(t*1.8+phase),6.0+.3*math.cos(phase),8.5+.25*math.sin(t*1.5+phase))
            obj.scale=(1.50,1.0,1.05+.12*math.sin(t*2.0+phase))
        else:
            u=i/8
            blow=smooth((f-8100)/10)
            obj.location=(2.9+u*lerp(2.4,4.6,blow)+.18*math.sin(i*2.3+t*.5),6.3-u*.5,1.9+u*lerp(2.6,2.4,blow)+.10*math.sin(t*1.7+phase))
            size=.30+u*.88
            obj.scale=(size*(1+.10*math.sin(t*2+phase)),size*.85,size*(.85+.12*math.sin(i)))
        obj.hide_render=False
    for item in ctx['sparks']:
        obj=item['object'];age=(t*item['speed']+item['phase'])%1
        fade=math.sin(math.pi*age)**.45
        obj.location=(item['x']-age*(3.2 if e else 1.8),item['y'],item['z']+age*3.0)
        obj.rotation_euler=(0,.20,.45)
        obj.scale=(fade*(1+.4*age),fade,fade)
    for obj,power in ctx['lights']:
        obj.data.energy=power*(.86+.10*math.sin(8.2*t)+.06*math.sin(13.4*t+.7))*(.7+.3*growth)
    for node in ctx['glow_nodes']:node.inputs[1].default_value=.42+.48*growth
    for node in ctx['roof_glow_nodes']:node.inputs[1].default_value=.10+.90*growth
    for obj in ctx['occluder']:obj.hide_render=e
    cam=ctx['camera']
    if e:
        u=smooth((f-8155)/34)
        cam.location=(3.5,-7,3.0);cam.data.lens=lerp(38,40,u)
        look_at(cam,(lerp(.3,-.1,u),8,lerp(4.7,6.2,u)))
    else:
        u=smooth((f-8076)/56)
        cam.location=(7,-6,3.0);cam.data.lens=lerp(38.5,40.5,u)
        # The initial shot settles from a whip; camera motion is real geometry parallax.
        rise=smooth((f-8100)/10)
        look_at(cam,(lerp(2.35,2.0,smooth((f-8076)/6))+.6*rise,8,lerp(4.45,5.55,rise)))
    if ctx.get('actors'):fire_actors.evaluate(ctx,ctx['actors'],f)
    bpy.context.view_layer.update()


def bake(ctx,blender_frame):
    """Bake one evaluated pose; frame is source frame + 1, matching main.py."""
    frame=int(blender_frame);f=frame-1
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError('Unsupported fire frame in bake')
    frames=ctx.setdefault('baked_frames',set())
    if f in frames:return
    if ctx.get('actors') is None:
        # A job may bake C/E before it ever needs the rigs. Preserve each static
        # state so a later lazy actor build cannot overwrite earlier cut visibility.
        objs=[*ctx['environment']['collection'].objects,*ctx['collection'].objects]
        ctx.setdefault('pre_actor_static_states',{})[f]={obj.name:{'location':tuple(obj.location),'scale':tuple(obj.scale),'hide_render':obj.hide_render}
            for obj in objs if obj.type not in ('CAMERA','LIGHT') and not obj.name.startswith(('FIRE.Flame.','FIRE.Smoke.','FIRE.Spark.'))}
    for item in ctx['flames']:
        obj=item['object']
        if not obj.data.shape_keys:obj.shape_key_add(name='Basis',from_mix=False)
        key=obj.shape_key_add(name='SOURCE_%06d'%f,from_mix=False)
        coords=[v for vertex in obj.data.vertices for v in vertex.co];key.data.foreach_set('co',coords)
        for keyframe,value in ((frame-1,0.0),(frame,1.0),(frame+1,0.0)):
            key.value=value;key.keyframe_insert('value',frame=keyframe)
        key.value=0;obj.keyframe_insert('hide_render',frame=frame)
    for item in [*ctx['smoke'],*ctx['sparks']]:
        obj=item['object']
        for name in ('location','rotation_euler','scale','hide_render'):obj.keyframe_insert(name,frame=frame)
    for obj in ctx['occluder']:obj.keyframe_insert('hide_render',frame=frame)
    for node in [*ctx['glow_nodes'],*ctx['roof_glow_nodes']]:node.inputs[1].keyframe_insert('default_value',frame=frame)
    for obj,power in ctx['lights']:obj.data.keyframe_insert('energy',frame=frame)
    for name in ('location','rotation_euler'):ctx['camera'].keyframe_insert(name,frame=frame)
    ctx['camera'].data.keyframe_insert('lens',frame=frame)
    for name in ('use_dof','focus_distance','aperture_fstop'):ctx['camera'].data.dof.keyframe_insert(name,frame=frame)
    if ctx.get('actors'):
        from . import fire_actors
        fire_actors.bake(ctx['actors'],frame)
    frames.add(f)
    return {'source_frame':f,'blender_frame':frame,'image_sequences_used':False}


def _action_curves(action):
    try:
        yield from action.fcurves
    except AttributeError:
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:yield from channelbag.fcurves


def finalize(ctx):
    if ctx.get('baked_frames'):
        for item in ctx['flames']:
            keys=item['object'].data.shape_keys
            if keys and keys.animation_data and keys.animation_data.action:
                for curve in _action_curves(keys.animation_data.action):
                    for point in curve.keyframe_points:point.interpolation='LINEAR'
        ctx['baked']=True
    actor_receipt=None
    if ctx.get('actors'):
        from . import fire_actors
        actor_receipt=fire_actors.finalize(ctx['actors'])
    return {'shot':'C03_FIVE_SHOT_SEQUENCE' if ctx.get('actors') else 'C03_FIRE_ENVIRONMENT','supported_ranges':[list(r) for r in SUPPORTED_RANGES],
            'conform':CONFORM,'flame_objects':len(ctx['flames']),'smoke_objects':len(ctx['smoke']),
            'spark_objects':len(ctx['sparks']),'no_ai_images':True,'image_textures_used':False,
            'baked':ctx.get('baked',False),'baked_source_frames':sorted(ctx.get('baked_frames',set())),'actors':actor_receipt,'visual_approved':False,
            'remaining':'Visual matching of all five shots and temporal rendered comparison remain open.'}
