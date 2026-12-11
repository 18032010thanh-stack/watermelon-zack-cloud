"""The additional opening cuts, source [0,195) and [262,308).

Actual plate, stadium, actor and steel geometry is combined with editable
source-contour meshes for the two fixed giant close-ups and impact inserts.
All motion is evaluated from the absolute source frame.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector,Quaternion
from assets import rig_helpers as H
from assets.characters import pose_hero,_children
from assets.rivals import pose_giant
from assets import opening_graphics as G
from assets.environment_helpers import Batch,Lines,collection,material,look_at
from assets.environments import palette,_sky,_window,_tree,_scoreboard


def clamp(x):return max(0.,min(1.,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def mix(a,b,t):return a+(b-a)*t


def pixel_world(cam,x,y,depth):
    q=cam.rotation_euler.to_quaternion();right=q@Vector((1,0,0));up=q@Vector((0,1,0));forward=q@Vector((0,0,-1))
    focal=1920*cam.data.lens/cam.data.sensor_width
    return Vector(cam.location)+forward*depth+right*((x-960)*depth/focal)+up*((540-y)*depth/focal)


def _front_environment(field_material):
    coll=collection('C00.FrontAcademy');root=H.empty('C00.FrontAcademy.Root');p=palette()
    sky=_sky(coll,root,('#b4d7e5','#348bc3'));b=Batch('C00.FrontalAcademyGeometry',coll,root);l=Lines('C00.FrontalAcademyLines',coll,root)
    b.box((0,25,-.06),(180,180,.12),field_material)
    white=material('C00 frontal field paint','#eee9cf')
    for a,c in (((-19,65,.025),(.6,-4,.025)),((14,65,.025),(16,-10,.025)),((-40,58,.025),(40,58,.025)),((-40,30,.025),(40,30,.025))):l.add([a,c],white,.030)
    # Source F160 shows the whole symmetric building, unlike the cropped
    # perspective facade in the walk scene. Its own geometry preserves both.
    cx=-4.4;yf=65.;w=30.;wall=9.0
    b.box((cx,yf+4.3,wall/2),(w,8.6,wall),p['brick'],p['brick_side'],p['brick_light'])
    for z in (.25,3.05,5.95,8.93):b.box((cx,yf-.10,z),(w+.35,.25,.13),p['cream'],p['cream_shade'])
    for x in (cx-14.85,cx-5.1,cx+5.1,cx+14.85):b.box((x,yf-.12,4.47),(.38,.29,8.94),p['cream'])
    for z in (1.65,4.45,7.37):
        for x in [cx+side*(6.15+j*1.95) for side in (-1,1) for j in range(5)]:_window(b,l,p,x,yf-.12,z,1.10,1.76)
        for x in (cx-3.65,cx-1.80,cx+1.80,cx+3.65):_window(b,l,p,x,yf-.12,z,.85,1.42 if z>6 else 1.74)
    for i in range(80):b.box((cx-w/2+.18+i*.375,yf-.22,8.8),(.19,.22,.12),p['cream'])
    roofz=11.25
    b.poly([(cx-15.35,yf-.45,9.08),(cx+15.35,yf-.45,9.08),(cx+13.2,yf+4.3,roofz),(cx-13.2,yf+4.3,roofz)],p['roof'])
    b.poly([(cx-13.2,yf+4.3,roofz),(cx+13.2,yf+4.3,roofz),(cx+15.35,yf+9.0,9.08),(cx-15.35,yf+9.0,9.08)],p['roof_shade'])
    b.poly([(cx-5.8,yf-.50,9.10),(cx,yf-.50,11.50),(cx+5.8,yf-.50,9.10)],p['cream'])
    b.poly([(cx-5.23,yf-.54,9.27),(cx,yf-.54,11.22),(cx+5.23,yf-.54,9.27)],p['brick_light'])
    b.cylinder((cx,yf-.57,10.10),(cx,yf-.65,10.10),.57,p['cream_shade'],40)
    b.cylinder((cx,yf-.67,10.10),(cx,yf-.69,10.10),.43,p['cream'],40)
    for x in (cx-11.8,cx-7.5,cx+7.5,cx+11.8):
        b.box((x,yf+1.4,10.08),(.96,1.15,1.15),p['cream_shade']);b.box((x,yf+.81,10.08),(.66,.04,.82),p['glass_dark'])
        b.poly([(x-.66,yf+.72,10.65),(x,yf+.72,11.06),(x+.66,yf+.72,10.65)],p['cream'])
        b.box((x+.62,yf+4.2,11.25),(.60,.75,1.6),p['brick_light']);b.box((x+.62,yf+4.2,12.06),(.80,.93,.14),p['cream'])
    dy=yf+3.1
    b.cylinder((cx,dy,11.25),(cx,dy,13.2),.73,p['cream_shade'],16)
    for j in range(10):
        a=j*math.tau/10;b.cylinder((cx+.76*math.cos(a),dy+.76*math.sin(a),11.4),(cx+.76*math.cos(a),dy+.76*math.sin(a),13.1),.065,p['cream'],6)
    for k in range(8):
        a=k*math.pi/16;c=(k+1)*math.pi/16
        for j in range(24):
            u=j*math.tau/24;v=(j+1)*math.tau/24
            b.poly([(cx+.91*math.cos(t)*math.cos(z),dy+.91*math.cos(t)*math.sin(z),13.05+1.05*math.sin(t)) for t,z in ((a,u),(a,v),(c,v),(c,u))],p['copper'] if j<12 else p['copper_dark'])
    b.cylinder((cx,dy,14.0),(cx,dy,17.2),.027,p['steel'],8)
    b.poly([(cx,dy-.02,17.2),(cx+.34,dy-.02,17.15),(cx+.34,dy-.02,16.5),(cx,dy-.02,16.5)],p['blue'])
    b.box((cx,yf-.20,1.26),(2.05,.30,2.5),p['cream_shade']);b.box((cx,yf-.38,1.26),(1.73,.06,2.28),p['blue']);b.box((cx,yf-.43,1.26),(.045,.06,2.3),p['cream'])
    # White columns, roof ink and entrance details remain geometry at any zoom.
    for i in range(5):l.add([(cx-14.6,yf-.46+i*.9,9.12+i*.40),(cx+14.6,yf-.46+i*.9,9.12+i*.40)],p['roof_line'],.009)
    for i,(x,y) in enumerate([(-24,64),(-31,65),(-38,69),(16,66),(23,66),(30,70)]):_tree(b,p,x,y,7.4,1.15,160+i)
    # Distant mountain silhouettes behind the academy.
    mountain=material('C00 front mountain sage','#90baa9');mountshade=material('C00 front mountain shadow','#719a99')
    for x,z,w in ((-17,15,12),(4,19,13),(27,12,15)):
        b.poly([(x-w,96,0),(x-w*.36,96,z*.62),(x,96,z),(x+w*.35,96,z*.64),(x+w,96,0)],mountain)
        b.poly([(x,95.9,z),(x+w*.35,95.9,z*.64),(x+w,95.9,0),(x-w*.07,95.9,0),(x-w*.17,95.9,z*.56)],mountshade)
    # A smaller right grandstand gives the front angle its correct open center.
    crowd=Batch('C00.FrontRightCrowd',coll,root);rng=random.Random(160)
    crowdcolors=[material('C00 front crowd '+str(i),c) for i,c in enumerate(('#cba38c','#7897b7','#b2757b','#9bb18b','#e0d2b1','#a697bd'))]
    for row in range(23):
        x=17+row*.30;z=.55+row*.27;b.box((x,50,z-.13),(.32,32,.26),p['cream_shade'])
        for j in range(120):
            y=34+j*.266+rng.uniform(-.025,.025);crowd.ellipsoid((x-.04,y,z+.10),(.055,.050,.095),[rng.choice(crowdcolors)],6,3)
            crowd.ellipsoid((x-.05,y,z+.215),(.035,.033,.040),[p['cream_shade']],6,3)
    for y in range(33,69,5):b.cylinder((16.8,y,.1),(16.8,y,4.4),.047,p['steel'],8)
    b.finish();l.finish();crowd.finish()
    boardroot=H.empty('C00 frontal ranking board',root,(-20.4,29,.75));bb=Batch('C00 front scoreboard',coll,boardroot);ll=Lines('C00 front board ink',coll,boardroot);_scoreboard(bb,ll,p,coll,boardroot);bb.finish();ll.finish()
    return {'root':root,'objects':_children(root),'sky':sky}


def _speed_geometry(cam):
    root=H.empty('C00 plate motion stroke controls',cam);rng=random.Random(62);items=[]
    for i in range(96):
        mat=H.material('C00 plate streak cream' if i%4 else 'C00 plate streak blue','#d4cfdf' if i%4 else '#286c9f')
        length=rng.uniform(.18,.9);ob=H.stroke('C00 close plate speed streak'+str(i),[(-length,0,0),(0,.005,0),(length,.010,0)],mat,root,rng.uniform(.0003,.0010))
        items.append({'object':ob,'seed':rng.random(),'x':rng.uniform(-1.2,1.2),'y':rng.uniform(-.8,.8),'length':length})
    return {'root':root,'items':items}


def _close_discs(ctx):
    root=H.empty('C00.TrackingClosePlateStack');plates=[]
    iron=H.material('C00 close plate blue iron','#565572','#3b3d59');groove=H.material('C00 close plate dark groove','#36364d')
    glint=H.material('C00 close plate warm rim glint','#d5d0b2');scuff=H.material('C00 close plate scratches','#8c8da4');rust=H.material('C00 close plate worn rust','#735156');pit=H.material('C00 close plate iron pits','#353951')
    def clone(obj,parent):
        new=obj.copy();new.name='C00.Close.'+obj.name
        if obj.data:new.data=obj.data.copy()
        bpy.context.collection.objects.link(new);new.parent=parent
        if new.data and hasattr(new.data,'materials') and len(new.data.materials):
            if 'solid iron ring' in obj.name and not obj.name.endswith(' ink'):new.data.materials[0]=iron
            elif 'circular groove' in obj.name:new.data.materials[0]=groove
            elif 'rim glint' in obj.name:new.data.materials[0]=glint
        for child in obj.children:clone(child,new)
        return new
    for j,original in enumerate(ctx['bar']['plates'][:4]):
        plate=clone(original,root);plates.append(plate);rng=random.Random(601+j)
        verts=[];faces=[];mids=[]
        for i in range(145):
            a=rng.uniform(0,math.tau);r=rng.uniform(.07,.411);y=r*math.cos(a);z=r*math.sin(a);w=rng.uniform(.001,.005);h=rng.uniform(.001,.009)
            points=[(-.0331,y-w,z-h),(-.0331,y+w*.3,z-h*.8),(-.0331,y+w,z),(-.0331,y+w*.35,z+h),(-.0331,y-w*.8,z+h*.45)]
            first=len(verts);verts+=points;faces.append(tuple(range(first,first+5)));mids.append(0 if i%5 else 1 if i%3 else 2)
        ob=H.mesh_object('C00.Close.PittedFrontFace'+str(j),verts,faces,scuff,plate);ob.data.materials.append(rust);ob.data.materials.append(pit)
        for poly,matid in zip(ob.data.polygons,mids):poly.material_index=matid
    H.set_visible(root,False);return root,plates


def build(ctx,field_material):
    close_root,close_plates=_close_discs(ctx);graphics=G.build(ctx['camera']);speed=_speed_geometry(ctx['camera']);front=_front_environment(field_material)
    coll=collection('C00.WallAndLiftingEquipment');gymroot=H.empty('C00.GymWall.Root');b=Batch('C00.LiftingCourtWall',coll,gymroot);l=Lines('C00.LiftingCourtWallInk',coll,gymroot)
    stone=material('C00 lifting court warm stone','#d4c6a8');line=material('C00 stone course ink','#b5a993');blue=material('C00 lifting apparatus blue','#244f8c');dark=material('C00 display dark','#202d4b')
    b.box((0,0,1.35),(12,.45,2.7),stone)
    for z in (.05,.85,1.65,2.68):l.add([(-6,-.24,z),(6,-.24,z)],line,.012)
    for x in range(-6,7):l.add([(x,-.24,.05),(x,-.24,2.68)],line,.006)
    b.box((-4.1,-.18,4.3),(3.0,.24,3.1),blue);b.box((-4.1,-.32,4.3),(2.78,.06,2.86),dark)
    for j in range(14):
        for k in range(10):b.box((-5.33+j*.19,-.36,3.07+k*.26),(.045,.015,.07),material('C00 scoreboard faded dots','#40556e'))
    for x in (-1.7,3.8):
        b.box((x,-.7,1.6),(.15,.22,3.2),blue);b.box((x,-.7,3.0),(.26,.25,.10),stone)
        b.box((x,-.3,.08),(.18,1.2,.16),blue)
    b.finish();l.finish()
    return {'graphics':graphics,'speed':speed,'front':front,'gymroot':gymroot,'close_root':close_root,'close_plates':close_plates,'objects':[*graphics['objects'],*_children(speed['root']),*front['objects'],*_children(gymroot),*_children(close_root)]}


def _set_camera(ctx,location,target,roll=0,focus=5.4,fstop=5.):
    cam=ctx['camera'];cam.location=location;look_at(cam,target)
    if roll:cam.rotation_euler=(cam.rotation_euler.to_quaternion()@Quaternion((0,0,1),roll)).to_euler()
    cam.data.lens=43.2;cam.data.dof.focus_distance=focus;cam.data.dof.aperture_fstop=fstop;return cam


def _hide_rig(rig):H.set_visible(rig['root'],False)


def _clear_fx(ctx):
    H.set_visible(ctx['fx']['root'],False);H.set_visible(ctx['flash']['object'],False);ctx['flash']['strength'].default_value=0
    H.set_visible(ctx['bar']['root'],False)
    if ctx.get('giant_profile'):H.set_visible(ctx['giant_profile']['root'],False)


def _straight_bar(ctx,start,end,visible=8):
    from shots.opening import _set_bar_points
    direction=(Vector(end)-Vector(start)).normalized();_set_bar_points(ctx['bar'],[Vector(start).lerp(Vector(end),i/5) for i in range(6)])
    H.set_visible(ctx['bar']['bar'],True)
    for i,plate in enumerate(ctx['bar']['plates']):
        enabled=i<visible;H.set_visible(plate,enabled);plate.scale=(1,)*3
        base=start if i<4 else end;j=i%4;plate.location=Vector(base)+direction*((j-1.5)*.072)
        plate.rotation_mode='QUATERNION';plate.rotation_quaternion=direction.to_track_quat('X','Z')
    return direction


def _hero_pose(root=(.95,0,0),yaw=0,scale=1.):
    return {'root':root,'scale':scale,'yaw':yaw,'head_yaw':0,'mouth':'closed','left_hand':(.29,-.02,.74),'right_hand':(-.29,-.02,.74),
      'hip_bob':0,'left_foot':(.14,.01,0),'right_foot':(-.14,-.01,0),'leg_lengths':(.24,.24)}


def _plate_close(ctx,f):
    _hide_rig(ctx['hero']);_hide_rig(ctx['giant']);extra=ctx['extra'];progress=f/61
    cam=_set_camera(ctx,(mix(4,7,progress),-9,1.4),(mix(4,7,progress),12,4.1),mix(-.39,-.08,smooth((f-40)/20)),focus=2.05,fstop=3.4)
    zoom=smooth((f-52)/9);depth=mix(2.05,1.06,zoom);cx=mix(1272,1250,zoom)+18*math.sin(f*.10);cy=mix(660,700,zoom)
    center=pixel_world(cam,cx,cy,depth);q=cam.rotation_euler.to_quaternion();axis=q@Vector((.56,0,-.83));axis.normalize()
    direction=_straight_bar(ctx,center,center+axis*1.7,0);H.set_visible(extra['close_root'],True)
    # First four discs form the visible end stack. Their thickness and bevels
    # remain physical under the tracking camera.
    for i,plate in enumerate(extra['close_plates']):
        plate.location=center+axis*i*.073;plate.rotation_quaternion=axis.to_track_quat('X','Z')@Quaternion((1,0,0),f*.035)
        plate.rotation_mode='QUATERNION';plate.scale=(1,)*3
    from shots.opening import _set_bar_points
    _set_bar_points(ctx['bar'],[center-axis*2.1+axis*(2.5*i/5) for i in range(6)])
    cam.data.dof.focus_distance=depth
    H.set_visible(extra['speed']['root'],True)
    for i,item in enumerate(extra['speed']['items']):
        ob=item['object'];x=((item['x']+f*.063)%2.4)-1.2;y=item['y']+.17*math.sin(item['seed']*math.tau)
        ob.location=(x*2.2,y*2.2,-3.5);ob.rotation_euler=(0,0,mix(-.59,-.12,progress));ob.scale=(1.7,1,1)
    return {'subshot':'tracking_plate_closeup','visible_discs':4,'plate_stack_axis':tuple(axis)}


def _windup(ctx,f):
    _hide_rig(ctx['hero']);_hide_rig(ctx['giant']);cam=_set_camera(ctx,(0,-4,1.0),(0,12,7.3),focus=3.8,fstop=96.)
    # Endpoints and glove anchors were measured from source F62. Geometry is
    # shared through the straight rod, so neither hand floats off its grip.
    start=pixel_world(cam,1192,-65,3.5);end=pixel_world(cam,1660,1180,1.6)
    axis=_straight_bar(ctx,start,end)
    for i,p in enumerate(ctx['bar']['plates']):
        p.scale=(.83,)*3 if i<4 else (1.35,)*3
        if i>=4:
            p.location=pixel_world(cam,1980+(i-4)*25,1530+(i-4)*10,2.0+(i-4)*.06)
            p.rotation_quaternion=(cam.rotation_euler.to_quaternion()@Vector((.15,0,-1))).normalized().to_track_quat('X','Z')
    return {'subshot':'giant_windup_closeup','hand_bar_contacts_px':[[1400,620],[1504,864]],'vector_character_geometry':True}


def _wide_swing(ctx,f):
    from shots.opening import _grip,_local,_set_bar_points
    # Low grass-level view; the hero's weighted leg frames the right foreground.
    cam=_set_camera(ctx,(0,-8.4,.10),(0,4,1.85),roll=-.035,focus=9.0,fstop=96.)
    _hide_rig(ctx['hero'])
    pose=(f-92)/68;swing=smooth((f-126)/27);groot=(-.55,.8,0);gyaw=mix(1.10,.72,swing)
    a=pixel_world(cam,mix(944,1195,swing),mix(210,395,swing),mix(10.0,9.0,swing))
    b=pixel_world(cam,mix(1054,831,swing),mix(372,475,swing),mix(8.2,8.6,swing))
    direction=(b-a).normalized();near=a.lerp(b,.34);far=a.lerp(b,.61)
    right,rr=_grip(groot,gyaw,near,direction,(-1.0,-.3,2.0));left,lr=_grip(groot,gyaw,far,direction,(.1,-.1,1.6))
    pose_giant(ctx['giant'],{'root':groot,'yaw':gyaw,'left_hand':left,'right_hand':right,'hand_mode':'fist','wrapped_wrists':False,
        'left_elbow_pole':_local((.1,-.16,1.65),groot,gyaw),'right_elbow_pole':_local((-1.0,-.3,2.),groot,gyaw),
        'left_foot':(.24,-.04,0),'right_foot':(-.25,.05,0),'head_yaw':-.65,'expression':'grin','hair_height':.85,'laugh_width':1.2})
    for label,rotation in (('left',lr),('right',rr)):ctx['giant']['hands'][label]['root'].rotation_quaternion=rotation
    _straight_bar(ctx,a,b)
    for i,plate in enumerate(ctx['bar']['plates']):plate.scale=(.66,)*3 if i<4 else (.76,)*3
    # The source has cloth strips falling late in the held preparation shot.
    for i,ob in enumerate(ctx['fx']['ribbons'][:7]):
        H.set_visible(ob,f>=132+i);age=max(0,(f-132-i)/30)
        ob.location=(.70+(i%3)*.28,-.50,2.8-age*.8);ob.rotation_euler=(.2*age,age*1.4,.1+i*.24);ob.scale=(.38,.6,.45)
    return {'subshot':'low_wide_bar_swing','hand_bar_contacts':{'right':tuple(near),'left':tuple(far)}}


def _hero_front(ctx,f):
    _hide_rig(ctx['giant']);start=160 if f<192 else 283
    if f<192:
        t=smooth((f-160)/28);distance=mix(5.8,3.05,t);height=mix(1.27,1.42,t);centerx=mix(0,.95,t)
    else:
        t=smooth((f-283)/24);distance=mix(1.85,1.56,t);height=mix(1.57,1.60,t);centerx=mix(.915,.95,t)
    _set_camera(ctx,(centerx,-distance,height),(centerx,0,height),focus=distance,fstop=5.)
    pose_hero(ctx['hero'],_hero_pose())
    # The front projection is deliberately separate from the side-impact head.
    return {'subshot':'hero_front_pushin' if f<192 else 'hero_front_reaction_closeup','camera_push_progress':t}


def _reaction(ctx,f):
    _hide_rig(ctx['hero']);_hide_rig(ctx['giant']);cam=_set_camera(ctx,(.3,-5.4,1.5),(.3,0,1.5),focus=4.,fstop=96.)
    for i,ob in enumerate(ctx['fx']['ribbons']):
        H.set_visible(ob,True);age=(f-262)/30.;x=170+(i%5)*420+(i%3-1)*age*80;y=-90+(i//5)*290+age*(105+(i%3)*25)
        ob.location=pixel_world(cam,x,y,3.1+(i%3)*.2);ob.rotation_euler=(.1,age*(1+i%3),.25+i*.15);ob.scale=(.40,)*3
    return {'subshot':'giant_broken_bar_reaction','distinct_broken_halves':2,'vector_character_geometry':True}


def evaluate(ctx,source_frame):
    f=int(source_frame);_clear_fx(ctx);H.set_visible(ctx['extra']['speed']['root'],False)
    if f<62:meta=_plate_close(ctx,f)
    elif f<92:meta=_windup(ctx,f)
    elif f<160:meta=_wide_swing(ctx,f)
    elif f<192:meta=_hero_front(ctx,f)
    elif f<195:
        _hide_rig(ctx['hero']);_hide_rig(ctx['giant']);_set_camera(ctx,(0,-5,1.8),(0,0,1.8),focus=1.,fstop=96.);meta={'subshot':'inverted_impact' if f==194 else 'dark_impact'}
    elif f<283:meta=_reaction(ctx,f)
    else:meta=_hero_front(ctx,f)
    G.evaluate(ctx['extra']['graphics'],f)
    meta['source_frame']=f;bpy.context.scene.view_settings.exposure=0;ctx['metadata']=meta;bpy.context.view_layer.update();return meta


def environment_visibility(ctx,frame):
    front=160<=frame<192 or 283<=frame<308
    H.set_visible(ctx['extra']['front']['root'],front)
    env=ctx.get('environment')
    if env:
        for name in ('root','schoolroot'):H.set_visible(env[name],not front)
        H.set_visible(env['trainroot'],195<=frame<262)
    gym=ctx['extra']['gymroot'];H.set_visible(gym,62<=frame<160 or 262<=frame<283)
    gym.location=(-8.5,9,0) if frame<160 else (-4.5,9,0)

