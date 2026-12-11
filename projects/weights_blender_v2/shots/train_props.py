"""Editable railway event props and the source's tablet official.

All marks are mesh, curve or native font geometry. No image maps are loaded.
"""
from __future__ import annotations
import math,random
import bpy
from assets import rig_helpers as H
from assets.environment_helpers import Batch,Lines,material,empty,text
from assets.characters import build_passer,pose_passer

DIGITS={
 '0':['01110','11011','11011','11011','11011','11011','01110'],
 '1':['00110','01110','00110','00110','00110','00110','11111'],
 '2':['01110','11011','00011','00110','01100','11000','11111'],
 '3':['11110','00011','00011','01110','00011','00011','11110'],
 '4':['00011','00111','01111','11011','11111','00011','00011'],
 '5':['11111','11000','11000','11110','00011','00011','11110'],
 '6':['01110','11000','11000','11110','11011','11011','01110'],
 '7':['11111','00011','00110','00110','01100','01100','01100'],
 '8':['01110','11011','11011','01110','11011','11011','01110'],
 '9':['01110','11011','11011','01111','00011','00011','01110']}

def scoreboard(coll):
    root=empty('Native dot matrix wagon counter',coll)
    blue=material('Counter frame blue','#31588a');dark=material('Counter unlit panel','#17243a');led=material('Counter warm lamps','#ffedb0')
    b=Batch('Counter housing',coll,root)
    b.box((0,0,0),(6.5,.28,2.5),blue);b.box((0,-.16,0),(6.12,.05,2.16),dark)
    for x in (-3.05,3.05):b.box((x,0,-1.40),(.10,.14,.55),blue)
    for x in (-3.60,3.60):
        b.box((x,-.01,-.10),(.28,.30,1.35),dark)
        for z in (-.52,-.32,-.12,.08,.28,.48):b.box((x,-.18,z),(.23,.025,.018),blue)
    b.finish()
    dots=Batch('Counter wagon icon and baseline lamps',coll,root)
    def lamp(batch,x,z):
        batch.cylinder((x,-.202,z),(x,-.225,z),.025,led,8)
    # The train pictogram has a roof, paneled carriage and two round wheels.
    for row in range(22):
        for col in range(24):
            windows=5<=row<=11 and (5<=col<=8 or 13<=col<=16)
            wheels=any((col-cx)**2+(row-18.5)**2<8.5 for cx in (5.5,18.0))
            on=(row in (1,2) or 3<=row<=15 and 1<=col<=22 and not windows or row==16 and 3<=col<=20 or wheels)
            if on:lamp(dots,-2.50+col*.066,.83-row*.066)
    for col in range(75):lamp(dots,-2.55+col*.068,-.88)
    dots.finish();numbers={}
    for number in range(13):
        b=Batch(f'Counter numeral {number}',coll,root)
        string=str(number) if number else ''
        for ci,char in enumerate(string):
            glyph=DIGITS[char];origin=.27+ci*1.12
            for row,line in enumerate(glyph):
                for col,bit in enumerate(line):
                    if bit=='1':
                        for sy in range(3):
                            for sx in range(3):lamp(b,origin+(col*3+sx)*.066,.84-(row*3+sy)*.066)
        numbers[number]=b.finish()
    root.location=(-14,28,4.6)
    return {'root':root,'numbers':numbers}

def counter(board,value):
    for number,obj in board['numbers'].items():obj.hide_render=number!=value

def ranking(coll):
    root=empty('Source results board',coll)
    b=Batch('Results board gold frame and grid',coll,root)
    gold=material('Results board gold','#d7b850');paper=material('Results board aged yellow','#d6b253');ink=material('Results board black letters','#302824')
    b.box((0,0,0),(6.5,.16,3.45),gold);b.box((0,-.10,0),(6.15,.06,3.08),paper)
    for x in (-3.08,-1.35,-.32,3.08):b.box((x,-.15,0),(.025,.012,3.09),ink)
    for row in range(9):b.box((0,-.15,1.52-row*.38),(6.18,.012,.018),ink)
    for row in range(5):
        z=1.18-row*.38
        text('Results left '+str(row),'PULL' if row==0 else 'ANT',(-2.18,-.18,z),.30,ink,coll,root)
        text('Results centre '+str(row),'3' if row==0 else 'x',(-.83,-.18,z),.29,ink,coll,root)
        text('Results right '+str(row),'WAGONS' if row==0 else 'GIANT',(1.30,-.18,z),.30,ink,coll,root)
    b.finish();root.location=(0,2,3.2)
    for obj in root.children_recursive:
        if obj.type=='FONT':obj.data.offset=.007;obj.data.extrude=.001
    return root

