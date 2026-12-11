"""Source-specific sport apparatus, editable labels, and cuff insert meshes."""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector
from . import rig_helpers as H
from .characters import _children
from .competition_helpers import cuboid,ellipsoid,rod,font
from .opening_graphics import Drawing


def build_clock(name='Q03.ReactionClock',finals=False):
    root=H.empty(name);blue=H.material(name+' blue rim','#294c86');dark=H.material(name+' dark glass','#151b35');cream=H.material(name+' ivory lettering','#e8e0cf');gold=H.material(name+' luminous segments','#e0b657')
    width=2.65 if finals else 2.05;height=.92 if finals else 1.10
    for x in (-width*.32,width*.32):cuboid(name+' post',(x,.06,.88),(.075,.09,1.76),blue,root)
    cuboid(name+' outer case',(0,0,1.82),(width,.18,height),blue,root)
    cuboid(name+' thin gold inner border',(0,-.101,1.82),(width-.08,.018,height-.08),gold if finals else dark,root)
    cuboid(name+' black display',(0,-.116,1.82),(width-.14,.018,height-.14),dark,root)
    if finals:
        top=font(name+' FINALS label','F I N A L S :',(0,-.133,2.05),.26,cream,root)
        days=font(name+' countdown','2 1  D A Y S',(0,-.134,1.65),.26,cream,root)
        for i in range(9):cuboid(name+' split flap grid'+str(i),(-1.18+i*.295,-.129,1.81),(.009,.005,.72),H.material('Q03 flap grid','#222c48'),root)
        return {'root':root,'days':days,'objects':_children(root)}
    font(name+' reaction label','REACTION',(0,-.131,2.13),.18,cream,root)
    segments={'0':'abcdef','1':'bc','2':'abdeg','3':'abcdg','4':'bcfg','5':'acdfg','6':'acdefg','7':'abc','8':'abcdefg','9':'abcdfg'}
    coords={'a':(0,.215,.19,.037),'b':(.102,.106,.035,.175),'c':(.102,-.108,.035,.175),'d':(0,-.215,.19,.037),'e':(-.102,-.108,.035,.175),'f':(-.102,.106,.035,.175),'g':(0,0,.19,.037)}
    for index,digit in enumerate('0110'):
        x=(index-1.5)*.31+(0 if index==0 else .08)
        for label,(xx,zz,w,h) in coords.items():cuboid(name+f' digit{index} segment{label}',(x+xx,-.139,1.72+zz),(w,.015,h),gold if label in segments[digit] else H.material('Q03 unlit segment','#34313a'),root)
    cuboid(name+' decimal point',(-.248,-.140,1.488),(.032,.015,.038),gold,root)
    return {'root':root,'objects':_children(root)}


def build_rank_board():
    root=H.empty('Q03.GoldenRecordBoard');gold=H.material('Q03 ranking gold','#e0c76d');dark=H.material('Q03 ranking grid','#685d37');light=H.material('Q03 board sunlight','#f1dfa3');textmat=H.material('Q03 ranking letters','#3c382c');rows=[]
    cuboid('Q03 ranking outer frame',(0,0,0),(7.0,.24,3.25),gold,root);cuboid('Q03 ranking inset',(0,-.13,0),(6.74,.03,3.02),dark,root);cuboid('Q03 ranking field',(0,-.154,0),(6.58,.025,2.86),gold,root)
    for x in (-3.45,3.45):rod('Q03 outer frame shine',(x,-.17,-1.55),(x,-.17,1.55),.023,light,root)
    names=['SPRINTER','THROWER','TALL ONE','GIANT','NO. 047','105','...']
    for side in (-1,1):
        for row in range(7):
            x=side*1.62;z=1.18-row*.39;hinge=H.empty('Q03 flipping record row',root,(x,-.18,z))
            cuboid('Q03 mechanical ranking flap',(0,0,0),(3.13,.035,.365),gold,hinge)
            front=font('Q03 old record '+str(side)+' '+str(row),names[(row+(0 if side<0 else 3))%7],(0,-.025,0),.225,textmat,hinge)
            back=font('Q03 GIANT record '+str(side)+' '+str(row),'GIANT',(0,.026,0),.235,textmat,hinge);back.rotation_euler=(-math.pi/2,0,0)
            # A 180-degree flap turn carries the backside to the front.
            # Its local text basis starts upside down about X, then becomes upright.
            for xx in [j*.245-1.47 for j in range(13)]:rod('Q03 cell divider',(xx,-.027,-.18),(xx,-.027,.18),.006,dark,hinge)
            rows.append({'root':hinge,'old':front,'giant':back,'row':row,'side':side})
    for z in [1.38-j*.39 for j in range(8)]:rod('Q03 row border',(-3.26,-.20,z),(3.26,-.20,z),.012,dark,root)
    return {'root':root,'rows':rows,'objects':_children(root)}


