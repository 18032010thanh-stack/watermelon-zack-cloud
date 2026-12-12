"""Export an editable native Blender library from the same EP02 procedural motion solver."""
import bpy,math,sys,os,json,argparse
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from core.geometry import Batch,Lane,capsule_pts,rgb,mix
from core.rig import solve,validate
from core.industrial import steel_tile,rail_platform,bridge,control_box,door,crate,ladder,wheel,hazard_stripe
from ep02.story import TRACKS,state
from ep02.pose import pose_at
from ep02.visual_props import pallet,motor,rope,saw,mounted_junction,steel_rod
def xyz(p,z=0):return Vector((p[0],p[1],z))
def pairs(p):
    d={'Root':(p['hip'],(p['hip'][0],p['hip'][1]+25)),'Torso':(p['hip'],p['shoulder']),'Head':(p['shoulder'],p['head'])}
    for k,short in [('arms','Arm'),('legs','Leg')]:
        for j,side in enumerate(('Near','Far')):
            a,b,c=p[k][j];d[side+short+'Upper']=(a,b);d[side+short+'Lower']=(b,c)
    return d
PARENT={'Root':None,'Torso':'Root','Head':'Torso','NearArmUpper':'Torso','NearArmLower':'NearArmUpper','FarArmUpper':'Torso','FarArmLower':'FarArmUpper','NearLegUpper':'Root','NearLegLower':'NearLegUpper','FarLegUpper':'Root','FarLegLower':'FarLegUpper'}
ORDER=list(PARENT)
REST=solve({'x':0,'elev':0,'mode':'wait','travel':0,'facing':1,'u':0})
REST_PAIRS=pairs(REST)
def material(c):
    name='Kay_'+c[1:];m=bpy.data.materials.get(name)
    if not m:m=bpy.data.materials.new(name);m.diffuse_color=rgb(c)
    return m
def collection(name,linked=True):
    c=bpy.data.collections.new(name);c.use_fake_user=True
    if linked:bpy.context.scene.collection.children.link(c)
    try:c.asset_mark()
    except Exception:pass
    return c
def attach_skin(rig,col,name,base,outline):
    verts=[];faces=[];bone_ids=[];face_cols=[]
    back=mix(base,'#11151A',.34)
    def poly(points,bone,color,z):
        idx=len(verts);verts.extend((x,y,z) for x,y in points);faces.append(tuple(range(idx,len(verts))));bone_ids.extend([bone]*len(points));face_cols.append(color)
    def segment(bone,c,z):
        a,b=REST_PAIRS[bone]
        if outline:
            poly(capsule_pts(a,b,12,12),bone,c,z);poly(capsule_pts(a,b,6.4,12),bone,'#080A0D',z+.1)
        else:poly(capsule_pts(a,b,8.5,12),bone,c,z)
    for bone in ('FarLegUpper','FarLegLower','FarArmUpper','FarArmLower'):segment(bone,back,1)
    for bone in ('Torso','NearLegUpper','NearLegLower','NearArmUpper','NearArmLower'):segment(bone,base,2)
    x,y=REST['head']
    for rad,c,z in ([(20,base,3),(17,'#080A0D',3.1)] if outline else [(20,base,3)]):
        poly([(x+rad*math.cos(j*math.tau/64),y+rad*math.sin(j*math.tau/64)) for j in range(64)],'Head',c,z)
    m=bpy.data.meshes.new(name+'_Mesh');m.from_pydata(verts,[],faces);m.update()
    ob=bpy.data.objects.new(name+'_Skin',m);col.objects.link(ob);ob.parent=rig
    colors=list(dict.fromkeys(face_cols))
    for c in colors:m.materials.append(material(c))
    for p,c in zip(m.polygons,face_cols):p.material_index=colors.index(c)
    for bone in ORDER:
        g=ob.vertex_groups.new(name=bone);ids=[i for i,n in enumerate(bone_ids) if n==bone]
        if ids:g.add(ids,1,'REPLACE')
    mod=ob.modifiers.new('Articulated deformation','ARMATURE');mod.object=rig
    return ob
