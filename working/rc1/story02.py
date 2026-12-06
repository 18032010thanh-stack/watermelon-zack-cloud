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
def evaluated_points(root):
    dep=bpy.context.evaluated_depsgraph_get()
    pts=[]
    for ob in [root,*root.children_recursive]:
        if ob.type!='MESH':continue
        ev=ob.evaluated_get(dep)
        pts.extend(ev.matrix_world@Vector(v) for v in ev.bound_box)
    if not pts:raise ValueError('No geometry: '+root.name)
    lo=Vector([min(v[i] for v in pts) for i in range(3)])
    hi=Vector([max(v[i] for v in pts) for i in range(3)])
    return lo,hi
def box_points(root):
    lo,hi=evaluated_points(root)
    return [Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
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
        pts=person(M)+box_points(chair);subjects=('Mom','ChairBack1');lens=24
    elif view.endswith('_grip'):
        arm=M if view.startswith('mom') else K
        fwd,left=H['body_frame'](arm)
        front=(fwd+left*.65).normalized()
        a,b=evaluated_points(rug);edge=(a+b)/2;edge[axis]=b[axis] if arm==M else a[axis]
        pts=[H['wp'](arm,arm.pose.bones['lowerarm02.'+s].tail) for s in ('L','R')]+[edge+left*.20,edge-left*.20,H['chest'](arm)]
        subjects=('Mom','Rug') if arm==M else ('Kid','Rug');lens=35
    elif view=='rug':
        a,b=evaluated_points(rug);midp=(a+b)/2
        pts=box_points(chair)+[midp+Vector((.65,0,0)),midp-Vector((.65,0,0))];subjects=('Rug','ChairBack1');lens=24
    else:
        pts=box_points(chair)
        if view=='chair_feet':
            lo,hi=evaluated_points(chair)
            pts=[Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,min(hi.z,lo.z+.38))]
        subjects=('ChairBack1','Rug');lens=24 if view=='chair' else 35
    return choose(H,view,pts,subjects,lens,stop,f,front)
report=[]
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
if sc.render.engine=='CYCLES':sc.cycles.samples=16

# Whole-story draft. Keep contact fit bounded per shot, then solve each sampled
# frame. Reuse the verified rug/chair bake; no new prop mechanics.
for shot in tim['shots']:
    a,b=shot['frame_start'],shot['frame_end'];j=int(shot['id'][1:]);params={}
    for f in sample_frames(shot):
        sc.frame_set(f);row=cue['frames'][f-1];delta=rug.location-r0;u=shot_phase(shot,f)
        for idx,(name,arm,body,sign) in enumerate((('mom',M,MB,1),('kid',K,KB,-1))):
            edge=mid.copy();edge[axis]=hi[axis] if sign>0 else lo[axis];edge.z=hi[2]
            loc=Vector((*st['standing_proxies'][idx],0));yaw=math.degrees(math.atan2(-sign*direction.x,sign*direction.y))
            if name=='kid':loc-=direction*.20*(1-row['kid_approach'])
            else:loc+=direction*.13*row['mom_retreat']
            g=float(row[name+'_grip']);R=H['RIG'][arm]
            if name=='mom' and j<5:g=max(.4,g)
            for n in H['POSE']:
                if arm.pose.bones.get(n):arm.pose.bones[n].matrix_basis.identity()
            # Less extreme crouch, approach rug with body; recorded residual remains diagnostic.
            loc-=direction*sign*.20*g
            moving=1. if (name=='kid' and j in (5,6,7,8) or name=='mom' and j==11) else 0.
            anim_setup(arm,loc,yaw,f,drop=.58*R['hip'].z*g,lean=45*g,moving=moving)
            H['head_turn'](arm,14*sin(pi*u) if j in (2,3,11,12) else 0,16*g)
            if g>0:
                _,left=H['body_frame'](arm)
                for side,sgn in (('L',1),('R',-1)):
                    wr=H['wp'](arm,arm.pose.bones['lowerarm02.'+side].tail)
                    target=edge+delta+left*(sgn*.12)+Vector((0,0,.055))
                    H['reach'](arm,side,wr.lerp(target,g),left*sgn-Vector((0,0,.2)));H['upd']()
                    # Hands point toward fabric; no arbitrary 90-degree wrist roll.
                    D.aim(arm,arm.pose.bones['wrist.'+side],direction*(-sign)+Vector((0,0,-.20)))
            aa,bb,k=row[name+'_face'];H['set_face'](body,(f-1)/30,aa,bb,k,0,f);H['key_pose'](arm,f)
        hide_meshes(M,j<5,f);hide_meshes(K,j in (1,4,6,7,10,11),f)
        if f==a:
            view,lens,stop=row['view'];ok=camera(view,lens,stop,f);finalize_camera(a,b)
            report.append({'shot':shot['id'],'frames':[a,b],'camera_proxy_pass':bool(ok),'status':'DRAFT_FULL_STORY','known_gap':'rug hand contact and feet need visual review' if j in (5,6,7,9,10) else 'visual review pending'})
    print('BAKED',shot['id'],a,b,flush=True)
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'story.blend'))
(out/'story.json').write_text(json.dumps({'episode':'02','frame_count':sc.frame_end,'shots':report,'status':'UNREVIEWED_FULL_STORY_DRAFT'},indent=2))
