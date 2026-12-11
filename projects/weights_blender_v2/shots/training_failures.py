"""Q02 training failures, authored Blender geometry from the supplied MP4.

Coverage [584,903) and [1020,1500), source30fps. Walk [903,1020) remains
owned by main.py. Frames1020..1022 reuse the walk rig/camera without moving
the observed hard cut1023. No images or video planes are loaded in the scene.
Native replay is a technical gate; source visual fidelity remains unapproved.
"""
from __future__ import annotations
import math, random
from array import array
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.characters import build_hero,pose_hero,build_passer,pose_passer,_face_y
from assets.environment_helpers import Batch,Lines,collection,camera,look_at,text,material as EMat
from assets.environments import palette,_school,_tree,_sky,build_academy_track
from assets.bake_helpers import sparse_object_keys,deduplicated_mesh_keys,keyframe_samples
from shots.cuff import rounded_finger,_stroke_samples

SUPPORTED_RANGES=((584,903),(1020,1500))
CONFORM={'fps':30,'supported_ranges':[list(r) for r in SUPPORTED_RANGES],
 'cuts':[584,603,631,647,678,693,738,785,808,903,1023,1062,1197,1224,1246,1266,1292,1310,1327,1374,1422,1471,1493],
 'notes':'Source690..692 is a radial eye effect. Pan/whip blur at630/646 and continuous camera pullback818..834 are not extra cuts. Source1492/1493 confirms a cut to stretching students under umbrellas. Visual and motion approval are separate.'}

def clamp(v):return max(0.,min(1.,v))
def ease(v):v=clamp(v);return v*v*(3-2*v)
def mix(a,b,t):return a+(b-a)*t
def descendants(root):return [root]+[q for c in root.children for q in descendants(c)]

def _mat(name,bright,shade=None):return H.material('Q02 '+name,bright,shade)

def _camera(ctx,eye,target,lens=40,dof=False,focus=None,fstop=4):
    cam=ctx['camera'];cam.location=eye;look_at(cam,target);cam.data.lens=lens
    cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.03;cam.data.clip_end=1000
    cam.data.dof.use_dof=dof;cam.data.dof.focus_distance=focus or (Vector(target)-Vector(eye)).length
    cam.data.dof.aperture_fstop=fstop

def _group(ctx,name,builder):
    if name not in ctx['groups']:
        before=set(bpy.data.objects);root=H.empty('Q02.'+name)
        info=builder(ctx,root) or {};info['root']=root
        objects=list(set(bpy.data.objects)-before)
        info['objects']=objects;ctx['groups'][name]=info
        for o in objects:
            ctx['objects'][o.name]=o
            # A lazily built group must remain absent in earlier native frames.
            o.hide_render=True;o.hide_viewport=True
    return ctx['groups'][name]

def _hide_groups(ctx):
    for g in ctx['groups'].values():
        for o in g['objects']:o.hide_render=True;o.hide_viewport=True

def _show(g):
    for o in g['objects']:o.hide_render=False;o.hide_viewport=False

def _register_mesh(ctx,obj):
    if obj and obj.name not in ctx['deforms']:ctx['deforms'][obj.name]=obj

def _tube(ctx,name,parent,mat,radii,outline=.004):
    tube=H.tube(name,parent,mat,radii,outline)
    _register_mesh(ctx,tube['object']);_register_mesh(ctx,tube['ink'])
    return tube

def _grass_material():
    mat=bpy.data.materials.new('Q02 native grass variation');mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');tex=n.new('ShaderNodeTexNoise')
    geo=n.new('ShaderNodeNewGeometry');mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.8,8,.4)
    l.new(geo.outputs['Position'],mapping.inputs[0]);l.new(mapping.outputs[0],tex.inputs['Vector'])
    tex.inputs['Scale'].default_value=3;tex.inputs['Detail'].default_value=3
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.2;ramp.color_ramp.elements[0].color=H.rgba('#3f6f28')
    ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=H.rgba('#a0c564')
    l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],em.inputs[0]);l.new(em.outputs[0],out.inputs[0]);return mat

BLOCK_FONT={
'A':['01110','11011','11011','11111','11011','11011','11011'],
'C':['01111','11000','11000','11000','11000','11000','01111'],
'E':['11111','11000','11000','11110','11000','11000','11111'],
'F':['11111','11000','11000','11110','11000','11000','11000'],
'G':['01111','11000','11000','11011','11011','11011','01111'],
'H':['11011','11011','11011','11111','11011','11011','11011'],
'I':['11111','01110','01110','01110','01110','01110','11111'],
'L':['11000','11000','11000','11000','11000','11000','11111'],
'M':['11011','11111','11111','11011','11011','11011','11011'],
'N':['11011','11111','11111','11111','11011','11011','11011'],
'O':['01110','11011','11011','11011','11011','11011','01110'],
'P':['11110','11011','11011','11110','11000','11000','11000'],
'R':['11110','11011','11011','11110','11100','11010','11011'],
'S':['01111','11000','11000','01110','00011','00011','11110'],
'T':['11111','01110','01110','01110','01110','01110','01110'],
'U':['11011','11011','11011','11011','11011','11011','01110'],
'W':['11011','11011','11011','11011','11111','11111','11011'],
'Y':['11011','11011','01110','01110','01110','01110','01110'],
'1':['00110','01110','00110','00110','00110','00110','11111'],
'2':['11110','00011','00011','01110','11000','11000','11111'],
'4':['11011','11011','11011','11111','00011','00011','00011']}

def _board_letter(batch,char,x,z,mat,w=.34,h=.33):
    if char==' ':return
    glyph=BLOCK_FONT.get(char,BLOCK_FONT['I'])
    for row,line in enumerate(glyph):
        for col,value in enumerate(line):
            if value=='1':batch.box((x+(col-2)*w/5,-.209,z+(3-row)*h/7),(w/5+.0004,.006,h/7+.0004),mat)

def _umbrella(batch,lines,at,radius,colors):
    x,y,z=at;n=12
    for i in range(n):
        a=i*math.tau/n;b=(i+1)*math.tau/n
        batch.poly([(x,y,z+.30*radius),(x+radius*.60*math.cos(a),y+radius*.60*math.sin(a),z+.19*radius),(x+radius*math.cos(a),y+radius*math.sin(a),z),
                    (x+radius*math.cos(b),y+radius*math.sin(b),z),(x+radius*.60*math.cos(b),y+radius*.60*math.sin(b),z+.19*radius)],colors[i%len(colors)])
        lines.add([(x,y,z+.30*radius),(x+radius*math.cos(a),y+radius*math.sin(a),z)],_mat('umbrella ribs','#565566'),.006)
    batch.cylinder((x,y,z-radius*.9),(x,y,z+.35*radius),.012,_mat('umbrella pole','#54505d'),8)

def _stadium(ctx,root):
    coll=collection('Q02 Stadium');b=Batch('Q02 stadium physical surfaces',coll,root);ln=Lines('Q02 stadium rails',coll,root)
    grass=_grass_material();b.box((0,3,-.04),(150,130,.08),grass)
    track=_mat('wet track red','#9f4035','#82332f');cream=_mat('track white','#e6e1c9');blue=_mat('seat blue','#46649a','#344e7c')
    pale=_mat('stadium cream','#c6c5b8','#a5a7a7');dark=_mat('rail ink','#404958')
    b.box((0,-1.9,.012),(100,7.2,.025),track)
    for yy in [-5.3+i*.87 for i in range(9)]:b.box((0,yy,.032),(100,.035,.018),cream)
    for x in (-4,3,10):b.box((x,17,.008),(.035,34,.016),cream)
    for y in (5,28):b.box((3,y,.008),(14,.035,.016),cream)
    rng=random.Random(41302)
    water=EMat('Q02 actual reflective puddle','#bec7c9','water',.045)
    # Puddles have irregular, concave polygon silhouettes and true reflections.
    for i in range(140):
        x=rng.uniform(-42,42);y=rng.uniform(-5.1,1.5);rx=rng.uniform(.12,1.4);ry=rng.uniform(.035,.25)
        pp=[]
        for j in range(18):
            a=j*math.tau/18;r=rng.uniform(.68,1.16);pp.append((x+rx*math.cos(a)*r,y+ry*math.sin(a)*r,.043))
        b.poly(pp,water)
        if i%3==0:ln.add(pp[:9],cream,.005)
    shirts=[_mat('crowd jacket '+str(i),c) for i,c in enumerate(['#d9c650','#648c83','#b17b67','#60749b','#b8b2a5','#8e9e72'])]
    skins=[_mat('crowd skin '+str(i),c) for i,c in enumerate(['#d9bda2','#af866c','#6e4d3a'])]
    crowd=Batch('Q02 crowd actual heads torsos hands',coll,root)
    for row in range(28):
        yy=10+row*.55;zz=.70+row*.32
        b.box((0,yy,zz-.12),(78,.58,.25),pale)
        for col in range(132):
            x=-39+col*.59
            if col%19 in (0,1):continue
            b.box((x,yy,zz+.18),(.44,.16,.43),blue)
            if row<6 and rng.random()<.76:
                skin=rng.choice(skins);shirt=rng.choice(shirts)
                crowd.ellipsoid((x,yy-.13,zz+.32),(.16,.12,.25),[shirt],8,4)
                crowd.ellipsoid((x,yy-.14,zz+.65),(.10,.09,.13),[skin],8,5)
                if col%7==0 and row%2==0:_umbrella(crowd,ln,(x,yy-.12,zz+.95),.55,[shirt,_mat('umbrella edge','#c6bc91')])
        if row%7==0:ln.add([(-39,yy-.35,zz+.45),(39,yy-.35,zz+.45)],cream,.025)
    for x in range(-39,40,4):
        b.box((x,9.6,1.25),(.07,.07,2.5),dark)
        for z in (.6,1.2,1.7,2.2):ln.add([(x,9.6,z),(x+4,9.6,z)],dark,.019)
    flagcols=[_mat('banner cream','#d5d1b8'),_mat('banner green','#446b5b'),_mat('banner gold','#c0a75f')]
    for i,x in enumerate(range(-36,37,6)):
        b.cylinder((x,10.3,0),(x,10.3,9.6),.055,dark,8)
        b.box((x+.30,10.28,6.65),(.55,.025,4.5),flagcols[i%3])
        # Small runner glyph is native line geometry on each vertical banner.
        glyph=_mat('banner glyph','#eee9d3' if i%3 else '#355485')
        for pts in [[(x+.29,10.25,8.15),(x+.29,10.25,7.78)],[(x+.29,10.25,7.88),(x+.10,10.25,7.68),(x+.06,10.25,7.82)],[(x+.29,10.25,7.82),(x+.45,10.25,7.50)],[(x+.29,10.25,7.78),(x+.10,10.25,7.50)]]:ln.add(pts,glyph,.025)
        crowd.ellipsoid((x+.29,10.25,8.27),(.065,.02,.065),[glyph],8,4)
    # Near grass blades matter in the ankle weight insert.
    blades=Batch('Q02 real foreground grass blades',coll,root)
    for i in range(2600):
        x=rng.uniform(-4,4);y=rng.uniform(3.7,8);h=rng.uniform(.04,.20);w=rng.uniform(.006,.018)
        blades.poly([(x-w,y,.015),(x+w,y,.015),(x+rng.uniform(-.05,.05),y+.015,h)],shirts[1] if i%4==0 else _mat('grass blade vivid','#72a944'))
    # Field benches and training platforms.
    for x in (-9,0,9):
        b.box((x,6,.5),(3,.45,.14),_mat('bench wood','#a97653'))
        for dx in (-1.0,1.):b.box((x+dx,6,.25),(.25,.36,.5),blue)
    for x in (-8,-6.7,-5.4):b.box((x,20,.14),(1,1,.28),blue)
    crowd.finish();blades.finish();b.finish();ln.finish()
    _sky(coll,root,('#c9d0ca','#869ab1'))
    return {'collection':coll}

