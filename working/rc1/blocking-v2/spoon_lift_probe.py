"""G5 C030: verify first owner-driven lift from reviewed C029 grip.
Only two held poses, not animation or mouth-contact certification."""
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
for i,(rise,back) in enumerate(((.075,.025),(.18,.065)),1):
    goal=w0.translation+Vector((0,0,rise))-fw*back
    opts=[]
    # Gentle wrist rotation only; preserve the spoon's established grip.
    # Candidate search is unrendered, one image for each selected phase.
    for tilt in (-18,-9,0,9,18):
        restore()
        r=Matrix.Rotation(math.radians(tilt),4,left)@w0
        solve(goal,r)
        m=measure(goal)
        score=m['wrist_error_m']+max(0,rise*.6-m['minimum_spoon_rise_m'])*2+.002*max(0,m['wrist_bend_deg']-35)
        opts.append((score,tilt,m))
    _,tilt,_=min(opts,key=lambda q:q[0]);restore()
    solve(goal,Matrix.Rotation(math.radians(tilt),4,left)@w0)
    m=measure(goal)
    assert m['owner_matrix_max_delta']<1e-4,'Spoon owner transform drift'
    assert m['minimum_spoon_rise_m']>.025,'Spoon failed to clear support'
    # Key the evaluated pose before saving; actual animation will be created
    # separately only after G5. Capture head/gaze inherited from grip, with
    # the raised utensil as focal target.
    H['key_pose'](arm,1)
    spoon.keyframe_insert('location',frame=1)
    spoon.keyframe_insert('rotation_quaternion' if spoon.rotation_mode=='QUATERNION' else 'rotation_euler',frame=1)
    oc=center(spoon);tgt=(eye+oc)/2
    name=f'lift-{i}'
    report['poses'].append({'name':name,'goal':list(goal),'tilt_deg':tilt,'measurements':m,'camera_target':list(tgt)})
    (out/'lift.json').write_text(json.dumps(report,indent=2))
    render(name,(.65,.99,1.65),tgt,oc,40,5.6)
    if i==2:
        # Extra close detail only at the more demanding lifted pose.
        render('lift-detail',oc+Vector((.49,-.43,.27)),oc,oc,55,5.6)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'lift.blend'))
print('G5 LIFT POSES COMPLETE; VISUAL REVIEW REQUIRED',json.dumps(report),flush=True)
