"""Fresh 6-second Salty Tears hook using the author's rig/face/camera functions.
No previous rendered frames, no local render, no changes to frozen runtime.
"""
import ast, bpy, math, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:]
author=Path(args[0]).resolve()
out=Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True)
text=author.read_text(encoding='utf-8')
assert '# ---------------------------------------------------------------- props' in text
assert '# ---------------------------------------------------------------- per-frame bake' in text
# Baked input is an immutable author scene. Clear only old episode animation in the working copy.
sc=bpy.context.scene
for name in ('Mom_rig','Kid_rig','Cam'):
    bpy.data.objects[name].animation_data_clear()
bpy.data.objects['Cam'].data.animation_data_clear()
for name in ('Mom_body','Kid_body'):
    sk=bpy.data.objects[name].data.shape_keys
    assert sk is not None
    sk.animation_data_clear()
for ob in list(sc.objects):
    if ob.name.startswith(('Mom_Tear','Mom_Lid','Kid_Tear','Kid_Lid','GasPuff')):
        ob.animation_data_clear()
        if ob.data and hasattr(ob.data,'animation_data_clear'):ob.data.animation_data_clear()
        ob.hide_render=True
# Remove the old generated IK targets before the original IK initialization.
for ob in list(sc.objects):
    if any(ob.name.startswith(rig+'_'+kind+'_') for rig in ('Mom_rig','Kid_rig') for kind in ('IK','FR','POLE')):
        bpy.data.objects.remove(ob,do_unlink=True)
for name in ('OnionSpare','OnionWhole','Knife','BagTest','Remote'):
    ob=bpy.data.objects.get(name)
    if ob:ob.animation_data_clear();ob.hide_render=True
# Load original helper definitions AND author initialization (expression map,
# eye blinks, calibrated leg IK and relaxed hands), but not original shot bake.
prefix=text.split('# ---------------------------------------------------------------- props',1)[0]
assert 'DUR = 31.5' in prefix
prefix=prefix.replace('DUR = 31.5','DUR = 3.0',1)
ns={'__file__':str(author),'__name__':'author_helpers'}
saved=sys.argv[:]
try:
    sys.argv=['blender','--',str(out),'8','360','none']
    exec(compile(prefix,str(author),'exec'),ns)
finally:sys.argv=saved
tree=ast.parse(text)
for name in ('set_cam','place_char','yaw_to'):
    fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(author),'exec'),ns)
D=ns['D'];MOM=ns['MOM'];KID=ns['KID'];MOMB=ns['MOMB'];KIDB=ns['KIDB'];cam=ns['cam']
smooth=ns['smooth'];place=ns['place_char'];stand=ns['feet_standing'];lean=ns['lean'];turn=ns['head_turn'];face=ns['set_face'];tears=ns['set_tears'];pose=ns['key_pose'];eye=ns['eye_mid'];body=ns['body_frame'];reach=ns['reach'];set_cam=ns['set_cam'];yaw_to=ns['yaw_to']
# Use the source's verified standing kitchen marks, not its opening sofa footage.
board=bpy.data.objects['Board'].location.copy()
mp=Vector((board.x+.07,1.8-.62-.42,0))
kp=Vector((.95,-.35,0))
my=yaw_to(mp,kp);ky=yaw_to(kp,mp)
# Keep original tear curves; reduce the oversized double ribbons on the child.
for ob in ns['TEARS']['kid']:
    if 'Tear' in ob.name and hasattr(ob.data,'bevel_depth'):
        ob.data.bevel_depth *= .65

# Three independently staged one-second contact studies, no prior footage.
# Shape-key region is calibrated against evaluated geometry with subdivision
# temporarily disabled, then attached to the evaluated head transform.
from mathutils.bvhtree import BVHTree
P=KID.pose.bones
finger=P['finger2-3.R']
wrist=P['wrist.R']
wp=ns['wp']
lip_local=None
def calibrate_lip():
    keys=KIDB.data.shape_keys.key_blocks
    base=keys[0]
    key=next((k for k in keys if k.name.endswith('mouthFunnel')),None)
    if key is None:
        raise RuntimeError('No source mouthFunnel key')
    delta=[(key.data[i].co-base.data[i].co).length for i in range(len(base.data))]
    ids=sorted(range(len(delta)),key=lambda i:delta[i],reverse=True)[:32]
    assert max(delta)>0
    mods=[m for m in KIDB.modifiers if m.type=='SUBSURF' and m.show_viewport]
    try:
        for m in mods:m.show_viewport=False
        bpy.context.view_layer.update()
        ev=KIDB.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ev.to_mesh()
        try:
            assert len(mesh.vertices)==len(base.data),'Mouth topology mismatch'
            points=[ev.matrix_world @ mesh.vertices[i].co for i in ids]
            center=sum(points,Vector((0,0,0)))/len(points)
            # Use the frontal lip surface, not the middle of the mouth volume.
            fwd,_=body(KID)
            front=sorted(points,key=lambda p:p.dot(fwd),reverse=True)[:8]
            world=sum(front,Vector((0,0,0)))/len(front)
            return (KID.matrix_world @ P['head'].matrix).inverted() @ world
        finally:ev.to_mesh_clear()
    finally:
        for m in mods:m.show_viewport=True
        bpy.context.view_layer.update()