def _academy(ctx,root):
    coll=collection('Q02 academy frontal');b=Batch('Q02 academy building',coll,root);ln=Lines('Q02 academy linework',coll,root);p=palette()
    # Source front has central entry. Reuse authored school geometry with a
    # local x offset, retaining its masonry/windows rather than an image plane.
    school=H.empty('Q02 academy facade control',root,(-16,-45,0))
    sb=Batch('Q02 school masonry',coll,school);sl=Lines('Q02 school trim',coll,school);_school(sb,sl,p,coll,school)
    sb.finish();sl.finish();grass=_grass_material();b.box((0,-18,-.04),(150,160,.08),grass)
    for x in (-7,7):b.box((x,-15,.012),(.045,40,.025),_mat('field paint','#eee8ce'))
    for y in (-2,-28):b.box((0,y,.012),(14,.045,.025),_mat('field paint','#eee8ce'))
    for i,(x,y) in enumerate([(-18,1),(-23,3),(-28,4),(18,1),(23,3),(28,4)]):_tree(b,p,x,y,5.5,1,921+i)
    # Mount a separate editable gold board in front of the central facade.
    rank=H.empty('Q02 gold ranking board',root,(0,-.72,4.3));gold=_mat('rank gold','#e4b52d','#a87a16');rim=_mat('rank cream edge','#f4df91');ink=_mat('rank ink','#2c2416')
    H.box('Q02 rank outer frame',(0,0,0),(10,.20,4.0),rim,rank,.04,.014)
    H.box('Q02 rank gold inner panel',(0,-.13,0),(9.7,.06,3.72),gold,rank,.02,.007)
    boardlines=Lines('Q02 rank gridded cells',coll,rank)
    for i in range(20):
        x=-4.65+i*.49;boardlines.add([(x,-.18,-1.68),(x,-.18,1.68)],ink,.012)
    for j in range(8):
        z=-1.68+j*.48;boardlines.add([(-4.65,-.18,z),(4.65,-.18,z)],ink,.012)
    boardlines.finish();states=[]
    labels=[['GIANT','GIANT','GIANT','GIANT','MC MILLAN'],['SPRINTER','THROWER','TALL ONE','GIANT','412 OF 412  YOU']]
    for state,rows in enumerate(labels):
        group=H.empty('Q02 rank text state '+str(state),rank)
        letters=Batch('Q02 native block letters '+str(state),coll,group)
        for i,body in enumerate(rows):
            if state==1 and i==4:
                cells={2:'4',3:'1',4:'2',6:'O',7:'F',9:'4',10:'1',11:'2',14:'Y',15:'O',16:'U'}
            else:cells={5+j:char for j,char in enumerate(body)}
            for col,char in cells.items():_board_letter(letters,char,-4.65+(col+.5)*.49,1.29-i*.48,ink)
        letters.finish()
        for row in range(4):
            # Cup trophy silhouette, authored extruded geometry and handles.
            zz=1.29-row*.48
            H.profile('Q02 ranking trophy',[(-.10,.15),(.10,.15),(.075,-.03),(.022,-.08),(.022,-.14),(.11,-.14),(.11,-.18),(-.11,-.18),(-.11,-.14),(-.022,-.14),(-.022,-.08),(-.075,-.03)],.012,ink,group,0,0).location=(2.5,-.22,zz)
            for s in (-1,1):H.stroke('Q02 cup handle',[(2.5+s*.10,-.23,zz+.12),(2.5+s*.16,-.23,zz+.10),(2.5+s*.15,-.23,zz+.00),(2.5+s*.07,-.23,zz-.015)],ink,group,.018)
        states.append(group)
    for x in (-4.5,4.5):b.box((x,-.7,2),(.17,.22,4),p['ink_soft'])
    b.finish();ln.finish();_sky(coll,root,('#b4d9e1','#4e9dc2'))
    return {'collection':coll,'rank':rank,'rank_states':states,'school':school}

def _screen(ctx,px,py,depth=4.):
    f=1920*ctx['camera'].data.lens/36
    return Vector(((px-960)*depth/f,(540-py)*depth/f,-depth))

def _hand_build(ctx,root):
    root.parent=ctx['camera'];skin=_mat('uncovered hand white','#f9f4f5','#afa8cf')
    arm=_tube(ctx,'Q02 uncovered forearm',root,skin,(.10,.10,.085),.003)
    count,around=7,24
    faces=[(k*around+j,k*around+(j+1)%around,(k+1)*around+(j+1)%around,(k+1)*around+j) for k in range(count-1) for j in range(around)]
    faces+=[tuple(reversed(range(around))),tuple((count-1)*around+j for j in range(around))]
    palm=H.mesh_object('Q02 continuous volumetric palm',[(0,0,0)]*(count*around),faces,skin,root)
    ink=H.mesh_object('Q02 palm ink shell',[(0,0,0)]*(count*around),faces,H.outline_material(),root)
    for ob in (palm,ink):
        for f in ob.data.polygons:f.use_smooth=True
        _register_mesh(ctx,ob)
    fingers=[_tube(ctx,'Q02 articulated hand digit '+str(i),root,skin,(.03,.027,.022),.003) for i in range(5)]
    nails=[H.sphere('Q02 small nail '+str(i),(0,0,0),(.015,.022,.002),_mat('nail pale','#d9cedd'),root,.0008,16,10) for i in range(5)]
    wrinkles=[]
    for i in range(7):
        tube=_tube(ctx,'Q02 wrist compression crease '+str(i),root,_mat('wrist crease','#897e9e'),(.0007,.0007,.0007),0)
        wrinkles.append(tube)
    return {'arm':arm,'palm':palm,'palm_ink':ink,'count':count,'around':around,'fingers':fingers,'nails':nails,'wrinkles':wrinkles}

def _hand_pose(ctx,g,centers,widths,digits,arm,depth=4.,radii=None,wrinkles=False):
    f=1920*ctx['camera'].data.lens/36;unit=depth/f
    points=[_screen(ctx,*p,depth) for p in centers]
    for k,c in enumerate(points):
        tangent=(points[min(k+1,len(points)-1)]-points[max(0,k-1)]).normalized()
        across=Vector((-tangent.y,tangent.x,0)).normalized()
        for j in range(g['around']):
            a=j*math.tau/g['around'];r=widths[k]*unit
            direction=across*math.cos(a)*r+Vector((0,0,1))*math.sin(a)*r*.43
            idx=k*g['around']+j
            g['palm'].data.vertices[idx].co=c+direction
            g['palm_ink'].data.vertices[idx].co=c+direction.normalized()*(direction.length+.003)
    for ob in (g['palm'],g['palm_ink']):ob.data.update()
    g['arm']['radii']=tuple(v*unit for v in (widths[0]*1.18,widths[0]*1.02,widths[0]*.93))
    H.update_tube(g['arm'],*[_screen(ctx,*p,depth+.015*i) for i,p in enumerate(arm)])
    for i,(tube,path) in enumerate(zip(g['fingers'],digits)):
        r=(radii or [25,25,23,20,30])[i]*unit;tube['radii']=(r,r*.92,r*.78)
        pts=[_screen(ctx,*p,depth-.01*(j>0)) for j,p in enumerate(path)]
        rounded_finger(tube,pts[0],pts[1],pts[-1],pts[2] if len(pts)==4 else None)
        g['nails'][i].location=pts[-1]+Vector((0,0,r*.70));g['nails'][i].scale=(r/.03,r/.03,r/.03)
        angle=math.atan2(pts[-1].y-pts[-2].y,pts[-1].x-pts[-2].x)
        g['nails'][i].rotation_euler=(0,0,angle-math.pi/2)
    for i,tube in enumerate(g['wrinkles']):
        H.set_visible(tube['object'],wrinkles)
        a=points[0].lerp(points[2],.2+i*.085);b=points[0].lerp(points[2],.2+i*.085)
        tangent=(points[2]-points[0]).normalized();across=Vector((-tangent.y,tangent.x,0))
        p=[a-across*.07+Vector((0,0,.045)),b+Vector((0,0,.056)),a+across*.07+Vector((0,0,.045))]
        H.update_tube(tube,*p)

def _open_hand(ctx,g,f):
    if f<603:
        t=ease((f-584)/18)
        def P(x,y):return (x*1.50-40+120*t,y*1.50+70-175*t)
        centers=[P(x,y) for x,y in [(-80,170),(90,185),(190,200),(250,215),(300,240),(345,265),(380,292)]]
        widths=[v*1.20 for v in [72,64,44,49,57,55,40]]
        digits=[[(330,260),(372,280),(392,332),(387,355)],[(350,270),(400,300),(425,365),(418,395)],[(370,280),(425,320),(450,390),(441,415)],[(386,291),(444,333),(470,409),(463,431)],[(265,245),(267,300),(285,345),(310,350)]]
        digits=[[P(*q) for q in path] for path in digits];arm=[P(-420,150),P(-180,160),P(60,182)]
    else:
        phase=ease((f-650)/24) if f>=647 else 0
        centers=[(450,815),(615,700),(700,635),(805,575),(920,530),(1040,520),(1120,520)]
        widths=[100,77,58,78,86,81,67]
        digits=[[(1000,495),(1200,475),(1395,501),(1470,520)],[(1030,515),(1235,491),(1425,518),(1490,537)],[(1050,535),(1260,516),(1420,541),(1484,553)],[(1060,553),(1230,548),(1380,566),(1445,572)],[(900,565),(1035,631),(1155,688),(1220,687)]]
        arm=[(-230,1220),(160,1010),(575,735)]
        # Repeated flexing compresses the newly uncovered wrist as in647..677.
        if f>=647:
            def P(x,y):return ((x-130)*1.50+40,(y-220+phase*35)*1.25+130)
            centers=[P(*p) for p in centers];digits=[[P(x,y+(45*phase if i==4 else -18*phase)) for x,y in path] for i,path in enumerate(digits)];arm=[P(*p) for p in arm]
            widths=[v*1.45 for v in widths]
    radii=[v*(1.20 if f<603 else 1.25 if f>=647 else 1.0) for v in [29,27,25,21,35]]
    _hand_pose(ctx,g,centers,widths,digits,arm,4.0,radii,wrinkles=f>=647)

