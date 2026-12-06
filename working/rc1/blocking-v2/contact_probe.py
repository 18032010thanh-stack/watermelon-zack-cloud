"""RC1.3 G5 first risk pose probe. Source helpers and C022/C025 static look only."""
import bpy,sys,math,json,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
src,out,ep=map(str,sys.argv[sys.argv.index('--')+1:])
src,out=Path(src),Path(out);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src));import doc_pose as D
sc=bpy.context.scene;sc.frame_set(1);cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
# Clean only the saved working pose/IK state; keep benchmark assets and look.
for arm,body in ((M,MB),(K,KB)):
    arm.animation_data_clear()
    for ob in arm.children_recursive:
        if ob.type=='MESH':
            ob.animation_data_clear();ob.hide_render=False
    body.data.shape_keys.animation_data_clear()
    for pb in arm.pose.bones:
        for cc in list(pb.constraints):pb.constraints.remove(cc)
        pb.matrix_basis.identity()
    for ob in list(bpy.data.objects):
        if ob.type=='EMPTY' and ob.name.startswith((arm.name+'_IK_',arm.name+'_FR_',arm.name+'_POLE_')):
            bpy.data.objects.remove(ob,do_unlink=True)
cam.animation_data_clear();cam.data.animation_data_clear()
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=60)
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    i=orig.index(a);j=orig.index(b,i);exec(compile(orig[i:j],str(src/'kitchen_shots.py'),'exec'),H)
def upd():bpy.context.view_layer.update()
def meshes(root):return [o for o in [root,*root.children_recursive] if o.type=='MESH']
def geometry(roots):
    upd();dep=bpy.context.evaluated_depsgraph_get();v=[];f=[]
    for root in roots:
        for o in meshes(root):
            ev=o.evaluated_get(dep);me=ev.to_mesh()
            try:
                off=len(v);v.extend(ev.matrix_world@x.co for x in me.vertices)
                f.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
            finally:ev.to_mesh_clear()
    assert v and f
    return v,f
def bounds(o):
    v,_=geometry([o]);return Vector([min(x[i] for x in v) for i in range(3)]),Vector([max(x[i] for x in v) for i in range(3)])
def center(o):
    a,b=bounds(o);return (a+b)/2
def tree(roots):
    v,f=geometry(roots);return BVHTree.FromPolygons(v,f)
def surface(bvh,x,y,z=2.4):
    p,_,_,_=bvh.ray_cast(Vector((x,y,z)),Vector((0,0,-1)),5)
    return None if p is None else p.z
def place(o,x,y,z):
    a,b=bounds(o);o.location+=Vector((x-(a.x+b.x)/2,y-(a.y+b.y)/2,z-a.z));upd()
def hide(arm,on):
    for ob in meshes(arm):ob.hide_render=on
def yaw(a,b):
    d=Vector(b)-Vector(a);return math.degrees(math.atan2(d.x,-d.y))

# Independent held-pose probe, no failed animation code imported.
# Source helpers initialize calibrated leg IK once. Preserve morphs.
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
floor=tree([bpy.data.objects['Floor']])
report={'status':'UNREVIEWED_RISK_POSE_ONLY','episode':ep,'req_ids':['06','07','08'],'diagnostics':[],'views':[],'limitations':['Resting-prop contact only, not lifting, rolling, eating, shot timing or continuous animation.','Finger bone positions and mesh surface distance are proxies; actual rendered contact must be inspected.']}
def wp(arm,name,tail=False):
    p=arm.pose.bones[name]
    return H['wp'](arm,p.tail if tail else p.head)
