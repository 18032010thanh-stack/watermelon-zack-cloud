"""Reference-shaped, hand-authored Blender 3D characters.

No images, image generation, traced video playback, downloaded sprites or image
planes are used. Front is -Y, up is +Z, height is about 2.02 Blender units.
Pose targets are ROOT-LOCAL metres; left is the character's anatomical left
(screen right in a frontal camera, +X).
"""
from __future__ import annotations
import math
import random
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig_helpers import (material,outline_material,empty,mesh_object,sphere,box,shell,
    stroke,patch,ellipse,profile,tube,update_tube,two_bone,orient_z,set_visible)

SKIN='#f8f5fc';SHADE='#c3b6d8';INK='#1d192a'

def mats():
    result={
        'skin':material('Hero porcelain white',SKIN,SHADE),
        'skin_flat':material('Hero face white',SKIN),
        'shade':material('Lavender accents',SHADE),
        'ink':material('Fine dark plum ink',INK),
        'gold':material('Tank ochre yellow','#ecb333','#c28924'),
        'gold_light':material('Tank highlights','#f8c844'),
        'gold_dark':material('Tank neck shadow','#b47b20'),
        'navy':material('Dark blue cloth','#263b65','#182847'),
        'navy_light':material('Blue cloth folds','#3d4f78'),
        'metal':material('Worn iron weights','#42434e','#292936'),
        'metal_edge':material('Cuff edge wear','#89909a'),
        'rust':material('Iron rust patches','#8e5b47'),
        'label':material('Worn weight engraving','#cbc8c1'),
        'shoe':material('Simple dark shoes','#373746','#22212b'),
        'sole':material('Dull warm shoe sole','#bdb8b3'),
        'mouth':material('Mouth interior','#462334'),
        'tongue':material('Tongue muted pink','#dc7e9f'),
        'cheek':material('Soft pink cheeks','#efa2bf'),
    }
    _hero_screen_light(result['skin'])
    return result

def _hero_screen_light(mat):
    """Keep the source's small lavender rim readable in front/back camera cuts."""
    if mat.get('hero_screen_light'):return
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    dot=next(n for n in nodes if n.bl_idname=='ShaderNodeVectorMath' and n.operation=='DOT_PRODUCT')
    geom=next(n for n in nodes if n.bl_idname=='ShaderNodeNewGeometry')
    transform=nodes.new('ShaderNodeVectorTransform');transform.vector_type='NORMAL';transform.convert_from='WORLD';transform.convert_to='CAMERA'
    links.new(geom.outputs['Normal'],transform.inputs['Vector']);links.new(transform.outputs['Vector'],dot.inputs[0])
    dot.inputs[1].default_value=Vector((.50,.40,-1.)).normalized()
    ramp=next(n for n in nodes if n.bl_idname=='ShaderNodeValToRGB');ramp.color_ramp.elements[1].position=.10
    mat['hero_screen_light']=True

def _hero_chest(parent,m):
    sections=[(1.105,.215,.112),(1.175,.251,.124),(1.223,.286,.128),
              (1.250,.302,.126),(1.270,.280,.118),(1.290,.175,.098),
              (1.310,.106,.081),(1.340,.087,.075)]
    around=48;verts=[];faces=[]
    for z,rx,ry in sections:
        for i in range(around):
            angle=i*math.tau/around;verts.append((rx*math.cos(angle),ry*math.sin(angle),z))
    for j in range(len(sections)-1):
        for i in range(around):faces.append((j*around+i,j*around+(i+1)%around,(j+1)*around+(i+1)%around,(j+1)*around+i))
    ob=mesh_object('White upper chest continuous trapezius',verts,faces,m['skin'],parent)
    for face in ob.data.polygons:face.use_smooth=True
    shell(ob,.0035)
    for side in (-1,1):
        stroke('Collarbone',[(side*.024,-.129,1.245),(side*.079,-.132,1.253),(side*.143,-.128,1.248)],m['shade'],parent,.0025)
        stroke('Neck tendon',[(side*.063,-.079,1.336),(side*.075,-.091,1.302),(side*.105,-.109,1.284)],m['shade'],parent,.0015)
    return ob

