import bpy,sys,json,math,random
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from bpy_extras.object_utils import world_to_camera_view
src,voice,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src));import doc_pose as D
sc=bpy.context.scene;cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
tim=json.loads((voice/'shot_timing.json').read_text());assert tim['fps']==30 and tim['frame_count']>=600
sc.frame_start=1;sc.frame_end=tim['frame_count'];sc.render.fps=30;sc.frame_set(1)
for ob in (M,K,cam):ob.animation_data_clear();ob.rotation_mode='XYZ'
cam.data.animation_data_clear()
for body in (MB,KB):body.data.shape_keys.animation_data_clear()
for ob in sc.objects:
    if ob.name.startswith(('Mom_Tear','Mom_Lid','Kid_Tear','Kid_Lid')):ob.animation_data_clear();ob.hide_render=True
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=tim['duration'])
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    s=orig.index(a);e=orig.index(b,s);exec(compile(orig[s:e],str(src/'kitchen_shots.py'),'exec'),H)
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
def bounds(root):
    H['upd']();dep=bpy.context.evaluated_depsgraph_get();p=[]
    for ob in [root,*root.children_recursive]:
        if ob.type!='MESH':continue
        ev=ob.evaluated_get(dep);p.extend(ev.matrix_world@Vector(v) for v in ev.bound_box)
    if not p:raise ValueError(root.name)
    return Vector([min(v[i] for v in p) for i in range(3)]),Vector([max(v[i] for v in p) for i in range(3)])
def center(ob):
    a,b=bounds(ob);return (a+b)/2
def smooth(v):return H['smooth'](v)
def stand(arm,loc,yaw,f,lean=0,drop=0):
    for n in set(H['POSE'])|{'spine02'}:
        pb=arm.pose.bones.get(n)
        if pb:pb.matrix_basis.identity()
    H['place_char'](arm,loc,yaw,-.012-drop,f);H['feet_standing'](arm,loc,yaw,f);H['upd']()
    D.relaxed_hands(arm,twist=12);D.pose_arms(arm,yaw_deg=yaw);H['lean'](arm,lean);H['upd']()
def key_transform(ob,f):
    ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_quaternion' if ob.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
def current(f):
    return next(s for s in tim['shots'] if s['frame_start']<=f<=s['frame_end'])
def save(report):
    sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'story.blend'))
    (out/'story.json').write_text(json.dumps({'frame_count':600,'full_frame_count':tim['frame_count'],'fps':30,'status':'UNREVIEWED_FIRST20','report':report},indent=2))



def render_samples(frames):
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    if sc.render.engine=='CYCLES':sc.cycles.samples=12
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update()
        sc.render.filepath=str(out/f'k_{f:04d}.png');bpy.ops.render.render(write_still=True)
    print('V2 sample evidence complete; no approval implied',flush=True)
def remove_named_roots(prefixes):
    names=[o.name for o in bpy.data.objects if o.parent is None and o.name.startswith(prefixes)]
    for name in names:
        ob=bpy.data.objects.get(name)
        if ob:
            for ch in list(ob.children_recursive)[::-1]:bpy.data.objects.remove(ch,do_unlink=True)
            bpy.data.objects.remove(ob,do_unlink=True)

sample_frames=[1,15,24,45,90,107,180,222,270,300,328,360,440,480,540,580,600]
# Isolate the new horror story from all apple-specific props.
for name in ('StoryApple','StoryBowl','StoryBoard','StorySpoon','Table','Rug','Backpack'):
    ob=bpy.data.objects.get(name)
    if ob:
        names=[x.name for x in ob.children_recursive][::-1]+[name]
        for n in names:
            x=bpy.data.objects.get(n)
            if x:bpy.data.objects.remove(x,do_unlink=True)
# Remove known irrelevant table fruit (source kitchen has a lemon beside the original bowl).
remove_named_roots(('P_lemon',))
# The table was removed; remove only its original hanging fixture, not other room lights.
for name in ('LampCord','LampShade','Bulb'):
    ob=bpy.data.objects.get(name)
    if ob:bpy.data.objects.remove(ob,do_unlink=True)
# Remove the unrelated child from this recording; retain his source rig.
for ob in K.children_recursive:
    if ob.type=='MESH':ob.hide_render=True
for ob in sc.objects:
    if ob.type=='LIGHT':ob.data.energy=0
# Source BulbGlow was emissive even after disabling lights.
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED' and 'Emission Strength' in n.inputs:n.inputs['Emission Strength'].default_value=0
if sc.world and sc.world.node_tree:
    bg=sc.world.node_tree.nodes.get('Background')
    if bg:bg.inputs['Strength'].default_value=.018;bg.inputs['Color'].default_value=(.13,.13,.13,1)
