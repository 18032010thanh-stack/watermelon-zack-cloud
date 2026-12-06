"""RC1 continuation: continuous critical action pilots. No visual approval."""
import bpy,sys,json,math,random
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
rc,ep,props,cues,out=sys.argv[sys.argv.index('--')+1:]
rc,props,cues,out=map(Path,(rc,props,cues,out))
out.mkdir(parents=True,exist_ok=True)
src=rc/'engine/zack-3d-short/scripts'
sys.path[:0]=[str(src),str(rc/'tools')]
import doc_pose as D
from camera_review import choose
from contact_fit import fit
cue=json.loads((cues/'cues.json').read_text());tim=json.loads((cues/'shot_timing.json').read_text())
sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=cue['frame_count'];sc.render.fps=30
sc.frame_set(1);cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
for ob in (M,K,cam):
    ob.animation_data_clear();ob.rotation_mode='XYZ'
for body in (MB,KB):body.data.shape_keys.animation_data_clear()
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=sc.frame_end/30)
original=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    s=original.index(a);e=original.index(b,s);exec(compile(original[s:e],str(src/'kitchen_shots.py'),'exec'),H)
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
def pts(root):
    dep=bpy.context.evaluated_depsgraph_get();out=[]
    for ob in [root,*root.children_recursive]:
        if ob.type!='MESH':continue
        ev=ob.evaluated_get(dep);mesh=ev.to_mesh()
        try:out.extend(ev.matrix_world@v.co for v in mesh.vertices)
        finally:ev.to_mesh_clear()
    if not out:raise ValueError(root.name)
    return out
def bounds(root):
    p=pts(root);return Vector([min(v[i] for v in p) for i in range(3)]),Vector([max(v[i] for v in p) for i in range(3)])
def wrist(arm,s):
    return H['wp'](arm,arm.pose.bones['lowerarm02.'+s].tail)
def setup(arm,loc,yaw,drop,lean,f):
    for n in H['POSE']:
        if arm.pose.bones.get(n):arm.pose.bones[n].matrix_basis.identity()
    H['place_char'](arm,loc,yaw,-.012-drop,f);H['feet_standing'](arm,loc,yaw,f)
    H['upd']();D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw)
    H['lean'](arm,lean);H['head_turn'](arm,0,12 if lean else 0);H['upd']()
def apply_fit(arm,base,yaw,params,f):
    fwd=Vector((math.sin(math.radians(yaw)),-math.cos(math.radians(yaw)),0))
    setup(arm,base+fwd*params['forward_m'],yaw,params['drop_fraction']*H['RIG'][arm]['hip'].z,params['lean_deg'],f)
def face(arm,body,row,name,f):
    a,b,k=row[name+'_face'];H['set_face'](body,(f-1)/30,a,b,k,0,f);H['key_pose'](arm,f)
def hide_actor(arm,hide):
    for o in arm.children_recursive:
        if o.type=='MESH':o.hide_render=hide
def key_transform(o,f):
    o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
