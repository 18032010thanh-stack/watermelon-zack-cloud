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
# Rebuild original IK from clean scaffold, not stacked target objects.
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

board,apple,bowl,spoon,table=[bpy.data.objects[n] for n in ('Board','P_food_apple_01.001','P_wooden_bowl_01','P_wooden_spoon','Table')]
assert bpy.data.objects.get('Backpack') is None
# Lower the floating board, pivot at its actual lower end. Move the shim
# under the raised end; actual contact is checked in the rendered evidence.
remove_named_roots(('P_lemon',))
tl,th=bounds(table);bl,bh=bounds(board);top=th.z
# Bring the board toward the accessible edge; rotate the actor to face it.
shift=Vector((0,.08,0))
for ob in (board,apple,bowl,spoon):ob.location+=shift
H['upd']();bl,bh=bounds(board)
# Evaluate the table group alone, excluding fruit/board ray occluders.
from mathutils.bvhtree import BVHTree
def surface(root):
    H['upd']();dep=bpy.context.evaluated_depsgraph_get();verts=[];faces=[]
    for ob in [root,*root.children_recursive]:
        if ob.type!='MESH':continue
        ev=ob.evaluated_get(dep);m=ev.to_mesh()
        try:
            off=len(verts);verts.extend(ev.matrix_world@v.co for v in m.vertices)
            faces.extend(tuple(off+i for i in f.vertices) for f in m.polygons)
        finally:ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts,faces)
def ray_z(tree,x,y,z,d):
    p,n,i,dist=tree.ray_cast(Vector((x,y,z)),Vector((0,0,d)),2)
    return p.z if p is not None else None
table_bvh=surface(table)
cy=(bl.y+bh.y)/2;low_x=bl.x+.04
table_z=ray_z(table_bvh,low_x,cy,th.z+.20,-1)
assert table_z is not None,'No table surface under lower board end'
board_bvh=surface(board)
# Use lowest actual underside along the low end, not the bevelled AABB edge.
bottom_samples=[ray_z(board_bvh,low_x,cy+dy,bl.z-.20,1) for dy in (-.08,0,.08)]
bottom_samples=[v for v in bottom_samples if v is not None]
assert bottom_samples
bottom=min(bottom_samples)
board.location.z+=table_z-bottom;H['upd']();bl,bh=bounds(board)
# Tuck shim under the far half of the board. It stays physically present
# for the later reveal, instead of disappearing in opening shots.
spoon.rotation_euler=(0,0,math.pi/2);H['upd']();sl,sh=bounds(spoon);scen=(sl+sh)/2
shim_x=bh.x-.105
spoon.location+=Vector((shim_x-scen.x,cy+.06-scen.y,table_z-sl.z))
H['upd']();sl,sh=bounds(spoon)
angle=math.atan2(max(.005,sh.z-table_z),max(.05,shim_x-low_x))
pivot=Vector((low_x,cy,table_z))
B=board.matrix_world.copy();R=Matrix.Translation(pivot)@Matrix.Rotation(-angle,4,'Y')@Matrix.Translation(-pivot)
# Solve actual shim support using the evaluated meshes at the measured
# contact point. Preserve the lower pivot and the original spoon dimensions.
spoon_bvh=surface(spoon)
shim_top=ray_z(spoon_bvh,shim_x,cy+.06,sh.z+.20,-1)
assert shim_top is not None,'No spoon surface at contact point'
def eval_angle(a):
    board.matrix_world=Matrix.Translation(pivot)@Matrix.Rotation(-a,4,'Y')@Matrix.Translation(-pivot)@B
    H['upd']()
    tree=surface(board)
    underside=ray_z(tree,shim_x,cy+.06,table_z-.20,1)
    if underside is None:raise ValueError('Missing board underside over shim')
    return underside-shim_top,tree
lo_a=0.0;hi_a=max(.10,angle*2)
g0,_=eval_angle(lo_a);g1,_=eval_angle(hi_a)
assert g0<=0<=g1,('Unbracketed shim gap',g0,g1)
for _ in range(16):
    angle=(lo_a+hi_a)/2;gap,_=eval_angle(angle)
    if gap>0:hi_a=angle
    else:lo_a=angle
