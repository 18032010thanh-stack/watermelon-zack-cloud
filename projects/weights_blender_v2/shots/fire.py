"""C03 house/tree fire: authored Blender geometry, source-indexed deformation.

Supported environment-only source ranges: [8076,8133), [8155,8190).
Other parts of the original 266–273 s window contain four acting villains and
are deliberately not replaced with repeated fire footage.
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
SUPPORTED_RANGES=((8076,8133),(8155,8190))
CONFORM={
    'source_start_frame':7980,'source_end_exclusive':8190,'fps':30,
    'cuts':[8021,8076,8133,8155],
    'supported_ranges':[list(r) for r in SUPPORTED_RANGES],
    'unbuilt_actor_ranges':[[7980,8021],[8021,8076],[8133,8155]],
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
        elif obj.type=='CURVE':
            if any(m and m.name.startswith(('ENV.Monolith','ENV.ink_soft')) for m in obj.data.materials):obj.hide_render=True
    return removed


def _night_palette(env):
    seen=set()
    for obj in env['collection'].objects:
        for mat in getattr(obj.data,'materials',[]):
            if not mat or mat.name in seen:continue
            seen.add(mat.name)
            if 'HandAuthoredOvercastSky' in mat.name:
                for node in mat.node_tree.nodes:
                    if node.type=='VALTORGB' and len(node.color_ramp.elements)==2 and node.color_ramp.elements[1].position>.6:
                        node.color_ramp.elements[0].color=(*rgb('#26365b'),1)
                        node.color_ramp.elements[1].color=(*rgb('#101538'),1)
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
    world=bpy.context.scene.world
    if world and world.use_nodes:
        bg=world.node_tree.nodes.get('Background')
        if bg:bg.inputs['Color'].default_value=(*rgb('#182244'),1);bg.inputs['Strength'].default_value=.2


def _tree(coll):
    b=Batch('FIRE.BareTree',coll);lines=Lines('FIRE.BarkAndTwigs',coll)
    bark=material('FireTreeBark','#34203f');edge=material('FireTreeLitEdge','#634052')
    dark=material('FireTreeShadow','#21192f');bud=material('NightCherryBud','#775175')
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
        for j,(a,c) in enumerate(zip(path,path[1:])):
            radius=(.31 if i==0 else .16)*(1-j/(len(path)+1)*.72)
            b.cylinder(a,c,radius,bark,9,dark)
            aa=Vector(a);cc=Vector(c)
            lit=[tuple(aa+Vector((-.03,-radius*.8,0))),tuple(cc+Vector((-.02,-radius*.8,0)))]
            lines.add(lit,edge,.018)
            for k in range(3):
                start=aa.lerp(cc,(k+.6)/4)
                side=-1 if (i+j+k)%2 else 1
                end=start+Vector((side*rng.uniform(.4,1.2),rng.uniform(-.2,.2),rng.uniform(.35,.9)))
                middle=start.lerp(end,.6)+Vector((side*.16,0,-.12))
                twigs.append([start,middle,end])
                lines.add([tuple(start),tuple(middle),tuple(end)],bark,.024)
                tip=end+Vector((side*.20,.03,.26))
                lines.add([tuple(end),tuple(tip)],dark,.012)
                if (i+j+k)%3==0:b.ellipsoid(tuple(end),(.050,.028,.043),[bud],8,4)
    b.finish();lines.finish()
    return paths


def _foreground_stone(coll):
    """The source's cropped, cracked blue-violet foreground occluder."""
    b=Batch('FIRE.ForegroundMonolithEdge',coll);lines=Lines('FIRE.ForegroundStoneCrack',coll)
    face=material('NightStoneFace','#242341');side=material('NightStoneFireEdge','#57424d');ink=material('NightStoneCrack','#0d1025')
    b.poly([(6.8,-2.4,-1),(8.8,-2.15,-1),(8.7,-2.05,12),(7.20,-2.45,12)],face)
    b.poly([(6.8,-2.4,-1),(7.20,-2.45,12),(6.89,-1.70,12),(6.5,-1.65,-1)],side)
    lines.add([(7.9,-2.44,4.8),(7.6,-2.47,5.2),(7.7,-2.48,5.7),(7.50,-2.50,6.2),(7.72,-2.48,6.8)],ink,.035)
    b.finish();lines.finish()


