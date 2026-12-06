"""Working-only asset staging for the 60-second story. No character animation approval."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from remove_story_props import remove_unneeded_backpack
sc=bpy.context.scene
remove_unneeded_backpack()
def mesh_bounds(root):
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get();p=[]
    for ob in [root,*root.children_recursive]:
        if ob.type!='MESH':continue
        e=ob.evaluated_get(dep);m=e.to_mesh()
        try:p.extend(e.matrix_world@v.co for v in m.vertices)
        finally:e.to_mesh_clear()
    if not p:raise ValueError('No geometry '+root.name)
    return Vector([min(v[i] for v in p) for i in range(3)]),Vector([max(v[i] for v in p) for i in range(3)])
def move_bottom_center(ob,x,y,z):
    a,b=mesh_bounds(ob)
    ob.location+=Vector((x-(a.x+b.x)/2,y-(a.y+b.y)/2,z-a.z))
    bpy.context.view_layer.update()
def remove_tree(root):
    for ob in list(root.children_recursive)[::-1]:bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.objects.remove(root,do_unlink=True)
table=bpy.data.objects['Table'];board=bpy.data.objects['Board'];spoon=bpy.data.objects['P_wooden_spoon']
apples=[o for o in bpy.data.objects if o.type=='EMPTY' and o.name.startswith('P_food_apple_01')]
bowls=[o for o in bpy.data.objects if o.type=='EMPTY' and o.name.startswith('P_wooden_bowl_01')]
assert apples and bowls, 'Expected original Poly Haven roots'
apple=apples[-1];bowl=bowls[0]
apple.name='StoryApple';bowl.name='StoryBowl';board.name='StoryBoard';spoon.name='StorySpoon'
# Clear unnecessary foreground props and move chairs out of the action area,
# without changing original engine/library files.
# Collect names before deleting any hierarchy; never dereference removed RNA.
names=[ob.name for ob in bpy.data.objects if ob.type=='EMPTY' and ob.parent is None and ob.name.startswith(('P_bananas','P_carrot_cake','P_croissant','P_food_pears_asian_01','P_hamburger_buns','OnionWhole','OnionSpare','Knife','P_food_apple_01','P_wooden_bowl_01'))]
for name in names+['ChairFront','ChairBack1','ChairBack2']:
    ob=bpy.data.objects.get(name)
    if ob is not None:remove_tree(ob)
# Place table centrally for clear actor access and camera paths.
move_bottom_center(table,0,-.35,0)
lo,hi=mesh_bounds(table);top=hi.z
board.rotation_euler=(0,0,0)
a,b=mesh_bounds(board)
if b.y-a.y>b.x-a.x:board.rotation_euler.z=math.pi/2
a,b=mesh_bounds(board);scale=min(.92/(b.x-a.x),.46/(b.y-a.y))
board.scale*=scale
move_bottom_center(board,0,-.35,top+.014)
bl,bh=mesh_bounds(board)
assert bh.x-bl.x>=.55 and bh.y-bl.y>=.22,'Board insufficient usable area'
# Spoon serves as a physical shim under the raised board end.
spoon.rotation_euler=(0,0,math.pi/2)
move_bottom_center(spoon,bh.x-.085,-.35,top)
sl,sh=mesh_bounds(spoon)
height=sh.z-top
angle=math.atan2(max(.014,height),bh.x-bl.x)
# Stage level first; animation will pivot the board about its lower edge.
move_bottom_center(apple,bh.x-.14,-.35,bh.z)
al,ah=mesh_bounds(apple);r=max(ah.x-al.x,ah.y-al.y)/2
assert 0.015<r<.10
move_bottom_center(bowl,bl.x-.16,-.35,top)
# Keep actor staging physically outside table bounds, no sitting/crawl.
kid=bpy.data.objects['Kid_rig'];mom=bpy.data.objects['Mom_rig']
kid.location=(lo.x-.30,-.35,0);kid.rotation_euler.z=math.pi/2
mom.location=(.15,lo.y-.32,0);mom.rotation_euler.z=math.pi
sc.camera=bpy.data.objects['Cam'];cam=sc.camera
sc.frame_set(1)
sc.render.resolution_x=360;sc.render.resolution_y=640;sc.render.resolution_percentage=100
if sc.render.engine=='CYCLES':sc.cycles.samples=16
report={'status':'GEOMETRY_STAGING_ONLY','assets':{'apple':apple.name,'board':board.name,'bowl':bowl.name,'spoon':spoon.name},'source':'Original Poly Haven models from frozen RC1 kitchen','table_bounds':[list(lo),list(hi)],'table_top_z':top,'board_bounds':[list(bl),list(bh)],'apple_radius_proxy':r,'spoon_bounds':[list(sl),list(sh)],'shim_angle_rad':angle,'kid_location':list(kid.location),'mom_location':list(mom.location),'removed_story_prop':'Backpack','warning':'Board level in baseline; actual pivot/surface, rolling contact, prop grip, actor pose and shot QA not yet verified'}
for name,pos,target,lens in [('wide',(1.75,-1.9,1.5),(0,-.35,.9),29),('board',(0,-1.42,1.06),(0,-.35,top+.1),42),('shim',(1.05,-1.14,.78),(.25,-.35,top+.03),48)]:
    cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;cam.data.dof.use_dof=False
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'staged.blend'))
(out/'geometry.json').write_text(json.dumps(report,indent=2))
print('ASSET STAGING MACHINE PASS; actual visual review required')