angle=(lo_a+hi_a)/2;shim_gap,board_bvh=eval_angle(angle)
assert abs(shim_gap)<.001,shim_gap
support=[]
for x in (low_x,shim_x):
    sy=cy if x==low_x else cy+.06
    bz=ray_z(board_bvh,x,sy,table_z-.20,1)
    tz=ray_z(table_bvh,x,sy,th.z+.20,-1)
    sz=ray_z(spoon_bvh,x,sy,sh.z+.20,-1)
    support.append({'x':x,'board_underside_z':bz,'table_z':tz,'spoon_top_z':sz,'board_table_gap_m':None if bz is None or tz is None else bz-tz})
top=table_z
print('SUPPORT',support,flush=True)
# Use evaluated local board surface for apple support; rolling rotation
# follows signed travelled distance. Keep raw geometry and contact report.
A=apple.matrix_world.copy();al,ah=bounds(apple);ac=(al+ah)/2;rad=(ah.z-al.z)/2
BC=bowl.matrix_world.copy();cl,ch=bounds(bowl);cc=(cl+ch)/2
bowl_mesh=surface(bowl)
# Sidewall/rim points from actual bowl mesh. Trace horizontally from either side,
# toward the bowl at the upper outer wall; do not target arbitrary AABB center.
rim={}
for side,sgn in [('L',-1),('R',1)]:
    hits=[]
    for zfrac in (.70,.80,.90):
        for yf in (-.18,-.07,.04):
            origin=Vector((cc.x+sgn*((ch.x-cl.x)/2+.12),cc.y+yf*(ch.y-cl.y),cl.z+zfrac*(ch.z-cl.z)))
            pt,normal,idx,dist=bowl_mesh.ray_cast(origin,Vector((-sgn,0,0)),.5)
            if pt is not None:hits.append((pt,normal))
    assert hits,('Missing bowl rim',side)
    pt,normal=max(hits,key=lambda q:q[0].z)
    rim[side]=pt-cc
print('Measured bowl rim relative to center', {s:list(p) for s,p in rim.items()},flush=True)
y=(bl.y+bh.y)/2;lo=bl.x+.10;hi=bh.x-.10
low_bowl_x=lo-.025
bowl_half_x=(ch.x-cl.x)/2
stop_x=low_bowl_x+bowl_half_x+rad+.006
assert lo<stop_x<hi, 'Bowl must leave usable rolling path'
release_x=hi-(hi-stop_x)*.20
assert .015<rad<.12 and hi-lo>.35
# Board rests on the table, apple at the low endpoint is stopped by the
# boy's hand; the later bowl replaces it. No teleport between shot cuts.
def prop_at(f,j,u):
    if j==1:x=hi+(lo-hi)*smooth(u*2.0)
    elif j==2:x=lo
    elif j==3:x=lo+(hi-lo)*smooth(u/.8)
    elif j==4:x=hi+(lo-hi)*smooth(u)
    elif j==5:x=lo+(hi-lo)*smooth(u/.42) if u<=.42 else hi+(release_x-hi)*((u-.42)/.58)**2
    else:x=release_x+(stop_x-release_x)*smooth(u/.55) if j==6 else stop_x
    z=top+(bh.z-bl.z)*math.cos(angle)+(x-bl.x)*math.tan(angle)+rad
    # Contact with measured board surface refined by vertical ray on board mesh.
    surf=ray_z(board_bvh,x,y,top+.40,-1)
    if surf is not None:z=surf+rad
    apple.matrix_world=Matrix.Translation(Vector((x,y,z)))@Matrix.Rotation((x-hi)/rad,4,'Y')@Matrix.Translation(-ac)@A
    apple.rotation_mode='QUATERNION';key_transform(apple,f)
    # Lift the bowl over the raised cutting-board lip; no unexplained
    # floor/board penetration. Hold the rim throughout the transfer.
    q=smooth((u-.63)/.27) if j==5 else float(j>=6)
    by=y+.20*(1-q)
    board_top=ray_z(board_bvh,low_bowl_x,y,top+.40,-1)
    assert board_top is not None
    # Support on table at start, measured board at end, clear both in transit.
    start_top=ray_z(table_bvh,low_bowl_x,y+.20,th.z+.20,-1)
    if start_top is None:start_top=top
    lift=.10*math.sin(math.pi*q)
    bz=(start_top+(board_top-start_top)*q)+lift
    target=Vector((low_bowl_x,by,bz+(ch.z-cl.z)/2))
    bowl.matrix_world=Matrix.Translation(target-cc)@BC;bowl.rotation_mode='QUATERNION';key_transform(bowl,f)
    return Vector((x,y,z)),target
