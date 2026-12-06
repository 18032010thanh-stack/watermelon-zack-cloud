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


# Keep only the one opening surveillance event. All later shots use normal
# anatomy and the author's expressive cinematic staging.
for name in ('StoryApple','StoryBowl','StoryBoard','StorySpoon','Table','Rug','Backpack','LampCord','LampShade','Bulb'):
    ob=bpy.data.objects.get(name)
    if ob:
        names=[x.name for x in ob.children_recursive][::-1]+[name]
        for n in names:
            x=bpy.data.objects.get(n)
            if x:bpy.data.objects.remove(x,do_unlink=True)
remove_named_roots(('P_lemon',))
old_lights=[(o,o.data.energy) for o in sc.objects if o.type=='LIGHT']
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
        o.data.energy=0 if cctv else power*.32;o.data.keyframe_insert('energy',frame=f)
    for o,power in ((ir,32 if cctv else 0),(key,0 if cctv else 100),(fill,0 if cctv else 52)):
        o.data.energy=power;o.data.keyframe_insert('energy',frame=f)
    if sc.world and sc.world.node_tree:
        bg=sc.world.node_tree.nodes.get('Background')
        if bg:
            bg.inputs['Strength'].default_value=.018 if cctv else .28
            bg.inputs['Strength'].keyframe_insert('default_value',frame=f)
    sc.view_settings.exposure=-.55 if cctv else 0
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
kmid=Vector((.72,-.40,0));kentry=Vector((1.80,-.40,0));mmid=Vector((-.43,-.18,0));mhall=Vector((1.40,-.43,0))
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
report=[];eye_rows={};last=None
for f in range(1,601):
    sc.frame_set(f);shot=current(f);j=int(shot['id'][1:]);a,b=shot['frame_start'],shot['frame_end'];u=(f-a)/max(1,b-a);t=(f-1)/30
    cctv=j==1
    if j!=last:
        bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
        visible(K,not cctv,f);visible(M,True,f)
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
        myaw=yawto(mmid,kmid);kyaw=yawto(kmid,mmid)
        if j==2:walk(K,kentry,kmid,u,f)
        else:stand(K,kmid,kyaw,f,lean=-3*smooth(u) if j==5 else 1.5*math.sin(t*2.5))
        if j>=6:walk(M,mmid,mhall,u,f)
        else:stand(M,mmid,myaw,f,lean=1.4*math.sin(t*2.0))
        ke=H['eye_mid'](K);me=H['eye_mid'](M)
        eyetrack(K,me,smooth(u/.5) if j==2 else 1);eyetrack(M,ke,.8)
        # Natural small gestures, reaction and movement, not another bend.
        if j==4:
            reset_arms(K);D.pose_arms(K,yaw_deg=kyaw,swing_R=-18*math.sin(math.pi*u),elbow=24,up_fwd=12*math.sin(math.pi*u))
        if j==5:
            reset_arms(M);D.pose_arms(M,yaw_deg=myaw,swing_R=-32*math.sin(math.pi*u),elbow=32,up_fwd=15*math.sin(math.pi*u))
        H['set_face'](KB,t,'neutral','shock',.65 if j in (2,5,6) else .28,0,f)
        H['set_face'](MB,t,'neutral','happy',.55*(1-smooth(u/.55)) if j==5 else .65 if j<=4 else 0,0,f)
        H['upd']();ke=H['eye_mid'](K);me=H['eye_mid'](M)
        # A fresh motivated composition for every narration beat.
        if j==2:focus=ke;target=ke-Vector((0,0,.28));loc=Vector((.20,-1.72,1.40));lens=30
        elif j==3:focus=me;target=me-Vector((0,0,.14));loc=Vector((.55,-1.25,1.51));lens=43
        elif j==4:focus=ke;target=ke-Vector((0,0,.12));loc=Vector((-.37,-1.28,1.12));lens=44
        elif j==5:focus=me;target=me-Vector((0,0,.04));loc=Vector((.74,-1.02,1.48));lens=58
        else:focus=me;target=(me+ke)/2-Vector((0,0,.18));loc=Vector((-.4,-1.70,1.50));lens=27
        # Ease camera closer without changing scene geography. Hard cut at
        # shot boundary, then per-frame continuous movement within shot.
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
for f in (1,45,90,tim['shots'][0]['frame_end'],tim['shots'][1]['frame_start'],180):
    sc.frame_set(f);H['upd']()
    night=f<=tim['shots'][0]['frame_end']
    v={'frame':f,'ir':ir.data.energy,'key':key.data.energy,'fill':fill.data.energy,'exposure':sc.view_settings.exposure,'source_energy':sum(o.data.energy for o,_ in old_lights)}
    assert abs(v['ir']-(32 if night else 0))<.001 and abs(v['key']-(0 if night else 100))<.001 and abs(v['fill']-(0 if night else 52))<.001
    assert abs(v['exposure']-(-.55 if night else 0))<.001
    if night:assert abs(v['source_energy'])<.001
    light_check.append(v)
report.append({'evaluated_light_state':light_check})
sc.render.image_settings.file_format='PNG';save(report)
frames=sorted({1,15,24,45,63,90,109,110,180,270,360,450,540,600,*[s['frame_start'] for s in tim['shots'] if s['frame_start']<=600],*[min(600,(s['frame_start']+s['frame_end'])//2) for s in tim['shots'] if s['frame_start']<=600]})
render_samples(frames)
