"""Episode 01 diagnostic key poses. Uses original rig helpers. Not a continuous bake."""
import bpy, sys, json, math, random
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
src,cues,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src)); import doc_pose as D
sc=bpy.context.scene
cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
rug=bpy.data.objects['Rug'];chair=bpy.data.objects['ChairFront']
cue=json.loads((cues/'cues.json').read_text());tim=json.loads((cues/'shot_timing.json').read_text())
assert cue['frame_count']==834 and len(tim['shots'])==14
sc.frame_end=cue['frame_count'];sc.render.fps=30;sc.frame_set(1)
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

table=bpy.data.objects['Table'];fridge=bpy.data.objects['FridgeBody'];spoon=bpy.data.objects['P_wooden_spoon']
def points(root):
    result=[]
    for o in [root,*root.children_recursive]:
        if o.type!='MESH':continue
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        result.extend(ev.matrix_world @ Vector(v) for v in ev.bound_box)
    if not result:raise ValueError(root.name)
    return result
def bounds(root):
    p=points(root)
    return Vector([min(v[i] for v in p) for i in range(3)]),Vector([max(v[i] for v in p) for i in range(3)])
def center(o):
    a,b=bounds(o);return (a+b)/2
def yaw(a,b):
    d=b-a;return math.degrees(math.atan2(d.x,-d.y))
def eye(o):return H['eye_mid'](o)
def wrist(arm,side='R'):return H['wp'](arm,arm.pose.bones['lowerarm02.'+side].tail)
def overlap(a,b):
    dep=bpy.context.evaluated_depsgraph_get()
    def tree(ob):
        ev=ob.evaluated_get(dep);mesh=ev.to_mesh()
        try:return BVHTree.FromPolygons([ev.matrix_world @ v.co for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons])
        finally:ev.to_mesh_clear()
    ta=[(o.name,tree(o)) for o in [a,*a.children_recursive] if o.type=='MESH']
    tb=[(o.name,tree(o)) for o in [b,*b.children_recursive] if o.type=='MESH']
    return [[n,m] for n,t in ta for m,u in tb if t.overlap(u)]
tlo,thi=bounds(table);clo,chi=bounds(chair);sl,sh=bounds(spoon)
tm=(tlo+thi)/2;top=thi.z
if not .50<top<.57:raise ValueError('Original table height mismatch')
spoon_home=spoon.matrix_world.copy()
# A table surface diagnostic uses the spoon's original world-aligned dimensions.
spoon_offset=center(spoon)-spoon.matrix_world.translation
kid_start=Vector((1.42,-.64,0));kid_near=Vector((1.42,.30,0))
mom_stand=Vector((-1.08,-.03,0))
def standing(arm,loc,heading,f,drop=0,lean=0):
    H['place_char'](arm,loc,heading,-.012-drop,f)
    H['feet_standing'](arm,loc,heading,f);H['upd']()
    D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=heading);H['lean'](arm,lean);H['upd']()
def hand(arm,goal):
    _,left=H['body_frame'](arm);H['reach'](arm,'R',goal,-left+Vector((0,0,-.3)));H['upd']()
    return (wrist(arm)-goal).length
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
        q=eye(K);front=H['body_frame'](K)[0]*.5+Vector((-1,0,0))*.866
        front.normalize();pts=[q,H['chest'](K),center(fridge)+Vector((0,-.38,.30))];subjects=('Kid','Fridge')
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
    if view in ('kid_table','knuckle_table'):
        aim=sum(pts,Vector())/len(pts)
        # Inspect from the open end of the table, below the tabletop.
        dep=bpy.context.evaluated_depsgraph_get()
        choices=[]
        for pos in (Vector((thi.x+.38,tm.y,.24)),Vector((tlo.x-.38,tm.y,.24)),Vector((tm.x,tlo.y-.38,.24)),Vector((tm.x,thi.y+.38,.24))):
            cam.location=pos;cam.rotation_euler=(aim-pos).to_track_quat('-Z','Y').to_euler();cam.data.lens=24;H['upd']()
            good=0
            for pt in pts:
                d=pt-pos
                if d.length<.05:continue
                hit,loc,_,_,ob,_=sc.ray_cast(dep,pos,d.normalized(),distance=d.length-.025)
                names=[]
                while ob:names.append(ob.name);ob=ob.parent
                q=world_to_camera_view(sc,cam,pt)
                if q.z>0 and .05<q.x<.95 and .05<q.y<.95 and (not hit or any(n.startswith('Kid') for n in names) and (pt-loc).length<.18):good+=1
            choices.append((good,pos))
        good,pos=max(choices,key=lambda v:v[0]);H['set_cam'](pos,aim,24,aim,f,5.6)
        return good==len(pts)
    return choose(H,view,pts,subjects,lens,stop,f,front)
