"""C00 opening confrontation, authored Blender geometry and source-frame poses.

Source cuts: 62,92,160,192,194,195,262,283,308. Every cut in [0,308)
has separately authored cameras, actors and timing. No image planes,
source playback or generated imagery. Visual approval remains separate.
"""
from __future__ import annotations
import math,random
from pathlib import Path
import sys
import bpy
from mathutils import Vector,Matrix,Quaternion

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE));sys.path.insert(0,str(BASE/'assets'))
from assets.characters import build_hero,pose_hero,bake_pose,finalize_bake,_face_y,_children
from assets.rivals import build_giant,pose_giant
from assets import rig_helpers as H
from assets import opening_giant_profile,opening_graphics
from shots import opening_extra
from assets.environment_helpers import Batch,Lines,material as EMat,collection,camera,look_at,rgb
from assets.environments import palette,_sky,_school,_railway,_tree,_scoreboard

FPS=30
SUPPORTED_RANGES=((0,308),)
CONFORM={'source_start_frame':0,'source_end_exclusive':308,'fps':30,
 'cuts':[62,92,160,192,194,195,262,283,308],
 'supported_ranges':[[0,308]],'notes':'Frame-exact cuts from supplied source; impact inverts for frame194. Visual checks remain open.'}


def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def mix(a,b,t):return a+(b-a)*t


def _field_material():
    m=bpy.data.materials.new('C00.ManuallyAuthoredGrass');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');tc=n.new('ShaderNodeTexCoord')
    mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.9,8.,.5);l.new(tc.outputs['Object'],mapping.inputs[0])
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4.;noise.inputs['Detail'].default_value=3.;noise.inputs['Roughness'].default_value=.7;l.new(mapping.outputs[0],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*rgb('#477a2f'),1);ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=(*rgb('#a4c766'),1)
    l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs[0]);l.new(em.outputs[0],out.inputs[0]);return m


def _stadium():
    coll=collection('C00.Stadium');root=H.empty('C00.Stadium.Root');p=palette()
    b=Batch('C00.FieldAndStands',coll,root);lines=Lines('C00.StadiumLines',coll,root)
    sky=_sky(coll,root,('#c2dfea','#2789c5'))
    for node in sky.data.materials[0].node_tree.nodes:
        if node.type=='VALTORGB' and node.color_ramp.elements[-1].position==.65:node.color_ramp.elements[-1].color=(.07,.07,.07,1)
    grass=_field_material();b.box((0,0,-.06),(160,160,.12),grass)
    white=EMat('FieldPaint','#f0edd2');red=EMat('StadiumTrack','#b64e39');concrete=EMat('StandConcrete','#b9b8ae');shade=EMat('StandConcreteShade','#969c9c')
    b.box((0,12.8,.012),(95,2.8,.025),red)
    for y in (11.6,12.0,12.4,12.8,13.2,13.6):b.box((0,y,.030),(95,.055,.01),white)
    for x in (-7,3.1,7):b.box((x,-9,.008),(.045,44,.015),white)
    for y in (-29,10):b.box((0,y,.012),(14,.05,.015),white)
    # Far grandstand has actual ascending treads and individually colored spectators.
    crowd=Batch('C00.AuthoredCrowdGeometry',coll,root);rng=random.Random(180224)
    shirts=[EMat('CrowdShirt'+str(i),c) for i,c in enumerate(('#bc7770','#717e96','#91a58f','#b3a395','#7f8e9f','#c8b8a4','#bbad92','#858a8d','#9f887c','#7a9d9a','#c0a090','#a2a9af'))]
    heads=[EMat('CrowdSkin'+str(i),c) for i,c in enumerate(('#cbb39d','#ae9180','#d2bba4','#94796a'))]
    for row in range(48):
        y=14.3+row*.225;z=.75+row*.12;left=-35.;right=18.-row*.45
        b.box(((left+right)/2,y,z-.075),(right-left,.25,.15),concrete,shade)
        if row%4==0:lines.add([(left,y-.23,z+.015),(right,y-.23,z+.015)],EMat('StandStepEdge','#d4d2c8'),.010)
        for col in range(int((right-left)/.18)):
            x=left+.09+col*.18+rng.uniform(-.025,.025)
            if int((x+35)/3.8)%5==0 and col%13 in (0,1):continue
            h=rng.uniform(.085,.135);mat=rng.choice(shirts)
            crowd.ellipsoid((x,y-.055,z+h*.45),(.047,.037,h*.54),[mat],6,3)
            crowd.ellipsoid((x,y-.08,z+h+.029),(.029,.026,.033),[rng.choice(heads)],6,3)
    crowd_obj=crowd.finish()
    # Railings, poles and cloth flags are spatial geometry.
    rail=EMat('StadiumRail','#53677b');flagcols=[EMat('OpeningFlag'+str(i),c) for i,c in enumerate(('#d7ceb6','#6f967b','#bdb195','#6d8298'))]
    for i,x in enumerate(range(-30,25,4)):
        y=13.9;b.cylinder((x,y,.24),(x,y,2.1),.032,rail,10)
        lines.add([(x,y,1.45),(x+4,y,1.45)],rail,.025)
        backy=26;z=6.8;b.cylinder((x,backy,0),(x,backy,z+.8),.028,rail,8)
        verts=[]
        for j in range(7):
            u=j/6;verts += [(x+u*.78,backy+.06*math.sin(u*math.tau),z+.72),(x+u*.78,backy+.06*math.sin(u*math.tau),z+.34)]
        for j in range(6):b.poly([verts[j*2],verts[j*2+2],verts[j*2+3],verts[j*2+1]],flagcols[i%4])
    # A distant equipment wall and training apparatus repeat the supplied stadium.
    wall=EMat('OpeningEquipmentWall','#d2c8ae');blue=EMat('OpeningEquipmentBlue','#344a71')
    b.box((-15,12.0,1.1),(8,.6,2.2),wall)
    for x in (-13.,-10.5):
        b.box((x,11.5,2.8),(.25,.30,5.6),blue)
        b.box((x,11.5,5.2),(1.1,.38,.72),blue)
    # Separate old academy/training train assets, genuinely modeled, appear in other angles.
    schoolroot=H.empty('C00.Academy.Root');schoolroot.location=(-5,16,0);schoolroot.rotation_euler.z=-math.pi/2
    sb=Batch('C00.AcademyStructures',coll,schoolroot);sl=Lines('C00.AcademyInk',coll,schoolroot)
    _school(sb,sl,p,coll,schoolroot);_scoreboard(sb,sl,p,coll,schoolroot)
    for i,(x,y) in enumerate(((-2,43),(1,44),(30,43),(34,45))):_tree(sb,p,x,y,6.3,1.15,530+i)
    sb.finish();sl.finish()
    trainroot=H.empty('C00.TrainingTrain.Root');trainroot.location=(-55,3.31,0);trainroot.rotation_euler.z=-math.pi/2;trainroot.scale=(.65,)*3
    tb=Batch('C00.TrainingTrain',coll,trainroot);tl=Lines('C00.TrainInk',coll,trainroot);_railway(tb,tl,p);tb.finish();tl.finish()
    structures=b.finish();lines.finish()
    # Foreground grass tufts add authored silhouettes, not image detail.
    blades=Batch('C00.ForegroundGrass',coll,root);gcols=[EMat('OpeningGrassBlade'+str(i),c) for i,c in enumerate(('#7da943','#a4c864','#5f9137'))]
    for i in range(1500):
        x=rng.uniform(-9,9);y=rng.uniform(-9,9);h=rng.uniform(.025,.070);w=rng.uniform(.002,.005)
        blades.poly([(x-w,y,.008),(x+w,y,.008),(x+rng.uniform(-.01,.01),y+.007,h)],rng.choice(gcols))
    blades.finish()
    return {'root':root,'collection':coll,'schoolroot':schoolroot,'trainroot':trainroot,'structures':structures,'crowd':crowd_obj}


