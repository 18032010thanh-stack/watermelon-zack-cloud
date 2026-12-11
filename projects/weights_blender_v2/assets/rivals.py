"""Authored 3D rivals, mentor and dog, based on the supplied reference video.

No image assets are used. These rigs share the root-local pose and editable
mesh-bake contracts from characters.py. The initial visual checks remain
separate from technical construction success.
"""
from __future__ import annotations
import math
import random
from pathlib import Path
import sys
import bpy
from mathutils import Vector,Quaternion

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig_helpers import material,empty,mesh_object,sphere,box,stroke,patch,ellipse,profile,tube,update_tube,two_bone,orient_z,set_visible,shell
from characters import mats,_children,_shoe,_pose_root,bake_pose,finalize_bake

INK='#211d29'

def _rig(kind,root,body,height):
    return {'kind':kind,'root':root,'body':body,'height':height,'arms':{},'legs':{},
            'hands':{},'feet':{},'joint_positions':{},'deform_meshes':[],'pose_cache':{}}

def _finish(rig):
    rig['objects']=_children(rig['root'])
    return rig

def _register_tube(rig,key,label,entry):
    rig[key][label]=entry
    rig['deform_meshes'].extend([o for o in (entry['object'],entry['ink']) if o])

def _hand(parent,name,skin,scale=1):
    """Articulated palm, four fingers and thumb; wrist is the root origin."""
    root=empty(name,parent);root.scale=(scale,)*3
    sphere(name+' palm',(0,0,-.060),(.063,.035,.071),skin,root,.0035,24,16)
    fingers=[]
    for i,length in enumerate((.073,.092,.098,.079)):
        previous=empty(name+' finger base'+str(i),root,((i-1.5)*.030,-.003,-.108))
        controls=[]
        for j,part in enumerate((.41,.34,.25)):
            bone=empty(name+f' finger{i} joint{j}',previous)
            if j:bone.location.z=-length*(.41 if j==1 else .34)
            box(name+f' finger{i} phalanx{j}',(0,0,-length*part*.50),(.027,.025,length*part+.016),skin,bone,.010,.0008)
            controls.append(bone);previous=bone
        fingers.append(controls)
    thumb=empty(name+' thumb base',root,(-.061,-.012,-.043));thumb.rotation_euler.y=.85
    sphere(name+' thumb proximal',(0,0,-.028),(.020,.018,.034),skin,thumb,.0015,18,12)
    thumbtip=empty(name+' thumb tip',thumb,(0,0,-.051))
    sphere(name+' thumb distal',(0,0,-.021),(.018,.016,.028),skin,thumbtip,.0015,18,12)
    hand={'root':root,'fingers':fingers,'thumb':thumb,'thumbtip':thumbtip}
    hand_pose(hand,'relaxed');return hand

def hand_pose(hand,mode='relaxed'):
    curl={'open':.04,'relaxed':.23,'grip':.68,'fist':.95}.get(mode,.23)
    for i,finger in enumerate(hand['fingers']):
        special=mode in ('point','V','flick_ready','flick_release')
        finger_curl=(.04 if i==0 or (mode=='V' and i==1) else .95) if special else curl
        if mode=='flick_ready' and i==0:finger_curl=1.1
        for j,bone in enumerate(finger):
            bone.rotation_euler.x=-finger_curl*(.72 if j==0 else 1.08)
            bone.rotation_euler.y=(-.12 if i==0 else .12 if i==1 else 0) if mode=='V' and j==0 else 0
    hand['thumb'].rotation_euler.x=-curl*.62;hand['thumbtip'].rotation_euler.x=-curl*.9
    if mode in ('point','V','flick_ready','flick_release'):
        hand['thumb'].rotation_euler.x=-.60;hand['thumbtip'].rotation_euler.x=-.75

def _human_face(parent,name,skin,rx=.165,ry=.14,rz=.215,iris='#54463d',old=False):
    ink=material('Human fine ink',INK);eye_white=material('Human eye whites','#eee4d8')
    sphere(name+' sculpted head',(0,0,0),(rx,ry,rz),skin,parent,.0045,40,28)
    for side in (-1,1):
        sphere(name+' ear',(side*rx*.97,.006,-.017),(rx*.21,ry*.28,rz*.30),skin,parent,.0025,22,16)
        stroke(name+' ear inner fold',[(side*rx*1.03,-.029,.016),(side*rx*1.10,-.030,-.010),(side*rx*1.06,-.030,-.043)],material('Ear inner line','#946852'),parent,.0025)
        x=side*rx*.40;y=-ry*.934
        eye=patch(name+' almond eye',[(x-rx*.23,y,.040),(x-rx*.07,y-.004,.050),(x+rx*.22,y,.038),
                 (x+rx*.14,y,.025),(x-rx*.12,y,.025)],eye_white,parent)
        ellipse(name+' iris',x,y-.006,.035,rx*.062,rz*.053,material('Iris '+iris,iris),parent)
        ellipse(name+' pupil',x,y-.008,.035,rx*.027,rz*.040,ink,parent)
        stroke(name+' upper eyelid',[(x-rx*.23,y-.010,.040),(x-rx*.06,y-.012,.050),(x+rx*.22,y-.01,.038)],ink,parent,.0035)
        stroke(name+' lower eyelid',[(x-rx*.13,y-.008,.023),(x+rx*.10,y-.009,.020),(x+rx*.19,y-.008,.027)],material('Lower lid shadow','#9b7160'),parent,.0018)
    noseverts=[(-.026,-ry*.91,.038),(.026,-ry*.91,.038),(-.035,-ry*1.12,-.055),
               (.035,-ry*1.12,-.055),(0,-ry*1.43,-.036),(0,-ry*1.12,-.070)]
    mesh_object(name+' nose bridge',noseverts,[(0,1,4),(0,4,2),(1,3,4),(2,4,5),(4,3,5),(2,5,3)],skin,parent)
    for side in (-1,1):
        ellipse(name+' nostril',side*.021,-ry*1.14-.003,-.054,.008,.004,material('Nostril shadow','#815342'),parent)
    mouth=empty(name+' mouth control',parent,(0,-ry*.93,-.112))
    ellipse(name+' mouth opening',0,-.006,0,.047,.019,material('Human mouth dark','#4e2c31'),mouth)
    ellipse(name+' lower lip',0,-.008,-.010,.038,.007,material('Human lip','#ac715f'),mouth)
    teeth=patch(name+' teeth',[(-.036,-.009,.008),(.036,-.009,.008),(.030,-.009,0),(-.030,-.009,0)],eye_white,mouth)
    return {'mouth':mouth,'teeth':teeth,'head':parent}

def _cloth_band(parent,name,radius,height,mat):
    root=empty(name,parent)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=radius,depth=height,location=(0,0,0))
    obj=bpy.context.object;obj.name=name+' cloth volume';obj.parent=root;obj.data.materials.append(mat)
    bevel=obj.modifiers.new('Cloth soft edge','BEVEL');bevel.width=.008;bevel.segments=3
    bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=bevel.name);shell(obj,.003)
    for turn in range(3):
        stroke(name+' overlap seam',[(radius*1.01*math.cos(i*math.tau/28),radius*1.01*math.sin(i*math.tau/28),-height*.38+height*.28*turn+height*.10*i/28) for i in range(29)],material('Cloth wrap edge','#b3a8ac'),root,.0018)
    return root

