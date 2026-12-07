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
# Keep original tear curves; reduce the oversized double ribbons on the child.
for ob in ns['TEARS']['kid']:
    if 'Tear' in ob.name and hasattr(ob.data,'bevel_depth'):
        ob.data.bevel_depth *= .65
# Keep the camera on the characters' side of the table. Choose a clear medium
# angle of the mother using ray visibility, not an arbitrary wide shot.
def visible(loc,target,arm):
    v=target-loc
    if v.length<.01:return False
    hit,point,normal,index,obj,matrix=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),loc,v.normalized(),distance=max(0,v.length-.06))
    if not hit:return True
    return obj.original.name.startswith(('Mom','Kid')) and (point-target).length<.22 and obj.original.name.startswith('Mom' if arm==MOM else 'Kid')
rows=[];camera_choice=None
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
    notice=smooth((t-2.5)/.55);ask=smooth((t-1.35)/.75);lower=smooth((t-3.3)/.65)
    lean(KID,2*breath+3*(1-notice));turn(KID,5*notice,-10*ask*(1-lower)+4*notice)
    kf,kl=body(KID);kh=eye(KID)
    if ask>0:
        wrist=ns['chest'](KID)+kf*.14-kl*.12+Vector((0,0,-.18))
        target=kh+kf*.10-kl*.095+Vector((0,0,-.12))
        reach(KID,'R',wrist.lerp(target,ask*(1-lower)),-kf*.2-kl+Vector((0,0,-.65)))
    concern=smooth((t-3.65)/.55)
    lean(MOM,1.2*breath+7*concern);turn(MOM,-8*concern,6*concern)
    mf,ml=body(MOM);mc=ns['chest'](MOM)
    gesture=smooth((t-3.7)/.65)*(1-.4*smooth((t-5.35)/.6))
    if gesture>0:
        for sd,sx in (('L',1),('R',-1)):
            rest=mc+mf*.05+ml*(sx*.18)+Vector((0,0,-.40))
            open_hand=mc+mf*.24+ml*(sx*.25)+Vector((0,0,-.17))
            reach(MOM,sd,rest.lerp(open_hand,gesture),-mf*.35+ml*sx+Vector((0,0,-.65)))
    pose(KID,f);pose(MOM,f)
    if t<1.5:face(KIDB,t,'crying',None,0,0,f)
    elif t<3.5:face(KIDB,t,'guilty','shock',notice,0,f)
    else:face(KIDB,t,'shock','neutral',smooth((t-4.5)/1.1),0,f)
    face(MOMB,t,'neutral','happy',concern*.45,0,f)
    tears('kid',.95+.05*smooth(t/1.4),f);tears('mom',0,f)
    bpy.context.view_layer.update()
    kh=eye(KID);mh=eye(MOM);kf,kl=body(KID);mf,ml=body(MOM)
    if t<1.5:
        u=t/1.5
        # Same extreme-close technique as author's flood shot, but new child pose.
        e=ns['wp'](KID,KID.pose.bones['eye.R'].head)
        focus=e+kf*.025+Vector((0,0,-.025))
        set_cam(e+kf*(.34-.04*u)-kl*.095+Vector((0,0,-.025)),e+Vector((0,0,-.065)),75,focus,f,3.2)
        shot='tear_close'
    elif t<3.5:
        u=(t-1.5)/2
        # Near-profile shows the finger gesture and the mouth in one composition.
        loc=kh+kf*(.64-.06*u)+kl*.43+Vector((0,0,-.06))
        focus=kh+Vector((0,0,-.12))
        set_cam(loc,focus,45,focus,f,3.5)
        shot='taste_reaction'
    else:
        u=(t-3.5)/2.5
        focus=mh+Vector((0,0,-.25))
        if camera_choice is None:
            candidates=[]
            for side in (-.62,-.40,-.25,.25,.40,.62):
                for d in (1.25,1.45,1.65):
                    loc=mh+mf*d+ml*side+Vector((0,0,-.13))
                    if visible(loc,mh,MOM) and visible(loc,focus,MOM):
                        candidates.append((abs(abs(side)-.40)+abs(d-1.45),side,d))
            assert candidates,'No unobstructed mother reaction'
            _,side,d=min(candidates);camera_choice=(side,d)
        side,d=camera_choice
        set_cam(mh+mf*(d-.10*u)+ml*side+Vector((0,0,-.13)),focus,40,mh,f,4.0)
        shot='mother_explains'
    if f in (1,22,45,46,75,105,106,135,180):
        rows.append(dict(frame=f,shot=shot,kid_eye=list(kh),mom_eye=list(mh),camera=list(cam.location),lens=cam.data.lens,focus=cam.data.dof.focus_distance))
    if f%30==0:print('BAKED_NEW_HOOK',f,shot,flush=True)
sc.frame_start=1;sc.frame_end=180;sc.render.fps=30
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'fresh_hook.blend'))
(out/'hook_manifest.json').write_text(json.dumps({'status':'FRESH_HOOK_V3_NOT_VISUALLY_APPROVED','frames':180,'fps':30,'original_helper_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'method':'Original initialized IK, facial expressions, tears, relaxed arms, camera DOF; new per-frame story acting; zero reused footage','samples':rows,'mother_camera_choice':camera_choice},indent=2))
