"""RC1.3 G3 spatial delta, never motion approval. Reuse source look scene."""
import bpy,sys,math,json,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
src,out,ep,photos=map(str,sys.argv[sys.argv.index('--')+1:])
src,out,photos=Path(src),Path(out),Path(photos);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src));import doc_pose as D
sc=bpy.context.scene;sc.frame_set(1);cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
# Clean only the saved working pose/IK state; keep benchmark assets and look.
for arm,body in ((M,MB),(K,KB)):
    arm.animation_data_clear()
    for ob in arm.children_recursive:
        if ob.type=='MESH':
            ob.animation_data_clear();ob.hide_render=False
    body.data.shape_keys.animation_data_clear()
    for pb in arm.pose.bones:
        for cc in list(pb.constraints):pb.constraints.remove(cc)
        pb.matrix_basis.identity()
    for ob in list(bpy.data.objects):
        if ob.type=='EMPTY' and ob.name.startswith((arm.name+'_IK_',arm.name+'_FR_',arm.name+'_POLE_')):
            bpy.data.objects.remove(ob,do_unlink=True)
cam.animation_data_clear();cam.data.animation_data_clear()
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=60)
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    i=orig.index(a);j=orig.index(b,i);exec(compile(orig[i:j],str(src/'kitchen_shots.py'),'exec'),H)
def upd():bpy.context.view_layer.update()
def meshes(root):return [o for o in [root,*root.children_recursive] if o.type=='MESH']
def geometry(roots):
    upd();dep=bpy.context.evaluated_depsgraph_get();v=[];f=[]
    for root in roots:
        for o in meshes(root):
            ev=o.evaluated_get(dep);me=ev.to_mesh()
            try:
                off=len(v);v.extend(ev.matrix_world@x.co for x in me.vertices)
                f.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
            finally:ev.to_mesh_clear()
    assert v and f
    return v,f
def bounds(o):
    v,_=geometry([o]);return Vector([min(x[i] for x in v) for i in range(3)]),Vector([max(x[i] for x in v) for i in range(3)])
def center(o):
    a,b=bounds(o);return (a+b)/2
def tree(roots):
    v,f=geometry(roots);return BVHTree.FromPolygons(v,f)
def surface(bvh,x,y,z=2.4):
    p,_,_,_=bvh.ray_cast(Vector((x,y,z)),Vector((0,0,-1)),5)
    return None if p is None else p.z
def place(o,x,y,z):
    a,b=bounds(o);o.location+=Vector((x-(a.x+b.x)/2,y-(a.y+b.y)/2,z-a.z));upd()
def hide(arm,on):
    for ob in meshes(arm):ob.hide_render=on
def yaw(a,b):
    d=Vector(b)-Vector(a);return math.degrees(math.atan2(d.x,-d.y))
floor=tree([bpy.data.objects['Floor']])
report={'episode':ep,'status':'SPATIAL_PREFLIGHT_UNREVIEWED','source':'C020 V2 packed scene; original helper; no animation from failed G5','checks':[],'views':[],'assets':[],'limitations':['Arm reach envelope is necessary, not sufficient for actual wrist/finger grip.','Stills only; paths sampled at candidate stations, not continuous collision or motion certification.']}
def stand(arm,loc,target,lean=0,face='neutral'):
    loc=Vector(loc);target=Vector(target)
    gz=surface(floor,loc.x,loc.y)
    assert gz is not None,('no kitchen floor',list(loc))
    loc.z=gz
    angle=yaw(loc,target)
    for n in set(H['POSE'])|{'spine02'}:
        if arm.pose.bones.get(n):arm.pose.bones[n].matrix_basis.identity()
    H['place_char'](arm,loc,angle,gz-.012,1);H['feet_standing'](arm,loc,angle,1)
    upd();D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=angle);H['lean'](arm,lean)
    H['set_face'](MB if arm==M else KB,0,face,None,0,0,1);H['key_pose'](arm,1);upd()
    # Measure anatomical facing from evaluated left/right shoulder axis,
    # not merely the requested yaw. Check again after key evaluation.
    sc.frame_set(1);upd()
    P=arm.pose.bones
    left=H['wp'](arm,P['upperarm01.L'].head)-H['wp'](arm,P['upperarm01.R'].head)
    left.z=0;left.normalize()
    forward=left.cross(Vector((0,0,1))).normalized()
    d=target-loc;d.z=0;d.normalize()
    facing=forward.dot(d)
    lengths={}
    for side in ('L','R'):
        S=H['wp'](arm,P['upperarm01.'+side].head)
        maxreach=sum((H['wp'](arm,P[b+'.'+side].tail)-H['wp'](arm,P[b+'.'+side].head)).length for b in ('upperarm01','upperarm02','lowerarm01','lowerarm02'))
        lengths[side]={'shoulder':list(S),'arm_length_m':maxreach,'target_distance_m':(target-S).length,'margin_m':maxreach-(target-S).length}
    feet=[]
    for side in ('L','R'):
        ft=H['wp'](arm,P['foot.'+side].head);fz=surface(floor,ft.x,ft.y)
        feet.append({'side':side,'ankle':list(ft),'floor_z':fz})
    r={'actor':arm.name,'position':list(loc),'target':list(target),'yaw_deg':angle,'evaluated_forward_dot':facing,'reach':lengths,'feet':feet}
    report['checks'].append(r);print('SPATIAL',json.dumps(r),flush=True)
    return r