def _big_eyes(ctx,root):
    hero=ctx['hero'];root.parent=hero['head_control'];root.location=(0,0,0)
    iris=_mat('large iris purple','#292037','#171322');rim=_mat('eye lavender rim','#a49abb');white=_mat('eye white glint','#fffdfa');ink=_mat('large eye contour','#171323')
    eyes=[];reflections=[]
    for side in (-1,1):
        x=side*.121;z=.025;y=_face_y(x,z)
        e=H.empty('Q02 large expressive eye',root,(x,y-.013,z));eyes.append(e)
        H.sphere('Q02 lavender eyelid surround',(0,.008,0),(.088,.024,.123),rim,e,.0015,36,22)
        H.sphere('Q02 dark glossy iris',(0,-.012,-.012),(.069,.018,.102),iris,e,.002,40,24)
        H.sphere('Q02 pupil interior',(0,-.029,-.013),(.048,.004,.078),ink,e,0,28,18)
        H.sphere('Q02 large white catchlight',(.025,-.036,.060),(.015,.003,.018),white,e,0,24,16)
        H.sphere('Q02 small white catchlight',(-.019,-.035,-.054),(.005,.002,.006),white,e,0,16,10)
        H.stroke('Q02 curved upper lash',[(-.076,-.007,.033),(-.045,-.025,.087),(.008,-.028,.102),(.061,-.009,.060)],ink,e,.005)
        refl=H.empty('Q02 native school reflection',e,(0,-.037,-.015));reflections.append(refl)
        # The tiny scene reflected in the pupil is miniature native geometry.
        # No source frame or rendered texture is embedded in the eye.
        coll=ctx['collection'];b=Batch('Q02 eye reflected miniature campus '+str(side),coll,refl)
        b.ellipsoid((0,0,-.020),(.064,.0015,.070),[_mat('reflected field','#476a2c')],32,16)
        b.box((0,.001,.034),(.11,.002,.045),_mat('reflected brick','#885258'))
        for xx in (-.044,-.022,0,.022,.044):
            for zz in (.023,.043):b.box((xx,-.002,zz),(.013,.001,.012),_mat('reflected window','#73808b'))
        b.box((0,-.003,.027),(.030,.001,.020),_mat('reflected rank','#b9a24a'))
        b.ellipsoid((0,-.008,.007),(.006,.004,.007),[_mat('reflected face','#d5be9e')],10,6)
        b.box((0,-.007,-.005),(.016,.005,.019),_mat('reflected red shirt','#a54246'))
        for s in (-1,1):b.cylinder((s*.004,-.007,-.014),(s*.006,-.007,-.035),.0028,_mat('reflected trousers','#292b42'),6)
        b.finish()
    browmat=_mat('alert brows','#151125')
    brows=[]
    for s in (-1,1):
        pp=[(s*.060,_face_y(s*.060,.102)-.012,.102),(s*.115,_face_y(s*.115,.115)-.012,.115),(s*.173,_face_y(s*.173,.125)-.012,.125)]
        brows.append(H.stroke('Q02 alert eyebrow',pp,browmat,root,.006))
    lid=H.empty('Q02 left tired upper lid',root)
    contour=[(.049*math.cos(math.pi-i*math.pi/20),.064*math.sin(i*math.pi/20)) for i in range(21)]
    H.profile('Q02 lavender half dome upper lid',contour,.014,_mat('tired lid lavender','#bcb3d0','#a499bd'),lid,.003,.0015)
    H.stroke('Q02 lowered upper eyelash',[(-.049,-.012,0),(0,-.018,-.006),(.049,-.012,0)],ink,lid,.003)
    return {'eyes':eyes,'reflections':reflections,'brows':brows,'blink_lid':lid}

def _shaft(ctx,root):
    root.parent=ctx['camera'];coll=ctx['collection'];b=Batch('Q02 pointed shaft actual solid geometry',coll,root)
    cream=_mat('shaft pale wood','#eee0ae','#b8a783');tip=_mat('shaft steel bevel','#aaaeb6','#535573');ink=_mat('shaft dark outline','#211d31')
    b.cylinder((260,0,0),(1600,0,0),20,cream,20)
    n=24;ring=[(260,33*math.cos(i*math.tau/n),33*math.sin(i*math.tau/n)) for i in range(n)]
    for j in range(n):b.poly([(0,0,0),ring[j],ring[(j+1)%n]],tip if j<12 else ink)
    b.poly(ring,tip);b.finish()
    return {}

def _held_shaft_hand(ctx,g,f):
    t=1.0 if f>=738 else 0.0
    # The hand descends with the shaft after the extreme eye close-up.
    dx=80*t;dy=565*t
    def P(x,y):return (x+dx,y+dy)
    # Source710 shows one closed dorsal mass. The three smaller knuckles are
    # ridges along its edge, not long separated loops with visible gaps.
    centers=[P(*p) for p in [(1530,1120),(1490,975),(1450,835),(1405,710),(1385,590),(1380,495),(1385,430)]]
    widths=[86,125,139,161,192,209,170]
    digits=[[(1310,485),(1225,310),(1185,287),(1157,383)],[(1380,495),(1300,355),(1330,338),(1400,385)],[(1460,525),(1410,368),(1450,353),(1510,423)],[(1520,550),(1500,425),(1550,435),(1590,495)],[(1370,715),(1300,595),(1240,517),(1260,505)]]
    digits=[[P(*q) for q in pp] for pp in digits]
    arm=[P(1660,1450),P(1580,1280),P(1500,1080)]
    depth=.76 if f>=738 else .46
    _hand_pose(ctx,g,centers,widths,digits,arm,depth,[30,31,29,27,38])
    for nail in g['nails']:H.set_visible(nail,False)

def _speed(ctx,root):
    root.parent=ctx['camera'];b=Batch('Q02 authored radial speed strokes',ctx['collection'],root);rng=random.Random(2690)
    navy=_mat('eye flash navy','#222039');cream=_mat('eye flash cream','#e2ddc2')
    for i in range(95):
        a=i*math.tau/95+rng.uniform(-.014,.014);d=rng.uniform(70,390);end=rng.uniform(950,1800);w=rng.uniform(.3,12)
        cx,cy=960,540
        pp=[(cx+math.cos(a)*d,cy+math.sin(a)*d),(cx+math.cos(a)*end-math.sin(a)*w,cy+math.sin(a)*end+math.cos(a)*w),(cx+math.cos(a)*end+math.sin(a)*w,cy+math.sin(a)*end-math.cos(a)*w)]
        b.poly([_screen(ctx,x,y,.5) for x,y in pp],navy if i%3 else cream)
    b.finish();return {}

def _seven_segment(parent,at,digit,scale,coll,white=False):
    root=H.empty('Q02 digital '+str(digit),parent,at);root.scale=(scale,)*3
    mat=_mat('time white LED' if white else 'time amber LED','#fff6dc' if white else '#ffba4c');off=_mat('time unlit LED','#373744')
    enabled={'0':'abcedf','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd'}[str(digit)]
    segs={'a':((0,.0,.5),(.40,.025,.065)),'b':((.22,0,.25),(.065,.025,.42)),'c':((.22,0,-.25),(.065,.025,.42)),'d':((0,0,-.5),(.40,.025,.065)),'e':((-.22,0,-.25),(.065,.025,.42)),'f':((-.22,0,.25),(.065,.025,.42)),'g':((0,0,0),(.40,.025,.065))}
    for key,(loc,size) in segs.items():H.box('Q02 seven segment '+key,loc,size,mat if key in enabled else off,root,.017,0)
    return root

def _time_board(ctx,root):
    root.location=(-1.8,.5,1.65);blue=_mat('timing board blue','#234b8e','#173663');ink=_mat('timing panel charcoal','#242530')
    H.box('Q02 timing blue surround',(0,0,0),(3.65,.20,1.27),blue,root,.04,.010)
    H.box('Q02 black digital glass',(0,-.12,0),(3.35,.025,.96),ink,root,.02,.006)
    for x in (-1.30,1.30):H.box('Q02 timing post',(x,.03,-1.0),(.10,.12,1.5),blue,root,.01,.004)
    H.stroke('Q02 stopwatch circle',[(math.cos(j*math.tau/48)*.19-1.18,-.15,math.sin(j*math.tau/48)*.19) for j in range(48)],_mat('timer icon','#ffba4c'),root,.018,True)
    H.stroke('Q02 stopwatch pointer',[(-1.18,-.15,0),(-1.08,-.15,.13)],_mat('timer icon','#ffba4c'),root,.016)
    H.box('Q02 stopwatch crown',(-1.18,-.15,.26),(.10,.03,.035),_mat('timer icon','#ffba4c'),root,.005,0)
    digits=[]
    for number,white in ((40,False),(41,False),(41,True)):
        g=H.empty('Q02 time '+str(number),root)
        _seven_segment(g,(-.21,-.16,0),4,.65,ctx['collection'],white)
        _seven_segment(g,(.32,-.16,0),number%10,.65,ctx['collection'],white);digits.append(g)
    icon=_mat('timer runner icon','#ffba4c')
    for pp in [[(1.28,.15),(1.19,-.02),(1.30,-.15),(1.19,-.30)],[(1.19,-.02),(1.02,-.12),(.95,-.28)],[(1.24,.09),(1.42,.03),(1.48,.16)],[(1.24,.09),(1.07,.12),(.98,.02)]]:
        H.stroke('Q02 time running icon',[(x,-.16,z) for x,z in pp],icon,root,.025)
    H.sphere('Q02 time runner head',(1.31,-.16,.25),(.055,.012,.055),icon,root,0,16,10)
    return {'digits':digits}

def _finals_sign(ctx,root):
    root.location=(-3.0,6.5,2.13);root.scale=(1.3,)*3;ink=_mat('finals sign navy','#222c47');cream=_mat('finals sign lettering','#e9e5d6')
    H.box('Q02 finals days sign',(0,0,0),(2.5,.09,1.1),ink,root,.015,.006)
    for x in (-.8,.8):H.stroke('Q02 finals tripod',[(x-.5,.15,-1.64),(x,.05,-.25),(x+.45,.40,-1.64)],ink,root,.025)
    text('Q02 exact finals label','FINALS!\n21 DAYS',(0,-.06,.02),.33,cream,ctx['collection'],root)
    return {}