def _hero_tank(parent,m):
    """Thin curved cloth with a rounded U neck and real side armholes."""
    def mix(a,b,t):return a+(b-a)*t
    def top_height(side,front):
        knots=[(0,1.155),(.30,1.158),(.60,1.179),(.78,1.217),(.88,1.267),(.96,1.252),(1,1.100)] if front else [(0,1.266),(.60,1.279),(.88,1.267),(.96,1.252),(1,1.100)]
        for (xa,za),(xb,zb) in zip(knots,knots[1:]):
            if xa<=side<=xb:
                t=(side-xa)/(xb-xa);return mix(za,zb,t*t*(3-2*t))
        return knots[-1][1]
    def radius(z):return .212+.068*max(0.,min(1.,(z-.72)/.55))
    def front_point(x,z,extra=.003):return (x,-.141*math.sqrt(max(.04,1-(x/radius(z))**2))-extra,z)
    around=72;rings=16;verts=[];faces=[];top=[]
    for j in range(rings):
        u=j/(rings-1)
        for i in range(around):
            angle=i*math.tau/around;z=mix(.682,top_height(abs(math.cos(angle)),math.sin(angle)<0),u)
            v=(radius(z)*math.cos(angle),.139*math.sin(angle),z);verts.append(v)
            if j==rings-1:top.append(v)
    for j in range(rings-1):
        for i in range(around):faces.append((j*around+i,j*around+(i+1)%around,(j+1)*around+(i+1)%around,(j+1)*around+i))
    garment=mesh_object('Yellow tank top curved cloth',verts,faces,m['gold'],parent)
    for face in garment.data.polygons:face.use_smooth=True
    shell(garment,.004)
    stroke('Tank neck and armhole binding',top,m['ink'],parent,.0036,True)
    shadow=material('Tank narrow neck fold','#c79431');points=[]
    for i in range(33):
        x=-.205+i*.410/32;u=abs(x)/.274;z=top_height(u,True);points.extend([front_point(x,z-.004),front_point(x,z-.024)])
    mesh_object('Neck shadow narrow curved band',points,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(32)],shadow,parent)
    for points,width in [([(-.195,1.077),(-.171,1.028),(-.174,.962)],.0023),
                         ([(.195,1.079),(.170,1.020),(.174,.979)],.0021),
                         ([(-.162,.801),(-.106,.773),(-.031,.764)],.0024),
                         ([(.090,.785),(.144,.802),(.183,.838)],.0021),
                         ([(-.160,.720),(-.070,.706),(.042,.712),(.145,.729)],.0025)]:
        stroke('Tank natural cloth fold',[front_point(x,z,.005) for x,z in points],shadow,parent,width)
    light=material('Tank broad golden highlight','#f0bd40')
    patch('Tank lit panel',[front_point(x,z,.004) for x,z in [(-.120,1.100),(-.118,.984),(-.092,.915),(.020,.903),(.101,.948),(.136,1.096),(.078,1.121),(-.041,1.122)]],light,parent)
    return garment

def _arm_surface_line(name,parent,arm,controls,mat,width=.0018):
    path=[]
    for a,b in zip(controls,controls[1:]):
        for i in range(6):
            t=i/6;t=t*t*(3-2*t);path.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    path.append(controls[-1]);ob=mesh_object(name,[(0,0,0)]*(len(path)*2),[(j*2,j*2+1,j*2+3,j*2+2) for j in range(len(path)-1)],mat,parent)
    arm.setdefault('surface_lines',[]).append({'object':ob,'path':path,'width':width,'offset':.002})
    return ob

def _children(root):
    result=[root]
    for child in root.children:result.extend(_children(child))
    return result

def _face_y(x,z):
    return -.283*math.sqrt(max(.08,1-(x/.303)**2-(z/.303)**2))-.007

