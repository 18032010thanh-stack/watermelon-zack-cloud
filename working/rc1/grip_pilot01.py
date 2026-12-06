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
    impacts=[i['frame'] for i in cue['impacts'] if i['shot']==9]
    assert len(impacts)==3
    start=max(a,impacts[0]-3);end=min(b,impacts[-1]+4)
    table=bpy.data.objects['Table'];spoon=bpy.data.objects['P_wooden_spoon']
    tlo,thi=bounds(table);top=thi.z;tm=(tlo+thi)/2
    world=spoon.matrix_world.copy();spoon.rotation_mode='QUATERNION'
    raw=np.asarray([tuple(v) for v in pts(spoon)])
    center=raw.mean(0);_,_,vh=np.linalg.svd(raw-center,full_matrices=False);axis=vh[0]
    projection=(raw-center)@axis
    lo,hi=projection.min(),projection.max();length=hi-lo
    assert .08<length<.60,'Unexpected spoon dimensions'
    # Detect wider bowl end from mesh cross section; still requires visual confirmation.
    def width(mask):
        cloud=raw[mask]-center;long=(cloud@axis)[:,None]*axis
        return float(np.linalg.norm(cloud-long,axis=1).max())
    if width(projection>hi-.22*length)<width(projection<lo+.22*length):
        axis=-axis;projection=-projection;lo,hi=projection.min(),projection.max()
    grip=Vector(center+axis*(lo+.23*(hi-lo)));bowl=Vector(center+axis*(hi-.12*(hi-lo)))
    target=Vector((tm.x+.08,thi.y-.19,top))
    direction=Vector((0,-.96,-.28)).normalized()
    rotation=Vector(axis).rotation_difference(direction).to_matrix().to_4x4()
    T=Matrix.Translation(target)@rotation@Matrix.Translation(-bowl)
    # Set exact lowest surface to table height; then lift between impacts.
    T.translation.z+=top-min((T@Vector(p)).z for p in raw)
    base=Vector((tm.x,thi.y+.29,0));yaw=0.
    # Working-only experiment: align hand to a power grip, fit the grip centre
    # rather than the forearm endpoint. Bone proxy is not finger mesh contact.
    P=M.pose.bones; pole=Vector((-1,.1,-.4))
    finger_axis=Vector((.92,-.25,-.30)).normalized()
    def grasp():
        D.aim(M,P['wrist.R'],finger_axis)
        D.rot_world(M,P['wrist.R'],finger_axis,65)
        for digit in '2345':
            for j,angle in enumerate((42,58,40),1):
                pb=P[f'finger{digit}-{j}.R']
                pb.rotation_mode='XYZ';pb.rotation_euler=(math.radians(angle),0,0)
        for j,angle in enumerate((18,30,20),1):
            pb=P[f'finger1-{j}.R'];pb.rotation_mode='XYZ';pb.rotation_euler=(math.radians(angle),0,0)
        H['upd']()
        # Mean of proximal/middle finger joints estimates the handle enclosure.
        return sum((H['wp'](M,P[f'finger{d}-2.R'].head) for d in '2345'),Vector())/4
    setup(M,base,yaw,.35*H['RIG'][M]['hip'].z,25,impacts[1])
    initial=grasp()-wrist(M,'R')
    g0=T@grip-initial
    f=impacts[1];sc.frame_set(f)
    params=fit(H,M,[('R',g0,pole)],base,yaw,f,lambda pos,heading,drop,lean,frame:setup(M,pos,heading,drop,lean,frame))
    hide_actor(K,True)
    for f in range(start,end+1):
        sc.frame_set(f);row=rows[f-1]
        nearest=min(abs(f-i) for i in impacts)
        lift=.045*min(1.,nearest/3.)**.7
        X=Matrix.Translation(Vector((0,0,lift)))@T
        apply_fit(M,base,yaw,params,f)
        goal=X@grip-initial
        for iteration in range(3):
            H['reach'](M,'R',goal,pole);H['upd']()
            palm=grasp();goal+=X@grip-palm
        grip_proxy_error=(palm-X@grip).length
        spoon.matrix_world=X@world;key_transform(spoon,f);H['upd']()
        face(M,MB,row,'mom',f)
        bottom=min((X@Vector(p)).z for p in raw)
        report['frames'].append({'frame':f,'impact':f in impacts,'surface_gap_m':bottom-top,'grip_center_proxy_error_m':grip_proxy_error,'wrist_correction_remaining_m':(wrist(M,'R')-goal).length})
        if f==start:
            points=[X@grip,X@bowl,palm,wrist(M,'R'),target,H['chest'](M)]
            ok=choose(H,'spoon_table',points,('Mom','P_wooden_spoon','Table'),35,5.6,f,Vector((.7,-.7,0)).normalized())
            report['camera_proxy_pass']=ok
    report['impact_frames']=impacts;report['grip_fit']=params;report['revision']='working-grip-v2';report['contact_scope']='finger joint centre proxy only; real mesh grip/pose and collision must be inspected'
