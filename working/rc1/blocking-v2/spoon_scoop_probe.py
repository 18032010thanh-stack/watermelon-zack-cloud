"""C034: scoop/withdraw key poses with C029 grip and source bowl."""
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
report={'status':'G5_LIFT_POSES_UNREVIEWED','source':'C029 packed resting grip scene, artifact 15992128326','owner':'Mom_rig:wrist.L','spoon_rest_bottom_z':base_z,'relative_transform':[list(x) for x in local],'poses':[],'limits':['Only independent lift poses. No motion, scoop, mouth, return or GATE5 approval.','Relative transform invariance does not prove skin contact; inspect full frame and crop.']}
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


from mathutils.bvhtree import BVHTree
import numpy as np
def bvh(root):
    dep=bpy.context.evaluated_depsgraph_get();vs=[];fs=[]
    for o in [root,*root.children_recursive]:
        if o.type!='MESH':continue
        e=o.evaluated_get(dep);me=e.to_mesh()
        try:
            off=len(vs);vs.extend(e.matrix_world@v.co for v in me.vertices)
            fs.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
        finally:e.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs)
bb=bvh(bowl);bv=verts(bowl);bc=center(bowl)
def floor_at(x,y):
    h,n,_,_=bb.ray_cast(Vector((x,y,max(v.z for v in bv)+.2)),Vector((0,0,-1)),.5)
    return None if h is None or n.z<.35 else h
# Find the actual depression near center; measure clearance in a small
# neighborhood. Do not invent a bowl surface from the root origin.
rows=[]
for dx in (-.025,0,.025):
    for dy in (-.025,0,.025):
        h=floor_at(bc.x+dx,bc.y+dy)
        if h is None:continue
        ring=[floor_at(h.x+.032*math.cos(t),h.y+.032*math.sin(t)) for t in np.linspace(0,2*math.pi,12,endpoint=False)]
        if any(q is None for q in ring):continue
        rows.append((h.z+.4*max(q.z-h.z for q in ring),h))
assert rows,'No supported cavity in source bowl'
_,cavity=min(rows,key=lambda q:q[0])
# A simple soft breakfast portion is a working-scene content component,
# not a replacement scan/model for the utensil or dish. Keep scale modest.
def food(name,pos,scale,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=pos)
    o=bpy.context.object;o.name=name;o.scale=scale
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.append(material)
    return o
mat=bpy.data.materials.new('StoryBreakfast_Porridge');mat.diffuse_color=(.62,.43,.23,1);mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.55,.35,.18,1);bs.inputs['Roughness'].default_value=.82
portion=food('BreakfastInBowl',cavity+Vector((0,0,.014)),(.034,.028,.016),mat)
bite=food('BreakfastOnSpoon',Vector((0,0,-10)),(.016,.010,.007),mat)
bite.hide_render=True
# Distinguish scoop and handle from actual evaluated geometry; preserve
# same rigid wrist-local prop transform and finger matrices as C029.
v=np.asarray([tuple(q) for q in verts(spoon)]);mu=v.mean(axis=0)
_,_,vh=np.linalg.svd(v-mu,full_matrices=False);a=vh[0];s=(v-mu)@a
lo,hi=float(s.min()),float(s.max());span=hi-lo;cross=(v-mu)@vh[1]
if np.ptp(cross[s<lo+.22*span])>np.ptp(cross[s>hi-.22*span]):a=-a;s=-s;lo,hi=float(s.min()),float(s.max())
sv=v[s>hi-.30*(hi-lo)]
scoop=Vector(sv.mean(axis=0));local_scoop=w0.inverted()@scoop
axis=Vector(a).normalized();flat=Vector((axis.x,axis.y,0)).normalized()
local_verts=[w0.inverted()@Vector(q) for q in sv]
report['status']='G5_C034_SCOOP_UNREVIEWED';report['cavity']=list(cavity)
report['source_food']='Small procedural porridge portion on measured source bowl surface; no external asset/purchase.'
report['limits']=['Independent scoop and withdrawal poses only. Actual skin/food contact, bowl interior and motion must be visually checked.','Food transfer is staged in key poses, not yet continuous animation. Return/release and food consumption continuity pending.']
# Candidate pose with scoop center near porridge. Keep bowl fixed, no
# stretching or moving dish to compensate. Check evaluated spoon vertices
# against bowl mesh from above; gaps are diagnostic, not proof.
def candidate(target,rot,polevec):
    global pole
    pole=Vector(polevec)
    restore()
    goal=target-rot.to_3x3()@local_scoop
    solve(goal,rot);m=measure(goal)
    w=wrist();actual=w@local_scoop
    depths=[]
    for p in local_verts[::max(1,len(local_verts)//100)]:
        q=w@p;h=floor_at(q.x,q.y)
        if h is not None:depths.append(h.z-q.z)
    m['scoop_error_m']=(actual-target).length
    m['max_sampled_bowl_penetration_m']=max([0]+depths)
    m['scoop_center']=list(actual)
    return m
target=cavity+Vector((0,0,.024))
opts=[]
# Aim toward bowl center from actual hand side, horizontal spoon opening.
for yawdeg in (-75,-45,-20,0,20,45,75):
    yr=Matrix.Rotation(math.radians(yawdeg),4,'Z')
    d=yr.to_3x3()@flat
    transverse=Vector((-d.y,d.x,0))
    for pitch in (-12,0,12):
        rot=Matrix.Rotation(math.radians(pitch),4,transverse)@yr@w0
        for down in (-1.0,-.65,-.30):
            pv=left+Vector((0,0,down))
            m=candidate(target,rot,pv)
            score=4*m['scoop_error_m']+2*m['max_sampled_bowl_penetration_m']+.003*max(0,m['wrist_bend_deg']-32)+.2*(m['wrist_bend_deg']>60)
            opts.append((score,rot.copy(),tuple(pv),yawdeg,pitch,m))
_,rot,pv,yawdeg,pitch,_=min(opts,key=lambda q:q[0])
report['candidate_count']=len(opts)
report['selected']={'yaw_delta_deg':yawdeg,'pitch_delta_deg':pitch,'pole':list(pv)}
# Two independent poses; meal portion stays in bowl, a small visible bite
# sits on spoon only after withdrawal. No animation or final food transfer claim.
for name,zadd in [('scoop-contact',0),('scoop-withdraw',.10)]:
    m=candidate(target+Vector((0,0,zadd)),rot,pv)
    assert m['owner_matrix_max_delta']<1e-4
    if zadd:
        bite.location=(wrist()@local_scoop)+Vector((0,0,.008));bite.hide_render=False
        portion.scale.z=.013
    else:bite.hide_render=True
    upd()
    report['poses'].append({'name':name,'measurements':m})
    (out/'scoop.json').write_text(json.dumps(report,indent=2))
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    tc=(eye+center(spoon))/2
    render(name,(.65,.99,1.65),tc,center(spoon),40,5.6)
    if not zadd:
        q=Vector(m['scoop_center'])
        render('scoop-detail',q+Vector((.50,-.42,.38)),q,q,55,5.6)
    print(name,json.dumps(m),flush=True)
H['key_pose'](arm,1);spoon.keyframe_insert('location',frame=1)
spoon.keyframe_insert('rotation_quaternion' if spoon.rotation_mode=='QUATERNION' else 'rotation_euler',frame=1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scoop.blend'))
print('C034 SCOOP POSES RENDERED; VISUAL REVIEW REQUIRED')
