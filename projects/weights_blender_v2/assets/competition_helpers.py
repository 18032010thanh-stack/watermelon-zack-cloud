"""Editable sports-day actors and environment, built without raster assets.

These helpers belong to Q03. They keep the shared hero/rival rigs unchanged;
forward torso bends recompute shoulders and arm contacts in root-local space.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector,Matrix,Quaternion
from . import rig_helpers as H
from .characters import _children,pose_hero
from . import rivals as R
from .environment_helpers import Batch,Lines,collection,material as EM,look_at
from .environments import palette,_sky,_window,_tree


def clamp(x):return max(0.,min(1.,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def mix(a,b,t):return a+(b-a)*t


def ellipsoid(name,loc,radii,mat,parent=None,outline=.003,segments=28,rings=16):
    vertices=[];faces=[]
    for row in range(rings+1):
        phi=-math.pi/2+math.pi*row/rings
        for col in range(segments):
            angle=math.tau*col/segments
            vertices.append((radii[0]*math.cos(phi)*math.cos(angle),radii[1]*math.cos(phi)*math.sin(angle),radii[2]*math.sin(phi)))
    for row in range(rings):
        for col in range(segments):faces.append((row*segments+col,row*segments+(col+1)%segments,(row+1)*segments+(col+1)%segments,(row+1)*segments+col))
    ob=H.mesh_object(name,vertices,faces,mat,parent);ob.location=loc
    for polygon in ob.data.polygons:polygon.use_smooth=True
    if outline:H.shell(ob,outline)
    return ob


def cuboid(name,loc,scale,mat,parent=None):
    x,y,z=(v/2 for v in scale);v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f=[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
    ob=H.mesh_object(name,v,f,mat,parent);ob.location=loc;return ob


def rod(name,a,b,radius,mat,parent=None):
    return H.stroke(name,[a,b],mat,parent,radius)


def font(name,text,location,size,mat,parent=None,align='CENTER'):
    data=bpy.data.curves.new(name,'FONT');data.body=text;data.align_x=align;data.align_y='CENTER';data.size=size;data.extrude=.0006;data.bevel_depth=.0002
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob);ob.parent=parent;ob.location=location;ob.rotation_euler=(math.pi/2,0,0);data.materials.append(mat)
    return ob


def _small_hand(name,parent,skin):
    root=H.empty(name,parent)
    ellipsoid(name+' joined palm',(0,0,-.056),(.051,.030,.065),skin,root,.002)
    for i,length in enumerate((.056,.069,.073,.061)):
        x=(i-1.5)*.024
        ellipsoid(name+' finger '+str(i),(x,-.002,-.101-length*.34),(.014,.018,length*.53),skin,root,.0012,14,10)
    ellipsoid(name+' thumb',(-.052,-.006,-.062),(.021,.022,.044),skin,root,.002,16,12)
    return root


def build_track_actor(name,coat='#d7ceb5',skin='#e0bda0',hair='#3d3230',kind='runner',long_coat=False,hood=False):
    root=H.empty(name);body=H.empty(name+' body',root);head=H.empty(name+' head',body,(0,0,2.265))
    skinmat=H.material(name+' skin',skin,'#9a8491' if skin=='#e0bda0' else '#674d48');cloth=H.material(name+' coat',coat,'#68738c')
    ink=H.material('Q03 actor ink','#211e2b');pants=H.material(name+' trousers','#293347','#1a2336');light=H.material('Q03 white cloth','#e9e5db')
    lower=.98 if long_coat else 1.18
    hem=.30 if long_coat else .20
    profile=[(-.23,1.99),(-.125,2.065),(.125,2.065),(.23,1.99),(.245,1.75),(hem,lower),(-hem,lower),(-.245,1.75)]
    H.profile(name+' tailored coat',profile,.30,cloth,body,0,.004)
    if long_coat:
        H.stroke(name+' coat front opening',[(0,-.157,1.96),(0,-.159,1.47),(0,-.154,lower)],ink,body,.002)
        H.stroke(name+' left coat pocket',[(-.16,-.158,1.40),(-.13,-.16,1.24)],ink,body,.002)
        H.stroke(name+' right coat pocket',[(.16,-.158,1.40),(.13,-.16,1.24)],ink,body,.002)
    else:
        H.patch(name+' pale shoulder panel',[(-.235,-.153,1.99),(-.115,-.153,2.058),(.115,-.153,2.058),(.235,-.153,1.99),(.18,-.156,1.885),(-.18,-.156,1.885)],light,body)
    ellipsoid(name+' neck',(0,0,2.075),(.070,.062,.105),skinmat,body,.003)
    skull=ellipsoid(name+' face',(0,0,0),(.146,.129,.202),skinmat,head,.0035,36,24)
    for vertex in skull.data.vertices:
        if vertex.co.z<-.06:vertex.co.x*=1-.24*clamp((-vertex.co.z-.06)/.14)
    skull.data.update()
    for child in skull.children:
        if child.type=='MESH':
            for vertex in child.data.vertices:
                if vertex.co.z<-.06:vertex.co.x*=1-.24*clamp((-vertex.co.z-.06)/.14)
            child.data.update()
    darkhair=H.material(name+' hair',hair)
    for side in (-1,1):
        ellipsoid(name+' ear',(side*.142,0,-.015),(.025,.025,.048),skinmat,head,.002,16,12)
        x=side*.057
        H.patch(name+' almond white eye',[(x-.030,-.126,.036),(x-.010,-.133,.049),(x+.027,-.126,.037),(x+.020,-.130,.020),(x-.015,-.131,.019)],light,head)
        H.ellipse(name+' iris',x,-.137,.033,.009,.012,ink,head)
        H.stroke(name+' brow',[(x-.032,-.132,.079),(x,-.143,.089),(x+.030,-.132,.078)],darkhair,head,.004)
        H.stroke(name+' upper eyelid',[(x-.031,-.137,.037),(x-.006,-.141,.049),(x+.028,-.137,.039)],ink,head,.002)
    H.patch(name+' nose',[(-.015,-.131,.029),(.012,-.131,.029),(.024,-.165,-.044),(-.020,-.165,-.047)],skinmat,head,.001)
    mouth=H.ellipse(name+' mouth',0,-.125,-.102,.026,.010,H.material('Q03 mouth','#543644'),head)
    H.stroke(name+' lower lip',[(-.020,-.129,-.119),(0,-.134,-.122),(.020,-.129,-.117)],H.material('Q03 lip highlight','#c69b96'),head,.0015)
    hairpoints=[(-.150,.035),(-.154,.115),(-.131,.187),(-.095,.208),(-.040,.213),(.020,.223),(.078,.205),(.134,.175),(.153,.113),(.145,.021),(.117,.095),(.077,.129),(.031,.119),(-.025,.140),(-.072,.120),(-.119,.095)]
    if kind=='longhair':hairpoints=[(-.16,-.24),(-.18,-.07),(-.17,.13),(-.11,.20),(0,.225),(.12,.20),(.17,.12),(.18,-.10),(.16,-.24),(.12,-.19),(.12,.09),(.065,.13),(0,.15),(-.10,.12),(-.12,-.18)]
    if kind!='longhair':
        ellipsoid(name+' rounded hair crown',(0,.027,.083),(.150,.133,.158),darkhair,head,.003,32,20)
        fringe=H.profile(name+' hair silhouette',hairpoints,.030,darkhair,head,0,.002);fringe.location.y=-.118
    else:H.profile(name+' hair silhouette',hairpoints,.26,darkhair,head,0,.0035)
    if hood:
        hoodmat=H.material(name+' hood fabric',coat,'#8e865b')
        H.stroke(name+' hood border',[(-.17,0,-.22),(-.20,.01,.02),(-.17,.03,.20),(0,.04,.27),(.17,.03,.20),(.20,.01,.02),(.17,0,-.22)],hoodmat,head,.032)
    if kind=='official':
        capmat=H.material('Q03 referee burgundy cap','#8f3d47','#5a2d40')
        ellipsoid(name+' cap crown',(0,0,.173),(.160,.142,.071),capmat,head,.002)
        H.patch(name+' cap bill',[(-.155,-.087,.173),(-.135,-.220,.151),(.105,-.228,.148),(.166,-.093,.173)],capmat,head,.003)
        H.stroke(name+' cap pale piping',[(-.146,-.109,.174),(0,-.149,.159),(.143,-.112,.174)],light,head,.004)
        H.patch(name+' burgundy tie',[(0,-.160,2.016),(.030,-.162,1.948),(.034,-.162,1.460),(0,-.162,1.418),(-.022,-.162,1.473),(-.020,-.162,1.940)],capmat,body,.0017)
        for side in (-1,1):H.stroke(name+' lapel',[(side*.090,-.164,2.036),(side*.186,-.163,1.949),(side*.032,-.167,1.813)],ink,body,.0025)
    rig={'kind':'track_actor','root':root,'body':body,'head_control':head,'features':{'mouth':mouth},'arms':{},'legs':{},'hands':{},'feet':{},'joint_positions':{},'deform_meshes':[],'pose_cache':{},'height':2.49,
         'config':{'hip':1.17,'shoulder':1.98,'sw':.238,'hw':.12,'leg':(.55,.53),'arm':(.425,.415)}}
    rig['features']['open_eyes']=[o for o in head.children if any(token in o.name for token in ('almond white eye','iris','upper eyelid'))]
    rig['features']['closed_eyes']=[]
    for side in (-1,1):
        x=side*.057
        closed=H.stroke(name+' smiling closed eye',[(x-.027,-.137,.029),(x,-.143,.040),(x+.027,-.137,.029)],ink,head,.0028)
        H.set_visible(closed,False);rig['features']['closed_eyes'].append(closed)
    for side,label in ((1,'left'),(-1,'right')):
        rig['arms'][label]=H.tube(name+' '+label+' continuous sleeve',root,cloth,(.076,.058,.038),.004)
        rig['legs'][label]=H.tube(name+' '+label+' continuous trouser',root,pants,(.089,.073,.050),.004)
        rig['hands'][label]=_small_hand(name+' '+label+' hand',root,skinmat)
        foot=H.empty(name+' '+label+' shoe',root);cuboid(name+' '+label+' sole',(0,-.052,.023),(.17,.31,.035),light,foot)
        ellipsoid(name+' '+label+' shoe upper',(0,-.053,.075),(.081,.145,.059),pants,foot,.003);rig['feet'][label]=foot
        rig['deform_meshes'] += [entry[key] for entry in (rig['arms'][label],rig['legs'][label]) for key in ('object','ink')]
    rig['objects']=_children(root);pose_track_actor(rig,{})
    return rig


def pose_track_actor(rig,pose):
    root=rig['root'];root.location=pose.get('root',(0,0,0));root.rotation_euler=(0,0,pose.get('yaw',0));root.scale=(pose.get('scale',1.),)*3
    cfg=rig['config'];bob=pose.get('hip_bob',0);rig['body'].matrix_basis=Matrix.Translation((0,0,bob));rig['head_control'].rotation_euler=(pose.get('head_pitch',0),pose.get('head_tilt',0),pose.get('head_yaw',0))
    rig['features']['mouth'].scale.z=pose.get('mouth_open',1.)
    blink=pose.get('blink',0)>.7
    for obj in rig['features']['open_eyes']:H.set_visible(obj,not blink)
    for obj in rig['features']['closed_eyes']:H.set_visible(obj,blink)
    for side,label in ((1,'left'),(-1,'right')):
        foot=Vector(pose.get(label+'_foot',(side*.13,0,0)));ankle=foot+Vector((0,.015,.115));hip=Vector((side*.12,0,cfg['hip']+bob))
        knee=H.two_bone(hip,ankle,*cfg['leg'],pose.get(label+'_knee_pole',(side*.14,-.55,.60+bob)))
        H.update_tube(rig['legs'][label],hip,knee,ankle);rig['feet'][label].location=foot;rig['feet'][label].rotation_euler.x=pose.get(label+'_foot_roll',0)
        shoulder=Vector((side*.238,0,cfg['shoulder']+bob));wrist=Vector(pose.get(label+'_hand',(side*.28,-.025,1.18+bob)))
        elbow=H.two_bone(shoulder,wrist,*cfg['arm'],pose.get(label+'_elbow_pole',(side*.40,-.18,1.5+bob)))
        H.update_tube(rig['arms'][label],shoulder,elbow,wrist);rig['hands'][label].location=wrist;H.orient_z(rig['hands'][label],elbow-wrist)
        rig['joint_positions'][label]={'hip':tuple(hip),'knee':tuple(knee),'ankle':tuple(ankle),'shoulder':tuple(shoulder),'elbow':tuple(elbow),'wrist':tuple(wrist),'sole':tuple(foot)}
    _pitch_body(rig,pose,cfg)
    return rig


def _pitch_body(rig,pose,cfg):
    pitch=pose.get('torso_pitch',0.);bob=pose.get('hip_bob',0.);extension=pose.get('leg_extension',0.);scale_z=pose.get('torso_scale_z',1.);pivot=Vector((0,0,cfg['hip']))
    matrix=Matrix.Translation((0,0,bob+extension)) @ Matrix.Translation(pivot) @ Matrix.Rotation(pitch,4,'X') @ Matrix.Diagonal((1.,1.,scale_z,1.)) @ Matrix.Translation(-pivot)
    rig['body'].matrix_basis=matrix
    if scale_z!=1.:rig['head_control'].scale.z/=scale_z
    if extension:
        for side,label in ((1,'left'),(-1,'right')):
            foot=Vector(rig['joint_positions'][label]['sole']);ankle=Vector(rig['joint_positions'][label]['ankle']);hip=Vector((side*cfg.get('hw',.198),.02,cfg['hip']+bob+extension))
            lengths=tuple(length+extension*.50 for length in cfg.get('leg',(.60,.58)));knee=H.two_bone(hip,ankle,*lengths,(side*.225,-.60,.69+extension*.5))
            H.update_tube(rig['legs'][label],hip,knee,ankle)
            if rig.get('shorts'):R._follow_tube_segment(rig['shorts'][label],rig['legs'][label],pose.get('shorts_fraction',.34))
            rig['joint_positions'][label].update(hip=tuple(hip),knee=tuple(knee))
    if not pitch and not extension and scale_z==1.:return
    for side,label in ((1,'left'),(-1,'right')):
        shoulder=matrix@Vector((side*cfg['sw'],0,cfg['shoulder']));wrist=Vector(rig['joint_positions'][label]['wrist'])
        elbow=H.two_bone(shoulder,wrist,*cfg['arm'],pose.get(label+'_elbow_pole',(side*(cfg['sw']+.13),-.42,cfg['hip']+.25+bob)))
        H.update_tube(rig['arms'][label],shoulder,elbow,wrist)
        if rig.get('shoulders'):rig['shoulders'][label].location=shoulder
        hand=rig['hands'][label];hroot=hand['root'] if isinstance(hand,dict) else hand;hroot.location=wrist;H.orient_z(hroot,elbow-wrist)
        if label in rig.get('arm_yoke',{}):R._follow_tube_segment(rig['arm_yoke'][label],rig['arms'][label],.19)
        if label in rig.get('wrist_cuffs',{}):
            ob=rig['wrist_cuffs'][label];ob.location=wrist+(elbow-wrist).normalized()*.015;H.orient_z(ob,elbow-wrist)
        if rig['kind']=='hero':
            cuff=rig['cuffs']['wrist_L' if side==1 else 'wrist_R'];cuff['root'].location=wrist+(elbow-wrist).normalized()*.016;H.orient_z(cuff['root'],elbow-wrist)
            detail=rig['arm_details'][label];detail.location=(shoulder+elbow)*.5;H.orient_z(detail,shoulder-elbow)
            if rig.get('forearm_details'):
                detail=rig['forearm_details'][label];detail.location=(elbow+wrist)*.5;H.orient_z(detail,elbow-wrist)
        if rig['kind']=='giant':
            for collection in ('wraps','gold_bands'):
                ob=rig[collection][label];ob.location=wrist+(elbow-wrist).normalized()*(.065 if collection=='wraps' else .021);H.orient_z(ob,elbow-wrist)
            detail=rig['muscle_detail'][label];detail.location=(shoulder+elbow)*.5;H.orient_z(detail,shoulder-elbow)
        rig['joint_positions'][label].update(shoulder=tuple(shoulder),elbow=tuple(elbow),wrist=tuple(wrist))


def pose_competitor(rig,pose):
    rig['body'].rotation_euler=(0,0,0);rig['body'].location=(0,0,0)
    if rig['kind']=='giant':
        R.pose_giant(rig,pose);cfg={'hip':1.247,'shoulder':2.078,'sw':.442,'arm':(.455,.445)}
    elif rig['kind']=='hero':
        pose_hero(rig,pose);cfg={'hip':.670,'shoulder':1.245,'sw':pose.get('shoulder_width',.304),'arm':(.265,.255)}
    else:R.pose_athlete(rig,pose);cfg=rig['config']
    _pitch_body(rig,pose,cfg);return rig


def build_umbrella(name,parent,color='#c5475c',height=2.63,radius=.76):
    root=H.empty(name,parent);mat=H.material(name+' cloth',color);shade=H.material(name+' fabric alternate','#475f6c' if color=='#28888b' else '#9a8060' if color=='#cfba42' else '#9a4456');ink=H.material('Q03 umbrella ribs','#292638')
    rod(name+' shaft',(0,.10,1.14),(0,.10,height+.13),.012,ink,root)
    H.stroke(name+' crook',[(0,.10,1.16),(.025,.10,1.05),(.10,.10,1.02),(.16,.10,1.07)],ink,root,.018)
    for sector in range(8):
        a=sector*math.tau/8;b=(sector+1)*math.tau/8;verts=[(0,.10,height+.20)]
        for j in range(7):
            u=j/6;angle=a+(b-a)*u;verts.append((radius*math.cos(angle),.10+radius*math.sin(angle),height-.10+.06*math.sin(u*math.pi)))
        H.mesh_object(name+' canopy panel '+str(sector),verts,[tuple(range(len(verts)))],mat if sector%3 else shade,root)
        H.stroke(name+' outer scallop '+str(sector),verts[1:],ink,root,.007)
        H.stroke(name+' radial rib '+str(sector),[(0,.10,height+.20),(radius*.55*math.cos(a),.10+radius*.55*math.sin(a),height+.10),verts[1]],ink,root,.006)
    return root


def build_stage():
    coll=collection('Q03.SportsDay');root=H.empty('Q03.Environment');p=palette();sky=_sky(coll,root,('#f6e0aa','#8f9bab'))
    b=Batch('Q03 field and stands',coll,root);lines=Lines('Q03 field ink',coll,root)
    grass=EM('Q03 damp field','#66893b');grasslight=EM('Q03 field lit streak','#789741');grassdark=EM('Q03 field shade','#5b7e3a');white=EM('Q03 sports white','#e5e2ca')
    nodes=grass.node_tree.nodes;links=grass.node_tree.links;emission=next(n for n in nodes if n.bl_idname=='ShaderNodeEmission')
    coord=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2100.;noise.inputs['Detail'].default_value=2.;noise.inputs['Roughness'].default_value=.68;links.new(coord.outputs['Generated'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.25;ramp.color_ramp.elements[0].color=H.rgba('#577535');ramp.color_ramp.elements[1].position=.75;ramp.color_ramp.elements[1].color=H.rgba('#829b49');links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],emission.inputs['Color'])
    b.box((0,35,-.04),(180,180,.08),grass)
    rng=random.Random(5030)
    for i in range(160):
        x=rng.uniform(-48,48);y=rng.uniform(-24,75);w=rng.uniform(.4,3.5);length=rng.uniform(1,12)
        b.poly([(x-w,y,.003),(x+w,y,.003),(x+w*.4,y+length,.003),(x-w*.6,y+length,.003)],grasslight if i%3 else grassdark)
    for x in (-8,8):lines.add([(x,-30,.009),(x,70,.009)],white,.025)
    for y in (-10,20,50):lines.add([(-30,y,.012),(30,y,.012)],white,.024)
    # Three stepped stands surround the field. Each seat is geometry.
    standblue=EM('Q03 empty blue seats','#5b7395');concrete=EM('Q03 stand warm concrete','#c3bbb1');standshade=EM('Q03 stand shadow','#8b97a3')
    for side in (-1,1):
        for row in range(24):
            x=side*(21+row*.31);z=.6+row*.25
            b.box((x,27,z-.13),(.34,74,.27),concrete,standshade)
            for col in range(130):
                y=-9+col*.56
                if col%26 in (0,1,2):continue
                b.box((x-side*.02,y,z+.18),(.25,.45,.23),standblue)
        for y in range(-10,68,7):
            b.cylinder((side*20.7,y,0),(side*20.7,y,4.8),.045,p['steel'],8);lines.add([(side*20.7,y,1.2),(side*20.7,y+7,1.2)],p['steel'],.025)
            b.cylinder((side*28.3,y,6.5),(side*28.3,y,8.8),.025,p['steel'],8)
            b.poly([(side*28.3,y,8.8),(side*28.3+.65,y,8.76),(side*28.3+.65,y,8.44),(side*28.3,y,8.46)],p['cream_shade'] if y%2 else p['leaf'])
    # Independent gym layer: it appears behind the approach, while the
    # field-event reverse angle sees a grandstand instead.
    gym=H.empty('Q03.GymAndFloodlights',root);gb=Batch('Q03 distant gym geometry',coll,gym)
    wall=EM('Q03 far gym wall','#a5a7aa');gb.box((23,37,6),(24,.8,12),wall)
    gb.box((23,36.54,11.9),(26,.15,.22),p['steel']);gb.box((24,36.55,10.2),(20,.15,3.6),standshade)
    for x in (-13,8,23):
        gb.cylinder((x,33,0),(x,33,12.8),.065,p['steel'],10);gb.box((x,33,12.8),(2.1,.20,1.1),concrete)
        for k in range(8):gb.box((x-.9+k*.26,32.85,12.8),(.13,.05,.86),white)
    gb.finish()
    rear=H.empty('Q03.ReverseGrandstand',root);rb=Batch('Q03 reverse grandstand seats',coll,rear)
    for row in range(24):
        yy=22+row*.31;z=.6+row*.25;rb.box((0,yy,z-.13),(75,.34,.27),concrete,standshade)
        for col in range(142):
            xx=-37+col*.52
            if col%26 in (0,1,2):continue
            rb.box((xx,yy-.015,z+.16),(.43,.25,.23),standblue)
    for xx in range(-35,36,7):
        rb.cylinder((xx,21.7,0),(xx,21.7,4.8),.045,p['steel'],8)
        rb.cylinder((xx,29.3,6.4),(xx,29.3,8.7),.025,p['steel'],8)
        rb.poly([(xx,29.3,8.7),(xx+.7,29.3,8.65),(xx+.7,29.3,8.34),(xx,29.3,8.35)],p['cream_shade'])
    rb.finish()
    for i,(x,y) in enumerate([(-20,52),(-25,55),(-29,57),(24,53),(29,55),(34,57)]):_tree(b,p,x,y,6.4,1.15,903+i)
    blades=Batch('Q03 individual grass blade silhouettes',coll,root)
    for i in range(3600):
        x=rng.uniform(-12,12);y=rng.uniform(-10,18);height=rng.uniform(.012,.050);width=rng.uniform(.001,.003)
        blades.poly([(x-width,y,.006),(x+width,y,.006),(x+rng.uniform(-.007,.007),y+.004,height)],grasslight if i%2 else grassdark)
    blades.finish();b.finish();lines.finish()
    academy=H.empty('Q03.FrontAcademy',root,(0,48,0));ab=Batch('Q03 academy architecture',coll,academy);al=Lines('Q03 academy ink',coll,academy)
    ab.box((0,3.5,5.1),(36,7,10.2),p['brick'],p['brick_side'],p['brick_light'])
    for z in (.22,3.35,6.65,10.15):ab.box((0,-.12,z),(36.5,.3,.15),p['cream'])
    for x in (-17.7,-6.0,6.0,17.7):ab.box((x,-.16,5.1),(.4,.35,10.2),p['cream'])
    for z in (1.8,5.0,8.35):
        for x in [side*(7.3+j*2.3) for side in (-1,1) for j in range(5)]+[-4.5,-2.6,2.6,4.5]:_window(ab,al,p,x,-.20,z,1.15,1.9)
    ab.poly([(-18.4,-.4,10.2),(18.4,-.4,10.2),(16,3.5,12.6),(-16,3.5,12.6)],p['roof'])
    ab.poly([(-6.5,-.5,10.2),(0,-.5,13.5),(6.5,-.5,10.2)],p['cream']);ab.poly([(-5.8,-.54,10.4),(0,-.54,13.13),(5.8,-.54,10.4)],p['brick'])
    ab.cylinder((0,-.56,11.6),(0,-.66,11.6),.58,p['cream'],40);ab.cylinder((0,-.68,11.6),(0,-.70,11.6),.44,p['cream_shade'],40)
    ab.box((0,-.20,1.5),(3.4,.4,3.0),p['cream']);ab.box((0,-.43,1.45),(2.75,.08,2.7),p['blue']);ab.box((0,-.50,1.45),(.08,.08,2.75),p['cream'])
    for x in (-12,-7,7,12):ab.box((x,3.5,12.9),(.9,.9,1.8),p['brick_light']);ab.box((x,3.5,13.85),(1.1,1.1,.15),p['cream'])
    ab.finish();al.finish()
    track=H.empty('Q03.RedWetTrack',root);tb=Batch('Q03 track geometry',coll,track)
    markings=H.empty('Q03.RaceLaneMarkings',track);tl=Lines('Q03 track white markings',coll,markings)
    red=EM('Q03 wet red track','#973a36');redlight=EM('Q03 wet track streak','#bd6147')
    tb.box((0,18,.018),(11,100,.025),red)
    for x in [i*.95-4.75 for i in range(11)]:tl.add([(x,-32,.04),(x,68,.04)],white,.024)
    for y in (-1.4,1.0,5.0,10.0):tl.add([(-5.2,y,.044),(5.2,y,.044)],white,.035)
    for i in range(70):
        x=rng.uniform(-5,5);y=rng.uniform(-25,65);tb.poly([(x-.12,y,.043),(x+.08,y,.043),(x+.15,y+rng.uniform(1,5),.043),(x-.1,y+.8,.043)],redlight)
    tb.finish();tl.finish()
    reflection_markings=H.empty('Q03.ReflectionLaneMarkings',track);rl=Lines('Q03 broad puddle lane edges',coll,reflection_markings)
    for x in (-1.65,1.65):rl.add([(x,-32,.053),(x,68,.053)],white,.028)
    rl.finish()
    puddles=H.empty('Q03.RealReflections',track);water=EM('Q03 silver track puddle','#b9bec7','water',.025)
    pb=Batch('Q03 puddle surfaces',coll,puddles)
    for x,y,w,length in [(-.1,-2,2.8,6.5),(-3,8,.45,8),(2.6,2,.65,5),(-1,19,.75,9),(3.5,25,.65,8)]:
        pts=[]
        for j in range(36):
            a=j*math.tau/36;r=1+.07*math.sin(j*1.7);pts.append((x+w*math.cos(a)*r,y+length*math.sin(a)*r,.049))
        pb.poly(pts,water)
    pb.finish()
    return {'root':root,'academy':academy,'gym':gym,'rear_stand':rear,'track':track,'markings':markings,'reflection_markings':reflection_markings,'puddles':puddles,'sky':sky,'objects':_children(root)}


def add_summer_costume(rig,color='#eeeeea',tank=False):
    """Separate source exercise costume, toggled through native visibility."""
    root=H.empty(rig['root'].name+' summer body',rig['body']);cfg=rig['config'];sh=cfg['shoulder'];hip=cfg['hip']
    cloth=H.material(rig['root'].name+' summer cloth',color,'#9a9ca7');skin=rig['hands']['left'].children[0].data.materials[0]
    shape=[(-.21,sh-.02),(-.10,sh+.05),(-.055,sh-.04),(.055,sh-.04),(.10,sh+.05),(.21,sh-.02),(.205,hip-.04),(-.205,hip-.04)]
    H.profile(rig['root'].name+' summer shirt',shape,.30,cloth,root,0,.003)
    summer={'root':root,'arms':{},'legs':{},'shorts':{},'day_body':[o for o in rig['body'].children if o!=root and o!=rig['head_control'] and 'neck' not in o.name]}
    shorts_mat=H.material('Q03 exercise shorts','#5f665c','#3a454a')
    for label in ('left','right'):
        arm=H.tube(rig['root'].name+' bare exercise arm '+label,rig['root'],skin,(.059,.047,.032),.003)
        leg=H.tube(rig['root'].name+' bare exercise leg '+label,rig['root'],skin,(.073,.058,.037),.003)
        shorts=H.tube(rig['root'].name+' exercise shorts '+label,rig['root'],shorts_mat,(.095,.092,.087),.003)
        summer['arms'][label]=arm;summer['legs'][label]=leg;summer['shorts'][label]=shorts
        for entry in (arm,leg,shorts):rig['deform_meshes'] += [entry['object'],entry['ink']]
    rig['summer']=summer;set_summer_costume(rig,False);rig['objects']=_children(rig['root']);return summer


def set_summer_costume(rig,enabled):
    if 'summer' not in rig:return
    summer=rig['summer'];H.set_visible(summer['root'],enabled)
    for obj in summer['day_body']:H.set_visible(obj,not enabled)
    for label in ('left','right'):
        for family in ('arms','legs'):
            for key in ('object','ink'):H.set_visible(rig[family][label][key],not enabled)
        for family in ('arms','legs','shorts'):
            for key in ('object','ink'):H.set_visible(summer[family][label][key],enabled)
        if enabled:
            points=rig['joint_positions'][label];H.update_tube(summer['arms'][label],points['shoulder'],points['elbow'],points['wrist']);H.update_tube(summer['legs'][label],points['hip'],points['knee'],points['ankle']);R._follow_tube_segment(summer['shorts'][label],summer['legs'][label],.43)


def add_tall_exercise_costume(rig):
    cloth=H.material('Q03 Tall loose cream exercise pants','#e4dfca','#9c9b95');skin=H.material('Q03 Tall barefoot skin','#d6c6a7','#a89c9e');costume={'legs':{},'feet':{}}
    for label in ('left','right'):
        leg=H.tube('Q03 Tall cream exercise pant '+label,rig['root'],cloth,(.113,.110,.078),.0035);costume['legs'][label]=leg;rig['deform_meshes'] += [leg['object'],leg['ink']]
        foot=H.empty('Q03 Tall bare hanging foot '+label,rig['root']);ellipsoid('Q03 Tall bare instep '+label,(0,-.04,.06),(.066,.119,.055),skin,foot,.002)
        for i in range(5):ellipsoid('Q03 Tall small bare toe '+label+str(i),((i-2)*.024,-.145+abs(i-2)*.005,.043),(.014,.027,.019),skin,foot,.001,12,8)
        costume['feet'][label]=foot
    rig['exercise']=costume;set_tall_exercise_costume(rig,False);rig['objects']=_children(rig['root']);return costume


def set_tall_exercise_costume(rig,enabled):
    if 'exercise' not in rig:return
    for label in ('left','right'):
        for family in ('legs','shorts'):
            for key in ('object','ink'):H.set_visible(rig[family][label][key],not enabled)
        H.set_visible(rig['feet'][label],not enabled)
        leg=rig['exercise']['legs'][label]
        for key in ('object','ink'):H.set_visible(leg[key],enabled)
        H.set_visible(rig['exercise']['feet'][label],enabled)
        if enabled:
            points=rig['joint_positions'][label];H.update_tube(leg,points['hip'],points['knee'],points['ankle']);foot=rig['exercise']['feet'][label];foot.location=Vector(points['sole']);foot.rotation_euler.x=-.23
