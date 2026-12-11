"""Native stage props for the train-result sequence; no raster artwork."""
from __future__ import annotations
import math
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.environment_helpers import Batch,Lines,material,empty,text

def cast_bronze(name,color,metallic=.7):
    mat=bpy.data.materials.new(name);mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links
    shader=n.get('Principled BSDF');shader.inputs['Base Color'].default_value=H.rgba(color)
    shader.inputs['Metallic'].default_value=metallic;shader.inputs['Roughness'].default_value=.50
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=130;noise.inputs['Detail'].default_value=2
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.006
    l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return mat

def horn(coll):
    root=empty('Stadium announcement horn',coll)
    grey=H.material('Speaker painted grey','#979c8b','#58645f')
    dark=H.material('Speaker dark interior','#37434c')
    H.stroke('Speaker pole',[(-.10,0,0),(.03,0,3.2)],grey,root,.035)
    dish=H.empty('Horn direction control',root,(0,-.12,2.80));dish.rotation_euler.x=math.pi/2
    verts=[];faces=[];rings=[(0,.09),(.10,.13),(.30,.27),(.43,.43)]
    for z,r in rings:
        verts.extend((r*math.cos(k*math.tau/48),r*math.sin(k*math.tau/48),z) for k in range(48))
    for j in range(3):
        for k in range(48):faces.append((j*48+k,j*48+(k+1)%48,(j+1)*48+(k+1)%48,(j+1)*48+k))
    H.mesh_object('Flared speaker shell',verts,faces,grey,dish)
    inner=H.mesh_object('Recessed dark horn',[(x*.95,y*.95,z+.004) for x,y,z in verts],faces,dark,dish)
    H.stroke('Speaker lip',[(.43*math.cos(k*math.tau/48),.43*math.sin(k*math.tau/48),.435) for k in range(48)],grey,dish,.018,True)
    H.sphere('Speaker centre cone',(0,0,.11),(.085,.085,.06),grey,dish,.002,24,12)
    H.sphere('Speaker rear cable housing',(0,.02,2.28),(.12,.06,.16),grey,root,.003,20,12)
    root.location=(-17.3,17,2.25)
    return root

