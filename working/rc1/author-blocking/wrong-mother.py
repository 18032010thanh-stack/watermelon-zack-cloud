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
for ob in list(bpy.data.objects):
    if ob.type=='EMPTY' and any(ob.name.startswith(a.name+'_'+tag+'_') for a in (M,K) for tag in ('IK','FR','POLE')):
        bpy.data.objects.remove(ob,do_unlink=True)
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


# Keep only the one opening surveillance event. All later shots use normal
# anatomy and the author's expressive cinematic staging.
for name in ('StoryApple','StoryBoard','Table','Rug','Backpack','LampCord','LampShade','Bulb','BulbGlow'):
    ob=bpy.data.objects.get(name)
    if ob:
        names=[x.name for x in ob.children_recursive][::-1]+[name]
        for n in names:
            x=bpy.data.objects.get(n)
            if x:bpy.data.objects.remove(x,do_unlink=True)
remove_named_roots(('P_lemon',))
old_lights=[(o,o.data.energy) for o in sc.objects if o.type=='LIGHT']
source_exposure=sc.view_settings.exposure
source_world=sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value
# Remove inherited light/world animation before authoring this project's state.
for o,_ in old_lights:o.data.animation_data_clear()
if sc.world and sc.world.node_tree:sc.world.node_tree.animation_data_clear()
sc.animation_data_clear()
# Independent near-lens IR and motivated cinematic key/fill.
pos=Vector((-1.88,-2.12,2.30));target=Vector((-.45,-.70,.93))
def area(name,loc,target,power,size,col):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;d.color=col
    o=bpy.data.objects.new(name,d);sc.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
ir=area('CCTV_IR_approx',pos+Vector((.055,.015,-.035)),target,32,.24,(1,1,1))
key=area('V4_day_key',(-.7,-1.25,2.12),(0,.0,1.2),100,1.0,(1,.87,.71))
fill=area('V4_day_fill',(1.65,.75,1.95),(0,.0,1.25),52,1.4,(.77,.88,1))
def lighting(cctv,f):
    for o,power in old_lights:
        o.data.energy=0 if cctv else power;o.data.keyframe_insert('energy',frame=f)
    for o,power in ((ir,32 if cctv else 0),(key,0),(fill,0)):
        o.data.energy=power;o.data.keyframe_insert('energy',frame=f)
    if sc.world and sc.world.node_tree:
        bg=sc.world.node_tree.nodes.get('Background')
        if bg:
            bg.inputs['Strength'].default_value=.018 if cctv else source_world
            bg.inputs['Strength'].keyframe_insert('default_value',frame=f)
    sc.view_settings.exposure=-.55 if cctv else source_exposure
    sc.keyframe_insert('view_settings.exposure',frame=f)
P=M.pose.bones
spines=[P[n] for n in ('spine05','spine04','spine03','spine02','spine01') if P.get(n)]
def depth(pb):
    d=0
    while pb.parent:pb=pb.parent;d+=1
    return d
spines.sort(key=depth);assert len(spines)>=4
base=Vector((-.32,-.62,0));toward=Vector((pos.x-base.x,pos.y-base.y,0)).normalized()
cyaw=math.degrees(math.atan2(toward.x,-toward.y))+90
# Start boy at the hallway, then approach mother in kitchen. Positions are
# inside the measured room footprint and away from the counter.
kmid=Vector((.12,.69,0));kentry=Vector((1.25,-.35,0));mmid=Vector((-.98,.85,0));mhall=Vector((1.40,-.43,0))
def yawto(a,b):
    v=b-a;return math.degrees(math.atan2(v.x,-v.y))
def reset_arms(arm):
    for sd in ('L','R'):
        arm.pose.bones['shoulder01.'+sd].matrix_basis.identity()
def visible(arm,state,f):
    for o in arm.children_recursive:
        if o.type=='MESH':
            o.hide_render=not state;o.keyframe_insert('hide_render',frame=f)
def walk(arm,a,b,u,f):
    u=max(0,min(1,u));yaw=yawto(a,b);loc=a.lerp(b,smooth(u))
    stand(arm,loc,yaw,f)
    # Alternate actual IK feet through two strides with ground contact.
    R=H['RIG'][arm];direction=(b-a).normalized()
    for sd,offset in [('L',0.),('R',.25)]:
        g=max(0,min(1,(u-offset)/.75));g2=2*g;k=min(1,int(g2));phase=g2-k
        q=(k+smooth(phase))/2
        fx,fy,fz,_=R['feet'][sd];sgn=1 if sd=='L' else -1
        foot=R['tg'][sd];foot.location=a.lerp(b,q)+H['Rz'](yaw)@Vector((sgn*fx,fy,0))
        foot.location.z=fz+.045*math.sin(math.pi*phase)
        foot.keyframe_insert('location',frame=f)
    reset_arms(arm)
    D.pose_arms(arm,yaw_deg=yaw,swing_L=10*math.sin(u*4*math.pi),swing_R=-10*math.sin(u*4*math.pi),elbow=14)
    H['upd']()
