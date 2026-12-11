"""Blender renderer for reference-derived, per-frame colored surface geometry.
No input image, video texture, world image, compositor clip or VSE video is loaded.
Geometry cache: QMS1 colored adaptive quads. See tools/mesh_bake.cpp.
"""
import bpy, numpy as np, argparse, sys, zlib, struct, os, json, time, hashlib
from pathlib import Path

def configure(w,h):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene
    s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
    s.render.fps=60;s.render.fps_base=1;s.frame_start=1;s.frame_end=2508
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX'
    sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False
    sh.background_type='WORLD';s.world.color=(0,0,0)
    s.display.render_aa='OFF'
    # Raw is deliberate: the fitted mesh attribute interpolates display-space RGB.
    s.view_settings.view_transform='Raw';s.view_settings.look='None'
    s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=15;s.render.dither_intensity=0
    camera=bpy.data.cameras.new('Camera_FullCanvas_Orthographic')
    obj=bpy.data.objects.new(camera.name,camera);s.collection.objects.link(obj)
    obj.location=(w/2,h/2,500);camera.type='ORTHO';camera.ortho_scale=h;camera.clip_end=1000;s.camera=obj
    s['reconstruction_method']='Adaptive per-frame colored geometric surface rotoscoping. No image/movie textures.'
    s['reference_credit']='VARKYN — user supplied The Shredder reference'
    s['limits']='Camera-locked 2.5D reconstruction, not a perspective-independent articulated 3D character rig.'
    names=['HEADER_VARKYN','MADNESS_INSANITY','OBSESSION','DISCIPLINE','MOTIVATION']
    for name in names:
        c=bpy.data.collections.new(name);s.collection.children.link(c)
    return s

def read_cache(path):
    raw=zlib.decompress(Path(path).read_bytes())
    magic,w,h,n,tol=struct.unpack_from('<4sHHII',raw,0)
    assert magic in (b'QMS1',b'QMS2')
    coords=np.frombuffer(raw,dtype='<u2',count=4*n,offset=16).reshape(4,n).astype(np.float32)
    colors=(np.repeat(np.frombuffer(raw,dtype='u1',count=3*n,offset=16+8*n).reshape(3,n).T[:,None,:],4,axis=1) if magic==b'QMS2' else np.frombuffer(raw,dtype='u1',count=12*n,offset=16+8*n).reshape(12,n).T.reshape(n,4,3)).astype(np.float32)/255
    return w,h,coords,colors,tol if magic==b'QMS2' else tol/1000

def build_mesh(coords,colors,w,h):
    # Non-overlapping screen-space pieces are real polygons; semantic lane split.
    x,y,dx,dy=coords
    groups=np.searchsorted(np.asarray([244,665,1084,1500]),y+dy*.5,side='right')
    names=['HEADER_VARKYN','MADNESS_INSANITY','OBSESSION','DISCIPLINE','MOTIVATION']
    for ob in list(bpy.data.objects):
        if ob.type=='MESH':
            me=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me)
    for group,name in enumerate(names):
        sel=np.flatnonzero(groups==group);n=len(sel)
        if not n:continue
        xx,yy,ww,hh=[v[sel] for v in coords]
        verts=np.zeros((n,4,3),dtype=np.float32)
        verts[:,0,:2]=np.stack([xx,h-yy],axis=-1)
        verts[:,1,:2]=np.stack([xx+ww,h-yy],axis=-1)
        verts[:,2,:2]=np.stack([xx+ww,h-yy-hh],axis=-1)
        verts[:,3,:2]=np.stack([xx,h-yy-hh],axis=-1)
        # QMS diagonal is TL-BR. Clockwise frontface is accepted by Workbench.
        tri=(np.arange(n,dtype=np.int32)[:,None,None]*4+np.array([[0,1,2],[0,2,3]],dtype=np.int32)).reshape(-1)
        me=bpy.data.meshes.new(name+'_surface')
        me.vertices.add(n*4);me.vertices.foreach_set('co',verts.ravel())
        me.loops.add(n*6);me.loops.foreach_set('vertex_index',tri)
        me.polygons.add(n*2);me.polygons.foreach_set('loop_start',np.arange(n*2,dtype=np.int32)*3);me.polygons.foreach_set('loop_total',np.full(n*2,3,dtype=np.int32))
        # FLOAT_COLOR stores encoded display RGB, rendered through Raw.
        col=np.ones((n,4,4),dtype=np.float32);col[:,:,:3]=colors[sel]
        attr=me.color_attributes.new(name='Reference_Display_RGB',type='FLOAT_COLOR',domain='POINT')
        attr.data.foreach_set('color',col.ravel());me.color_attributes.active_color=attr
        me.update()
        ob=bpy.data.objects.new(name+'_surface',me);bpy.data.collections[name].objects.link(ob)
        ob['method']='Reference-derived adaptive geometric mesh; no texture'
        ob['quad_count']=n
    return int(len(x))

def main():
    p=argparse.ArgumentParser();p.add_argument('--cache',required=True);p.add_argument('--out',required=True)
    p.add_argument('--frames',default='');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=0)
    p.add_argument('--save-blend',default='')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    Path(a.out).mkdir(parents=True,exist_ok=True)
    ids=[int(x) for x in a.frames.split(',') if x] or list(range(a.start,a.end+1))
    s=None;receipt=[]
    for frame in ids:
        t=time.perf_counter();path=Path(a.cache)/f'{frame:06d}.qmsz'
        if not path.exists():path=Path(a.cache)/f'frame_{frame:06d}.qmsz'
        w,h,coords,colors,tol=read_cache(path)
        if s is None:s=configure(w,h)
        n=build_mesh(coords,colors,w,h);s.frame_set(frame+1)
        s.render.filepath=str(Path(a.out)/f'{frame:06d}.png')
        bpy.ops.render.render(write_still=True)
        png=Path(s.render.filepath)
        receipt.append({'frame':frame,'time_seconds':frame/60,'width':w,'height':h,'quads':n,'mesh_max_rgb_tolerance':tol,'seconds':round(time.perf_counter()-t,3),'sha256':hashlib.sha256(png.read_bytes()).hexdigest()})
        print('FRAME_RECEIPT '+json.dumps(receipt[-1]),flush=True)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend),compress=True)
    identity={'blender':bpy.app.version_string,'engine':s.render.engine,'method':'adaptive mesh rotoscoping','no_image_textures':len(bpy.data.images)==1 and bpy.data.images[0].name=='Render Result' or not any(im.source in ['FILE','MOVIE','SEQUENCE'] for im in bpy.data.images),'fps':60,'frames':receipt}
    Path(a.out,'render_receipt.json').write_text(json.dumps(identity,indent=2))
if __name__=='__main__':main()