def _hero_face(parent,m):
    head=sphere('Hero round head',(0,0,0),(.303,.283,.303),m['skin'],parent,.011,48,32)
    # Every face feature is actual geometry; no raster texture.
    for side in (-1,1):
        x=side*.113
        brow=[(x-.037,_face_y(x-.037,.108)-.008,.108),
              (x,_face_y(x,.114)-.008,.114),
              (x+.035,_face_y(x+.035,.109)-.008,.109)]
        stroke('Tired eyebrow',brow,m['ink'],parent,.006)
        cheek_x=side*.160;cheek_z=-.045
        ellipse('Pink cheek',cheek_x,_face_y(cheek_x,cheek_z)-.005,cheek_z,.040,.019,m['cheek'],parent)
    eyes=empty('Eyelids and half closed eyes',parent);eye_controls={}
    for side in (-1,1):
        x=side*.112;contour=[];control=empty('Hero individual eyelid tilt '+str(side),eyes,(x,0,.015));eye_controls[side]=control
        for i in range(25):
            angle=i*math.pi/24;xx=x+.026*math.cos(angle);zz=.044-.063*math.sin(angle)
            contour.append((xx-x,_face_y(xx,zz)-.012,zz-.015))
        patch('Half closed black eye',contour,m['ink'],control)
        lid=[(dx,_face_y(x+dx,.046)-.016,.031+.002*math.cos(dx/.036*math.pi/2)) for dx in (-.036,-.018,0,.018,.036)]
        stroke('Upper eyelid',lid,m['ink'],control,.0036)
        xx=x-.006;zz=.026
        ellipse('Half closed eye catchlight',xx-x,_face_y(xx,zz)-.016,zz-.015,.0065,.0082,m['skin_flat'],control)
    mouth=empty('Hero mouth expression',parent,(0,0,-.082))
    mouth_y=_face_y(0,-.082)-.015
    ellipse('Mouth outline',0,mouth_y,0,.044,.044,m['ink'],mouth)
    ellipse('Mouth dark opening',0,mouth_y-.002,0,.032,.033,m['mouth'],mouth)
    ellipse('Visible tongue',0,mouth_y-.004,-.014,.022,.011,m['tongue'],mouth)
    teeth=patch('Clenched teeth',[(-.030,mouth_y-.006,.015),(.030,mouth_y-.006,.015),
                (.027,mouth_y-.006,-.004),(-.027,mouth_y-.006,-.004)],m['skin_flat'],mouth)
    teeth.hide_render=True
    clenched=empty('Hero clenched rectangular mouth',parent,(0,0,-.082))
    box('Rounded black clenched lip',(0,mouth_y-.003,0),(.112,.008,.050),m['ink'],clenched,.009,0)
    for row in (-1,1):
        for col in (-1,0,1):
            box('Individual white clenched tooth',(col*.032,mouth_y-.009,row*.009),(.026,.003,.013),m['skin_flat'],clenched,.0023,0)
    set_visible(clenched,False)
    closed=stroke('Closed mouth',[(-.032,mouth_y-.009,0),(.032,mouth_y-.009,0)],m['ink'],parent,.006)
    closed.location.z=-.082;closed.hide_render=True
    for x,z,sz in [(-.175,.170,.026),(.208,.125,.030),(.240,.067,.024),(.235,-.043,.023)]:
        y=_face_y(x,z)-.009
        points=[(x,y,z+sz),(x+sz*.42,y,z-sz*.05),(x+sz*.37,y,z-sz*.58),
                (x,y,z-sz*.73),(x-sz*.36,y,z-sz*.50),(x-sz*.4,y,z)]
        patch('Sweat drop',points,material('Sweat pale blue','#e0edf5'),parent,.002)
    stroke('Single curl',[(.014,-.015,.294),(.025,-.016,.339),(.017,-.015,.371),
                         (-.013,-.016,.383),(-.042,-.016,.365),(-.041,-.017,.341),
                         (-.016,-.019,.337),(-.004,-.018,.350)],m['ink'],parent,.008)
    return {'head':head,'eyes':eyes,'eye_controls':eye_controls,'mouth':mouth,'teeth':teeth,'closed_mouth':closed,'clenched_mouth':clenched}

def _ring_half(name,parent,start,end,m,outer=.102,inner=.073,height=.115):
    segments=24;verts=[]
    for z in (-height/2,height/2):
        for r in (outer,inner):
            for i in range(segments+1):
                a=start+(end-start)*i/segments;verts.append((r*math.cos(a),r*math.sin(a),z))
    n=segments+1;faces=[]
    for i in range(segments):
        faces.extend([(i,i+1,2*n+i+1,2*n+i),
                      (n+i+1,n+i,3*n+i,3*n+i+1),
                      (2*n+i,2*n+i+1,3*n+i+1,3*n+i),
                      (i+1,i,n+i,n+i+1)])
    faces.extend([(0,2*n,3*n,n),(segments,n+segments,3*n+segments,2*n+segments)])
    obj=mesh_object(name,verts,faces,m['metal'],parent)
    bevel=obj.modifiers.new('Rounded worn iron edges','BEVEL');bevel.width=.0038;bevel.segments=3
    bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=bevel.name)
    for p in obj.data.polygons:p.use_smooth=True
    # Thin authored edge curves make the mechanical outline independent of lighting.
    for z in (-height/2,height/2):
        stroke(name+' rim',[(outer*math.cos(start+(end-start)*i/24),outer*math.sin(start+(end-start)*i/24),z) for i in range(25)],m['ink'],parent,.0035)
    return obj