def plaque(coll):
    root=empty('Five wagons historic relief',coll)
    green=cast_bronze('Plaque green bronze','#4d8b78',.48)
    edge=cast_bronze('Plaque worn bevel','#9db69b',.65)
    gold=cast_bronze('Plaque gold figure','#b5b77c',.44)
    shadow=H.material('Plaque deep engraved lines','#34534b')
    b=Batch('Plaque wall and surround',coll,root)
    brick=material('Plaque red brick','#80474f');joint=material('Plaque brick mortar','#91545d')
    b.box((0,.35,0),(16,.35,9),brick)
    for row in range(-16,17):
        z=row*.26;b.box((0,.15,z),(16,.012,.012),joint)
        for col in range(-12,13):b.box((col*.68+(row%2)*.34,.15,z+.13),(.012,.012,.26),joint)
    b.box((0,.04,0),(4.7,.18,3.6),material('Plaque stone frame','#b5afbe'))
    b.box((0,-.12,0),(4.15,.15,3.04),material('Plaque backing green','#406e61'))
    b.box((0,-.05,-1.65),(8,.8,.22),material('Plaque stone sill','#c2bdcb'))
    b.finish()
    H.box('Aged bronze panel',(0,-.22,0),(4,.08,2.92),green,root,.025,.006)
    for x in (-1.93,1.93):H.box('Plaque raised side',(x,-.28,0),(.025,.04,2.80),edge,root,.006,0)
    for z in (-1.40,1.40):H.box('Plaque raised rail',(0,-.28,z),(3.88,.04,.025),edge,root,.006,0)
    for line,z,size in [('THE PULL',1.13,.26),('5 WAGONS',.83,.38)]:
        t=text('Plaque '+line,line,(0,-.31,z),size,gold,coll,root);t.data.extrude=.012;t.data.bevel_depth=.003
    figure=H.empty('Historic weighted master relief',root,(0,-.32,-1.12))
    figure.scale.z=1.10
    H.profile('Bronze kimono',[(-.24,1.08),(-.12,1.23),(.12,1.23),(.24,1.08),(.22,.69),(.10,.55),(-.10,.55),(-.22,.69)],.075,gold,figure,.009,.005)
    H.sphere('Bronze face',(0,-.015,1.42),(.175,.073,.18),gold,figure,.003,32,20)
    H.sphere('Bronze top knot',(0,0,1.62),(.048,.045,.054),gold,figure,.002,20,12)
    H.stroke('Bronze swept hair',[(-.17,-.005,1.43),(-.15,-.025,1.55),(0,-.045,1.61),(.15,-.025,1.55),(.17,-.005,1.43)],gold,figure,.034)
    for side in (-1,1):
        H.sphere('Bronze old cheek',(side*.105,-.072,1.38),(.060,.033,.041),gold,figure,0,22,14)
        H.sphere('Bronze hair curl',(side*.168,-.01,1.45),(.027,.036,.063),gold,figure,0,22,14)
    H.sphere('Bronze nose',(0,-.09,1.41),(.025,.029,.035),gold,figure,.001,20,12)
    for side in (-1,1):
        H.stroke('Bronze brow',[(side*.03,-.096,1.48),(side*.07,-.096,1.50),(side*.12,-.074,1.47)],edge,figure,.018)
        H.sphere('Bronze eye',(side*.065,-.096,1.455),(.018,.009,.012),shadow,figure,0,16,8)
        H.stroke('Bronze moustache',[(0,-.110,1.38),(side*.075,-.10,1.36),(side*.115,-.070,1.39)],edge,figure,.018)
        H.stroke('Bronze kimono lapel',[(side*.105,-.073,1.22),(side*.025,-.079,.90),(side*.04,-.081,.69)],edge,figure,.014)
        H.profile('Bronze trouser pleats',[(side*.02,.66),(side*.15,.66),(side*.14,.15),(side*.075,.10),(side*.025,.20)],.07,gold,figure,.006,.003)
        H.stroke('Bronze trouser seam',[(side*.09,-.06,.64),(side*.075,-.06,.35),(side*.095,-.06,.16)],edge,figure,.012)
        H.profile('Bronze trouser gathered volume',[(side*.03,.67),(side*.15,.66),(side*.17,.50),(side*.15,.29),(side*.11,.15),(side*.06,.15),(side*.03,.32)],.085,gold,figure,.016,0)
        H.sphere('Bronze baggy trouser casting',(side*.105,-.005,.43),(.095,.062,.28),gold,figure,0,26,18)
        for dx in (.04,.10,.15):
            H.stroke('Bronze cloth leg fold',[(side*dx,-.060,.63),(side*(dx+.005),-.070,.40),(side*.10,-.064,.19)],edge,figure,.009)
        H.box('Bronze ankle cuff',(side*.10,-.04,.13),(.14,.11,.10),edge,figure,.014,.003)
        H.box('Bronze shoe',(side*.11,-.06,.045),(.16,.16,.065),gold,figure,.016,.003)
        H.profile('Bronze short sleeve',[(side*.16,1.17),(side*.26,1.10),(side*.30,.93),(side*.20,.90)],.085,gold,figure,.008,.003)
        H.stroke('Bronze short sleeve seam',[(side*.20,-.055,1.12),(side*.24,-.065,1.00),(side*.28,-.065,.93)],edge,figure,.009)
        H.stroke('Bronze forearm',[(side*.25,-.01,.92),(side*.25,-.01,.65)],gold,figure,.035)
        H.box('Bronze wrist weight',(side*.25,-.025,.70),(.13,.12,.10),edge,figure,.01,.003)
        H.sphere('Bronze hand',(side*.25,-.015,.60),(.043,.04,.056),gold,figure,.002,16,12)
    H.box('Bronze waist belt',(0,-.065,.74),(.39,.025,.07),edge,figure,.006,0)
    for side in (-1,1):
        H.stroke('Bronze kimono central fold',[(side*.045,-.065,1.15),(side*.07,-.073,.99),(side*.11,-.073,.80)],edge,figure,.009)
    # Five relief wagons, with native ribs, braces and wheels.
    for x in (-1.55,-.90,-.25,.40,1.05):
        H.box('Relief wagon body',(x+.24,-.30,-1.00),(.61,.10,.38),green,root,.018,.003)
        outline=H.stroke('Relief wagon outline',[(x,-.37,-1.2),(x,-.37,-.78),(x+.61,-.37,-.78),(x+.61,-.37,-1.2),(x,-.37,-1.2)],edge,root,.012)
        for point in outline.data.splines[0].bezier_points:point.handle_left_type='VECTOR';point.handle_right_type='VECTOR'
        for dx in (.10,.20,.40,.50):H.stroke('Relief wagon rib',[(x+dx,-.365,-1.17),(x+dx,-.365,-.81)],edge,root,.009)
        H.stroke('Relief wagon diagonal',[(x+.22,-.37,-1.17),(x+.41,-.37,-.81)],edge,root,.010)
        for dx in (.08,.54):H.sphere('Relief wagon wheel',(x+dx,-.33,-1.26),(.055,.035,.055),edge,root,.002,18,10)
    # Physical relief uses raking light and bevel shadows rather than flat
    # cartoon emission. Ink shells are hidden for this metal insert.
    for obj in root.children_recursive:
        if obj.name.endswith(' ink') or ' ink.' in obj.name:obj.hide_render=True
    light=bpy.data.lights.new('Plaque raking area light','AREA');light.energy=360;light.shape='DISK';light.size=3.0
    lamp=bpy.data.objects.new('Plaque raking area light',light);coll.objects.link(lamp);lamp.parent=root;lamp.location=(-3,-4,4)
    lamp.rotation_euler=(Vector((0,0,0))-lamp.location).to_track_quat('-Z','Y').to_euler()
    root.location=(0,0,8.0)
    return root