def create_rig(name,color,outline=False):
    c=collection(name);a=bpy.data.armatures.new(name+'_Skeleton');rig=bpy.data.objects.new(name+'_Rig',a);c.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for n in ORDER:
        b=a.edit_bones.new(n);p,q=REST_PAIRS[n];b.head=xyz(p);b.tail=xyz(q);b.roll=0
        if PARENT[n]:b.parent=a.edit_bones[PARENT[n]]
        b.use_connect=False
        if n=='Root':b.use_deform=False
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.show_in_front=True;a.display_type='STICK'
    for b in rig.pose.bones:b.rotation_mode='QUATERNION'
    skin=attach_skin(rig,c,name,color,outline)
    rig['joint_lengths_px']='torso79; headOffset26; headDiameter40; arms44/43; legs48/48'
    rig['motion_source']='core/rig.py and ep02/pose.py; new rig, not the original author rig'
    return c,rig,skin
def target_matrices(rig,p,origin):
    ps=pairs(p);mats={}
    for n in ORDER:
        a,b=ps[n];r,s=REST_PAIRS[n]
        A=math.atan2(b[1]-a[1],b[0]-a[0]);B=math.atan2(s[1]-r[1],s[0]-r[0])
        head=Vector((a[0]-origin[0],a[1]-origin[1],0))
        rest=rig.data.bones[n].matrix_local
        mats[n]=Matrix.Translation(head)@Matrix.Rotation(A-B,4,'Z')@rest.to_3x3().to_4x4()
    return mats
def apply_pose(rig,p,origin,frame=None):
    mats=target_matrices(rig,p,origin)
    for n in ORDER:
        bone=rig.pose.bones[n];B=rig.data.bones[n].matrix_local;par=PARENT[n]
        basis=B.inverted()@mats[n] if par is None else B.inverted()@rig.data.bones[par].matrix_local@mats[par].inverted()@mats[n]
        loc,rot,scale=basis.decompose()
        bone.location=loc;bone.rotation_quaternion=rot;bone.scale=(1,1,1)
        if frame is not None:
            bone.keyframe_insert(data_path='location',frame=frame,group=n)
            bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
    return mats
def check_pose(rig,mats):
    bpy.context.view_layer.update()
    err=max((rig.pose.bones[n].head-mats[n].translation).length for n in ORDER)
    assert err<.025,err
    return err
def bake_actions(rig):
    selections={}
    for i,track in enumerate(TRACKS):
        for a,b in zip(track,track[1:]):
            mode=a[3]
            if mode not in selections and mode!='exit':selections[mode]=(i,a[0],b[0])
    actions=[];max_error=0
    for mode,(i,a,b) in selections.items():
        rig.animation_data_clear()
        end=min(b-.018,a+2.8) if mode in ('run','sprint','walk','limp','balance') else b-.018
        steps=max(2,round((end-a)*30)+1);first=state(i,a);origin=(first['x'],first['elev'])
        for j in range(steps):
            t=a+(end-a)*j/(steps-1);p=pose_at(i,t)
            bpy.context.scene.frame_set(1+j*2)
            mats=apply_pose(rig,p,origin,1+j*2)
            if j==0 or j==steps-1:max_error=max(max_error,check_pose(rig,mats))
        action=rig.animation_data.action;action.name='KAY_'+mode.upper();action.use_fake_user=True
        try:action.asset_mark()
        except Exception:pass
        action['description']='EP02-derived procedural authored '+mode+' action; original motion, 30Hz baked keys at 60fps scene'
        action['source_lane']=i;action['duration_seconds']=end-a
        actions.append({'name':action.name,'source_lane':i,'source_range':[a,end],'keys':steps,'frame_range':list(action.frame_range)})
    rig.animation_data_clear();apply_pose(rig,REST,(0,0))
    return actions,max_error
class WorldLane(Lane):
    def __init__(self,b):self.b=b;self.box=None;self.scale=1
    def xy(self,p):return p[0],1920-p[1]
    def visible(self,*args):return True