def pose(arm,loc,target,lean,drop=0):
    loc=Vector(loc);target=Vector(target)
    gz=surface(floor,loc.x,loc.y);assert gz is not None
    loc.z=gz
    angle=yaw(loc,target)
    for pb in arm.pose.bones:pb.matrix_basis.identity()
    H['place_char'](arm,loc,angle,gz-.012-drop,1)
    H['feet_standing'](arm,loc,angle,1)
    upd();D.relaxed_hands(arm,twist=12);D.pose_arms(arm,yaw_deg=angle)
    H['lean'](arm,lean);upd()
    left=wp(arm,'upperarm01.L')-wp(arm,'upperarm01.R');left.z=0;left.normalize()
    fw=left.cross(Vector((0,0,1))).normalized()
    delta=target-loc;delta.z=0;delta.normalize()
    dot=fw.dot(delta)
    assert dot>.8,('Wrong anatomical facing',dot)
    H['set_face'](MB if arm==M else KB,0,'neutral',None,0,0,1)
    upd()
    eye=H['eye_mid'](arm);d=target-eye
    # source head_turn positive pitch looks down; constrain normal head pose.
    gy=math.degrees(math.atan2(d.x,-d.y))-angle;gy=(gy+180)%360-180
    H['head_turn'](arm,max(-32,min(32,gy)),max(-15,min(32,-math.degrees(math.atan2(d.z,math.hypot(d.x,d.y))))))
    upd()
    return fw,left,dot
def reset_wrist(arm,side,direction,roll,curls):
    P=arm.pose.bones;w=P['wrist.'+side]
    w.matrix_basis.identity()
    D.aim(arm,w,direction)
    D.rot_world(arm,w,direction,roll)
    for finger in '12345':
        for j,a in enumerate(curls[finger],1):
            b=P['finger'+finger+'-'+str(j)+'.'+side];b.rotation_mode='XYZ'
            b.rotation_euler=(math.radians(a),0,0)
    upd()
def anchor(arm,side,kind):
    if kind=='push':return wp(arm,'finger2-3.'+side,True)
    # Grip reference is the opposing thumb/index distal pads, not the
    # proximal index/middle knuckles that previously gave a false contact.
    return (pad(arm,side,'1')+pad(arm,side,'2'))*.5
def pad(arm,side,finger):
    n='finger'+finger+'-3.'+side
    return wp(arm,n).lerp(wp(arm,n,True),.75)
def solve(arm,side,point,direction,roll,kind,curls,left):
    pole=(left if side=='L' else -left)+Vector((0,0,-.65))
    reset_wrist(arm,side,direction,roll,curls)
    for _ in range(5):
        d=point-anchor(arm,side,kind)
        if d.length<.0015:break
        goal=wp(arm,'wrist.'+side)+d
        H['reach'](arm,side,goal,pole)
        reset_wrist(arm,side,direction,roll,curls)
    return (anchor(arm,side,kind)-point).length
def dist(bvh,p):
    q=bvh.find_nearest(p)
    return q[3] if q and q[0] is not None else 9.
def inspect(arm,side,obj,target,kind,fw):
    bvh=tree([obj]);fingers={}
    for f in '12345':
        v=wp(arm,'finger'+f+'-3.'+side,True)
        fingers[f]={'point':list(v),'surface_distance_m':dist(bvh,v)}
    palm=anchor(arm,side,kind)
    S=wp(arm,'upperarm01.'+side);W=wp(arm,'wrist.'+side)
    E=wp(arm,'lowerarm01.'+side)
    return {'anchor':list(palm),'target':list(target),'anchor_error_m':(palm-target).length,'finger_tips':fingers,'wrist_forward_from_shoulder_m':(W-S).dot(fw),'shoulder':list(S),'elbow':list(E),'wrist':list(W),'target_surface_distance_m':dist(bvh,target)}
def commit_pose(arm):
    H['key_pose'](arm,1)
    for n in ('spine02','eye.L','eye.R'):
        p=arm.pose.bones.get(n)
        if p:p.keyframe_insert('rotation_quaternion' if p.rotation_mode=='QUATERNION' else 'rotation_euler',frame=1)
    sc.frame_set(1);upd()
def clear_ray(pos,target,roots):
    d=target-pos;length=d.length
    ok,_,_,_,ob,_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),pos,d.normalized(),distance=max(.001,length-.008))
    return not ok or any(ob==r or ob in r.children_recursive for r in roots)
