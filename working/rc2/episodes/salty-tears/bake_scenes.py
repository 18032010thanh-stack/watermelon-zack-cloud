# RC2 episode 03: prepare two packed explanatory scenes, not a new engine.
import bpy, sys, math, json
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.data.scenes['StoryEyeAnatomy'];bpy.context.window.scene=s
an={o['source_id']:o for o in bpy.data.collections['EDU_BP3D_RightEye'].objects if 'source_id' in o}
assert len(an)==11 and all(k in an for k in ('FJ1350','FJ1340','FJ1368'))
def center(o):return sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector())/8
def aim(c,t):c.rotation_euler=(Vector(t)-c.location).to_track_quat('-Z','Y').to_euler()
def material(name,color,rough=.3,trans=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=color;p.inputs['Roughness'].default_value=rough
    p.inputs['Transmission Weight'].default_value=trans;p.inputs['IOR'].default_value=1.333 if trans else 1.45
    return m
def key(obj,frame,loc=None,scale=None):
    if loc is not None:obj.location=loc;obj.keyframe_insert('location',frame=frame)
    if scale is not None:obj.scale=scale;obj.keyframe_insert('scale',frame=frame)
def camkey(c,frame,loc,target,ortho):
    c.location=loc;aim(c,target);c.data.type='ORTHO';c.data.ortho_scale=ortho
    c.keyframe_insert('location',frame=frame);c.keyframe_insert('rotation_euler',frame=frame);c.data.keyframe_insert('ortho_scale',frame=frame)
def setup(s):
    s.render.image_settings.file_format='PNG';s.render.resolution_x=540;s.render.resolution_y=960;s.render.resolution_percentage=100
    s.render.fps=30;s.frame_start=1;s.frame_end=480
    if s.render.engine=='CYCLES':s.cycles.samples=8;s.cycles.use_denoising=True
# Use existing anatomy geometry, no fabricated gland.
for o in an.values():o.animation_data_clear()
for k,o in an.items():o.hide_render=k in ('FJ1352','FJ1360','FJ1353','FJ1349','FJ1356')
for o in s.objects:
    if o.name.startswith(('Illustrative_Tear_','Illustrative_Irritant_')):o.hide_render=True
cam=s.camera;cam.animation_data_clear();cam.data.animation_data_clear()
bpy.context.view_layer.update()
cor=center(an['FJ1340']);globe=center(an['FJ1368']);gland=center(an['FJ1350'])
pts=[an['FJ1368'].matrix_world@Vector(v) for v in an['FJ1368'].bound_box]
rad=max((v-globe).length for v in pts);assert rad>0
# The gland is highlighted with source geometry; camera moves between gland and front surface.
focus=(globe+gland)*.5
for f,target,dx,dy,dz,w in [(1,focus,2.8,-12,4.5,8.2),(180,gland,2.3,-11,4,6.2),(181,gland,2.3,-11,4,6.2),(360,focus,3.5,-12,4.8,8.2),(361,cor.lerp(globe,.35),3,-12,5,7.2),(480,cor.lerp(globe,.35),2.5,-12,4.8,6.8)]:
    camkey(cam,f,(dx,dy,dz),target,w)
setup(s);s.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'salt_gland.blend'))
# Separate schematic scene; inherits original color management, world and illumination.
# Use primitives only as abstract ion/water symbols, NOT anatomical objects or molecular simulation.
for o in list(s.objects):
    if o.type not in {'CAMERA','LIGHT'}:o.hide_render=True
cam.animation_data_clear();cam.data.animation_data_clear()
water=material('SaltSchematicWater',(.83,.94,1,1),.12,.87)
sodium=material('SaltSchematicSodium',(.98,.48,.10,1),.25)
chloride=material('SaltSchematicChloride',(.12,.72,.45,1),.24)
white=material('SaltSchematicLabel',(1,1,1,1),.55)
def sphere(name,loc,r,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=r,location=loc)
    ob=bpy.context.object;ob.name=name;ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
# Use center of existing anatomical stage, but no anatomy visible in macro.
origin=globe.copy()
drop=sphere('Schematic water envelope',origin,rad*.72,water)
drop.scale=(1,.65,1.12)
# Water envelope and separated ions, with restrained scale and smooth paths. 
ions=[]
for i in range(12):
    a=i*math.tau/12;r=rad*(.25+.13*(i%3))
    pos=origin+Vector((r*math.cos(a),-rad*.12+rad*.05*(i%2),r*math.sin(a)))
    o=sphere(('Na' if i%2==0 else 'Cl')+f'_{i:02d}',pos,rad*.075,sodium if i%2==0 else chloride)
    ions.append(o)
    for f,u in [(1,0),(160,.6),(320,1.4),(480,2.1)]:
        v=origin+Vector((r*math.cos(a+u),-rad*.12+rad*.05*math.sin(a+u),r*math.sin(a+u)))
        key(o,f,v)
for f,sc in [(1,(.98,.64,1.1)),(160,(1.02,.68,1.14)),(320,(.99,.65,1.12)),(480,(1.04,.67,1.15))]:key(drop,f,scale=sc)
# A clear macro insert, not a claim about concentration or real molecular scale.
for f,loc,w in [(1,origin+Vector((0,-12,1.5)),rad*3.2),(160,origin+Vector((.8,-12,1.0)),rad*2.9),(320,origin+Vector((-1.0,-12,.5)),rad*2.6),(480,origin+Vector((0,-12,1.0)),rad*3.1)]:
    camkey(cam,f,loc,origin,w)
setup(s);s.frame_set(1);bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'salt_macro.blend'))
(out/'scene_scope.json').write_text(json.dumps({'status':'BAKED_CANDIDATE_VISUAL_QA_PENDING','gland':'FJ1350 original BodyParts3D geometry','macro':'Stylized water envelope and dissolved ion symbols; not molecular scale, concentration, or simulation','frames':[1,480],'gland_scene':'salt_gland.blend','macro_scene':'salt_macro.blend'},indent=2))
