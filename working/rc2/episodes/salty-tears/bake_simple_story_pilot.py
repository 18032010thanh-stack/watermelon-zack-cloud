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
prefix=prefix.replace('DUR = 31.5','DUR = 8.0',1)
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

# New acting, two independent four-second visual diagnostics.
# A: innocent question -> guilty confession -> mother's surprise.
# B: mother's stern look -> nervous smile -> remorse -> mother's relief.
# Neither depends on a new prop, walk cycle, contact or physics.
def visible(loc,target,arm):
    v=target-loc
    hit,point,normal,index,obj,matrix=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),loc,v.normalized(),distance=max(0,v.length-.06))
    return not hit or (obj.original.name.startswith('Mom' if arm==MOM else 'Kid') and (point-target).length<.22)
def choose_cam(arm,h,fwd,left,focus,medium):
    ds=(1.25,1.45,1.65) if medium else (.65,.80,.95)
    ss=(-.40,-.25,.25,.40) if medium else (-.18,-.10,.10,.18)
    candidates=[]
    for side in ss:
        for d in ds:
            loc=h+fwd*d+left*side+Vector((0,0,-.10 if medium else -.03))
            if visible(loc,h,arm) and visible(loc,focus,arm):
                candidates.append((abs(d-ds[1])+abs(abs(side)-abs(ss[1])),side,d))
    assert candidates, 'No clear actor camera'
    return min(candidates)[1:]
rows=[]; choices={}
for f in range(1,241):
    episode=(f-1)//120
    t=((f-1)%120)/30
    sc.frame_set(f)
    for arm in (MOM,KID):
        for name in ns['POSE']:
            pb=arm.pose.bones.get(name)
            if pb:pb.matrix_basis.identity()
    for arm,pos,yaw in ((KID,kp,ky),(MOM,mp,my)):
        stand(arm,pos,yaw,f);place(arm,pos,yaw,-.012,f)
    bpy.context.view_layer.update()
    for arm,yaw in ((KID,ky),(MOM,my)):
        D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw,elbow=12+2*math.sin(t*2))
    breath=math.sin(math.tau*t/3.4)
    if episode==0:
        worry=smooth((t-.35)/.65)
        confession=smooth((t-1.2)/.5)*(1-smooth((t-2.55)/.5))
        surprise=smooth((t-2.55)/.55)
        lean(KID,1.5*breath+5*worry);turn(KID,0,-8*worry+6*confession)
        if confession>.001:
            kf,kl=body(KID);c=ns['chest'](KID)
            for sd,sx in (('L',1),('R',-1)):
                rest=ns['wp'](KID,KID.pose.bones['lowerarm02.'+sd].tail)
                goal=c+kf*.22+kl*(sx*.07)+Vector((0,0,-.08))
                reach(KID,sd,rest.lerp(goal,confession),-kf*.2+kl*sx+Vector((0,0,-.7)))
        lean(MOM,1.5*breath-3*surprise);turn(MOM,0,5*surprise)
        face(KIDB,t,'neutral','guilty',worry,0,f)
        face(MOMB,t,'neutral','shock',surprise,0,f)
        active=MOM if t<.9 or t>=2.65 else KID
        medium=1.2<=t<2.65
        shot='A_question' if t<.9 else 'A_confess' if t<2.65 else 'A_surprise'
    else:
        nervous=smooth((t-.45)/.45)
        remorse=smooth((t-1.65)/.55)
        relief=smooth((t-2.7)/.6)
        lean(KID,1.5*breath+3*remorse-2*nervous*(1-remorse));turn(KID,0,-5*remorse)
        lean(MOM,1.5*breath-3*(1-relief));turn(MOM,0,-4*(1-relief))
        stern=(1-relief)*.8
        mf,ml=body(MOM);c=ns['chest'](MOM)
        if stern>.001:
            for sd,sx in (('L',1),('R',-1)):
                rest=ns['wp'](MOM,MOM.pose.bones['lowerarm02.'+sd].tail)
                goal=c+ml*(sx*.20)-mf*.02+Vector((0,0,-.33))
                reach(MOM,sd,rest.lerp(goal,stern),-mf*.6+ml*sx*.8)
        if t<1.65:face(KIDB,t,'guilty','laugh',nervous*.65,0,f)
        else:face(KIDB,t,'laugh','guilty',remorse,0,f)
        face(MOMB,t,'angry','relieved',relief,0,f)
        active=MOM if t<.9 or t>=2.75 else KID
        medium=t<.9
        shot='B_stern' if t<.9 else 'B_nervous' if t<1.75 else 'B_remorse' if t<2.75 else 'B_relief'
    pose(KID,f);pose(MOM,f)
    tears('mom',0,f);tears('kid',0,f)
    bpy.context.view_layer.update()
    h=eye(active);fwd,left=body(active)
    focus=h+Vector((0,0,-.23 if medium else -.045))
    key=(episode,shot,medium)
    if key not in choices:choices[key]=choose_cam(active,h,fwd,left,focus,medium)
    side,d=choices[key]
    set_cam(h+fwd*(d-.035*smooth(t/4))+left*side+Vector((0,0,-.10 if medium else -.03)),focus,40 if medium else 55,h,f,4 if medium else 2.8)
    if (f-1)%15==0 or f==240:
        rows.append(dict(frame=f,episode=episode,shot=shot,camera=list(cam.location),lens=cam.data.lens))
    if f%30==0:print('SIMPLE_STORY_BAKE',f,shot,flush=True)
sc.frame_start=1;sc.frame_end=240;sc.render.fps=30
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'fresh_hook.blend'))
(out/'hook_manifest.json').write_text(json.dumps({'status':'TWO_ACTING_DIAGNOSTICS_NOT_APPROVED','frames':240,'fps':30,'episodes':{'A':[1,120],'B':[121,240]},'original_helper_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'samples':rows,'note':'Silent visual screen only; two separate previews, no reused footage; no completed voice or final story.'},indent=2))
