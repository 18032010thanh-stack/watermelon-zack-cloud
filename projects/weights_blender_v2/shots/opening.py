"""C00 opening confrontation, authored Blender geometry and source-frame poses.

Source cuts: 62,92,160,192,194,195,262,283,308. The first implemented
subshot is [195,262), where the steel bar bends against the hero and its
plates fly away. No image planes, source playback or generated imagery.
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
from assets.environment_helpers import Batch,Lines,material as EMat,collection,camera,look_at,rgb
from assets.environments import palette,_sky,_school,_railway,_tree,_scoreboard

FPS=30
SUPPORTED_RANGES=((195,262),)
CONFORM={'source_start_frame':0,'source_end_exclusive':308,'fps':30,
 'cuts':[62,92,160,192,194,195,262,283,308],
 'supported_ranges':[[195,262]],'notes':'Frame-exact cuts from supplied source; impact inverts for frame194.'}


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
    # Face has no blush or sweat in this scene.
    for obj in rig['objects']:
        if obj.name.startswith(('Tired eyebrow','Pink cheek','Sweat drop')):H.set_visible(obj,False)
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
    rig['objects']=_children(rig['root'])


def _plate(name,parent,radius=.435,thickness=.065):
    root=H.empty(name,parent);mat=H.material('Barbell worn blue iron','#565a75','#363c56');edge=H.material('Barbell pale edge','#8b91a6');ink=H.material('Barbell dark grooves','#34394e')
    n=64;cross=[(-thickness*.50,.045),(-thickness*.50,radius*.83),(-thickness*.42,radius*.96),(-thickness*.26,radius),(thickness*.26,radius),(thickness*.42,radius*.96),(thickness*.50,radius*.83),(thickness*.50,.045)]
    verts=[(x,r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n)) for x,r in cross for i in range(n)];faces=[]
    for j in range(len(cross)):
        k=(j+1)%len(cross)
        for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,k*n+(i+1)%n,k*n+i))
    obj=H.mesh_object(name+' solid iron ring',verts,faces,mat,root);H.shell(obj,.003)
    for p in obj.data.polygons:p.use_smooth=True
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
    return {'root':root,'items':items}


def build_scene():
    env=_stadium();hero=build_hero('C00.Hero');_hero_opening_details(hero);giant=build_giant('C00.Giant')
    bar=_bar_geometry();fx=_fx_geometry();cam=camera('C00.SourceMatchedCamera',(0,-5.2,1.82),(0,0,1.82),43.2)
    cam.data.clip_start=.04;cam.data.clip_end=800;cam.data.sensor_fit='HORIZONTAL';cam.data.dof.use_dof=True;cam.data.dof.focus_distance=5.4;cam.data.dof.aperture_fstop=5.0
    bpy.context.scene.camera=cam
    ctx={'environment':env,'hero':hero,'giant':giant,'bar':bar,'fx':fx,'camera':cam,'pose_cache':{},'metadata':{},'baked_frames':[]}
    ctx['transform_objects']=[cam,bar['root'],*bar['plates'],*[i['object'] for i in fx['items']]]
    evaluate(ctx,225);return ctx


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


def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError(f'Opening subshot frame {f} is not implemented; ranges={SUPPORTED_RANGES}')
    # Source F195–261: a held steel bar deforms against the motionless hero.
    t=(f-195)/30.;bend=smooth((f-199)/27.);groot=(-.70,0,0);gyaw=1.00;hroot=(.91,.30,0);hscale=1.22
    pose_hero(ctx['hero'],{'root':hroot,'scale':hscale,'yaw':-.90,'head_yaw':-.05,'mouth':'closed','left_hand':(.29,-.02,.74),'right_hand':(-.29,-.02,.74),'hip_bob':0,'leg_lengths':(.24,.24),'left_foot':(.14,.03,0),'right_foot':(-.14,-.02,0)})
    # Plate and hand trajectories are independent, but grip anchors are shared exactly with bar knots.
    contact=Vector((.785,.205,1.570));near=Vector((-.40,-.37,1.79));far=Vector((-.05,-.27,1.75));lefttip=Vector((-1.65,-.45,1.99))
    bendtip=Vector((1.18,.08,mix(1.67,1.58,bend)));end=Vector((mix(2.25,.92,bend),mix(.20,-.06,bend),mix(1.60,.88,bend)))
    points=[lefttip,near,far,contact,bendtip,end];_set_bar_points(ctx['bar'],points)
    tangent=far-near
    right,rr=_grip(groot,gyaw,near,tangent,(-.98,-.4,1.47))
    left,lr=_grip(groot,gyaw,far,tangent,(-.28,.18,1.56))
    pose_giant(ctx['giant'],{'root':groot,'yaw':gyaw,'left_hand':left,'right_hand':right,'hand_mode':'grip','wrapped_wrists':True,
        'left_elbow_pole':_local((-.34,.13,1.48),groot,gyaw),'right_elbow_pole':_local((-.98,-.4,1.47),groot,gyaw),
        'left_foot':(.25,-.02,0),'right_foot':(-.23,.05,0),'mouth':'clenched','mouth_open':.55,'head_yaw':.05,'hip_bob':-.025})
    for label,rot in (('left',lr),('right',rr)):ctx['giant']['hands'][label]['root'].rotation_quaternion=rot
    for i,plate in enumerate(ctx['bar']['plates']):
        leftside=i<4;j=i%4;origin=lefttip if leftside else end;axis=(near-lefttip).normalized() if leftside else (end-bendtip).normalized()
        release=204+j*3+(0 if leftside else 2);dt=max(0,(f-release)/30.)
        if f<release:
            plate.location=origin+axis*((j-1.5)*.073);plate.rotation_mode='QUATERNION';plate.rotation_quaternion=axis.to_track_quat('X','Z')
        else:
            rb=smooth((release-199)/27.)
            release_tip=Vector((mix(2.25,.92,rb),mix(.20,-.06,rb),mix(1.60,.88,rb)))
            release_bend=Vector((1.18,.08,mix(1.67,1.58,rb)))
            start=Vector((-1.65,-.45,1.99)) if leftside else release_tip
            axis=(near-lefttip).normalized() if leftside else (release_tip-release_bend).normalized()
            vel=Vector(((-.70-j*.40) if leftside else (1.50+j*.36),-.4-j*.16,2.50+j*.34))
            plate.location=start+axis*((j-1.5)*.073)+vel*dt+Vector((0,0,-1.5*dt*dt))
            plate.rotation_mode='QUATERNION';plate.rotation_quaternion=Quaternion(Vector((.4,1.5+j*.4,1.1+j*.3)).normalized(),dt*(1.8+j*.3)) @ axis.to_track_quat('X','Z')
        H.set_visible(plate,True)
    for i,item in enumerate(ctx['fx']['items']):
        age=max(0,t-item['delay']);on=f>=198 and age<1.9;ob=item['object'];H.set_visible(ob,on)
        origin=near if i%2 else contact
        ob.location=origin+item['speed']*age+Vector((.03*math.sin(age*16+item['seed']),0,-.35*age*age))
        ob.rotation_euler=(age*(i%7),age*(i%5),age*(i%3));s=max(.25,1-age*.33);ob.scale=(s,)*3
    cam=ctx['camera'];cam.location=(mix(.02,.03,clamp(t/2)),mix(-5.16,-5.34,clamp(t/2)),1.82);look_at(cam,(.02,0,1.82));cam.data.lens=43.2
    ctx['metadata']={'source_frame':f,'subshot':'side_impact','hand_bar_contacts':{'left':tuple(far),'right':tuple(near)},'bar_contact':tuple(contact),'plate_release_frames':[204,207,210,213,206,209,212,215]}
    bpy.context.view_layer.update();return ctx['metadata']


def bake(ctx,blender_frame):
    """Cache only. Animations are installed in finalize, after procedural renders.

    Immediate curve keyframes can make Blender re-evaluate an old pose during
    subsequent procedural dependency-graph updates. The cache avoids that.
    """
    frame=int(blender_frame)
    for rig in (ctx['hero'],ctx['giant']):
        rig['pose_cache'][frame]={o.name:[tuple(v.co) for v in o.data.vertices] for o in rig['deform_meshes']}
    objects={o.name:o for rig in (ctx['hero'],ctx['giant']) for o in rig['objects']}
    objects.update({o.name:o for o in ctx['transform_objects']})
    transforms={name:{'location':tuple(o.location),'rotation_mode':o.rotation_mode,
        'rotation_euler':tuple(o.rotation_euler),'rotation_quaternion':tuple(o.rotation_quaternion),
        'scale':tuple(o.scale),'hide_render':o.hide_render,'hide_viewport':o.hide_viewport} for name,o in objects.items()}
    ctx.setdefault('bake_cache',{})[frame]={'objects':transforms,
        'bar':[tuple(p.co) for p in ctx['bar']['bar'].data.splines[0].bezier_points],
        'lens':ctx['camera'].data.lens,'fstop':ctx['camera'].data.dof.aperture_fstop,
        'focus_distance':ctx['camera'].data.dof.focus_distance}
    ctx['baked_frames'].append(frame-1)
    return {'source_frame':frame-1,'rigs':2,'actual_grip_contacts':2}


def finalize(ctx):
    for frame,state in sorted(ctx.get('bake_cache',{}).items()):
        for name,values in state['objects'].items():
            obj=bpy.data.objects.get(name)
            if not obj:raise RuntimeError('Missing cached object '+name)
            obj.rotation_mode=values['rotation_mode']
            for path in ('location','rotation_euler','rotation_quaternion','scale','hide_render','hide_viewport'):
                setattr(obj,path,values[path]);obj.keyframe_insert(data_path=path,frame=frame)
        for bp,co in zip(ctx['bar']['bar'].data.splines[0].bezier_points,state['bar']):
            bp.co=co;bp.keyframe_insert(data_path='co',frame=frame)
        camera=ctx['camera'].data;camera.lens=state['lens'];camera.keyframe_insert(data_path='lens',frame=frame)
        for path,key in (('aperture_fstop','fstop'),('focus_distance','focus_distance')):
            setattr(camera.dof,path,state[key]);camera.dof.keyframe_insert(data_path=path,frame=frame)
    finalize_bake(ctx['hero']);finalize_bake(ctx['giant'])
    for action in bpy.data.actions:
        curves=getattr(action,'fcurves',[])
        if not curves:
            curves=[fc for layer in getattr(action,'layers',[]) for strip in layer.strips for bag in getattr(strip,'channelbags',[]) for fc in bag.fcurves]
        for fc in curves:
            for key in fc.keyframe_points:key.interpolation='CONSTANT' if fc.data_path.endswith(('hide_render','hide_viewport')) else 'LINEAR'
    ctx.get('bake_cache',{}).clear();return ctx


def _opening_tank(rig):
    """A rounded cloth volume avoids an extruded silhouette in the profile shot."""
    body=rig['body'];gold=H.material('Opening curved yellow cloth','#dbaa3b','#aa7d32');ink=H.material('Opening tank edge','#272232')
    for obj in rig['objects']:
        if obj.name.startswith(('Yellow tank top','Neck shadow','Tank lit panel','Tank lower fold','White upper chest','Collarbone')):H.set_visible(obj,False)
    H.sphere('Opening clavicle volume',(0,0,1.195),(.235,.119,.115),H.material('Opening chest porcelain','#f8f5fc','#c3b6d8'),body,.004,36,24)
    around=72;rings=12;verts=[];faces=[];toppts=[]
    for j in range(rings):
        u=j/(rings-1)
        for i in range(around):
            a=math.tau*i/around;front=max(0,-math.sin(a));side=abs(math.cos(a))
            knots=[(0,1.105),(.423,1.129),(.706,1.173),(.815,1.265),(1,1.135)] if math.sin(a)<0 else [(0,1.225),(.70,1.255),(.815,1.265),(1,1.135)]
            top=knots[-1][1]
            for (qa,za),(qb,zb) in zip(knots,knots[1:]):
                if qa<=side<=qb:top=mix(za,zb,smooth((side-qa)/(qb-qa)));break
            z=.683+(top-.683)*u;rx=.211+.039*max(0,(z-1.1)/.17);ry=.138
            point=(rx*math.cos(a),ry*math.sin(a),z);verts.append(point)
            if j==rings-1:toppts.append(point)
    for j in range(rings-1):
        for i in range(around):faces.append((j*around+i,j*around+(i+1)%around,(j+1)*around+(i+1)%around,(j+1)*around+i))
    cloth=H.mesh_object('Opening real rounded tank',verts,faces,gold,body)
    solid=cloth.modifiers.new('Actual cloth thickness','SOLIDIFY');solid.thickness=.005
    bpy.context.view_layer.objects.active=cloth;bpy.ops.object.modifier_apply(modifier=solid.name)
    for p in cloth.data.polygons:p.use_smooth=True
    H.shell(cloth,.005)
    H.stroke('Opening rounded tank neck and arms',toppts,ink,body,.004,True)
    H.stroke('Opening cloth hem',[(.213*math.cos(i*math.tau/72),.141*math.sin(i*math.tau/72),.684) for i in range(72)],ink,body,.003,True)
    for side in (-1,1):
        pts=[(side*.021,-.121,1.234),(side*.091,-.113,1.251),(side*.145,-.096,1.238)]
        H.stroke('Opening collarbone',pts,H.material('Opening collarbone shade','#b4a8cc'),body,.003)
    # Curved triangular fan follows the front cloth surface rather than a floating flat patch.
    border=[(-.150,1.145),(-.105,1.119),(-.05,1.107),(0,1.105),(.05,1.107),(.105,1.119),(.15,1.145),(.115,1.080),(.06,1.034),(0,1.022),(-.06,1.034),(-.115,1.080)]
    def loc(x,z):return (x,-.143*math.sqrt(max(.05,1-(x/.219)**2))-.004,z)
    v=[loc(0,1.077)]+[loc(x,z) for x,z in border];f=[(0,i+1,(i+1)%len(border)+1) for i in range(len(border))]
    H.mesh_object('Opening soft neckline cloth shadow',v,f,H.material('Opening cloth neck shadow','#aa7c2d'),body)