def build_giant(name='Giant'):
    root=empty(name);body=empty(name+' torso control',root)
    skin=material('Giant warm skin','#dfab86','#a97666');ink=material('Human fine ink',INK)
    blue=material('Giant cobalt singlet','#254b91','#1b2f62');blue_light=material('Singlet edge light','#6f88b2')
    cream=material('Giant cream trim','#e8d9ba');redhair=material('Giant deep red hair','#85382b','#57282a')
    gold=material('Giant gold wristband','#c99b35','#997221');glove=material('Giant white gloves','#f4eddf','#c6bac2')
    rig=_rig('giant',root,body,2.82);rig['shorts']={};rig['shoulders']={};rig['wraps']={};rig['gold_bands']={};rig['muscle_detail']={}
    _loft_torso('Giant tapered torso',body,skin,[(1.24,.295,.205),(1.55,.320,.220),(1.95,.390,.240),(2.14,.310,.190),(2.23,.150,.125)])
    # Continuous chest volume: separate inflated pectoral spheres pierced the
    # curved singlet and produced exposed lobes absent from the source.
    sphere('Giant thick neck',(0,.018,2.220),(.145,.123,.190),skin,body,.003,32,22)
    _giant_singlet(body,blue,ink)
    def chest_front(x,z):
        sections=((1.95,.390,.240),(2.14,.310,.190),(2.23,.150,.125))
        for (z0,rx0,ry0),(z1,rx1,ry1) in zip(sections,sections[1:]):
            if z0<=z<=z1:
                u=(z-z0)/(z1-z0);rx=rx0+(rx1-rx0)*u;ry=ry0+(ry1-ry0)*u
                return (x,-ry*math.sqrt(max(.02,1-(x/rx)**2))-.004,z)
        return (x,-.19,z)
    for side in (-1,1):
        stroke('Giant clavicle definition',[chest_front(side*x,z) for x,z in ((.025,2.095),(.116,2.115),(.213,2.115))],material('Giant muscle line','#a36b55'),body,.0025)
        stroke('Giant neck tendon',[(side*.061,-.096,2.289),(side*.076,-.096,2.216),chest_front(side*.105,2.163)],material('Giant muscle line','#a36b55'),body,.0021)
    stroke('Giant sternum contour',[chest_front(x,z) for x,z in ((0,2.086),(.009,2.030),(.003,1.952))],material('Giant muscle line','#a36b55'),body,.0022)
    sphere('Giant pelvis',(0,.015,1.27),(.302,.225,.175),blue,body,.005,30,22)
    belt=box('Heavy brown lifting belt',(0,-.006,1.326),(.635,.590,.125),material('Lifting belt leather','#513629','#2e2526'),body,.035,.005)
    stroke('Steel belt buckle',[(.045,-.307,1.350),(.122,-.308,1.355),(.145,-.308,1.330),(.116,-.309,1.300),(.041,-.308,1.304),(.026,-.308,1.325)],material('Buckle steel','#b7b6ba'),body,.008,True)
    head=empty(name+' head control',body,(0,-.005,2.465));rig['head_control']=head
    face=_human_face(head,'Giant',skin,.173,.145,.217,'#655c55');rig['features']=face
    # Source nose is a shallow drawn wedge, not a protruding box. Preserve
    # editable facets while reducing projection before expression copies.
    for nose in head.children:
        if nose.name.startswith('Giant nose bridge'):
            for v in nose.data.vertices:
                if v.co.y<-.155:v.co.y=-.155+(v.co.y+.155)*.50
            nose.data.update()
    sphere('Giant red back hair',(0,.075,.065),(.177,.084,.180),redhair,head,.002,32,22)
    for side in (-1,1):
        temple=patch('Giant red temple hair',[(side*.140,-.090,.180),(side*.180,-.020,.160),(side*.175,-.025,-.015),(side*.153,-.060,.013),(side*.147,-.085,.110)],redhair,head)
        mod=temple.modifiers.new('Temple hair depth','SOLIDIFY');mod.thickness=.006
    hair=profile('Red squared flattop hair',[(-.165,.096),(-.183,.215),(-.173,.405),(-.135,.423),(-.10,.414),(-.06,.426),(-.02,.416),(.02,.427),(.06,.416),(.10,.425),(.145,.414),(.177,.395),(.173,.123),(.137,.101),(.093,.145),(.026,.140),(-.043,.164),(-.102,.147)],.273,redhair,head,.010,.004)
    for v in hair.data.vertices:
        if v.co.z>.16:v.co.z=.16+(v.co.z-.16)*.62
    hair.data.update()
    for child in hair.children:
        for v in child.data.vertices:
            if v.co.z>.16:v.co.z=.16+(v.co.z-.16)*.62
        child.data.update()
    stroke('Warm flattop edge',[(x,y,.16+(z-.16)*.62) for x,y,z in [(-.169,-.147,.401),(-.10,-.147,.410),(0,-.147,.413),(.10,-.147,.409),(.168,-.140,.390)]],material('Red flattop subtle edge','#a85440'),head,.0025)
    for i in range(13):
        x=-.15+i*.025
        stroke('Red hair vertical grain',[(x,-.144,.270),(x+.003,-.145,.307)],material('Red hair narrow light','#aa5340'),head,.0013)
    beard_mat=material('Giant angular red beard','#743127','#50262b')
    beardpts=[(-.163,-.129,.006),(-.139,-.151,-.034),(-.105,-.155,-.076),(-.049,-.155,-.064),(0,-.159,-.080),(.049,-.155,-.064),(.105,-.155,-.076),(.139,-.151,-.034),(.163,-.129,.006),(.153,-.131,-.147),(.107,-.147,-.209),(0,-.154,-.232),(-.107,-.147,-.209),(-.153,-.131,-.147)]
    _rounded_beard(head,beard_mat)
    # Mouth moves in front of the beard rather than disappearing behind it.
    face['mouth'].location.y=-.163
    face['clenched']=_clenched_human_mouth(head,(0,-.172,-.112))
    face['closed_lips']=stroke('Giant calm closed mouth',[(-.058,-.172,-.106),(-.025,-.178,-.111),(.027,-.178,-.110),(.058,-.172,-.104)],material('Giant expression ink','#37232c'),head,.0027)
    set_visible(face['closed_lips'],False)
    for side in (-1,1):
        stroke('Giant thick red brow',[(side*.028,-.146,.094),(side*.075,-.148,.106),(side*.125,-.13,.079)],redhair,head,.010)
        stroke('Giant cheek crease',[(side*.100,-.146,-.055),(side*.115,-.143,-.081),(side*.10,-.146,-.104)],material('Giant cheek line','#9e6655'),head,.0025)
    for z,w in ((.126,.057),(.147,.048)):
        stroke('Giant forehead expression',[(-w,-.141,z),(0,-.149,z+.005),(w,-.141,z)],material('Giant brow crease','#a36b55'),head,.002)
    shoe_m=mats();shoe_m['shoe']=glove;shoe_m['sole']=material('Giant shoe black sole','#242332');shoe_m['metal_edge']=cream
    for side,label in ((1,'left'),(-1,'right')):
        _register_tube(rig,'arms',label,tube(name+' '+label+' muscular arm',root,skin,(.172,.126,.101),.006))
        _register_tube(rig,'legs',label,tube(name+' '+label+' muscular leg',root,skin,(.178,.146,.098),.005))
        shorts=tube(name+' '+label+' short leg',root,blue,(.201,.194,.184),.005);rig['shorts'][label]=shorts;rig['deform_meshes'] += [shorts['object'],shorts['ink']]
        shorts['trim']=_cloth_band(root,name+' '+label+' cream shorts hem',.187,.020,cream)
        rig['shoulders'][label]=sphere(name+' '+label+' deltoid',(side*.43,0,2.09),(.205,.186,.176),skin,root,.006,30,22)
        rig['hands'][label]=_hand(root,name+' '+label+' glove',glove,1.28)
        if side<0:rig['hands'][label]['root'].scale.x*=-1
        rig['feet'][label]=_shoe(root,name+' '+label+' white trainer',shoe_m,.255,.39)
        rig['wraps'][label]=_cloth_band(root,name+' '+label+' white wrist wraps',.115,.18,glove)
        rig['gold_bands'][label]=_cloth_band(root,name+' '+label+' gold wristband',.115,.06,gold)
        rig.setdefault('socks',{})[label]=_cloth_band(root,name+' '+label+' cream sock',.103,.19,glove)
        detail=empty(name+' '+label+' arm definition',root)
        stroke('Giant bicep groove',[(-.055,-.172,.15),(-.025,-.182,.06),(-.037,-.177,-.055)],material('Giant muscle line','#a36b55'),detail,.0026)
        rig['muscle_detail'][label]=detail
    _add_giant_expressions(rig)
    _add_giant_night(rig,skin,gold)
    _add_giant_front_profile(rig)
    _finish(rig);pose_giant(rig,{});return rig

def pose_giant(rig,pose):
    _pose_root(rig,pose);bob=pose.get('hip_bob',0);rig['body'].location.z=bob
    rig['head_control'].rotation_euler=(pose.get('head_pitch',0),pose.get('head_tilt',0),pose.get('head_yaw',0))
    rig['head_control'].location=Vector((0,-.005,2.465))+Vector(pose.get('head_offset',(0,0,0)))
    rig['head_control'].scale=pose.get('head_scale',(1,1,1))
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*.205,0,0)));ankle=foot+Vector((0,.025,.155))
        hip=Vector((side*.198,.020,1.247+bob));knee=two_bone(hip,ankle,.60,.58,(side*.225,-.60,.69))
        update_tube(rig['legs'][label],hip,knee,ankle)
        _follow_tube_segment(rig['shorts'][label],rig['legs'][label],.34)
        rig['feet'][label].location=foot;rig['feet'][label].rotation_euler.x=pose.get(label+'_foot_roll',0)
        rig['socks'][label].location=foot+Vector((0,.020,.201))
        shoulder=Vector((side*.442,0,2.078+bob));wrist=Vector(pose.get(label+'_hand',(side*.58,-.06,1.25+bob)))
        elbow=two_bone(shoulder,wrist,.455,.445,pose.get(label+'_elbow_pole',(side*.67,-.18,1.67+bob)))
        update_tube(rig['arms'][label],shoulder,elbow,wrist);rig['shoulders'][label].location=shoulder
        hand=rig['hands'][label];hand['root'].location=wrist;orient_z(hand['root'],elbow-wrist);hand_pose(hand,pose.get(label+'_hand_mode',pose.get('hand_mode','relaxed')))
        if pose.get(label+'_wrist_roll'):hand['root'].rotation_quaternion=hand['root'].rotation_quaternion @ Quaternion((0,0,1),pose[label+'_wrist_roll'])
        for collection in ('wraps','gold_bands'):
            ob=rig[collection][label];ob.location=wrist+(elbow-wrist).normalized()*(.065 if collection=='wraps' else .021);orient_z(ob,elbow-wrist)
        set_visible(rig['wraps'][label],pose.get('wrapped_wrists',False))
        detail=rig['muscle_detail'][label];detail.location=(shoulder+elbow)*.5;orient_z(detail,shoulder-elbow)
        rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),'shoulder':tuple(shoulder),'elbow':tuple(elbow),'wrist':tuple(wrist),'sole':tuple(foot)}
    rig['features']['hair_control'].scale.z=pose.get('hair_height',1.0)
    _pose_human_expression(rig,pose,.5)
    _pose_giant_night(rig,pose)
    _pose_giant_front_profile(rig,pose)
    return rig

def _stitched_patch(parent,name,width,height,color):
    root=empty(name,parent);mat=material(name+' cloth',color);stitch=material('Robe pale stitching','#a8a6b0')
    patch(name+' cloth',[(-width*.5,-.002,-height*.5),(width*.47,-.002,-height*.48),(width*.5,-.002,height*.5),(-width*.45,-.002,height*.47)],mat,root)
    for j in range(5):
        t=(j+.5)/5
        for side in (-1,1):
            x=side*width*.48;z=-height*.5+height*t
            stroke(name+' side stitch',[(x-.004,-.004,z-.003),(x+.004,-.004,z+.003)],stitch,root,.0013)
            x=-width*.5+width*t;z=side*height*.48
            stroke(name+' edge stitch',[(x-.003,-.004,z-.004),(x+.003,-.004,z+.004)],stitch,root,.0013)
    return root

def _sandal(parent,name,skin):
    root=empty(name,parent);leather=material('Mentor sandal leather','#ae8055','#6d4a36')
    box(name+' sole',(0,-.025,.014),(.11,.20,.028),leather,root,.015,.002)
    sphere(name+' bare foot',(0,-.026,.043),(.052,.085,.031),skin,root,.002,24,16)
    stroke(name+' sandal left strap',[(-.052,.014,.041),(-.018,-.024,.073),(0,-.060,.068)],leather,root,.006)
    stroke(name+' sandal right strap',[(.052,.014,.041),(.019,-.025,.073),(0,-.060,.068)],leather,root,.006)
    return root