PROFILE=[(-.52,.00),(-.70,.12),(-.61,.27),(-.83,.34),(-.40,.39),(-.58,.58),
         (-.23,.54),(-.42,.77),(-.10,.71),(-.13,1.02),(.10,.84),(.27,.73),
         (.04,.67),(.48,.63),(.30,.46),(.72,.46),(.45,.32),(.66,.24),(.53,.10),(.30,.02)]


def _flame_mesh(name,coll,colors):
    verts=[];faces=[];indices=[];n=len(PROFILE)
    for layer in range(3):
        off=len(verts);verts.extend([(0,0,0)]*(n*2))
        faces.extend([tuple(off+i for i in range(n-1,-1,-1)),tuple(off+n+i for i in range(n))]);indices.extend([layer,layer])
        for j in range(n):faces.append((off+j,off+(j+1)%n,off+n+(j+1)%n,off+n+j));indices.append(layer)
    mesh=bpy.data.meshes.new(name+'.Geometry');mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);coll.objects.link(obj)
    for mat in colors:mesh.materials.append(mat)
    for p,i in zip(mesh.polygons,indices):p.material_index=i
    return obj


def _flame_coords(item,t,growth):
    # Analytic absolute-time deformation: every arbitrary frame is reproducible.
    phase=item['phase'];h=item['height']*growth*(1+.12*math.sin(7.1*t+phase)+.055*math.sin(13.4*t+phase*1.7))
    w=item['width']*(.92+.12*math.sin(8.3*t+phase+.4))*max(.08,growth**.6)
    lean=item['lean']*growth*(1+.12*math.sin(5.6*t+phase))
    x,y,z=item['origin'];coords=[]
    for layer,(sx,sz,depth) in enumerate(((1,1,0),(.76,.88,-.040),(.47,.73,-.075))):
        for back in (False,True):
            for u,v in PROFILE:
                vv=clamp(v,0,1.02)
                flicker=.06*h*vv**1.3*math.sin(9.0*t+phase+vv*10)
                px=u*w*sx-lean*(vv*sz)**1.45+flicker
                pz=v*h*sz
                py=.09*math.sin(vv*3.3+phase+t*2.4)*vv+depth+(.035 if back else 0)
                # Flame sheets are thick, curved solids, not textured image cards.
                coords.extend((x+px,y+py,z+pz))
    return coords


