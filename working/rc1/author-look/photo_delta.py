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
report={'status':'G3_DELTA_UNREVIEWED','source':'C022 wrong-mother packed scene; no asset download; original materials/lights except photo glazing only','views':[]}
fr=bpy.data.objects['StoryFamilyFrame'];table=bpy.data.objects['Table'];bowl=bpy.data.objects['P_wooden_bowl_01'];spoon=bpy.data.objects['P_wooden_spoon']
mats={s.material for o in meshes(fr) for s in o.material_slots if s.material}
art=[m for m in mats if 'artwork' in m.name.lower()]
assert art
# Inspect frame-local surfaces, preserve model and real cast photo. Replace
# only the photo print BSDF with matte paper, and disable the separate glass
# slot if present. No changes to other scene materials.
changed=[]
for m in art:
    nt=m.node_tree
    tx=next((n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'family-1' in n.image.name),None)
    assert tx,'Cast image not found'
    img=tx.image
    nt.nodes.clear()
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img
    bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.inputs['Roughness'].default_value=.85
    bs.inputs['Metallic'].default_value=0
    bs.inputs['Specular IOR Level'].default_value=.15
    nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    output=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(bs.outputs['BSDF'],output.inputs['Surface'])
    changed.append(m.name)
for m in mats:
    if 'glass' in m.name.lower():
        nt=m.node_tree;nt.nodes.clear()
        bs=nt.nodes.new('ShaderNodeBsdfTransparent');output=nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(bs.outputs[0],output.inputs['Surface']);changed.append(m.name)