def build_mentor(name='Mentor'):
    root=empty(name);body=empty(name+' body control',root)
    skin=material('Mentor aged warm skin','#d3a177','#a76e55');robe=material('Patched blue grey robe','#5d687c','#3c435c')
    trim=material('Robe grey lapels','#69768b','#485268');sash=material('Burgundy robe sash','#8b3e5a','#5c2746')
    white=material('Mentor white eyebrows and tuft','#e4ddce','#aaa6ba');ink=material('Human fine ink',INK)
    rig=_rig('mentor',root,body,1.445);rig['sleeve_patches']={}
    sphere('Mentor robed torso',(0,.035,.779),(.218,.165,.257),robe,body,.005,32,24)
    profile('Mentor rounded robe skirt',[(-.188,.645),(.188,.645),(.282,.356),(.257,.280),(.18,.258),(-.18,.258),(-.257,.280),(-.282,.356)],.345,robe,body,.035,.004)
    for side in (-1,1):
        stroke('Robe falling crease',[(side*.038,-.185,.559),(side*.061,-.186,.425),(side*.071,-.182,.287)],material('Robe seam shade','#40465f'),body,.0025)
    sphere('Mentor bare neck',(0,-.015,1.014),(.075,.078,.104),skin,body,.003,26,18)
    patch('Mentor V neck opening',[(-.10,-.168,1.017),(.10,-.168,1.017),(0,-.177,.857)],skin,body)
    profile('Robe cross lapel left',[(-.177,1.005),(-.102,1.048),(.106,.783),(.063,.748),(-.145,.950)],.365,trim,body,.008,.002)
    profile('Robe cross lapel right',[(.177,1.005),(.102,1.048),(-.106,.783),(-.063,.748),(.145,.950)],.370,trim,body,.008,.002)
    box('Burgundy waist sash',(0,-.005,.620),(.435,.355,.085),sash,body,.012,.003)
    profile('Sash hanging left tail',[(.062,.618),(.102,.617),(.105,.366),(.059,.376)],.025,sash,body,.004,.002).location.y=-.191
    profile('Sash hanging right tail',[(.104,.617),(.135,.607),(.160,.431),(.120,.417)],.024,sash,body,.004,.002).location.y=-.195
    lowerpatch=_stitched_patch(body,'Lower robe grey repair',.102,.145,'#4c566f');lowerpatch.location=(-.155,-.181,.410);lowerpatch.rotation_euler.y=-.20
    head=empty(name+' head control',body,(0,-.030,1.174));rig['head_control']=head
    face=_human_face(head,'Mentor',skin,.167,.139,.169,'#675443',True);rig['features']=face
    face['mouth'].location.z=-.093;face['mouth'].scale=(.82,1,.36)
    for side in (-1,1):
        points=[(side*.026,-.145,.063),(side*.066,-.143,.092),(side*.116,-.128,.078),
                (side*.145,-.107,.025),(side*.144,-.093,-.042)]
        stroke('Mentor eyebrow dark edge',points,ink,head,.022)
        stroke('Mentor long white eyebrow',[(x,y-.006,z+.002) for x,y,z in points],white,head,.0175)
        for offset in (0,.017):
            stroke('Aged cheek crease',[(side*(.099+offset),-.121,-.038),(side*(.104+offset),-.124,-.071),(side*(.085+offset),-.126,-.103)],material('Mentor face wrinkles','#99664f'),head,.0018)
        stroke('Smile crease',[(side*.046,-.148,-.067),(side*.057,-.145,-.091),(side*.045,-.14,-.108)],material('Mentor face wrinkles','#99664f'),head,.0018)
    for z,w in ((.121,.041),(.139,.036),(.153,.027)):
        stroke('Bald scalp wrinkle',[(-w,-.098,z),(0,-.107,z+.005),(w,-.098,z)],material('Mentor face wrinkles','#99664f'),head,.0018)
    tuft=profile('Mentor white tied tuft',[(-.024,.171),(-.031,.214),(-.029,.239),(-.006,.263),(.019,.257),(.033,.230),(.019,.189),(.020,.171)],.055,white,head,.009,.003)
    _cloth_band(head,'Tuft grey tie',.026,.020,material('Tuft ribbon','#5d6074')).location=(0,0,.176)
    back_hair=empty('Mentor optional broad silver back hair',head);rig['back_hair_cap']=back_hair
    hairmat=material('Mentor back silver hair','#e2d6ba','#9d91af');strand=material('Mentor back hair strands','#c4b7a2')
    vertices=[];faces=[];rows=18;cols=32
    for j in range(rows+1):
        latitude=-1.22+2.43*j/rows
        for i in range(cols+1):
            longitude=.12+(math.pi-.24)*i/cols
            vertices.append((.170*math.cos(latitude)*math.cos(longitude),.147*math.cos(latitude)*math.sin(longitude),.173*math.sin(latitude)))
    for j in range(rows):
        for i in range(cols):k=j*(cols+1)+i;faces.append((k,k+1,k+cols+2,k+cols+1))
    cap=mesh_object('Mentor source-shaped back hair cap',vertices,faces,hairmat,back_hair)
    for poly in cap.data.polygons:poly.use_smooth=True
    for i in range(13):
        longitude=.25+(math.pi-.5)*i/12;points=[]
        for j in range(8):
            latitude=1.04-1.96*j/7
            points.append((.171*math.cos(latitude)*math.cos(longitude),.1485*math.cos(latitude)*math.sin(longitude),.174*math.sin(latitude)))
        stroke('Mentor fine swept back strand',points,strand,back_hair,.0009)
    set_visible(back_hair,False)
    for side,label in ((1,'left'),(-1,'right')):
        _register_tube(rig,'arms',label,tube(name+' '+label+' wide robe sleeve',root,robe,(.117,.126,.113),.0045))
        _register_tube(rig,'legs',label,tube(name+' '+label+' bare lower leg',root,skin,(.044,.039,.028),.0025))
        rig['hands'][label]=_hand(root,name+' '+label+' old hand',skin,.72)
        rig['feet'][label]=_sandal(root,name+' '+label+' sandal',skin)
        repair=_stitched_patch(root,name+' '+label+' sleeve repair',.096,.105,'#8b4167' if side==1 else '#8c93a2')
        rig['sleeve_patches'][label]=repair
    _finish(rig);pose_mentor(rig,{});return rig

def pose_mentor(rig,pose):
    _pose_root(rig,pose);bob=pose.get('hip_bob',0);rig['body'].location.z=bob
    rig['head_control'].rotation_euler=(pose.get('head_pitch',.04),pose.get('head_tilt',0),pose.get('head_yaw',0))
    set_visible(rig['back_hair_cap'],pose.get('back_hair_cap',False))
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*.105,0,0)));ankle=foot+Vector((0,.013,.070))
        hip=Vector((side*.112,.025,.527+bob));knee=two_bone(hip,ankle,*pose.get('leg_lengths',(.25,.24)),pose.get(label+'_knee_pole',(side*.12,-.20,.29)))
        update_tube(rig['legs'][label],hip,knee,ankle);rig['feet'][label].location=foot
        shoulder=Vector((side*.184,.005,.965+bob));wrist=Vector(pose.get(label+'_hand',(side*.13,-.187,.550+bob)))
        elbow=two_bone(shoulder,wrist,.268,.253,pose.get(label+'_elbow_pole',(side*.322,-.075,.751+bob)))
        sleeve_end=wrist+(elbow-wrist).normalized()*.025;update_tube(rig['arms'][label],shoulder,elbow,sleeve_end)
        hand=rig['hands'][label];hand['root'].location=wrist;orient_z(hand['root'],elbow-wrist);hand_pose(hand,pose.get(label+'_hand_mode',pose.get('hand_mode','open')))
        repair=rig['sleeve_patches'][label]
        repair.location=(shoulder+elbow)*.5+Vector((0,-.125,0)) if side==-1 else (elbow+wrist)*.5+Vector((0,-.118,0))
        repair.rotation_euler.y=side*.15
        rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),'shoulder':tuple(shoulder),'elbow':tuple(elbow),'wrist':tuple(wrist),'sole':tuple(foot)}
    _pose_human_expression(rig,pose,.35)
    return rig

def _coat_spot(parent,name,center,radii,u,v,du,dv,color,seed=1):
    rng=random.Random(seed);count=24;rings=5
    irregular=[rng.uniform(.8,1.12) for j in range(count)]
    def point(uu,vv):return (center[0]+radii[0]*math.cos(vv)*math.cos(uu),center[1]+radii[1]*math.cos(vv)*math.sin(uu),center[2]+radii[2]*math.sin(vv))
    verts=[point(u,v)];faces=[]
    for ring in range(1,rings+1):
        scale=ring/rings
        for j in range(count):
            a=math.tau*j/count;uu=u+du*math.cos(a)*irregular[j]*scale;vv=v+dv*math.sin(a)*irregular[j]*scale
            verts.append(point(uu,vv))
    for j in range(count):faces.append((0,1+j,1+(j+1)%count))
    for ring in range(rings-1):
        a=1+ring*count;b=a+count
        for j in range(count):faces.append((a+j,a+(j+1)%count,b+(j+1)%count,b+j))
    return mesh_object(name,verts,faces,material(name+' color',color),parent)

def build_dog(name='MentorDog'):
    root=empty(name);body=empty(name+' body control',root)
    brown=material('Dog tawny brown','#82705a','#5b4b41');dark=material('Dog dark coat','#554237','#382d2d')
    cream=material('Dog cream coat','#d7c7a8','#ac9c88');ink=material('Animal ink','#272026')
    rig=_rig('dog',root,body,.64);rig['legs']={};rig['feet']={}
    sphere('Mutt heavy torso',(0,0,.225),(.225,.52,.185),brown,body,.004,36,24)
    for i,(u,v,du,dv,col) in enumerate([(0,.25,.42,.37,'#58473d'),(math.pi,.15,.45,.38,'#d7c7a8'),
          (.6,.7,.36,.27,'#4f3d34'),(2.5,.65,.35,.27,'#5b473b'),(3.5,-.35,.5,.32,'#d7c7a8'),(5.1,-.28,.6,.26,'#d7c7a8')]):
        _coat_spot(body,'Mottled fur '+str(i),(0,0,.225),(.231,.526,.191),u,v,du,dv,col,i+19)
    head=empty(name+' head control',body,(0,-.46,.285));rig['head_control']=head
    sphere('Dog broad skull',(0,0,0),(.145,.148,.143),brown,head,.004,30,22)
    sphere('Dog cream muzzle',(0,-.120,-.052),(.094,.108,.065),cream,head,.003,28,18)
    sphere('Dog black nose',(0,-.219,-.029),(.045,.026,.030),ink,head,.001,24,16)
    for side in (-1,1):
        ear=profile('Mutt drooping ear',[(-.049,.047),(-.066,-.008),(-.045,-.110),(-.005,-.151),(.034,-.105),(.045,-.018),(.020,.057)],.050,dark,head,.013,.003)
        ear.location=(side*.122,-.008,.033);ear.rotation_euler.y=-side*.20;ear.rotation_euler.z=side*math.pi/2
        stroke('Mutt closed eyelid',[(side*.122,-.075,.034),(side*.130,-.055,.029),(side*.130,-.030,.034)],ink,head,.0028)
    mouth=empty('Dog jaw control',head,(0,-.130,-.086));rig['jaw']=mouth
    stroke('Dog relaxed mouth',[(-.069,-.031,0),(0,-.073,-.008),(.069,-.031,0)],ink,mouth,.003)
    tail=empty(name+' tail control',body,(0,.45,.24));rig['tail']=tail
    stroke('Mutt shaggy tail',[(0,0,0),(.019,.151,-.007),(.044,.293,-.062),(.027,.381,-.080)],dark,tail,.046)
    for side in (-1,1):
        for front in (True,False):
            label=('left' if side==1 else 'right')+('_front' if front else '_rear')
            _register_tube(rig,'legs',label,tube(name+' '+label+' leg',root,brown,(.055,.043,.031),.0025))
            foot=empty(name+' '+label+' paw',root)
            sphere('Cream mutt paw',(0,-.030,.035),(.057,.086,.034),cream,foot,.002,24,16)
            for x in (-.021,.021):stroke('Paw toe crease',[(x,-.09,.046),(x,-.067,.053)],dark,foot,.0015)
            rig['feet'][label]=foot
    _finish(rig);pose_dog(rig,{});return rig