def _smoke_material():
    mat=bpy.data.materials.new('FIRE.SmokePaintedVolumeSurface');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');geo=n.new('ShaderNodeNewGeometry')
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';l.new(geo.outputs['Normal'],dot.inputs[0]);l.new(geo.outputs['Incoming'],dot.inputs[1])
    absn=n.new('ShaderNodeMath');absn.operation='ABSOLUTE';l.new(dot.outputs['Value'],absn.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.05;ramp.color_ramp.elements[0].color=(*rgb('#9e5539'),1)
    ramp.color_ramp.elements[1].position=.75;ramp.color_ramp.elements[1].color=(*rgb('#32253f'),1)
    mid=ramp.color_ramp.elements.new(.23);mid.color=(*rgb('#503149'),1)
    l.new(absn.outputs[0],ramp.inputs[0]);l.new(ramp.outputs['Color'],em.inputs[0]);l.new(em.outputs[0],out.inputs[0])
    return mat


def build_scene():
    env=build_cottage_courtyard(collection_name='C03.Cottage',state='burning')
    removed=_drop_env_parts(env);_night_palette(env)
    coll=bpy.data.collections.new('C03.FireFX');bpy.context.scene.collection.children.link(coll)
    _tree(coll);_foreground_stone(coll)
    flame_colors=[material('FireOuterOrange','#ef471b'),material('FireMiddleGold','#ffb844'),material('FireInnerCream','#fff8be')]
    emitters=[
        (3.0,7.9,.7,.55,1.2,.35,'pile'),(3.4,7.7,1.1,.6,1.6,.5,'pile'),(3.8,7.5,1.5,.55,1.3,.5,'pile'),
        (3.1,7.7,2.1,.43,1.3,.4,'pile'),(3.6,7.7,2.4,.6,1.7,.6,'pile'),
        (5.20,5.24,1.4,.50,2.2,1.8,'branch'),(5.10,5.18,2.5,.55,2.0,1.9,'branch'),
        (4.75,5.16,3.4,.63,2.4,2.3,'branch'),(4.00,5.13,3.9,.57,2.25,2.5,'branch'),
        (3.00,5.03,4.5,.68,2.5,2.8,'branch'),(1.80,5.06,5.0,.62,2.1,2.8,'branch'),
        (5.5,5.32,4.9,.75,2.65,2.3,'branch'),(4.5,5.20,5.7,.58,2.0,2.3,'branch'),
        (3.4,5.35,6.2,.65,2.4,2.5,'branch'),(2.5,5.40,6.8,.55,2.0,2.6,'branch'),
        (5.7,5.48,6.2,.65,2.5,2.4,'branch'),(5.4,5.71,7.1,.57,2.6,2.5,'branch'),
        (6.3,5.50,3.8,.60,2.2,1.3,'branch'),(7.0,5.80,4.5,.62,2.6,2.0,'branch'),
        (7.5,5.96,5.6,.62,2.8,2.0,'branch'),(6.5,6.15,6.7,.65,2.4,2.1,'branch'),
        (7.1,6.36,7.2,.65,2.2,2.0,'branch'),(7.9,6.60,7.7,.57,2.3,2.4,'branch')
    ]
    rng=random.Random(3032026);flames=[]
    for i,(x,y,z,w,h,lean,kind) in enumerate(emitters):
        obj=_flame_mesh('FIRE.Flame.%02d'%i,coll,flame_colors)
        flames.append(dict(object=obj,origin=(x,y,z),width=w,height=h,lean=lean,phase=rng.random()*math.tau,kind=kind))
    smoke=[];smat=_smoke_material()
    for i in range(9):
        b=Batch('FIRE.Smoke.%02d'%i,coll);b.ellipsoid((0,0,0),(1,1,1),[smat],24,14)
        obj=b.finish();smoke.append(dict(object=obj,index=i,phase=rng.random()*math.tau))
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
             supported_ranges=SUPPORTED_RANGES,conform=CONFORM,removed_environment_parts=removed,baked=False)
    bpy.context.scene.camera=cam
    evaluate(ctx,8100)
    return ctx


def evaluate(ctx,source_frame):
    f=float(source_frame)
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):
        raise ValueError('C03 fire environment supports [8076,8133) and[8155,8190); actor shots are not substituted')
    if ctx.get('baked'):
        bpy.context.scene.frame_set(int(f)+1,subframe=f-int(f));return
    t=(f-7980)/FPS
    e=f>=8155
    growth=1.0 if e else smooth((f-8094)/34)
    for item in ctx['flames']:
        amount=(.75+.2*math.sin(2.3*t+item['phase'])) if item['kind']=='pile' else growth
        item['object'].hide_render=amount<.008
        item['object'].data.vertices.foreach_set('co',_flame_coords(item,t,max(.001,amount)))
        item['object'].data.update()
    for item in ctx['smoke']:
        obj=item['object'];i=item['index'];phase=item['phase']
        if e:
            obj.location=(1.0+i*1.20+.15*math.sin(t*1.8+phase),7.0+.3*math.cos(phase),9.2+.25*math.sin(t*1.5+phase))
            obj.scale=(1.28,1.0,.90+.12*math.sin(t*2.0+phase))
        else:
            u=i/8
            obj.location=(3.6+u*2.8+.12*math.sin(t*1.4+phase),7.6-u*.5,2.5+u*4.1+.15*math.sin(t*1.7+phase))
            size=.55+u*.8
            obj.scale=(size*(1+.08*math.sin(t*2+phase)),size*.75,size*.90)
        obj.hide_render=False
    for item in ctx['sparks']:
        obj=item['object'];age=(t*item['speed']+item['phase'])%1
        fade=math.sin(math.pi*age)**.45
        obj.location=(item['x']-age*(3.2 if e else 1.8),item['y'],item['z']+age*3.0)
        obj.rotation_euler=(0,.20,.45)
        obj.scale=(fade*(1+.4*age),fade,fade)
    for obj,power in ctx['lights']:
        obj.data.energy=power*(.86+.10*math.sin(8.2*t)+.06*math.sin(13.4*t+.7))*(.7+.3*growth)
    cam=ctx['camera']
    if e:
        u=smooth((f-8155)/34)
        cam.location=(7,-6,3.0);cam.data.lens=lerp(42,49,u)
        look_at(cam,(lerp(1.8,.7,u),8,lerp(4.1,5.7,u)))
    else:
        u=smooth((f-8076)/56)
        cam.location=(7,-6,3.0);cam.data.lens=lerp(38.5,40.5,u)
        # The initial shot settles from a whip; camera motion is real geometry parallax.
        look_at(cam,(lerp(2.35,2.0,smooth((f-8076)/6)),8,lerp(4.1,4.0,u)))
    bpy.context.view_layer.update()