def render(name,pos,tgt,focus,lens,stop=5.6):
    H['set_cam'](Vector(pos),Vector(tgt),lens,Vector(focus),1,stop);sc.frame_set(1);upd()
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100;sc.cycles.samples=16
    sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    report['views'].append({'name':name,'camera':list(pos),'target':list(tgt),'focus':list(focus),'lens':lens})
def check_support(label,obj,bvh):
    a,b=bounds(obj);mid=(a+b)/2
    z=surface(bvh,mid.x,mid.y)
    report['checks'].append({'support':label,'bottom_z':a.z,'surface_z':z,'center_gap_m':None if z is None else a.z-z})
    return z
def select_station(arm,target,candidates,side,lean):
    # Use the requested anatomical side's shoulder-to-target distance; keep
    # at least one free candidate, don't pull arms behind the torso.
    rows=[stand(arm,p,target,lean) for p in candidates]
    ranked=sorted(rows,key=lambda r:(r['evaluated_forward_dot']<.8,-r['reach'][side]['margin_m']))
    best=ranked[0]
    stand(arm,best['position'],target,lean)
    report['checks'].append({'selected_station':arm.name,'side':side,'position':best['position'],'forward_dot':best['evaluated_forward_dot'],'reach_margin_m':best['reach'][side]['margin_m']})
    return best
table=bpy.data.objects['Table'];bowl=bpy.data.objects['P_wooden_bowl_01'];spoon=bpy.data.objects['P_wooden_spoon']
if ep=='apple':
    hide(M,True);hide(K,False)
    board=bpy.data.objects['Board'];apple=bpy.data.objects['P_food_apple_01.001']
    table.scale.z*=1.32;upd();place(table,-.55,-.45,0)
    tl,th=bounds(table);tx=(tl.x+th.x)/2;ty=th.y-.175;tb=tree([table])
    z=surface(tb,tx,ty);assert z is not None
    place(board,tx,ty,z);bb=tree([board]);a,b=bounds(board)
    bx=(a.x+b.x)/2;by=(a.y+b.y)/2
    ax=bx-.12;az=surface(bb,ax,by);assert az is not None
    place(apple,ax,by,az)
    bx2=bx-.46;by2=th.y-.17;bz=surface(tb,bx2,by2);assert bz is not None
    place(bowl,bx2,by2,bz)
    # Rest the future shim beside board only; slope/contact solve belongs G5.
    sx=bx+.33;sy=th.y-.10;sz=surface(tb,sx,sy);assert sz is not None
    place(spoon,sx,sy,sz)
    for lab,o,tr in [('board/table',board,tb),('apple/board',apple,bb),('bowl/table',bowl,tb),('spoon/table',spoon,tb)]:check_support(lab,o,tr)
    target=center(apple)+Vector((0,.04,0))
    stations=[(target.x+dx,th.y+dy,0) for dx in (-.12,0,.12) for dy in (.065,.10)]
    arow=select_station(K,target,stations,'R',15)
    eye=H['eye_mid'](K)
    render('apple-interaction-space',(target.x+.68,by-1.05,1.28),(eye+target)/2,target,36)
    bt=center(bowl)+Vector((.02,.105,.018));brow=select_station(K,bt,[(bt.x+dx,th.y+dy,0) for dx in (-.10,0,.10) for dy in (.065,.10)],'R',12)
    eye=H['eye_mid'](K)
    render('apple-bowl-space',(bt.x+.80,by-1.08,1.30),(eye+bt)/2,bt,36)
    report['assets']=[{'name':o.name,'source':'original packed C020', 'dimensions_m':list(bounds(o)[1]-bounds(o)[0])} for o in (table,board,apple,bowl,spoon)]