def pose_dog(rig,pose):
    _pose_root(rig,pose);lying=pose.get('lying',True);bob=pose.get('hip_bob',0)
    rig['body'].location.z=bob+(-.010 if lying else .12)
    rig['head_control'].rotation_euler=(pose.get('head_pitch',.04),0,pose.get('head_yaw',0))
    rig['tail'].rotation_euler.z=pose.get('tail_wag',0)
    for side in (-1,1):
        for front in (True,False):
            label=('left' if side==1 else 'right')+('_front' if front else '_rear')
            y=-.285 if front else .285
            hip=Vector((side*.15,y,.25+bob+(-.010 if lying else .12)))
            default=(side*.18,y+(-.19 if lying and front else .05 if lying else 0),0)
            foot=Vector(pose.get(label+'_foot',default));ankle=foot+Vector((0,0,.043))
            knee=two_bone(hip,ankle,.235,.205,(side*.20,y+(.12 if front else -.13),.15))
            update_tube(rig['legs'][label],hip,knee,ankle);rig['feet'][label].location=foot
            rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),'sole':tuple(foot)}
    return rig


def _visibility(entry,visible):
    if isinstance(entry,dict):
        for key in ('object','ink','trim'):
            if entry.get(key):set_visible(entry[key],visible)
    else:set_visible(entry,visible)


def _add_giant_night(rig,skin,gold):
    """Source F7980/F8140: open dark zip jacket, long trousers, bare hands."""
    root=rig['root'];body=rig['body'];name=root.name
    jacket=material('Giant night charcoal jacket','#39343e','#292333')
    piping=material('Night jacket warm piping','#b39474')
    n={'body':empty(name+' night costume torso',body),'arms':{},'legs':{},'hands':{},'feet':{},'cuffs':{},'shoulders':{}}
    rig['night']=n
    # Real depth and open front leave the blue undershirt and lifting belt exposed.
    back=profile('Night jacket rear volume',[(-.38,2.13),(.38,2.13),(.44,1.95),(.35,1.55),(.35,1.19),(-.35,1.19),(-.35,1.55),(-.44,1.95)],.30,jacket,n['body'],.035,.005)
    back.location.y=.11
    for side in (-1,1):
        pp=[(side*.13,2.19),(side*.40,2.13),(side*.44,1.98),(side*.43,1.56),(side*.37,1.18),(side*.17,1.18),(side*.15,1.39),(side*.15,1.76),(side*.13,2.02)]
        panel=profile('Open night jacket front '+str(side),pp,.066,jacket,n['body'],.018,.004);panel.location.y=-.300
        stroke('Giant jacket zipper piping',[(side*.13,-.340,2.16),(side*.145,-.340,1.85),(side*.15,-.340,1.52),(side*.17,-.340,1.195)],piping,n['body'],.006)
        collar=profile('Night jacket standing collar '+str(side),[(side*.13,2.17),(side*.165,2.30),(side*.31,2.20),(side*.40,2.13),(side*.21,2.125)],.092,jacket,n['body'],.010,.003);collar.location.y=-.13
        stroke('Night jacket pocket edge',[(side*.28,-.340,1.45),(side*.32,-.340,1.51)],piping,n['body'],.0028)
    sphere('Giant dark night trouser pelvis',(0,-.005,1.215),(.310,.287,.135),jacket,n['body'],.004,28,20)
    shoe_m=mats();shoe_m['shoe']=material('Giant night cream shoes','#c3b59d','#8c8392');shoe_m['sole']=material('Night shoe sole','#29242b');shoe_m['metal_edge']=material('Night shoe toe cap','#706b83')
    for side,label in ((1,'left'),(-1,'right')):
        n['shoulders'][label]=sphere(name+' '+label+' round night shoulder',(0,0,0),(.212,.192,.187),jacket,root,.004,28,20)
        n['arms'][label]=tube(name+' '+label+' night jacket sleeve',root,jacket,(.191,.158,.117),.006)
        n['legs'][label]=tube(name+' '+label+' dark trouser leg',root,jacket,(.193,.166,.134),.006)
        for entry in (n['arms'][label],n['legs'][label]):rig['deform_meshes'] += [entry['object'],entry['ink']]
        n['hands'][label]=_hand(root,name+' '+label+' bare night hand',skin,1.28)
        if side<0:n['hands'][label]['root'].scale.x*=-1
        n['feet'][label]=_shoe(root,name+' '+label+' night trainer',shoe_m,.268,.405)
        n['cuffs'][label]=_cloth_band(root,name+' '+label+' night jacket cuff',.119,.042,piping)


def _pose_giant_night(rig,pose):
    if 'night' not in rig:return
    n=rig['night'];night=bool(pose.get('night_costume',False));set_visible(n['body'],night)
    for side,label in ((1,'left'),(-1,'right')):
        jp=rig['joint_positions'][label]
        hip,knee,ankle,shoulder,elbow,wrist=(Vector(jp[k]) for k in ('hip','knee','ankle','shoulder','elbow','wrist'))
        update_tube(n['arms'][label],shoulder,elbow,wrist+(elbow-wrist).normalized()*.055)
        update_tube(n['legs'][label],hip,knee,ankle-Vector((0,0,.055)))
        n['feet'][label].location=rig['feet'][label].location;n['feet'][label].rotation_euler=rig['feet'][label].rotation_euler
        h=n['hands'][label];h['root'].location=wrist;orient_z(h['root'],elbow-wrist);hand_pose(h,pose.get(label+'_hand_mode',pose.get('hand_mode','relaxed')))
        if pose.get(label+'_wrist_roll'):h['root'].rotation_quaternion=h['root'].rotation_quaternion @ Quaternion((0,0,1),pose[label+'_wrist_roll'])
        n['cuffs'][label].location=wrist+(elbow-wrist).normalized()*.065;orient_z(n['cuffs'][label],elbow-wrist)
        n['shoulders'][label].location=shoulder
        for k in ('arms','legs','feet','cuffs','shoulders'):_visibility(n[k][label],night)
        set_visible(h['root'],night)
        for k in ('arms','legs','shorts','feet','shoulders','muscle_detail','socks'):_visibility(rig[k][label],not night)
        set_visible(rig['hands'][label]['root'],not night)
        set_visible(rig['wraps'][label],not night and pose.get('wrapped_wrists',False))
    # Keep an explicit attachment API; source night hands have no gloves.
    rig['active_hands']=n['hands'] if night else rig['hands']


# The remaining athletes have distinct source proportions and garment silhouettes.
_ATHLETES={
 'tall':{'height':2.93,'hip':1.365,'shoulder':2.378,'head':2.683,'head_r':(.132,.122,.220),'sw':.183,'hw':.110,'leg':(.685,.630),'arm':(.590,.560),'skin':'#d0c5b6','skin_shadow':'#9993a2','arm_r':(.050,.041,.028),'leg_r':(.052,.044,.028),'hand_scale':.82},
 'thrower':{'height':2.615,'hip':1.205,'shoulder':2.135,'head':2.404,'head_r':(.130,.137,.216),'sw':.255,'hw':.145,'leg':(.570,.530),'arm':(.490,.470),'skin':'#81533c','skin_shadow':'#563a38','arm_r':(.102,.074,.043),'leg_r':(.126,.095,.064),'hand_scale':.92},
 'sprinter':{'height':2.62,'hip':1.185,'shoulder':2.055,'head':2.328,'head_r':(.144,.135,.188),'sw':.206,'hw':.119,'leg':(.560,.530),'arm':(.460,.440),'skin':'#e7c4a2','skin_shadow':'#b28f8f','arm_r':(.069,.056,.036),'leg_r':(.076,.062,.044),'hand_scale':.83},
}

def _sport_shoe(parent,name,width,length,base,accent):
    m=mats();m['shoe']=base;m['sole']=material('Athlete shoe sole','#26262e');m['metal_edge']=accent
    root=_shoe(parent,name,m,width,length)
    # Authored laces and seam volumes, not a shoe texture.
    for i in range(4):
        y=-.042-i*.017
        stroke(name+' lace '+str(i),[(-width*.23,y,.133),(0,y-.006,.141),(width*.23,y,.133)],material('Shoe laces','#d7d5c8'),root,.0023)
    stroke(name+' side seam',[(-width*.44,.035,.084),(-width*.45,-.070,.076),(-width*.34,-length*.40,.061)],accent,root,.0025)
    return root