def tip_mesh_gap(target):
    ev=KIDB.evaluated_get(bpy.context.evaluated_depsgraph_get())
    vg=KIDB.vertex_groups.get('finger2-3.R')
    if vg is None:return None
    mesh=ev.to_mesh()
    try:
        pts=[ev.matrix_world@v.co for v in mesh.vertices if any(g.group==vg.index and g.weight>.45 for g in v.groups)]
        return min(((p-target).length for p in pts),default=None)
    finally:ev.to_mesh_clear()
def aim_tip(target,pole):
    # Correct the wrist target using measured fingertip displacement, rather
    # than using eye position as a wrist target as V3 did.
    goal=wp(KID,wrist.head)+(target-wp(KID,finger.tail))
    for _ in range(4):
        reach(KID,'R',goal,pole)
        D.aim(KID,wrist,target-wp(KID,wrist.head))
        bpy.context.view_layer.update()
        err=target-wp(KID,finger.tail)
        if err.length<.003:break
        goal+=err
rows=[]
for f in range(1,91):
    variant=(f-1)//30
    u=((f-1)%30)/29
    t=(f-1)/30
    sc.frame_set(f)
    for arm in (MOM,KID):
        for name in ns['POSE']:
            pb=arm.pose.bones.get(name)
            if pb:pb.matrix_basis.identity()
    for arm,pos,yaw in ((KID,kp,ky),(MOM,mp,my)):
        stand(arm,pos,yaw,f);place(arm,pos,yaw,-.012,f)
    bpy.context.view_layer.update()
    for arm,yaw in ((KID,ky),(MOM,my)):
        D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw,elbow=12)
    turn(KID,0,-4+5*smooth(u/.5))
    lean(KID,2*math.sin(t*2))
    face(KIDB,t,'crying','shock',smooth((u-.62)/.28),0,f)
    face(MOMB,t,'neutral',None,0,0,f)
    tears('kid',1,f);tears('mom',0,f)
    bpy.context.view_layer.update()
    if lip_local is None:lip_local=calibrate_lip()
    lip=(KID.matrix_world @ P['head'].matrix) @ lip_local
    kf,kl=body(KID)
    # Compare nominal contact, 10 mm and 20 mm clearance; same camera.
    gap=(0,.01,.02)[variant]
    rest=wp(KID,finger.tail)
    cheek=lip-kf*.012-kl*.045+Vector((0,0,.065))
    desired=cheek.lerp(lip+kf*gap,smooth((u-.25)/.33))
    engage=smooth(u/.23)*(1-smooth((u-.8)/.2))
    if engage>.001:
        for j in (1,2,3):P[f'finger2-{j}.R'].matrix_basis.identity()
        aim_tip(rest.lerp(desired,engage),-kf*.2-kl+Vector((0,0,-.65)))
    pose(KID,f);pose(MOM,f)
    bpy.context.view_layer.update()
    focus=lip+Vector((0,0,.035))
    set_cam(focus+kf*.49-kl*.29+Vector((0,0,.035)),focus,48,lip,f,4.0)
    if (f-1)%30 in (0,8,17,21,29):
        rows.append({'frame':f,'variant':variant,'clearance_m':gap,'lip_proxy_world':list(lip),'tip_bone_world':list(wp(KID,finger.tail)),'bone_gap_m':(wp(KID,finger.tail)-lip).length,'evaluated_finger_mesh_gap_m':tip_mesh_gap(lip)})
    if f%30==0:print('CONTACT_BATCH',variant,rows[-3:],flush=True)
sc.frame_start=1;sc.frame_end=90;sc.render.fps=30
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'fresh_hook.blend'))
(out/'hook_manifest.json').write_text(json.dumps({'status':'CONTACT_STUDY_NOT_VISUALLY_APPROVED','frames':90,'fps':30,'variants':[0,.01,.02],'metric_note':'MouthFunnel region proxy and evaluated finger mesh vertex distance are screening only; inspect actual contact and continuity. Three separate trials, not a story edit.','original_helper_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'samples':rows},indent=2))