def build_apparatus():
    root=H.empty('Q03.ExerciseFrame');blue=H.material('Q03 gym frame blue','#3d66a0');steel=H.material('Q03 gym gray steel','#a6aabc');dark=H.material('Q03 gym dark edge','#313c5d');white=H.material('Q03 gym pale cap','#d5cdbd')
    for x in (-1.70,2.90):
        cuboid('Q03 tall upright',(x,0,1.85),(.17,.19,3.7),blue,root);cuboid('Q03 upright cap',(x,0,3.75),(.25,.26,.16),white,root)
        for y in (-.65,.65):rod('Q03 frame diagonal brace',(x,y,.08),(x,0,2.35),.045,blue,root)
        cuboid('Q03 frame base foot',(x,0,.07),(.32,1.6,.14),blue,root)
    cross=rod('Q03 steel top beam',(-1.70,0,3.72),(2.90,0,3.72),.055,steel,root)
    cable=H.stroke('Q03 suspended one-hand loop',[(-.72,-.045,3.65),(-.42,-.04,3.30),(.20,-.04,3.20),(.78,-.04,3.65)],steel,root,.025)
    for x in (-.72,.78):cuboid('Q03 loop fixing',(x,0,3.64),(.11,.18,.21),dark,root)
    cuboid('Q03 blue landing platform',(.60,0,.035),(5.1,2.3,.07),blue,root)
    return {'root':root,'cable':cable,'objects':_children(root)}


def build_pigeons():
    root=H.empty('Q03.ScoreboardPigeons');birds=[]
    plumage=H.material('Q03 pigeon lavender','#7c8da8','#455378');neck=H.material('Q03 pigeon neck','#648d8e','#465672');wingmat=H.material('Q03 pigeon light feathers','#b0b7c4');ink=H.material('Q03 pigeon ink','#272c42');footmat=H.material('Q03 pigeon feet','#a56e72')
    for i in range(6):
        bird=H.empty('Q03 pigeon '+str(i),root)
        ellipsoid('Q03 pigeon pear body',(0,0,.13),(.145,.070,.085),plumage,bird,.003,20,12)
        ellipsoid('Q03 pigeon upright neck',(.092,0,.19),(.063,.052,.082),neck,bird,.002,16,12)
        ellipsoid('Q03 pigeon small head',(.115,0,.255),(.052,.047,.047),plumage,bird,.002,16,12)
        for side in (-1,1):ellipsoid('Q03 pigeon eye',(.132,side*.043,.265),(.010,.004,.010),ink,bird,0,12,8)
        H.mesh_object('Q03 pigeon pointed beak',[(.151,-.015,.253),(.151,.015,.253),(.201,0,.242),(.154,0,.232)],[(0,1,2),(0,2,3),(1,3,2)],ink,bird)
        H.mesh_object('Q03 pigeon tail fan',[(-.10,-.05,.12),(-.10,.05,.12),(-.23,.06,.07),(-.23,-.06,.07)],[(0,1,2,3)],plumage,bird)
        hinges=[]
        for side in (-1,1):
            hinge=H.empty('Q03 pigeon wing hinge',bird,(0,side*.046,.17));hinges.append(hinge)
            H.mesh_object('Q03 pigeon layered wing',[(-.10,0,-.035),(.08,0,.015),(.015,side*.16,-.04),(-.18,side*.19,-.07)],[(0,1,2,3)],wingmat,hinge)
            for x in (-.04,.01):rod('Q03 pigeon toes',(x,side*.045,.045),(x+.04,side*.065,.015),.006,footmat,bird)
        birds.append({'root':bird,'wings':hinges})
    rack=H.empty('Q03 grounded bar rack',root,(-2.75,.25,0));rackmat=H.material('Q03 bar rack dark steel','#494b52')
    for x,height in [(-.18,1.22),(-.08,1.60),(.02,1.85),(.13,1.44)]:cuboid('Q03 upright spare bar',(x,0,height/2),(.075,.10,height),rackmat,rack)
    cuboid('Q03 rack cross brace',(0,-.02,.42),(.48,.16,.10),rackmat,rack)
    return {'root':root,'birds':birds,'objects':_children(root)}