def _thrower_night_foot(parent,name):
    """Source F7980: beige bare-foot form and green instep/heel bands."""
    root=empty(name,parent);skin=material('Thrower night bare beige feet','#d5ae79','#9b775f')
    green=material('Thrower night green foot bands','#326f4b','#24533e')
    outline=[(-.198,.024),(-.180,.060),(-.061,.112),(-.039,.211),(.058,.211),(.081,.055),(.069,.024)]
    n=len(outline);verts=[(x,y,z) for x in (-.071,.071) for y,z in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    foot=mesh_object(name+' continuous bare foot',verts,faces,skin,root)
    bevel=foot.modifiers.new('Foot softened contour','BEVEL');bevel.width=.010;bevel.segments=3
    bpy.context.view_layer.objects.active=foot;bpy.ops.object.modifier_apply(modifier=bevel.name);shell(foot,.0025)
    stroke(name+' green instep strap',[(-.075,-.095,.027),(-.075,-.095,.093),(0,-.095,.095),(.075,-.095,.093),(.075,-.095,.027)],green,root,.008)
    for side in (-1,1):
        stroke(name+' green heel strip',[(side*.072,.064,.030),(side*.072,.064,.128),(side*.062,.057,.191)],green,root,.006)
        for j in range(3):
            stroke(name+' ankle fold',[(side*.074,-.033+j*.021,.169),(side*.075,-.018+j*.020,.143)],material('Thrower foot fine crease','#8c6954'),root,.0015)
    return root


def _hair_cap(parent,name,rx,ry,rz,color,end_angle=1.18):
    count=40;rings=9;verts=[];faces=[]
    for j in range(rings):
        angle=.10+(end_angle-.10)*j/(rings-1)
        for i in range(count):
            u=math.tau*i/count
            verts.append((rx*math.sin(angle)*math.cos(u),ry*math.sin(angle)*math.sin(u),rz*math.cos(angle)))
    faces.append(tuple(reversed(range(count))))
    for j in range(rings-1):
        for i in range(count):faces.append((j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i))
    obj=mesh_object(name,verts,faces,color,parent);shell(obj,.002)
    for p in obj.data.polygons:p.use_smooth=True
    return obj


def _thrower_jaw_hair(parent,rx,ry,rz,mat):
    """Curved short sideburns follow the source jaw, without a texture mask."""
    levels=[(.150,.84),(.105,.87),(.045,.90),(-.025,.88),(-.090,.81),(-.145,.65),(-.188,.42),(-.214,.05)]
    for side in (-1,1):
        verts=[];faces=[];sub=6
        for z,inner in levels:
            s=math.sqrt(max(.003,1-(z/rz)**2))
            for k in range(sub):
                a=.06+(math.acos(inner)-.06)*k/(sub-1)
                verts.append((side*(rx+.003)*s*math.cos(a),-(ry+.003)*s*math.sin(a),z))
        for j in range(len(levels)-1):
            for k in range(sub-1):
                a=j*sub+k;faces.append((a,a+1,a+sub+1,a+sub))
        obj=mesh_object('Thrower curved temple and jaw hair '+str(side),verts,faces,mat,parent)
        for poly in obj.data.polygons:poly.use_smooth=True
        mod=obj.modifiers.new('Short sideburn volume','SOLIDIFY');mod.thickness=.004
        stroke('Thrower sideburn inner edge '+str(side),[verts[j*sub+sub-1] for j in range(len(levels))],mat,parent,.002)


def _build_athlete(kind,name):
    cfg=_ATHLETES[kind];root=empty(name);body=empty(name+' body control',root)
    skin=material(name+' skin',cfg['skin'],cfg['skin_shadow']);ink=material('Human fine ink',INK)
    rig=_rig(kind,root,body,cfg['height']);rig['config']=cfg;rig['day']=empty(name+' day garment',body);rig['night_body']=empty(name+' night garment',body)
    rig['shorts']={};rig['shoulders']={};rig['night_arms']={};rig['wrist_cuffs']={};rig['night_cuffs']={};rig['night_shoulders']={};rig['socks']={};rig['arm_yoke']={}
    sw=cfg['sw'];hip=cfg['hip'];sh=cfg['shoulder'];hz=cfg['head'];rx,ry,rz=cfg['head_r']
    torso_r=.17 if kind=='tall' else .245 if kind=='thrower' else .19
    torso_depth=.115 if kind=='tall' else .158 if kind=='thrower' else .126
    sphere(name+' torso anatomy',(0,.015,(hip+sh)*.5),(torso_r,torso_depth,(sh-hip)*.56),skin,body,.004,32,24)
    rig['neck']=sphere(name+' neck',(0,.012,sh+.105),(.052 if kind=='tall' else .082,.060 if kind=='tall' else .078,.175),skin,body,.003,26,18)
    head=empty(name+' head control',body,(0,-.008,hz));rig['head_control']=head
    features=_human_face(head,name,skin,rx,ry,rz,'#46636d' if kind=='sprinter' else '#453c35');rig['features']=features
    features['mouth'].scale=(.85,1,.25)
    brow=material(name+' eyebrow','#493c33' if kind!='thrower' else '#382820')
    for side in (-1,1):
        stroke(name+' brow',[(side*.026,-ry-.006,.076),(side*.069,-ry-.006,.088),(side*.104,-ry+.015,.071)],brow,head,.004)
        stroke(name+' collarbone',[(side*.035,-torso_depth-.003,sh+.020),(side*.095,-torso_depth-.005,sh+.032),(side*.155,-torso_depth+.018,sh+.019)],material(name+' anatomy contour',cfg['skin_shadow']),body,.0025)
    if kind=='tall':
        hair=material('Tall long black hair','#28242c','#14151f')
        back=sphere('Tall hair back',(0,.060,-.015),(.151,.092,.245),hair,head,.003,32,22)
        _hair_cap(head,'Tall center parted hair cap',.145,.135,.245,hair)
        for side in (-1,1):
            lock=profile('Tall straight side lock '+str(side),[(side*.065,.218),(side*.136,.173),(side*.155,.046),(side*.154,-.129),(side*.109,-.205),(side*.108,-.080),(side*.108,.082),(side*.042,.185)],.035,hair,head,.006,.0025);lock.location.y=-.095
            stroke('Tall hair sheen',[(side*.090,-.124,.189),(side*.129,-.128,.091),(side*.131,-.116,-.108)],material('Tall hair light','#6b625d'),head,.002)
        lock=profile('Tall stray lock over face',[(-.015,.217),(.009,.201),(-.014,.088),(-.026,-.066),(-.037,-.107),(-.039,.046)],.019,hair,head,.003,.002);lock.location.y=-.145
        daymat=material('Tall mint vest','#79b2ab','#4e8287');pant=material('Tall charcoal shorts','#34394b','#252a3a')
        garment=[(-.177,sh+.025),(-.107,sh+.020),(-.100,sh-.090),(-.057,sh-.165),(0,sh-.191),(.057,sh-.165),(.100,sh-.090),(.107,sh+.020),(.177,sh+.025),(.160,sh-.20),(.143,hip-.05),(-.143,hip-.05),(-.160,sh-.20)]
        profile('Tall deep neck mint vest',garment,.251,daymat,rig['day'],.010,.0035)
        for side in (-1,1):stroke('Tall pale vest binding',[(side*.106,-.132,sh+.010),(side*.099,-.132,sh-.090),(side*.056,-.132,sh-.165),(0,-.132,sh-.191)],material('Tall vest binding','#c5d4be'),rig['day'],.004)
        night=material('Tall dark zipped jacket','#36323d','#252330')
        profile('Tall zipped night jacket',[(-.177,sh+.030),(-.085,sh+.105),(.085,sh+.105),(.177,sh+.030),(.185,sh-.15),(.148,hip-.12),(-.148,hip-.12),(-.185,sh-.15)],.273,night,rig['night_body'],.017,.004)
        for side in (-1,1):
            profile('Tall upturned collar '+str(side),[(side*.012,sh+.035),(side*.065,sh+.16),(side*.116,sh+.087),(side*.15,sh+.024)],.10,night,rig['night_body'],.006,.002).location.y=-.060
        stroke('Tall center zipper',[(0,-.147,sh+.033),(.012,-.147,sh-.35),(.001,-.147,hip-.10)],material('Night zipper warm line','#a49185'),rig['night_body'],.0025)
        shoe=material('Tall muted running shoe','#747988','#484d62');shoeaccent=material('Tall pale shoe trim','#c8c9b8')
    elif kind=='thrower':
        hair=material('Thrower closely cropped hair','#392c27','#262227')
        _hair_cap(head,'Thrower close cropped cap',rx+.003,ry+.003,rz+.006,hair,1.02)
        _thrower_jaw_hair(head,rx,ry,rz,hair)
        # The source has a long jaw and relaxed half-closed eyelids.
        for obj in list(head.children):
            if obj.name.startswith((name+' almond eye',name+' iris',name+' pupil',name+' upper eyelid',name+' lower eyelid')):
                if obj.type=='MESH':
                    for v in obj.data.vertices:v.co.z=.034+(v.co.z-.034)*.58
                    obj.data.update()
                elif obj.type=='CURVE':
                    for spline in obj.data.splines:
                        for bp in spline.bezier_points:
                            bp.co.z=.034+(bp.co.z-.034)*.58
                            bp.handle_left.z=.034+(bp.handle_left.z-.034)*.58
                            bp.handle_right.z=.034+(bp.handle_right.z-.034)*.58
        stroke('Thrower long nose shadow',[(-.012,-.142,.051),(-.015,-.173,-.025),(-.027,-.158,-.054)],hair,head,.0026)
        stroke('Thrower nose lower edge',[(-.027,-.158,-.054),(-.003,-.166,-.062),(.020,-.156,-.053)],material('Thrower nose contour','#4f302b'),head,.0018)
        features['closed_lips']=empty('Thrower relaxed closed lips',head)
        stroke('Thrower upper lip crease',[(-.037,-.132,-.112),(-.010,-.141,-.118),(.016,-.140,-.113),(.039,-.131,-.103)],material('Thrower lip line','#4b2f2c'),features['closed_lips'],.0021)
        stroke('Thrower lower lip',[(-.023,-.136,-.130),(0,-.143,-.133),(.024,-.135,-.126)],material('Thrower lower lip light','#a57557'),features['closed_lips'],.0014)
        daymat=material('Thrower cream asymmetrical vest','#e1deca','#aaa8b5');pant=material('Thrower green trousers','#2c6c49','#204a3d')
        # Exactly one shoulder strap. The opposite shoulder is exposed in the source.
        garment=[(-.225,sh-.165),(-.105,sh-.118),(.055,sh+.062),(.197,sh+.059),(.253,sh-.005),(.219,hip+.005),(.126,hip-.053),(-.165,hip-.042),(-.222,hip+.08)]
        profile('Thrower one shoulder cream singlet',garment,.326,daymat,body,.012,.004)
        stroke('Thrower diagonal green binding',[(-.225,-.170,sh-.165),(-.108,-.170,sh-.115),(.055,-.170,sh+.064),(.193,-.167,sh+.060)],pant,body,.009)
        stroke('Thrower singlet waist fold',[(-.158,-.172,hip+.029),(.015,-.173,hip-.010),(.171,-.170,hip+.020)],material('Thrower cloth crease','#a7a292'),body,.0024)
        night=material('Thrower slate night jacket','#45424e','#2c2b3d');piping=material('Thrower jacket light edge','#b5a68f')
        for side in (-1,1):
            top=sh+.08 if side==1 else sh-.22
            panel=[(side*.132,top),(side*.25,top+.005),(side*.27,sh-.14),(side*.225,hip-.05),(side*.16,hip-.075),(side*.13,hip+.15)]
            profile('Thrower open night jacket panel '+str(side),panel,.060,night,rig['night_body'],.014,.003).location.y=-.175
            if side==1:
                collar=profile('Thrower night raised collar',[(.09,sh+.055),(.075,sh+.195),(.175,sh+.13),(.245,sh+.045)],.10,night,rig['night_body'],.008,.002);collar.location.y=-.025
            stroke('Thrower jacket hem piping',[(side*.16,-.213,hip-.060),(side*.225,-.213,hip-.045)],piping,rig['night_body'],.003)
        # Back volume is closed but the right shoulder stays visibly bare.
        back=profile('Thrower night jacket rear',[(-.21,sh-.21),(.24,sh+.04),(.245,hip-.04),(-.21,hip-.04)],.24,night,rig['night_body'],.015,.003);back.location.y=.06
        shoe=material('Thrower pale trainers','#dedfd0','#a5a8b5');shoeaccent=material('Thrower green shoe trim','#42815f')
    else:
        hair=material('Sprinter blond hair','#d0b78b','#8b7562');hairlight=material('Blond hair highlight','#eee0ba')
        sphere('Sprinter hair back',(0,.027,.076),(.151,.123,.150),hair,head,.003,32,22)
        crown=[(-.154,.095),(-.157,.165),(-.144,.216),(-.116,.240),(-.097,.229),(-.076,.265),(-.038,.284),(-.01,.270),(.018,.294),(.050,.280),(.074,.279),(.108,.257),(.135,.225),(.148,.173),(.141,.093),(.09,.098),(.05,.122),(.015,.096),(-.03,.120),(-.06,.100),(-.10,.130)]
        profile('Sprinter sculpted swept hair mass',crown,.213,hair,head,.009,.003)
        for i,(x,top) in enumerate([(-.123,.231),(-.087,.266),(-.044,.280),(0,.289),(.046,.282),(.088,.262),(.125,.226)]):
            points=[(x-.022,.111),(x-.027,.171),(x-.015,.213),(x+.001,top),(x+.022,top-.020),(x+.026,.199),(x+.016,.157),(x+.010,.111)]
            lock=profile('Sprinter curved blond lock '+str(i),points,.030,hairlight if i%3==1 else hair,head,.006,0);lock.location.y=-.108
            stroke('Blond curved lock gleam',[(x-.006,-.129,.132),(x-.014,-.130,.189),(x+.001,-.125,top-.013)],hairlight,head,.003)
        daymat=material('Sprinter ivory track jacket','#d6d6ce','#a4aab8');red=material('Sprinter red track yoke','#b71f3c','#811d38');pant=material('Sprinter navy running trousers','#252432','#171b2b');night=daymat
        jacket=[(-.195,sh+.030),(-.101,sh+.075),(.101,sh+.075),(.195,sh+.030),(.202,sh-.115),(.158,hip-.055),(-.158,hip-.055),(-.202,sh-.115)]
        profile('Sprinter zipped ivory jacket',jacket,.269,daymat,body,.017,.004)
        yoke=[(-.195,sh+.030),(-.100,sh+.075),(-.079,sh-.025),(0,sh-.088),(.079,sh-.025),(.100,sh+.075),(.195,sh+.030),(.202,sh-.115),(.136,sh-.182),(0,sh-.20),(-.136,sh-.182),(-.202,sh-.115)]
        profile('Sprinter red shoulder yoke',yoke,.281,red,body,.010,.002)
        for side in (-1,1):
            profile('Sprinter folded red collar '+str(side),[(side*.030,sh+.005),(side*.068,sh+.118),(side*.129,sh+.064),(side*.102,sh-.006)],.080,red,body,.006,.002).location.y=-.100
            stroke('Sprinter jacket pocket slash',[(side*.104,-.144,hip+.14),(side*.147,-.144,hip+.265)],material('Sprinter jacket seam','#7e8b9f'),body,.0022)
        patch('Sprinter exposed V neck',[(-.078,-.151,sh+.066),(.078,-.151,sh+.066),(.057,-.151,sh-.017),(0,-.151,sh-.074),(-.057,-.151,sh-.017)],skin,body)
        stroke('Sprinter fine center zipper',[(0,-.149,sh-.088),(0,-.149,hip-.04)],material('Sprinter zipper','#8b8a8c'),body,.0022)
        box('Sprinter ribbed jacket hem',(0,-.005,hip-.052),(.319,.276,.052),daymat,body,.012,.002)
        for x in range(-7,8):stroke('Jacket hem rib',[(x*.019,-.148,hip-.075),(x*.019,-.148,hip-.030)],material('Sprinter rib seam','#b0b4bc'),body,.0012)
        shoe=material('Sprinter gold running shoes','#c4a249','#927339');shoeaccent=material('Sprinter dark shoe toe','#353036')
    rig['night_material']=night;rig['pant_material']=pant
    # Pelvis prevents an artificial split between articulated legs.
    sphere(name+' clothed pelvis',(0,.01,hip),(cfg['hw']*1.52,torso_depth*.91,.129),pant,body,.0035,28,20)
    for side,label in ((1,'left'),(-1,'right')):
        arm_mat=daymat if kind=='sprinter' else skin
        _register_tube(rig,'arms',label,tube(name+' '+label+' arm',root,arm_mat,cfg['arm_r'],.0035))
        _register_tube(rig,'legs',label,tube(name+' '+label+' leg',root,skin if kind=='tall' else pant,cfg['leg_r'],.0035))
        rig['shoulders'][label]=sphere(name+' '+label+' shoulder',(side*sw,0,sh),(cfg['arm_r'][0]*1.08,cfg['arm_r'][0]*.96,cfg['arm_r'][0]*1.16),red if kind=='sprinter' else arm_mat,root,.003,24,18)
        if kind=='tall':
            shorts=tube(name+' '+label+' long black shorts',root,pant,(.095,.101,.105),.004);rig['shorts'][label]=shorts;rig['deform_meshes'] += [shorts['object'],shorts['ink']]
        if kind in ('tall','thrower'):
            radii=tuple(r+(.023 if kind=='tall' else .020) for r in cfg['arm_r'])
            rig['night_shoulders'][label]=sphere(name+' '+label+' round night shoulder',(0,0,0),(radii[0],radii[0]*.92,radii[0]*1.07),night,root,.003,24,18)
            sleeve=tube(name+' '+label+' night sleeve',root,night,radii,.004);rig['night_arms'][label]=sleeve;rig['deform_meshes'] += [sleeve['object'],sleeve['ink']]
            rig['night_cuffs'][label]=_cloth_band(root,name+' '+label+' night sleeve cuff',radii[-1]+.002,.043,night)
        if kind=='sprinter':
            cap=tube(name+' '+label+' red shoulder sleeve',root,red,(.075,.072,.071),.003);rig['arm_yoke'][label]=cap;rig['deform_meshes'] += [cap['object'],cap['ink']]
            rig['wrist_cuffs'][label]=_cloth_band(root,name+' '+label+' red wrist cuff',.043,.045,red)
        rig['hands'][label]=_hand(root,name+' '+label+' hand',skin,cfg['hand_scale'])
        if side<0:rig['hands'][label]['root'].scale.x*=-1
        rig['feet'][label]=_sport_shoe(root,name+' '+label+' trainer',.15 if kind=='tall' else .176,.28 if kind=='tall' else .30,shoe,shoeaccent)
        if kind=='thrower':
            rig['socks'][label]=_cloth_band(root,name+' '+label+' white sock',.067,.13,material('Thrower white socks','#d8d6c7'))
            rig.setdefault('night_feet',{})[label]=_thrower_night_foot(root,name+' '+label+' source night foot')
    _finish(rig);pose_athlete(rig,{});return rig


def pose_athlete(rig,pose):
    cfg=rig['config'];kind=rig['kind'];_pose_root(rig,pose);bob=pose.get('hip_bob',0);rig['body'].location.z=bob
    neck_length=pose.get('neck_length',0)
    rig['head_control'].location=Vector((0,-.008,cfg['head']+neck_length))+Vector(pose.get('head_offset',(0,0,0)))
    rig['head_control'].scale=pose.get('head_scale',(1,1,1))
    rig['neck'].location.z=cfg['shoulder']+.105+neck_length*.5
    rig['neck'].scale.z=1+neck_length/.35
    rig['head_control'].rotation_euler=(pose.get('head_pitch',0),pose.get('head_tilt',0),pose.get('head_yaw',0))
    _pose_human_expression(rig,pose,.25)
    night=bool(pose.get('night_costume',False));set_visible(rig['night_body'],night);set_visible(rig['day'],not night)
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*(cfg['hw']+.018),0,0)));ankle=foot+Vector((0,.014,.112))
        hip=Vector((side*cfg['hw'],.012,cfg['hip']+bob));knee=two_bone(hip,ankle,*cfg['leg'],(side*(cfg['hw']+.020),-.31,cfg['hip']*.53))
        update_tube(rig['legs'][label],hip,knee,ankle);rig['feet'][label].location=foot;rig['feet'][label].rotation_euler.x=pose.get(label+'_foot_roll',0)
        if kind=='tall':
            _follow_tube_segment(rig['shorts'][label],rig['legs'][label],.56)
        if label in rig['socks']:
            rig['socks'][label].location=foot+Vector((0,.012,.157));set_visible(rig['socks'][label],not night)
        if label in rig.get('night_feet',{}):
            nf=rig['night_feet'][label];nf.location=foot;nf.rotation_euler.x=pose.get(label+'_foot_roll',0)
            set_visible(nf,night);set_visible(rig['feet'][label],not night)
        shoulder=Vector((side*cfg['sw'],0,cfg['shoulder']+bob))
        wrist=Vector(pose.get(label+'_hand',(side*(cfg['sw']+.055),-.030,cfg['hip']-(.14 if kind=='tall' else .02)+bob)))
        elbow=two_bone(shoulder,wrist,*cfg['arm'],pose.get(label+'_elbow_pole',(side*(cfg['sw']+.14),-.09,(cfg['hip']+cfg['shoulder'])*.5+bob)))
        update_tube(rig['arms'][label],shoulder,elbow,wrist);rig['shoulders'][label].location=shoulder
        h=rig['hands'][label];h['root'].location=wrist;orient_z(h['root'],elbow-wrist);hand_pose(h,pose.get(label+'_hand_mode',pose.get('hand_mode','relaxed')))
        # Independent hand-axis roll is necessary for the match and human grips.
        if pose.get(label+'_wrist_roll'):
            h['root'].rotation_quaternion=h['root'].rotation_quaternion @ Quaternion((0,0,1),pose[label+'_wrist_roll'])
        if label in rig['night_arms']:
            sleeve=rig['night_arms'][label];end=wrist+(elbow-wrist).normalized()*.025;update_tube(sleeve,shoulder,elbow,end)
            on=night and (kind!='thrower' or label=='left')
            _visibility(sleeve,on);_visibility(rig['arms'][label],not on);set_visible(rig['shoulders'][label],not on)
            rig['night_shoulders'][label].location=shoulder;set_visible(rig['night_shoulders'][label],on)
            cuff=rig['night_cuffs'][label];cuff.location=end;orient_z(cuff,elbow-wrist);set_visible(cuff,on)
        if label in rig['arm_yoke']:
            _follow_tube_segment(rig['arm_yoke'][label],rig['arms'][label],.19)
            cuff=rig['wrist_cuffs'][label];cuff.location=wrist+(elbow-wrist).normalized()*.015;orient_z(cuff,elbow-wrist)
        rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),'shoulder':tuple(shoulder),'elbow':tuple(elbow),'wrist':tuple(wrist),'sole':tuple(foot)}
    rig['active_hands']=rig['hands'];return rig


