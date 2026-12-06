"""G3 C023: photo and breakfast layout delta only; source look untouched."""
import bpy,sys,math,json,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src));import doc_pose as D
sc=bpy.context.scene;cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
for arm,body in ((M,MB),(K,KB)):
    arm.animation_data_clear()
    body.data.shape_keys.animation_data_clear()
    for ob in arm.children_recursive:
        if ob.type=='MESH':ob.animation_data_clear();ob.hide_render=False
    for pb in arm.pose.bones:
        for cc in list(pb.constraints):pb.constraints.remove(cc)
        pb.matrix_basis.identity()
    for ob in list(bpy.data.objects):
        if ob.type=='EMPTY' and ob.name.startswith((arm.name+'_IK_',arm.name+'_FR_',arm.name+'_POLE_')):bpy.data.objects.remove(ob,do_unlink=True)
cam.animation_data_clear();cam.data.animation_data_clear();sc.frame_set(1)
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=60)
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    i=orig.index(a);j=orig.index(b,i);exec(compile(orig[i:j],str(src/'kitchen_shots.py'),'exec'),H)
def upd():bpy.context.view_layer.update()
def meshes(root):return [o for o in [root,*root.children_recursive] if o.type=='MESH']
def verts(root):
    upd();dep=bpy.context.evaluated_depsgraph_get();v=[]
    for o in meshes(root):
        e=o.evaluated_get(dep);m=e.to_mesh()
        try:v.extend(e.matrix_world@x.co for x in m.vertices)
        finally:e.to_mesh_clear()
    assert v,root.name
    return v
def bounds(root):
    v=verts(root);return Vector([min(q[i] for q in v) for i in range(3)]),Vector([max(q[i] for q in v) for i in range(3)])
def center(o):
    a,b=bounds(o);return (a+b)/2
def place(o,x,y,z):
    a,b=bounds(o);o.location+=Vector((x-(a.x+b.x)/2,y-(a.y+b.y)/2,z-a.z));upd()
def stand(arm,loc,target,lean=0):
    loc,target=Vector(loc),Vector(target);d=target-loc;yaw=math.degrees(math.atan2(d.x,-d.y))
    for n in set(H['POSE'])|{'spine02'}:
        if arm.pose.bones.get(n):arm.pose.bones[n].matrix_basis.identity()
    H['place_char'](arm,loc,yaw,-.012,1);H['feet_standing'](arm,loc,yaw,1);upd()
    D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw);H['lean'](arm,lean)
    H['set_face'](MB if arm==M else KB,0,'neutral',None,0,0,1);H['key_pose'](arm,1);sc.frame_set(1);upd()
    p=arm.pose.bones
    left=H['wp'](arm,p['upperarm01.L'].head)-H['wp'](arm,p['upperarm01.R'].head);left.z=0;left.normalize()
    forward=left.cross(Vector((0,0,1))).normalized();d.z=0;d.normalize()
    return forward.dot(d)

report={'status':'G3_BREAKFAST_DELTA_UNREVIEWED','source':'C024 packed scene; no new assets, no photo or source light/material changes','views':[]}
bowl=bpy.data.objects['P_wooden_bowl_01'];spoon=bpy.data.objects['P_wooden_spoon'];fr=bpy.data.objects['StoryFamilyFrame'];table=bpy.data.objects['Table']
pt=center(fr)
def cast_clear(pos,target,roots):
    dep=bpy.context.evaluated_depsgraph_get();d=target-pos;dist=d.length;d.normalize()
    hit,loc,normal,idx,obj,matrix=sc.ray_cast(dep,pos,d,distance=dist+.01)
    return bool(not hit or any(obj==r or obj in r.children_recursive for r in roots))
def setcam(pos,tgt,lens,focus,stop):
    H['set_cam'](Vector(pos),Vector(tgt),lens,Vector(focus),1,stop);sc.frame_set(1);upd()
def inside(p):
    q=world_to_camera_view(sc,cam,p);return q.z>0 and .08<q.x<.92 and .08<q.y<.92
def render(name,pos,tgt,lens,focus,stop):
    setcam(pos,tgt,lens,focus,stop)
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100;sc.cycles.samples=16
    sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    report['views'].append({'name':name,'camera':list(pos),'target':list(tgt),'lens':lens,'artwork_visible':cast_clear(Vector(pos),pt,[fr])})

# The prior counter-facing station forces a camera near the window and
# clips the face. Use a diagonal, reachable station instead. Keep the
# original counter and bowl, move only the spoon to a reachable surface.
def mesh_tree(roots):
    upd();dep=bpy.context.evaluated_depsgraph_get();v=[];faces=[]
    for o in roots:
        e=o.evaluated_get(dep);m=e.to_mesh()
        try:
            k=len(v);v.extend(e.matrix_world@x.co for x in m.vertices)
            faces.extend(tuple(k+i for i in p.vertices) for p in m.polygons)
        finally:e.to_mesh_clear()
    return BVHTree.FromPolygons(v,faces)
