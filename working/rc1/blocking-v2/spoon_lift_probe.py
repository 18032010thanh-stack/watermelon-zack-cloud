"""G5 C031: correct high lift only; preserve reviewed C029 grip and C030 low pose evidence."""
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
report={'status':'G5_LIFT_POSES_UNREVIEWED','source':'C029 packed grip scene, artifact 15992128326','owner':'Mom_rig:wrist.L','spoon_rest_bottom_z':base_z,'relative_transform':[list(x) for x in local],'poses':[],'limits':['Only independent lift poses. No motion, scoop, mouth, return or GATE5 approval.','Relative transform invariance does not prove skin contact; inspect full frame and crop.']}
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
# C030 high lift has ~60 degrees of wrist flexion because it preserves
# almost the same WORLD hand orientation while the forearm rises.
# Retain the local grip, but rotate the whole hand/utensil together.
restore()
hand0=(wp('wrist.L',True)-wp('wrist.L')).normalized()
opts=[]
for rise in (.16,.18):
    for back in (.025,.045,.065):
        goal=w0.translation+Vector((0,0,rise))-fw*back
        restore()
        H['reach'](arm,'L',goal,pole);upd()
        fore=(wp('wrist.L')-wp('lowerarm01.L')).normalized()
        align=hand0.rotation_difference(fore)
        for weight in (.60,.80,1.0):
            from mathutils import Quaternion
            blend=Quaternion().slerp(align,weight)
            for twist in (-20,0,20):
                restore()
                delta=Matrix.Rotation(math.radians(twist),4,fore)@blend.to_matrix().to_4x4()
                rot=delta@w0
                solve(goal,rot)
                m=measure(goal)
                # Preserve a usable spoon orientation; approximation assumes
                # the reviewed resting spoon bowl opens toward world +Z.
                # The actual spoon bowl must still be inspected in the image.
                up=(delta.to_3x3()@Vector((0,0,1))).normalized()
                m['spoon_up_dot']=up.z
                score=m['wrist_error_m']+2*max(0,.10-m['minimum_spoon_rise_m'])+.004*max(0,m['wrist_bend_deg']-30)+.20*(m['wrist_bend_deg']>45)+.06*max(0,.65-up.z)
                opts.append((score,tuple(goal),rot.copy(),m,weight,twist))
assert opts
score,g,rot,_,weight,twist=min(opts,key=lambda v:v[0])
goal=Vector(g);restore();solve(goal,rot)
m=measure(goal)
delta=rot.to_3x3()@w0.to_3x3().inverted()
m['spoon_up_dot']=(delta@Vector((0,0,1))).normalized().z
assert m['owner_matrix_max_delta']<1e-4,'Spoon owner transform drift'
assert m['minimum_spoon_rise_m']>.10,'High lift insufficient'
H['key_pose'](arm,1)
spoon.keyframe_insert('location',frame=1)
spoon.keyframe_insert('rotation_quaternion' if spoon.rotation_mode=='QUATERNION' else 'rotation_euler',frame=1)
oc=center(spoon);tgt=(eye+oc)/2
report['status']='G5_HIGH_LIFT_DELTA_UNREVIEWED'
report['limits']=['High lift pose only, C030 low lift retained. Not motion, scoop, mouth, release, or GATE5 approval.','Bend and spoon orientation metrics are diagnostics, not visual certification.']
report['poses']=[{'name':'high-lift','goal':list(goal),'alignment_weight':weight,'forearm_twist_deg':twist,'candidate_count':len(opts),'measurements':m}]
(out/'lift.json').write_text(json.dumps(report,indent=2))
print('HIGH LIFT CANDIDATE',json.dumps(report),flush=True)
render('high-lift',(.65,.99,1.65),tgt,oc,40,5.6)
render('high-lift-detail',oc+Vector((.49,-.43,.27)),oc,oc,55,5.6)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'lift.blend'))
print('G5 HIGH LIFT DELTA RENDERED; VISUAL REVIEW REQUIRED')