def build_cuff(parent,name,m=None,radius=.102,height=.115):
    m=m or mats();root=empty(name,parent)
    front=empty(name+' front half',root)
    _ring_half(name+' front iron',front,math.pi,math.tau,m,radius,radius*.715,height)
    hinge=empty(name+' rear hinge control',root,(-radius,0,0))
    back=empty(name+' back half',hinge,(radius,0,0))
    _ring_half(name+' rear iron',back,0,math.pi,m,radius,radius*.715,height)
    box(name+' latch',(-radius*.90,-radius*.45,0),(radius*.39,.027,height*.52),m['metal_edge'],front,.004,.002)
    box(name+' latch tongue',(-radius*.90,-radius*.59,0),(radius*.24,.017,height*.25),m['label'],front,.002,.001)
    sphere(name+' hinge pin',(-radius,0,0),(.014,.017,height*.63),m['metal_edge'],root,.001,16,12)
    text=bpy.data.curves.new(name+' 1000LB lettering','FONT');text.body='1000 LB';text.align_x='CENTER';text.align_y='CENTER'
    text.size=radius*.25;text.extrude=.0007;text.bevel_depth=.0001
    label=bpy.data.objects.new(name+' real font geometry',text);bpy.context.collection.objects.link(label)
    label.parent=front;label.location=(0,-radius-.0015,0);label.rotation_euler=(math.pi/2,0,0);text.materials.append(m['label'])
    rng=random.Random(sum(map(ord,name)))
    for i in range(12):
        angle=rng.uniform(math.pi*1.08,math.pi*1.92);z=rng.uniform(-height*.42,height*.42)
        r=radius+.0019;dx=rng.uniform(.0015,.004)
        patch(name+' authored rust',[(r*math.cos(angle),r*math.sin(angle),z),
              (r*math.cos(angle+dx/r),r*math.sin(angle+dx/r),z+dx*.5),
              (r*math.cos(angle+dx*.4/r),r*math.sin(angle+dx*.4/r),z+dx*1.5)],m['rust'],front)
    return {'root':root,'hinge':hinge,'front':front,'back':back}

def _hand(parent,name,m,skin_key='skin'):
    root=empty(name,parent)
    sphere(name+' palm',(0,0,-.055),(.054,.034,.061),m[skin_key],root,.004,24,16)
    for i in range(4):
        x=(i-1.5)*.022
        sphere(name+' curled finger'+str(i),(x,-.022,-.075),(.015,.025,.031),m[skin_key],root,.002,16,12)
    sphere(name+' thumb',(-.048,-.013,-.048),(.021,.027,.038),m[skin_key],root,.003,20,14)
    return root

def _shoe(parent,name,m,width=.18,length=.27):
    root=empty(name,parent)
    box(name+' sole',(0,-.043,.029),(width,length,.050),m['sole'],root,.022,.003)
    shoe=box(name+' upper',(0,-.038,.073),(width*.91,length*.94,.103),m['shoe'],root,.035,.004)
    patch(name+' upper grey inset',[(-width*.30,-.145,.107),(width*.30,-.145,.107),
          (width*.28,-.081,.132),(-width*.28,-.081,.132)],m['metal_edge'],root)
    return root