report=[{'board_support':support,'tilt_radians':angle,'shim_gap_m':shim_gap,'note':'Surface rays are support diagnostics, not visual approval'}];Kloc=Vector(((bl.x+bh.x)/2,th.y+.16,0));Mloc=Vector((1.46,-1.70,0))
# Each chosen pose includes the shot start so camera keys evaluate correctly.
sample_frames=[1,24,45,46,90,136,137,167,215,245,246,265,295,325,326,355,395,426,427,450,463,476,481,487,495,503,512,513,540,580,595,596,600]
for o in M.children_recursive:
    if o.type=='MESH':o.hide_render=True

def point_at(arm,sd,target,weight):
    P=arm.pose.bones;fwd,left=H['body_frame'](arm)
    # Solve to a real finger/palm contact, using world-space bone geometry.
    wp=lambda pb:H['wp'](arm,pb.head)
    H['upd']();wr=P['wrist.'+sd]
    for _ in range(5):
        H['upd']()
        anchor=(wp(P['finger2-2.'+sd])+wp(P['finger3-2.'+sd]))*.5
        actual=wp(wr);goal=actual+(target-anchor)*weight
        H['reach'](arm,sd,goal,(-left if sd=='R' else left)+Vector((0,0,-.65)))
        H['upd']()
        # Keep the wrist along its forearm rather than twisting toward world target.
        fore=H['wp'](arm,P['lowerarm02.'+sd].tail)-wp(P['lowerarm02.'+sd])
        if fore.length>.001:D.aim(arm,wr,fore)
    H['upd']();anchor=(wp(P['finger2-2.'+sd])+wp(P['finger3-2.'+sd]))*.5
    return (target-anchor).length
