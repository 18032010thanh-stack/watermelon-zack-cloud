"""Retain and adapt licensed acquired breakfast components; no new meshes."""
import bpy,bmesh,math,json,shutil,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
PROJECT=Path(__file__).resolve().parents[1]
OUT=PROJECT/'assets/breakfast_v8';OUT.mkdir(exist_ok=True)

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path))
    for o in list(bpy.data.objects):
        if o.type!='MESH':continue
        mx=o.matrix_world.copy();o.parent=None;o.matrix_world=Matrix.Identity(4)
        for v in o.data.vertices:v.co=mx@v.co
        bpy.context.view_layer.objects.active=o;bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001);bm.to_mesh(o.data);bm.free()
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
    return {o.name:o for o in bpy.data.objects if o.type=='MESH'}

def mat(name,hex,rough=.6):
    ma=bpy.data.materials.new(name);ma.use_nodes=True;b=ma.node_tree.nodes.get('Principled BSDF')
    rgb=[int(hex[i:i+2],16)/255 for i in (1,3,5)]
    b.inputs['Base Color'].default_value=tuple(((v+.055)/1.055)**2.4 if v>.04045 else v/12.92 for v in rgb)+(1,)
    b.inputs['Roughness'].default_value=rough;return ma

def color(o,ma):
    o.data.materials.clear();o.data.materials.append(ma)
    for p in o.data.polygons:p.material_index=0

def fit(o,size,center):
    lo=Vector(tuple(min(v.co[i]for v in o.data.vertices)for i in range(3)))
    hi=Vector(tuple(max(v.co[i]for v in o.data.vertices)for i in range(3)));mid=(lo+hi)*.5
    for v in o.data.vertices:v.co=Vector(tuple((v.co[i]-mid[i])/(hi[i]-lo[i])*size[i]+center[i]for i in range(3)))

def export(name,keep):
    for o in list(bpy.data.objects):
        if o not in keep:bpy.data.objects.remove(o,do_unlink=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(OUT/name),export_format='GLB',use_selection=True,export_yup=True,export_extras=True)

obs=load(OUT/'source_milk-carton.glb')
keep=[obs['milk-carton_body']]+[obs['milk-carton_body.%03d'%i]for i in (1,2,3,23)]
white=mat('R01_carton_white','#f1f0e3');cyan=mat('R01_carton_cyan','#14becd')
for o in keep:
    iscap=o.name.endswith('.003');isdrop=o.name.endswith('.023')
    color(o,cyan if iscap or isdrop else white)
    for v in o.data.vertices:
        if iscap:v.co.y=.028-v.co.y
        v.co=((v.co.x+.049)*10,(v.co.y-.014)*9.2,v.co.z*(1.14/.245))
    o.name='acquired_carton_'+('blue_cap'if iscap else 'blue_drop'if isdrop else o.name)
export('milk_carton_adapted.glb',keep)

obs=load(PROJECT/'assets/breakfast_jarlanperez.glb')
keep=[]
items=[(26,'plate',(2.5,2.5,.14),(0,0,.07),'#fffce8'),
       (22,'egg_white',(.70,.65,.07),(.08,.45,.17),'#fffff0'),
       (51,'egg_yolk',(.26,.25,.04),(.08,.45,.225),'#fff010'),
       (32,'pancake',(.88,.88,.13),(-.55,-.2,.205),None),
       (54,'butter',(.25,.22,.085),(-.55,-.2,.32),'#fff1a3'),
       (29,'bacon_left',(.18,1.15,.08),(.45,-.20,.21),None),
       (30,'bacon_right',(.18,1.15,.08),(.73,-.20,.21),None)]
for idx,name,size,center,col in items:
    o=obs['Node.%03d'%idx]
    if name=='pancake':
        # The acquired toast's existing perimeter is reshaped to a round cake;
        # its crust/top face topology remains unchanged.
        xs=[v.co.x for v in o.data.vertices];ys=[v.co.y for v in o.data.vertices]
        mx,my=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
        for v in o.data.vertices:
            x,y=v.co.x-mx,v.co.y-my;r=math.hypot(x,y)
            if r>1e-8:
                factor=.059/r;v.co.x=mx+x*factor;v.co.y=my+y*factor
        for i,m in enumerate(o.data.materials):
            if m.name.startswith('mat20'):o.data.materials[i]=mat('R01_pancake_crust','#9a702a')
            elif m.name.startswith('mat18'):o.data.materials[i]=mat('R01_pancake_top','#efd566')
    fit(o,size,center);o.name='acquired_breakfast_'+name
    if col:color(o,mat('R01_'+name,col))
    keep.append(o)
export('breakfast_plate_adapted.glb',keep)
prov={'milk_carton':{'creator':'Grab3D','license':'CC0-1.0','source_url':'https://grab3d.com/models/food/milk-carton/','source_sha256':hashlib.sha256((OUT/'source_milk-carton.glb').read_bytes()).hexdigest(),'adaptation':'Original carton body, gable, seal, cap and water-drop mesh retained. Tumbler and cow pictogram omitted. Shorter/wider proportions, cap reflected to visible roof slope, recolored white/cyan.'},'breakfast_plate':{'creator':'Jarlan Perez','license':'CC-BY-3.0','source_url':'https://poly.pizza/m/2N4SPXmrqmm','source_file':'../breakfast_jarlanperez.glb','source_sha256':hashlib.sha256((PROJECT/'assets/breakfast_jarlanperez.glb').read_bytes()).hexdigest(),'adaptation':'Original plate, one egg white/yolk, two bacon strips and butter meshes retained. Original toast perimeter reshaped circular as a pancake. Each acquired component fitted/repositioned; tray, cups, cutlery and spare foods omitted.'},'exact_source_assets':False}
(OUT/'PROVENANCE.json').write_text(json.dumps(prov,indent=2))
print('BREAKFAST_ASSETS_READY',str(OUT))