def build_hero(name='Hero'):
    m=mats();root=empty(name);body=empty(name+' torso control',root)
    sphere('White torso under garment',(0,.012,1.005),(.242,.123,.285),m['skin'],body,.004)
    sphere('White neck',(0,0,1.300),(.105,.087,.115),m['skin'],body,.004)
    _hero_chest(body,m);garment=_hero_tank(body,m)
    face=empty(name+' head control',body,(0,0,1.638));features=_hero_face(face,m)
    pelvis=sphere('Navy hip', (0,.005,.658),(.184,.114,.108),m['navy'],body,.004,32,20)
    rig={'kind':'hero','root':root,'body':body,'head_control':face,'features':features,
         'arms':{},'legs':{},'hands':{},'feet':{},'cuffs':{},'shoulders':{},'knee_details':{},'arm_details':{},'forearm_details':{},'joint_positions':{},'pose_cache':{},'height':2.025,'garment':garment}
    prints=empty('Optional cottage white handprints',body)
    for side in (-1,1):
        hand=empty('Cloth handprint',prints,(side*.094,-.145,1.020+(.015 if side==1 else 0)))
        hand.rotation_euler.y=side*.12
        white=material('Cottage chalk handprints','#efdfb4')
        ellipse('Chalk palm',0,0,0,.034,.030,white,hand)
        for xx,zz in [(-.025,.056),(-.008,.065),(.009,.066),(.025,.055)]:
            stroke('Chalk finger',[(xx,0,.020),(xx*1.18,0,zz)],white,hand,.007)
        stroke('Chalk thumb',[(.025,0,.001),(.046,0,.026)],white,hand,.008)
    rig['prints']=prints
    for side,label in ((1,'left'),(-1,'right')):
        arm=tube(name+' '+label+' continuous arm',root,m['skin'],(.060,.041,.035),.0055,count=33,around=20)
        arm['start_extension']=.035
        arm['radius_profile']=((0,.012),(.060,.043),(.140,.066),(.230,.061),(.350,.052),(.500,.039),(.640,.047),(.780,.042),(1,.035))
        rig['arms'][label]=arm
        rig['legs'][label]=tube(name+' '+label+' continuous trouser',root,m['navy'],(.084,.076,.069),.006)
        rig['shoulders'][label]=empty(name+' '+label+' shoulder landmark',root,(side*.304,0,1.245))
        crease=empty(name+' '+label+' knee folds',root)
        stroke('Trouser knee fold',[(-.055,-.080,.012),(-.018,-.083,-.004),(.036,-.080,.004)],m['navy_light'],crease,.003)
        stroke('Trouser lower fold',[(-.030,-.078,-.027),(.006,-.081,-.037),(.045,-.077,-.029)],material('Trouser fold shadow','#192a4b'),crease,.002)
        rig['knee_details'][label]=crease
        detail=empty(name+' '+label+' upper arm contour',root)
        rig['arm_details'][label]=detail
        forearm=empty(name+' '+label+' forearm definition',root)
        rig['forearm_details'][label]=forearm
        anatomy=material('Hero anatomy contour','#aaa0b8');front=math.pi*1.5
        _arm_surface_line('Hero source deltoid groove '+label,root,arm,[(.14,front-side*.58),(.23,front-side*.52),(.31,front-side*.16)],anatomy,.0020)
        _arm_surface_line('Hero source inner bicep '+label,root,arm,[(.26,front+side*.28),(.34,front+side*.36),(.43,front+side*.15)],anatomy,.0018)
        _arm_surface_line('Hero source long forearm '+label,root,arm,[(.59,front-side*.22),(.73,front-side*.31),(.88,front-side*.10)],anatomy,.0017)
        rig['hands'][label]=_hand(root,name+' '+label+' hand',m)
        rig['feet'][label]=_shoe(root,name+' '+label+' shoe',m)
        ankle=sphere(name+' '+label+' exposed ankle',(side*.13,0,.213),(.059,.057,.087),m['skin'],root,.003,24,16)
        rig.setdefault('ankles',{})[label]=ankle
        rig['cuffs']['wrist_'+('L' if side==1 else 'R')]=build_cuff(root,name+' '+label+' wrist weight',m,.096,.120)
        rig['cuffs']['ankle_'+('L' if side==1 else 'R')]=build_cuff(root,name+' '+label+' ankle weight',m,.108,.130)
    rig['deform_meshes']=[ob for entry in list(rig['arms'].values())+list(rig['legs'].values()) for ob in (entry['object'],entry['ink']) if ob]
    rig['deform_meshes'] += [line['object'] for arm in rig['arms'].values() for line in arm.get('surface_lines',[])]
    rig['objects']=_children(root);pose_hero(rig,{})
    return rig

