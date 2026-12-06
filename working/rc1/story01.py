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
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
cam.data.animation_data_clear()
# Story-wide draft: all shot boundaries plus 10 Hz pose samples, not final animation.
from math import sin,pi
from mathutils import Quaternion
def sample_frames(shot):
    a,b=shot['frame_start'],shot['frame_end'];return sorted({a,b,*range(a,b+1,3)})
def shot_phase(shot,f):
    return (f-shot['frame_start'])/max(1,shot['frame_end']-shot['frame_start'])
def anim_setup(arm,loc,yaw,f,drop=0,lean=0,moving=0):
    H['place_char'](arm,loc,yaw,-.012-drop,f); H['feet_standing'](arm,loc,yaw,f)
    R=H['RIG'][arm]; forward,left=H['body_frame'](arm); t=f/30
    for side,phase in [('L',0),('R',pi)]:
        q=2*pi*t/.8+phase; foot=R['tg'][side]
        foot.location+=forward*(.075*sin(q)*moving)+Vector((0,0,.045*max(0,sin(q))*moving));foot.keyframe_insert('location',frame=f)
    H['upd']();D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw,swing_L=12*sin(2*pi*t/.8)*moving,swing_R=-12*sin(2*pi*t/.8)*moving)
    H['lean'](arm,lean+1.3*sin(t*2.1));H['upd']()
def hide_meshes(arm,hide,f):
    for o in [arm,*arm.children_recursive]:
        if o.type=='MESH':o.hide_render=hide;o.keyframe_insert('hide_render',frame=f)
def finalize_camera(a,b):
    # Hold first shot composition with subtle dolly. Cuts are keyed constant at camera tracks.
    loc=cam.location.copy();rot=cam.rotation_euler.copy();lens=cam.data.lens; focus=cam.data.dof.focus_distance; stop=cam.data.dof.aperture_fstop
    H['set_cam'](loc,loc+rot.to_matrix()@Vector((0,0,-focus)),lens,loc+rot.to_matrix()@Vector((0,0,-focus)),a,stop)
    end=loc+rot.to_matrix()@Vector((0,0,-.045));target=loc+rot.to_matrix()@Vector((0,0,-focus))
    H['set_cam'](end,target,lens,target,b,stop)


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

# Build complete story from recorded cue timeline; the low crouch is an explicit
# working approximation, not a verified crawl. Spoon aligns to actual finger span.
def spoon_grasp(f,impact_weight):
    # preserve a natural forearm orientation; remove arbitrary wrist roll.
    P=M.pose.bones;fwd,left=H['body_frame'](M)
    goal=Vector((tm.x+.10,thi.y-.10,top+.085+.035*impact_weight))
    H['reach'](M,'R',goal,-left+Vector((0,0,-.3)))
    D.relaxed_hands(M,twist=5)
    D.aim(M,P['wrist.R'],fwd+Vector((0,0,-.12)))
    H['upd']()
    fingers=[H['wp'](M,P[f'finger{d}-2.R'].head) for d in '2345']
    grip=sum(fingers,Vector())/4
    # Orient long spoon axis along measured transverse span of the fingers.
    axis=(fingers[-1]-fingers[0]).normalized()
    from mathutils import Matrix
    orig_axis=Vector((0,1,0))
    # Use the dominant axis of original spoon world bounds, not arbitrary rotation.
    spans=sh-sl; orig_axis=Vector([float(i==max(range(3),key=lambda j:spans[j])) for i in range(3)])
    if axis.dot(Vector((0,-1,0)))<0:axis=-axis
    q=orig_axis.rotation_difference(axis)
    grip0=(sl+sh)/2-orig_axis*max(spans)*.22
    spoon.matrix_world=Matrix.Translation(grip)@q.to_matrix().to_4x4()@Matrix.Translation(-grip0)@spoon_home
    spoon.rotation_mode='QUATERNION'
    spoon.keyframe_insert('location',frame=f);spoon.keyframe_insert('rotation_quaternion',frame=f)
    H['upd']()
