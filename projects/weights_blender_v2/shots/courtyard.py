"""C05: source-conformed cottage arrival, gesture and conversation.

Source [3326,4530), 23 shots. Every prop, actor and effect is native Blender
geometry. The source video is a reference and is never loaded as a texture.
Technical coverage is distinct from visual approval.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector,Matrix,Euler
from assets.environments import build_cottage_courtyard,_sky
from assets.environment_helpers import Batch,Lines,material as env_material,collection,empty as env_empty,camera,look_at,rgb
from assets.characters import build_hero,pose_hero,build_cuff,bake_pose,finalize_bake,_children,_face_y,mats
from assets.rivals import build_mentor,pose_mentor,build_dog,pose_dog,_hand,hand_pose
from assets.rig_helpers import material,empty,box,sphere,stroke,patch,ellipse,profile,set_visible,tube,update_tube

FPS=30
SUPPORTED_RANGES=((3326,4530),)
CUTS=(3326,3358,3426,3450,3476,3576,3619,3664,3707,3758,4030,4047,4076,4107,4137,4163,4173,4184,4209,4284,4378,4463,4524,4530)
LABELS=('stairs_detail_a','stairs_back','stairs_detail_b','court_establish','porch_reveal',
        'book_insert','cuff_row','mentor_gesture','mentor_flick','ground_recovery',
        'seed_approach','finger_catch','seed_reaction','jar_drop','sit_wide','two_close',
        'mentor_close','mentor_push','hero_reply','porch_side','two_medium','hero_close','two_return')
CONFORM={'source_start_frame':3326,'source_end_exclusive':4530,'fps':30,'cuts':list(CUTS[1:-1]),
         'shots':[{'label':s,'start':a,'end_exclusive':b} for s,a,b in zip(LABELS,CUTS,CUTS[1:])],
         'notes':'All adjacent cut pairs inspected. F3477 is continuation of the roof tilt, not a cut. Final shot continues beyond this owned range. First cut verified at F3326 against F3325/F3326/F3329/F3330/F3331; the stairs motion preserves its original absolute-time phase.'}

def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def mix(a,b,t):return a+(b-a)*t
def vecmix(a,b,t):return tuple(Vector(a).lerp(Vector(b),t))
def shot_index(f):return next(i for i in range(len(LABELS)) if CUTS[i]<=f<CUTS[i+1])
def _visible(root,on):set_visible(root,bool(on))


def _cutaway_facade(env,region='facade'):
    """A physical film-set wall can be removed for the reverse interiors.

    Split the existing native mesh faces/curve splines once. No camera-space
    image is introduced; the ordinary exterior uses the complete wall.
    """
    result=[]
    def is_front(points):
        if region=='well':return bool(points) and max(p.z for p in points)>.04 and all(-6.4<p.x<-2.9 and -2.05<p.y<.4 and -.01<p.z<3.8 for p in points)
        return bool(points) and max(p.z for p in points)>.71 and all(-8.3<p.x<3.4 and 7.10<p.y<8.40 and -.01<p.z<4.35 for p in points)
    for obj in list(env['collection'].objects):
        if obj.type=='MESH' and (obj.name.startswith('ENV.Cottage.Structures') or (region=='books' and obj.name.startswith('C05.Removable.facade'))):
            keep=[];take=[]
            for face in obj.data.polygons:
                pts=[obj.data.vertices[i].co.copy() for i in face.vertices]
                selected=obj.data.materials[face.material_index].name.startswith('ENV.CottageBook') if region=='books' else is_front(pts)
                (take if selected else keep).append((pts,face.material_index,face.use_smooth))
            for name,faces in ((obj.name,keep),('C05.Removable.'+region,take)):
                verts=[];polys=[]
                for pts,_,_ in faces:
                    n=len(verts);verts.extend(pts);polys.append(tuple(range(n,n+len(pts))))
                data=bpy.data.meshes.new(name+'.Geometry');data.from_pydata(verts,[],polys);data.update()
                for mat in obj.data.materials:data.materials.append(mat)
                for p,(_,mi,sm) in zip(data.polygons,faces):p.material_index=mi;p.use_smooth=sm
                if name==obj.name:old=obj.data;obj.data=data
                else:
                    new=bpy.data.objects.new(name,data);env['collection'].objects.link(new);new.parent=obj.parent;result.append(new)
        elif obj.type=='CURVE' and obj.name.startswith('ENV.Cottage.Ink') and region!='books':
            selected=[s for s in obj.data.splines if is_front([Vector(p.co[:3]) for p in s.points])]
            if not selected:continue
            data=bpy.data.curves.new('C05.RemovableInk.'+region,'CURVE');data.dimensions='3D';data.bevel_depth=obj.data.bevel_depth;data.bevel_resolution=0
            for s in selected:
                n=data.splines.new('POLY');n.points.add(len(s.points)-1)
                for dst,src in zip(n.points,s.points):dst.co=src.co
                n.use_cyclic_u=s.use_cyclic_u
            for s in selected:obj.data.splines.remove(s)
            for mat in obj.data.materials:data.materials.append(mat)
            new=bpy.data.objects.new(data.name,data);env['collection'].objects.link(new);new.parent=obj.parent;result.append(new)
    return result


def _reverse_landscape(env):
    coll=env['collection'];root=env['root'];b=Batch('C05.SunsetBambooLandscape',coll,root);lines=Lines('C05.SunsetBambooInk',coll,root)
    rng=random.Random(3619);bamboo=[env_material('ReverseBamboo'+str(i),c) for i,c in enumerate(('#6f715d','#94916c','#b0a384','#777269'))]
    leaf=[env_material('ReverseLeaves'+str(i),c) for i,c in enumerate(('#a4a174','#777e58','#bbb18c'))]
    node=env_material('ReverseBambooJoint','#b6b291');ink=env_material('ReverseBambooFineInk','#67615d')
    for i in range(210):
        x=rng.uniform(-19,-5.0);y=rng.uniform(-24,-4.2);h=rng.uniform(7.5,16);r=rng.uniform(.032,.075);lean=rng.uniform(-1.8,1.8)
        b.cylinder((x,y,0),(x+lean,y+.25,h),r,bamboo[i%4],7)
        lines.add([(x-r,y-.03,0),(x+lean-r,y+.22,h)],ink,.006)
        for k in range(1,int(h/.63)):
            z=k*.63;xx=x+lean*z/h;yy=y+.25*z/h
            b.cylinder((xx,yy,z-.025),(xx,yy,z+.025),r*1.17,node,7)
            if k%3:continue
            side=-1 if (i+k)%2 else 1
            lines.add([(xx,yy,z),(xx+side*.48,yy-.08,z+.25),(xx+side*.95,yy-.10,z+.38)],ink,.005)
            for j in range(8):
                px=xx+side*(.12+j*.105);zz=z+.08+j*.035;s=1 if j%2 else -1
                b.poly([(px,yy-.11,zz),(px+side*.075,yy-.12,zz+s*.16),(px+side*.20,yy-.12,zz+s*.32),(px+side*.12,yy-.11,zz+s*.06)],leaf[(i+j)%3])
    cloud_mats=[env_material('C05.SunsetCloud'+str(i),c) for i,c in enumerate(('#d6a5a8','#bd8fa6','#e8b696','#d4a0a0','#f0c6a2'))]
    for i in range(22):
        x=rng.uniform(-28,30);z=rng.uniform(3,22);w=rng.uniform(4,14);h=rng.uniform(.35,1.2)
        pts=[]
        for j in range(30):
            u=j/29;xx=x-w+u*w*2;zz=z+h*(math.sin(math.pi*u)**.7)+.12*math.sin(j*.8+i)
            pts.append((xx,-38.0-i*.03,zz))
        for j in range(29,-1,-1):
            u=j/29;pts.append((x-w+u*w*2,-38.0-i*.03,z-h*.35*math.sin(math.pi*u)+.05*math.sin(j)))
        b.poly(pts,cloud_mats[i%5])
    for layer,col in enumerate(('#ba98aa','#b6a1a8','#a9a3a1')):
        pts=[(-60,-34+layer*.1,-.1)]
        for i in range(41):pts.append((-60+i*3,-34+layer*.1,.7+layer*.2+.5*math.sin(i*.53+layer)+.17*math.sin(i*1.51)))
        pts.append((60,-34+layer*.1,-.1));b.poly(pts,env_material('C05.FarSunsetHill'+str(layer),col))
    for i in range(95):
        x=-30+i*.63;h=rng.uniform(.22,.45)
        b.poly([(x,-13.4,.0),(x+.59,-13.4,.0),(x+.63,-13.4,h*.65),(x+.44,-13.4,h),(x+.12,-13.4,h*.94)],env_material('C05.DistantBoundaryStone','#8b7b8c'))
    objects=[b.finish(),*lines.finish()];return objects


def _path_set():
    coll=collection('C05.BambooPath');root=env_empty('C05.PathRoot',coll)
    b=Batch('C05.AuthoredStoneStairs',coll,root);lines=Lines('C05.StairAndBambooInk',coll,root)
    top=env_material('StairWarmStone','#a48b79');side=env_material('StairPurpleRisers','#78667e')
    edge=env_material('StairEdge','#5c516d');moss=env_material('StairMoss','#92925f');light=env_material('StairMossLight','#a7a06b')
    soil=env_material('BambooPathSoil','#a28e68');b.box((0,13,-.15),(22,48,.3),soil)
    rng=random.Random(333041)
    for i in range(56):
        y=-1.3+i*.65;z=i*.18
        b.box((0,y+.325,z-.10),(4.7,.65,.20),side,side,top)
        lines.add([(-2.35,y,z),(2.35,y,z)],edge,.016)
        for j in range(8):
            x=-2.3+j*.59+((i%2)*.17)
            if x<2.3:lines.add([(x,y,z+.004),(x+.04,y+.64,z+.004)],edge,.009)
        for j in range(4):
            x=rng.uniform(-2.2,2.2);w=rng.uniform(.2,.65)
            b.poly([(x-w,y+.02,z+.005),(x+w*.4,y+.04,z+.005),(x+w,y+.43,z+.005),(x+w*.3,y+.61,z+.005),(x-w*.7,y+.48,z+.005)],moss if j%2 else light)
        for sx in (-1,1):
            b.box((sx*2.53,y+.32,z+.18),(.35,.67,.52),side,top)
            lines.add([(sx*2.7,y,z+.44),(sx*2.35,y,z+.44),(sx*2.35,y+.65,z+.44)],edge,.012)
            b.box((sx*5.3,y+.32,z-.1),(5.2,.68,.36),soil)
    stalk=[env_material('PathBamboo'+str(i),c) for i,c in enumerate(('#5f6657','#7e8463','#9e9b73','#b4a583','#615f62'))]
    leaf=[env_material('PathLeaf'+str(i),c) for i,c in enumerate(('#7d875c','#a5a579','#c1b58a'))]
    joint=env_material('PathBambooJoint','#b1ac8f')
    for i in range(290):
        s=-1 if i%2 else 1;x=s*rng.uniform(2.9,9);y=rng.uniform(-4,37);ground=max(0,(y+1.3)/.65*.18)
        h=rng.uniform(11,19);r=rng.uniform(.04,.10);bend=rng.uniform(-.9,.9)
        b.cylinder((x,y,ground),(x+bend,y,ground+h),r,stalk[i%5],7)
        for k in range(1,int(h/.64)):
            zz=ground+k*.64;xx=x+bend*k*.64/h
            b.cylinder((xx,y,zz-.022),(xx,y,zz+.022),r*1.15,joint,7)
            if k%4:continue
            sign=-1 if (i+k)%2 else 1
            lines.add([(xx,y,zz),(xx+sign*.28,y-.1,zz+.17),(xx+sign*.75,y-.12,zz+.29)],stalk[i%5],.008)
            for q in range(6):
                px=xx+sign*(.13+q*.11);pz=zz+.03+q*.045;flip=1 if q%2 else -1
                b.poly([(px,y-.15,pz),(px+sign*.06,y-.17,pz+flip*.17),(px+sign*.18,y-.17,pz+flip*.27),(px+sign*.12,y-.16,pz+flip*.04)],leaf[(i+q)%3])
    b.finish();lines.finish();_sky(coll,root,('#edbfa3','#b58eac'))
    return {'collection':coll,'root':root,'objects':list(coll.objects)}


def _hero_expressions(rig):
    head=rig['head_control'];m=mats();alt={}
    for mode in ('open','angry'):
        root=empty('C05.HeroEyes.'+mode,head);alt[mode]=root
        for side in (-1,1):
            x=side*.112;y=_face_y(x,.025)-.015
            if mode=='open':
                ellipse('C05.OpenEye',x,y,.025,.026,.039,m['ink'],root)
                ellipse('C05.EyeGlint',x-.006,y-.003,.039,.007,.010,m['skin_flat'],root)
            else:
                patch('C05.AngryEye',[(x-.035,y,.04-side*.018),(x+.035,y,.04+side*.018),(x+.024,y,-.015),(x-.014,y,-.012)],m['ink'],root)
        _visible(root,False)
    for mode in ('smile','frown'):
        root=empty('C05.HeroMouth.'+mode,head);alt[mode]=root
        points=[]
        for j in range(9):
            x=-.037+j*.074/8;z=-.072+(-.026 if mode=='smile' else .023)*(1-(x/.037)**2)
            points.append((x,_face_y(x,z)-.024,z))
        stroke('C05.MouthCurve',points,m['ink'],root,.0055);_visible(root,False)
    brow_roots=[]
    for side in (-1,1):
        x=side*.112;root=empty('C05.HeroBrow',head,(x,0,.115))
        stroke('C05.BrowLine',[(-.034,_face_y(x,.115)-.018,0),(0,_face_y(x,.12)-.019,.006),(.034,_face_y(x,.115)-.018,.001)],m['ink'],root,.006)
        brow_roots.append(root)
    old_brows=[o for o in head.children if o.name.startswith('Tired eyebrow')]
    for o in old_brows:o.hide_render=True
    rig['court_face']=alt;rig['court_brows']=brow_roots;rig['court_old_brows']=old_brows
    rig['court_sweat']=[o for o in head.children if o.name.startswith('Sweat drop')]
    rig['court_cheeks']=[o for o in head.children if o.name.startswith('Pink cheek')]
    smudge=empty('C05.HeroCheekSmudge',head);alt['smudge']=smudge
    rng=random.Random(4400)
    for i in range(10):
        x=-.12+rng.uniform(-.035,.035);z=-.086+rng.uniform(-.018,.018)
        stroke('C05.DustSmear',[(x-.018,_face_y(x,z)-.012,z),(x+.016,_face_y(x,z)-.012,z+rng.uniform(-.005,.005))],material('C05.DustOnSkin','#cac6d0'),smudge,.0025)
    # Articulated hands preserve the hero's native white/lavender materials.
    rig['court_hands']={}
    for label in ('left','right'):
        _visible(rig['hands'][label],False)
        rig['court_hands'][label]=_hand(rig['root'],'C05.Hero.'+label+' articulated hand',m['skin'],.70)


def _expression(rig,eyes='tired',mouth='closed',brow=0,blink=0):
    f=rig['features'];alt=rig['court_face']
    for key,root in alt.items():_visible(root,False)
    _visible(f['eyes'],eyes=='tired')
    if eyes in ('open','angry'):
        _visible(alt[eyes],True);alt[eyes].scale.z=max(.04,1-blink)
    if mouth in ('smile','frown'):
        for name in ('mouth','clenched_mouth','closed_mouth'):_visible(f[name],False)
        _visible(alt[mouth],True)
    else:
        _visible(f['mouth'],mouth=='O');_visible(f['clenched_mouth'],mouth=='clenched');_visible(f['closed_mouth'],mouth=='closed')
    for side,o in zip((-1,1),rig['court_brows']):o.rotation_euler.y=side*brow
    for o in rig['court_old_brows']:o.hide_render=True


def _hero_hands(rig,pose):
    for label,hand in rig['court_hands'].items():
        old=rig['hands'][label];hand['root'].location=old.location
        hand['root'].rotation_euler=old.rotation_euler
        hand['root'].rotation_euler.z+=pose.get(label+'_wrist_roll',0)
        hand_pose(hand,pose.get(label+'_hand_mode',pose.get('hand_mode','relaxed')))
        _visible(old,False)


def _bag(parent,name):
    root=empty(name,parent);cream=material('C05.BagCanvas','#d9c6a1','#b19f85');blue=material('C05.BagBinding','#4d586e','#30384f');ink=material('C05.BagInk','#272539')
    box(name+' canvas',(0,0,0),(.35,.15,.45),cream,root,.035,.004)
    box(name+' base binding',(0,-.002,-.201),(.36,.16,.055),blue,root,.012,.003)
    stroke(name+' top seam',[(-.16,-.08,.16),(0,-.087,.148),(.16,-.08,.16)],blue,root,.008)
    stroke(name+' handle',[(-.10,0,.2),(-.075,0,.32),(.075,0,.32),(.10,0,.2)],blue,root,.014)
    shield=[(-.096,-.081,.09),(0,-.086,.15),(.096,-.081,.09),(.08,-.086,-.10),(0,-.087,-.16),(-.08,-.086,-.10)]
    patch(name+' white crest',shield,material('C05.CrestPaper','#eee5d7'),root,.003)
    stroke(name+' M',[(-.055,-.091,.026),(-.055,-.091,.092),(0,-.094,.051),(.055,-.091,.092),(.055,-.091,.026)],ink,root,.004)
    stroke(name+' I',[(0,-.096,.015),(0,-.096,-.065)],blue,root,.005)
    red=material('C05.CrestRed','#b55b46')
    for side in (-1,1):stroke(name+' crest chevron',[(side*.053,-.096,.008),(side*.025,-.096,-.024),(side*.053,-.096,-.064)],red,root,.004)
    stroke(name+' O',[(.026*math.cos(j*math.tau/16),-.094,-.108+.028*math.sin(j*math.tau/16)) for j in range(16)],ink,root,.004,True)
    return root


def _lathe(name,coll,parent,levels,mat,inside=None):
    b=Batch(name,coll,parent);n=36
    for (z0,r0),(z1,r1) in zip(levels,levels[1:]):
        for j in range(n):
            a=j*math.tau/n;c=(j+1)*math.tau/n
            b.poly([(r0*math.cos(a),r0*math.sin(a),z0),(r0*math.cos(c),r0*math.sin(c),z0),(r1*math.cos(c),r1*math.sin(c),z1),(r1*math.cos(a),r1*math.sin(a),z1)],mat)
    if inside:
        z,r=levels[-1];b.poly([(r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n),z-.055) for j in range(n)],inside)
    return b.finish()


def _props(env,hero):
    coll=collection('C05.Props');root=env_empty('C05.PropsRoot',coll);b=Batch('C05.PorchInterior',coll,root);lines=Lines('C05.PorchGrain',coll,root)
    wood=env_material('CourtPropWood','#84594e');dark=env_material('CourtPropWoodShade','#4c3547');paper=env_material('CourtPropPaper','#d9c4a1');blue=env_material('CourtBookBlue','#53658f')
    plaster=env_material('C05.InteriorPlaster','#b49aa6')
    b.box((-2.10,10.80,2.10),(3.35,.10,2.95),plaster)
    for x in (-3.72,-.48):b.box((x,10.72,2.10),(.10,.12,3.0),dark)
    for z in (.72,3.58):b.box((-2.10,10.72,z),(3.40,.12,.09),dark)
    for i in range(17):b.box((-2.10,8.15+i*.16,.662),(3.35,.152,.055),wood,dark)
    for x,z in ((-3.1,1.4),(-1.2,2.6),(-3.5,2.9)):
        lines.add([(x,10.735,z),(x+.05,10.735,z-.15),(x+.13,10.735,z-.18),(x+.19,10.735,z-.30)],dark,.004)
    # Interior shelf, bowls, hearth and woven mat retain real volumes.
    b.box((-2.1,10.45,1.75),(1.6,.26,.09),wood,dark)
    for x in (-2.6,-2.1,-1.7):
        b.cylinder((x,10.36,1.80),(x,10.36,1.88),.09,paper,14)
        b.cylinder((x,10.36,1.882),(x,10.36,1.887),.07,dark,14)
    for x in (-2.55,-2.28,-1.97):lines.add([(x,10.42,2.73),(x,10.4,2.36),(x-.07,10.35,2.20),(x+.07,10.35,2.20),(x,10.4,2.36)],dark,.018)
    rng=random.Random(3599)
    for i in range(105):
        x=rng.uniform(-3.7,-.5);y=rng.uniform(8.16,10.75);length=rng.uniform(.02,.18)
        lines.add([(x,y,.692),(x+length*.4,y+.012,.692),(x+length,y,.692)],env_material('C05.FloorFineGrain','#986e5d'),.0013)
    b.box((-2.835,8.985,.86),(.55,.45,.34),wood,wood)
    cup=env_empty('C05.TeaBowl',coll,root);cup.location=(-2.87,8.95,1.015)
    _lathe('C05.FlaredTeaBowl',coll,cup,[(0,.037),(.07,.077)],paper,dark)
    hearth=env_empty('C05.InteriorHearth',coll,root);hearth.location=(-3.51,10.14,.70);hearth.scale=(1.2,)*3;hearth.rotation_euler.z=1.20
    _lathe('C05.HearthDome',coll,hearth,[(0,.43),(.13,.45),(.48,.36),(.66,.19),(.69,.13)],env_material('CourtHearthClay','#a77d61'))
    fire=Batch('C05.HearthMouthAndKettle',coll,hearth)
    fire.poly([(-.13,-.466,.02),(.19,-.466,.02),(.15,-.466,.26),(-.10,-.466,.26)],env_material('C05.HearthMouth','#75555d'))
    fire.poly([(-.115,-.471,.028),(.177,-.471,.028),(.144,-.471,.125),(-.080,-.471,.125)],env_material('CourtHearthGlow','#df7e9d'))
    fire.finish();hearthlines=Lines('C05.HearthSeams',coll,hearth)
    for a in (0,.8,1.6,2.4,3.2,4.0,4.8,5.6):hearthlines.add([(r*math.cos(a),r*math.sin(a)-.002,z) for z,r in ((0,.431),(.13,.451),(.48,.361),(.66,.191))],dark,.0018)
    for z,r in ((.13,.453),(.47,.365)):hearthlines.add([(r*math.cos(j*math.tau/36),r*math.sin(j*math.tau/36),z) for j in range(37)],dark,.0016)
    kettle=env_empty('C05.HearthKettle',coll,hearth);kettle.location=(0,0,.69)
    _lathe('C05.KettleBody',coll,kettle,[(0,.14),(.04,.17),(.17,.14),(.19,.08)],wood,dark)
    kettlelines=Lines('C05.KettleHandle',coll,kettle);kettlelines.add([(-.12,0,.14),(-.10,0,.35),(.09,0,.35),(.13,0,.14)],dark,.012);kettlelines.finish()
    spout=Batch('C05.KettleSpout',coll,kettle);spout.cylinder((.13,0,.06),(.25,0,.19),.026,wood,8);spout.finish();hearthlines.finish()
    b.finish();lines.finish()
    book=empty('C05.FallingBlueBook');book.location=(-2.046,10.196,.705);book.scale=(1.6,)*3
    cover=material('C05.BookCover','#626a9d');pages=material('C05.BookPages','#c7987c')
    box('Book blue lower cover',(0,0,0),(.72,.48,.018),cover,book,.002,.001)
    box('Book aged exposed page block',(0,0,.025),(.69,.455,.030),pages,book,.001,.001)
    box('Book blue bound spine',(.353,0,.060),(.014,.48,.130),cover,book,.001,.001)
    edges=Lines('C05.BookStraightEdges',coll,book)
    for name,points,mat in (('Book raised rear blue cover',[(-.36,-.015,.085),(.36,-.015,.085),(.36,.24,.125),(-.36,.24,.125)],cover),('Book yellow title panel',[(-.25,.025,.094),(-.08,.025,.094),(-.08,.10,.106),(-.25,.10,.106)],material('C05.BookLabel','#d8c397')),('Book faded pink panel',[(.11,.095,.106),(.27,.095,.106),(.27,.17,.118),(.11,.17,.118)],material('C05.BookPinkLabel','#c79ca9'))):
        patch(name,points,mat,book);edges.add(points,env_material('C05.BookOutline','#3c3554'),.0012,True)
    edges.finish()
    loose=empty('C05.FourLooseCuffs')
    for i,r in enumerate((.17,.155,.125,.112)):
        cuff=build_cuff(loose,'C05.LooseCuff.'+str(i),radius=r,height=r*.9)
        cuff['root'].location=(-.50+i*.18,0,r);cuff['root'].rotation_euler=(math.pi/2,0,.2)
        for obj in _children(cuff['root']):
            if obj.type=='MESH' and ' iron' in obj.name and ' ink' not in obj.name:
                obj.data.materials.append(mats()['metal_edge']);edge_index=len(obj.data.materials)-1
                for vert in obj.data.vertices:
                    if math.hypot(vert.co.x,vert.co.y)<r*.82:vert.co.x*=.85;vert.co.y*=.85
                for face in obj.data.polygons:
                    if abs(face.normal.z)>.88:face.material_index=edge_index
    loose.location=(-1.2,7.25,.71)
    jar=env_empty('C05.OpenSeedJar',coll,root);jar.location=(-1.2,7.1,.67)
    clay=env_material('C05.JarBrown','#956e55');shoulder=env_material('C05.JarBlueGrey','#7d8fa0');void=env_material('C05.JarInside','#3e2e36')
    _lathe('C05.JarBody',coll,jar,[(0,.20),(.10,.25),(.43,.29),(.52,.25)],clay)
    _lathe('C05.JarShoulder',coll,jar,[(.43,.29),(.55,.25),(.64,.15),(.67,.145)],shoulder,void)
    jar_lines=Lines('C05.JarPaintedLines',coll,jar)
    for i in range(20):
        a=i*math.tau/20;jar_lines.add([(.20*math.cos(a),.20*math.sin(a),.02),(.285*math.cos(a),.285*math.sin(a),.42)],env_material('C05.JarGrain','#6b514a'),.004)
    jar_lines.finish()
    rng=random.Random(4107);seeds=Batch('C05.JarSeeds',coll,jar)
    for i in range(44):
        a=rng.random()*math.tau;r=.11*math.sqrt(rng.random());seeds.ellipsoid((r*math.cos(a),r*math.sin(a),.625),(.025,.018,.014),[env_material('C05.SeedBrown','#9b744e')],8,4)
    seeds.finish()
    bag=_bag(hero['root'],'C05.CarriedBag');bag.location=(.36,.04,.83)
    strap=stroke('C05.ShoulderStrap',[(.20,.015,1.27),(.34,-.02,1.10),(.37,-.03,.99)],material('C05.BagBinding','#4d586e','#30384f'),hero['root'],.024)
    bag_b=_bag(None,'C05.BagOnPorch');bag_b.location=(1.75,7.04,.96)
    seed=empty('C05.Peanut');sphere('C05.PeanutBody',(0,0,0),(.036,.025,.043),material('C05.PeanutShell','#b6895b','#8b5e43'),seed,.0018,20,14)
    for a in (0,math.pi*.5,math.pi):stroke('C05.PeanutGroove',[(-.024*math.cos(a),-.024*math.sin(a),-.02),(0,0,.0),(.024*math.cos(a),.024*math.sin(a),.023)],material('C05.PeanutGroove','#805a44'),seed,.0016)
    for x,z,rr in ((-.014,.022,.004),(.010,.028,.005),(-.020,-.005,.005),(.016,.001,.004),(-.002,-.024,.004)):
        ellipse('C05.SeedShellMark',x,-.025,z,rr,rr*.65,material('C05.PeanutGroove','#805a44'),seed)
    return {'collection':coll,'objects':list(coll.objects),'book':book,'loose_cuffs':loose,'jar':jar,'bag':bag,'strap':strap,'bag_on_porch':bag_b,'seed':seed}


def _insert_hands():
    white=material('C05.WhiteInsertHand','#f1e7da');warm=material('C05.MentorInsertSkin','#daa272','#a26957')
    hero=_hand(None,'C05.HeroFingerInsert',white,1.0);mentor=_hand(None,'C05.MentorFlickInsert',warm,1.0)
    box('C05.MentorForearm',(0,0,.20),(.115,.075,.42),warm,mentor['root'],.035,.004)
    box('C05.MentorSleeveCuff',(0,0,.43),(.22,.16,.20),material('C05.MentorSleeve','#596377','#3d405c'),mentor['root'],.025,.004)
    nail=material('C05.FingerNail','#f4d9b5');crease=material('C05.PalmCrease','#b2a0a2')
    box('C05.MiddleFingerNail',(0,-.016,-.009),(.019,.003,.023),nail,hero['fingers'][1][2],.006,.001)
    for offset in (-.020,0,.020):
        stroke('C05.PalmFold',[(offset,-.036,-.075),(offset+.006,-.036,-.091),(offset+.015,-.030,-.100)],crease,hero['root'],.0008)
    return hero,mentor


def _birds():
    birds=[];brown=material('C05.SparrowBrown','#958367','#675948');ink=material('C05.SparrowInk','#38303c')
    for i in range(2):
        root=empty('C05.GroundSparrow'+str(i));sphere('C05.SparrowBody',(0,0,.12),(.10,.065,.075),brown,root,.002,20,12)
        sphere('C05.SparrowHead',(.065,-.015,.17),(.05,.045,.047),brown,root,.002,20,12)
        patch('C05.SparrowBeak',[(.09,-.025,.17),(.148,-.025,.16),(.10,-.025,.15)],ink,root)
        for x in (-.025,.035):stroke('C05.SparrowLeg',[(x,0,.08),(x,-.006,0),(x+.025,-.012,0)],ink,root,.006)
        patch('C05.SparrowTail',[(-.07,0,.12),(-.18,0,.17),(-.14,0,.08)],brown,root,.002)
        birds.append(root)
    return birds


def build_scene():
    env=build_cottage_courtyard('C05.DayCourtyard','intact');path=_path_set()
    removable=_cutaway_facade(env);well=_cutaway_facade(env,'well');old_books=_cutaway_facade(env,'books');reverse_landscape=_reverse_landscape(env)
    # Source afternoon sky: warm low horizon, mauve upper cloud field.
    for obj in env['collection'].objects:
        if obj.name.startswith('ENV.SkyDome'):
            for mat in obj.data.materials:
                ramps=[n for n in mat.node_tree.nodes if n.type=='VALTORGB']
                if ramps:
                    ramps[0].color_ramp.elements[0].color=(*rgb('#f1c49d'),1)
                    ramps[0].color_ramp.elements[1].color=(*rgb('#ac83a5'),1)
    hero=build_hero('Courtyard Hero');mentor=build_mentor('Courtyard Mentor');dog=build_dog('Courtyard Dog')
    _hero_expressions(hero);props=_props(env,hero);hand,oldhand=_insert_hands();birds=_birds()
    mentor['court_forearms']={}
    for side in ('left','right'):
        arm=tube('C05.MentorVisibleForearm.'+side,mentor['root'],material('Mentor aged warm skin','#d3a177','#a76e55'),(.045,.040,.032),.0025)
        mentor['court_forearms'][side]=arm;mentor['deform_meshes'].extend([o for o in (arm['object'],arm['ink']) if o])
    hero['objects']=_children(hero['root']);mentor['objects']=_children(mentor['root']);dog['objects']=_children(dog['root'])
    # A shot-local skin material keeps the source's broad pale face and narrow
    # lavender rim when the reverse camera turns through 180 degrees.
    old_skin=mats()['skin'];skin=old_skin.copy();skin.name='C05.CameraRelatedHeroSkin'
    for obj in hero['objects']:
        if obj.type=='MESH':
            for i,mat in enumerate(obj.data.materials):
                if mat==old_skin:obj.data.materials[i]=skin
    normal_lights=[n for n in skin.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT']
    cam=camera('C05.MatchedCamera',(8,-4,.5),(-1.6,8,1.42),37);cam.data.clip_end=1000
    fx=empty('C05.MentorReactionLines',cam);white=material('C05.FineWhiteFX','#e3d7d0');rng=random.Random(4184)
    for i in range(42):
        a=i*math.tau/42;r0=rng.uniform(.06,.14);r1=rng.uniform(.25,.43)
        stroke('C05.RadialReaction',[(r0*math.cos(a),r0*.60*math.sin(a),-1.2),(r1*math.cos(a),r1*.60*math.sin(a),-1.2)],white,fx,.00032)
    shadow=empty('C05.HeroGroundShadow');sphere('C05.AuthoredContactShadow',(0,0,0),(.65,.31,.008),material('C05.ContactShadow','#75645e'),shadow,0,40,12)
    ctx={'environment':env,'path':path,'hero':hero,'mentor':mentor,'dog':dog,'props':props,'hero_insert':hand,'mentor_insert':oldhand,'birds':birds,'camera':cam,'reaction_lines':fx,'hero_shadow':shadow,'removable_facade':removable,'well_objects':well,'old_books':old_books,'reverse_landscape':reverse_landscape,'normal_lights':normal_lights,'hero_screen_light':bool(skin.get('hero_screen_light',False)),'baked_frames':set(),'finalized':False}
    ctx['objects']=list(bpy.context.scene.objects)
    ctx['base_visibility']={o.name:bool(o.hide_render) for o in ctx['objects']}
    ctx['base_viewport']={o.name:bool(o.hide_viewport) for o in ctx['objects']}
    ctx['dynamic_props']=list({o.name:o for root in [props['book'],props['loose_cuffs'],props['jar'],props['bag_on_porch'],props['seed'],hand['root'],oldhand['root'],fx,shadow,*birds,*env['monolith_objects']] for o in _children(root)}.values())
    return ctx


def _cam(ctx,location,target,lens=42,focus=None,fstop=7):
    cam=ctx['camera'];cam.location=location;look_at(cam,target);cam.data.lens=lens
    cam.data.dof.use_dof=focus is not None;cam.data.dof.focus_distance=focus if focus is not None else 10.;cam.data.dof.aperture_fstop=fstop
    return cam


def _camera_point(cam,px,py,depth):
    q=cam.rotation_euler.to_quaternion();forward=q@Vector((0,0,-1));right=q@Vector((1,0,0));up=q@Vector((0,1,0));f=1920*cam.data.lens/36
    return cam.location+forward*depth+right*((px-960)*depth/f)+up*((540-py)*depth/f)


def _orient_insert(hand,cam,px,py,depth,scale,direction='up'):
    q=cam.rotation_euler.to_quaternion();f=q@Vector((0,0,-1));r=q@Vector((1,0,0));u=q@Vector((0,1,0))
    x,y,z=(-r,f,-u) if direction=='up' else (u,f,-r)
    root=hand['root'];root.location=_camera_point(cam,px,py,depth);root.scale=(scale,)*3
    root.rotation_euler=Matrix((x,y,z)).transposed().to_euler()


def _face_hand_to_camera(hand,rig,cam,direction):
    q=cam.rotation_euler.to_quaternion();forward=q@Vector((0,0,-1));right=q@Vector((1,0,0));up=q@Vector((0,1,0))
    axis=(right*direction[0]+up*direction[1]).normalized();z=-axis;y=forward;x=y.cross(z).normalized()
    world=Matrix((x,y,z)).transposed();hand['root'].rotation_euler=(rig['root'].rotation_euler.to_matrix().inverted()@world).to_euler()


def _walk_pose(f):
    phase=(f-3330)/28.+.18;rooty=.32+phase*.64;rootz=max(0,math.floor((rooty+1.3)/.65)*.18)
    pose={'root':(0,rooty,rootz),'yaw':math.pi,'mouth':'closed','hip_bob':.10+.010*math.sin(phase*math.tau*2),'left_hand':(.32,-.02,.96),'right_hand':(-.32,-.01,.89)}
    for label,offset in (('left',0),('right',.5)):
        t=phase+offset;k=math.floor(t);u=t-k;worldy=.32+k*.64+(.32 if label=='right' else 0)
        if u>.62:worldy+=.64*smooth((u-.62)/.38)
        worldz=max(0,math.floor((worldy+1.3)/.65)*.18)+(.07*math.sin(math.pi*clamp((u-.62)/.38)) if u>.62 else 0)
        pose[label+'_foot']=((.13 if label=='left' else -.13),-(worldy-rooty),worldz-rootz)
        pose[label+'_knee_pole']=((.16 if label=='left' else -.16),-.5,.4)
    return pose


def _hero_seated():
    return {'root':(-1.55,7.15,.65),'scale':1.25,'hip_bob':-.56,'left_foot':(.13,-.31,-.45),'right_foot':(-.13,-.31,-.45),
            'left_knee_pole':(.13,-.62,.11),'right_knee_pole':(-.13,-.62,.11),
            'left_hand':(.32,-.02,.10),'right_hand':(-.32,-.02,.10),'hand_mode':'open','shirt_handprints':True,'mouth':'closed'}


def _mentor_seated():
    return {'root':(-2.55,7.24,.64),'scale':1.1,'hip_bob':-.45,'leg_lengths':(.30,.30),
            'left_foot':(.13,-.23,-.48),'right_foot':(-.13,-.23,-.48),
            'left_knee_pole':(.13,-.55,.05),'right_knee_pole':(-.13,-.55,.05),
            'left_hand':(.12,-.24,.23),'right_hand':(-.13,-.24,.22),'hand_mode':'relaxed','mouth':'closed'}


def _blend_hand(hand,a,b,t):
    controls=[o for finger in hand['fingers'] for o in finger]+[hand['thumb'],hand['thumbtip']]
    hand_pose(hand,a);first=[o.rotation_euler.copy() for o in controls]
    hand_pose(hand,b)
    for o,r in zip(controls,first):o.rotation_euler=r.to_quaternion().slerp(o.rotation_euler.to_quaternion(),t).to_euler()


def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not 3326<=f<4530:raise ValueError('courtyard supports source [3326,4530)')
    if ctx.get('finalized'):raise RuntimeError('Evaluate procedural poses before finalize; use native frame_set after bake.')
    idx=shot_index(f);label=LABELS[idx];env=ctx['environment'];hero=ctx['hero'];mentor=ctx['mentor'];dog=ctx['dog'];p=ctx['props']
    for obj in ctx['objects']:
        wanted=ctx['base_visibility'].get(obj.name,False)
        if obj.hide_render!=wanted:obj.hide_render=wanted
        wanted=ctx['base_viewport'].get(obj.name,False)
        if obj.hide_viewport!=wanted:obj.hide_viewport=wanted
    for obj in env['collection'].objects:obj.hide_render=f<3450
    for obj in ctx['path']['objects']:obj.hide_render=f>=3450
    for obj in p['collection'].objects:obj.hide_render=f<3450
    for obj in env['monolith_objects']:
        obj.hide_render=label not in ('court_establish','porch_side');obj.location=(0,-5.2 if label=='porch_side' else 0,0)
    reverse=label in ('cuff_row','mentor_flick','seed_approach','finger_catch','seed_reaction','jar_drop')
    for obj in ctx['removable_facade']:obj.hide_render=f<3450 or reverse or label=='book_insert'
    for obj in ctx['reverse_landscape']:obj.hide_render=not reverse
    for obj in ctx['old_books']:obj.hide_render=True
    for obj in ctx['well_objects']:obj.hide_render=f<3450 or label in ('porch_reveal','book_insert','mentor_gesture','ground_recovery','sit_wide','two_close','mentor_close','mentor_push','hero_reply','two_medium','hero_close','two_return')
    # Every state is assigned from absolute source time; no previous-frame state.
    hp={'root':(-1.6,5.5,0),'yaw':math.pi,'mouth':'closed'};mp=_mentor_seated();dp={'root':(.30,7.35,.69),'yaw':-math.pi/2,'lying':True,'scale':1.0}
    hero_on=False;mentor_on=False;dog_on=False;eyes='tired';mouth='closed';brow=0.;hero_roll=0.;head_pitch=0.;shadow_on=False
    p['book'].location=(-2.046,10.196,.705);p['book'].rotation_euler=(0,0,-.08)
    p['loose_cuffs'].location=(-.60,7.25,.71);p['loose_cuffs'].rotation_euler=(0,0,math.pi);p['loose_cuffs'].scale=(1.1,)*3
    p['jar'].location=(-1.2,7.1,.67);p['jar'].rotation_euler=(0,0,0);p['jar'].scale=(1,1,1)
    p['bag_on_porch'].location=(1.75,7.04,.96);p['bag_on_porch'].rotation_euler=(0,0,-.12)
    p['seed'].location=(0,0,-20);p['seed'].rotation_euler=(0,0,0);p['seed'].scale=(1,)*3
    _visible(p['book'],f>=3576 and not reverse);_visible(p['loose_cuffs'],False);_visible(p['jar'],False);_visible(p['bag_on_porch'],False);_visible(p['seed'],False)
    _visible(ctx['hero_insert']['root'],False);_visible(ctx['mentor_insert']['root'],False);_visible(ctx['reaction_lines'],False)
    for bird in ctx['birds']:_visible(bird,False)
    if idx<=2:
        hp=_walk_pose(f);hero_on=True;mouth='closed'
        y,z=hp['root'][1:]
        if label=='stairs_back':
            t=smooth((f-3358)/67);_cam(ctx,(.90,y-mix(4.10,5.60,t),z+1.05),(.62,y+2.5,z+1.05),38)
        elif idx==0:_cam(ctx,(1.10,y-1.55,z+.75),(0,y+.10,z+.20),58)
        else:_cam(ctx,(-1.2,y-1.85,z+1.55),(0,y+.15,z+.45),58)
    elif label=='court_establish':
        t=smooth((f-3450)/25);_cam(ctx,(-10,mix(-23,-21,t),5.0),(-1.1,8,2.55),34)
    elif label=='porch_reveal':
        t=smooth((f-3476)/20);pull=smooth((f-3495)/80)
        _cam(ctx,(-2.1,mix(-5.7,-7.0,pull),2.42),(-2.1,8,mix(4.05,2.01,t)),mix(43,40,pull))
        mentor_on=True;dog_on=True
        mp['scale']=1.32
    elif label=='book_insert':
        _cam(ctx,(-.25,7.75,1.10),(-2.1,9.6,.85),44);_visible(p['book'],True)
        t=smooth((f-3587)/11);p['book'].location=(-2.046,10.196,mix(1.75,.705,t));p['book'].rotation_euler=(0,mix(-.70,0,t),-.08)
    elif label=='cuff_row':
        _cam(ctx,(0,10.2,1.18),(0,3,.95),45);_visible(p['loose_cuffs'],True)
        p['loose_cuffs'].location=(-.83,7.25,.71);p['loose_cuffs'].rotation_euler.z=math.pi;p['loose_cuffs'].scale=(1.1,)*3
        hero_on=True;hp={'root':(.6,5.6,-1.20),'scale':1.25,'yaw':math.pi,'mouth':'closed','cuff_visible':{k:False for k in hero['cuffs']}}
        eyes='open'
    elif label=='mentor_gesture':
        mentor_on=True;_cam(ctx,(-2.08,4.55,1.31),(-2.55,7.30,1.48),56,2.75,4.0)
        t=smooth((f-3677)/12);mp['left_hand']=vecmix((.12,-.24,.23),(.035,-.235,.70),t)
        mp['left_elbow_pole']=(.34,-.16,.48);mp['left_hand_mode']='point';mp['head_pitch']=mix(-.10,.03,t)
    elif label=='mentor_flick':
        _cam(ctx,(-1.6,10.1,1.60),(-1.6,1.0,1.0),46,2.0,7)
        hp={'root':(-3.2,-5.6,0),'yaw':math.pi,'mouth':'closed'};hero_on=True;eyes='open'
    elif label=='ground_recovery':
        cam=_cam(ctx,(8,-4,.25),(-1.6,8,1.42),37);mentor_on=True;dog_on=True;hero_on=True;shadow_on=True
        mp['scale']=1.32
        t=smooth((f-3890)/14);stand=smooth((f-3933)/12)
        lying_rot=Euler((0,math.pi*.5,.675)).to_matrix()
        lying_root=_camera_point(cam,505,640,2.55)-lying_rot@Vector((0,0,1.638))
        hand_a=lying_rot.inverted()@(_camera_point(cam,230,830,2.00)-lying_root)
        hand_b=lying_rot.inverted()@(_camera_point(cam,850,800,2.50)-lying_root)
        hp={'root':vecmix(lying_root,(2.6,-.3,0),t),'yaw':.675,'mouth':'O' if f<3894 else 'closed',
            'left_hand':vecmix(hand_a,(.31,-.16,.58),t),
            'right_hand':vecmix(hand_b,(-.31,-.16,.58),t),
            'left_elbow_pole':(.20,-.25,1.20),'right_elbow_pole':(-.10,-.35,1.24),
            'left_foot':(.14,0,0),'right_foot':(-.14,0,0),'hip_bob':-.32*t*(1-stand),'hand_mode':'relaxed','left_hand_mode':'V' if f<3890 else 'relaxed','head_tilt':-.61*(1-t)}
        hero_roll=math.pi*.5*(1-t);eyes='angry' if 3770<=f<3818 or 3894<=f<3933 else 'tired';mouth=hp['mouth']
        if 3894<=f<3933:
            hp['right_hand']=(-.27,-.24,1.48-.22*(1-stand));hp['right_elbow_pole']=(-.50,-.12,1.11)
            hp['left_hand']=(.30,-.15,.53);hp['mouth']='clenched';mouth='clenched';brow=.35
        if f>=3945:
            hp.update(yaw=1.35,hip_bob=0,leg_lengths=(.25,.25),left_hand=(.305,-.02,.735),right_hand=(-.305,-.02,.735),left_elbow_pole=(.33,-.03,1.05),right_elbow_pole=(-.33,-.03,1.05),shirt_handprints=f>=4000)
            if f>=3996:hp['right_hand']=vecmix((-.32,-.02,.79),(-.25,-.27,1.17),smooth((f-3996)/10))
            eyes='tired';mouth='closed'
        if f>=3894:mp.update(right_hand=(-.42,-.18,.48),right_elbow_pole=(-.36,-.08,.43),right_hand_mode='point')
        if 3845<=f<3945:
            walk=smooth((f-3845)/39) if f<3888 else 1-smooth((f-3888)/57)
            dp.update(root=vecmix((.30,7.35,.69),(3.0,.25,0),walk),yaw=.5+math.pi,lying=False,scale=.65,tail_wag=.13*math.sin(f*.5))
            for side in ('left','right'):
                for front in ('front','rear'):
                    label2=side+'_'+front;s=1 if side=='left' else -1;phase=f*.53+(0 if side=='left' else math.pi)+(0 if front=='front' else math.pi)
                    dp[label2+'_foot']=(s*.18,(-.285 if front=='front' else .285)+.10*math.cos(phase),max(0,.07*math.sin(phase)))
        for i,bird in enumerate(ctx['birds']):
            _visible(bird,f<3893)
            ray=_camera_point(cam,1100+i*154+14*math.sin(f*.03+i),723+11*i,1)-cam.location
            bird.location=cam.location+ray*((.02-cam.location.z)/ray.z);bird.scale=(1.2,)*3;bird.rotation_euler=(0,0,-.20+i*.4)
    elif label in ('seed_approach','seed_reaction'):
        hero_on=True;hp={'root':(-1.6,5.5,0),'yaw':math.pi,'mouth':'closed','shirt_handprints':True}
        _cam(ctx,(-1.6,9.50,1.5),(-1.6,5.5,1.4),58,4.0,1.8)
        if label=='seed_reaction':hp.update(right_hand=(-.26,-.24,1.25),right_hand_mode='V')
    elif label=='finger_catch':
        _cam(ctx,(-1.6,9.50,1.5),(-1.6,5.5,1.4),52,2.5,1.5)
    elif label=='jar_drop':
        hero_on=True;hp={'root':(-1.6,6.5,0),'yaw':math.pi,'mouth':'closed','shirt_handprints':True,
                            'right_hand':(-.40,-.55,1.35),'right_elbow_pole':(-.53,-.25,1.17),'right_hand_mode':'V' if f<4125 else 'open'}
        _cam(ctx,(-1.6,9.55,1.60),(-1.6,5.5,.80),44,3.0,4.0);_visible(p['jar'],True)
        p['jar'].location=(-1.29,7.15,.67);p['jar'].scale=(.8,)*3
    else:
        hero_on=True;mentor_on=True;dog_on=True;hp=_hero_seated();_visible(p['bag_on_porch'],True)
        mouth='smile';mp['head_yaw']=.14
        if label=='sit_wide':
            t=smooth((f-4137)/14);hp['hip_bob']=mix(-.15,-.56,t);hp['left_hand']=vecmix((.32,0,.58),(.32,-.02,.10),t);hp['right_hand']=vecmix((-.32,0,.58),(-.32,-.02,.10),t)
            _cam(ctx,(-1.6,-1.4,1.95),(-1.6,7.4,1.95),42)
        elif label=='two_close':_cam(ctx,(-1.7,3.7,1.65),(-1.75,7.2,1.5),55,3.5,4.0)
        elif label=='mentor_close':
            _cam(ctx,(-2.55,5.4,1.54),(-2.55,7.15,1.54),55,1.75,3.2);mp['head_yaw']=.25;hp['root']=(-1.75,7.15,.65)
        elif label=='mentor_push':
            t=smooth((f-4184)/24);_cam(ctx,(-2.48,mix(5.97,6.03,t),1.54),(-2.50,7.15,1.333),mix(96,104,t),1.17,3.0)
            mp['head_yaw']=.25;hp['root']=(-1.87,7.48,.65);_visible(ctx['reaction_lines'],f>=4191)
        elif label=='hero_reply':
            _cam(ctx,(-1.4,3.8,1.8),(-1.5,7.2,1.5),50,3.4,4.0)
            hp['head_yaw']=mix(0,-.22,smooth((f-4220)/12));mouth='O' if 4212<=f<4220 else 'smile'
            eyes='open' if 4221<=f<4239 else 'tired'
        elif label=='porch_side':
            _cam(ctx,(-6.6,6.0,1.74),(-.8,7.0,1.60),35)
            mp['root']=(-2.55,7.65,.64);hp['head_yaw']=-.18;_visible(p['jar'],True);p['jar'].location=(-3.40,7.08,.67)
        elif label=='two_medium':
            _cam(ctx,(-.30,2.90,1.93),(-1.85,7.3,1.55),56,4.6,5)
            if 4388<=f<4410:hp['left_hand']=(.35,-.30,.32);hp['left_hand_mode']='open'
            if 4432<=f<4448:hp['left_hand']=(.30,-.18,.50);hp['left_elbow_pole']=(.50,-.1,.70)
        elif label=='hero_close':
            _cam(ctx,(-.7,4.30,2.0),(-1.62,7.2,1.70),63,3.0,4)
            mouth='O' if (4467<=f<4476 or 4491<=f<4497) else 'frown' if f>=4500 else 'smile'
            brow=-.16 if f>=4500 else 0;hp['head_tilt']=.035*math.sin((f-4463)*.10)
        else:
            hp={'root':(-1.55,7.05,0),'yaw':0,'scale':1.,'hip_bob':0,'leg_lengths':(.25,.25),'left_hand':(.335,-.012,.785),'right_hand':(-.335,-.012,.785),'shirt_handprints':True,'head_yaw':-.15}
            _cam(ctx,(-1.9,1.95,1.9),(-1.8,7.2,1.85),45,5.0,4)
            mp.update(root=(-2.25,7.24,.75),scale=.9,yaw=.25,head_yaw=.55);mouth='smile'
    # Apply complete poses before prop attachment and visibility masking.
    hp['mouth']=mouth;pose_hero(hero,hp);hero['root'].rotation_euler.y=hero_roll
    hero['head_control'].rotation_euler.x=head_pitch;_hero_hands(hero,hp)
    if label=='ground_recovery' and f<3890:
        for side in ('left','right'):_face_hand_to_camera(hero['court_hands'][side],hero,ctx['camera'],(1,.12))
        camera_forward=ctx['camera'].rotation_euler.to_quaternion()@Vector((0,0,-1));rotation=hero['root'].rotation_euler.to_matrix()
        for key in ('wrist_L','wrist_R'):
            cuff=hero['cuffs'][key]['root'];axis=(rotation@cuff.rotation_euler.to_matrix()@Vector((0,0,1))).normalized();yy=(camera_forward-axis*camera_forward.dot(axis)).normalized();xx=yy.cross(axis).normalized();cuff.rotation_euler=(rotation.inverted()@Matrix((xx,yy,axis)).transposed()).to_euler()
    elif label in ('seed_reaction','jar_drop'):
        _face_hand_to_camera(hero['court_hands']['right'],hero,ctx['camera'],(0,1))
    blink=1.0 if (label=='cuff_row' and f<3623) or f in (3520,3521,3991,3992,4270,4271,4407,4408) else 0.
    _expression(hero,eyes,mouth,brow,blink)
    for obj in hero['court_sweat']:obj.hide_render=True
    for obj in hero['court_cheeks']:obj.hide_render=not(label=='ground_recovery' and f<3894)
    _visible(hero['court_face']['smudge'],f>=3894)
    pose_mentor(mentor,mp);pose_dog(dog,dp)
    for side,arm in mentor['court_forearms'].items():
        joints=mentor['joint_positions'][side];shoulder=Vector(joints['shoulder']);elbow=Vector(joints['elbow']);wrist=Vector(joints['wrist'])
        end=wrist+(elbow-wrist).normalized()*(.145 if label=='mentor_gesture' and side=='left' else .065)
        update_tube(mentor['arms'][side],shoulder,elbow,end)
        update_tube(arm,end,(end+wrist)*.5,wrist)
    _visible(p['bag'],hero_on and f<4137 and label not in ('cuff_row','ground_recovery'))
    p['strap'].hide_render=not(hero_on and f<4137 and label not in ('cuff_row','ground_recovery'))
    if not hero_on:_visible(hero['root'],False)
    if not mentor_on:_visible(mentor['root'],False)
    if not dog_on:_visible(dog['root'],False)
    _visible(ctx['hero_shadow'],shadow_on)
    if shadow_on:
        cam=ctx['camera'];ray=_camera_point(cam,760,931,1)-cam.location;contact=cam.location+ray*((.022-cam.location.z)/ray.z)
        ctx['hero_shadow'].location=vecmix(contact,(2.6,-.3,.022),smooth((f-3890)/14))
        ctx['hero_shadow'].rotation_euler.z=.675;ctx['hero_shadow'].scale=(.55 if f<3894 else .6,.8,1)
    bpy.context.view_layer.update()
    seed=p['seed'];cam=ctx['camera']
    cq=cam.rotation_euler.to_quaternion();light=Vector((.50,.40,-1.0)).normalized() if ctx.get('hero_screen_light') else (cq@Vector((-.40,.70,1.0))).normalized()
    for node in ctx['normal_lights']:node.inputs[1].default_value=light
    if label=='mentor_flick':
        hand=ctx['mentor_insert'];_visible(hand['root'],True);_orient_insert(hand,cam,200,500,2.0,3.0,'right')
        hand['root'].rotation_euler.rotate_axis('Z',.55)
        t=smooth((f-3741)/6);_blend_hand(hand,'flick_ready','flick_release',t)
        hand['thumb'].rotation_euler.y=-.85;hand['thumb'].rotation_euler.x=-.75
        bpy.context.view_layer.update()
        near=hand['root'].matrix_world@Vector((-.018,-.036,-.122))
        far=Vector(hp['root'])+Vector((0,0,1.15));seed.location=near.lerp(far,smooth((f-3744)/9));seed.scale=(1.3,)*3;_visible(seed,f<3754)
    elif label=='seed_approach':
        seed.location=_camera_point(cam,mix(-100,750,smooth((f-4037)/9)),500,3.9);_visible(seed,f>=4037)
    elif label=='finger_catch':
        hand=ctx['hero_insert'];_visible(hand['root'],True);_orient_insert(hand,cam,1110,1240,2.5,4.6,'up');hand_pose(hand,'V')
        hand['root'].scale.x=-4.6;hand['root'].rotation_euler.rotate_axis('Y',-.20)
        hand['thumb'].rotation_euler=(-.95,-1.20,0)
        hand['fingers'][0][0].rotation_euler.y=mix(.15,.02,smooth((f-4051)/4));hand['fingers'][1][0].rotation_euler.y=-.10;bpy.context.view_layer.update()
        a=hand['fingers'][0][2].matrix_world@Vector((0,-.020,-.008));b=hand['fingers'][1][2].matrix_world@Vector((0,-.020,.008));target=(a+b)*.5
        seed.location=_camera_point(cam,-150,337,2.5).lerp(target,smooth((f-4050)/5));seed.scale=(.95,)*3;_visible(seed,True)
        seed.rotation_euler=hand['root'].rotation_euler
    elif label in ('seed_reaction','jar_drop'):
        hand=hero['court_hands']['right'];bpy.context.view_layer.update();tip=hand['root'].matrix_world@Vector((-.022,-.03,-.17))
        if label=='seed_reaction':seed.location=tip;_visible(seed,True)
        else:
            t=clamp((f-4118)/8);seed.location=tip.lerp(Vector(p['jar'].location)+Vector((0,0,.62)),t*t);_visible(seed,f<4127)
    ctx['source_frame']=f;ctx['shot_label']=label
    bpy.context.view_layer.update()
    return {'source_frame':f,'shot':label,'visual_approved':False}


def bake(ctx,blender_frame):
    frame=int(blender_frame)
    if frame-1!=ctx.get('source_frame'):raise ValueError('Bake frame must equal evaluated source frame +1')
    for rig in (ctx['hero'],ctx['mentor'],ctx['dog']):bake_pose(rig,frame)
    for obj in ctx['dynamic_props']:
        for name in ('location','rotation_euler','scale','hide_render','hide_viewport'):obj.keyframe_insert(name,frame=frame)
    for obj in ctx['objects']:
        obj.keyframe_insert('hide_render',frame=frame);obj.keyframe_insert('hide_viewport',frame=frame)
    cam=ctx['camera']
    for name in ('location','rotation_euler'):cam.keyframe_insert(name,frame=frame)
    cam.data.keyframe_insert('lens',frame=frame)
    for name in ('use_dof','focus_distance','aperture_fstop'):cam.data.dof.keyframe_insert(name,frame=frame)
    for node in ctx['normal_lights']:node.inputs[1].keyframe_insert('default_value',frame=frame)
    ctx['baked_frames'].add(frame-1)
    return {'source_frame':frame-1,'blender_frame':frame}


def _curves(action):
    try:yield from action.fcurves
    except AttributeError:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:yield from bag.fcurves


def finalize(ctx):
    if ctx['finalized']:return ctx['final_receipt']
    for rig in (ctx['hero'],ctx['mentor'],ctx['dog']):finalize_bake(rig)
    for action in bpy.data.actions:
        for curve in _curves(action):
            mode='CONSTANT' if any(k in curve.data_path for k in ('hide_','use_dof')) else 'LINEAR'
            for point in curve.keyframe_points:point.interpolation=mode
    ctx['finalized']=True
    receipt={'shot':'C05_COURTYARD_ARRIVAL','supported_ranges':[list(r) for r in SUPPORTED_RANGES],'conform':CONFORM,
             'baked_source_frames':sorted(ctx['baked_frames']),'native_geometry_only':True,'external_images':False,
             'actors':['hero','mentor','dog'],'visual_approved':False,
             'remaining':'Per-shot visual matching, rendered motion review and final audio conformance remain open.'}
    ctx['final_receipt']=receipt;return receipt