def _pose_root(rig,pose):
    root=rig['root'];root.location=pose.get('root',(0,0,0));s=pose.get('scale',1.0)
    root.scale=(s,s,s);root.rotation_euler=(0,0,pose.get('yaw',0))

def pose_hero(rig,pose):
    _pose_root(rig,pose);bob=float(pose.get('hip_bob',0));rig['body'].location.z=bob
    rig['head_control'].rotation_euler=(0,pose.get('head_tilt',0),pose.get('head_yaw',0))
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*.13,0,0)));ankle=foot+Vector((0,.025,.195))
        hip=Vector((side*.13,.015,.670+bob));knee=two_bone(hip,ankle,*pose.get('leg_lengths',(.315,.315)),pose.get(label+'_knee_pole',(side*.16,-.45,.4+bob)))
        pant_end=ankle+Vector((0,0,.057));update_tube(rig['legs'][label],hip,knee,pant_end)
        rig['knee_details'][label].location=knee
        rig['feet'][label].location=foot;rig['feet'][label].rotation_euler.x=pose.get(label+'_foot_roll',0)
        rig['ankles'][label].location=ankle+Vector((0,0,.010))
        cuff=rig['cuffs']['ankle_'+('L' if side==1 else 'R')];cuff['root'].location=foot+Vector((0,.015,.135))
        shoulder=Vector((side*pose.get('shoulder_width',.304),0,1.245+bob))
        rig['shoulders'][label].location=shoulder
        wrist=Vector(pose.get(label+'_hand',(side*.335,-.012,.785+bob)))
        elbow_pole=pose.get(label+'_elbow_pole',(side*.30,-.45,.98+bob))
        elbow=two_bone(shoulder,wrist,.265,.255,elbow_pole)
        update_tube(rig['arms'][label],shoulder,elbow,wrist)
        rig['arm_details'][label].location=(shoulder+elbow)*.5;orient_z(rig['arm_details'][label],shoulder-elbow)
        rig['forearm_details'][label].location=(elbow+wrist)*.5;orient_z(rig['forearm_details'][label],elbow-wrist)
        rig['hands'][label].location=wrist;orient_z(rig['hands'][label],elbow-wrist)
        cuff=rig['cuffs']['wrist_'+('L' if side==1 else 'R')];cuff['root'].location=wrist+((elbow-wrist).normalized()*.016)
        orient_z(cuff['root'],elbow-wrist)
        rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),
               'shoulder':tuple(shoulder),'elbow':tuple(elbow),'wrist':tuple(wrist),'sole':tuple(foot)}
    for name,cuff in rig['cuffs'].items():
        cuff['hinge'].rotation_euler.z=pose.get('cuff_open',{}).get(name,0)
        set_visible(cuff['root'],pose.get('cuff_visible',{}).get(name,True))
    features=rig['features'];blink=max(0,min(1,pose.get('blink',0)))
    set_visible(rig['prints'],pose.get('shirt_handprints',False))
    features['eyes'].scale.z=max(.06,1-blink)*pose.get('eye_squint',rig.get('eye_squint',1.))
    for side,control in features['eye_controls'].items():control.rotation_euler.y=-side*pose.get('eye_tilt',rig.get('eye_tilt',0.))
    mode=pose.get('mouth','O');features['mouth'].scale.z=1
    set_visible(features['mouth'],mode not in ('closed','tense','clenched'))
    set_visible(features['teeth'],False)
    set_visible(features['clenched_mouth'],mode in ('tense','clenched'))
    set_visible(features['closed_mouth'],mode=='closed')
    return rig