def export_asset(name,fn,pos):
    c=collection(name,False);b=Batch();l=WorldLane(b);fn(l)
    for color,(verts,faces) in b.data.items():
        m=bpy.data.meshes.new(name+color[1:]);m.from_pydata([(x-(2790 if 'Bridge_375' in name else 1470 if 'Saw_86' in name else 0),y,z) for x,y,z in verts],[],faces);m.update();ob=bpy.data.objects.new(name+'_'+color[1:],m);ob.color=rgb(color);m.materials.append(material(color));c.objects.link(ob)
    ob=bpy.data.objects.new(name+'_Showcase',None);ob.instance_type='COLLECTION';ob.instance_collection=c;ob.location=pos;bpy.context.scene.collection.objects.link(ob)
    return {'name':name,'parts':len(c.objects),'polygons':b.shapes}
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.fps=60;s.frame_end=2508;s.unit_settings.system='NONE'
    variants=[('MADNESS','#FFFFFF',False),('INSANITY','#FFFFFF',True),('OBSESSION','#DA1452',False),('OBSESSION_OUTLINE','#DA1452',True),('DISCIPLINE','#3F7FE9',False),('MOTIVATION','#F6C93A',False)]
    rigs=[];actions=[];err=0
    for j,(name,col,outline) in enumerate(variants):
        c,rig,skin=create_rig('KAY_'+name,col,outline)
        if j==0:actions,err=bake_actions(rig)
        rig.location=(j*220,0,0);rigs.append({'collection':c.name,'rig':rig.name,'bones':len(rig.data.bones),'skin':skin.name,'outline':outline})
    specs=[('Deck_100',lambda l:steel_tile(l,0,100,-100,0),(0,-220,0)),('Deck_Falling',lambda l:steel_tile(l,0,100,.3,0),(180,-220,0)),('Ladder_170',lambda l:ladder(l,0,0,170),(380,-420,0)),('Crate',lambda l:crate(l,0,0),(520,-220,0)),('Exit_Door',lambda l:door(l,0,0),(690,-420,0)),('Control_Box',lambda l:control_box(l,0,0),(890,-220,0)),('Pulley',lambda l:wheel(l,0,0,23),(1080,-220,0)),('Service_Platform',lambda l:rail_platform(l,0,0,160),(0,-500,0)),('Bridge_375',lambda l:bridge(l,0,True,True),(350,-520,0))]
    specs += [('Pallet_Wood',lambda l:pallet(l,0,100),(30,-670,0)),
              ('Motor_Painted',lambda l:motor(l,0,114),(220,-670,0)),
              ('Rope_Braided',lambda l:rope(l,(0,140),(122,20),8,10),(440,-800,0)),
              ('Saw_86',lambda l:saw(l,0),(680,-710,0)),
              ('Junction_Mounted',lambda l:mounted_junction(l,0,0),(880,-770,0)),
              ('Steel_Rod',lambda l:steel_rod(l,(0,0),(145,95),12),(1020,-700,0))]
    assets=[export_asset('KAY_'+name,fn,pos) for name,fn,pos in specs]
    # Set an orthographic inspection camera and color viewport, no textures.
    cam=bpy.data.cameras.new('Library_Orthographic');ob=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(ob);ob.location=(620,-280,1000);cam.type='ORTHO';cam.ortho_scale=2050;s.camera=ob
    s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1600;s.render.resolution_y=960;s.render.resolution_percentage=100;s.display.shading.light='FLAT';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=False;s.display.shading.show_cavity=False;s.display.shading.show_specular_highlight=False;s.view_settings.view_transform='Raw';s.view_settings.look='None';s.display.render_aa='FXAA'
    bpy.ops.object.select_all(action='DESELECT')
    s['library_version']='STICKMAN_SERIES_MASTER_FOUNDATION_V4';s['action_note']='Actions are compatible with identical bone names. Episode rendering uses the same procedural joint solver; baked Actions are independent editable exports.'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'STICKMAN_SERIES_MASTER_FOUNDATION_V4.blend'),compress=True)
    s.render.filepath=str(out/'MASTER_LIBRARY.png');bpy.ops.render.render(write_still=True)
    receipt={'blender':bpy.app.version_string,'rigs':rigs,'actions':actions,'assets':assets,'max_armature_joint_error_px':err,'method':'native Blender armatures, vertex groups, skinned meshes, editable Actions and reusable collection assets'}
    (out/'master_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