def _phone(ctx,root,name,location,scale=1.,open_window=False):
    g=H.empty(name,root,location);g.scale=(scale,)*3
    frame=_mat('phone dark bezel','#25282c');edge=_mat('phone silver edge','#8c8c88');green=_mat('phone screen green','#72944d')
    H.box(name+' metal back',(0,0,0),(.60,.037,.34),edge,g,.025,.003)
    if open_window:
        # An actual opening with transparent glass shows the scene behind it.
        # The geometry-only screen contains no image texture.
        H.set_visible(g.children[0],False)
        for loc,size in [((-.285,0,0),(.03,.035,.34)),((.285,0,0),(.03,.035,.34)),((0,0,.155),(.60,.035,.03)),((0,0,-.155),(.60,.035,.03))]:H.box(name+' frame',loc,size,frame,g,.012,.003)
    else:
        H.box(name+' bezel',(0,-.026,0),(.57,.008,.31),frame,g,.019,0)
        H.box(name+' green screen',(0,-.032,0),(.535,.003,.274),green,g,.015,0)
        for z in (-.09,-.05):H.box(name+' mini track',(0,-.035,z),(.53,.002,.022),_mat('mini phone track','#b75b4e'),g,.001,0)
        for z in (-.074,-.11):H.stroke(name+' track marking',[(-.26,-.038,z),(.26,-.038,z)],_mat('mini white','#eeeddd'),g,.002)
        H.sphere(name+' mini hero head',(.03,-.040,.04),(.023,.003,.025),_mat('mini white','#eeeddd'),g,.001,16,10)
        H.box(name+' mini gold shirt',(.03,-.040,0),(.028,.004,.037),_mat('mini gold','#d5a739'),g,.003,0)
        for s in (-1,1):H.stroke(name+' mini trouser',[(.03,-.040,-.016),(.03+s*.018,-.040,-.060)],frame,g,.006)
    H.sphere(name+' recording light',(-.246,-.044,.118),(.007,.002,.007),_mat('record red','#dc5b54'),g,0,12,8)
    return g

def _spectators(ctx,root):
    coll=ctx['collection'];b=Batch('Q02 foreground spectators',coll,root);rng=random.Random(15836);arms=[];phones=[]
    clothes=[_mat('spectator'+str(i),c,s) for i,(c,s) in enumerate([('#28557e','#1e3a5b'),('#4d8c71','#35644f'),('#bfc5bb','#949f95'),('#a9876b','#7c6255')])]
    skin=_mat('spectator warm hands','#e0bd90','#ad8c71');hair=_mat('spectator hair','#343132')
    for i in range(14):
        x=-7.1+i*1.10+rng.uniform(-.14,.14);y=-5.45+rng.uniform(-.25,.20);z=rng.uniform(.85,1.10)
        b.ellipsoid((x,y,z*.46),(.30,.19,z*.46),[clothes[i%4]],12,6)
        b.ellipsoid((x,y,z+.12),(.14,.13,.19),[skin],12,7);b.ellipsoid((x,y-.045,z+.20),(.150,.14,.18),[hair],12,7)
        arm=_tube(ctx,'Q02 spectator raised sleeve '+str(i),root,clothes[i%4],(.075,.062,.046),.003)
        hand=H.sphere('Q02 spectator hand '+str(i),(0,0,0),(.065,.045,.075),skin,root,.003,20,12)
        phone=_phone(ctx,root,'Q02 spectator phone '+str(i),(0,0,0),.94)
        arms.append((arm,hand,Vector((x+.21,y,z*.75)),i));phones.append(phone)
    b.finish();return {'arms':arms,'phones':phones}

def _pose_spectators(g,f):
    for (arm,hand,base,i),phone in zip(g['arms'],g['phones']):
        v=.02*math.sin((f-836)*.08+i);target=base+Vector((.28,.02,.75+v));elbow=base+Vector((.30,.02,.40+v))
        H.update_tube(arm,base,elbow,target);hand.location=target;phone.location=target+Vector((0,-.02,.12));phone.rotation_euler.z=.08*math.sin(i)

def _car(ctx,root):
    root.location=(0,.45,.05);white=_mat('car diagram chalk','#f2f2df');paths=[
      [(-2.4,1.16),(-2.65,1.30),(-2.50,1.63),(-1.85,1.72),(-.8,2.23),(.65,2.28),(1.72,1.94),(2.42,1.35),(2.35,.94),(1.87,.84)],
      [(-2.4,1.16),(-2.1,.93),(-1.9,.88)], [(-1.1,.87),(1.1,.85)],
      [(-1.45,1.72),(-.65,2.10),(.40,2.13),(1.35,1.83),(-1.45,1.72)],
      [(.40,2.13),(.60,1.77)], [(.60,1.77),(1.62,1.50),(1.80,1.03)],
      [(-2.45,1.42),(-1.85,1.45)],[(1.82,1.65),(2.15,1.41)],[(.8,1.56),(1.15,1.50)]]
    for cx in (-1.55,1.50):
        paths.append([(cx+math.cos(j*math.tau/32)*.43,.88+math.sin(j*math.tau/32)*.43) for j in range(33)])
        paths.append([(cx+math.cos(j*math.tau/32)*.28,.88+math.sin(j*math.tau/32)*.28) for j in range(33)])
    items=[]
    for i,path in enumerate(paths):
        samples=_stroke_samples(path,48);n=len(samples);around=6
        faces=[(j*around+k,j*around+(k+1)%around,(j+1)*around+(k+1)%around,(j+1)*around+k) for j in range(n-1) for k in range(around)]
        mesh=H.mesh_object('Q02 car chalk stroke '+str(i),[(0,0,0)]*(n*around),faces,white,root);_register_mesh(ctx,mesh);items.append((mesh,samples,i))
    return {'items':items}

def _pose_car(g,f,hero_x):
    g['root'].location.x=hero_x+.4
    for ob,points,i in g['items']:
        reveal=clamp((f-(1097+i*4))/max(12,43-i))
        H.set_visible(ob,reveal>0)
        for j,(x,z) in enumerate(points):
            idx=min(j,int(reveal*(len(points)-1)));xx,zz=points[idx]
            for k in range(6):
                a=k*math.tau/6;ob.data.vertices[j*6+k].co=(xx,math.cos(a)*.008,zz+math.sin(a)*.008)
        ob.data.update()

def _pullup(ctx,root):
    coll=ctx['collection'];b=Batch('Q02 blue pull-up apparatus',coll,root);ln=Lines('Q02 bar support details',coll,root)
    blue=_mat('pullup blue','#325d9d','#203f77');edge=_mat('pullup silver','#aab3c1','#737e96');cream=_mat('pullup endcaps','#ddd9c6')
    for side in (-1,1):
        for y in (-.65,.65):b.cylinder((side*2.15,y,.06),(side*1.82,0,2.70),.10,blue,8)
        b.box((side*1.82,0,2.70),(.26,.30,.17),cream)
    b.box((0,0,.06),(5.0,2.0,.12),_mat('landing blue mat','#426b8c','#264762'))
    bar=_tube(ctx,'Q02 bent pull-up steel',root,edge,(.037,.037,.037),.003)
    # Visible collars at the points where the rod bends under load.
    collars=[]
    for x in (-.70,.70):
        c=H.box('Q02 bar mechanical collar',(x,0,2.65),(.09,.12,.12),edge,root,.01,.002);collars.append(c)
        H.sphere('Q02 bar bolt',(0,-.065,0),(.025,.009,.025),cream,c,0,16,10)
    b.finish();ln.finish()
    bird=H.empty('Q02 perched grey bird',root)
    birdmat=_mat('bird grey','#82949e','#566a7d');H.sphere('Q02 bird body',(0,0,0),(.15,.08,.11),birdmat,bird,.003,24,14)
    H.sphere('Q02 bird head',(.105,-.01,.07),(.075,.06,.075),birdmat,bird,.003,20,12)
    H.sphere('Q02 bird eye',(.13,-.064,.087),(.013,.005,.015),_mat('bird eye','#d7d9cc'),bird,.001,12,8)
    H.sphere('Q02 bird pupil',(.133,-.071,.087),(.005,.002,.007),_mat('bird pupil','#202b37'),bird,0,12,8)
    H.profile('Q02 bird beak',[(.16,.075),(.24,.06),(.16,.035)],.06,_mat('bird beak','#bfb89d'),bird,.002,.001)
    for yy in (-.035,.035):H.stroke('Q02 bird toes',[(.02,yy,-.10),(.06,yy,-.15),(.11,yy,-.15)],_mat('bird feet','#6f6977'),bird,.008)
    dust=[]
    for i in range(18):
        ob=H.sphere('Q02 landing dust '+str(i),(0,0,0),(.13,.08,.11),_mat('landing dust','#f4f0e4','#cfccd9'),root,0,16,10);dust.append(ob)
    return {'bar':bar,'collars':collars,'bird':bird,'dust':dust}