def _hero_opening_details(rig):
    """Same hero, source opening face and repaired shirt/sash continuity."""
    ink=H.material('C00.HeroInk','#211b2d');burgundy=H.material('C00.WornBurgundySash','#884261','#522c4c')
    rig['eye_tilt']=.24;rig['eye_squint']=.90
    # Face has no blush or sweat in this scene.
    for obj in rig['objects']:
        if obj.name.startswith(('Tired eyebrow','Pink cheek','Sweat drop')):H.set_visible(obj,False)
        if obj.name.startswith('Single curl'):
            for spline in obj.data.splines:
                for bp in spline.bezier_points:
                    bp.co.x=-.020+(bp.co.x-.014)*1.95;bp.co.z=.294+(bp.co.z-.294)*1.40
                    bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    for side in (-1,1):
        pts=[]
        for x,z in ((side*.070,.068),(side*.115,.094),(side*.162,.119)):
            pts.append((x,_face_y(x,z)-.012,z))
        H.stroke('Opening angry eyebrow',pts,ink,rig['head_control'],.007)
    _opening_tank(rig)
    body=rig['body'];sash=H.empty('C00.Hero mentor sash',body)
    H.box('Hero burgundy waistband',(0,-.004,.718),(.430,.286,.062),burgundy,sash,.016,.003)
    for side in (-1,1):
        points=[(.100+side*.022,.726),(.139+side*.022,.716),(.159+side*.020,.304+side*.032),(.112+side*.018,.328+side*.032)]
        obj=H.profile('Burgundy hanging sash tail',points,.020,burgundy,sash,.005,.0025);obj.location.y=-.161
    H.sphere('Sash side knot',(.119,-.166,.715),(.047,.027,.039),burgundy,sash,.003,24,16)
    # Source tan repair patch at the lower front of the yellow tank.
    patchroot=H.empty('C00.Hero shirt repair',body,(.075,-.149,.844))
    H.patch('Tank square repair',[(-.043,-.002,-.061),(.045,-.002,-.061),(.043,-.002,.061),(-.041,-.002,.061)],H.material('OpeningTankPatch','#e7c78a'),patchroot)
    stitch=H.material('Tank dark repair thread','#8a6331')
    for i in range(5):
        t=(i+.5)/5
        for side in (-1,1):
            H.stroke('Tank side repair stitch',[(side*.043-.004,-.005,-.061+.122*t),(side*.043+.004,-.005,-.061+.122*t)],stitch,patchroot,.0016)
            H.stroke('Tank top repair stitch',[(-.043+.086*t,-.005,side*.061-.004),(-.043+.086*t,-.005,side*.061+.004)],stitch,patchroot,.0016)
    # The closing front angle has a lavender face and a fresh horizontal
    # contact scuff. Keep these local to this shot; other hero scenes retain
    # their own material treatment.
    source_skin=rig['features']['head'].data.materials[0]
    chest=bpy.data.objects.get('Opening clavicle volume')
    sources=[source_skin]
    if chest:sources.append(chest.data.materials[0])
    rig['opening_skin_controls']=[]
    for old in sources:
        new=old.copy();new.name='C00 shot-controlled '+old.name
        for obj in _children(rig['root']):
            if obj.type=='MESH':
                for slot in obj.material_slots:
                    if slot.material==old:slot.material=new
        ramp=next(node for node in new.node_tree.nodes if node.bl_idname=='ShaderNodeValToRGB')
        light=next(node for node in new.node_tree.nodes if node.bl_idname=='ShaderNodeVectorMath' and node.operation=='DOT_PRODUCT').inputs[1]
        rig['opening_skin_controls'].append({'elements':list(ramp.color_ramp.elements),'light':light,'normal_light':tuple(light.default_value),
            'normal':[tuple(e.color) for e in ramp.color_ramp.elements],
            'close':[H.rgba('#a99fc1'),H.rgba('#ccc6de')]})
    marks=H.empty('C00.Hero post-impact throat marks',body)
    gray=H.material('C00 contact graphite','#8c899e');darkgray=H.material('C00 contact fine abrasion','#77758b')
    def neck_point(x,z,offset=.004):
        y=-.087*math.sqrt(max(.08,1-(x/.105)**2-((z-1.30)/.115)**2))-offset
        return (x,y,z)
    # Surface-following quads keep the rubbed strip above the convex neck.
    # A single non-planar polygon previously cut into the neck and made a
    # sawtooth edge; the reference is a soft band with short horizontal marks.
    vertices=[]
    for i in range(29):
        u=i/28;x=-.091+.153*u;center=1.318-.009*math.sin(u*math.pi*.75)
        width=.006+.004*math.sin(u*math.pi)
        vertices.extend([neck_point(x,center+width,.007),neck_point(x,center-width,.007)])
    H.mesh_object('Throat soft rubbed horizontal strip',vertices,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(28)],gray,marks)
    for points in [[(-.079,1.316),(-.046,1.312),(-.011,1.309)],
                   [(-.064,1.322),(-.037,1.319),(-.010,1.317)],
                   [(-.021,1.307),(.007,1.305),(.037,1.309)]]:
        H.stroke('Throat short horizontal abrasion',[neck_point(x,z,.010) for x,z in points],darkgray,marks,.0011)
    tendon=H.material('C00 lavender neck tendons','#9386b0')
    for side in (-1,1):
        H.stroke('Front neck tendon',[(side*.058,-.088,1.317),(side*.052,-.095,1.282),
            (side*.050,-.112,1.252),(side*.028,-.124,1.226)],tendon,marks,.003)
    H.set_visible(marks,False);rig['opening_throat_marks']=marks
    rig['objects']=_children(rig['root'])