def build_tall(name='TallRival'):return _build_athlete('tall',name)
def build_thrower(name='Thrower'):return _build_athlete('thrower',name)
def build_sprinter(name='Sprinter'):return _build_athlete('sprinter',name)
def pose_tall(rig,pose):return pose_athlete(rig,pose)
def pose_thrower(rig,pose):return pose_athlete(rig,pose)
def pose_sprinter(rig,pose):return pose_athlete(rig,pose)


def _follow_tube_segment(garment,anatomy,end_fraction):
    """Cloth follows the exact anatomy centerline, preventing hem/leg intersections."""
    count=garment['count'];around=garment['around'];source=anatomy['object'].data.vertices
    for j in range(count):
        q=j/(count-1);f=q*end_fraction*(anatomy['count']-1);a=min(anatomy['count']-2,int(f));t=f-a
        ring=[source[a*around+i].co.lerp(source[(a+1)*around+i].co,t) for i in range(around)]
        center=sum(ring,Vector((0,0,0)))/around;rr=garment['radii']
        radius=rr[0]*(1-q*2)+rr[1]*(q*2) if q<=.5 else rr[1]*(2-q*2)+rr[2]*(q*2-1)
        for i,point in enumerate(ring):
            direction=(point-center).normalized();k=j*around+i
            garment['object'].data.vertices[k].co=center+direction*radius
            if garment['ink']:garment['ink'].data.vertices[k].co=center+direction*(radius+garment['thickness'])
    garment['object'].data.update()
    if garment['ink']:garment['ink'].data.update()
    if garment.get('trim'):
        ob=garment['trim'];vertices=garment['object'].data.vertices
        end=sum((vertices[(count-1)*around+i].co for i in range(around)),Vector())/around
        prev=sum((vertices[(count-2)*around+i].co for i in range(around)),Vector())/around
        ob.location=end;orient_z(ob,end-prev)