def _clipboard(ctx,root):
    root.parent=ctx['camera'];root.location=_screen(ctx,1150,850,2.7);root.rotation_euler=(-math.pi/2,0,-.06);root.scale=(1.30,.95,.95)
    wood=_mat('clipboard brown','#a47b5b','#6e5147');paper=_mat('clipboard warm paper','#f3ecd5');ink=_mat('clipboard pencil','#393237')
    H.box('Q02 clipboard board',(0,0,0),(1.30,.045,1.45),wood,root,.035,.006)
    H.box('Q02 clipboard sheet',(0,-.032,0),(1.15,.008,1.25),paper,root,.005,.002)
    H.box('Q02 clipboard metal clip',(0,-.04,.64),(.42,.05,.11),_mat('clip steel','#a6afbe'),root,.018,.002)
    for j in range(4):H.stroke('Q02 ruled paper line',[(-.54,-.04,.47-j*.15),(.54,-.04,.47-j*.15)],_mat('paper ruling','#aaa2b4'),root,.002)
    for row,count in enumerate((18,23,16)):
        z=.50-row*.15
        H.stroke('Q02 event squiggle',[(-.50,-.046,z),(-.465,-.046,z+.02),(-.43,-.046,z-.005),(-.39,-.046,z+.02),(-.35,-.046,z)],ink,root,.003)
        for i in range(count):
            x=-.26+i*.028+(i//5)*.020
            if i%5<4:H.stroke('Q02 actual tally',[(x,-.046,z-.02),(x+.012,-.046,z+.055)],ink,root,.003)
            else:H.stroke('Q02 tally diagonal',[(x-.12,-.046,z-.008),(x+.006,-.046,z+.040)],ink,root,.003)
    H.stroke('Q02 result box',[(.03,-.043,-.10),(.49,-.043,-.10),(.49,-.043,-.49),(.03,-.043,-.49)],_mat('paper ruling','#aaa2b4'),root,.003,True)
    grade=text('Q02 drawn failure grade','C',(.26,-.047,-.30),.30,ink,ctx['collection'],root)
    # Pull-up exercise icon is actual line mesh on the paper.
    H.stroke('Q02 paper bar',[(-.51,-.046,-.26),(-.51,-.046,-.12),(-.24,-.046,-.12),(-.24,-.046,-.26)],ink,root,.009)
    H.sphere('Q02 paper icon head',(-.37,-.048,-.24),(.034,.003,.034),ink,root,0,16,10)
    for pp in [[(-.37,-.27),(-.39,-.40),(-.40,-.51)],[(-.37,-.31),(-.32,-.51)],[(-.38,-.28),(-.30,-.20),(-.30,-.12)],[(-.39,-.31),(-.43,-.37)]]:H.stroke('Q02 paper exercise',[(x,-.048,z) for x,z in pp],ink,root,.016)
    hand=H.empty('Q02 clipboard writing hand',root,(.48,-.10,-.15));skin=_mat('clipboard warm hand','#e6bf92','#b08477')
    H.sphere('Q02 clipboard palm',(0,0,0),(.16,.055,.14),skin,hand,.003,28,18)
    for i in range(3):H.sphere('Q02 clipboard bent finger',(-.02-i*.043,-.05,.07+i*.023),(.042,.038,.075),skin,hand,.003,20,12)
    H.sphere('Q02 clipboard thumb',(-.16,-.04,-.04),(.075,.04,.09),skin,hand,.003,20,12)
    pencil=H.empty('Q02 writing pencil',hand,(-.08,-.09,.06));pencil.rotation_euler.y=math.pi/2
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.015,radius2=0,depth=.08);tip=bpy.context.object;tip.name='Q02 pencil graphite tip';tip.parent=pencil;tip.location=(0,0,-.24);tip.data.materials.append(ink)
    H.stroke('Q02 pencil yellow barrel',[(0,0,-.20),(0,0,.24)],_mat('pencil gold','#b3943f'),pencil,.018)
    for ob in root.children:
        if ob.name.startswith(('Q02 result box','Q02 paper bar','Q02 paper icon','Q02 paper exercise','Q02 drawn failure')):ob.location.z+=.18
    hand.location.z=.04
    return {'grade':grade,'hand':hand,'pencil':pencil}

def _reflection_floor(ctx,root):
    coll=ctx['collection'];b=Batch('Q02 track puddle reflection geometry',coll,root)
    red=_mat('reflection wet track','#a25343','#7b3c38');water=EMat('Q02 rank true mirror puddle','#c3c8c5','water',.018)
    b.box((0,-8,-.05),(32,18,.10),red)
    # Large genuine water surface, occluded by irregular red asphalt islands.
    b.poly([(-7,-12,.018),(7,-12,.018),(7,-2,.018),(-7,-2,.018)],water)
    eye=Vector((0,-8,2));rot=(Vector((0,-5.4,0))-eye).to_track_quat('-Z','Y').to_matrix();focal=1920*38/36
    def ground(px,py,z=.024):
        ray=rot@Vector(((px-960)/focal,(540-py)/focal,-1));return eye+ray*((z-eye.z)/ray.z)
    outlines=[
      [(-200,-200),(2120,-200),(2120,170),(1610,190),(1470,120),(1360,190),(1190,220),(1040,450),(960,680),(820,720),(680,600),(620,330),(440,235),(280,310),(150,430),(-200,465)],
      [(2120,360),(1770,430),(1640,560),(1460,610),(1530,850),(1760,1020),(2120,1000)],
      [(-200,970),(100,930),(260,1020),(540,1120),(-200,1300)]]
    for path in outlines:b.poly([ground(*p) for p in path],red)
    for yy in (20,145,280,550):b.poly([ground(-200,yy,.030),ground(2120,yy,.030),ground(2120,yy+5,.030),ground(-200,yy+5,.030)],_mat('reflection white track marks','#e6e1cc'))
    b.finish();shoe_root=H.empty('Q02 actual POV shoes',root);shoes=[]
    for side in (-1,1):
        foot=H.empty('Q02 POV shoe '+str(side),shoe_root,(side*.29,-7.3,.15));foot.rotation_euler.z=math.pi;shoes.append(foot)
        tan=_mat('POV tan shoe','#bfbba4','#928f83');sole=_mat('POV shoe dark rim','#393b4c');navy=_mat('POV blue trousers','#343d60','#202942')
        H.sphere('Q02 shoe sole',(0,0,0),(.20,.41,.08),sole,foot,.004,36,20)
        H.sphere('Q02 tan upper',(0,-.04,.065),(.176,.34,.14),tan,foot,.004,36,22)
        H.box('Q02 shoe tongue',(0,-.08,.19),(.14,.32,.027),_mat('POV tongue','#aaa48e'),foot,.02,.002)
        for j in range(6):H.stroke('Q02 real shoe lace',[(-.067,-.22+j*.049,.210),(.068,-.19+j*.049,.210)],_mat('POV cream laces','#f1ead7'),foot,.005)
        H.box('Q02 POV trouser cuff',(0,.29,.18),(.30,.35,.26),navy,foot,.035,.004)
        H.box('Q02 POV ankle weight',(0,.32,.20),(.38,.24,.23),_mat('POV worn steel','#5a5c68','#343848'),foot,.015,.003)
    ripples=[]
    for i in range(6):
        rootr=H.empty('Q02 authored water ripple '+str(i),root)
        H.stroke('Q02 ripple ring',[(math.cos(j*math.tau/64),math.sin(j*math.tau/64),0) for j in range(64)],_mat('puddle ripple cream','#e7e4c9'),rootr,.007,True)
        ripples.append(rootr)
    return {'shoes':shoes,'ripples':ripples}

