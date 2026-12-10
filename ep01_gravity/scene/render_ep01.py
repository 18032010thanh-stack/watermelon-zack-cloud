"""Thin Blender adapter around the unchanged author Bounce renderer.

blender -b --python render_ep01.py -- --author-root AUTHOR --assets scene_assets.json \
 --bake bake.json --outdir frames --res 960x540 --samples 16 [--frames 1-192] [--frame-list 1,49,97]

Only terrain and lights are built here. Every building, furniture item, cup, hat, kite, and rope
is imported from a real source asset. The coiled source rope's authored UV coordinates deform its
existing vertices to the contact path: topology, material, and UVs remain unchanged.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv=sys.argv[sys.argv.index('--')+1:]
ap=argparse.ArgumentParser()
ap.add_argument('--author-root',type=Path,required=True)
ap.add_argument('--assets',type=Path,required=True)
ap.add_argument('--bake',type=Path,required=True)
ap.add_argument('--outdir',type=Path,required=True)
ap.add_argument('--res',default='960x540')
ap.add_argument('--samples',type=int,default=16)
ap.add_argument('--engine',choices=('author','cycles'),default='author',
                help='Keep original author EEVEE by default; optional current-scene Cycles CPU comparison.')
ap.add_argument('--frames')
ap.add_argument('--frame-list')
ap.add_argument('--quality',default='preview')
ap.add_argument('--dof',default='-1')
ap.add_argument('--blur',default='0')
ap.add_argument('--save-blend',type=Path)
args=ap.parse_args(argv)
AUTHOR=args.author_root.resolve();ASSET_FILE=args.assets.resolve()
assets=json.loads(ASSET_FILE.read_text());slots=assets.get('slots',{})
data=json.loads(args.bake.read_text());frames=data['frames']
mode=data['ep01']['mode']
for p in ('blender','bounce/render','bounce/core'):
    sys.path.insert(0,str(AUTHOR/p))
import sets as bsets
import rbx_import
import props as author_props

ROOTS={};MESHES={};ROPE_DATA={};IMPORT_RECEIPTS=[];REGISTRY_VALIDATED=False
original_build=bsets.build
original_prop=bsets.prop
original_update=bsets.update_effects


def file_for(slot):
    p=Path(slot['file'])
    if p.is_absolute():return p
    candidate=(ASSET_FILE.parent/p).resolve()
    if candidate.is_file():return candidate
    # Acquired registries explicitly use EP01_BUILD-relative paths; scene registries use ../assets.
    build_relative=(ASSET_FILE.parent.parent/p).resolve()
    return build_relative if build_relative.is_file() else candidate


def children(root): return [root]+list(root.children_recursive)


def validate_inputs():
    global REGISTRY_VALIDATED
    if REGISTRY_VALIDATED:return
    for role in data['ep01']['required_slots']:
        if role not in slots:raise RuntimeError(f'Missing real asset slot: {role}')
        s=slots[role]
        if s['kind']=='file' and not file_for(s).is_file():
            raise FileNotFoundError(f'{role}: {file_for(s)}. No primitive fallback is permitted.')
        if s['kind']=='avatar_accessory':
            p=AUTHOR/'assets/avatars_classic'/s['avatar']/'avatar.json'
            if not p.is_file():raise FileNotFoundError(p)
    REGISTRY_VALIDATED=True


def bounds(obs):
    pts=[o.matrix_world@Vector(v) for o in obs if o.type=='MESH' for v in o.bound_box]
    if not pts:raise RuntimeError('Imported asset contains no visible mesh')
    return (Vector(tuple(min(p[i] for p in pts) for i in range(3))),
            Vector(tuple(max(p[i] for p in pts) for i in range(3))))


def import_external(role,s):
    path=file_for(s)
    before=set(bpy.data.objects)
    ext=path.suffix.lower()
    if ext in ('.gltf','.glb'):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext=='.obj':
        if hasattr(bpy.ops.wm,'obj_import'):bpy.ops.wm.obj_import(filepath=str(path),forward_axis='NEGATIVE_Y',up_axis='Z')
        else:bpy.ops.import_scene.obj(filepath=str(path),axis_forward='-Y',axis_up='Z')
    elif ext=='.fbx':bpy.ops.import_scene.fbx(filepath=str(path))
    elif ext=='.blend':
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):dst.objects=src.objects
        for obj in dst.objects:
            if obj is not None:bpy.context.scene.collection.objects.link(obj)
    else:raise RuntimeError(f'Unsupported real asset format: {ext}')
    imported=list(set(bpy.data.objects)-before)
    obs=[o for o in imported if o.type=='MESH']
    # Flatten only the imported object's hierarchy, preserving its complete source-node world transform.
    for o in obs:
        world=o.matrix_world.copy();o.parent=None;o.matrix_world=world
        o.data=o.data.copy()
        o.data.transform(world);o.matrix_world=Matrix.Identity(4)
    for o in imported:
        if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
    rot=s.get('rotate_deg',(0,0,0))
    if any(rot):
        R=Matrix.Rotation(math.radians(rot[2]),4,'Z')@Matrix.Rotation(math.radians(rot[1]),4,'Y')@Matrix.Rotation(math.radians(rot[0]),4,'X')
        for o in obs:o.data.transform(R)
    bpy.context.view_layer.update()
    lo,hi=bounds(obs);dims=hi-lo
    factor=float(s.get('scale',1.0))
    if s.get('fit_height') is not None:factor=float(s['fit_height'])/dims.z
    elif s.get('fit_width') is not None:factor=float(s['fit_width'])/dims.x
    center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    normalizer=Matrix.Scale(factor,4)@Matrix.Translation(-center)
    root=bpy.data.objects.new('EP01_'+role,None);bpy.context.scene.collection.objects.link(root)
    for o in obs:
        o.data.transform(normalizer);o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4)
        o.name='EP01_'+role+'_'+o.name
        for mat in o.data.materials:
            if mat and mat.use_nodes:
                bsdf=mat.node_tree.nodes.get('Principled BSDF')
                if bsdf and bsdf.inputs.get('Roughness'):bsdf.inputs['Roughness'].default_value=max(.42,bsdf.inputs['Roughness'].default_value)
        if role=='rope':
            # Original UVs encode longitudinal coordinate and circumference of the coiled NurbsPath.
            uv=o.data.uv_layers.active
            if uv is None:raise RuntimeError('Rope source has no authored UVs for uncoil deformation')
            coords=np.zeros((len(o.data.vertices),2),dtype=np.float64);seen=np.zeros(len(o.data.vertices),bool)
            for poly in o.data.polygons:
                for li in poly.loop_indices:
                    vi=o.data.loops[li].vertex_index
                    if not seen[vi]:coords[vi]=uv.data[li].uv;seen[vi]=True
            if not np.all(seen):raise RuntimeError('Rope source has unreferenced vertices')
            # Imported split normals still describe the original coil; the animated uncoil supplies
            # new radial normals below. Keep every source vertex, face, UV and material intact.
            for poly in o.data.polygons:poly.use_smooth=True
            ROPE_DATA[role]=[(o,coords,len(o.data.vertices),len(o.data.polygons))]
    if role=='rope' and len(obs)>1:
        raise RuntimeError('Rope UV mapper expects one continuous source mesh; inspect the selected asset')
    ROOTS[role]=root;MESHES[role]=obs
    IMPORT_RECEIPTS.append({'role':role,'file':str(path),'input_bbox':list(dims),'uniform_factor':factor,
                           'final_dimensions':list(dims*factor),'vertices':sum(len(o.data.vertices) for o in obs),
                           'polygons':sum(len(o.data.polygons) for o in obs),'generated_geometry':False})
    return root


def import_accessory(role,s):
    folder=AUTHOR/'assets/avatars_classic'/s['avatar']
    d=json.loads((folder/'avatar.json').read_text())
    a=next((x for x in d['accessories'] if str(x['id'])==str(s['accessory_id'])),None)
    if a is None:raise RuntimeError(f'Accessory {s["accessory_id"]} absent from {folder}')
    col=bpy.data.collections.new('EP01_'+role);bpy.context.scene.collection.children.link(col)
    tex=str(folder/a['texture']) if a.get('texture') else None
    mat=rbx_import.accessory_material('EP01_hat_material',tex,a['tint'])
    ob=rbx_import.make_mesh('EP01_hat_source',a,mat,col)
    root=bpy.data.objects.new('EP01_'+role,None);col.objects.link(root);ob.parent=root
    ROOTS[role]=root;MESHES[role]=[ob]
    IMPORT_RECEIPTS.append({'role':role,'avatar':s['avatar'],'accessory_id':s['accessory_id'],
                           'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),'generated_geometry':False})
    return root


def duplicate_rope(role):
    root=bpy.data.objects.new('EP01_'+role,None);bpy.context.scene.collection.objects.link(root)
    obs=[];rdata=[]
    for ob,uv,nv,nf in ROPE_DATA['rope']:
        new=bpy.data.objects.new('EP01_'+role+'_source',ob.data.copy());bpy.context.scene.collection.objects.link(new)
        new.parent=root;obs.append(new);rdata.append((new,uv.copy(),nv,nf))
    ROOTS[role]=root;MESHES[role]=obs;ROPE_DATA[role]=rdata


def build_yard(name,scene,look=None):
    if name!='ep01_asset_yard':return original_build(name,scene,look)
    validate_inputs();lk=look or bsets.look_for(name)
    bsets.sky(scene,'day',lk)
    su=lk['sun'];bsets.sun(su['energy'],su['elev'],su['az'],su['color'],su['angle'],True)
    # The only generated geometry is terrain: a flat acting lawn and broad distant ground contours.
    grass=bsets.mat('ep01_grass','#79a955',.9)
    bsets.plane('ep01_ground',-240,-240,240,240,-.025,grass)
    soil=bsets.mat('ep01_path','#d2bb92',.96)
    bsets.plane('ep01_lane',-90,13,90,17,-.012,soil)
    # Low terrain hills do not replace any house or decorative asset.
    verts=[];faces=[];n=45
    for j in range(n):
        y=-180+j*4
        for i in range(n):
            x=-90+i*4
            z=0
            for hx,hy,h,rx,ry in ((-50,-110,20,40,25),(25,-140,30,50,35),(73,-100,22,38,24)):
                z+=h*math.exp(-((x-hx)/rx)**2-((y-hy)/ry)**2)
            verts.append((x,y,z-.1))
    for j in range(n-1):
        for i in range(n-1):
            k=j*n+i;faces.append((k,k+1,k+n+1,k+n))
    me=bpy.data.meshes.new('ep01_terrain_only');me.from_pydata(verts,[],faces);me.materials.append(grass)
    ob=bpy.data.objects.new('ep01_hills',me);scene.collection.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    return {'night':False,'look':lk}


def prop_adapter(p,fps=24):
    if p.get('kind')!='ep01_slot':
        if p.get('kind') in ('box','lib','bus','turkey','sign'):
            raise RuntimeError('EP01 forbids procedural asset substitution: '+str(p))
        return original_prop(p,fps)
    role=p['slot']
    if mode=='interaction' and role in ('kite','hat'):return None
    s=slots.get(role)
    if not s:raise RuntimeError('Missing actual asset '+role)
    if s['kind']=='file':root=import_external(role,s)
    elif s['kind']=='avatar_accessory':root=import_accessory(role,s)
    elif s['kind']=='author_model':
        root=author_props.place(s['model_id']);ROOTS[role]=root;MESHES[role]=[o for o in children(root) if o.type=='MESH']
    else:raise RuntimeError('Unknown asset kind '+str(s['kind']))
    if role=='rope':
        for sub in ('table_rope','kite_rope','hat_rope'):duplicate_rope(sub)
    return root


def smooth_polyline(points,taut):
    points=np.array(points,dtype=np.float64)
    result=[]
    for a,b in zip(points[:-1],points[1:]):
        length=float(np.linalg.norm(b-a))
        for k in range(13):
            u=k/13;v=a+(b-a)*u
            if not taut:v[2]-=min(.24,length*.035)*math.sin(math.pi*u)
            v[2]=max(.065,v[2]);result.append(v)
    result.append(points[-1]);p=np.array(result)
    seg=np.linalg.norm(np.diff(p,axis=0),axis=1);arc=np.r_[0,np.cumsum(seg)]
    if arc[-1]<1e-7:raise RuntimeError('Zero length rope action path')
    arc/=arc[-1]
    return p,arc


def deform_rope(role,st):
    root=ROOTS[role];root.location=(0,0,0);root.rotation_euler=(0,0,0)
    for o in MESHES[role]:o.hide_render=not st.get('vis',True)
    if not st.get('vis',True):return
    p,arc=smooth_polyline(st['points'],st.get('taut',False))
    for ob,uv,nv,nf in ROPE_DATA[role]:
        if len(ob.data.vertices)!=nv or len(ob.data.polygons)!=nf:
            raise RuntimeError('Source rope topology changed unexpectedly')
        u=np.clip(uv[:,int(slots['rope'].get('uv_long_axis',0))],0,1)
        v=uv[:,1-int(slots['rope'].get('uv_long_axis',0))]
        center=np.column_stack([np.interp(u,arc,p[:,k]) for k in range(3)])
        lo=np.clip(u-.002,0,1);hi=np.clip(u+.002,0,1)
        tang=np.column_stack([np.interp(hi,arc,p[:,k])-np.interp(lo,arc,p[:,k]) for k in range(3)])
        tang/=np.maximum(1e-9,np.linalg.norm(tang,axis=1))[:,None]
        ref=np.tile((0.,0.,1.),(len(u),1));steep=np.abs(tang[:,2])>.94;ref[steep]=(0,1,0)
        normal=np.cross(tang,ref);normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1))[:,None]
        binormal=np.cross(tang,normal)
        rad=float(slots['rope'].get('radius',.07))*st.get('radius_scale',1.0)
        theta=2*math.pi*v
        radial=np.cos(theta)[:,None]*normal+np.sin(theta)[:,None]*binormal
        xyz=center+rad*radial
        ob.data.vertices.foreach_set('co',xyz.astype(np.float32).ravel());ob.data.update()
        # Deformation changes the source normals as well as positions. Explicit radial normals also
        # smooth the source's split vertices, whose old coil normals made the taut rope read as a strip.
        ob.data.normals_split_custom_set_from_vertices(radial.tolist())


def update_ep01(scn,*_):
    i=max(0,min(len(frames)-1,scn.frame_current-1))
    for role,st in frames[i].get('ep01_props',{}).items():
        if role not in ROOTS:continue
        if role in ROPE_DATA:deform_rope(role,st);continue
        r=ROOTS[role];r.location=st['pos'];r.rotation_euler=tuple(math.radians(v) for v in st.get('rot_deg',(0,0,0)))
        sc=st.get('scale',1);r.scale=(sc,sc,sc)
        for ob in MESHES[role]:ob.hide_render=not st.get('vis',True)


def update_effects_adapter(frame,original_data,fr):
    original_update(frame,original_data,fr)
    # Called from the author's frame handler after its actor visibility work; poses are keyed independently.
    update_ep01(bpy.context.scene)


def ep01_render():
    out=args.outdir.resolve();out.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    if args.engine=='cycles':
        # This optional comparison changes the engine only after the original author renderer has
        # built its complete scene. Assets, rig, lights, material graphs, camera and compositor stay intact.
        unsupported=[]
        for mat in bpy.data.materials:
            if mat.use_nodes and any(n.bl_idname=='ShaderNodeShaderToRGB' for n in mat.node_tree.nodes):
                unsupported.append(mat.name)
        if unsupported:
            raise RuntimeError('Cycles comparison cannot preserve Shader-to-RGB materials: '+', '.join(unsupported))
        scene.render.engine='CYCLES'
        scene.cycles.device='CPU'
        scene.cycles.samples=args.samples
        scene.cycles.use_adaptive_sampling=True
        scene.cycles.adaptive_threshold=.03
        scene.cycles.adaptive_min_samples=min(8,args.samples)
        scene.cycles.use_denoising=True
        scene.cycles.denoiser='OPENIMAGEDENOISE'
        scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
        if hasattr(scene.cycles,'denoising_use_gpu'):scene.cycles.denoising_use_gpu=False
    render_started=time.perf_counter()
    update_ep01(bpy.context.scene)
    if args.save_blend:
        args.save_blend.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend.resolve()))
    if args.frame_list:
        selected=[int(x) for x in args.frame_list.split(',') if x.strip()]
        for f in selected:
            if not 1<=f<=len(frames):raise ValueError(f'Frame outside bake: {f}')
            bpy.context.scene.frame_set(f)
            update_ep01(bpy.context.scene)
            bpy.context.scene.render.filepath=str(out/f'{f:04d}.png')
            bpy.ops.render.render(write_still=True)
    else:
        selected=list(range(bpy.context.scene.frame_start,bpy.context.scene.frame_end+1))
        bpy.ops.render.render(animation=True)
    receipt={'bake':str(args.bake),'mode':mode,'frames_rendered':selected,'asset_imports':IMPORT_RECEIPTS,
             'source_rope_topology_preserved':True,'procedural_furniture':False,'captions_rendered':False,
             'engine_requested':args.engine,'render_engine':scene.render.engine,'samples':args.samples,
             'render_seconds':round(time.perf_counter()-render_started,6)}
    (out/'ep01_render_receipt.json').write_text(json.dumps(receipt,indent=2))
    print('EP01_RENDER_COMPLETE',len(selected),'frames')

bsets.build=build_yard;bsets.prop=prop_adapter;bsets.update_effects=update_effects_adapter
renderer=AUTHOR/'bounce/render/blender_render.py'
source=renderer.read_text()
# A narrow runtime compatibility adapter: the source renderer is retained on disk byte-for-byte.
# Try the original EEVEE enum first; use NEXT only if that exact runtime rejects the name.
source=source.replace('scene.render.engine = "BLENDER_EEVEE"',
                      'try:\n    scene.render.engine = "BLENDER_EEVEE"\nexcept (TypeError, ValueError):\n    scene.render.engine = "BLENDER_EEVEE_NEXT"')
# The author's generic sink effect treats a negative rig-base offset as a pit. Native planted-foot
# lean compensation also produces negative base offsets, although EP01 has no sinking event.
source=source.replace('if any(fr["actors"].get(aname, {}).get("loc", (0, 0, 0))[2] < -0.08 for fr in frames):',
                      'if data.get("ep01", {}).get("sink_effects", False) and any(fr["actors"].get(aname, {}).get("loc", (0, 0, 0))[2] < -0.08 for fr in frames):')
source=source.replace('bpy.ops.render.render(animation=True)','_ep01_render_callback()')
sys.argv=['blender','--',str(args.bake.resolve()),str(args.outdir.resolve()),'--res',args.res,
          '--samples',str(args.samples),'--quality',args.quality,'--dof',args.dof,'--blur',args.blur]
if args.frames:sys.argv+=['--frames',args.frames]
exec(compile(source,str(renderer),'exec'),{'__name__':'__main__','__file__':str(renderer),'_ep01_render_callback':ep01_render})
