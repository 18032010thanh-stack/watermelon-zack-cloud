"""G5 C033: independently solve natural mouth approach; preserve C031 grip."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector,Matrix
import json
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src));import doc_pose as D
sc=bpy.context.scene;sc.frame_set(1);arm=bpy.data.objects['Mom_rig'];P=arm.pose.bones
cam=bpy.data.objects['Cam'];sc.camera=cam
spoon=bpy.data.objects['P_wooden_spoon'];bowl=bpy.data.objects['P_wooden_bowl_01']
def upd():bpy.context.view_layer.update()
H=dict(bpy=bpy,D=D,math=math,Vector=Vector,Matrix=Matrix,upd=upd,sc=sc,cam=cam,cd=cam.data,Z=Vector((0,0,1)))
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('POSE = ','# ---------------------------------------------------------------- props'),('def set_cam(','# ---------------------------------------------------------------- per-frame bake')]:
    i=orig.index(a);j=orig.index(b,i);exec(compile(orig[i:j],str(src/'kitchen_shots.py'),'exec'),H)
def wrist():upd();return arm.matrix_world@P['wrist.L'].matrix
def wp(n,tail=False):return H['wp'](arm,P[n].tail if tail else P[n].head)
def verts(root):
    upd();dep=bpy.context.evaluated_depsgraph_get();vs=[]
    for o in [root,*root.children_recursive]:
        if o.type!='MESH':continue
        e=o.evaluated_get(dep);m=e.to_mesh()
        try:vs.extend(e.matrix_world@v.co for v in m.vertices)
        finally:e.to_mesh_clear()
    assert vs,root.name
    return vs
def center(root):
    vs=verts(root);return Vector([(min(v[i] for v in vs)+max(v[i] for v in vs))/2 for i in range(3)])
# Do not reinitialize the already reviewed rig: preserve constraints, body
# morphs and finger matrices. Freeze action evaluation for independent poses
# by restoring original matrix_basis, never resetting to rest between tests.
base={p.name:p.matrix_basis.copy() for p in P}
w0=wrist();rest=spoon.matrix_world.copy();local=w0.inverted()@rest
base_z=min(v.z for v in verts(spoon));eye=H['eye_mid'](arm)
fw,left=H['body_frame'](arm);pole=left+Vector((0,0,-.65))
fingers=[p.name for p in P if p.name.startswith('finger') and p.name.endswith('.L')]
report={'status':'G5_LIFT_POSES_UNREVIEWED','source':'C031 packed high-lift scene, artifact 15992168399','owner':'Mom_rig:wrist.L','spoon_rest_bottom_z':base_z,'relative_transform':[list(x) for x in local],'poses':[],'limits':['Only independent lift poses. No motion, scoop, mouth, return or GATE5 approval.','Relative transform invariance does not prove skin contact; inspect full frame and crop.']}
def restore():
    for p in P:p.matrix_basis=base[p.name].copy()
    spoon.matrix_world=rest;upd()
def solve(goal,rotation):
    H['reach'](arm,'L',goal,pole)
    upd()
    m=rotation.copy();m.translation=wp('wrist.L')
    P['wrist.L'].matrix=arm.matrix_world.inverted()@m;upd()
    # Reapply actual approved finger articulation in wrist-local space.
    for n in fingers:P[n].matrix_basis=base[n].copy()
    upd()
    # Transfer only after grip pose has been applied. One owner.
    spoon.matrix_world=wrist()@local;upd()
def measure(goal):
    w=wrist();hand=(wp('wrist.L',True)-wp('wrist.L')).normalized()
    fore=(wp('wrist.L')-wp('lowerarm01.L')).normalized()
    bend=math.degrees(math.acos(max(-1,min(1,hand.dot(fore)))))
    relative=w.inverted()@spoon.matrix_world
    diff=max(abs(relative[i][j]-local[i][j]) for i in range(4) for j in range(4))
    clearance=min(v.z for v in verts(spoon))-base_z
    return {'wrist_error_m':(wp('wrist.L')-goal).length,'wrist_bend_deg':bend,'minimum_spoon_rise_m':clearance,'owner_matrix_max_delta':diff}
def render(name,pos,tgt,focus,lens,stop):
    # Set camera after pose. Do not call frame_set, which would evaluate
    # previously saved grip keys and undo this independently posed still.
    H['set_cam'](Vector(pos),Vector(tgt),lens,Vector(focus),1,stop);upd()
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.cycles.samples=16;sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)

# Preserve the existing wrist-local grip transform and finger articulation.
# Use evaluated head axes and a face mesh surface ray for a *candidate* lip
# landmark. This is not a semantic mouth detector; visual crop decides.
from mathutils.bvhtree import BVHTree
import numpy as np
body=bpy.data.objects['Mom_body']
def face_tree():
    dep=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(dep);me=ev.to_mesh()
    try:
        v=[ev.matrix_world@q.co for q in me.vertices]
        f=[tuple(poly.vertices) for poly in me.polygons]
        return BVHTree.FromPolygons(v,f)
    finally:ev.to_mesh_clear()
# Open jaw using source contract (17deg * jaw, quarter-strength expression).
# Restore body/hand poses separately; do not animate narrator lip sync.
jaw=.42
def open_mouth():
    P['jaw'].matrix_basis=base['jaw'].copy()
    hb=arm.matrix_world@P['head'].matrix
    side=(hb.to_3x3()@Vector((1,0,0))).normalized()
    D.rot_world(arm,P['jaw'],side,17*jaw)
    key=body.data.shape_keys.key_blocks.get('!ex-jawOpen')
    if key:key.value=jaw*.25
    upd()
def face_landmarks():
    # Eye midpoint to jaw position provides a rig-relative facial scale.
    # Sample the surface at several plausible vertical mouth positions.
    ey=H['eye_mid'](arm);fwd,left=H['body_frame'](arm)
    # Use actual eye-to-head front direction including pitch, from eye bones
    # and head joint. Project down along the head's evaluated up axis.
    hb=arm.matrix_world@P['head'].matrix
    up=(hb.to_3x3()@Vector((0,1,0))).normalized()
    if up.z<0:up=-up
    if up.z<.5:up=Vector((0,0,1))
    face=face_tree()
    rows=[]
    for drop in (.052,.062,.072,.082):
        at=ey-up*drop
        hit,n,_,_=face.ray_cast(at+fwd*.27,-fwd,.42)
        if hit is not None:rows.append((drop,hit))
    assert rows,'No facial surface samples'
    return ey,fwd,left,up,rows
restore();open_mouth()
eye,fw,left,up,landmarks=face_landmarks()
report['face_surface_candidates']=[{'eye_offset_m':d,'point':list(v)} for d,v in landmarks]
# Spoon bowl vs handle measured from original evaluated vertices. PCA:
# narrow end = handle; broad end = scoop. Use outer scoop tip at broad end.
v=np.asarray([tuple(x) for x in verts(spoon)])
mu=v.mean(axis=0);_,_,vh=np.linalg.svd(v-mu,full_matrices=False)
ax=vh[0];s=(v-mu)@ax
lo,hi=float(s.min()),float(s.max());span=hi-lo
trans=(v-mu)@vh[1]
if np.ptp(trans[s<lo+.22*span])>np.ptp(trans[s>hi-.22*span]):
    ax=-ax;s=-s;lo,hi=float(s.min()),float(s.max())
tip=Vector(v[s>hi-.055*span].mean(axis=0));scoop=Vector(v[s>hi-.30*span].mean(axis=0))
tip_local=w0.inverted()@tip;scoop_local=w0.inverted()@scoop
axis_local=(tip_local-scoop_local).normalized()
report['spoon_bowl_tip_in_wrist']=list(tip_local)
# Keep tip just outside surface; no penetration requirement. Search
# modest directions and head-relative target, with natural wrist penalty.
# Solve the arm BEFORE placing prop from unchanged wrist-local transform.
# C032 selected lip height .082 after visual inspection. Keep the actual
# surface sample and the spoon unchanged. Solve approach separately; do
# not translate the contact pose outward with identical orientation.
drop,lip=min(landmarks,key=lambda row:abs(row[0]-.082))
world_axis=(w0.to_3x3()@axis_local).normalized()
options=[]
# Keep the utensil on the front side of the lips, below the nose.
# Evaluate elbow pole choices, wrist rotation and a lower approach path.
for offset in (.065,.085):
    for lowering in (.015,.035):
        aimpoint=lip+fw*(.012+offset)-up*lowering
        for lateral in (-.35,0,.35):
            for slope in (-.24,0,.24):
                desired=(-fw+left*lateral+up*slope).normalized()
                align=world_axis.rotation_difference(desired)
                for twist in (-35,-15,5,25,45):
                    rot=Matrix.Rotation(math.radians(twist),4,desired)@align.to_matrix().to_4x4()@w0
                    goal=aimpoint-rot.to_3x3()@tip_local
                    for pole_side in (.45,1.0):
                        for pole_down in (-1.2,-.65,-.25):
                            pole=left*pole_side+Vector((0,0,pole_down))
                            restore();open_mouth();solve(goal,rot)
                            m=measure(goal);end=wrist()@tip_local
                            gap=(end-aimpoint).length
                            # Avoid high elbow and sharp wrist while keeping
                            # tip in front and the same owned utensil.
                            elbow=wp('lowerarm01.L')
                            bend=m['wrist_bend_deg']
                            score=gap+2*m['wrist_error_m']+.0035*max(0,bend-28)+.20*(bend>50)+.7*max(0,elbow.z-(lip.z-.065))
                            options.append((score,rot.copy(),tuple(goal),tuple(pole),offset,lowering,twist,m))
assert options
_,rot,g,pole_vec,offset,lowering,twist,_=min(options,key=lambda r:r[0])
pole=Vector(pole_vec)
report['approach_candidates']=len(options)
report['selected_approach']={'offset_m':offset,'lowering_m':lowering,'elbow_pole':list(pole),'twist_deg':twist}
report['status']='G5_C033_APPROACH_UNREVIEWED'
report['limits']=['One corrected approach pose, two views. C032 mouth-contact pose retained separately, not rerendered. Candidate facial surface is not a semantic lip landmark.','No scoop/food, release, continuous motion or GATE5 approval. C029 grip and C031 high lift preserved; spoon size unchanged pending actual eating QA.']
report['poses']=[]
def pose_at(name,offset):
    goal=Vector(g)
    restore();open_mouth();solve(goal,rot)
    m=measure(goal);end=wrist()@tip_local
    m.update({'spoon_tip':list(end),'candidate_lip_surface':list(lip),'lip_tip_gap_m':(end-lip).length,'selected_eye_offset_m':drop,'approach_offset_m':offset,'twist_deg':twist})
    assert m['owner_matrix_max_delta']<1e-4
    H['key_pose'](arm,1);P['jaw'].keyframe_insert('rotation_quaternion' if P['jaw'].rotation_mode=='QUATERNION' else 'rotation_euler',frame=1)
    key=body.data.shape_keys.key_blocks.get('!ex-jawOpen')
    if key:key.keyframe_insert('value',frame=1)
    spoon.keyframe_insert('location',frame=1)
    spoon.keyframe_insert('rotation_quaternion' if spoon.rotation_mode=='QUATERNION' else 'rotation_euler',frame=1)
    tgt=(eye+center(spoon))/2
    report['poses'].append({'name':name,'measurements':m})
    (out/'mouth.json').write_text(json.dumps(report,indent=2))
    # Proven audience side; close detail on face/hand/spoon separately.
    render(name,(.65,.99,1.65),tgt,lip,45,4.5)
    if name=='mouth-approach':
        render('approach-detail',lip+fw*.48-left*.31+Vector((0,0,.08)),(lip+center(spoon))/2,lip,55,4.5)
    print(name,json.dumps(m),flush=True)
pose_at('mouth-approach',offset)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'lift.blend'))
print('MOUTH POSES RENDERED; VISUAL REVIEW REQUIRED')
