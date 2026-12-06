"""Step 3 only: source look and asset staging; not shot animation or approved preview."""
import bpy,sys,math,json,random
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
src,out,ep=sys.argv[sys.argv.index('--')+1:]
src=Path(src);out=Path(out);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src));import doc_pose as D
sc=bpy.context.scene;sc.frame_set(1)
cam=bpy.data.objects['Cam'];sc.camera=cam
M,K=[bpy.data.objects[n+'_rig'] for n in ('Mom','Kid')]
MB,KB=[bpy.data.objects[n+'_body'] for n in ('Mom','Kid')]
for ob in (M,K,cam):ob.animation_data_clear();ob.rotation_mode='XYZ'
cam.data.animation_data_clear()
for body in (MB,KB):body.data.shape_keys.animation_data_clear()
H=dict(bpy=bpy,math=math,random=random,Vector=Vector,Matrix=Matrix,D=D,X=D.X,Y=D.Y,Z=D.Z,sc=sc,cam=cam,cd=cam.data,MOM=M,KID=K,MOMB=MB,KIDB=KB,FPS=30,DUR=60)
orig=(src/'kitchen_shots.py').read_text()
for a,b in [('def smooth(', '# ---------------------------------------------------------------- voice loudness'),('def sym(', '# brighter, natural teeth'),('EXKEYS = ', 'TEARS = '),('RIG_OF.update(', 'def sit_kid('),('POSE = ', '# ---------------------------------------------------------------- props'),('def set_cam(', '# ---------------------------------------------------------------- per-frame bake')]:
    i=orig.index(a);j=orig.index(b,i);exec(compile(orig[i:j],str(src/'kitchen_shots.py'),'exec'),H)
def bounds(root):
    H['upd']();d=bpy.context.evaluated_depsgraph_get();p=[]
    for ob in [root,*root.children_recursive]:
        if ob.type=='MESH':
            e=ob.evaluated_get(d);p.extend(e.matrix_world@Vector(v) for v in e.bound_box)
    assert p,root.name
    return Vector([min(v[i] for v in p) for i in range(3)]),Vector([max(v[i] for v in p) for i in range(3)])
def place(ob,x,y,z):
    a,b=bounds(ob);ob.location+=Vector((x-(a.x+b.x)/2,y-(a.y+b.y)/2,z-a.z));H['upd']()
def size(ob,span):
    a,b=bounds(ob);ob.scale*=span/max(b.x-a.x,b.y-a.y,b.z-a.z);H['upd']()
def delete(name):
    ob=bpy.data.objects.get(name)
    if ob:
        names=[x.name for x in ob.children_recursive][::-1]+[name]
        for n in names:
            x=bpy.data.objects.get(n)
            if x:bpy.data.objects.remove(x,do_unlink=True)
def stand(arm,loc,yaw,face):
    for n in set(H['POSE'])|{'spine02'}:
        pb=arm.pose.bones.get(n)
        if pb:pb.matrix_basis.identity()
    H['place_char'](arm,Vector(loc),yaw,-.012,1)
    H['feet_standing'](arm,Vector(loc),yaw,1)
    H['upd']();D.relaxed_hands(arm);D.pose_arms(arm,yaw_deg=yaw)
    H['set_face'](MB if arm==M else KB,0,face,None,0,0,1)
    H['key_pose'](arm,1);H['upd']()
def hide(arm):
    for o in arm.children_recursive:
        if o.type=='MESH':o.hide_render=True
def shot(name,pos,tgt,focus,lens,stop):
    H['set_cam'](Vector(pos),Vector(tgt),lens,Vector(focus),1,stop)
    H['upd']()
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.cycles.samples=16
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    return {'name':name,'camera':list(pos),'target':list(tgt),'lens':lens,'fstop':stop}
# Keep source architecture, materials, lights, color management. Only remove
# known story-specific props or directly conflicting foreground furniture.
for n in ('Backpack','OnionWhole','OnionSpare','Knife'):
    delete(n)
table=bpy.data.objects['Table'];board=bpy.data.objects['Board']
apple=bpy.data.objects['P_food_apple_01.001'] if bpy.data.objects.get('P_food_apple_01.001') else bpy.data.objects['P_food_apple_01']
bowl=bpy.data.objects['P_wooden_bowl_01'];spoon=bpy.data.objects['P_wooden_spoon']
# Existing background set dressing stays on the original worktop. Clear
# original dining food where it conflicts with story table/foreground.
for ob in list(bpy.data.objects):
    if ob.parent is None and ob.type=='EMPTY' and ob.name.startswith(('P_bananas','P_carrot_cake','P_croissant','P_food_pears_asian_01','P_hamburger_buns')):
        delete(ob.name)
