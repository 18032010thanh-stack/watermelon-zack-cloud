"""Pair 02: source-only performance, measured phrase boundaries. GitHub Blender only."""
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
prefix=prefix.replace('DUR = 31.5','DUR = 45.0',1)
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
ep=args[2]; assert ep in ('C','D')
voice=json.loads(Path(args[3]).read_text())
assert voice['episode']==ep and len(voice['phrases'])==6
bounds=[0.0]+[float(p['end']) for p in voice['phrases']]
assert all(b>a for a,b in zip(bounds,bounds[1:]))
assert abs(bounds[-1]-voice['duration'])<.05
bounds[-1]=voice['duration']
n=math.ceil(bounds[-1]*30)
sc.frame_end=n
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100
sc.camera=cam
def clear(loc,target,arm):
    v=target-loc
    if v.length<.01:return False
    hit,pt,normal,idx,obj,mat=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),loc,v.normalized(),distance=max(0,v.length-.06))
    return not hit or (obj.original.name.startswith('Mom' if arm==MOM else 'Kid') and (pt-target).length<.22)
choices={};anchors={};two_shots={};rows=[]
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
    # Feet remain on author marks; small root weight transfer is solved by existing leg IK.
    for arm,pos,yaw in ((KID,kp,ky),(MOM,mp,my)):
        phase=t*math.tau/4.2+(0 if arm==KID else 1.7)
        lateral=Vector((math.cos(math.radians(yaw)),math.sin(math.radians(yaw)),0))
        shift=lateral*(.014*math.sin(phase))
        stand(arm,pos,yaw,f);place(arm,pos+shift,yaw,-.012-.008*(1+math.cos(phase)),f)
    bpy.context.view_layer.update()
    for arm,yaw in ((KID,ky),(MOM,my)):
        D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw,elbow=12+2*math.sin(t*2))
    breath=math.sin(t*math.tau/3.4)
    if ep=='C':
        ke=[('neutral','shock'),('shock','guilty'),('guilty','happy'),('happy','guilty'),('guilty','happy'),('happy','shock')][k]
        me=[('neutral','neutral'),('neutral','shock'),('shock','neutral'),('neutral','shock'),('shock','happy'),('happy','happy')][k]
        actor=[KID,MOM,KID,KID,MOM,KID][k]
        medium=k in (1,3,4)
        lean(KID,1.3*breath+(-6,2,3,5,-2,-5)[k]*a)
        turn(KID,0,(-3,-6,4,-8,2,-2)[k]*a)
        lean(MOM,1.2*breath+(-1,-4,1,2,4,1)[k]*a)
        turn(MOM,0,(-1,5,2,-3,1,0)[k]*a)
        if k in (3,5):
            g=smooth(u*4)*(1-smooth((u-.65)/.35))*(.55 if k==5 else 1)
            kf,kl=body(KID);c=ns['chest'](KID)
            for sd,sx in (('L',1),('R',-1)):
                rest=ns['wp'](KID,KID.pose.bones['lowerarm02.'+sd].tail)
                goal=c+kf*.19+kl*(sx*.13)+Vector((0,0,-.15))
                reach(KID,sd,rest.lerp(goal,g),-kf*.2+kl*sx+Vector((0,0,-.7)))
    else:
        # Six distinct physical beats from the actual D phrase timeline.
        ke=[('neutral','guilty'),('guilty','shock'),('shock','guilty'),('guilty','panic'),('panic','relieved'),('relieved','laugh')][k]
        me=[('neutral','angry'),('angry','neutral'),('neutral','neutral'),('neutral','neutral'),('neutral','laugh'),('laugh','happy')][k]
        actor=[MOM,KID,MOM,KID,MOM,KID][k]
        medium=k in (0,1,2,4,5)
        p=smooth(u/.24); release=smooth((u-.67)/.33)
        # Deliberate body shifts, source head-turn and arm IK; no props/contact.
        laugh_m=(abs(math.sin(t*8.5))*smooth((u-.22)*3)) if k==4 else 0
        laugh_k=(abs(math.sin(t*8.5))*smooth((u-.18)*3)) if k==5 else 0
        lean(KID,1.2*breath+(-3, -7*p, -2, 7*p, -4*p, -8+5*laugh_k)[k])
        turn(KID,(0,0,8*p,-5*p,0,0)[k],(-2,-9*p,-3,-10*p,3*p,-6*laugh_k)[k])
        lean(MOM,1.5*breath+(6*p,-2,-3,0,-10+5*laugh_m,-4)[k])
        turn(MOM,(0,0,32*smooth((u-.15)*2.8),18*(1-p),-5*p,0)[k],(-3,0,5*p,-2,-6*laugh_m,0)[k])
        if k in (0,1,3,4,5):
            who=MOM if k in (0,4) else KID
            fw0,lt0=body(who); c0=ns['chest'](who)
            for sd,sx in (('L',1),('R',-1)):
                if k==0 and sd=='L':continue
                rest=ns['wp'](who,who.pose.bones['lowerarm02.'+sd].tail)
                if k in (4,5):
                    goal=c0+fw0*.15+lt0*(sx*.08)+Vector((0,0,-.13))
                    g=.8*p
                elif k in (1,3):
                    goal=c0+fw0*.22+lt0*(sx*.055)+Vector((0,0,-.03))
                    g=(.65 if k==1 else .9)*p*(1-.35*release)
                else:
                    goal=c0+fw0*.19-lt0*.18+Vector((0,0,-.18))
                    g=.85*p*(1-release)
                reach(who,sd,rest.lerp(goal,g),-fw0*.2+lt0*sx+Vector((0,0,-.7)))
    # V3 targeted mid-story beats only: deliberate weight/torso response and one free-space gesture.
    if ep=='C' and k in (2,3):
        p=smooth(min(1,u/.24))*(1-smooth(max(0,(u-.65)/.35)))
        # Source lean/head helpers; enter and exit the beat without changing adjoining shots.
        lean(KID,1.3*breath+(3 if ep=='C' else -3)*p+2*math.sin(u*math.pi)*p)
        turn(KID,0,(-9 if ep=='D' else 8)*p)
        # Use only a free-space right-hand target, never prop contact.
        if ep=='D' or k==2:
            kf,kl=body(KID);c=ns['chest'](KID)
            rest=ns['wp'](KID,KID.pose.bones['lowerarm02.R'].tail)
            goal=c+kf*.16-kl*.20+Vector((0,0,-.21))
            reach(KID,'R',rest.lerp(goal,.65*p),-kf*.2-kl+Vector((0,0,-.7)))
    # V4: a listener has a distinct delayed physical response, not synchronized idle.
    listener=MOM if actor==KID else KID
    reaction=smooth(max(0,min(1,(u-.16)/.23)))*(1-smooth(max(0,(u-.78)/.22)))
    if ep=='C':lean(listener,1.1*math.sin(t*2.1+1.4)+(-3 if k in (0,1,3) else 4)*reaction)
    if ep=='C':turn(listener,0,(-5 if k in (0,2,4) else 6)*reaction)
    if ep=='C' and k in (1,4,5):
        fw0,lt0=body(listener);c0=ns['chest'](listener)
        rest=ns['wp'](listener,listener.pose.bones['lowerarm02.L'].tail)
        goal=c0+fw0*.12+lt0*.20+Vector((0,0,-.20))
        reach(listener,'L',rest.lerp(goal,.45*reaction),-fw0*.2+lt0+Vector((0,0,-.7)))
    # Continue the previous expression across cut boundaries using the source blend.
    ka=a
    if ep=='C' and k==5 and u>.45:
        ke=('shock','guilty');ka=smooth((u-.45)/.55)
    face(KIDB,t,ke[0],ke[1],ka,.5*laugh_k if ep=='D' else 0,f);face(MOMB,t,me[0],me[1],a,.5*laugh_m if ep=='D' else 0,f)
    pose(KID,f);pose(MOM,f);tears('mom',0,f);tears('kid',0,f)
    bpy.context.view_layer.update()
    # Alternate reaction in the final beat while retaining screen direction.
    if False: actor=MOM if actor==KID else KID  # preserve payoff reaction
    h=eye(actor);fw,lt=body(actor)
    focus=h+Vector((0,0,-.20 if medium else -.06))
    key=(k,actor.name)
    if key not in choices:
        candidates=[]
        # Prioritize 3/4 framing; ray-tested fallback, no new staging.
        for side in (.52,-.52,.36,-.36,.22,-.22):
            for d in ((1.35,1.55,1.75) if medium else (.62,.75,.90,1.05)):
                loc=h+fw*d+lt*side+Vector((0,0,-.07 if medium else .01))
                if clear(loc,h,actor) and clear(loc,focus,actor):candidates.append((abs(abs(side)-.52)+abs(d-(1.55 if medium else .90)),side,d))
        assert candidates,'No unobstructed actor camera'
        choices[key]=min(candidates)[1:]
    side,d=choices[key]
    # A camera follows the story rather than every small head motion.
    if key not in anchors: anchors[key]=(h.copy(),fw.copy(),lt.copy())
    h0,fw0,lt0=anchors[key]
    loc=h0+fw0*(d-(.23 if ep=='D' and k==3 else .17 if k in (0,5) else .08)*smooth(u))+lt0*(side+.09*smooth(u))+Vector((0,0,-.07 if medium else .01))
    if not (clear(loc,h,actor) and clear(loc,focus,actor)):
        loc=h+fw*d+lt*side+Vector((0,0,-.07 if medium else .01))
    lens=(30 if ep=='D' and k==0 else 40) if medium else 60 if ep=='D' else 55
    # Establish relationships in two selected beats; revert to tested single if obstructed.
    if k in ((1,4) if ep=='C' else (2,5)):
        other=MOM if actor==KID else KID;oh=eye(other);mid=(h+oh)*.5
        axis=h-oh;axis.z=0
        if axis.length>.05:
            perp=Vector((-axis.y,axis.x,0)).normalized()
            if key not in two_shots:
                two_shots[key]=None
                for sign in sorted((1,-1),key=lambda s:-s*perp.dot(Vector((1.2,-2,0))-Vector((mid.x,mid.y,0)))):
                    for dist in ((3.0,2.6,3.4,3.8) if ep=='D' else (2.6,3.1,3.6)):
                        trial=mid+perp*sign*dist+Vector((0,0,.08))
                        if clear(trial,h,actor) and clear(trial,oh,other):
                            two_shots[key]=(trial.copy(),mid.copy(),sign);break
                    if two_shots[key]:break
            if two_shots[key]:
                trial,mid0,sign=two_shots[key];trial=trial.lerp(mid0,.04*smooth(u))
                if clear(trial,h,actor) and clear(trial,oh,other):
                    loc=trial;focus=mid+Vector((0,0,-.25 if ep=='D' else -.16));lens=24 if ep=='D' else 35
    set_cam(loc,focus,lens,mid if lens in (24,35) else h,f,5.6 if lens==24 else 4.0)
    bpy.context.view_layer.update()
    # Verify both eyes lie in portrait safe area; otherwise return to single.
    if lens in (24,35):
        uv=[world_to_camera_view(sc,cam,x) for x in (h,oh)]
        if not all(.08<v.x<.92 and .22<v.y<.92 and v.z>0 for v in uv):
            loc=h+fw*d+lt*side+Vector((0,0,-.07 if medium else .01))
            set_cam(loc,h+Vector((0,0,-.20 if medium else -.06)),40 if medium else 60 if ep=='D' else 55,h,f,4.0)
    if f==1 or f%30==0 or f==n:rows.append(dict(frame=f,shot=k,actor=actor.name,camera=list(cam.location),lens=cam.data.lens))
sc.frame_start=1;sc.frame_end=n;sc.render.fps=30
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'episode.blend'))
samples=sorted(set(max(1,min(n,round((bounds[i]+q*(bounds[i+1]-bounds[i]))*30)+1)) for i in range(len(bounds)-1) for q in (.25,.75)))
(out/'manifest.json').write_text(json.dumps({'episode':ep,'status':'BAKED_NOT_VISUALLY_APPROVED','frames':n,'fps':30,'voice_seconds':bounds[-1],'sample_frames':samples,'source_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'shots':rows},indent=2))