def eyetrack(arm,tgt,weight=1):
    e=H['eye_mid'](arm);fwd,left=H['body_frame'](arm);d=tgt-e
    if d.length>.01:
        yaw=math.degrees(math.atan2(d.dot(left),d.dot(fwd)))
        pitch=math.degrees(math.atan2(d.z,max(.01,math.hypot(d.x,d.y))))
        H['head_turn'](arm,max(-45,min(45,yaw))*weight,max(-18,min(18,pitch))*weight)
def camera(loc,tgt,lens,focus,f,step):
    H['set_cam'](loc,tgt,lens,focus,f,3.8)
    cam.data.dof.use_dof=step;cam.data.dof.keyframe_insert('use_dof',frame=f)

# Real source bowl and wooden spoon retained; resize utensil to normal eating size.
bowl=bpy.data.objects['P_wooden_bowl_01'];spoon=bpy.data.objects['P_wooden_spoon']
def center_bottom(ob,x,y,z):
    l,r=bounds(ob);ob.location+=Vector((x-(l.x+r.x)/2,y-(l.y+r.y)/2,z-l.z));H['upd']()
center_bottom(bowl,-.66,1.27,.92)
# Existing large serving bowl is scaled down to an individual breakfast bowl.
l,r=bounds(bowl);bowl.scale*=.21/max(r.x-l.x,r.y-l.y);H['upd']();center_bottom(bowl,-.66,1.27,.92)
l,r=bounds(spoon);spoon.scale*=.18/max(r.x-l.x,r.y-l.y,r.z-l.z);H['upd']()
center_bottom(spoon,-.41,1.26,.94);SL,SH=bounds(spoon);SM=spoon.matrix_world.copy();SC=(SL+SH)/2
span=SH-SL;sa=max(range(3),key=lambda i:span[i]);axis=Vector(tuple(float(i==sa) for i in range(3)))
# Identify broad scoop end by comparing actual cross-section widths.
dep=bpy.context.evaluated_depsgraph_get();verts=[]
for ob in [spoon,*spoon.children_recursive]:
    if ob.type=='MESH':
        ev=ob.evaluated_get(dep);me=ev.to_mesh()
        try:verts.extend(ev.matrix_world@v.co for v in me.vertices)
        finally:ev.to_mesh_clear()
assert verts
def width(sign):
    vv=[v for v in verts if sign*(v-SC).dot(axis)>.26*span[sa]]
    if not vv:return 0
    return max(max(v[i] for v in vv)-min(v[i] for v in vv) for i in range(3) if i!=sa)