# A fixed, plausible high-corner night camera and near-lens illumination.
pos=Vector((-1.88,-2.12,2.30));target=Vector((-.45,-.70,.93))
cam.location=pos;cam.rotation_euler=(target-pos).to_track_quat('-Z','Y').to_euler()
cam.data.lens=34;cam.data.dof.use_dof=False;cam.data.clip_start=.035
ir=bpy.data.lights.new('CCTV_near_lens_IR_approx','AREA');ir.energy=32;ir.shape='DISK';ir.size=.24;ir.color=(1,1,1)
lamp=bpy.data.objects.new('CCTV_near_lens_IR_approx',ir);sc.collection.objects.link(lamp)
lamp.location=pos+Vector((.055,.015,-.035));lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
sc.view_settings.exposure=-.55
# Side-facing body yields readable profile; turn eyes/head toward lens.
base=Vector((-.32,-.62,0));toward=Vector((pos.x-base.x,pos.y-base.y,0)).normalized()
camera_yaw=math.degrees(math.atan2(toward.x,-toward.y));yaw=camera_yaw+90
P=M.pose.bones
spines=[P[n] for n in ('spine05','spine04','spine03','spine02','spine01') if P.get(n)]
assert len(spines)>=4
def depth(pb):
    d=0
    while pb.parent:pb=pb.parent;d+=1
    return d
spines.sort(key=depth)
report=[]
for f in range(1,601):
    sc.frame_set(f);shot=current(f);j=int(shot['id'][1:]);a,b=shot['frame_start'],shot['frame_end'];u=(f-a)/max(1,b-a);t=(f-1)/30
    if j==1:amount=.32+.68*smooth(t/1.1)
    elif j==2:amount=.97+.025*math.sin(t*3)
    elif j==3:amount=1-smooth(u/.7)
    elif j==4:amount=.14+.86*smooth(u/.62)
    else:amount=.97+.025*math.sin(t*3)
    walk=smooth(u/.8) if j==6 else 0
    loc=base+toward*.22*walk
    stand(M,loc,yaw,f,drop=.035*amount)
    # Distributed backward curvature across actual spine chain. Keep hip
    # and lower limbs supported; never rotate the whole rig into a C.
    _,left=H['body_frame'](M)
    for pb,w in zip(spines,[1/len(spines)]*len(spines)):
        D.rot_world(M,pb,left,-128*amount*w)
    H['upd']()
    H['upd']()
    # Deliberate uncanny face orientation, blended with the deformation.
    turn=(.20 if j<=4 else smooth(u/.75) if j==5 else 1.0)
    D.rot_world(M,P['neck01'],left,15*amount)
    D.rot_world(M,P['head'],left,19*amount)
    D.rot_world(M,P['neck01'],Vector((0,0,1)),-25*turn)
    D.rot_world(M,P['head'],Vector((0,0,1)),-48*turn)
    H['upd']()
    # Arms hang with a slight eerie outward reach; do not twist wrists.
    # Reset shoulder bases before posing again; prevent double shoulder rotation.
    for sd in ('L','R'):
        P['shoulder01.'+sd].matrix_basis.identity()
    D.pose_arms(M,yaw_deg=yaw,swing_L=-6*amount,swing_R=7*amount,elbow=14,out=.20,fore_out=.14)
    D.relaxed_hands(M,twist=10)
    if j==6:
        R=H['RIG'][M]
        for sd,offset in [('L',0),('R',.5)]:
            step=smooth((u-offset)/.5)
            foot=R['tg'][sd];fx,fy,fz,_=R['feet'][sd];sgn=1 if sd=='L' else -1
            foot.location=base+H['Rz'](yaw)@Vector((sgn*fx,fy,0))+toward*(.22*step)
            foot.location.z=fz+.035*math.sin(math.pi*step);foot.keyframe_insert('location',frame=f)
    H['set_face'](MB,t,'neutral','happy',.12+.76*turn if j>=5 else .10,0,f)
    H['key_pose'](M,f)
    # Include spine02 (if present) not listed in original POSE helper.
    for pb in spines:
        pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
    if f==a or f in (1,24,45,90,180,300,450,600):
        H['upd']()
        points=[H['eye_mid'](M),H['chest'](M)]+[H['wp'](M,P['lowerleg02.'+s].tail) for s in ('L','R')]
        uv=[world_to_camera_view(sc,cam,x) for x in points]
        report.append({'frame':f,'shot':shot['id'],'bend_intent_degrees':128*amount,'camera':list(pos),'points_in_frame':all(v.z>0 and .05<v.x<.95 and .05<v.y<.95 for v in uv),'visual_review_required':True})
    fwd,_=H['body_frame'](M)
    back=(H['eye_mid'](M)-H['wp'](M,spines[0].head)).dot(fwd)
    if f in sample_frames:
        report.append({'frame':f,'head_forward_offset_m':back,'spines':[p.name for p in spines]})
    if f%30==0:print('CCTV BAKE',f,'forward offset',back,flush=True)
sc.render.image_settings.file_format='PNG'
save(report)
