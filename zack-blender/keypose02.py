"""Render actual episode 02 key poses from original rig helpers and real prop bake.
Shot stills are a preview, not continuous animation. Keep failed pose/camera evidence."""
import bpy, sys, json, math, random
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
src,props,cues,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src)); import doc_pose as D
sc=bpy.context.scene
cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
rug=bpy.data.objects['Rug'];chair=bpy.data.objects['ChairBack1']
st=json.loads((props/'staging.json').read_text());cue=json.loads((cues/'cues.json').read_text());tim=json.loads((cues/'shot_timing.json').read_text())
assert st['status']=='PROP_BAKE_PASS_ACTORS_PENDING'
assert cue['frame_count']==sc.frame_end==773 and len(tim['shots'])==12
sc.frame_set(1);r0=rug.location.copy()
for ob in (M,K,cam):
    ob.animation_data_clear();ob.rotation_mode='XYZ'
for body in (MB,KB):body.data.shape_keys.animation_data_clear()
for ob in sc.objects:
    if ob.name.startswith(('Mom_Tear','Mom_Lid','Kid_Tear','Kid_Lid')):
        ob.animation_data_clear();ob.hide_render=True
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=sc.frame_end/30)
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    s=orig.index(a);e=orig.index(b,s);exec(compile(orig[s:e],str(src/'kitchen_shots.py'),'exec'),H)
bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
axis=st['axis'];direction=Vector((1,0,0) if axis==0 else (0,1,0));cross=Vector((0,1,0) if axis==0 else (1,0,0))
lo,hi=st['rug_bounds'];mid=Vector([(a+b)/2 for a,b in zip(lo,hi)])
def xyz(ob):return [ob.matrix_world@Vector(c) for c in ob.bound_box]
def eye(arm):return H['eye_mid'](arm)
def target(view):
    if view.endswith('_eyes'):
        p=eye(M if view.startswith('mom') else K);return [p+Vector((x,y,z)) for x in (-.09,.09) for y in (-.09,.09) for z in (-.14,.12)]
    if view.endswith('_grip'):
        arm=M if view.startswith('mom') else K
        p=[H['wp'](arm,arm.pose.bones['lowerarm02.'+s].tail) for s in ('L','R')]
        return p+[sum(p,Vector())/2+Vector((0,0,-.17))]
    if view=='pair':return xyz(MB)+xyz(KB)
    if view=='chair_mom':return xyz(chair)+xyz(MB)
    if view=='chair_feet':
        pts=xyz(chair);z=min(p.z for p in pts);return [Vector((p.x,p.y,z+d)) for p in pts for d in (0,.20)]
    if view=='rug':return xyz(rug)
    return xyz(chair)