def _pose_human_expression(rig,pose,default_open=.4):
    f=rig['features'];mode=pose.get('expression',pose.get('mouth','talk'))
    if mode=='neutral' and 'closed_lips' in f and pose.get('mouth_open',0)<=.20:mode='closed'
    f.setdefault('mouth_rest_location',tuple(f['mouth'].location))
    f['mouth'].location=Vector(f['mouth_rest_location'])+Vector(pose.get('mouth_offset',(0,0,0)))
    if 'clenched' in f:
        f.setdefault('clenched_rest_location',tuple(f['clenched'].location))
        f['clenched'].location=Vector(f['clenched_rest_location'])+Vector(pose.get('mouth_offset',(0,0,0)))
    happy=mode in ('grin','laugh') and 'happy_eyes' in f
    if 'happy_eyes' in f:
        set_visible(f['happy_eyes'],happy);set_visible(f['laugh_mouth'],happy)
        for obj in f['normal_eye_objects']+f['normal_brows']:set_visible(obj,not happy)
        for obj in f.get('normal_nose_objects',[]):set_visible(obj,not happy)
    if 'closed_lips' in f:
        set_visible(f['closed_lips'],mode=='closed');set_visible(f['mouth'],mode!='closed')
    width=pose.get('mouth_width',.5 if mode=='O' else .85)
    height=pose.get('mouth_open',1.5 if mode=='O' else .12 if mode=='closed' else default_open)
    f['mouth'].scale=(width,1,height)
    if 'laugh_mouth' in f:
        f['laugh_mouth'].scale=(pose.get('laugh_width',1.0),1,pose.get('laugh_open',.45 if mode=='grin' else 1.0))
    if happy:
        set_visible(f['mouth'],False)
        if 'clenched' in f:set_visible(f['clenched'],False)
        set_visible(f['laugh_tongue'],mode=='laugh')
        return
    if 'clenched' in f:
        set_visible(f['mouth'],mode!='clenched' and not (mode=='closed' and 'closed_lips' in f));set_visible(f['clenched'],mode=='clenched')
    set_visible(f['teeth'],pose.get('show_teeth',mode not in ('O','closed')))


def _loft_torso(name,parent,mat,sections):
    count=40;verts=[(rx*math.cos(i*math.tau/count),.015+ry*math.sin(i*math.tau/count),z) for z,rx,ry in sections for i in range(count)];faces=[]
    for j in range(len(sections)-1):
        for i in range(count):faces.append((j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i))
    faces += [tuple(reversed(range(count))),tuple((len(sections)-1)*count+i for i in range(count))]
    obj=mesh_object(name,verts,faces,mat,parent)
    for p in obj.data.polygons:p.use_smooth=True
    shell(obj,.006);return obj


def _giant_singlet(parent,blue,ink):
    def top(side,front):
        knots=[(0,1.875),(.35,1.900),(.58,1.990),(.72,2.100),(.80,2.160),(.91,2.145),(1,1.840)] if front else [(0,2.16),(.72,2.17),(.91,2.145),(1,1.840)]
        for (x0,z0),(x1,z1) in zip(knots,knots[1:]):
            if x0<=side<=x1:
                t=(side-x0)/(x1-x0);t=t*t*(3-2*t);return z0+(z1-z0)*t
        return knots[-1][1]
    def radii(z):
        u=max(0.,min(1.,(z-1.27)/.89));return (.300+.104*u,.242+.033*math.sin(math.pi*u))
    around=72;rings=16;vertices=[];faces=[];edge=[]
    for j in range(rings):
        for i in range(around):
            a=i*math.tau/around;z=1.27+(top(abs(math.cos(a)),math.sin(a)<0)-1.27)*j/(rings-1);rx,ry=radii(z)
            v=(rx*math.cos(a),ry*math.sin(a),z);vertices.append(v)
            if j==rings-1:edge.append(v)
    for j in range(rings-1):
        for i in range(around):faces.append((j*around+i,j*around+(i+1)%around,(j+1)*around+(i+1)%around,(j+1)*around+i))
    ob=mesh_object('Deep U cobalt singlet curved volume',vertices,faces,blue,parent)
    for polygon in ob.data.polygons:polygon.use_smooth=True
    shell(ob,.0045);stroke('Deep U cobalt singlet bound neck and armholes',edge,ink,parent,.0042,True)
    contour=material('Singlet chest contour','#223f74')
    def front(x,z):
        rx,ry=radii(z);return (x,-ry*math.sqrt(max(.025,1-(x/rx)**2))-.004,z)
    for points in [[(-.27,1.83),(-.20,1.806),(-.12,1.816)],[(.12,1.816),(.20,1.806),(.27,1.83)],
                   [(-.25,1.50),(-.15,1.475),(-.08,1.486)],[(.07,1.49),(.18,1.51),(.28,1.50)],
                   [(-.30,1.68),(-.285,1.62),(-.292,1.57)],[(.30,1.68),(.285,1.62),(.292,1.57)]]:
        stroke('Blue chest fold',[front(x,z) for x,z in points],contour,parent,.0023)
    return ob


def _rounded_beard(parent,mat):
    around=64;rings=10;verts=[];faces=[];top=[]
    for j in range(rings):
        u=j/(rings-1);rx=.115+(.175-.115)*math.sin(u*math.pi/2);ry=.098+(.155-.098)*math.sin(u*math.pi/2)
        for i in range(around):
            a=i*math.tau/around;front=max(0,-math.sin(a));ztop=.030-(.095*front)*(1-abs(math.cos(a))**3);z=-.232+(ztop+.232)*u
            v=(rx*math.cos(a),ry*math.sin(a),z);verts.append(v)
            if j==rings-1:top.append(v)
    for j in range(rings-1):
        for i in range(around):faces.append((j*around+i,j*around+(i+1)%around,(j+1)*around+(i+1)%around,(j+1)*around+i))
    faces.append(tuple(reversed(range(around))))
    ob=mesh_object('Giant rounded angular beard volume',verts,faces,mat,parent)
    for p in ob.data.polygons:p.use_smooth=True
    shell(ob,.003);stroke('Giant beard edge',top,material('Beard contour','#432328'),parent,.0018,True);return ob


def _clenched_human_mouth(parent,location):
    root=empty('Giant clenched teeth expression',parent,location);ink=material('Human mouth ink','#35232c');white=material('Human clenched tooth ivory','#e8ded0')
    ellipse('Clenched mouth outline',0,-.002,0,.077,.030,ink,root)
    ellipse('Clenched tooth field',0,-.004,0,.068,.022,white,root)
    stroke('Clenched teeth center division',[(-.064,-.006,0),(0,-.006,-.004),(.064,-.006,0)],ink,root,.0014)
    for x in (-.054,-.0405,-.027,-.0135,0,.0135,.027,.0405,.054):
        h=.021*math.sqrt(max(.05,1-(x/.069)**2));stroke('Human tooth separation',[(x,-.006,-h),(x,-.006,h)],material('Tooth subtle edge','#8b7b78'),root,.001)
    set_visible(root,False);return root


