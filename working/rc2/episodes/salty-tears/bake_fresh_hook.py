"""Fresh 6-second Salty Tears hook using the author's rig/face/camera functions.
No previous rendered frames, no local render, no changes to frozen runtime.
"""
import ast, bpy, math, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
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
prefix=prefix.replace('DUR = 31.5','DUR = 6.0',1)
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
rows=[]
for f in range(1,181):
    t=(f-1)/30;sc.frame_set(f)
    for arm in (MOM,KID):
        for name in ns['POSE']:
            pb=arm.pose.bones.get(name)
            if pb:pb.matrix_basis.identity()
    for arm,pos,yaw in ((KID,kp,ky),(MOM,mp,my)):
        stand(arm,pos,yaw,f);place(arm,pos,yaw,-.012,f)
    bpy.context.view_layer.update()
    for arm,yaw in ((KID,ky),(MOM,my)):
        D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw,elbow=12+2*math.sin(t*2))
    breath=math.sin(t*math.tau/3.4)
    # New causal acting: cry -> notice taste -> question -> mother reacts -> curious.
    # No hand-to-object contact. A pointing-like near-chin gesture stays in free space.
    notice=smooth((t-.8)/.7);ask=smooth((t-1.25)/.7);lower=smooth((t-4.3)/.8)
    lean(KID,2*breath+3*(1-notice));turn(KID,9*notice,-6+12*notice)
    kf,kl=body(KID);kh=eye(KID)
    if ask>0:
        wrist=ns['chest'](KID)+kf*.14-kl*.12+Vector((0,0,-.18))
        target=kh+kf*.16-kl*.13+Vector((0,0,-.18))
        reach(KID,'R',wrist.lerp(target,ask*(1-lower)),-kf*.2-kl+Vector((0,0,-.65)))
    concern=smooth((t-2)/.8)
    lean(MOM,1.2*breath+3*concern);turn(MOM,0,6*concern)
    pose(KID,f);pose(MOM,f)
    if t<2.0:face(KIDB,t,'crying','shock',notice,0,f)
    else:face(KIDB,t,'shock','relieved',smooth((t-4.0)/1.1),0,f)
    face(MOMB,t,'neutral','happy',concern*.65,0,f)
    tears('kid',.60+.4*smooth(t/.8),f);tears('mom',0,f)
    bpy.context.view_layer.update()
    kh=eye(KID);mh=eye(MOM);kf,kl=body(KID);mf,ml=body(MOM)
    if t<2:
        u=t/2
        # Asymmetric close-up, eye focus, gentle push instead of the sofa/laugh shot.
        set_cam(kh+kf*(.76-.12*u)+kl*.13+Vector((0,0,-.04)),kh+Vector((0,0,-.08)),55,kh,f,2.8)
        shot='kid_notice'
    elif t<4:
        u=(t-2)/2
        mid=(kh+mh)/2;side=Vector((-(mh-kh).y,(mh-kh).x,0)).normalized()
        if side.dot(Vector((1.2,-2,0))-Vector((mid.x,mid.y,0)))<0:side=-side
        set_cam(mid+side*(2.8-.1*u)+Vector((0,0,-.08)),mid+Vector((0,0,-.18)),27,mid,f,5.6)
        shot='mother_reaction'
    else:
        u=(t-4)/2
        set_cam(kh+kf*(.78-.11*u)-kl*.13+Vector((0,0,-.025)),kh+Vector((0,0,-.04)),60,kh,f,2.4)
        shot='kid_curiosity'
    if f in (1,30,60,61,90,120,121,150,180):
        rows.append(dict(frame=f,shot=shot,kid_eye=list(kh),mom_eye=list(mh),camera=list(cam.location),lens=cam.data.lens,focus=cam.data.dof.focus_distance))
    if f%30==0:print('BAKED_NEW_HOOK',f,shot,flush=True)
sc.frame_start=1;sc.frame_end=180;sc.render.fps=30
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'fresh_hook.blend'))
(out/'hook_manifest.json').write_text(json.dumps({'status':'FRESH_BAKE_NOT_VISUALLY_APPROVED','frames':180,'fps':30,'original_helper_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'method':'Original initialized IK, facial expressions, tears, relaxed arms, camera DOF; new per-frame story acting; zero reused footage','samples':rows},indent=2))