elif ep=='02':
    st=json.loads((props/'staging.json').read_text());assert st['status']=='PROP_BAKE_PASS_ACTORS_PENDING'
    rug=bpy.data.objects['Rug'];chair=bpy.data.objects['ChairBack1'];sc.frame_set(1);r0=rug.location.copy();c0=chair.location.copy()
    ax=st['axis'];direction=Vector((1,0,0) if ax==0 else (0,1,0))
    lo,hi=st['rug_bounds'];mid=Vector([(x+y)/2 for x,y in zip(lo,hi)])
    # Select up to 30 consecutive frames with most travel, no invented timing.
    candidates=range(a,max(a+1,b-29+1))
    start=max(candidates,key=lambda f:abs(rows[min(b,f+29)-1]['travel_m']-rows[f-1]['travel_m']))
    end=min(b,start+29);f=(start+end)//2;sc.frame_set(f)
    base=Vector((*st['standing_proxies'][1],0));yaw=math.degrees(math.atan2(direction.x,-direction.y))
    edge=mid.copy();edge[ax]=lo[ax];edge.z=hi[2]
    left=Vector((math.cos(math.radians(yaw)),math.sin(math.radians(yaw)),0))
    def goals(delta):
        return [(side,edge+delta+left*(sign*.12)+Vector((0,0,.055)),left*sign-Vector((0,0,.2))) for side,sign in [('L',1),('R',-1)]]
    params=fit(H,K,goals(rug.location-r0),base,yaw,f,lambda pos,heading,drop,lean,frame:setup(K,pos,heading,drop,lean,frame))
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
            points += [wrist(K,'L'),wrist(K,'R'),H['eye_mid'](K),edge+delta]
            report['camera_proxy_pass']=choose(H,'pull',points,('Kid','ChairBack1','Rug'),24,7.1,f,None)
    report['grip_fit']=params
else:raise ValueError(ep)
report['start']=start;report['end']=end
assert len(report['frames'])==end-start+1
# Re-evaluate keyed transforms at all rendered frames; actual final physical QA is still required.
for f in range(start,end+1):
    sc.frame_set(f);H['upd']()
    rr=report['frames'][f-start]
    if ep=='01':
        # Detect stale prop transforms in evaluated mesh rather than just intended matrices.
        actual=bounds(spoon)[0].z-top
        rr['evaluated_surface_gap_m']=actual
        if abs(actual-rr['surface_gap_m'])>.003:raise RuntimeError('Spoon transform changed on frame evaluation')
    else:
        actual=((chair.location-c0)-(rug.location-r0)).length
        rr['evaluated_prop_slip_m']=actual
        if actual>1e-5:raise RuntimeError('Prop slip')
(out/'pilot.json').write_text(json.dumps(report,indent=2))
sc.frame_set(start);bpy.ops.wm.save_as_mainfile(filepath=str(out/'pilot.blend'))
print('PILOT BAKED',ep,start,end,'NOT VISUALLY APPROVED')