def _add_giant_expressions(rig):
    """Source F18135: narrowed smiling eyes, lifted cheeks and a broad open laugh."""
    head=rig['head_control'];f=rig['features'];ink=material('Giant expression ink','#37232c')
    f['normal_eye_objects']=[o for o in head.children if o.name.startswith(('Giant almond eye','Giant iris','Giant pupil','Giant upper eyelid','Giant lower eyelid'))]
    f['normal_brows']=[o for o in head.children if o.name.startswith('Giant thick red brow')]
    f['normal_nose_objects']=[o for o in head.children if o.name.startswith(('Giant nose bridge','Giant nostril'))]
    eyes=empty('Giant smile and laugh eye rig',head,(0,0,.043));f['happy_eyes']=eyes
    white=material('Giant warm eye whites','#e7dbca');red=material('Giant smiling brow red','#78372c');crease=material('Giant raised cheek crease','#986551')
    for side in (-1,1):
        x=side*.069;y=-.149
        patch('Giant narrow smiling eye',[(x-.031,y,.027),(x-.015,y-.002,.036),(x+.009,y-.002,.038),(x+.031,y,.030),(x+.018,y-.001,.024),(x-.014,y-.001,.023)],white,eyes)
        ellipse('Giant smiling iris',x,y-.004,.028,.009,.005,material('Giant iris warm gray','#5a5752'),eyes)
        ellipse('Giant smiling pupil',x,y-.006,.029,.004,.0035,ink,eyes)
        stroke('Giant smiling heavy upper eyelid',[(x-.032,y-.007,.028),(x-.014,y-.008,.037),(x+.012,y-.008,.038),(x+.032,y-.006,.030)],ink,eyes,.0032)
        stroke('Giant raised smiling lower lid',[(x-.027,y-.007,.021),(x,y-.009,.020),(x+.026,y-.006,.024)],crease,eyes,.0018)
        stroke('Giant relaxed smile brow',[(side*.029,-.149,.045),(side*.069,-.152,.056),(side*.112,-.136,.044)],red,eyes,.0065)
        for k in range(2):
            xx=side*(.113+k*.008)
            stroke('Giant smile outer eye crease',[(xx,-.130+k*.002,.024-k*.008),(xx+side*.012,-.123+k*.002,.020-k*.010)],crease,eyes,.0015)
        stroke('Giant raised cheek smile crease',[(side*.100,-.139,.005),(side*.110,-.131,-.015),(side*.099,-.134,-.027)],crease,eyes,.0017)
    for original in f['normal_nose_objects']:
        nose=original.copy();nose.data=original.data.copy();bpy.context.collection.objects.link(nose)
        nose.name='Giant laughing '+original.name.lower();nose.parent=eyes
        nose.scale.z=.75;nose.location.z=-.008
    stroke('Giant laugh nose side crease',[(-.012,-.163,.012),(-.014,-.186,-.036),(-.024,-.174,-.057)],crease,eyes,.0018)
    stroke('Giant laugh nose underside',[(-.024,-.174,-.057),(0,-.185,-.065),(.025,-.173,-.057)],crease,eyes,.0016)
    mouth=empty('Giant broad laugh mouth rig',head,(0,-.174,-.070));f['laugh_mouth']=mouth
    border=[(-.079,.034),(-.052,.047),(0,.051),(.052,.047),(.079,.034),(.084,.014),(.077,-.019),(.055,-.046),(0,-.058),(-.055,-.046),(-.077,-.019),(-.084,.014)]
    profile('Giant laugh open mouth cavity',border,.010,material('Giant laugh cavity','#321a27'),mouth,.005,.002)
    tooth=[(-.072,-.008,.029),(-.047,-.008,.039),(0,-.008,.041),(.047,-.008,.039),(.072,-.008,.029),(.066,-.009,.013),(.04,-.009,.009),(0,-.009,.007),(-.04,-.009,.009),(-.066,-.009,.013)]
    patch('Giant curved laugh upper teeth',tooth,material('Giant laugh tooth ivory','#eee3ce'),mouth)
    for x in (-.057,-.043,-.029,-.014,0,.014,.029,.043,.057):
        top=.041-.012*(abs(x)/.072)**2;bottom=.007+.008*(abs(x)/.072)**2
        stroke('Giant laugh tooth separation',[(x,-.010,bottom),(x,-.010,top)],material('Giant fine tooth creases','#887977'),mouth,.0009)
    f['laugh_tongue']=ellipse('Giant laugh pink tongue',0,-.011,-.042,.036,.010,material('Giant laugh tongue','#b27783'),mouth)
    stroke('Giant warm lower laugh lip',[(-.065,-.011,-.027),(-.037,-.012,-.049),(0,-.013,-.053),(.037,-.012,-.049),(.065,-.011,-.027)],material('Giant lower laugh lip','#a66562'),mouth,.0022)
    set_visible(eyes,False);set_visible(mouth,False)
    hair=empty('Giant flattop height control',head,(0,0,.16));f['hair_control']=hair
    for obj in list(head.children):
        if obj==hair:continue
        if obj.name.startswith(('Red squared flattop hair','Warm flattop edge','Red hair vertical grain')):
            obj.parent=hair;obj.location.z-=.16


def _reaction_point(x,y,depth=-.245):
    # Manual vector drawing from source F18135 at 960x540. The nominal train
    # camera is 50mm at y=.60; the giant root is y=5,z=.70, camera z=3.10.
    # Coordinates become editable local Blender geometry, never an image plate.
    pixels_per_unit=(960*50/36)/(4.4+depth)
    return ((x-510)/pixels_per_unit,depth,2.4+(270-y)/pixels_per_unit)


def _reaction_poly(name,points,mat,parent,depth=-.245,outline=True,smooth=True):
    pts=points
    if smooth:
        pts=[];n=len(points)
        for i in range(n):
            p0,p1,p2,p3=(Vector(points[(i+k)%n]) for k in (-1,0,1,2))
            for j in range(5):
                t=j/5
                v=.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
                pts.append(tuple(v))
    coords=[_reaction_point(x,y,depth) for x,y in pts]
    obj=mesh_object(name,coords,[tuple(range(len(coords)))],mat,parent)
    mod=obj.modifiers.new('Authored contour depth','SOLIDIFY');mod.thickness=.001;mod.offset=-1
    if outline:stroke(name+' source ink',[_reaction_point(x,y,depth-.002) for x,y in points],material('Reaction profile ink','#251f2b'),parent,.0038,True)
    return obj


def _reaction_line(name,points,mat,parent,width=.0022,depth=-.270):
    return stroke(name,[_reaction_point(x,y,depth) for x,y in points],mat,parent,width)


def _add_giant_front_profile(rig):
    """Fixed front-angle torso drawing for the train reaction close-up.

    The volume rig remains the default for opening and free-camera shots.
    This source-specific variant uses small-depth meshes and Bezier ink so the
    hand-drawn silhouette is retained instead of forcing inflated round muscles.
    """
    root=empty('Giant F18135 source front torso',rig['body']);rig['front_profile']=root
    skin=material('Reaction profile warm skin','#dfaa83');shade=material('Reaction profile skin shadow','#aa7770')
    blue=material('Reaction profile cobalt cloth','#294b8e');darkblue=material('Reaction profile cloth shade','#20396b')
    line=material('Reaction profile anatomy ink','#5b3d3f');clothline=material('Reaction profile cloth ink','#203159')
    silhouette=[(295,650),(299,540),(310,500),(320,459),(332,416),(344,378),(355,350),
        (370,334),(386,328),(400,330),(422,340),(439,324),(451,307),(461,290),
        (468,313),(486,322),(510,326),(535,322),(550,312),(558,289),(569,316),
        (589,340),(607,333),(623,330),(640,336),(654,348),(666,369),(678,403),
        (688,440),(701,482),(711,525),(723,650)]
    _reaction_poly('Giant traced shoulder neck and arms',silhouette,skin,root)
    _reaction_poly('Giant source right arm shadow',[(584,345),(580,368),(590,397),(607,425),(619,451),
        (634,489),(647,516),(652,550),(669,650),(702,650),(677,531),(660,479),
        (644,440),(631,416),(619,401),(610,379),(606,357)],shade,root,-.249,False)
    _reaction_poly('Giant source left inner arm shadow',[(422,384),(432,406),(422,436),(410,466),
        (400,499),(390,540),(372,599),(387,611),(413,541),(430,490),(447,436),(439,406)],shade,root,-.250,False)
    _reaction_poly('Giant source neck left plane',[(461,293),(466,314),(481,327),(492,338),(476,329),
        (459,318),(452,310)],shade,root,-.251,False)
    _reaction_poly('Giant source neck right plane',[(555,299),(549,316),(535,330),(524,340),
        (548,328),(560,317)],shade,root,-.251,False)
    shirt=[(421,338),(448,311),(463,306),(458,337),(458,369),(468,404),(489,426),
        (506,431),(524,422),(543,391),(552,358),(556,321),(556,306),(575,326),
        (591,339),(583,374),(581,407),(590,442),(610,489),(620,548),(634,650),
        (382,650),(397,548),(405,502),(425,449),(435,407),(434,377)]
    _reaction_poly('Giant traced source U neckline singlet',shirt,blue,root,-.255)
    _reaction_poly('Giant narrow right singlet shade',[(579,373),(577,411),(588,448),(607,493),
        (617,550),(629,650),(616,650),(603,552),(594,499),(577,449),(570,410)],darkblue,root,-.259,False)
    _reaction_line('Giant source left deltoid groove',[(365,386),(370,406),(380,420),(392,424),(404,419),(414,404)],line,root,.0020)
    _reaction_line('Giant source right deltoid groove',[(650,387),(644,409),(634,424),(624,427),(611,419)],line,root,.0020)
    _reaction_line('Giant source left forearm crease',[(332,474),(340,480),(345,480)],line,root,.0015)
    _reaction_line('Giant source left elbow crease',[(328,497),(335,500),(339,507)],line,root,.0014)
    _reaction_line('Giant source collarbone left',[(461,344),(485,350),(505,351)],line,root,.0022)
    _reaction_line('Giant source collarbone right',[(513,351),(535,346),(558,344)],line,root,.0020)
    _reaction_line('Giant source sternum',[(509,370),(510,395),(509,416)],line,root,.0021)
    _reaction_line('Giant source neck center',[(503,324),(507,335),(509,340)],line,root,.0018)
    _reaction_line('Giant source left singlet fold',[(443,467),(458,475),(478,476)],clothline,root,.0021)
    _reaction_line('Giant source right singlet fold',[(532,475),(546,477),(568,468)],clothline,root,.0021)
    prefixes=('Giant tapered torso','Giant pectoral','Giant thick neck','Pectoral lower edge','Deep U cobalt singlet','Singlet side trim','Blue chest fold','Giant clavicle definition','Giant neck tendon','Giant sternum contour')
    rig['front_profile_volume_roots']=[o for o in rig['body'].children if o.name.startswith(prefixes)]
    root['source']='F018135 manual contour geometry';root['bitmap_used']=False
    set_visible(root,False)


def _pose_giant_front_profile(rig,pose):
    on=pose.get('body_profile')=='train_front' and not pose.get('night_costume',False)
    set_visible(rig['front_profile'],on)
    rig['front_profile'].scale.x=pose.get('front_profile_width',1.0)
    rig['front_profile'].location.z=pose.get('front_profile_offset_z',0)
    for obj in rig['front_profile_volume_roots']:set_visible(obj,not on)
    if on:
        for label in ('left','right'):
            for group in ('arms','shoulders','muscle_detail'):_visibility(rig[group][label],False)
            for group in ('wraps','gold_bands'):set_visible(rig[group][label],False)
            set_visible(rig['hands'][label]['root'],False)
    else:
        for label in ('left','right'):set_visible(rig['gold_bands'][label],True)