impacts=[x['frame'] for x in cue['impacts']]
for shot in tim['shots']:
    j=int(shot['id'][1:]);a,b=shot['frame_start'],shot['frame_end']
    for f in sample_frames(shot):
        sc.frame_set(f);row=cue['frames'][f-1];u=shot_phase(shot,f)
        t=f/30;ka=float(row['kid_approach'])
        kloc=kid_start.lerp(kid_near,ka);ky=yaw(kloc,center(fridge) if j<8 else mom_stand)
        my=yaw(mom_stand,tm);mloc=mom_stand.copy()
        if j>=11:
            progress=float(row['kid_crawl']);entry=Vector((thi.x+.22,tm.y,0));kloc=kid_near.lerp(entry,min(1,progress*2))
            kloc=kloc.lerp(Vector((tm.x+.22,tm.y,0)),max(0,progress*2-1));ky=yaw(kloc,tm)
        if j>=12:
            seat=.4516385793685913;seatloc=Vector(((clo.x+chi.x)/2,(clo.y+chi.y)/2+.035,0))
            sit=float(row['mom_sit']);mloc=mom_stand.lerp(seatloc,sit);my=180
            anim_setup(M,mloc,my,f,drop=max(0,H['RIG'][M]['hip'].z-seat-.09)*sit,lean=12*sin(pi*sit),moving=sin(pi*sit))
            H['feet_standing'](M,mloc+Vector((0,.20*sit,0)),my,f)
        else:
            anim_setup(M,mloc,my,f,drop=.27 if j in (1,5,9) else .04,lean=35 if j in (1,5,9) else 4)
        moving=(1. if j in (2,3,11) else 0.)
        anim_setup(K,kloc,ky,f,drop=(.42*H['RIG'][K]['hip'].z if j>=11 else 0),lean=(55 if j>=11 else (-7 if j in (1,5) else 5)),moving=moving)
        # Mystery shots intentionally exclude the source of the noise.
        hide_meshes(M,j in (1,2,3,4,5,7),f)
        hide_meshes(K,j in (9,10,12,14),f)
        if j in (1,5,9):
            nearby=[abs(f-i) for i in impacts if a<=i<=b];lift=min(1,min(nearby,default=3)/3)
            spoon_grasp(f,lift)
        elif j<10:
            spoon_grasp(f,.7)
        else:
            spoon.matrix_world=spoon_home.copy();spoon.matrix_world.translation=Vector((tm.x+.23,tm.y,top+.018))-spoon_offset
            spoon.keyframe_insert('location',frame=f);spoon.keyframe_insert('rotation_quaternion',frame=f)
        spoon.hide_render=j in (1,2,3,4,5,7);spoon.keyframe_insert('hide_render',frame=f)
        if j in (6,7,8):
            H['head_turn'](K,18*sin(pi*u),0);H['reach'](K,'R',H['chest'](K)+Vector((0,-.15,.06)),Vector((-.5,0,-.6)))
        if j==13:
            fwd,left=H['body_frame'](K);goal=H['chest'](K)+fwd*.12+Vector((0,0,.10+.04*sin(t*12)))
            H['reach'](K,'R',goal,-left+Vector((0,0,-.3)))
        for name,arm,body in [('mom',M,MB),('kid',K,KB)]:
            aa,bb,k=row[name+'_face'];H['set_face'](body,(f-1)/30,aa,bb,k,0,f);H['key_pose'](arm,f)
        if f==a:
            view,lens,stop=row['view'];ok=camera(view,lens,stop,f);finalize_camera(a,b)
            report.append({'shot':shot['id'],'frames':[a,b],'camera_proxy_pass':bool(ok),'status':'DRAFT_FULL_STORY','known_gap':'crawl/knuckle/seat/spoon mesh contact requires review' if j>=9 else 'visual review pending'})
    print('BAKED',shot['id'],a,b,flush=True)
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'story.blend'))
(out/'story.json').write_text(json.dumps({'episode':'01','frame_count':sc.frame_end,'shots':report,'status':'UNREVIEWED_FULL_STORY_DRAFT'},indent=2))