elif ep=='wrong-mother':
    hide(M,False);hide(K,False)
    # Counter near its front edge, outside sink and stove geometry.
    tops=[o for o in sc.objects if o.type=='MESH' and (o.name=='Top' or o.name.startswith('Top.'))]
    assert tops
    cb=tree(tops);x=-.32;y=1.25;z=surface(cb,x,y);assert z is not None
    place(bowl,x,y,z)
    sx=x-.21;sz=surface(cb,sx,y);assert sz is not None;place(spoon,sx,y,sz)
    check_support('bowl/counter',bowl,cb);check_support('spoon/counter',spoon,cb)
    target=center(spoon)+Vector((0,0,.015))
    mrow=select_station(M,target,[(target.x+dx,.83+dy,0) for dx in (-.12,0,.12) for dy in (0,.08)],'L',6)
    mpos=Vector(mrow['position']);stand(K,(-1.22,.38,0),H['eye_mid'](M))
    me,ke=H['eye_mid'](M),H['eye_mid'](K)
    render('mother-breakfast-space',(mpos.x+1.05,1.13,1.48),(me+center(bowl))/2,me,40,4.5)
    # Reuse actual source-listed CC0 standing frame (not an invented flat
    # picture); re-use the rendered project cast photograph from evidence.
    framepath=src/'assets/standing_picture_frame_01/standing_picture_frame_01.gltf'
    assert framepath.is_file()
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(framepath))
    new=[o for o in bpy.data.objects if o not in before]
    fr=bpy.data.objects.new('StoryFamilyFrame',None);sc.collection.objects.link(fr)
    for o in new:
        if o.parent is None:o.parent=fr
    fa,fb=bounds(fr);fr.scale*=.24/max(fb.x-fa.x,fb.y-fa.y,fb.z-fa.z);upd()
    mats={s.material for o in meshes(fr) for s in o.material_slots if s.material}
    artwork=[m for m in mats if 'artwork' in m.name.lower()]
    if not artwork:
        artwork=[m for m in mats if m.use_nodes and any(n.type=='TEX_IMAGE' and n.image and 'artwork' in n.image.name.lower() for n in m.node_tree.nodes)]
    assert artwork,('Frame artwork material missing', [m.name for m in mats])
    image=bpy.data.images.load(str(photos/'family-1.png'));image.pack()
    replaced=[]
    for m in artwork:
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image and ('artwork' in n.image.name.lower() or 'diff' in n.image.name.lower() or 'base' in n.image.name.lower()):
                if n.image.colorspace_settings.name!='Non-Color':
                    n.image=image;replaced.append(m.name)
    assert replaced,('No artwork diffuse replaced',[m.name for m in artwork])
    # Put evidence on clear dining table, away from red countertop appliance.
    table.scale.z*=1.32;upd();place(table,-.55,-.45,0);tl,th=bounds(table);tb=tree([table])
    fx=-.55;fy=th.y-.18;fz=surface(tb,fx,fy);assert fz is not None
    # Determine the visible artwork face from its evaluated polygon normal,
    # rather than guessing the imported mesh orientation.
    upd();dep=bpy.context.evaluated_depsgraph_get();faces=[]
    for ob in meshes(fr):
        ev=ob.evaluated_get(dep);me=ev.to_mesh()
        try:
            for poly in me.polygons:
                if poly.material_index<len(ob.material_slots) and ob.material_slots[poly.material_index].material in artwork:
                    normal=(ev.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
                    if abs(normal.z)<.80:faces.append((poly.area,normal))
        finally:ev.to_mesh_clear()
    assert faces,'Artwork front missing'
    front=max(faces,key=lambda q:q[0])[1];fr.rotation_euler.z+=math.pi/2-math.atan2(front.y,front.x)
    upd();place(fr,fx,fy,fz)
    check_support('photo frame/table',fr,tb)
    pt=center(fr)+Vector((0,0,.025))
    krow=select_station(K,pt,[(pt.x+dx,th.y+dy,0) for dx in (-.15,-.05,.08) for dy in (.065,.10)],'R',15)
    # Mother has room at the side of the table and can look toward evidence.
    stand(M,(th.x+.18,fy+.20,0),pt,4)
    # Off-axis insert: inspect actual camera→artwork rays and choose clear view.
    candidates=[Vector((pt.x+dx,fy+dy,pt.z+dz)) for dx in (.35,-.35,.50,-.50) for dy in (.36,.52) for dz in (.18,.30)]
    def clear_view(pos):
        direction=pt-pos;distance=direction.length;direction.normalize()
        dep=bpy.context.evaluated_depsgraph_get()
        hit,loc,normal,idx,obj,matrix=sc.ray_cast(dep,pos,direction,distance=distance+.04)
        return bool(hit and (obj==fr or obj in fr.children_recursive))
    clear=[pos for pos in candidates if clear_view(pos)]
    report['checks'].append({'photo_center_ray_clear_candidates':len(clear),'total':len(candidates)})
    assert clear,'No unobstructed photo insert camera'
    render('family-photo-insert',clear[0],pt,pt,50,4)
    # Two-shot from table side, keep actor and framed image in useful space.
    eye=H['eye_mid'](K);me=H['eye_mid'](M)
    render('family-photo-space',(pt.x+.10,fy-1.12,1.48),(eye+me+pt)/3,pt,29,5.6)
    report['assets']=[{'name':o.name,'source':'original packed C020','dimensions_m':list(bounds(o)[1]-bounds(o)[0])} for o in (table,bowl,spoon)]
    report['assets'].append({'name':fr.name,'source':'source polyhaven_assets.txt / standing_picture_frame_01; original CC0 fetcher','photo':'actual Mom/Kid rendered family-1.png from step5 visual artifact, not real-person photo','replaced_artwork':replaced,'dimensions_m':list(bounds(fr)[1]-bounds(fr)[0])})
    report['limitations'].append('Phone, door and latch only needed later; preflight before relevant shots. Source frame orientation/artwork UV and photo readability need visual review.')
else:raise ValueError(ep)
(out/'space.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'space.blend'))
print('GEOMETRY MEASURED; VISUAL REVIEW REQUIRED')