def _plate(name,parent,radius=.435,thickness=.065):
    root=H.empty(name,parent);mat=H.material('Barbell worn blue iron','#75758a','#4e516a');edge=H.material('Barbell pale edge','#b0afbe');ink=H.material('Barbell dark grooves','#50516b')
    n=64;cross=[(-thickness*.50,.045),(-thickness*.50,radius*.83),(-thickness*.42,radius*.96),(-thickness*.26,radius),(thickness*.26,radius),(thickness*.42,radius*.96),(thickness*.50,radius*.83),(thickness*.50,.045)]
    verts=[(x,r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n)) for x,r in cross for i in range(n)];faces=[]
    for j in range(len(cross)):
        k=(j+1)%len(cross)
        for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,k*n+(i+1)%n,k*n+i))
    obj=H.mesh_object(name+' solid iron ring',verts,faces,mat,root);H.shell(obj,.003)
    # The two broad annular faces are planar. Smooth normals across the bore
    # had produced a false dark blob across the centre of the flying plate.
    for p in obj.data.polygons:p.use_smooth=(p.index//n not in (0,6))
    for side in (-1,1):
        x=side*(thickness*.5+.001)
        for r in (.075,radius*.79,radius*.92):H.stroke(name+' circular groove',[(x,r*math.cos(i*math.tau/64),r*math.sin(i*math.tau/64)) for i in range(64)],ink,root,.0025,True)
        H.stroke(name+' rim glint',[(x,radius*.962*math.cos(a),radius*.962*math.sin(a)) for a in [i*math.pi/28+math.pi*.30 for i in range(15)]],edge,root,.0025)
    rng=random.Random(sum(map(ord,name)))
    for i in range(22):
        angle=rng.uniform(0,math.tau);r=rng.uniform(.14,radius*.85);w=rng.uniform(.003,.009);y=r*math.cos(angle);z=r*math.sin(angle)
        H.patch(name+' scuff',[(thickness*.5+.002,y-w,z),(thickness*.5+.002,y+w,z+w*.3),(thickness*.5+.002,y+w*.4,z+w)],edge if i%3 else H.material('Barbell rust pits','#77574f'),root)
    return root


def _bar_geometry():
    root=H.empty('C00.BarbellRoot');steel=H.material('Barbell steel rod','#a9aeba','#68728b')
    pts=[(-1.5,0,1.9),(-.35,-.35,1.7),(.10,-.5,1.6),(.8,-1.,1.4),(1.2,-1.0,1.3),(2.,-1.0,1.2)]
    bar=H.stroke('Bending steel bar',pts,steel,root,.022)
    plates=[_plate('C00.WeightPlate'+str(i),root) for i in range(8)]
    return {'root':root,'bar':bar,'plates':plates,'points':pts}


def _fx_geometry():
    root=H.empty('C00.ImpactParticles');rng=random.Random(1000225);items=[]
    for i in range(52):
        dot=H.sphere('C00.WhiteChalk'+str(i),(0,0,0),(rng.uniform(.0025,.007),)*3,H.material('Opening chalk flecks','#f7f4d8'),root,0,10,6)
        items.append({'object':dot,'seed':rng.random()*math.tau,'speed':Vector((rng.uniform(-1,1),rng.uniform(-.5,.3),rng.uniform(-1,1))),'delay':rng.uniform(0,.3)})
    for i in range(22):
        ob=H.box('C00.FlyingIronChip'+str(i),(0,0,0),(.015,.009,.020),H.material('Flying metal debris','#4c4c66'),root,.001,.001)
        items.append({'object':ob,'seed':rng.random()*math.tau,'speed':Vector((rng.uniform(-2.1,2.1),rng.uniform(-1,1),rng.uniform(.1,2))),'delay':rng.uniform(0,.18)})
    wind=[];cream=H.material('C00 wind streak cream','#f3edd6')
    for i in range(23):
        ob=H.stroke('C00.Authored wind line '+str(i),[(-.50,0,0),(0,0,.004),(.50,0,0)],cream,root,.0009+(i%4)*.0004)
        wind.append(ob)
    dust=[];dustmat=H.material('C00 impact dust clouds','#e9ddbb','#b6a7bd')
    for i in range(19):
        group=H.empty('C00 background dust cluster '+str(i),root)
        for j in range(5):
            H.sphere('C00 modeled dust lobe',(j*.26-.52,0,.08*math.sin(j*1.6)),(.28,.16,.18+rng.random()*.10),dustmat,group,0,14,8)
        dust.append(group)
    cloth=H.empty('C00 flying gold shirt fragment',root)
    shape=[(-.54,-.28),(-.50,-.08),(-.32,.12),(-.08,.28),(.18,.44),(.21,.65),(.33,.63),
           (.37,.48),(.51,.50),(.50,.33),(.65,.31),(.61,.13),(.39,-.02),(.16,-.09),(-.04,-.25),(-.21,-.45),(-.43,-.41)]
    H.profile('C00 real torn tank cloth',shape,.008,H.material('C00 gold cloth flying','#e6b84f'),cloth,.010,.004)
    H.patch('C00 flying cloth broad crease',[(-.39,-.011,-.27),(-.17,-.011,-.07),(.15,-.011,.15),(.34,-.011,.44),(.48,-.011,.43),(.36,-.011,.13),(.06,-.011,-.06),(-.17,-.011,-.35)],H.material('C00 flying cloth shadow','#ac7d33'),cloth)
    H.stroke('C00 flying cloth fold',[(-.35,-.014,-.23),(-.18,-.014,-.10),(.01,-.014,.02)],H.material('C00 flying cloth crease','#82542a'),cloth,.002)
    ribbons=[];ribbonmats=[H.material('C00 blue cloth debris','#224c8d','#15375b'),cream,H.material('C00 gold cloth debris','#d6ae48')]
    for i in range(16):
        points=[(-.022,-.24),(.012,-.15),(-.012,-.04),(.034,.07),(.008,.22),(.025,.26),(.054,.08),(.010,-.04),(.035,-.16),(.001,-.25)]
        ob=H.profile('C00 true cloth ribbon '+str(i),points,.004,ribbonmats[i%3],root,.003,.001)
        ribbons.append(ob)
    return {'root':root,'items':items,'wind':wind,'dust':dust,'cloth':cloth,'ribbons':ribbons}


def _build_flash(cam):
    """A camera-only optical wash made from shaders, not a raster image."""
    mat=bpy.data.materials.new('C00 impact warm optical wash');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');clear=n.new('ShaderNodeBsdfTransparent');em=n.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=H.rgba('#f4ecce');mixnode=n.new('ShaderNodeMixShader');mixnode.name='Source flash strength'
    l.new(clear.outputs[0],mixnode.inputs[1]);l.new(em.outputs[0],mixnode.inputs[2]);l.new(mixnode.outputs[0],out.inputs[0])
    obj=H.mesh_object('C00 camera optical flash',[(-.12,-.08,-.20),(.12,-.08,-.20),(.12,.08,-.20),(-.12,.08,-.20)],[(0,1,2,3)],mat,cam)
    for attr in ('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):
        if hasattr(obj,attr):setattr(obj,attr,False)
    return {'object':obj,'strength':mixnode.inputs[0]}


def _flash_strength(f):return .38*(1-smooth((f-195)/7.))


def build_scene():
    # Build operator-based character meshes before the large crowd mesh exists;
    # repeated dependency-graph updates otherwise revisit the entire stadium.
    hero=build_hero('C00.Hero');_hero_opening_details(hero);giant=build_giant('C00.Giant')
    armshade=H.material('Opening giant source arm colors','#bf8c77','#9c6e6c')
    for side in ('left','right'):
        giant['arms'][side]['object'].data.materials[0]=armshade
        giant['shoulders'][side].data.materials[0]=armshade
    bar=_bar_geometry();fx=_fx_geometry();cam=camera('C00.SourceMatchedCamera',(0,-5.2,1.82),(0,0,1.82),43.2)
    cam.data.clip_start=.04;cam.data.clip_end=800;cam.data.sensor_fit='HORIZONTAL';cam.data.dof.use_dof=True;cam.data.dof.focus_distance=5.4;cam.data.dof.aperture_fstop=5.0
    bpy.context.scene.camera=cam
    flash=_build_flash(cam)
    ctx={'environment':None,'hero':hero,'giant':giant,'bar':bar,'fx':fx,'camera':cam,'flash':flash,'pose_cache':{},'metadata':{},'baked_frames':[]}
    ctx['transform_objects']=[cam,*_children(bar['root']),*_children(fx['root']),flash['object']]
    evaluate(ctx,225)
    ctx['rig_base_visibility']={label:{o.name:(o.hide_render,o.hide_viewport) for o in rig['objects']} for label,rig in (('hero',hero),('giant',giant))}
    ctx['giant_profile']=opening_giant_profile.build_giant_opening_profile(giant,cam)
    giant['objects']=_children(giant['root'])
    ctx['extra']=opening_extra.build(ctx,_field_material())
    ctx['transform_objects']+=ctx['extra']['objects']
    ctx['environment']=_stadium()
    for name in ('root','schoolroot','trainroot'):ctx['transform_objects']+=_children(ctx['environment'][name])
    # A source-frame evaluation always restores this pre-expression baseline;
    # cut-to-cut visibility never depends on the previously evaluated frame.
    evaluate(ctx,225);bpy.context.view_layer.update();return ctx


def _local(point,root,yaw,scale=1.):
    v=Vector(point)-Vector(root);c=math.cos(yaw);s=math.sin(yaw)
    return ((c*v.x+s*v.y)/scale,(-s*v.x+c*v.y)/scale,v.z/scale)


def _grip(actor_root,actor_yaw,point,tangent,elbow_hint,scale=1.):
    x=Vector(tangent).normalized();up=Vector(elbow_hint)-Vector(point);z=(up-x*up.dot(x)).normalized();y=z.cross(x).normalized();z=x.cross(y).normalized()
    rot=Matrix((x,y,z)).transposed().to_quaternion();wrist=Vector(point)-rot@Vector((0,-.025*1.28,-.135*1.28))
    localrot=Quaternion((0,0,1),-actor_yaw)@rot
    return _local(wrist,actor_root,actor_yaw,scale),localrot


def _set_bar_points(bar,points):
    for bp,p in zip(bar['bar'].data.splines[0].bezier_points,points):bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    bar['points']=[tuple(p) for p in points]


def _impact_state(f):
    advance=smooth((f-195)/17.);bend=smooth((f-199)/27.)
    groot=(mix(-1.045,-.70,advance),mix(-.18,0,advance),0)
    gyaw=mix(1.38,1.00,advance)
    near=Vector((mix(-.50,-.40,advance),-.37,mix(1.61,1.79,advance)))
    far=Vector((-.05,-.27,mix(1.61,1.75,advance)))
    lefttip=Vector((mix(-1.24,-1.07,advance),mix(1.70,-.25,advance),mix(1.56,1.98,advance)))
    contact=Vector((.785,.205,1.570))
    bendtip=Vector((1.10,.08,mix(1.57,1.58,bend)))
    end=Vector((mix(2.30,.72,bend),mix(2.75,-.06,bend),mix(1.47,1.095,bend)))
    return groot,gyaw,[lefttip,near,far,contact,bendtip,end]


def _screen_point(cam,x,y,radius_pixels):
    focal=1920*cam.data.lens/cam.data.sensor_width;distance=.435*focal/radius_pixels
    q=cam.rotation_euler.to_quaternion();right=q@Vector((1,0,0));up=q@Vector((0,1,0));forward=q@Vector((0,0,-1))
    return Vector(cam.location)+forward*distance+right*((x-960)*distance/focal)+up*((540-y)*distance/focal)


def _sample_world_track(keys,frame):
    if frame<=keys[0][0]:return Vector(keys[0][1])
    if frame>=keys[-1][0]:return Vector(keys[-1][1])
    for i,((fa,a),(fb,b)) in enumerate(zip(keys,keys[1:])):
        if fa<=frame<=fb:
            pa=Vector(a);pb=Vector(b);prev=keys[max(0,i-1)];nxt=keys[min(len(keys)-1,i+2)]
            ma=(pb-Vector(prev[1]))/(fb-prev[0]);mb=(Vector(nxt[1])-pa)/(nxt[0]-fa)
            u=(frame-fa)/(fb-fa);u2=u*u;u3=u2*u;dt=fb-fa
            return (2*u3-3*u2+1)*pa+(u3-2*u2+u)*dt*ma+(-2*u3+3*u2)*pb+(u3-u2)*dt*mb


_PLATE_TRACKS=[
    [(225,430,450,195),(228,436,316,180),(230,438,254,170),(234,466,166,145),(238,510,104,128),(242,540,102,108),(249,590,220,95),(261,660,735,65)],
    [(225,210,390,215),(228,-260,360,235),(234,-1200,300,280),(261,-2800,600,350)],
    [(225,-100,380,230),(240,-800,100,260),(261,-1300,-500,300)],
    [(225,-400,520,250),(240,-1100,900,280),(261,-1700,1800,310)],
    # The lower-right disc crosses leftward toward the lens and exits by234.
    # Centers/radii are measured in the1920x1080 supplied source, not guessed
    # ballistic directions. Its depth is a genuine perspective mesh placement.
    [(210,1470,745,175),(225,1230,830,210),(228,960,760,310),(230,608,740,450),(232,-210,750,670),(234,-1600,800,900),(240,-4300,950,1000),(261,-6500,1700,1100)],
    [(210,1600,850,205),(225,1940,600,320),(228,2680,600,370),(240,4400,650,430),(261,6500,850,500)],
    [(210,1780,1050,210),(225,1680,1200,310),(228,2050,1800,360),(240,2800,2900,430),(261,4000,4400,500)],
    [(210,2000,780,200),(225,2220,800,270),(240,3200,1000,340),(261,4500,1200,430)],
]
_PLATE_NORMALS=[(.92,-.36,.10),(.87,-.20,-.44),(.80,-.43,.40),(.80,-.30,.51),
                (.10,-.68,.73),(.50,-.82,.30),(.10,-.50,.86),(.72,-.60,.35)]
_PLATE_NORMAL_TRACKS={
    0:[(225,(.92,-.36,.10)),(228,(.99,-.08,.10)),(234,(.87,-.48,.10)),(238,(.72,-.69,.08)),(242,(.60,-.80,.05)),(261,(.88,-.45,.12))],
    4:[(225,(.10,-.68,.73)),(228,(.28,-.85,.44)),(230,(.10,-.97,.20)),(234,(-.20,-.94,.28))],
}


def _plate_normal(index,frame):
    keys=_PLATE_NORMAL_TRACKS.get(index)
    if not keys:return Vector(_PLATE_NORMALS[index]).normalized()
    if frame<=keys[0][0]:return Vector(keys[0][1]).normalized()
    if frame>=keys[-1][0]:return Vector(keys[-1][1]).normalized()
    for (fa,a),(fb,b) in zip(keys,keys[1:]):
        if fa<=frame<=fb:return Vector(a).lerp(Vector(b),(frame-fa)/(fb-fa)).normalized()


def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError(f'Opening subshot frame {f} is not implemented; ranges={SUPPORTED_RANGES}')
    rig_visible={'hero':160<=f<192 or 195<=f<262 or 283<=f<308,'giant':92<=f<160 or 195<=f<262}
    for label,baseline in ctx.get('rig_base_visibility',{}).items():
        if not rig_visible[label]:H.set_visible(ctx[label]['root'],False);continue
        for name,(hide_render,hide_viewport) in baseline.items():
            obj=bpy.data.objects.get(name)
            if obj:
                if obj.hide_render!=hide_render:obj.hide_render=hide_render
                if obj.hide_viewport!=hide_viewport:obj.hide_viewport=hide_viewport
    close=283<=f<308
    for control in ctx['hero'].get('opening_skin_controls',[]):
        for element,color in zip(control['elements'],control['close' if close else 'normal']):element.color=color
        control['light'].default_value=Vector((-.72,.36,-1.)).normalized() if close else control['normal_light']
    if ctx['hero'].get('opening_throat_marks'):H.set_visible(ctx['hero']['opening_throat_marks'],close)
    if ctx.get('giant_profile'):
        H.set_visible(ctx['giant_profile']['root'],False)
        for pair in ctx['giant_profile']['keys']:
            for key in pair:key.value=0
        ctx['giant_profile']['weights']=(0.,0.)
    if ctx.get('extra'):
        if 195<=f<262:opening_graphics.hide(ctx['extra']['graphics'])
        if f>=62:H.set_visible(ctx['extra']['speed']['root'],False)
        if f>=62:H.set_visible(ctx['extra']['close_root'],False)
        opening_extra.environment_visibility(ctx,f)
    if not 195<=f<262:
        if not ctx.get('extra'):raise RuntimeError('Additional opening geometry has not been built')
        return opening_extra.evaluate(ctx,f)
    H.set_visible(ctx['bar']['root'],True)
    return _evaluate_impact(ctx,f)


def _evaluate_impact(ctx,f):
    # Source F195–261: a held steel bar deforms against the motionless hero.
    t=(f-195)/30.;groot,gyaw,points=_impact_state(f);hroot=(.91,.30,-.022);hscale=1.22
    cam=ctx['camera'];cam.location=(mix(.02,.03,clamp(t/2)),mix(-5.16,-5.34,clamp(t/2)),1.82);look_at(cam,(.02,0,1.82));cam.data.lens=43.2
    cam.data.dof.focus_distance=5.4;cam.data.dof.aperture_fstop=5.0
    pose_hero(ctx['hero'],{'root':hroot,'scale':hscale,'yaw':-.65,'head_yaw':-.05,'mouth':'closed','left_hand':(.29,-.02,.74),'right_hand':(-.29,-.02,.74),'hip_bob':0,'leg_lengths':(.24,.24),'left_foot':(.14,.03,0),'right_foot':(-.14,-.02,0)})
    # Plate and hand trajectories are independent, but grip anchors are shared exactly with bar knots.
    lefttip,near,far,contact,bendtip,end=points;_set_bar_points(ctx['bar'],points)
    tangent=far-near
    right,rr=_grip(groot,gyaw,near,tangent,(-.98,-.4,1.47))
    left,lr=_grip(groot,gyaw,far,tangent,(-.28,.18,1.56))
    pose_giant(ctx['giant'],{'root':groot,'yaw':gyaw,'left_hand':left,'right_hand':right,'hand_mode':'fist','wrapped_wrists':True,
        'left_elbow_pole':_local((-.34,.13,1.48),groot,gyaw),'right_elbow_pole':_local((-.98,-.4,1.47),groot,gyaw),
        'left_foot':(.25,-.02,0),'right_foot':(-.23,.05,0),'expression':'laugh' if f>=206 else 'closed',
        'laugh_open':.85,'laugh_width':.90,'mouth_open':.12,'head_yaw':.05,'hip_bob':mix(.02,-.025,smooth((f-195)/17.))})
    for label,rot in (('left',lr),('right',rr)):ctx['giant']['hands'][label]['root'].rotation_quaternion=rot
    for i,plate in enumerate(ctx['bar']['plates']):
        leftside=i<4;j=i%4;origin=lefttip if leftside else end;axis=(near-lefttip).normalized() if leftside else (end-bendtip).normalized()
        plate.scale=(1,1,1)
        release=(211+j*2) if leftside else (201+j*2);dt=max(0,(f-release)/30.)
        if f<release:
            plate.location=origin+axis*((j-1.5)*.073);plate.rotation_mode='QUATERNION';plate.rotation_quaternion=axis.to_track_quat('X','Z')
        else:
            release_points=_impact_state(release)[2];start=release_points[0] if leftside else release_points[-1]
            axis=(release_points[1]-release_points[0]).normalized() if leftside else (release_points[-1]-release_points[-2]).normalized()
            start=start+axis*((j-1.5)*.073)
            keys=[(release,start)]+[(fr,_screen_point(cam,x,y,r)) for fr,x,y,r in _PLATE_TRACKS[i] if fr>release]
            plate.location=_sample_world_track(keys,f)
            startrot=axis.to_track_quat('X','Z');endrot=_plate_normal(i,f).to_track_quat('X','Z')
            plate.rotation_mode='QUATERNION';plate.rotation_quaternion=startrot.slerp(endrot,smooth((f-release)/9.)) @ Quaternion((1,0,0),dt*(1.6+j*.4))
            if leftside:
                # Drawn source discs cross in front of the arm; retain their
                # measured silhouette while separating their actual depth.
                forward=cam.rotation_euler.to_quaternion()@Vector((0,0,-1))
                depth=(plate.location-Vector(cam.location)).dot(forward)
                front_weight=smooth((f-release)/6.)*(1-smooth((f-226)/14.))
                ratio=mix(1,min(1,4.0/max(.1,depth)),front_weight)
                plate.location=Vector(cam.location)+(plate.location-Vector(cam.location))*ratio
                plate.scale=(ratio,)*3
        H.set_visible(plate,True)
    for i,item in enumerate(ctx['fx']['items']):
        age=max(0,t-item['delay']);on=f>=198 and age<1.9;ob=item['object'];H.set_visible(ob,on)
        origin=near if i%2 else contact
        ob.location=origin+item['speed']*age+Vector((.03*math.sin(age*16+item['seed']),0,-.35*age*age))
        ob.rotation_euler=(age*(i%7),age*(i%5),age*(i%3));s=max(.25,1-age*.33);ob.scale=(s,)*3
    for i,ob in enumerate(ctx['fx']['wind']):
        age=(f-227)/30.;H.set_visible(ob,f>=227)
        ob.location=(-2.6+((i*.397+age*2.1)%5.6),-.50-(i%4)*.13,.50+(i%13)*.105)
        ob.rotation_euler=(0,-.025-.018*(i%3),0);ob.scale=(.40+(i%7)*.17,1,1)
    for i,ob in enumerate(ctx['fx']['dust']):
        grow=smooth((f-225-i*.35)/12.);H.set_visible(ob,f>=225+i*.35)
        ob.location=(-9+i*1.0+(t-1.)*.11*(i%3-1),12.3,.34+grow*.15)
        ob.scale=(grow*(1.2+(i%3)*.2),grow,grow*(1.3+(i%4)*.15))
    for i,ob in enumerate(ctx['fx']['ribbons']):
        age=max(0,(f-232-i%6)/30.);H.set_visible(ob,f>=232+i%6)
        ob.location=Vector((.35,-.15,1.3))+Vector(((i%5-2)*1.18,-.2-(i%4)*.15,.75+(i%3)*.65))*age+Vector((0,0,-1.2*age*age))
        ob.rotation_euler=(age*(.3+i%4),age*(1+i%3),age*(i%5-2)*.5);ob.scale=(.55+(i%4)*.2,1,.65+(i%5)*.18)
    cloth=ctx['fx']['cloth'];H.set_visible(cloth,f>=254)
    cloth.location=_screen_point(cam,mix(2210,1190,smooth((f-253)/8.)),mix(760,1010,smooth((f-253)/8.)),265)
    cloth.rotation_euler=(.08*math.sin(t*5),-.13*math.sin(t*4),.09*math.sin(t*3));cloth.scale=(.72,1,.72)
    bpy.context.scene.view_settings.exposure=0
    ctx['flash']['strength'].default_value=_flash_strength(f);H.set_visible(ctx['flash']['object'],f<202)
    ctx['metadata']={'source_frame':f,'subshot':'side_impact','hand_bar_contacts':{'left':tuple(far),'right':tuple(near)},'bar_contact':tuple(contact),'plate_release_frames':[211,213,215,217,201,203,205,207]}
    bpy.context.view_layer.update()
    if ctx.get('giant_profile'):
        opening_giant_profile.evaluate(ctx['giant_profile'],f)
        bpy.context.view_layer.update()
    return ctx['metadata']


def bake(ctx,blender_frame):
    """Cache this shot without installing actions during procedural renders."""
    from assets.bake_helpers import capture_pose
    frame=int(blender_frame)
    for rig in (ctx['hero'],ctx['giant']):capture_pose(rig,frame,visibility_immediate=False)
    objects={o.name:o for o in ctx['transform_objects']}
    transforms={name:{'location':tuple(o.location),'rotation_mode':o.rotation_mode,
        'rotation_euler':tuple(o.rotation_euler),'rotation_quaternion':tuple(o.rotation_quaternion),
        'scale':tuple(o.scale),'hide_render':o.hide_render,'hide_viewport':o.hide_viewport} for name,o in objects.items()}
    ctx.setdefault('bake_cache',{})[frame]={'objects':transforms,
        'bar':[tuple(p.co) for p in ctx['bar']['bar'].data.splines[0].bezier_points],
        'bar_handles':[(tuple(p.handle_left),tuple(p.handle_right)) for p in ctx['bar']['bar'].data.splines[0].bezier_points],
        'lens':ctx['camera'].data.lens,'fstop':ctx['camera'].data.dof.aperture_fstop,
        'focus_distance':ctx['camera'].data.dof.focus_distance,'exposure':bpy.context.scene.view_settings.exposure,
        'flash_strength':ctx['flash']['strength'].default_value,
        'hero_skin':[[tuple(e.color) for e in c['elements']] for c in ctx['hero'].get('opening_skin_controls',[])],
        'hero_light':[tuple(c['light'].default_value) for c in ctx['hero'].get('opening_skin_controls',[])],
        'profile_weights':ctx['giant_profile']['weights'] if ctx.get('giant_profile') else None,
        'graphics_weights':opening_graphics.cache(ctx['extra']['graphics']) if ctx.get('extra') else None}
    ctx['baked_frames'].append(frame-1)
    return {'source_frame':frame-1,'rigs':2,'actual_grip_contacts':len(ctx['metadata'].get('hand_bar_contacts',{}))}


def finalize(ctx):
    from assets.bake_helpers import sparse_object_keys,keyframe_samples
    cache=sorted(ctx.get('bake_cache',{}).items())
    stats={'objects':sparse_object_keys({f:s['objects'] for f,s in cache}),'data':{'constant':0,'animated':0,'keys':0}}
    def write(target,path,samples):
        result=keyframe_samples(target,path,samples)
        for key,value in result.items():stats['data'][key]+=value
    for index,bp in enumerate(ctx['bar']['bar'].data.splines[0].bezier_points):
        # Freeze the evaluated handles: native playback must never rely on
        # Blender recomputing AUTO handles from animated point coordinates.
        bp.handle_left_type='FREE';bp.handle_right_type='FREE'
        write(bp,'co',[(f,s['bar'][index]) for f,s in cache])
        for side,path in enumerate(('handle_left','handle_right')):
            write(bp,path,[(f,s['bar_handles'][index][side]) for f,s in cache])
    camera=ctx['camera'].data
    write(camera,'lens',[(f,s['lens']) for f,s in cache])
    for path,key in (('aperture_fstop','fstop'),('focus_distance','focus_distance')):
        write(camera.dof,path,[(f,s[key]) for f,s in cache])
    write(bpy.context.scene.view_settings,'exposure',[(f,s['exposure']) for f,s in cache])
    write(ctx['flash']['strength'],'default_value',[(f,s['flash_strength']) for f,s in cache])
    for ci,control in enumerate(ctx['hero'].get('opening_skin_controls',[])):
        write(control['light'],'default_value',[(f,s['hero_light'][ci]) for f,s in cache])
        for ei,element in enumerate(control['elements']):
            write(element,'color',[(f,s['hero_skin'][ci][ei]) for f,s in cache])
    if ctx.get('giant_profile'):
        for pair in ctx['giant_profile']['keys']:
            for index,key in enumerate(pair):write(key,'value',[(f,s['profile_weights'][index]) for f,s in cache if s.get('profile_weights') is not None])
    if ctx.get('extra'):
        for drawing in ctx['extra']['graphics']['drawings']:
            for index,key in enumerate(drawing.keys):write(key,'value',[(f,s['graphics_weights'][drawing.name][index]) for f,s in cache if s.get('graphics_weights') is not None])
    for label in ('hero','giant'):
        finalize_bake(ctx[label]);stats[label]=ctx[label].get('bake_stats',{})
    ctx.get('bake_cache',{}).clear();ctx['bake_stats']=stats;return ctx


def _opening_tank(rig):
    """Use the shared curved U-neck instead of reintroducing a deep V shadow."""
    gold=H.material('Opening curved yellow cloth','#e1b951','#b79951')
    if rig.get('garment'):rig['garment'].data.materials[0]=gold
    replacements={'Tank broad golden highlight':H.material('Opening warm cloth highlight','#e8c56b'),
                  'Tank narrow neck fold':H.material('Opening fine cloth folds','#b2924c')}
    for obj in _children(rig['body']):
        if obj.type not in ('MESH','CURVE'):continue
        for slot in obj.material_slots:
            if slot.material:
                for prefix,new in replacements.items():
                    if slot.material.name.startswith(prefix):slot.material=new;break