def bake(ctx,frames):
    """Bake current supported source frames into editable mesh shape keys and keys.

    Blender frame is source_frame+1. Deformation uses mesh shape keys rather
    than a hidden image sequence. Render with scene.frame_set after baking.
    """
    frames=sorted(set(int(f) for f in frames))
    if not frames:raise ValueError('No frames to bake')
    for f in frames:
        if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError('Unsupported frame in bake')
    for item in ctx['flames']:
        obj=item['object']
        if obj.data.shape_keys:raise ValueError('Flames already have shape keys')
        obj.shape_key_add(name='Basis',from_mix=False)
    for f in frames:
        bpy.context.scene.frame_set(f+1);evaluate(ctx,f)
        for item in ctx['flames']:
            obj=item['object'];key=obj.shape_key_add(name='SOURCE_%06d'%f,from_mix=False)
            coords=[v for vertex in obj.data.vertices for v in vertex.co]
            key.data.foreach_set('co',coords)
            for frame,value in ((f,0.0),(f+1,1.0),(f+2,0.0)):
                key.value=value;key.keyframe_insert('value',frame=frame)
            obj.keyframe_insert('hide_render',frame=f+1)
        for item in [*ctx['smoke'],*ctx['sparks']]:
            obj=item['object']
            for name in ('location','rotation_euler','scale','hide_render'):obj.keyframe_insert(name,frame=f+1)
        for obj,power in ctx['lights']:obj.data.keyframe_insert('energy',frame=f+1)
        for name in ('location','rotation_euler'):ctx['camera'].keyframe_insert(name,frame=f+1)
        ctx['camera'].data.keyframe_insert('lens',frame=f+1)
    for item in ctx['flames']:
        keydata=item['object'].data.shape_keys
        for key in keydata.key_blocks[1:]:key.value=0
        if keydata.animation_data and keydata.animation_data.action:
            action=keydata.animation_data.action
            for curve in getattr(action,'fcurves',[]):
                for point in curve.keyframe_points:point.interpolation='LINEAR'
    ctx['baked']=True;bpy.context.scene.frame_set(frames[0]+1)
    return {'frames':frames,'blender_frame_offset':1,'deformation':'Editable per-frame mesh shape keys','image_sequences_used':False}


def finalize(ctx):
    return {'shot':'C03_FIRE_ENVIRONMENT','supported_ranges':[list(r) for r in SUPPORTED_RANGES],
            'conform':CONFORM,'flame_objects':len(ctx['flames']),'smoke_objects':len(ctx['smoke']),
            'spark_objects':len(ctx['sparks']),'no_ai_images':True,'image_textures_used':False,
            'baked':ctx.get('baked',False),'visual_approved':False,
            'remaining':'Actor shots and their night-costume acting are separate inputs.'}
