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
        for j,bone in enumerate(finger):bone.rotation_euler.x=-curl*(.72 if j==0 else 1.08)
    hand['thumb'].rotation_euler.x=-curl*.62;hand['thumbtip'].rotation_euler.x=-curl*.9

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
    cream=material('Giant cream trim','#e8d9ba');redhair=material('Giant deep red hair','#973a2b','#642522')
    gold=material('Giant gold wristband','#c99b35','#997221');glove=material('Giant white gloves','#f4eddf','#c6bac2')
    rig=_rig('giant',root,body,2.82);rig['shorts']={};rig['shoulders']={};rig['wraps']={};rig['gold_bands']={};rig['muscle_detail']={}
    _loft_torso('Giant tapered torso',body,skin,[(1.24,.295,.205),(1.55,.320,.220),(1.95,.390,.240),(2.14,.310,.190),(2.23,.150,.125)])
    for side in (-1,1):
        sphere('Giant pectoral',(side*.172,-.145,1.974),(.236,.126,.175),skin,body,.001,28,20)
        stroke('Pectoral lower edge',[(side*.06,-.249,1.865),(side*.19,-.264,1.827),(side*.31,-.221,1.868)],material('Giant muscle line','#a36b55'),body,.003)
    sphere('Giant thick neck',(0,.018,2.245),(.163,.14,.225),skin,body,.004,28,20)
    singlet=[(-.40,2.162),(-.285,2.162),(-.265,2.050),(-.173,1.945),(0,1.910),(.173,1.945),(.265,2.050),(.285,2.162),(.40,2.162),(.43,1.99),(.32,1.56),(.295,1.27),(-.295,1.27),(-.32,1.56),(-.43,1.99)]
    profile('Deep U cobalt singlet',singlet,.560,blue,body,.018,.007)
    for side in (-1,1):
        stroke('Singlet side trim',[(side*.397,-.286,2.133),(side*.390,-.286,1.95),(side*.285,-.286,1.48),(side*.275,-.286,1.31)],cream,body,.010)
    sphere('Giant pelvis',(0,.015,1.27),(.302,.225,.175),blue,body,.005,30,22)
    belt=box('Heavy brown lifting belt',(0,-.006,1.326),(.635,.590,.125),material('Lifting belt leather','#513629','#2e2526'),body,.035,.005)
    stroke('Steel belt buckle',[(.045,-.307,1.350),(.122,-.308,1.355),(.145,-.308,1.330),(.116,-.309,1.300),(.041,-.308,1.304),(.026,-.308,1.325)],material('Buckle steel','#b7b6ba'),body,.008,True)
    head=empty(name+' head control',body,(0,-.005,2.465));rig['head_control']=head
    face=_human_face(head,'Giant',skin,.173,.145,.217,'#655c55');rig['features']=face
    hair=profile('Red squared flattop hair',[(-.165,.096),(-.183,.215),(-.173,.405),(-.135,.423),(-.10,.414),(-.06,.426),(-.02,.416),(.02,.427),(.06,.416),(.10,.425),(.145,.414),(.177,.395),(.173,.123),(.137,.101),(.093,.145),(.026,.140),(-.043,.164),(-.102,.147)],.273,redhair,head,.010,.004)
    for v in hair.data.vertices:
        if v.co.z>.16:v.co.z=.16+(v.co.z-.16)*.62
    hair.data.update()
    for child in hair.children:
        for v in child.data.vertices:
            if v.co.z>.16:v.co.z=.16+(v.co.z-.16)*.62
        child.data.update()
    stroke('Warm flattop edge',[(x,y,.16+(z-.16)*.62) for x,y,z in [(-.169,-.147,.401),(-.10,-.147,.410),(0,-.147,.413),(.10,-.147,.409),(.168,-.140,.390)]],cream,head,.005)
    for i in range(13):
        x=-.15+i*.025
        stroke('Red hair vertical grain',[(x,-.144,.270),(x+.003,-.145,.307)],material('Red hair narrow light','#aa5340'),head,.0013)
    for side in (-1,1):
        stroke('Blue chest fold',[(side*.03,-.287,1.88),(side*.12,-.287,1.85),(side*.24,-.287,1.88)],material('Singlet chest contour','#223f74'),body,.003)

    beard_mat=material('Giant angular red beard','#7f3026','#542427')
    beardpts=[(-.163,-.129,.006),(-.139,-.151,-.034),(-.105,-.155,-.076),(-.049,-.155,-.064),(0,-.159,-.080),(.049,-.155,-.064),(.105,-.155,-.076),(.139,-.151,-.034),(.163,-.129,.006),(.153,-.131,-.147),(.107,-.147,-.209),(0,-.154,-.232),(-.107,-.147,-.209),(-.153,-.131,-.147)]
    _rounded_beard(head,beard_mat)
    # Mouth moves in front of the beard rather than disappearing behind it.
    face['mouth'].location.y=-.163
    face['clenched']=_clenched_human_mouth(head,(0,-.172,-.112))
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
    _add_giant_night(rig,skin,gold)
    _finish(rig);pose_giant(rig,{});return rig

def pose_giant(rig,pose):
    _pose_root(rig,pose);bob=pose.get('hip_bob',0);rig['body'].location.z=bob
    rig['head_control'].rotation_euler=(pose.get('head_pitch',0),pose.get('head_tilt',0),pose.get('head_yaw',0))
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
    _pose_human_expression(rig,pose,.5)
    _pose_giant_night(rig,pose)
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
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*.105,0,0)));ankle=foot+Vector((0,.013,.070))
        hip=Vector((side*.112,.025,.527+bob));knee=two_bone(hip,ankle,.25,.24,(side*.12,-.20,.29))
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
        for key in ('object','ink'):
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
 'thrower':{'height':2.615,'hip':1.205,'shoulder':2.135,'head':2.404,'head_r':(.146,.137,.194),'sw':.255,'hw':.145,'leg':(.570,.530),'arm':(.490,.470),'skin':'#81533c','skin_shadow':'#563a38','arm_r':(.102,.074,.043),'leg_r':(.126,.095,.064),'hand_scale':.92},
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