if sc.render.engine=='CYCLES':sc.cycles.samples=12
rows=cue['frames'];shot=tim['shots'][8];a,b=shot['frame_start'],shot['frame_end']
report={'episode':ep,'status':'CONTINUOUS_CRITICAL_ACTION_PILOT_UNREVIEWED','shot':'S09','contact_scope':'wrist proxies and prop surface only; fingers/feet/collision/acting pending','frames':[]}
if ep=='01':
    # S12 seat experiment; original seat ray, continuous lowering, planted foot targets.
    shot=tim['shots'][11];a,b=shot['frame_start'],shot['frame_end']
    report['shot']='S12';report['contact_scope']='seat surface and foot target proxies; balance/mesh collisions/visuals pending'
    report['revision']='working-seat-v1'
    chair=bpy.data.objects['ChairFront'];clo,chi=bounds(chair)
    centre=(clo+chi)/2
    yaw=180.
    # Chair faces +Y towards table. Seat ray at original chair centre.
    dep=bpy.context.evaluated_depsgraph_get();hits=[]
    for ob in [chair,*chair.children_recursive]:
        if ob.type!='MESH':continue
        ev=ob.evaluated_get(dep);inv=ev.matrix_world.inverted()
        for z in (.75,.65,.55):
            ok,pt,_,_=ev.ray_cast(inv@Vector((centre.x,centre.y,z)),inv.to_3x3()@Vector((0,0,-1)))
            if ok:
                hz=(ev.matrix_world@pt).z
                if .25<hz<.60:hits.append(hz)
    if not hits:raise RuntimeError('Seat surface not measured')
    seat=max(hits)
    R=H['RIG'][M];hip_rest=R['hip'].z
    # Pelvis stays ahead of chair back. Feet remain in front of seat.
    fwd=Vector((0,1,0));base=Vector((centre.x,centre.y+.035,0))
    foot_base=base+fwd*.23
    drop=max(0.,hip_rest-seat-.09)
    start=max(a,(a+b)//2-14);end=min(b,start+29)
    for f in range(start,end+1):
        sc.frame_set(f);row=rows[f-1]
        u=(f-start)/max(1,end-start);u=u*u*(3-2*u)
        loc=base+fwd*(.16*(1-u))
        setup(M,loc,yaw,drop*u,16*math.sin(math.pi*u),f)
        H['feet_standing'](M,foot_base,yaw,f);H['upd']()
        if u>.2:
            for sd,sx in [('L',1),('R',-1)]:
                hip=H['wp'](M,M.pose.bones['upperleg01.'+sd].head)
                knee=H['wp'](M,M.pose.bones['lowerleg01.'+sd].head)
                goal=hip.lerp(knee,.68)+Vector((0,0,.07))
                wr=wrist(M,sd);H['reach'](M,sd,wr.lerp(goal,u),Vector((-sx,.15,-.4)))
        face(M,MB,row,'mom',f)
        hip=sum((H['wp'](M,M.pose.bones['upperleg01.'+s].head) for s in ['L','R']),Vector())/2
        report['frames'].append({'frame':f,'seat_progress':u,'hip_world':list(hip),'seat_z':seat,'hip_above_seat_m':hip.z-seat,'ankle_target_errors_m':[(H['wp'](M,M.pose.bones['lowerleg02.'+s].tail)-R['tg'][s].location).length for s in ['L','R']]})
        if f==start:
            hide_actor(K,True)
            points=[H['eye_mid'](M),hip,H['wp'](M,M.pose.bones['lowerleg02.L'].tail),H['wp'](M,M.pose.bones['lowerleg02.R'].tail),Vector((centre.x,centre.y,seat)),Vector((centre.x,clo.y,chi.z))]
            report['camera_proxy_pass']=choose(H,'seat',points,('Mom','ChairFront'),24,7.1,f,Vector((.85,.35,0)).normalized())
    report['seat_z']=seat
    report['seat_acceptance']='UNVERIFIED actual seat mesh, pelvis and foot contact'
elif ep=='02':
    st=json.loads((props/'staging.json').read_text());assert st['status']=='PROP_BAKE_PASS_ACTORS_PENDING'
    rug=bpy.data.objects['Rug'];chair=bpy.data.objects['ChairBack1'];sc.frame_set(1);r0=rug.location.copy();c0=chair.location.copy()
    ax=st['axis'];direction=Vector((1,0,0) if ax==0 else (0,1,0))
    lo,hi=st['rug_bounds'];mid=Vector([(x+y)/2 for x,y in zip(lo,hi)])
    # Select up to 30 consecutive frames with most travel, no invented timing.
    candidates=range(a,max(a+1,b-29+1))
    start=max(candidates,key=lambda f:abs(rows[min(b,f+29)-1]['travel_m']-rows[f-1]['travel_m']))
    end=min(b,start+29);f=start;sc.frame_set(f)
    base=Vector((*st['standing_proxies'][1],0));yaw=math.degrees(math.atan2(direction.x,-direction.y))
    edge=mid.copy();edge[ax]=lo[ax];edge.z=hi[2]
    left=Vector((math.cos(math.radians(yaw)),math.sin(math.radians(yaw)),0))
    def goals(delta):
        return [(side,edge+delta+left*(sign*.12)+Vector((0,0,.055)),left*sign-Vector((0,0,.2))) for side,sign in [('L',1),('R',-1)]]
    # Fit the furthest reach first, then check all frames instead of midpoint only.
    params=fit(H,K,goals(rug.location-r0),base,yaw,f,lambda pos,heading,drop,lean,frame:setup(K,pos,heading,drop,lean,frame))
    report['revision']='working-pull-v2'
    report['contact_scope']='continuous wrist targets, stable stance and prop slip; finger mesh and body balance pending'
    # Keep planted foot positions for short pull; do not hide physical residual.
    for f in range(start,end+1):
        sc.frame_set(f);row=rows[f-1];delta=rug.location-r0
        apply_fit(K,base,yaw,params,f);g=float(row['kid_grip'])
        errs=[]
        for side,goal,pole in goals(delta):
            target=wrist(K,side).lerp(goal,g)
            H['reach'](K,side,target,pole);H['upd']()
            errs.append((wrist(K,side)-goal).length)
        mbase=Vector((*st['standing_proxies'][0],0));myaw=math.degrees(math.atan2(-direction.x,direction.y))
        setup(M,mbase,myaw,0,2*math.sin(f/15),f)
        face(K,KB,row,'kid',f);face(M,MB,row,'mom',f)
        report['frames'].append({'frame':f,'grip_weight':g,'wrist_errors_m':errs,'travel_m':row['travel_m'],'prop_slip_m':((chair.location-c0)-delta).length})
        if f==start:
            # Entire chair plus boy's hands and actual rug edge; intentional fixed shot for motion test.
            l,h=bounds(chair);points=[Vector((x,y,z)) for x in (l.x,h.x) for y in (l.y,h.y) for z in (l.z,h.z)]
            kl,kh=bounds(K);points += [Vector((x,y,z)) for x in (kl.x,kh.x) for y in (kl.y,kh.y) for z in (kl.z,kh.z)]
            points += [wrist(K,'L'),wrist(K,'R'),H['eye_mid'](K),edge+delta]
            report['camera_proxy_pass']=choose(H,'pull',points,('Kid','ChairBack1','Rug'),18,8,f,None)
    report['grip_fit']=params
else:raise ValueError(ep)
report['start']=start;report['end']=end
assert len(report['frames'])==end-start+1
# Re-evaluate keyed transforms at all rendered frames; actual final physical QA is still required.
for f in range(start,end+1):
    sc.frame_set(f);H['upd']()
    rr=report['frames'][f-start]
    if ep=='01':
        hip=sum((H['wp'](M,M.pose.bones['upperleg01.'+s].head) for s in ['L','R']),Vector())/2
        rr['evaluated_hip_above_seat_m']=hip.z-seat
        if abs(rr['evaluated_hip_above_seat_m']-rr['hip_above_seat_m'])>.005:raise RuntimeError('Seat root evaluation mismatch')
    else:
        actual=((chair.location-c0)-(rug.location-r0)).length
        rr['evaluated_prop_slip_m']=actual
        if actual>1e-5:raise RuntimeError('Prop slip')
(out/'pilot.json').write_text(json.dumps(report,indent=2))
sc.frame_set(start);bpy.ops.wm.save_as_mainfile(filepath=str(out/'pilot.blend'))
print('PILOT BAKED',ep,start,end,'NOT VISUALLY APPROVED')