def view(name,pos,tgt,focus,lens,stop):
    H['set_cam'](Vector(pos),Vector(tgt),lens,Vector(focus),1,stop);sc.frame_set(1);upd()
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.cycles.samples=16;sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    report['views'].append({'name':name,'camera':list(pos),'target':list(tgt),'lens':lens})
# Candidate evaluation uses actual pose after source stance and before camera.
# Never move a resting prop toward a failed hand. Choose only among wrist
# orientations and feasible actor stations; report best even if it fails.
if ep=='apple':
    arm=K;other=M;side='R';kind='push';hide(other,True);hide(arm,False)
    obj=bpy.data.objects['P_food_apple_01.001'];oc=center(obj);obvh=tree([obj])
    # Uphill will be +X; test actual left-side contact rather than reaching
    # through fruit center. G5 rolling/shim phase remains after grasp proof.
    hit,normal,_,_=obvh.ray_cast(oc+Vector((-.2,0,.004)),Vector((1,0,0)),.4)
    assert hit is not None
    target=hit+normal*.002
    candidates=[Vector((-.67+dx,.046+dy,0)) for dx in (-.08,0,.08) for dy in (0,.035)]
    dirs=[Vector((.86,-.50,-.08)).normalized(),Vector((.55,-.80,-.12)).normalized()]
    curls={'1':(12,18,12),'2':(2,4,2),'3':(25,35,18),'4':(30,40,24),'5':(35,45,28)}
    lean=15
elif ep=='wrong-mother':
    arm=M;other=K;side='L';kind='grip';hide(arm,False);hide(other,False)
    obj=bpy.data.objects['P_wooden_spoon'];oc=center(obj);obvh=tree([obj])
    # Determine actual handle end from mesh XY principal axis and end widths.
    vs,_=geometry([obj]);v=np.asarray([tuple(q) for q in vs]);xy=v[:,:2]-v[:,:2].mean(axis=0)
    _,_,vh=np.linalg.svd(xy,full_matrices=False);ax=vh[0];s=xy@ax;cross=xy@vh[1];lo,hi=float(s.min()),float(s.max());span=hi-lo
    lower=cross[s<lo+.23*span];upper=cross[s>hi-.23*span]
    if np.ptp(lower)>np.ptp(upper):ax=-ax;s=-s;lo,hi=float(s.min()),float(s.max())
    axy=v[:,:2].mean(axis=0)+ax*(lo+.20*(hi-lo))
    q,_,_,_=obvh.ray_cast(Vector((float(axy[0]),float(axy[1]),1.12)),Vector((0,0,-1)),.4)
    if q is None:q=obvh.find_nearest(Vector((float(axy[0]),float(axy[1]),oc.z)))[0]
    target=q+Vector((0,0,-.001))
    report['handle_axis_xy']=ax.tolist()
    candidates=[Vector((-.785+dx,.97+dy,0)) for dx in (-.035,0) for dy in (-.025,0)]
    hd=Vector((float(ax[0]),float(ax[1]),0));across=Vector((-hd.y,hd.x,0))
    # C028 chose reversed wrist despite acceptable finger proximity.
    # Start with forward/downward approach directions, not backward-facing palm.
    dirs=[(across+Vector((0,0,-.28))).normalized(),
          Vector((.82,.30,-.48)).normalized(),
          Vector((.62,.60,-.50)).normalized(),
          Vector((.94,-.08,-.32)).normalized()]
    curls={'1':(24,28,18),'2':(32,46,30),'3':(36,50,32),'4':(40,55,35),'5':(45,55,36)}
    lean=6
    pose(other,(-1.30,.32,0),H['eye_mid'](arm),0)
else:raise ValueError(ep)
initial=obj.matrix_world.copy()
options=[]
# Resting handle: choose thumb/index opposition around its actual mesh axis.
# Keep the prop fixed; no transfer until visual closure is approved.
variants=[curls] if kind=='push' else [
    {'1':(18,25,14),'2':(18,40,22),'3':(30,44,25),'4':(38,50,30),'5':(42,52,32)},
    {'1':(28,38,22),'2':(32,50,28),'3':(38,50,30),'4':(44,55,35),'5':(45,55,36)},
    {'1':(40,48,28),'2':(45,55,35),'3':(42,55,32),'4':(45,55,35),'5':(45,55,36)}
]
def pinch_score():
    a,b=pad(arm,side,'1'),pad(arm,side,'2')
    da,db=dist(obvh,a),dist(obvh,b)
    cross_a,cross_b=(a-target).dot(across),(b-target).dot(across)
    # Penalize same-side fingers, extreme opening, and pads below countertop.
    opposition=.002+min(abs(cross_a),abs(cross_b)) if cross_a*cross_b>0 else 0
    gap=(a-b).length
    score=abs(da-.004)+abs(db-.004)+2*opposition+max(0,gap-.032)+max(0,.004-gap)+3*sum(max(0,.921-p.z) for p in (a,b))
    return score,{'thumb_pad':list(a),'index_pad':list(b),'thumb_surface_distance_m':da,'index_surface_distance_m':db,'cross_axis_offsets_m':[cross_a,cross_b],'pad_separation_m':gap}