def build_passer(name='Passer'):
    m=mats();m['person_skin']=material('Passer warm skin','#ebd2bc','#c5a696')
    m['navy']=material('Passer tracksuit blue','#294c83','#20385f')
    m['navy_light']=material('Passer blue fold accents','#456b9c')
    cream=material('Passer cream piping','#ded8c6');hairmat=material('Passer brown hair','#715441','#4c3b34')
    root=empty(name);body=empty(name+' torso control',root)
    profile('Blue tracksuit jacket',[(-.22,1.62),(-.12,1.69),(.12,1.69),(.22,1.62),(.225,1.42),(.18,1.10),(.02,1.08),(0,1.13),(-.02,1.08),(-.18,1.10),(-.225,1.42)],.22,m['navy'],body,.012,.004)
    patch('Cream shirt insert',[(-.183,-.126,1.659),(-.065,-.126,1.705),(.065,-.126,1.705),(.183,-.126,1.659),
          (.090,-.130,1.558),(.045,-.131,1.493),(.036,-.131,1.245),(-.036,-.131,1.245),
          (-.045,-.131,1.493),(-.090,-.130,1.558)],cream,body)
    ellipse('Passer round club badge',.145,-.134,1.520,.019,.024,cream,body,.0015)
    patch('Badge orange shield',[(.145,-.137,1.539),(.159,-.137,1.525),(.145,-.137,1.518)],material('Club badge orange','#d57a3f'),body)
    patch('Badge blue shield',[(.130,-.138,1.522),(.145,-.138,1.518),(.148,-.138,1.503),(.136,-.138,1.507)],m['navy_light'],body)
    stroke('Badge fine divider',[(.145,-.139,1.537),(.143,-.139,1.508)],m['ink'],body,.001)
    for side in (-1,1):
        stroke('Jacket shoulder piping',[(side*.105,-.114,1.675),(side*.190,-.11,1.635),(side*.226,-.089,1.57)],cream,body,.009)
        stroke('Jacket opening',[(side*.183,-.132,1.659),(side*.090,-.134,1.558),(side*.045,-.135,1.493),(side*.040,-.135,1.105)],m['ink'],body,.0025)
        stroke('Jacket tailored waist seam',[(side*.192,-.118,1.43),(side*.167,-.123,1.29),(side*.180,-.118,1.12)],m['navy_light'],body,.003)
    sphere('Passer neck',(0,0,1.731),(.065,.062,.096),m['person_skin'],body,.003)
    head=empty(name+' head control',body,(0,0,1.867))
    sphere('Passer human face',(0,0,0),(.115,.092,.156),m['person_skin'],head,.004,32,24)
    for side in (-1,1):
        sphere('Passer ear',(side*.112,-.004,-.012),(.018,.022,.036),m['person_skin'],head,.002,20,14)
        ellipse('Passer eye',side*.046,-.091,.011,.017,.008,material('Off white eyes','#e5dfd5'),head)
        ellipse('Passer iris',side*.046,-.093,.009,.006,.009,m['ink'],head)
        stroke('Passer brow',[(side*.027,-.090,.045),(side*.049,-.090,.051),(side*.068,-.082,.045)],m['ink'],head,.003)
    sphere('Passer nose',(0,-.094,-.020),(.012,.019,.027),m['person_skin'],head,.001,20,14)
    stroke('Passer small mouth',[(-.022,-.088,-.071),(0,-.094,-.074),(.020,-.088,-.071)],material('Passer lip','#9a6660'),head,.0025)
    hair=profile('Passer swept brown hairstyle',[(-.113,.031),(-.122,.082),(-.097,.139),(-.043,.166),(.029,.167),(.091,.135),(.120,.084),(.112,.021),(.089,.071),(.065,.105),(-.069,.104),(-.092,.052)],.179,hairmat,head,.011,.003)
    stroke('Hair highlight',[(-.084,-.102,.121),(-.025,-.106,.142),(.038,-.103,.139),(.083,-.097,.117)],material('Hair edge light','#b19070'),head,.004)
    rig={'kind':'passer','root':root,'body':body,'head_control':head,'arms':{},'legs':{},'hands':{},'feet':{},'piping':{},'joint_positions':{},'pose_cache':{},'height':2.04}
    for side,label in ((1,'left'),(-1,'right')):
        rig['arms'][label]=tube(name+' '+label+' jacket sleeve',root,m['navy'],(.068,.054,.043),.004)
        rig['legs'][label]=tube(name+' '+label+' trouser leg',root,m['navy'],(.072,.061,.047),.0035)
        rig['hands'][label]=_hand(root,name+' '+label+' hand',m,'person_skin')
        rig['feet'][label]=_shoe(root,name+' '+label+' shoe',m,.155,.265)
        rig['piping'][label]={part:_limb_piping(name+' '+label+' '+part+' cream piping',root,rig[part][label],cream) for part in ('arms','legs')}
    cup=empty(name+' white cup with blue stripe',root)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.045,depth=.105,location=(0,0,0))
    ob=bpy.context.object;ob.name='Actual ceramic cup';ob.parent=cup;ob.data.materials.append(cream);shell(ob,.0025)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.0455,depth=.027,location=(0,0,0))
    ob=bpy.context.object;ob.name='Cup blue stripe';ob.parent=cup;ob.data.materials.append(m['navy_light'])
    stroke('Cup upper rim',[(.046*math.cos(a*math.tau/32),.046*math.sin(a*math.tau/32),.053) for a in range(32)],m['ink'],cup,.002,True)
    rig['cup']=cup;rig['deform_meshes']=[ob for entry in list(rig['arms'].values())+list(rig['legs'].values()) for ob in (entry['object'],entry['ink']) if ob]
    rig['deform_meshes'] += [ob for entry in rig['piping'].values() for ob in entry.values()]
    rig['objects']=_children(root);pose_passer(rig,{})
    return rig