for f in sample_frames:
    shot=current(f);j=int(shot['id'][1:]);a,b=shot['frame_start'],shot['frame_end'];u=(f-a)/max(1,b-a)
    sc.frame_set(f)
    ap,bp=prop_at(f,j,u)
    # Mother remains outside the initial action area until called.
    stand(M,Mloc,180,f)
    # Stand at the long edge facing +Y, track the action along X.
    x=ap.x if j in (3,4) or (j==5 and u<=.42) else hi+(bp.x-hi)*smooth((u-.42)/.19) if j==5 else lo+.12
    x=max(tl.x+.18,min(th.x-.18,x))
    recoil=.13*smooth(u/.23)*(1-smooth((u-.35)/.65)) if j==2 else 0
    loc=Vector((x,Kloc.y+recoil,0))
    stand(K,loc,0,f,lean=(12 if j in (1,3,4,5) else -10*math.sin(math.pi*u) if j==2 else 3))
    # Use actual shoulder position, lower the pelvis only as needed for reach.
    if j in (3,5):
        sh=H['wp'](K,K.pose.bones['upperarm01.R'].head)
        if sh.z>ap.z+.30:
            stand(K,loc,180,f,lean=20,drop=min(.13,sh.z-ap.z-.30))
    H['head_turn'](K,0,16 if j in (1,3,4,5,6) else 0)
    contact=None
    if j==3:contact=point_at(K,'R',ap+Vector((0,rad*.85,.015)),min(1,smooth(u/.15),smooth((1-u)/.15)))

    if j==5:
        if u<=.42:contact=point_at(K,'R',ap+Vector((0,-rad*.85,.015)),min(1,smooth(u/.09)))
        elif u>=.57 and u<.99:
            # Two hands reach actual opposing rim surfaces before bowl lift.
            w=min(1,smooth((u-.57)/.06),smooth((.99-u)/.06))
            # Primary hand owns the bowl during the held pose; the other
            # hand reaches its actual rim after the primary pose is evaluated.
            # The world-space path is only the intended blocking target.
            errs={}
            primary='R'
            errs[primary]=point_at(K,primary,bp+rim[primary],w)
            if .63<=u<=.90:
                for d in '2345':
                    for jj,aa in enumerate((32,44,28),1):
                        K.pose.bones[f'finger{d}-{jj}.R'].rotation_euler.x=math.radians(aa)
                H['upd']()
                P=K.pose.bones
                anchor=(H['wp'](K,P['finger2-2.R'].head)+H['wp'](K,P['finger3-2.R'].head))*.5
                owned=anchor-rim[primary]
                bowl.matrix_world=Matrix.Translation(owned-cc)@BC
                key_transform(bowl,f)
                report.append({'frame':f,'planned_to_hand_owned_bowl_delta_m':(owned-bp).length})
                bp=owned
            errs['L']=point_at(K,'L',bp+rim['L'],w)
            contact=max(errs.values())
            report.append({'frame':f,'bowl_rim_contact_proxy_m':errs,'contact_weight':w})
    if j==2:
        D.pose_arms(K,yaw_deg=0,swing_L=-12*math.sin(math.pi*u),swing_R=-18*math.sin(math.pi*u),elbow=48,up_fwd=18,fore_fwd=12,out=.28)
    if j==7:point_at(K,'R',H['chest'](K)+Vector((.16,-.10,.25)),.65)
    H['set_face'](KB,(f-1)/30,'neutral' if j==1 else 'shock' if j in (2,4) else 'neutral','shock' if j in (1,2,4) else None,.80*smooth(u/.25) if j==1 else .45*(1-smooth(u)) if j==2 else .25,0,f)
    H['set_face'](MB,(f-1)/30,'neutral',None,0,0,f)
    for arm in (M,K):H['key_pose'](arm,f)
    # Shot-purpose compositions: hook detail, reaction, hand push, bowl placement,
    # collision insert. Every sample is a still gate; full motion is NOT yet approved.
    eye=H['eye_mid'](K);mid=Vector((0,y,top+.16))
    cx=(bl.x+bh.x)/2
    if j==1 and f<=45:
        pos=Vector((cx+.29,y-.75,1.02));target=Vector((ap.x,y,ap.z+.015));lens=48;focus=ap;stop=4
    elif j==1 or j==4:
        pos=Vector((cx+.63,y-1.40,1.36));target=(ap+eye)/2; lens=35;focus=(eye+ap)/2;stop=5.6
    elif j==2:
        pos=Vector((eye.x+.22,eye.y-.87,eye.z+.02));target=eye-Vector((0,0,.08));lens=55;focus=eye;stop=2.8
    elif j==3:
        pos=Vector((cx+.43,y-.83,1.14));target=ap+Vector((0,.05,.07));lens=46;focus=ap;stop=4.5
    elif j==5:
        pos=Vector((cx+.59,y-1.32,1.32));target=(bp+ap)/2+Vector((0,.05,.14));lens=36;focus=(bp+ap)/2;stop=5.6
    elif j==6:
        pos=Vector((cx-.15,y-.72,1.04));target=(ap+bp)/2;lens=48;focus=target;stop=4.0
    else:
        pos=Vector((eye.x+.25,eye.y-.98,eye.z+.02));target=eye-Vector((0,0,.08));lens=44;focus=eye;stop=3.2
    # Subtle sampled dolly along the sightline, no arbitrary orbit.
    phase=min(1,(f-46)/90) if j==1 and f>45 else u
    if j==2 or j==4 or j==7:pos=pos+(target-pos)*(.055*smooth(max(0,phase)))
    bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
    H['set_cam'](pos,target,lens,focus,f,stop)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    if f==a or f==46:report.append({'shot':shot['id'],'frame':f,'camera':list(pos),'lens':lens,'dof':True,'requires_visual_review':True})
    if f in sample_frames or f%30==0:
        print('BAKE',f,'finger contact residual',contact,flush=True)
        report.append({'frame':f,'finger_contact_residual_m':contact})
sc.render.image_settings.file_format='PNG';save(report)
(out/'blocking-frames.json').write_text(json.dumps(sample_frames))
render_samples(sample_frames)
# Continuous bake saved for actual motion review; not an approval.