def pigeon(coll):
    root=empty('Pigeon walking along historic plaque',coll)
    body=H.material('Pigeon pale blue','#a6adce','#6c7695');wing=H.material('Pigeon wing cream','#c4c3d4','#9699b4')
    purple=H.material('Pigeon neck violet','#b39bba','#7a708c');ink=H.material('Pigeon feather dark','#4f5c73')
    H.sphere('Pigeon body',(0,0,.18),(.22,.105,.13),body,root,.004,24,16)
    head=H.empty('Pigeon head bob',root,(.16,0,.32))
    H.sphere('Pigeon neck',(0,0,-.08),(.075,.075,.11),purple,head,.002,20,14)
    H.sphere('Pigeon round head',(.01,0,.01),(.080,.070,.083),body,head,.003,24,16)
    H.profile('Pigeon beak',[(.07,.025),(.13,.002),(.07,-.015)],.04,ink,head,.002,0).location.y=-.005
    H.sphere('Pigeon eye',(.035,-.065,.024),(.014,.009,.014),H.material('Pigeon eye coral','#c07f76'),head,0,16,8)
    H.sphere('Pigeon pupil',(.038,-.074,.024),(.006,.003,.007),ink,head,0,12,8)
    H.profile('Pigeon folded wing',[(-.18,.18),(-.08,.28),(.07,.24),(.14,.11),(-.06,.10)],.028,wing,root,.006,.003).location.y=-.10
    for x in (-.12,-.04):H.stroke('Pigeon dark feather stripe',[(x,-.12,.22),(x+.06,-.12,.12)],ink,root,.014)
    H.profile('Pigeon long tail',[(-.15,.19),(-.38,.12),(-.36,.08),(-.12,.09)],.045,wing,root,.003,.002)
    feet=[]
    for side in (-1,1):
        foot=H.empty('Pigeon articulated foot',root,(side*.06,0,.06));feet.append(foot)
        pink=H.material('Pigeon toes','#bb7b88')
        for dy in (-.05,0,.05):H.stroke('Pigeon toe',[(0,0,0),(.07,dy,-.045)],pink,foot,.006)
    root.location=(.80,-.40,6.48)
    return {'root':root,'head':head,'feet':feet}

def build(coll):
    speaker=horn(coll);panel=plaque(coll);bird=pigeon(coll)
    return {'speaker':speaker,'plaque':panel,'bird':bird,'roots':[speaker,panel,bird['root']]}