def _tablet(ctx,root):
    root.parent=ctx['camera'];root.location=_screen(ctx,960,560,2.8);root.rotation_euler=(-math.pi/2,0,0);root.scale=(2.3,)*3
    # Modelled screen contents remain native geometry. A little stand-in scene
    # is kept inside the screen so the physical tablet remains opaque.
    phone=_phone(ctx,root,'Q02 foreground recording tablet',(0,0,0),1.0)
    target=H.empty('Q02 tablet target',root,(.03,-.047,.03));red=_mat('tablet target red','#c7472e')
    for r in (.027,.047):H.stroke('Q02 target circle',[(r*math.cos(j*math.tau/40),0,r*math.sin(j*math.tau/40)) for j in range(40)],red,target,.004,True)
    for side in (-1,1):
        H.stroke('Q02 tablet aim cross',[(side*.020,0,0),(side*.070,0,0)],red,target,.003)
        H.stroke('Q02 tablet aim vertical',[(0,0,side*.020),(0,0,side*.070)],red,target,.003)
    coinroot=H.empty('Q02 tablet gold counters',root);gold=_mat('tablet coins','#e7bb45')
    for i in range(5):
        x=.19+(i%2)*.028;z=-.03+(i//2)*.029
        H.sphere('Q02 tablet coin',(x,-.048,z),(.018,.003,.018),gold,coinroot,.001,16,10)
        text('Q02 coin star','+', (x,-.052,z),.022,_mat('coin dark','#99732f'),ctx['collection'],coinroot)
    warm=_mat('tablet holding hand','#ddbc91','#a87e68')
    H.sphere('Q02 tablet foreground hand',(.02,-.03,-.25),(.075,.044,.12),warm,root,.004,28,18)
    for i in range(4):H.sphere('Q02 tablet fingers',(i*.027-.03,-.06,-.17),(.021,.028,.043),warm,root,.002,20,12)
    H.box('Q02 tablet sleeve',(.03,0,-.43),(.18,.13,.22),_mat('tablet sleeve','#dadad1','#b1b6b0'),root,.02,.004)
    return {'target':target,'coins':coinroot}

def _splash(ctx,root):
    white=_mat('walking splash white','#e8ece7');items=[]
    for i in range(30):
        ob=H.sphere('Q02 walking water droplet '+str(i),(0,0,0),(.012,.007,.025),white,root,0,12,8);items.append(ob)
    rings=[]
    for i in range(4):
        ob=H.stroke('Q02 foot splash ring '+str(i),[(math.cos(j*math.tau/40),math.sin(j*math.tau/40),0) for j in range(40)],white,root,.006,True);rings.append(ob)
    return {'items':items,'rings':rings}

def _splash_pose(g,hero,f):
    root=hero['root'];speed=hero.get('_side_speed',0.);stride=speed*20*.51/2
    def event(side,lag=0):
        offset=0 if side==1 else 10;contact=824+offset+math.floor((f-824-offset)/20)*20-20*lag
        age=(f-contact)/30
        origin=Vector(root.location)-Vector((speed*(f-contact),0,0))
        local=Vector((side*.13*root.scale.x,-stride*root.scale.y,.015*root.scale.z))
        anchor=origin+root.rotation_euler.to_matrix()@local
        return anchor,age
    for i,ob in enumerate(g['items']):
        s=1 if i%2 else -1;a=(i//2)*2.399;anchor,age=event(s)
        z=.025+.68*age-2.0*age*age;ob.location=anchor+Vector((math.cos(a)*age*.65,math.sin(a)*age*.50,z));ob.scale=(max(0,1-age/.36),)*3
        H.set_visible(ob,age<.36 and z>.015)
    for i,ob in enumerate(g['rings']):
        s=1 if i%2 else -1;anchor,age=event(s,i//2);ob.location=anchor
        r=.10+age*1.40;ob.scale=(r,r,1);ob.data.bevel_depth=max(.0005,.006*(1-age/.72));H.set_visible(ob,age<.72)

def _athlete(ctx,name):
    rig=build_passer(name);skin=_mat(name+' brown skin','#9a6c4d','#634835');green=_mat(name+' green singlet','#4b9675','#2b6752')
    for arm in rig['arms'].values():
        arm['object'].data.materials[0]=skin;arm['radii']=(.10,.085,.065)
    for ob in rig['objects']:
        if ob.type=='MESH' and 'person_skin' in ''.join(m.name for m in ob.data.materials if m):ob.data.materials[0]=skin
        if ob.name.startswith(('Blue tracksuit jacket','Cream shirt insert','Jacket','Passer round club badge','Badge')):H.set_visible(ob,False)
    torso=H.profile(name+' sleeveless green torso',[(-.26,1.62),(-.14,1.70),(-.09,1.60),(.09,1.60),(.14,1.70),(.26,1.62),(.23,1.12),(-.23,1.12)],.25,green,rig['body'],.015,.004)
    H.set_visible(rig['cup'],False)
    for piping in rig['piping'].values():H.set_visible(piping['arms'],False)
    rig['objects']=descendants(rig['root']);rig['base_visibility']={o.name:o.hide_render for o in rig['objects']}
    return rig

def _add_rig(ctx,rig):
    ctx['rigs'].append(rig)
    rig['objects']=descendants(rig['root']);rig.setdefault('base_visibility',{o.name:o.hide_render for o in rig['objects']})
    for ob in rig['objects']:
        ctx['objects'][ob.name]=ob
        ob.hide_render=True;ob.hide_viewport=True
    for ob in rig['deform_meshes']:_register_mesh(ctx,ob)

def _restore_rig(rig,visible=True):
    for o in rig['objects']:
        hidden=not visible or rig['base_visibility'].get(o.name,False)
        o.hide_render=hidden;o.hide_viewport=hidden

def _hand_background(ctx,root):
    coll=ctx['collection'];b=Batch('Q02 hand field wall and broken screen',coll,root);ln=Lines('Q02 hand background detail',coll,root)
    cream=_mat('hand background limestone','#d3c9ad','#b6b29f');blue=_mat('broken board frame','#345b92');navy=_mat('broken board black','#293247')
    b.box((0,8,-.04),(100,100,.08),_grass_material());b.box((0,14,2.0),(45,.7,4),cream)
    for i in range(15):
        x=-22+i*3;ln.add([(x,13.64,0),(x,13.64,4)],_mat('limestone joint','#bcb59e'),.008)
    b.box((0,13.61,2.0),(45,.015,.05),_mat('limestone joint','#bcb59e'))
    board=H.empty('Q02 damaged stadium board',root,(4,13.3,5.8))
    H.box('Q02 damaged screen case',(0,0,0),(8,.4,3.5),blue,board,.04,.015)
    H.box('Q02 damaged screen dark face',(0,-.22,0),(7.6,.04,3.15),navy,board,.03,0)
    for pp in [[(-3.6,-1.3),(-2.4,-.6),(-1.2,-.3),(.2,.25),(1.5,.35),(3.3,1.3)],[(-2.4,-.6),(-1.2,-.8),(-.6,-1.25)],[(.2,.25),(.4,.8),(1.1,1.2)]]:
        H.stroke('Q02 broken screen fracture',[(x,-.26,z) for x,z in pp],_mat('fractured glass','#d6dde1'),board,.025)
    for x in (-9,0,9):
        b.cylinder((x,11,0),(x,11,7),.045,blue,8);b.box((x,11,1),(.18,.18,2),blue)
    b.poly([(3,-4,.02),(14,-4,.02),(8,12,.02),(3,12,.02)],_mat('hand track red','#a54e35'))
    for x in (-5,-3,-1):b.box((x,5,.3),(1.4,.8,.6),blue)
    # Real grass, lit with authored stepped material, in the ankle insert.
    rng=random.Random(2631);gmats=[_mat('close grass '+str(i),c) for i,c in enumerate(('#80b743','#4b7f32','#9dc660','#5b963c'))]
    for i in range(1900):
        x=rng.uniform(-1.5,1.5);y=rng.uniform(-1.5,2);h=rng.uniform(.055,.23);w=rng.uniform(.004,.012)
        b.poly([(x-w,y,.015),(x+w,y,.015),(x+rng.uniform(-.03,.03),y+.01,h)],gmats[i%4])
    b.finish();ln.finish();_sky(coll,root,('#c2e2e7','#258dca'))
    return {'board':board}

def _stage(ctx,name):
    builders={'stadium':_stadium,'academy':_academy,'hand_background':_hand_background}
    g=_group(ctx,name,builders[name]);_show(g);return g

def _hero_pose(ctx,root=(0,0,0),yaw=0,**kw):
    hero=ctx['hero'];_restore_rig(hero)
    pose={'root':root,'yaw':yaw,'mouth':'closed','left_hand':(.335,-.01,.785),'right_hand':(-.335,-.01,.785)};pose.update(kw)
    pose_hero(hero,pose);return hero

def _walk_side(ctx,f,root_x=0,root_y=0):
    p=(f-824)*math.tau/20
    speed=5/74 if f<903 else .007 if 1062<=f<1197 else .02 if 1197<=f<1224 else 0.
    stride=speed*20*.51/2
    def foot(side):
        offset=0 if side==1 else 10;start=824+offset+math.floor((f-824-offset)/20)*20
        u=(f-start)/20
        if u<=.51:return (side*.13,-stride+speed*(f-start),0.)
        phase=(u-.51)/.49
        return (side*.13,mix(stride,-stride,ease(phase)),.045*math.sin(math.pi*phase)**1.3)
    # Root travel and stance offsets cancel in world space. Feet and old
    # ripples stay planted after the camera/character turn has completed.
    hero=_hero_pose(ctx,(root_x,root_y,0),math.pi/2,
      hip_bob=.01+.009*math.sin(2*p),left_foot=foot(1),right_foot=foot(-1),
      left_hand=(.31,-.01+.035*math.sin(p),.79),right_hand=(-.31,-.01-.035*math.sin(p),.79),
      left_elbow_pole=(.40,-.25,1),right_elbow_pole=(-.40,-.25,1),head_tilt=.04,head_yaw=-.70,mouth='clenched')
    hero['_side_speed']=speed
    return hero

def _eyes_mode(ctx,f):
    g=_group(ctx,'expressive_eyes',_big_eyes);_show(g)
    hero=ctx['hero'];H.set_visible(hero['features']['eyes'],False)
    for ob in hero['objects']:
        if ob.name.startswith('Tired eyebrow') or (f<808 and ob.name.startswith(('Pink cheek','Sweat drop'))):H.set_visible(ob,False)
    normal=738<=f<785;size=.50 if normal else .48 if f>=808 else .54
    spread=.68 if normal else .85 if f>=808 else 1.0
    for i,e in enumerate(g['eyes']):
        x=(-1 if i==0 else 1)*.121*spread+(.025 if normal or f>=808 else 0.)
        blink=.60*ease((f-795)/10) if 795<=f<808 and i==0 else (.60 if f>=808 and i==0 else 0.)
        z=.025;e.location=(x,_face_y(x,z)-.013,z)
        e.scale=(size,size,size*(1-blink))
        if i==0:
            g['blink_lid'].location=(x,_face_y(x,.037)-.040,.037)
            g['blink_lid'].scale=(size/.54,size/.54,max(.01,blink/.60)*size/.54)
            H.set_visible(g['blink_lid'],blink>.01)
    for i,r in enumerate(g['reflections']):H.set_visible(r,i==0 and not normal)
    return g

def _build_rank_extras(ctx,root):
    coll=ctx['collection'];b=Batch('Q02 rank umbrellas and waiting students',coll,root);ln=Lines('Q02 rank umbrella ribs',coll,root)
    cols=[_mat('rank student'+str(i),c) for i,c in enumerate(('#637c8a','#9d715a','#6b8e63','#b7a77e','#6d879c'))];skin=_mat('rank crowd skin','#c3a17e')
    for i in range(9):
        x=-5.7+i*1.4;y=-2.6+(i%3)*.30
        b.ellipsoid((x,y,.83),(.18,.11,.4),[cols[i%5]],12,6)
        b.ellipsoid((x,y,1.43),(.12,.11,.16),[skin],12,8)
        for s in (-1,1):b.cylinder((x+s*.09,y,.53),(x+s*.10,y,.06),.065,cols[(i+1)%5],8)
        if i%3==0:_umbrella(b,ln,(x,y,1.8),.8,[cols[i%5],_mat('rank umbrella yellow','#cbb147')])
    b.finish();ln.finish();return {}

def _stretching_students(ctx,root):
    variants=[
      (-2.7,.20,'#338f94','#236469','#8a624a',1.00,'long'),
      (-1.65,0,'#e4e4d6','#b2c2bf','#e2bd9d',1.00,'long'),
      (-.65,.0,'#c46c65','#8d4a49','#ead3b8',1.12,'short'),
      (.40,.15,'#dbbf43','#a28d32','#9b704b',1.02,'hood'),
      (1.48,.12,'#3c6fae','#244d89','#9c7c5a',1.08,'long'),
      (2.60,.12,'#539369','#316e4b','#dbc09d',1.02,'cap'),
      (-2.2,.9,'#41a0aa','#277985','#b99574',.94,'short'),
      (-.05,.95,'#778aa0','#506078','#b78962',1.04,'short'),
      (1.0,1.0,'#7f91b1','#52678b','#c4a682',.94,'short')]
    rigs=[];coll=ctx['collection'];b=Batch('Q02 student umbrellas',coll,root);ln=Lines('Q02 student umbrella edges',coll,root)
    for i,(x,y,color,shade,skinhex,scale,style) in enumerate(variants):
        rig=build_passer('Q02 stretching student '+str(i));rig['root'].parent=root
        jacket=_mat('student jacket '+str(i),color,shade);skin=_mat('student skin '+str(i),skinhex,'#9d7e6a' if i%2 else '#6f5045')
        for ob in descendants(rig['root']):
            if ob.type!='MESH':continue
            for slot,mat in enumerate(ob.data.materials):
                if mat and 'Passer warm skin' in mat.name:ob.data.materials[slot]=skin
            if ob.name.startswith('Blue tracksuit jacket'):ob.data.materials[0]=jacket
        for arm in rig['arms'].values():arm['object'].data.materials[0]=jacket
        for piping in rig['piping'].values():H.set_visible(piping['arms'],False)
        H.set_visible(rig['cup'],False)
        if style=='long':
            hair=_mat('student long dark hair '+str(i),'#433735','#29252c')
            obj=H.profile('Q02 long hair silhouette',[(-.13,.10),(-.12,-.03),(-.16,-.28),(-.10,-.32),(-.05,-.15),(.05,-.15),(.11,-.32),(.16,-.28),(.12,-.02),(.12,.10)],.13,hair,rig['head_control'],.012,.003)
            obj.location.y=.045
        elif style=='hood':
            hood=H.profile('Q02 gold rain hood',[(-.20,-.11),(-.17,.14),(-.10,.21),(.10,.21),(.17,.14),(.20,-.11),(.10,-.16),(.09,.11),(-.09,.11),(-.10,-.16)],.18,jacket,rig['head_control'],.01,.003);hood.location.y=.035
        elif style=='cap':
            H.sphere('Q02 student cap crown',(0,.01,.13),(.13,.10,.07),_mat('cap taupe','#9d9e8e','#737b73'),rig['head_control'],.003,24,14)
            H.box('Q02 student cap visor',(0,-.105,.105),(.27,.13,.025),_mat('cap taupe','#9d9e8e','#737b73'),rig['head_control'],.02,.002)
        rig['objects']=descendants(rig['root']);rig['base_visibility']={o.name:o.hide_render for o in rig['objects']}
        _add_rig(ctx,rig);rigs.append({'rig':rig,'base':(x,y,0),'scale':scale,'i':i})
    for x,y,z,col in [(-1.65,.18,2.55,'#268694'),(.1,1.0,2.20,'#dfbb41'),(2.15,.25,2.55,'#d87868')]:
        _umbrella(b,ln,(x,y,z),.88,[_mat('group umbrella '+col,col),_mat('group umbrella edge '+col,col)])
    # The source shows grass under these students and a distant stadium below
    # an overcast sky. This is a separate physical view, not the wet side track.
    b.box((0,20,-.04),(150,150,.08),_grass_material())
    pale=_mat('stretch far concrete','#bac5c3');blue=_mat('stretch far stands','#687f96')
    for row in range(9):b.box((0,35+row*.5,.4+row*.22),(90,.54,.35),blue if row%2 else pale)
    rng=random.Random(21493)
    for i in range(1700):
        x=rng.uniform(-5,5);y=rng.uniform(-1,6);h=rng.uniform(.035,.10);w=rng.uniform(.002,.007)
        b.poly([(x-w,y,.012),(x+w,y,.012),(x+rng.uniform(-.025,.025),y+.01,h)],_mat('stretch grass tips','#719147'))
    b.finish();ln.finish();_sky(coll,root,('#d8d5bf','#8293a8'));return {'rigs':rigs}

def _pose_students(g,f):
    for info in g['rigs']:
        rig=info['rig'];i=info['i'];_restore_rig(rig)
        left=(.10,-.15,1.20);right=(-.10,-.18,1.20)
        if i in (1,6):left=(.02,-.16,1.43);right=(-.73,-.02,1.44)
        elif i==2:
            u=ease((f-1493)/6);right=(-.12,-.18,mix(1.72,1.16,u));left=(.18,-.12,1.1)
        elif i==3:left=(.035,-.29,1.35);right=(-.035,-.29,1.35)
        elif i==4:left=(.61,-.05,1.74);right=(.09,-.27,1.51)
        elif i==5:left=(.27,-.15,1.25);right=(-.34,-.18,1.38)
        pose_passer(rig,{'root':info['base'],'scale':info['scale'],'left_hand':left,'right_hand':right})
        H.set_visible(rig['cup'],False)

def build_scene():
    ctx={'groups':{},'objects':{},'deforms':{},'cache':{},'mesh_pool':{},'transform_cache':{1:{}},'transform_pool':{},'property_cache':{},'rigs':[],'collection':collection('Q02 training failures')}
    cam=camera('Q02 conformed camera',(0,-8,1.8),(0,0,1.2),40,ctx['collection']);ctx['camera']=cam;ctx['objects'][cam.name]=cam;bpy.context.scene.camera=cam
    hero=build_hero('Q02 Hero');passer=build_passer('Q02 Coach')
    ctx['hero']=hero;ctx['passer']=passer;_add_rig(ctx,hero);_add_rig(ctx,passer)
    # A separate brown-skinned green-shirt athlete occupies the foreground1310.
    ctx['athlete']=None
    for rig in ctx['rigs']:_restore_rig(rig,False)
    ctx['range']=[list(r) for r in SUPPORTED_RANGES];return ctx

def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not any(a<=f<b for a,b in SUPPORTED_RANGES):raise ValueError('training_failures covers [584,903) and [1020,1500) only')
    _hide_groups(ctx)
    for rig in ctx['rigs']:_restore_rig(rig,False)
    cam=ctx['camera'];cam.data.dof.use_dof=False;cam.rotation_mode='XYZ';cam.data.lens=40
    for cuff in ctx['hero']['cuffs'].values():
        for ob in descendants(cuff['root']):
            if ob.type=='FONT':ob.scale=(1.6,1.6,1.6) if 619<=f<647 else (1,1,1)
    receipt={'source_frame':f,'visual_approved':False,'ai_images_used':False}
    if 1020<=f<1023:
        # Reuse the already authored walk scene and pose at the actual source boundary.
        import main
        from shots import walk_fx
        def bridge_builder(c,root):
            before=set(bpy.data.objects);env=build_academy_track('Q02 walk bridge')
            water=walk_fx.build(main.hero_root)
            return {'env':env,'water':water}
        g=_group(ctx,'walk_bridge',bridge_builder);_show(g)
        _restore_rig(ctx['hero']);_restore_rig(ctx['passer'])
        for rig in (ctx['hero'],ctx['passer']):
            # Other training cuts parent optional expressive eyes to this rig.
            # The exact walk pose must keep those added descendants hidden.
            for ob in main.rig_objects(rig):rig['base_visibility'].setdefault(ob.name,True)
        main.pose_scene(f,ctx['hero'],ctx['passer'],cam,pose_hero,pose_passer);walk_fx.evaluate(g['water'],f)
        # walk_fx consists of keyed transforms; the generic object bake below
        # includes its native geometry and visibility.
        receipt['shot']='walk continuation to source cut1023'
    elif f<678:
        background=_stage(ctx,'hand_background');background['board'].location=(10 if f<603 else -6,13.3,6.4);background['board'].scale=(1.6,)*3
        if f<619 or f>=647:
            _camera(ctx,(0,-8,1.8),(0,4,2.1),40,True,4.,1.4)
            g=_group(ctx,'uncovered_hand',_hand_build);_show(g);_open_hand(ctx,g,f)
            if 603<=f<619:
                # Source613..618 whips down; the weighted wrist first resolves619.
                t=ease((f-613)/5);g['root'].location=(0,2*t,0)
                if f>=614:cam.data.dof.focus_distance=mix(4.,.18,t);cam.data.dof.aperture_fstop=.9
            else:g['root'].location=(0,0,0)
            receipt['shot']='uncovered wrist flexes against damaged stadium'
        elif f<631:
            hero=_hero_pose(ctx,(0,0,0),0)
            # Side insert: weighted wrist alongside navy trousers.
            _camera(ctx,(-.36,-1.24,.65),(-.24,0,.61),58,True,1.24,2.)
            if f>626:cam.location.z-=.055*(f-626)
            receipt['shot']='weighted other wrist; camera drops toward ankles'
        else:
            _hero_pose(ctx,(0,0,0),0)
            _camera(ctx,(0,-1.55,.44),(0,0,.23),61,True,1.56,3.)
            if f>=644:cam.location.x+=.10*(f-643)
            receipt['shot']='both ankle weights in physical grass'
    elif f<693:
        a=_stage(ctx,'academy');H.set_visible(a['rank_states'][0],True);H.set_visible(a['rank_states'][1],False)
        a['school'].scale=(1,1,.70);a['rank'].scale=(.52,)*3;a['rank'].location.z=2.9
        _camera(ctx,(0,-35,1.6),(0,0,.3),27,True,13,8)
        _restore_rig(ctx['passer']);pose_passer(ctx['passer'],{'root':(.55,-22,0),'left_hand':(.12,-.05,2.15),'right_hand':(-.25,-.10,1.25)})
        H.set_visible(ctx['passer']['cup'],False)
        shaft=_group(ctx,'pointed_shaft',_shaft);_show(shaft)
        t=ease((f-680)/9);depth=mix(60,1.6,t);scale=depth/(1920*cam.data.lens/36)
        shaft['root'].location=_screen(ctx,930,640,depth);shaft['root'].scale=(scale*(.04+5.4*t),)*3;shaft['root'].rotation_euler=(.12,-.40,.85)
        if f<682:H.set_visible(shaft['root'],False)
        if f>=690:
            speed=_group(ctx,'radial_speed',_speed);_show(speed)
            # Two-frame graphic eye zoom is authored mesh, not a cutaway image.
            hero=_hero_pose(ctx,(0,0,0),0,mouth='closed');_camera(ctx,(0,-.35,1.65),(0,0,1.65),48)
            _eyes_mode(ctx,f);H.set_visible(shaft['root'],False)
        receipt['shot']='distant thrown pointed shaft, then radial eye flash'
    elif f<808:
        background=_stage(ctx,'hand_background');background['board'].location=(-6,13.3,6.4);background['board'].scale=(1.6,)*3
        hero=_hero_pose(ctx,(0,0,0),0,mouth='closed')
        normal=738<=f<785;distance=1.22 if normal else 1.08;offset=.03 if normal else -.04
        _camera(ctx,(offset,-distance,1.65),(offset,0,1.65),55,False)
        _eyes_mode(ctx,f)
        if not normal:H.set_visible(hero['features']['closed_mouth'],False)
        if f<785:
            hand=_group(ctx,'shaft_hand',_hand_build);_show(hand);_held_shaft_hand(ctx,hand,f)
            shaft=_group(ctx,'pointed_shaft',_shaft);_show(shaft)
            t=1.0 if normal else 0.;depth=.78 if normal else .48;scale=depth/(1920*cam.data.lens/36)
            shaft['root'].location=_screen(ctx,920+75*t,540+470*t,depth);shaft['root'].scale=(scale,)*3;shaft['root'].rotation_euler=(0,0,0)
        receipt['shot']='glossy eyes and held shaft; cut738 to lower hand, then cut785 to eye-only reaction'
    elif f<1020:
        _stage(ctx,'stadium')
        # Adjacent source818..834 confirms a continuous pullback and yaw,
        # not an invented hard cut between the tired face and side walk.
        x=mix(-2.7,2.3,clamp((f-828)/74));hero=_walk_side(ctx,f,x,0)
        turn=ease((f-818)/16);hero['root'].rotation_euler.z=math.pi*.5*turn;hero['head_control'].rotation_euler.z=-.70*turn
        zoom=ease((f-818)/18)
        later=ease((f-836)/66)
        far_eye=Vector((x+.65,-6.4,3.55)).lerp(Vector((x+.25,-8.6,5.2)),later)
        far_target=Vector((x+.65,.7,.90)).lerp(Vector((x+.25,0,.80)),later)
        eye=Vector((x+.02,-1.12,1.69)).lerp(far_eye,zoom);target=Vector((x+.02,0,1.69)).lerp(far_target,zoom)
        _camera(ctx,eye,target,mix(55,45,zoom),False)
        if f<824:_eyes_mode(ctx,f)
        g=_group(ctx,'finals_sign',_finals_sign);_show(g)
        if f>=841:
            audience=_group(ctx,'spectators',_spectators);_show(audience);_pose_spectators(audience,f)
            audience['root'].location.y=mix(1.8,3.0,ease((f-841)/45))
        splash=_group(ctx,'walking_splash',_splash);_show(splash);_splash_pose(splash,hero,f)
        receipt['shot']='tired face continuously pulls back to weighted walk and spectators recording'
    elif f<1062:
        _stage(ctx,'stadium');_camera(ctx,(0,-8.7,2.15),(0,1,1.45),36)
        timeboard=_group(ctx,'time_board',_time_board);_show(timeboard)
        for i,g in enumerate(timeboard['digits']):H.set_visible(g,i==(0 if f<1043 else (2 if f<1047 else 1)))
        _restore_rig(ctx['passer']);pose_passer(ctx['passer'],{'root':(2.0,-2.5,-.05),'scale':1.30,'right_hand':(-.07,-.18,1.39 if f<1045 else 1.18),'left_hand':(.10,-.16,1.18)})
        hero=_walk_side(ctx,f,1.15,4.1);hero['root'].scale=(.75,)*3
        receipt['shot']='coach cup and digital elapsed time40 then41'
    elif f<1197:
        _stage(ctx,'stadium');x=-1.0+.007*(f-1062);hero=_walk_side(ctx,f,x,0)
        _camera(ctx,(x*.45,-10.3,2.8),(x*.45,.5,1.05),38)
        splash=_group(ctx,'walking_splash',_splash);_show(splash);_splash_pose(splash,hero,f)
        car=_group(ctx,'car_diagram',_car);_show(car);_pose_car(car,f,x)
        receipt['shot']='side heavy walk with progressively drawn white car outline'
    elif f<1224:
        _stage(ctx,'stadium');x=.20+.02*(f-1197);hero=_walk_side(ctx,f,x,0)
        _camera(ctx,(0,-13.5,3.3),(0,.5,.9),38)
        audience=_group(ctx,'spectators',_spectators);_show(audience);_pose_spectators(audience,f)
        audience['root'].location.y=0
        tablet=_group(ctx,'tablet',_tablet);_show(tablet);H.set_visible(tablet['target'],f>=1205);H.set_visible(tablet['coins'],f>=1211)
        receipt['shot']='foreground recording tablet with native target and coin graphics'
    elif f<1327:
        _stage(ctx,'stadium');p=_group(ctx,'pullup',_pullup);_show(p)
        sag=.35+.22*ease((f-1266)/17);landing=ease((f-1301)/7)
        if f<1266:sag=.17+.10*ease((f-1224)/21)
        if f>=1292:sag=.57-.08*ease((f-1292)/9)
        if f>=1302:sag=.50*(1-ease((f-1302)/13))
        H.update_tube(p['bar'],(-1.82,0,2.70),(0,0,2.70-sag),(1.82,0,2.70))
        for i,o in enumerate(p['collars']):
            o.location=(-.70 if i==0 else .70,0,2.70-sag*.82);o.rotation_euler.y=(.25 if i else -.25)*sag
        wrist_z=2.70-sag*.95;root_z=max(0,wrist_z-1.72)*(1-landing)
        hand_z=1.72*(1-landing)+.785*landing
        hero=_hero_pose(ctx,(0,-.015,root_z),0,hip_bob=0,left_hand=(.40,0,hand_z),right_hand=(-.40,0,hand_z),left_elbow_pole=(.55,-.15,1.60),right_elbow_pole=(-.55,-.15,1.60),mouth='clenched' if f<1292 else 'closed',left_foot=(.13,0,0),right_foot=(-.13,0,0))
        p['bird'].location=(-1.1+.009*(f-1224),-.04,2.85)
        if f>=1290:p['bird'].location+=Vector(((f-1290)*.035,0,(f-1290)*.025))
        for i,o in enumerate(p['dust']):
            t=clamp((f-1305)/5);o.location=((i-8.5)*.18,-.12+(i%3)*.11,.18+.09*math.sin(i));o.scale=(t,)*3;H.set_visible(o,f>=1305)
        if f<1246:_camera(ctx,(0,-6.3,1.25),(0,0,1.72),43)
        elif f<1266:
            _camera(ctx,(.7,-6.7,1.8),(1.8,0,1.6),40,True,2.7,1.8)
            clip=_group(ctx,'clipboard',_clipboard);_show(clip);H.set_visible(clip['grade'],f>=1252);clip['hand'].location.z=.04+.025*math.sin((f-1246)*.35)
        elif f<1292:_camera(ctx,(0,-3.0,1.65),(0,0,1.95),46)
        elif f<1310:_camera(ctx,(0,-6.5,2.0),(0,0,1.38),40)
        else:
            _camera(ctx,(1.1,-10,2.3),(1.1,0,1.15),38)
            if ctx['athlete'] is None:
                ctx['athlete']=_athlete(ctx,'Q02 strong green athlete');_add_rig(ctx,ctx['athlete'])
            rig=ctx['athlete'];_restore_rig(rig);pose_passer(rig,{'root':(2.4,-3.8,0),'scale':1.27,'left_hand':(.38,-.18,1.27),'right_hand':(-.38,-.18,1.27)})
            H.set_visible(rig['cup'],False)
        receipt['shot']='pull-up apparatus bends; clipboard tally; failed landing'
    elif f<1493:
        a=_stage(ctx,'academy');extras=_group(ctx,'rank_extras',_build_rank_extras);_show(extras)
        a['rank'].scale=(1,1,1);a['rank'].location.z=4.3;a['school'].scale=(1,1,1)
        H.set_visible(a['rank_states'][0],f<1374);H.set_visible(a['rank_states'][1],f>=1374)
        if f<1374:
            _camera(ctx,(1.0,-17.5,2.4),(0,0,4.2),45)
            receipt['shot']='gold academy ranking board and gathered students'
        elif f<1422:
            floor=_group(ctx,'rank_puddle',_reflection_floor);_show(floor)
            for ob in extras['objects']:ob.hide_render=True;ob.hide_viewport=True
            a['rank'].scale=(.82,.82,.82)
            _camera(ctx,(0,-8.0,2.0),(0,-5.4,0),38)
            for i,o in enumerate(floor['shoes']):
                enter=ease((f-(1385+i*7))/13);o.location=(.27*(1 if i else -1),-8.7+2.50*enter,.16)
            for i,o in enumerate(floor['ripples']):
                t=clamp((f-1398-i*3)/15);o.location=(.27*(1 if i%2 else -1),-6.2,.041);o.scale=(.05+t*.65,.05+t*.65,1);H.set_visible(o,0<t<1)
            receipt['shot']='true reflected gold board in puddle; shoes enter and water ripples'
        else:
            hero=_hero_pose(ctx,(-3.0,-4.7,0),math.pi,mouth='closed')
            eye=Vector((0,-16.5,2.2));target=Vector((0,-.6,4.2));t=ease((f-1471)/21)
            if f>=1471:eye=eye.lerp(Vector((0,-14.0,3.0)),t);target=target.lerp(Vector((0,-.6,6.0)),t)
            _camera(ctx,eye,target,48)
            if 1422<=f<1455:
                _restore_rig(ctx['passer']);pose_passer(ctx['passer'],{'root':(mix(4,-4,(f-1422)/33),-9.0,0),'scale':1.15})
                H.set_visible(ctx['passer']['cup'],False)
            receipt['shot']='hero reads412 of412 YOU; camera pushes toward ranking board'
    else:
        _camera(ctx,(0,-6.6,1.13),(0,.15,1.13),49)
        group=_group(ctx,'stretching_students',_stretching_students);_show(group);_pose_students(group,f)
        receipt['shot']='new hard cut1493: students stretch beneath umbrellas'
    bpy.context.view_layer.update();ctx['last_receipt']=receipt
    return receipt

def _property_key(ctx,owner,path,frame):
    value=owner.path_resolve(path)
    current=tuple(value) if hasattr(value,'__iter__') and not isinstance(value,str) else value
    identity=(owner.as_pointer(),path)
    history=ctx['property_cache'].setdefault(identity,{'owner':owner,'path':path,'values':{}})
    history['values'][frame]=current

def bake(ctx,blender_frame):
    frame=int(blender_frame)
    # Fixed-topology deforming meshes are cached before shape keys are created.
    # Hidden mesh poses need no cache because visibility keys exclude them.
    meshes={}
    for name,ob in ctx['deforms'].items():
        if ob.hide_render:continue
        coordinates=array('f',[0.])*(len(ob.data.vertices)*3);ob.data.vertices.foreach_get('co',coordinates);data=coordinates.tobytes()
        meshes[name]=ctx['mesh_pool'].setdefault(name,{}).setdefault(data,data)
    ctx['cache'][frame]=meshes
    states={}
    for name,ob in ctx['objects'].items():
        # No action is written while procedural evaluate() is still running.
        # An early action made dependency-graph updates restore stale transforms
        # at later cuts; a fresh native replay caught that failure explicitly.
        state={field:tuple(getattr(ob,field)) for field in ('location','rotation_euler','rotation_quaternion','scale')}
        state.update(rotation_mode=ob.rotation_mode,hide_render=bool(ob.hide_render),hide_viewport=bool(ob.hide_viewport))
        if state==ctx['transform_pool'].get(name):state=ctx['transform_pool'][name]
        else:ctx['transform_pool'][name]=state
        states[name]=state
        ctx['transform_cache'][1].setdefault(name,{'rotation_mode':ob.rotation_mode,'hide_render':True,'hide_viewport':True})
        if ob.type=='CURVE':_property_key(ctx,ob.data,'bevel_depth',frame)
    ctx['transform_cache'][frame]=states
    data=ctx['camera'].data
    for field in ('lens','clip_start','clip_end','dof.use_dof','dof.focus_distance','dof.aperture_fstop'):_property_key(ctx,data,field,frame)
    return {'blender_frame':frame,'visible_deform_mesh_count':len(ctx['cache'][frame])}

def _action_curves(action):
    if hasattr(action,'fcurves'):return list(action.fcurves)
    curves=[]
    for layer in action.layers:
        for strip in layer.strips:
            for slot in action.slots:
                try:curves+=list(strip.channelbag(slot).fcurves)
                except (RuntimeError,AttributeError):pass
    return curves

def finalize(ctx):
    transform_stats=sparse_object_keys(ctx['transform_cache'])
    properties=[]
    for history in ctx['property_cache'].values():
        target=history['owner'];parts=history['path'].split('.')
        for part in parts[:-1]:target=getattr(target,part)
        properties.append(keyframe_samples(target,parts[-1],list(history['values'].items()),'CONSTANT' if parts[-1]=='use_dof' else 'LINEAR'))
    mesh_stats=deduplicated_mesh_keys({'deform_meshes':list(ctx['deforms'].values()),'pose_cache':ctx['cache']})
    ctx['bake_stats']={'transforms':transform_stats,'meshes':mesh_stats,'properties':properties}
    ctx['mesh_pool'].clear();ctx['transform_cache'].clear();ctx['transform_pool'].clear();ctx['property_cache'].clear()
    return ctx