def official(name='Wagon event official'):
    rig=build_passer(name)
    white=H.material(name+' white uniform','#dfdfd3','#aeb5bf')
    beige=H.material(name+' khaki trousers','#b2ad86','#797c6d')
    dark=H.material(name+' vest panels','#535b58','#343c40')
    shoe=H.material(name+' brown shoes','#695b52','#38333b')
    for obj in rig['objects']:
        if obj.type=='MESH' and obj.name.startswith(('Blue tracksuit jacket',name+' left jacket sleeve',name+' right jacket sleeve')):
            obj.data.materials[0]=white
        if obj.type=='MESH' and 'trouser leg' in obj.name and 'Ink' not in obj.name:obj.data.materials[0]=beige
        if obj.type=='MESH' and obj.name.startswith(('Cream shirt insert',)):obj.data.materials[0]=dark
        if 'piping' in obj.name:obj.hide_render=True
        if obj.name.startswith(('Passer swept brown hairstyle','Hair highlight','Passer round club badge','Badge orange','Badge blue','Badge fine')):obj.hide_render=True
    cap=H.material(name+' green cap','#47685e','#2e4a43')
    rig['green_cap']=[H.sphere(name+' soft green cap',(0,0,.135),(.121,.104,.047),cap,rig['head_control'],.002,28,16),
                      H.box(name+' cap visor',(0,-.106,.122),(.185,.085,.015),cap,rig['head_control'],.006,.002)]
    red=H.material(name+' harness official red cap','#913d50','#5f2b38')
    rig['red_cap']=[H.sphere(name+' alternate red cap',(0,0,.135),(.121,.104,.047),red,rig['head_control'],.002,28,16),
                    H.box(name+' alternate red visor',(0,-.106,.122),(.185,.085,.015),red,rig['head_control'],.006,.002)]
    for obj in rig['red_cap']:obj.hide_render=True
    H.stroke(name+' moustache',[(-.025,-.105,-.054),(0,-.111,-.049),(.025,-.105,-.054)],H.material(name+' moustache','#423e39'),rig['head_control'],.005)
    tablet=H.empty(name+' held tablet',rig['root'],(0,-.315,1.32))
    H.box(name+' tablet frame',(0,0,0),(.32,.035,.44),dark,tablet,.008,.003)
    H.box(name+' tablet paper',(0,-.025,0),(.285,.015,.393),white,tablet,.002,0)
    H.box(name+' tablet clip',(0,-.036,.205),(.12,.016,.045),dark,tablet,.002,.001)
    H.stroke(name+' approval oval',[(.09*math.cos(k*math.tau/28),-.039,-.025+.035*math.sin(k*math.tau/28)) for k in range(28)],cap,tablet,.005,True)
    for z in (.09,.065):H.stroke(name+' printed tablet line',[(-.105,-.039,z),(.105,-.039,z)],dark,tablet,.0015)
    rig['tablet']=tablet
    # The red-cap harness/award marshal wears a different uniform from the
    # green-cap tablet official. Keep separate native meshes and visibility,
    # so a material swap cannot leak across source shots or native replay.
    cream_uniform=H.material(name+' marshal cream uniform','#d4cbb5','#a6a395')
    blue_uniform=H.material(name+' marshal blue trousers','#36577c','#273d5c')
    rig['red_uniform']=[]
    sources=[obj for obj in rig['objects'] if obj.type=='MESH' and obj.name.startswith(('Blue tracksuit jacket','Cream shirt insert'))]
    sources += [rig[part][label]['object'] for part in ('arms','legs') for label in ('left','right')]
    deform_names={obj.name for obj in rig['deform_meshes']}
    for original in sources:
        copy=original.copy();copy.data=original.data.copy();copy.name=name+' marshal '+original.name
        for collection in original.users_collection:collection.objects.link(copy)
        copy.data.materials.clear();copy.data.materials.append(blue_uniform if 'trouser leg' in original.name else cream_uniform)
        copy.hide_render=True;rig['red_uniform'].append((original,copy))
        if original.name in deform_names:rig['deform_meshes'].append(copy)
    scarf=H.empty(name+' marshal neck scarf',rig['body'])
    H.profile(name+' red scarf tie',[(-.07,1.68),(.07,1.68),(.027,1.56),(.018,1.29),(-.018,1.29),(-.027,1.56)],.014,H.material(name+' scarf crimson','#8b3c4e'),scarf,.002,0).location.y=-.14
    H.set_visible(scarf,False);rig['red_scarf']=scarf
    rig['objects']=[rig['root'],*rig['root'].children_recursive]
    rig['base_visibility']={o.name:o.hide_render for o in rig['objects']}
    pose_official(rig,{})
    return rig

