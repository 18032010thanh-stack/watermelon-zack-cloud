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
prefix=prefix.replace('DUR = 31.5','DUR = 21.0',1)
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


# Full native pose bake aligned to actual TTS sentence boundaries.
# Same source rigs, IK, face helpers and camera. New episode performance only.
ep=args[2]; assert ep in ('A','B')
bounds=([0,4.254,7.663,9.697,11.834,14.470,18.408] if ep=='A' else [0,2.709,6.231,9.163,12.197,14.618,16.618,20.184])
n=math.ceil(bounds[-1]*30)
sc.frame_end=n
def clear(loc,target,arm):
    v=target-loc
    if v.length<.01:return False
    hit,pt,normal,idx,obj,mat=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),loc,v.normalized(),distance=max(0,v.length-.06))
    return not hit or (obj.original.name.startswith('Mom' if arm==MOM else 'Kid') and (pt-target).length<.22)
choices={};rows=[]
for f in range(1,n+1):
    t=(f-1)/30
    k=max(i for i,b in enumerate(bounds[:-1]) if b<=t)
    u=(t-bounds[k])/(bounds[k+1]-bounds[k])
    a=smooth(min(1,u*3))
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
    breath=math.sin(t*math.tau/3.4)
    if ep=='A':
        # Ask -> shock -> confession -> surprise -> explanation -> callback.
        ke=[('neutral','guilty'),('guilty','shock'),('shock','guilty'),('guilty','guilty'),('guilty','shock'),('shock','guilty')][k]
        me=[('neutral','neutral'),('neutral','neutral'),('neutral','neutral'),('neutral','shock'),('shock','relieved'),('relieved','happy')][k]
        actor=[MOM,KID,KID,MOM,MOM,KID][k]
        medium=k in (0,2,4)
        worry=(0,.8,1,1,.7,.4)[k]
        lean(KID,1.5*breath+4*worry);turn(KID,0,-7*worry+2*math.sin(t*1.4))
        lean(MOM,1.5*breath-3*(k==3)*a);turn(MOM,0,3*math.sin(t*.9))
        # Free-space confession gesture; hands kept apart.
        if k==2:
            g=smooth(u*4)*(1-smooth((u-.7)/.3));kf,kl=body(KID);c=ns['chest'](KID)
            for sd,sx in (('L',1),('R',-1)):
                rest=ns['wp'](KID,KID.pose.bones['lowerarm02.'+sd].tail)
                goal=c+kf*.19+kl*(sx*.13)+Vector((0,0,-.15))
                reach(KID,sd,rest.lerp(goal,g),-kf*.2+kl*sx+Vector((0,0,-.7)))
    else:
        # Stern instruction -> memory -> suppression -> pressure -> laugh -> question -> shared relief.
        ke=[('neutral','guilty'),('guilty','happy'),('happy','guilty'),('guilty','happy'),('happy','laugh'),('laugh','guilty'),('guilty','happy')][k]
        me=[('neutral','angry'),('angry','angry'),('angry','angry'),('angry','angry'),('angry','shock'),('shock','neutral'),('neutral','happy')][k]
        actor=[MOM,KID,KID,MOM,KID,MOM,KID][k]
        medium=k in (0,3,6)
        nervous=(0,.3,.8,.65,.8,.5,.2)[k]
        lean(KID,1.5*breath+2*nervous+((2*math.sin(t*9))*a if k==4 else 0))
        turn(KID,0,-5*nervous+2*math.sin(t))
        lean(MOM,1.5*breath-3*(k<4));turn(MOM,0,-3*(k<4))
    # Continue the previous expression across cut boundaries using the source blend.
    face(KIDB,t,ke[0],ke[1],a,0,f);face(MOMB,t,me[0],me[1],a,0,f)
    pose(KID,f);pose(MOM,f);tears('mom',0,f);tears('kid',0,f)
    bpy.context.view_layer.update()
    # Alternate reaction in the final beat while retaining screen direction.
    if k==len(bounds)-2 and u>.62: actor=MOM if actor==KID else KID
    h=eye(actor);fw,lt=body(actor)
    focus=h+Vector((0,0,-.20 if medium else -.06))
    key=(k,actor.name)
    if key not in choices:
        candidates=[]
        # Prioritize 3/4 framing; ray-tested fallback, no new staging.
        for side in (.52,-.52,.36,-.36,.22,-.22):
            for d in ((1.35,1.55,1.75) if medium else (.75,.90,1.05)):
                loc=h+fw*d+lt*side+Vector((0,0,-.07 if medium else .01))
                if clear(loc,h,actor) and clear(loc,focus,actor):candidates.append((abs(abs(side)-.52)+abs(d-(1.55 if medium else .90)),side,d))
        assert candidates,'No unobstructed actor camera'
        choices[key]=min(candidates)[1:]
    side,d=choices[key]
    loc=h+fw*(d-.045*smooth(u))+lt*side+Vector((0,0,-.07 if medium else .01))
    set_cam(loc,focus,40 if medium else 55,h,f,4.0)
    if f==1 or f%30==0 or f==n:rows.append(dict(frame=f,shot=k,actor=actor.name,camera=list(cam.location)))
sc.frame_start=1;sc.frame_end=n;sc.render.fps=30
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'episode.blend'))
samples=sorted(set(max(1,min(n,round((bounds[i]+q*(bounds[i+1]-bounds[i]))*30)+1)) for i in range(len(bounds)-1) for q in (.25,.75)))
(out/'manifest.json').write_text(json.dumps({'episode':ep,'status':'BAKED_NOT_VISUALLY_APPROVED','frames':n,'fps':30,'voice_seconds':bounds[-1],'sample_frames':samples,'source_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'shots':rows},indent=2))