report=[]
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
if sc.render.engine=='CYCLES':sc.cycles.samples=16
for shot in tim['shots']:
    j=int(shot['id'][1:]);f=(shot['frame_start']+shot['frame_end'])//2
    sc.frame_set(f);row=cue['frames'][f-1];issues=[]
    for arm in (M,K):
        for p in arm.pose.bones:p.matrix_basis.identity()
        for p in arm.pose.bones:
            for con in p.constraints:con.influence=1.
    kloc=kid_start.lerp(kid_near,row['kid_approach'])
    ky=yaw(kloc,center(fridge) if j<8 else mom_stand)
    my=yaw(mom_stand,tm)
    if j==6:ky=yaw(kloc,mom_stand);my=yaw(mom_stand,kloc)
    if j>=12:
        # Seat contact is a provisional IK pose: obtain ray height above chair centre.
        seat=None;dep=bpy.context.evaluated_depsgraph_get()
        for o in [chair,*chair.children_recursive]:
            if o.type!='MESH':continue
            ev=o.evaluated_get(dep);inv=ev.matrix_world.inverted()
            pos=Vector(((clo.x+chi.x)/2,(clo.y+chi.y)/2,.75))
            hit,p,_,_=ev.ray_cast(inv@pos,inv.to_3x3()@Vector((0,0,-1)))
            if hit:
                z=(ev.matrix_world@p).z
                if .20<z<.65:seat=max(seat or 0,z)
        if seat is None:raise RuntimeError('No seat ray intersection')
        mloc=Vector(((clo.x+chi.x)/2,(clo.y+chi.y)/2,0));my=yaw(mloc,tm)
        standing(M,mloc,my,f,drop=max(0,H['RIG'][M]['hip'].z-seat-.09),lean=-6 if j==14 else 3)
        issues.append({'check':'seat contact','status':'PROVISIONAL','seat_z':seat})
    else:standing(M,mom_stand,my,f,drop=.27 if j in (1,5,9) else 0,lean=35 if j in (1,5,9) else 0)
    standing(K,kloc,ky,f,lean=-8 if j in (1,5) else 8 if j in (4,7) else 0)
    if j in (1,5,6,8,9):
        goal=Vector((tm.x+.10,thi.y-.10,top+.065)) if j in (1,5,9) else wrist(M)
        err=hand(M,goal)
        if err>.025:issues.append({'check':'spoon grip','error_m':err})
        spoon.matrix_world=spoon_home.copy()
        spoon.matrix_world.translation=wrist(M)+Vector((0,-.08,0))-spoon_offset
        issues.append({'check':'spoon tip impact','status':'UNVERIFIED'})
    else:
        spoon.matrix_world=spoon_home.copy()
        spoon.matrix_world.translation=Vector((tm.x+.23,tm.y,top+.018))-spoon_offset
    if j==6:
        hand(K,H['chest'](K)+Vector((0,-.18,.04)))
    if j>=11:
        # Low horizontal diagnostic pose, not yet a contact-accurate crawl animation.
        for p in K.pose.bones:
            for con in p.constraints:con.influence=0.
        for p in K.pose.bones:p.matrix_basis.identity()
        K.rotation_euler=(math.pi/2,0,math.pi/2);K.location=(0,0,0);H['upd']()
        a,b=bounds(K);K.location+=Vector((tm.x-(a.x+b.x)/2,tm.y-(a.y+b.y)/2,.015-a.z));H['upd']()
        K.keyframe_insert('location',frame=f);K.keyframe_insert('rotation_euler',frame=f)
        for pb in K.pose.bones:
            for con in pb.constraints:con.keyframe_insert('influence',frame=f)
        collisions=overlap(K,table);a,b=bounds(K)
        issues.append({'check':'crawl proxy','collisions':collisions,'kid_top':b.z,'status':'NOT_APPROVED'})
        if j==13:issues.append({'check':'knuckle contact','status':'NOT_BAKED'})
    for name,arm,body in [('mom',M,MB),('kid',K,KB)]:
        a,b,k=row[name+'_face'];H['set_face'](body,(f-1)/30,a,b,k,0,f);H['key_pose'](arm,f)
    view,lens,stop=row['view'];ok=camera(view,lens,stop,f)
    # Evaluate the keyed pose at render time; record the actual root transform.
    H['upd']()
    expected=K.matrix_world.translation.copy()
    sc.frame_set(f);H['upd']()
    if (K.matrix_world.translation-expected).length>.005:
        raise RuntimeError('Kid root transform changed during frame evaluation')
    sc.render.filepath=str(out/(shot['id']+'.png'));bpy.ops.render.render(write_still=True)
    report.append({'shot':shot['id'],'frame':f,'camera_proxy_pass':ok,'issues':issues,'status':'UNREVIEWED_STILL'})
    (out/'preview.json').write_text(json.dumps(report,indent=2))