delete('ChairFront')
# Remove source lemons only in the dining foreground; keep counter dressing.
for n in [o.name for o in bpy.data.objects if o.parent is None and o.name.startswith('P_lemon')]:
    ob=bpy.data.objects.get(n)
    if ob:
        a,b=bounds(ob)
        if (a.y+b.y)/2<.50:delete(n)
shots=[];roots={}
if ep=='apple':
    # Preserve original child-scaled table; use a front-facing camera with
    # real kitchen depth instead of staring into the empty front wall.
    place(table,-.55,-.45,0)
    tl,th=bounds(table);top=th.z
    # The rear chairs would collide with the boy, not necessary in this layout.
    delete('ChairBack1');delete('ChairBack2')
    board.rotation_euler=(0,0,0);H['upd']()
    a,b=bounds(board)
    if b.y-a.y>b.x-a.x:board.rotation_euler.z=math.pi/2;H['upd']()
    size(board,.60);place(board,-.58,-.44,top)
    a,b=bounds(board);boardtop=b.z
    size(apple,.085);place(apple,-.70,-.44,boardtop)
    size(bowl,.25);place(bowl,-.19,-.57,top)
    size(spoon,.22);place(spoon,-.34,-.44,top)
    hide(M)
    stand(K,(-.55,th.y+.16,0),0,'shock')
    eye=H['eye_mid'](K)
    H['head_turn'](K,0,8);H['key_pose'](K,1);H['upd']()
    # Level board for material/layout test only; actual shim tilt and grip
    # must be solved in later blocking. Avoid treating this as a story frame.
    shots.append(shot('apple-layout',(.38,-1.95,1.26),(-.55,-.25,.83),eye,32,5.6))
    a,b=bounds(apple);ac=(a+b)/2
    shots.append(shot('apple-insert',(-.24,-1.12,.95),ac+Vector((.10,0,0)),ac,48,4.0))
    roots={'table':table,'board':board,'apple':apple,'bowl':bowl,'spoon':spoon}
elif ep=='wrong-mother':
    # Use actual original countertop height. Mother side-on beside breakfast,
    # son faces her across open space, camera sees cabinetry/window depth.
    delete('Board');delete(apple.name)
    size(bowl,.21);place(bowl,-.66,1.27,.92)
    size(spoon,.18);place(spoon,-.41,1.26,.92)
    delete('ChairBack1');delete('ChairBack2')
    stand(M,(-.90,.75,0),55,'neutral')
    stand(K,(.24,.30,0),-110,'neutral')
    me=H['eye_mid'](M);ke=H['eye_mid'](K)
    # Stage assets and normal-day look; no unverified hand contact here.
    shots.append(shot('mother-breakfast',(.46,-1.55,1.44),(-.38,.70,1.08),me,32,4.5))
    shots.append(shot('mother-face',(.30,-.05,1.48),me-Vector((0,0,.07)),me,55,2.8))
    roots={'bowl':bowl,'spoon':spoon}
else:raise ValueError(ep)
def meta(o):
    a,b=bounds(o)
    return {'root':o.name,'bounds':[list(a),list(b)],'dimensions_m':list(b-a),'materials':sorted({s.material.name for x in [o,*o.children_recursive] if x.type=='MESH' for s in x.material_slots if s.material})}
bg=sc.world.node_tree.nodes.get('Background')
report={'episode':ep,'status':'STAGING_ONLY_VISUAL_REVIEW_REQUIRED','author_light_and_materials_preserved':True,'assets':{n:meta(o) for n,o in roots.items()},'lights':[{'name':o.name,'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color),'location':list(o.location)} for o in sc.objects if o.type=='LIGHT'],'world_strength':bg.inputs['Strength'].default_value if bg else None,'view_transform':sc.view_settings.view_transform,'exposure':sc.view_settings.exposure,'shots':shots,'limitations':['Not narrative frames; static poses, level board and unheld breakfast spoon intentionally do not certify contact or physics.','No new shader or engine, no CCTV pose or final look approval.','Missing later-story photo frame/phone/door assets still to assess before their shots.']}
(out/'look.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'look.blend'))