report['photo_only_material_delta']=changed
report['frame_materials']=[m.name for m in mats]
# Use area-weighted outward normal of artwork surface; use actual surface
# center (not bounding box center) for visibility checks.
def artwork():
    upd();dep=bpy.context.evaluated_depsgraph_get();rows=[]
    for ob in meshes(fr):
        ev=ob.evaluated_get(dep);me=ev.to_mesh()
        try:
            for poly in me.polygons:
                if poly.material_index<len(ob.material_slots) and ob.material_slots[poly.material_index].material in art:
                    normal=(ev.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
                    if abs(normal.z)<.85:rows.append((poly.area,ev.matrix_world@poly.center,normal,ob.name))
        finally:ev.to_mesh_clear()
    assert rows
    largest=max(rows,key=lambda x:x[0]);n=largest[2]
    same=[q for q in rows if q[2].dot(n)>.9]
    pt=sum((q[1]*q[0] for q in same),Vector())/sum(q[0] for q in same)
    return pt,n
# Orient front diagonally toward boy and camera, rather than edge-on.
pt,n=artwork();wanted=Vector((.65,.76,0))
fr.rotation_euler.z+=math.atan2(wanted.y,wanted.x)-math.atan2(n.y,n.x);upd()
a,b=bounds(fr);tl,th=bounds(table)
# Preserve the previous measured table support height; ensure the model's
# base remains at the original resting surface.
place(fr,-.55,-.27,a.z)
pt,n=artwork();report['artwork_center']=list(pt);report['artwork_normal']=list(n)
# Camera candidates on the actual FRONT of the print. Avoid camera through
# either actor: both stay physically present for all candidate views.
Kpos=Vector((-.83,.055,0));Mpos=Vector((.22,.03,0))
report['photo_facing']=[stand(K,Kpos,pt,12),stand(M,Mpos,pt,4)]
ke,me=H['eye_mid'](K),H['eye_mid'](M)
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
# Front insert must be physically clear, front-facing, and include the
# print; use deterministic candidates, not single guessed coordinate.
tangent=Vector((-n.y,n.x,0)).normalized();forward=Vector((n.x,n.y,0)).normalized()
candidates=[]
for distance in (.40,.52,.65):
    for side in (0,.16,-.16,.26,-.26):
        for dz in (.10,.21):
            pos=pt+forward*distance+tangent*side+Vector((0,0,dz))
            if cast_clear(pos,pt,[fr]) and (pos-pt).normalized().dot(n)>.55:
                setcam(pos,pt,45,pt,4)
                corners=[pt+tangent*x+Vector((0,0,z)) for x in (-.07,.07) for z in (-.09,.09)]
                if all(inside(q) for q in corners):candidates.append(pos)
assert candidates,'No visible front photo insert'
render('photo-insert',candidates[0],pt,45,pt,4)
# Do not force all three subjects into one shot. In a vertical frame the
# front-facing photograph and people looking at it naturally face opposite
# directions. Preserve the real spatial relationship; show a side two-shot
# and a separate front insert, as in the original director's coverage.
# Candidate layout prioritizes visible faces and frame position; the frame
# may show its side/back here, its content must read in the insert above.
wide=[]
for pos in [Vector((x,y,z)) for x in (-1.75,-1.35,-1.0,-.15,.35,.80,1.25) for y in (-1.55,-1.15,-.75,.40,.75,1.05) for z in (1.25,1.55,1.8)]:
    target=(pt+ke+me)/3
    for lens in (24,28,32):
        setcam(pos,target,lens,pt,5.6)
        if not all(inside(q) for q in (pt,ke,me)):continue
        clear=[cast_clear(pos,p,roots) for p,roots in [(pt,[fr]),(ke,[K]),(me,[M])]]
        if not all(clear):continue
        front=[]
        for arm,eye in ((K,ke),(M,me)):
            p=arm.pose.bones
            left=H['wp'](arm,p['upperarm01.L'].head)-H['wp'](arm,p['upperarm01.R'].head);left.z=0;left.normalize()
            fwd=left.cross(Vector((0,0,1))).normalized()
            d=pos-eye;d.z=0;d.normalize()
            front.append(fwd.dot(d))
        wide.append((min(front)+.25*sum(front),pos,target,lens,front))
report['photo_layout_candidates']=len(wide)
if wide:
    score,pos,tgt,lens,front=max(wide,key=lambda q:q[0])
    report['photo_layout_face_dots']=front
    render('photo-layout',pos,tgt,lens,pt,5.6)
else:
    # Keep the failed condition explicit and produce a diagnostic view,
    # not a fake pass or a skipped review.
    report['photo_layout_blocker']='No jointly visible two-shot; diagnostic side view only'
    pos=Vector((.85,-1.20,1.55));render('photo-layout-diagnostic',pos,(pt+ke+me)/3,26,pt,5.6)
# Breakfast space: keep source support and existing measured mother station.
# The counter-facing actor needs a three-quarter side angle, not an angle
# through the counter or the boy. Candidate rays verify face and bowl.
target=center(spoon)+Vector((0,0,.015))
report['breakfast_facing']=stand(M,(-.53,.91,0),target,6)
stand(K,(-1.22,.38,0),H['eye_mid'](M))
me=H['eye_mid'](M);bc=center(bowl);ke=H['eye_mid'](K)
views=[]
for x in (-1.45,-1.20,-1.0,.20,.45,.65):
    for y in (.35,.65,.95,1.10):
        pos=Vector((x,y,1.52));tgt=(me+bc)/2
        for lens in (35,40):
            setcam(pos,tgt,lens,me,4.5)
            if all(inside(q) for q in (me,bc)) and cast_clear(pos,me,[M]) and cast_clear(pos,bc,[bowl]):
                # Prefer camera on the actual face side.
                p=M.pose.bones
                left=H['wp'](M,p['upperarm01.L'].head)-H['wp'](M,p['upperarm01.R'].head);left.z=0;left.normalize()
                fwd=left.cross(Vector((0,0,1))).normalized()
                side=(pos-me);side.z=0;side.normalize()
                views.append((fwd.dot(side),pos,tgt,lens))
report['breakfast_candidates']=len(views)
if views:
    score,pos,tgt,lens=max(views,key=lambda q:q[0])
    report['breakfast_face_dot']=score
    render('breakfast-layout',pos,tgt,lens,me,4.5)
else:
    report['breakfast_blocker']='No clear face and bowl view; diagnostic side only'
    render('breakfast-layout-diagnostic',Vector((.45,.65,1.52)),(me+bc)/2,35,me,4.5)
report['limitations']=['Static spatial tests only; actual spoon-mouth grip, walking, holding/pointing photo and horror animation remain G5/G6.','No later phone/door/lock preflight yet.']
(out/'space-delta.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'space.blend'))