if width(-1)>width(1):axis=-axis
grip0=SC-axis*span[sa]*.29
# The photo is an actual render of our two story characters (not a stock
# picture of unrelated people). A printed image is a planar prop by design.
def make_photo(index):
    lighting(False,0)
    stand(M,Vector((-.22,-.7,0)),0,0)
    stand(K,Vector((.18,-.65,0)),0,0)
    H['head_turn'](M,4*index,0);H['head_turn'](K,-5*index,0)
    H['set_face'](MB,0,'happy',None,0,0,0);H['set_face'](KB,0,'happy',None,0,0,0)
    H['upd']()
    eye=(H['eye_mid'](M)+H['eye_mid'](K))/2
    H['set_cam'](eye+Vector((0,-1.6,.02)),eye-Vector((0,0,.12)),40,eye,0,7)
    sc.render.resolution_x=512;sc.render.resolution_y=384;sc.render.resolution_percentage=100
    if sc.render.engine=='CYCLES':sc.cycles.samples=16
    path=out/f'family-{index}.png';sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(str(path));im.pack()
    mat=bpy.data.materials.new(f'FamilyPhotoPrint{index}');mat.use_nodes=True;nt=mat.node_tree
    tx=nt.nodes.new('ShaderNodeTexImage');tx.image=im;nt.links.new(tx.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color'])
    nt.nodes['Principled BSDF'].inputs['Roughness'].default_value=.52
    # Print stands against backsplash at a physically plausible position.
    x=-.30+.20*(index-1);y=1.53;z=1.012;w=.18;h=.135
    pts=[(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y+.035,z+h),(x-w/2,y+.035,z+h)]
    me=bpy.data.meshes.new(f'PhotoPrint{index}');me.from_pydata(pts,[],[(0,1,2,3)]);me.update()
    uv=me.uv_layers.new()
    for li,co in zip(me.polygons[0].loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[li].uv=co
    ob=bpy.data.objects.new(f'PhotoPrint{index}',me);sc.collection.objects.link(ob);me.materials.append(mat)
    return ob,Vector((x,y+.01,z+h*.55))
photos=[make_photo(i) for i in (1,2)]
# Clear photo-only keys before the real timeline; actual scene keys start at f1.
for ob in (M,K,cam):ob.animation_data_clear()
cam.data.animation_data_clear()
for body in (MB,KB):body.data.shape_keys.animation_data_clear()
# Reuse measured source rig and hand geometry; spoon follows the evaluated
# left-hand grip, never a detached world-space animation.
def spoon_pose(f,u):
    arm=M;P=arm.pose.bones;fwd,left=H['body_frame'](arm)
    mouth=H['eye_mid'](arm)+Vector((0,0,-.075))+fwd*.025
    bowlpos=center(bowl)+Vector((0,0,.035))
    lift=smooth(u/.42)*(1-smooth((u-.72)/.28))
    tip=bowlpos.lerp(mouth,lift)
    desired=(fwd*.7+Vector((0,0,.20))).normalized()
    contact=tip-desired*span[sa]*.72
    for _ in range(4):
        H['upd']();wr=P['wrist.L'];finger=[H['wp'](arm,P[f'finger{d}-2.L'].head) for d in '2345'];grip=sum(finger,Vector())/4
        H['reach'](arm,'L',H['wp'](arm,wr.head)+(contact-grip),left-Vector((0,0,.35)))
        H['upd']();fore=H['wp'](arm,P['lowerarm02.L'].tail)-H['wp'](arm,P['lowerarm02.L'].head)
        if fore.length>.001:D.aim(arm,wr,fore)
    for d in '2345':
        for j,angle in enumerate((36,48,30),1):
            pb=P[f'finger{d}-{j}.L'];pb.rotation_mode='XYZ';pb.rotation_euler.x=math.radians(angle)
    H['upd']()
    finger=[H['wp'](arm,P[f'finger{d}-2.L'].head) for d in '2345'];grip=sum(finger,Vector())/4
    direction=(finger[-1]-finger[0]).normalized()
    if direction.dot(desired)<0:direction=-direction
    q=axis.rotation_difference(direction)
    spoon.matrix_world=Matrix.Translation(grip)@q.to_matrix().to_4x4()@Matrix.Translation(-grip0)@SM
    spoon.rotation_mode='QUATERNION';key_transform(spoon,f)
    return {'grip_target_residual_m':(grip-contact).length,'tip_target_residual_m':(grip+direction*span[sa]*.79-tip).length}
def point_photo(f):
    P=K.pose.bones;fwd,left=H['body_frame'](K);target=photos[0][1]-Vector((0,.025,0))
    H['reach'](K,'R',target-fwd*.05,-left-Vector((0,0,.4)))
    H['upd']();wr=P['wrist.R'];d=target-H['wp'](K,wr.head)
    if d.length>.001:D.aim(K,wr,d)
    for j in (1,2,3):P[f'finger2-{j}.R'].rotation_euler.x=0
    H['upd']()

report=[];eye_rows={};last=None
frames=sorted({1,15,24,45,63,90,600,*[s['frame_start'] for s in tim['shots'] if s['frame_start']<=600],*[min(600,s['frame_end']) for s in tim['shots'] if s['frame_start']<=600],*[min(600,round(s['frame_start']+(s['frame_end']-s['frame_start'])*q)) for s in tim['shots'] if s['frame_start']<=600 for q in (.23,.5,.77)]})
for f in frames:
    sc.frame_set(f);shot=current(f);j=int(shot['id'][1:]);a,b=shot['frame_start'],shot['frame_end'];u=(f-a)/max(1,b-a);t=(f-1)/30
    cctv=j==1
    if j!=last:
        bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
        visible(K,not cctv,f);visible(M,True,f)
        for ob in [bowl,*bowl.children_recursive,spoon,*spoon.children_recursive,*[q[0] for q in photos]]:
            if ob.type=='MESH':ob.hide_render=cctv;ob.keyframe_insert('hide_render',frame=f)
        bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
        last=j
    # Dense state keys, including both sides of the edit; no interpolation ramp across day/night.
    lighting(cctv,f)
    if cctv:
        # Exactly one monotonically increasing bend; never upright/reset and rebend.
        amount=.30+.70*smooth(t/.95);smile=smooth((t-.85)/.55)
        stand(M,base,cyaw,f,drop=.035*amount)
        _,left=H['body_frame'](M)
        for pb in spines:D.rot_world(M,pb,left,-128*amount/len(spines))
        D.rot_world(M,P['neck01'],left,15*amount);D.rot_world(M,P['head'],left,19*amount)
        D.rot_world(M,P['neck01'],Vector((0,0,1)),-25*smile);D.rot_world(M,P['head'],Vector((0,0,1)),-48*smile)
        reset_arms(M);D.pose_arms(M,yaw_deg=cyaw,swing_L=-6*amount,swing_R=7*amount,elbow=14,out=.20,fore_out=.14)
        D.relaxed_hands(M,twist=10);H['set_face'](MB,t,'neutral','happy',smile,0,f)
        # Keep the smile visibly awake during the uncanny reveal.
        if smile>.99:
            for kb in H['EXKEYS'][MB]:
                if 'eyeBlink' in kb.name or 'eyeSquint' in kb.name:kb.value=0.0;kb.keyframe_insert('value',frame=f)
        stand(K,kentry,0,f);H['set_face'](KB,t,'neutral',None,0,0,f)
        camera(pos,target,34,target,f,False)
    else:
        myaw=135;kyaw=yawto(kmid,mmid)
        if j==2:walk(K,kentry,kmid,u,f)
        else:stand(K,kmid if j<5 else Vector((-.10,.95,0)),kyaw,f,lean=2*math.sin(t*2.0))
        stand(M,mmid,myaw,f,lean=5 if j<=4 else 1)
        ke=H['eye_mid'](K);me=H['eye_mid'](M)
        eyetrack(K,me,.8)
        if j<=4:
            eyetrack(M,center(bowl),.8)
            # Left-handed breakfast is the first meaningful clue; keep spoon
            # connected to hand across the adjacent shots.
            phase=u if j==3 else .0 if j==2 else .60
            rr=spoon_pose(f,phase)
            if f%15==0:report.append({'frame':f,'left_spoon_proxy':rr})
        else:
            eyetrack(M,photos[0][1],.85)
            # Set spoon down beside bowl after the breakfast clue.
            spoon.matrix_world=SM;key_transform(spoon,f)
            point_photo(f)
        H['set_face'](KB,t,'neutral','shock',.65*smooth(u/.4) if j==4 else .28,0,f)
        H['set_face'](MB,t,'neutral','happy',.45 if j<=4 else .08,0,f)
        H['upd']();ke=H['eye_mid'](K);me=H['eye_mid'](M)
        if j==2:focus=me;target=(ke+me)/2-Vector((0,0,.15));loc=Vector((.46,-1.55,1.44));lens=32
        elif j==3:focus=(center(spoon)+me)/2;target=focus-Vector((0,0,.05));loc=Vector((.32,.20,1.43));lens=46
        elif j==4:focus=ke;target=ke-Vector((0,0,.08));loc=Vector((-.70,.20,ke.z+.04));lens=55
        else:focus=photos[0][1];target=(focus+ke)/2;loc=Vector((.50,.55,1.42));lens=43
        q=smooth(u);loc=loc.lerp(target,.08*q)
        camera(loc,target,lens,focus,f,True)
    for arm in (M,K):
        H['key_pose'](arm,f)
        pb=arm.pose.bones.get('spine02')
        if pb:pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
    if cctv:
        H['upd']();eyes=[]
        for side in ('L','R'):
            point=H['wp'](M,P['eye.'+side].head);uv=world_to_camera_view(sc,cam,point)
            # Selective red tint is a fictional camera effect, not a floating object.
            if uv.z>0 and 0<uv.x<1 and 0<uv.y<1:eyes.append([uv.x,1-uv.y])
        eye_rows[str(f)]={'uv':eyes,'strength':smile}
    if f==a or f in (1,15,24,45,90,180,270,360,450,540,600):
        report.append({'frame':f,'shot':shot['id'],'mode':'CCTV' if cctv else 'CINEMATIC','camera':list(cam.location),'bend_intent_degrees':128*amount if cctv else 0,'requires_visual_review':True})
    if f%30==0:print('V4 BAKE',f,j,flush=True)
(out/'eye-tracking.json').write_text(json.dumps(eye_rows))
# Verify saved animation state from random-access evaluation, not just bake loop.
light_check=[]
for f in (1,45,90,tim['shots'][0]['frame_end'],tim['shots'][1]['frame_start']):
    sc.frame_set(f);H['upd']()
    night=f<=tim['shots'][0]['frame_end']
    v={'frame':f,'ir':ir.data.energy,'key':key.data.energy,'fill':fill.data.energy,'exposure':sc.view_settings.exposure,'source_energy':sum(o.data.energy for o,_ in old_lights)}
    assert abs(v['ir']-(32 if night else 0))<.001 and abs(v['key'])<.001 and abs(v['fill'])<.001
    assert abs(v['exposure']-(-.55 if night else source_exposure))<.001
    if night:assert abs(v['source_energy'])<.001
    light_check.append(v)
report.append({'evaluated_light_state':light_check})
sc.render.image_settings.file_format='PNG';save(report)
(out/'blocking-frames.json').write_text(json.dumps(frames))
render_samples(frames)