def z_at(tree,x,y):
    q,_,_,_=tree.ray_cast(Vector((x,y,2.3)),Vector((0,0,-1)),4)
    return None if q is None else q.z
tops=[o for o in sc.objects if o.type=='MESH' and (o.name=='Top' or o.name.startswith('Top.'))]
assert tops
counter=mesh_tree(tops);floor=mesh_tree(meshes(bpy.data.objects['Floor']))
bc=center(bowl)
# Keep a real support and a small gap from the bowl. Candidate stations
# measured with source arm bones, not requested yaw alone.
stations=[]
for sx,sy in [(-.52,1.15),(-.56,1.20),(-.58,1.25),(-.48,1.14)]:
    z=z_at(counter,sx,sy)
    if z is None or abs(z-.92)>.035:continue
    place(spoon,sx,sy,z)
    st=center(spoon)+Vector((0,0,.015))
    for mx in (-1.02,-.91,-.82,-.74):
        for my in (.83,.91,.97):
            pos=Vector((mx,my,0));gz=z_at(floor,mx,my)
            if gz is None:continue
            dot=stand(M,pos,st,6)
            P=M.pose.bones;wp=lambda p:H['wp'](M,p)
            sh=wp(P['upperarm01.L'].head)
            length=sum((wp(P[n+'.L'].tail)-wp(P[n+'.L'].head)).length for n in ('upperarm01','upperarm02','lowerarm01','lowerarm02'))
            margin=length-(st-sh).length
            fwd=st-pos;fwd.z=0;fwd.normalize()
            if dot>.8 and margin>.005 and fwd.x>.45:
                stations.append((margin,tuple(pos),(sx,sy,z),tuple(st),dot))
report['candidate_stations']=len(stations)
assert stations,'No reachable diagonal left-hand station; do not approve'
# Test strongest reach margins without rendering every candidate.
sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100;sc.cycles.samples=16
options=[]
for margin,mp,sxyz,st,dot in sorted(stations,reverse=True)[:10]:
    place(spoon,*sxyz);stand(M,mp,st,6)
    # Boy stays in actual kitchen, outside foreground camera corridor.
    stand(K,(-1.30,.32,0),H['eye_mid'](M))
    me=H['eye_mid'](M);bc=center(bowl);sp=center(spoon)
    fwd=Vector(st)-Vector(mp);fwd.z=0;fwd.normalize()
    # Camera in free aisle and to the front-side of the diagonal actor.
    for cx in (.15,.40,.65,.85,1.05):
        for cy in (.15,.40,.65,.82,.99):
            for cz in (1.38,1.52,1.65):
                pos=Vector((cx,cy,cz));side=pos-me;side.z=0
                if side.length<.85:continue
                fd=fwd.dot(side.normalized())
                if fd<.20:continue
                if not all(cast_clear(pos,q,[root]) for q,root in [(me,M),(bc,bowl),(sp,spoon)]):continue
                for lens in (30,35,40):
                    target=me.lerp((bc+sp)/2,.50)
                    setcam(pos,target,lens,me,5.0)
                    if not all(inside(q) for q in (me+Vector((0,0,.10)),me-Vector((0,0,.25)),bc,sp)):continue
                    # Prefer natural front-side angle, adequate framing and
                    # reach; not nearest camera or a forced full frontal shot.
                    score=fd+.75*margin-.12*abs(side.length-1.30)
                    options.append((score,margin,mp,sxyz,st,dot,tuple(pos),tuple(target),lens,fd))
report['camera_options']=len(options)
assert options,'No clear diagonal face + bowl + spoon camera; remain G3'
options.sort(reverse=True)
best=options[0]
def apply(row):
    _,margin,mp,sxyz,st,dot,pos,target,lens,fd=row
    place(spoon,*sxyz);stand(M,mp,st,6);stand(K,(-1.30,.32,0),H['eye_mid'](M))
    return {'station':list(mp),'spoon':list(sxyz),'left_reach_margin_m':margin,'forward_dot':dot,'camera_face_dot':fd,'camera':list(pos),'target':list(target),'lens':lens}
report['selected']=apply(best)
render('breakfast-diagonal',best[6],best[7],best[8],H['eye_mid'](M),5.0)
# Save primary candidate as its own scene, keep C024 photo staging separately.
bpy.ops.wm.save_as_mainfile(filepath=str(out/'space.blend'))
alt=next((q for q in options if (Vector(q[6])-Vector(best[6])).length>.30 and q[9]>.20),None)
if alt:
    report['alternative']=apply(alt)
    render('breakfast-alternate',alt[6],alt[7],alt[8],H['eye_mid'](M),5.0)
report['limitations']=['G3 stills only; actual spoon grasp and eating animation deferred to G5/G6.','Use C024 separate photo scene for photos. Later phone/door/lock require preflight.','A camera-ray clearance and arm-length margin do not certify grip or full-frame quality.']
(out/'space-delta.json').write_text(json.dumps(report,indent=2))