def pose_passer(rig,pose):
    _pose_root(rig,pose);bob=pose.get('hip_bob',0);rig['body'].location.z=bob
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*.105,0,0)));ankle=foot+Vector((0,.02,.11))
        hip=Vector((side*.10,0,1.10+bob));knee=two_bone(hip,ankle,.54,.54,(side*.12,-.6,.6))
        update_tube(rig['legs'][label],hip,knee,ankle)
        _update_limb_piping(rig['piping'][label]['legs'],rig['legs'][label],(side*.94,-.35,0),.008)
        rig['feet'][label].location=foot;rig['feet'][label].rotation_euler.x=pose.get(label+'_foot_roll',0)
        shoulder=Vector((side*.229,0,1.606+bob))
        default=(.08,-.155,1.27+bob) if side==1 else (-.05,-.18,1.455+bob)
        wrist=Vector(pose.get(label+'_hand',default));elbow=two_bone(shoulder,wrist,.30,.29,(side*.35,-.10,1.33+bob))
        update_tube(rig['arms'][label],shoulder,elbow,wrist)
        _update_limb_piping(rig['piping'][label]['arms'],rig['arms'][label],(side*.94,-.35,0),.007)
        rig['hands'][label].location=wrist;orient_z(rig['hands'][label],elbow-wrist)
        rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),'shoulder':tuple(shoulder),'elbow':tuple(elbow),'wrist':tuple(wrist),'sole':tuple(foot)}
    rig['cup'].location=Vector(rig['joint_positions']['right']['wrist'])+Vector((.048,-.075,.025))
    return rig


def _limb_piping(name,parent,limb,mat):
    n=limb['count'];obj=mesh_object(name,[(0,0,0)]*(n*2),[(j*2,j*2+1,j*2+3,j*2+2) for j in range(n-1)],mat,parent)
    return obj


def _update_limb_piping(obj,limb,direction,width):
    n=limb['count'];around=limb['around'];source=limb['object'].data.vertices;centers=[]
    for j in range(n):centers.append(sum((source[j*around+i].co for i in range(around)),Vector((0,0,0)))/around)
    desired=Vector(direction)
    for j,center in enumerate(centers):
        tangent=(centers[min(n-1,j+1)]-centers[max(0,j-1)]).normalized()
        radial=desired-tangent*desired.dot(tangent)
        if radial.length<1e-6:radial=Vector((0,-1,0))
        radial.normalize();across=tangent.cross(radial).normalized()
        radius=(source[j*around].co-center).length+.005
        for k,side in enumerate((-1,1)):obj.data.vertices[j*2+k].co=center+radial*radius+across*(side*width*.5)
    obj.data.update()

def bake_pose(rig,frame):
    """Record an editable pose; finalize after procedural renders complete."""
    from bake_helpers import capture_pose
    capture_pose(rig,frame)


def finalize_bake(rig):
    """Write sparse transforms and one shape key per distinct mesh pose."""
    from bake_helpers import finalize_pose
    finalize_pose(rig)
    return rig

def validate_rig(rig):
    """Return factual inventory; visual approval is deliberately not inferred."""
    return {'kind':rig['kind'],'object_count':len(rig['objects']),
            'deforming_mesh_count':len(rig['deform_meshes']),
            'external_images':[i.name for i in bpy.data.images if i.source=='FILE'],
            'coordinate_system':'front=-Y;up=+Z;metres;targets=root-local',
            'visual_approved':False}