def _hair_cap(parent,name,rx,ry,rz,color):
    count=40;rings=9;verts=[];faces=[]
    for j in range(rings):
        angle=.10+(1.18-.10)*j/(rings-1)
        for i in range(count):
            u=math.tau*i/count
            verts.append((rx*math.sin(angle)*math.cos(u),ry*math.sin(angle)*math.sin(u),rz*math.cos(angle)))
    faces.append(tuple(reversed(range(count))))
    for j in range(rings-1):
        for i in range(count):faces.append((j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i))
    obj=mesh_object(name,verts,faces,color,parent);shell(obj,.002)
    for p in obj.data.polygons:p.use_smooth=True
    return obj


def _build_athlete(kind,name):
    cfg=_ATHLETES[kind];root=empty(name);body=empty(name+' body control',root)
    skin=material(name+' skin',cfg['skin'],cfg['skin_shadow']);ink=material('Human fine ink',INK)
    rig=_rig(kind,root,body,cfg['height']);rig['config']=cfg;rig['day']=empty(name+' day garment',body);rig['night_body']=empty(name+' night garment',body)
    rig['shorts']={};rig['shoulders']={};rig['night_arms']={};rig['wrist_cuffs']={};rig['night_cuffs']={};rig['night_shoulders']={};rig['socks']={};rig['arm_yoke']={}
    sw=cfg['sw'];hip=cfg['hip'];sh=cfg['shoulder'];hz=cfg['head'];rx,ry,rz=cfg['head_r']
    torso_r=.17 if kind=='tall' else .245 if kind=='thrower' else .19
    torso_depth=.115 if kind=='tall' else .158 if kind=='thrower' else .126
    sphere(name+' torso anatomy',(0,.015,(hip+sh)*.5),(torso_r,torso_depth,(sh-hip)*.56),skin,body,.004,32,24)
    sphere(name+' neck',(0,.012,sh+.105),(.052 if kind=='tall' else .082,.060 if kind=='tall' else .078,.175),skin,body,.003,26,18)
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
        _hair_cap(head,'Thrower close cropped cap',rx+.003,ry+.003,rz+.006,hair)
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
        if kind=='thrower':rig['socks'][label]=_cloth_band(root,name+' '+label+' white sock',.067,.13,material('Thrower white socks','#d8d6c7'))
    _finish(rig);pose_athlete(rig,{});return rig


def pose_athlete(rig,pose):
    cfg=rig['config'];kind=rig['kind'];_pose_root(rig,pose);bob=pose.get('hip_bob',0);rig['body'].location.z=bob
    rig['head_control'].rotation_euler=(pose.get('head_pitch',0),pose.get('head_tilt',0),pose.get('head_yaw',0))
    _pose_human_expression(rig,pose,.25)
    night=bool(pose.get('night_costume',False));set_visible(rig['night_body'],night);set_visible(rig['day'],not night)
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*(cfg['hw']+.018),0,0)));ankle=foot+Vector((0,.014,.112))
        hip=Vector((side*cfg['hw'],.012,cfg['hip']+bob));knee=two_bone(hip,ankle,*cfg['leg'],(side*(cfg['hw']+.020),-.31,cfg['hip']*.53))
        update_tube(rig['legs'][label],hip,knee,ankle);rig['feet'][label].location=foot;rig['feet'][label].rotation_euler.x=pose.get(label+'_foot_roll',0)
        if kind=='tall':
            _follow_tube_segment(rig['shorts'][label],rig['legs'][label],.56)
        if label in rig['socks']:rig['socks'][label].location=foot+Vector((0,.012,.157))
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


def _pose_human_expression(rig,pose,default_open=.4):
    f=rig['features'];mode=pose.get('mouth','talk')
    width=pose.get('mouth_width',.5 if mode=='O' else .85)
    height=pose.get('mouth_open',1.5 if mode=='O' else .12 if mode=='closed' else default_open)
    f['mouth'].scale.x=width;f['mouth'].scale.z=height
    if 'clenched' in f:
        set_visible(f['mouth'],mode!='clenched');set_visible(f['clenched'],mode=='clenched')
    set_visible(f['teeth'],pose.get('show_teeth',mode not in ('O','closed')))


def _loft_torso(name,parent,mat,sections):
    count=40;verts=[(rx*math.cos(i*math.tau/count),.015+ry*math.sin(i*math.tau/count),z) for z,rx,ry in sections for i in range(count)];faces=[]
    for j in range(len(sections)-1):
        for i in range(count):faces.append((j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i))
    faces += [tuple(reversed(range(count))),tuple((len(sections)-1)*count+i for i in range(count))]
    obj=mesh_object(name,verts,faces,mat,parent)
    for p in obj.data.polygons:p.use_smooth=True
    shell(obj,.006);return obj


def _rounded_beard(parent,mat):
    around=64;rings=10;verts=[];faces=[];top=[]
    for j in range(rings):
        u=j/(rings-1);rx=.077+(.175-.077)*math.sin(u*math.pi/2);ry=.071+(.155-.071)*math.sin(u*math.pi/2)
        for i in range(around):
            a=i*math.tau/around;front=max(0,-math.sin(a));ztop=.034-(.114*front)*(1-abs(math.cos(a))**3);z=-.232+(ztop+.232)*u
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