def wrist_metrics():
    # Use evaluated forearm and wrist axes (world space); not requested yaw.
    w=wp(arm,'wrist.'+side)
    e=wp(arm,'lowerarm01.'+side)
    hand=wp(arm,'wrist.'+side,True)-w
    fore=w-e
    d=max(-1.,min(1.,fore.normalized().dot(hand.normalized())))
    return {'forearm_hand_dot':d,'wrist_bend_deg':math.degrees(math.acos(d))}
for loc in candidates:
    for direction in dirs:
        for roll in (-90,-45,0,45,90,135,180):
            for vi,variant in enumerate(variants):
                fw,left,dot=pose(arm,loc,target,lean)
                err=solve(arm,side,target,direction,roll,kind,variant,left)
                wrist=wp(arm,'wrist.'+side)
                shoulder=wp(arm,'upperarm01.'+side)
                penalty=.4*max(0,-(wrist-shoulder).dot(fw))
                if kind=='push':
                    score=err+min(.08,dist(obvh,anchor(arm,side,kind)))+penalty
                else:
                    wm=wrist_metrics()
                    bend=wm['wrist_bend_deg']
                    score=err+pinch_score()[0]+penalty
                    # Do not trade an anatomically implausible wrist for mm
                    # of proxy contact. Prefer <=35 degrees, strongly reject
                    # >60 degrees when a plausible alternative exists.
                    score+=.0025*max(0,bend-35)+.18*(bend>60)
                options.append((score,tuple(loc),tuple(direction),roll,vi))
assert options
score,loc,direction,roll,vi=min(options,key=lambda x:x[0])
fw,left,dot=pose(arm,loc,target,lean)
solve(arm,side,target,Vector(direction),roll,kind,variants[vi],left)
commit_pose(arm)
m=inspect(arm,side,obj,target,kind,fw)
if kind=='grip':
    m['pinch']=pinch_score()[1];m['curl_variant']=vi
    m['wrist']=wrist_metrics()
    # Record, never certify from the numerical test alone.
    m['wrist_probe_within_60deg']=m['wrist']['wrist_bend_deg']<=60
    m['limitations']='Visual check of thumb/index closure, skin folding, counter penetration and natural wrist is mandatory.'
assert max(abs(obj.matrix_world[i][j]-initial[i][j]) for i in range(4) for j in range(4))<1e-6,'Prop moved before verified grip'
report['diagnostics'].append({'actor':arm.name,'anatomical_side':side,'station':list(loc),'evaluated_forward_dot':dot,'direction':list(direction),'wrist_roll':roll,'prop_unchanged':True,'candidate_count':len(options),'measurements':m})
(out/'risk-pose.json').write_text(json.dumps(report,indent=2))
print('RISK POSE',json.dumps(report['diagnostics']),flush=True)
# Audience frame + separate diagnostic close view. Choose camera after pose.
eye=H['eye_mid'](arm);tgt=(eye+target)/2
# Keep C022/C025 front-side baseline; inspect actual hand and face in render.
if ep=='apple':
    pos=Vector((target.x+.68,target.y-1.05,1.28))
    alt=Vector((target.x-.52,target.y-.52,target.z+.37))
else:
    pos=Vector((.65,.99,1.65))
    alt=Vector((target.x+.46,target.y-.54,target.z+.42))
view('contact-audience',pos,tgt,target,36 if ep=='apple' else 40,5.6)
view('contact-detail',alt,target,target,55 if ep=='wrong-mother' else 45,5.6)
(out/'risk-pose.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'risk-pose.blend'))
print('FIRST RISK POSE RENDERED; NO GATE 5 PASS UNTIL VISUAL REVIEW')