def camera(view,lens,stop,f):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from camera_review import choose
    front=None
    def face(arm):
        nonlocal front
        front=H['body_frame'](arm)[0]
        q=eye(arm)
        return [q,q+Vector((0,0,.10)),q-Vector((0,0,.12))]
    def person(arm):
        return [eye(arm),H['chest'](arm),H['wp'](arm,arm.pose.bones['lowerleg02.L'].tail),H['wp'](arm,arm.pose.bones['lowerleg02.R'].tail)]
    def center_points(o):
        pts=[o.matrix_world@Vector(c) for c in o.bound_box]
        p=sum(pts,Vector())/len(pts);return [p,p+Vector((0,0,.12)),p-Vector((0,0,.12))]
    if view in ('kid_eyes','kid_ear','mom_eyes'):
        arm=M if view=='mom_eyes' else K;pts=face(arm);subjects=('Mom',) if arm==M else ('Kid',)
    elif view=='pair':
        pts=person(M)+person(K);subjects=('Mom','Kid')
    elif view=='kid_fridge':
        pts=person(K)+center_points(fridge);subjects=('Kid','Fridge')
    elif view=='spoon_table':
        pts=center_points(spoon)+[H['wp'](M,M.pose.bones['lowerarm02.R'].tail)];subjects=('Mom','P_wooden_spoon','Table')
    elif view in ('kid_table','knuckle_table'):
        pts=[eye(K),H['chest'](K),H['wp'](K,K.pose.bones['lowerarm02.R'].tail)];subjects=('Kid',)
    elif view=='mom_chair':
        pts=person(M)+center_points(chair);subjects=('Mom','ChairFront')
    elif view=='chair_mom':
        pts=person(M)+center_points(chair);subjects=('Mom','ChairBack1')
    elif view.endswith('_grip'):
        arm=M if view.startswith('mom') else K;pts=[H['wp'](arm,arm.pose.bones['lowerarm02.'+s].tail) for s in ('L','R')]+[H['chest'](arm)];subjects=('Mom','Rug') if arm==M else ('Kid','Rug')
    elif view=='rug':
        p=sum([rug.matrix_world@Vector(c) for c in rug.bound_box],Vector())/8;pts=[p,p+Vector((.35,0,0)),p-Vector((.35,0,0))];subjects=('Rug',)
    else:
        pts=center_points(chair)
        if view=='chair_feet':
            z=min((chair.matrix_world@Vector(c)).z for c in chair.bound_box)
            pts=[Vector((q.x,q.y,z+.10)) for q in pts]
        subjects=('ChairBack1',)
    return choose(H,view,pts,subjects,lens,stop,f,front)
report=[]
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
if sc.render.engine=='CYCLES':sc.cycles.samples=16
for shot in tim['shots']:
    f=(shot['frame_start']+shot['frame_end'])//2
    sc.frame_set(f);row=cue['frames'][f-1];delta=rug.location-r0;issues=[]
    for idx,(name,arm,body,sign) in enumerate((('mom',M,MB,1),('kid',K,KB,-1))):
        edge=mid.copy();edge[axis]=hi[axis] if sign>0 else lo[axis];edge.z=hi[2]
        loc=Vector((*st['standing_proxies'][idx],0));yaw=math.degrees(math.atan2(-sign*direction.x,sign*direction.y))
        # Preview the shot's intent at key poses. Routes and full body contact remain pending.
        if name=='kid' and row['kid_approach']<1:
            loc-=direction*.20*(1-row['kid_approach'])
        if name=='mom':
            loc+=direction*.13*row['mom_retreat']
        g=float(row[name+'_grip'])
        if name=='mom' and row['shot']<5:g=max(.4,g)
        R=H['RIG'][arm]
        for n in H['POSE']:
            if arm.pose.bones.get(n):arm.pose.bones[n].matrix_basis.identity()
        loc-=direction*sign*.13*g
        z=-.012-g*R['hip'].z*.62
        H['place_char'](arm,loc,yaw,z,f);H['feet_standing'](arm,loc,yaw,f);H['upd']()
        D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw)
        H['lean'](arm,52*g);H['head_turn'](arm,0,20*g);H['upd']()
        if g>0:
            _,left=H['body_frame'](arm)
            for side,sgn in (('L',1),('R',-1)):
                wrist=H['wp'](arm,arm.pose.bones['lowerarm02.'+side].tail)
                goal=edge+delta+left*(sgn*.12)+Vector((0,0,.055))
                H['reach'](arm,side,wrist.lerp(goal,g),left*sgn-Vector((0,0,.2)));H['upd']()
                error=(H['wp'](arm,arm.pose.bones['lowerarm02.'+side].tail)-goal).length
                if g>=.999 and error>.025:issues.append({'actor':name,'wrist':side,'error_m':error})
        a,b,k=row[name+'_face'];H['set_face'](body,(f-1)/30,a,b,k,0,f);H['key_pose'](arm,f)
    view,lens,stop=row['view'];ok=camera(view,lens,stop,f)
    p=out/(shot['id']+'.png');sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)
    report.append({'shot':shot['id'],'frame':f,'camera_proxy_pass':ok,'issues':issues,'status':'UNREVIEWED_STILL'})
    (out/'preview.json').write_text(json.dumps(report,indent=2))
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'keyposes.blend'))