def build_flag():
    root=H.empty('Q03.RefereeFlag');steel=H.material('Q03 flagstaff ivory','#d9d5c2');red=H.material('Q03 red race flag','#bf3c42');dark=H.material('Q03 flag fold','#822c3c')
    rod('Q03 race flag staff',(0,0,0),(0,0,1.13),.012,steel,root)
    vertices=[];faces=[]
    for j in range(7):
        u=j/6;vertices += [(.65*u,.08*math.sin(u*math.pi*1.5),1.12-.10*u),(.65*u,.08*math.sin(u*math.pi*1.5),.56-.08*u)]
    for j in range(6):faces.append((j*2,j*2+2,j*2+3,j*2+1))
    ob=H.mesh_object('Q03 actual waving cloth flag',vertices,faces,red,root);ob.data.materials.append(dark)
    for poly in ob.data.polygons:poly.material_index=1 if poly.index>3 else 0
    return {'root':root,'objects':_children(root)}


def build_reel():
    root=H.empty('Q03.TapeMeasure');red=H.material('Q03 red measuring reel','#ad414b');ink=H.material('Q03 measuring reel outline','#343340');cream=H.material('Q03 measuring reel marks','#d9d8c8')
    for y,radius,mat in ((0,.225,ink),(-.015,.200,red),(-.026,.095,cream),(-.03,.070,ink)):
        H.ellipse('Q03 measuring reel face',0,y,0,radius,radius,mat,root)
    for i in range(30):
        a=i*math.tau/30;rod('Q03 tape reel graduation',(.168*math.cos(a),-.028,.168*math.sin(a)),(.183*math.cos(a),-.028,.183*math.sin(a)),.003,cream,root)
    rod('Q03 reel crank',(0,-.04,0),(.11,-.05,.06),.016,cream,root);ellipsoid('Q03 crank handle',(.11,-.07,.06),(.025,.025,.03),ink,root,.001)
    tape=rod('Q03 white measuring tape',(.20,0,0),(3,0,0),.009,cream,root)
    return {'root':root,'tape':tape,'objects':_children(root)}


def build_javelin():
    root=H.empty('Q03.Javelin');root.rotation_mode='QUATERNION';shaft=H.material('Q03 javelin shaft','#3c3a4b');steel=H.material('Q03 javelin metal tip','#a8a7ac')
    rod('Q03 long javelin shaft',(0,0,0),(0,0,2.65),.013,shaft,root)
    vertices=[(0,0,2.95)]+[(.016*math.cos(i*math.tau/12),.016*math.sin(i*math.tau/12),2.65) for i in range(12)]
    H.mesh_object('Q03 sharp metal javelin tip',vertices,[(0,1+i,1+(i+1)%12) for i in range(12)],steel,root)
    return {'root':root,'objects':_children(root)}


def build_starting_blocks():
    root=H.empty('Q03.StartBlocks');mat=H.material('Q03 starter metal','#5f6b80');rubber=H.material('Q03 starter dark footplate','#33384c');items=[]
    for lane in range(6):
        pair=H.empty('Q03 lane starting block '+str(lane),root,((lane-2.5)*.95,0,0))
        cuboid('Q03 block center rail',(0,.25,.07),(.08,.9,.08),mat,pair)
        for side,y in ((-1,.05),(1,.50)):
            foot=cuboid('Q03 inclined footplate',(side*.13,y,.14),(.22,.29,.12),rubber,pair);foot.rotation_euler.x=.48
        items.append(pair)
    return {'root':root,'lanes':items,'objects':_children(root)}