def pose_official(rig,pose):
    for obj in rig['objects']:
        obj.hide_render=rig['base_visibility'][obj.name];obj.hide_viewport=obj.hide_render
    H.set_visible(rig['red_scarf'],False)
    settings=dict(left_hand=(.16,-.31,1.25),right_hand=(-.16,-.31,1.25));settings.update(pose)
    pose_passer(rig,settings)
    H.set_visible(rig['cup'],False)
    if pose.get('costume')=='red':
        for obj in rig['green_cap']:obj.hide_render=True;obj.hide_viewport=True
        for obj in rig['red_cap']:obj.hide_render=False;obj.hide_viewport=False
        for original,variant in rig['red_uniform']:
            original.hide_render=True;original.hide_viewport=True;variant.hide_render=False;variant.hide_viewport=False
            if original in rig['deform_meshes']:
                for dst,src in zip(variant.data.vertices,original.data.vertices):dst.co=src.co
                variant.data.update()
        H.set_visible(rig['red_scarf'],True);H.set_visible(rig['tablet'],False)

def spectator(name,shirt_color,skin_color,shorts_color,headband=False,skirt=False):
    """A foreground spectator with articulated bare forearms and knees.

    Clothing is assigned to the corresponding tube rings, so the elbow and
    knee stay continuous during the source's hand-to-chest reaction.
    """
    rig=build_passer(name)
    shirt=H.material(name+' shirt',shirt_color)
    skin=H.material(name+' skin',skin_color)
    shorts=H.material(name+' shorts',shorts_color)
    for obj in rig['objects']:
        if obj.type=='MESH':
            for slot,mat in enumerate(list(obj.data.materials)):
                if mat and mat.name.startswith('Passer warm skin'):obj.data.materials[slot]=skin
            if obj.name.startswith(('Blue tracksuit jacket','Cream shirt insert')):obj.data.materials[0]=shirt
        if obj.name.startswith(('Jacket','Badge','Passer round club badge')) or 'piping' in obj.name:obj.hide_render=True
    for label in ('left','right'):
        for part,cloth,cut in [('arms',shirt,5),('legs',shorts,7)]:
            limb=rig[part][label];mesh=limb['object'].data
            mesh.materials.clear();mesh.materials.append(cloth);mesh.materials.append(skin)
            for face in mesh.polygons:
                face.material_index=1 if face.index//limb['around']>=cut else 0
    if headband:
        blue=H.material(name+' headband','#315482')
        H.stroke(name+' blue head band',[(.12*math.cos(i*math.tau/40),.10*math.sin(i*math.tau/40),.088) for i in range(40)],blue,rig['head_control'],.017,True)
    if skirt:
        hair=H.material(name+' dark long hair','#26394a')
        H.profile(name+' long back hair',[(-.12,.13),(.12,.13),(.14,-.31),(.07,-.35),(-.13,-.30)],.16,hair,rig['head_control'],.004,.002).location.y=.045
        H.profile(name+' pleated cream skirt',[(-.18,1.12),(.18,1.12),(.24,.65),(-.24,.65)],.24,shorts,rig['body'],.008,.003)
        for x in (-.12,-.04,.04,.12):H.stroke(name+' skirt pleat',[(x,-.13,1.09),(x*1.5,-.132,.68)],H.material(name+' skirt shadow','#bdb596'),rig['body'],.002)
        cap=H.material(name+' teal cap','#39796f')
        H.sphere(name+' teal cap crown',(0,0,.135),(.13,.11,.045),cap,rig['head_control'],.002,24,12)
    H.set_visible(rig['cup'],False)
    rig['objects']=[rig['root'],*rig['root'].children_recursive]
    rig['base_visibility']={obj.name:obj.hide_render for obj in rig['objects']}
    return rig

def pose_spectator(rig,pose):
    for obj in rig['objects']:
        obj.hide_render=rig['base_visibility'][obj.name];obj.hide_viewport=obj.hide_render
    settings=dict(left_hand=(.07,-.24,1.43),right_hand=(-.10,-.24,1.34))
    settings.update(pose);pose_passer(rig,settings)
    H.set_visible(rig['cup'],False)

def confetti(coll):
    root=empty('Source finishing confetti',coll);rng=random.Random(18400);pieces=[]
    colors=['#e4dfc7','#aa3142','#5581a9','#d1b465']
    for i in range(48):
        b=Batch('Confetti paper '+str(i),coll,root)
        b.box((0,0,0),(.045,.008,.10),material('Confetti '+str(i%4),colors[i%4]))
        obj=b.finish();pieces.append((obj,rng.uniform(-3,3),rng.uniform(-3,5),rng.uniform(1,6),rng.uniform(0,math.tau)))
    return root,pieces

def pose_confetti(context,frame):
    root,pieces=context
    for obj,x,y,z,phase in pieces:
        t=(frame-18352)/30
        obj.location=(x+.18*math.sin(t*1.7+phase),y-.4*t,z-((t*.5+phase)%4.5))
        obj.rotation_euler=(phase+t,phase+t*2,phase-t*.8)