def build_cuff_insert(camera):
    def drawing(name,depth):
        d=Drawing(name,camera,depth,(480,270),2.);d.root.location=(0,0,-depth);return d
    ink=H.material('Q03 insert ink','#1e1b2a');skin=H.material('Q03 insert white skin','#eeebed');shade=H.material('Q03 insert lavender skin','#b3acc9');navy=H.material('Q03 insert navy trousers','#2d355b');navylight=H.material('Q03 insert blue pant stripe','#475582')
    bg=drawing('Q03.CuffInsertTrousers',.80);bg.ink=ink
    bg.poly('wide bent trouser silhouette',[(-20,348),(110,282),(235,236),(362,223),(514,244),(670,292),(825,354),(980,437),(980,560),(-20,560)],navy,2.)
    bg.poly('diagonal trouser lit plane',[(365,230),(514,252),(666,300),(862,389),(904,500),(751,405),(581,334),(424,279)],navylight,0)
    bg.stroke('trouser crease',[(-20,433),(117,426),(238,454),(352,460)],ink,1.0)
    hero=drawing('Q03.CuffInsertHeroArm',.76);hero.ink=ink
    hero.poly('white upper forearm',[(188,-20),(343,-20),(351,70),(347,150),(361,275),(384,326),(395,355),(389,377),(396,397),(389,425),(392,454),(388,478),(377,487),(365,485),(359,496),(344,500),(331,489),(320,494),(306,488),(298,472),(282,473),(271,463),(263,446),(260,424),(263,405),(259,376),(259,333),(255,291),(237,219),(218,155),(201,111),(197,61)],skin,2.5)
    hero.poly('lavender forearm edge',[(191,-20),(210,-20),(217,61),(225,106),(246,140),(239,191),(223,151),(207,121),(196,68)],shade,0)
    hero.poly('cuff cast shadow',[(255,291),(360,277),(381,325),(303,343),(265,364)],shade,0)
    hero.poly('finger underside shade',[(262,416),(277,434),(291,435),(301,451),(319,453),(333,464),(350,458),(366,452),(385,427),(391,450),(388,478),(378,487),(366,485),(358,496),(345,499),(330,489),(320,494),(306,488),(298,472),(282,472),(269,461)],shade,0)
    for points in [[(276,416),(271,436),(283,450),(281,469)],[(306,426),(300,445),(303,468)],[(335,430),(335,457),(331,486)],[(365,424),(371,443),(362,477)],[(283,408),(294,351)],[(319,416),(317,350)],[(347,409),(331,349)],[(378,402),(353,347)]]:hero.stroke('hand tendon or finger division',points,ink if len(points)>2 else shade,.9)
    metal=H.material('Q03 insert worn iron','#626570');edge=H.material('Q03 insert iron shade','#3d4353');letter=H.material('Q03 insert engraving','#c8c8ca');rust=H.material('Q03 insert rust','#7c5449');spark=H.material('Q03 insert white chips','#e7e9ee')
    hero.poly('weight iron contour',[(177,177),(392,145),(400,151),(421,290),(413,301),(201,316),(190,308),(178,249),(168,238)],edge,3.)
    hero.poly('worn weight face',[(189,183),(391,153),(413,289),(204,307)],metal,1.5)
    hero.poly('cuff shadow left plane',[(178,180),(211,181),(226,309),(202,314),(190,306)],edge,0)
    hero.poly('hinge outer',[(166,226),(184,223),(190,272),(169,275),(165,266)],edge,2.)
    hero.poly('hinge light pin',[(170,232),(178,231),(183,265),(173,266)],letter,1.)
    hero.stroke('cuff face inset wavering line',[(198,276),(215,287),(239,277),(266,261),(306,267),(333,270),(365,255),(397,268)],letter,1.5)
    rng=random.Random(2323)
    for i in range(45):
        x=rng.uniform(190,401);y=rng.uniform(173,290)
        hero.poly('iron pitting '+str(i),[(x,y),(x+3,y-2),(x+6,y+3),(x+2,y+6)],rust if i%3 else edge,0,False)
    for x,y in [(239,204),(325,172),(397,170),(389,188),(376,264),(412,262),(299,275),(223,292)]:hero.ellipse('round cuff rivet',x,y,6,6,spark,1.)
    data=bpy.data.curves.new('Q03 actual 1000LB lettering','FONT');data.body='1000 LB';data.align_x='CENTER';data.align_y='CENTER';data.size=48*hero.unit;data.extrude=.0003;data.materials.append(letter)
    text=bpy.data.objects.new('Q03 cuff real editable text',data);bpy.context.collection.objects.link(text);text.parent=hero.root;text.location=((302-480)*hero.unit,(270-231)*hero.unit,hero.layer+.004);text.rotation_euler.z=.13;hero.objects.append(text)
    hand=drawing('Q03.CuffInsertGiantHand',.72);hand.ink=ink;warm=H.material('Q03 giant hand chalk skin','#e4c6a8');shadow=H.material('Q03 giant hand lavender shadow','#a696ac');skinmark=H.material('Q03 giant hand warm patches','#c89173');gold=H.material('Q03 insert gold wrist wrap','#d5b34d');goldshade=H.material('Q03 insert gold underside','#8d702d')
    hand.poly('giant forearm and fingers',[(980,-20),(899,-5),(848,21),(785,52),(733,75),(672,98),(624,115),(599,118),(575,110),(558,113),(541,126),(525,144),(501,163),(483,186),(472,205),(468,220),(471,242),(470,270),(479,293),(497,306),(512,302),(524,286),(541,295),(557,285),(560,272),(549,258),(537,246),(532,230),(536,219),(551,213),(568,204),(582,190),(600,186),(590,207),(578,228),(580,247),(598,254),(616,243),(628,214),(639,204),(685,199),(736,186),(783,180),(838,164),(893,151),(943,151),(980,151)],warm,2.5)
    hand.poly('hand underside purple plane',[(474,203),(482,222),(480,247),(484,278),(499,290),(514,292),(505,306),(490,303),(476,291),(470,273),(471,242),(468,223)],shadow,0)
    hand.poly('bent index purple plane',[(533,178),(552,165),(571,158),(595,147),(613,137),(621,148),(612,178),(599,188),(583,188),(570,205),(547,215),(533,225),(536,246),(551,260),(558,279),(542,288),(528,267),(518,244),(516,224),(524,199)],shadow,0)
    hand.poly('forearm underside shade',[(629,209),(687,199),(736,185),(783,180),(838,164),(891,150),(941,150),(980,151),(980,87),(954,86),(928,80),(906,75),(882,90),(853,113),(822,116),(788,124),(752,137),(714,146),(670,157)],shadow,0)
    for points in [[(523,200),(537,190),(550,184)],[(532,230),(544,222),(556,218)],[(572,230),(584,218),(600,221),(607,236)],[(481,273),(490,284),(505,287)],[(536,273),(541,282)]]:hand.stroke('hand joint ink',points,ink,1.)
    hand.poly('broad golden wrist wrap',[(715,78),(784,44),(823,173),(742,190)],gold,2.)
    hand.poly('gold underside',[(734,148),(806,132),(823,173),(742,190)],goldshade,0)
    for i in range(12):hand.stroke('wrap woven vertical',[(721+i*5,79-i*2.4),(747+i*5,181-i*.8)],H.material('Q03 gold wrap threads','#f0d578'),.65,False,False)
    for i in range(9):hand.stroke('wrap woven horizontal',[(722+i*2,84+i*9),(787+i*2,54+i*9)],H.material('Q03 gold wrap cross threads','#b9913f'),.55,False,False)
    for i,(x,y) in enumerate([(573,126),(587,130),(617,128),(632,145),(654,155),(685,150),(505,180),(481,214),(485,260),(607,222)]):
        hand.poly('scattered chalk skin gap '+str(i),[(x,y),(x+5,y-4),(x+9,y+1),(x+3,y+8)],skinmark,0)
    return {'drawings':[bg,hero,hand],'hero':hero,'hand':hand,'objects':[o for d in (bg,hero,hand) for o in [d.root,*d.objects]]}
