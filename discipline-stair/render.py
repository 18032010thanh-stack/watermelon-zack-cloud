"""Blender CPU renderer for the authored Discipline staircase animation.

No reference video pixels are used in the scene. Frames are generated as
layered illustrated mesh geometry from stage, rig, props and animation code.
"""
import os,sys,math,json,time,hashlib,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from canvas import Canvas,rgb


def srgb_to_linear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

class BlenderCanvas:
    def __init__(self,width,height,samples=4,threads=4):
        import bpy
        self.bpy=bpy
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
        self.scene=bpy.context.scene
        s=self.scene;s.render.engine='CYCLES';s.cycles.device='CPU'
        s.cycles.samples=samples;s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False
        s.cycles.max_bounces=0;s.cycles.diffuse_bounces=0;s.cycles.glossy_bounces=0
        s.cycles.transmission_bounces=0;s.cycles.transparent_max_bounces=64
        s.render.resolution_x=width;s.render.resolution_y=height;s.render.resolution_percentage=100
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
        s.render.film_transparent=False;s.render.threads_mode='FIXED';s.render.threads=threads
        s.render.fps=30;s.render.fps_base=1
        s.view_settings.view_transform='Standard'
        try:s.view_settings.look='None'
        except TypeError:pass
        s.view_settings.exposure=0;s.view_settings.gamma=1
        s.render.dither_intensity=.45
        s.world=bpy.data.worlds.new('World') if not s.world else s.world
        s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0,0,0,1)
        s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
        cd=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',cd);s.collection.objects.link(cam)
        cam.location=(0,0,100);cam.rotation_euler=(0,0,0);cd.type='ORTHO';cd.ortho_scale=19.2;cd.clip_end=200;s.camera=cam
        self.font=None
        for path in ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf']:
            if os.path.exists(path):self.font=bpy.data.fonts.load(path);break
        self.brand_font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
        self.objects=[];self.materials=[];self.curves=[];self.meshes=[];self.material_pool={}
    def clear(self):
        bpy=self.bpy
        for x in self.objects:bpy.data.objects.remove(x,do_unlink=True)
        for x in self.meshes:bpy.data.meshes.remove(x)
        for x in self.curves:bpy.data.curves.remove(x)
        for x in self.materials:bpy.data.materials.remove(x)
        self.objects=[];self.materials=[];self.curves=[];self.meshes=[]
    def build(self,canvas):
        bpy=self.bpy;self.clear();verts=[];faces=[];mindices=[];cache={};mats=[]
        def material(color,opacity):
            col=rgb(color);key=tuple(round(q,6) for q in col)+(round(opacity,5),)
            if key in cache:return cache[key]
            if key in self.material_pool:
                cache[key]=len(mats);mats.append(self.material_pool[key]);return cache[key]
            m=bpy.data.materials.new('Ink_%03d'%len(mats));m.use_nodes=True
            ns=m.node_tree.nodes;ns.clear();out=ns.new('ShaderNodeOutputMaterial');em=ns.new('ShaderNodeEmission')
            em.inputs['Color'].default_value=(*[srgb_to_linear(c) for c in col],1);em.inputs['Strength'].default_value=1
            if opacity<.9999:
                tr=ns.new('ShaderNodeBsdfTransparent');mix=ns.new('ShaderNodeMixShader');mix.inputs[0].default_value=opacity
                m.node_tree.links.new(tr.outputs[0],mix.inputs[1]);m.node_tree.links.new(em.outputs[0],mix.inputs[2]);m.node_tree.links.new(mix.outputs[0],out.inputs['Surface'])
            else:m.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
            cache[key]=len(mats);mats.append(m);self.material_pool[key]=m;return cache[key]
        def glow_material(cmd,z):
            # Smooth radial alpha, sampled from the actual image-plane position.
            # No concentric polygon bands and no external texture dependency.
            m=bpy.data.materials.new('SoftGlow');m.use_nodes=True
            ns=m.node_tree.nodes;ns.clear();lk=m.node_tree.links
            out=ns.new('ShaderNodeOutputMaterial');em=ns.new('ShaderNodeEmission')
            em.inputs['Color'].default_value=(*[srgb_to_linear(v) for v in rgb(cmd['color'])],1)
            em.inputs['Strength'].default_value=1
            tr=ns.new('ShaderNodeBsdfTransparent');mx=ns.new('ShaderNodeMixShader')
            pos=ns.new('ShaderNodeNewGeometry');dist=ns.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
            dist.inputs[1].default_value=((cmd['x']-540)*.01,(960-cmd['y'])*.01,z)
            lk.new(pos.outputs['Position'],dist.inputs[0])
            div=ns.new('ShaderNodeMath');div.operation='DIVIDE';div.inputs[1].default_value=max(.001,cmd['radius']*.01)
            lk.new(dist.outputs['Value'],div.inputs[0])
            sq=ns.new('ShaderNodeMath');sq.operation='MULTIPLY';lk.new(div.outputs[0],sq.inputs[0]);lk.new(div.outputs[0],sq.inputs[1])
            neg=ns.new('ShaderNodeMath');neg.operation='MULTIPLY';neg.inputs[1].default_value=-4;lk.new(sq.outputs[0],neg.inputs[0])
            exp=ns.new('ShaderNodeMath');exp.operation='EXPONENT';lk.new(neg.outputs[0],exp.inputs[0])
            cut=ns.new('ShaderNodeMath');cut.operation='SUBTRACT';cut.inputs[1].default_value=math.exp(-4);cut.use_clamp=True;lk.new(exp.outputs[0],cut.inputs[0])
            gain=ns.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=cmd['opacity']/(1-math.exp(-4));lk.new(cut.outputs[0],gain.inputs[0])
            lk.new(gain.outputs[0],mx.inputs[0]);lk.new(tr.outputs[0],mx.inputs[1]);lk.new(em.outputs[0],mx.inputs[2]);lk.new(mx.outputs[0],out.inputs['Surface'])
            mats.append(m);self.materials.append(m);return len(mats)-1
        def soft_light_material(cmd):
            # Geometry.Position in the same image plane as all V1 primitives.
            # Convert back to screen pixels and evaluate continuous masks.
            m=bpy.data.materials.new('SummitLight_'+cmd['mode']);m.use_nodes=True
            ns=m.node_tree.nodes;ns.clear();lk=m.node_tree.links
            out=ns.new('ShaderNodeOutputMaterial');em=ns.new('ShaderNodeEmission')
            em.inputs['Color'].default_value=(*[srgb_to_linear(v) for v in rgb(cmd['color'])],1)
            em.inputs['Strength'].default_value=1
            tr=ns.new('ShaderNodeBsdfTransparent');mx=ns.new('ShaderNodeMixShader')
            pos=ns.new('ShaderNodeNewGeometry');sep=ns.new('ShaderNodeSeparateXYZ')
            lk.new(pos.outputs['Position'],sep.inputs[0])
            def op(kind,a,b=None,clamp=False):
                n=ns.new('ShaderNodeMath');n.operation=kind;n.use_clamp=clamp
                for i,value in enumerate((a,b)):
                    if value is None:continue
                    if isinstance(value,(int,float)):n.inputs[i].default_value=value
                    else:lk.new(value,n.inputs[i])
                return n.outputs[0]
            x=op('ADD',op('MULTIPLY',sep.outputs['X'],100.),540.)
            y=op('ADD',op('MULTIPLY',sep.outputs['Y'],-100.),960.)
            def square(v):return op('MULTIPLY',v,v)
            def smooth01(v):
                t=op('ADD',v,0.,True)
                return op('MULTIPLY',square(t),op('SUBTRACT',3.,op('MULTIPLY',2.,t)))
            def soft_gaussian(r2,k=3.5):
                fall=op('EXPONENT',op('MULTIPLY',r2,-k))
                cutoff=math.exp(-k)
                return op('DIVIDE',op('SUBTRACT',fall,cutoff),1.-cutoff,True)
            if cmd['mode']=='pool':
                u=op('DIVIDE',op('SUBTRACT',x,cmd['x']),max(.01,cmd['rx']))
                v=op('DIVIDE',op('SUBTRACT',y,cmd['y']),max(.01,cmd['ry']))
                alpha=soft_gaussian(op('ADD',square(u),square(v)),3.5)
            elif cmd['mode']=='shaft':
                t=op('DIVIDE',op('SUBTRACT',y,cmd['y0']),max(.01,cmd['y1']-cmd['y0']),True)
                cx=op('ADD',cmd['x0'],op('MULTIPLY',cmd['x1']-cmd['x0'],t))
                w=op('ADD',cmd['w0'],op('MULTIPLY',cmd['w1']-cmd['w0'],t))
                u=op('DIVIDE',op('SUBTRACT',x,cx),w)
                edge=soft_gaussian(square(u),3.2)
                # Feather only the terminal edge so the light meets the pool.
                end=smooth01(op('DIVIDE',op('SUBTRACT',1.,t),.075))
                alpha=op('MULTIPLY',edge,end)
                alpha=op('MULTIPLY',alpha,op('ADD',.75,op('MULTIPLY',.25,t)))
            else:raise ValueError('Unknown soft light mask')
            alpha=op('MULTIPLY',alpha,cmd['opacity'])
            lk.new(alpha,mx.inputs[0]);lk.new(tr.outputs[0],mx.inputs[1]);lk.new(em.outputs[0],mx.inputs[2])
            lk.new(mx.outputs[0],out.inputs['Surface'])
            mats.append(m);self.materials.append(m);return len(mats)-1
        def poly(pts,z,mat):
            if len(pts)<3:return
            idx=len(verts);verts.extend(((x-540)*.01,(960-y)*.01,z) for x,y in pts)
            # Each primitive is convex or star-shaped; mesh ngons triangulate in Blender.
            faces.append(tuple(range(idx,idx+len(pts))));mindices.append(mat)
        def disc(x,y,r,z,mat):
            n=max(12,min(56,int(r*1.6)))
            poly([(x+math.cos(i*2*math.pi/n)*r,y+math.sin(i*2*math.pi/n)*r) for i in range(n)],z,mat)
        for rank,(_,cmd) in enumerate(canvas.sorted()):
            z=rank*.0002;mat=material(cmd['color'],cmd['opacity'])
            if cmd['kind']=='soft_light':
                poly(cmd['points'],z,soft_light_material(cmd))
            elif cmd['kind']=='glow':
                x,y,r=cmd['x'],cmd['y'],cmd['radius'];gm=glow_material(cmd,z)
                poly([(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r)],z,gm)
            elif cmd['kind']=='poly':poly(cmd['points'],z,mat)
            elif cmd['kind']=='line':
                p=cmd['points'];r=cmd['width']/2
                for a,b in zip(p,p[1:]):
                    dx,dy=b[0]-a[0],b[1]-a[1];d=math.hypot(dx,dy)
                    if d<.001:continue
                    nx,ny=-dy/d*r,dx/d*r
                    poly([(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)],z,mat)
                for x,y in p:disc(x,y,r,z,mat)
            elif cmd['kind']=='text':
                # Black outline is explicit offset glyph geometry behind the fill.
                def txt(color,offset,dz):
                    mi=material(color,cmd['opacity']);curve=bpy.data.curves.new('Label','FONT')
                    curve.body=cmd['text'];curve.size=cmd['size']*.0185;curve.align_x={'center':'CENTER','left':'LEFT','right':'RIGHT'}.get(cmd['anchor'],'CENTER')
                    curve.align_y='CENTER';curve.offset=offset*.01;curve.resolution_u=8
                    if cmd.get('brand',False):
                        curve.font=self.brand_font;curve.space_character=1.14
                    elif self.font:curve.font=self.font
                    ob=bpy.data.objects.new('Label',curve);self.scene.collection.objects.link(ob)
                    ob.location=((cmd['x']-540)*.01,(960-cmd['y'])*.01,z+dz);ob.rotation_euler[2]=-cmd.get('angle',0)
                    if cmd.get('label',True):ob.scale.y=.84
                    curve.materials.append(mats[mi]);self.objects.append(ob);self.curves.append(curve)
                if cmd.get('stroke') and cmd.get('stroke_width',0)>0:txt(cmd['stroke'],cmd['stroke_width'],0)
                txt(cmd['color'],0,.00005)
        mesh=bpy.data.meshes.new('Illustration');mesh.from_pydata(verts,[],faces);mesh.update()
        for m in mats:mesh.materials.append(m)
        for p,mi in zip(mesh.polygons,mindices):p.material_index=mi
        ob=bpy.data.objects.new('Illustration',mesh);self.scene.collection.objects.link(ob)
        self.objects.append(ob);self.meshes.append(mesh)
    def render(self,canvas,path,frame):
        self.build(canvas);self.scene.frame_set(frame+1);self.scene.cycles.seed=getattr(self,'base_seed',410731)+frame
        self.scene.render.filepath=str(path);self.bpy.ops.render.render(write_still=True)


def assemble_canvas(frame, variant='V1'):
    from stage import Stage
    from motion import root_progress,draw_characters
    from props import draw_props,draw_effects
    stage=Stage(frame,progress=root_progress(frame))
    camera=stage.camera() if callable(getattr(stage,'camera',None)) else getattr(stage,'camera',{})
    c=Canvas(camera)
    from still_rise_design import apply_stair_variant, draw_brand
    apply_stair_variant(stage,variant)
    stage.draw(c)
    # Source-like stage falloff is fixed to the image, so a camera close-up
    # cannot carry the dark base of the wall below the visible frame.
    from stage import _smooth_keys
    strength=_smooth_keys(frame,[(0,.04),(245,.08),(300,.64),(342,.64),(366,.10),(522,.10),(576,.50),(600,.66),(642,.58),(684,.08),(968,.08),(990,.4),(1021,.68),(1050,.35),(1080,.35),(1106,.35)])
    for j in range(60):
        y=1200+j*12;t=(j+.5)/60;alpha=round(strength*.30*t**1.25*255)/255
        c.emit('poly',-10,alpha,points=[(-2,y),(1082,y),(1082,y+12.1),(-2,y+12.1)],color='#000208')
    # Explicit per-object layers make draw order independent of call order.
    anchors=draw_characters(c,frame,stage)
    draw_props(c,frame,stage,anchors)
    draw_effects(c,frame,stage,anchors)
    # Keep names readable during close interactions. Only move a secondary
    # label when its measured screen-space box overlaps another name.
    names=[q for q in c.commands if q['kind']=='text' and q['text'] in {'DISCIPLINE','DISTRACTION','FEAR','DOUBT'}]
    names.sort(key=lambda q:0 if q['text']=='DISCIPLINE' else 1)
    placed=[]
    for q in names:
        half=len(q['text'])*q['size']*.31;origin=q['y']
        if -20<q['x']<1100 and 0<q['y']<1920:
            q['x']=max(half+14,min(1080-half-14,q['x']))
        def intersects(y):
            return any(abs(q['x']-x)<half+w+8 and abs(y-yy)<35 for x,yy,w in placed)
        if intersects(origin):
            direction=1 if q['text'] in {'DISTRACTION','DOUBT'} else -1
            for shift in (42*direction,84*direction,-42*direction,-84*direction):
                if not intersects(origin+shift):q['y']=origin+shift;break
        placed.append((q['x'],q['y'],half))
    draw_brand(c)
    if frame>=1090:
        fade=min(1.0,max(0.0,(frame-1090)/16));fade=fade*fade*(3-2*fade)
        c.overlay('#000000',fade)
    return c,anchors


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    ap=argparse.ArgumentParser();ap.add_argument('--config');ap.add_argument('--start',type=int,default=0);ap.add_argument('--end-exclusive',type=int,default=1);ap.add_argument('--frames');ap.add_argument('--output',required=True);ap.add_argument('--width',type=int);ap.add_argument('--debug-raster',action='store_true');ns=ap.parse_args(args)
    cfg=json.loads(Path(ns.config).read_text()) if ns.config else {}
    width=ns.width or cfg.get('width',1080);height=round(width*16/9);samples=cfg.get('samples',4)
    frames=[int(x) for x in ns.frames.split(',')] if ns.frames else list(range(ns.start,ns.end_exclusive))
    assert frames and len(frames)==len(set(frames)) and all(0<=x<1107 for x in frames)
    dest=Path(ns.output);dest.mkdir(parents=True,exist_ok=True)
    renderer=None if ns.debug_raster else BlenderCanvas(width,height,samples,threads=int(cfg.get('threads',4)))
    if renderer:renderer.base_seed=int(cfg.get('seed',410731))
    manifest={'task_id':cfg.get('task_id','discipline-stair-20261211'),'status':'rendering','source_frame_mapping':'blender=source+1','width':width,'height':height,'fps':30,'samples':samples,'frames':[],'reference_pixels_used':False,'variant':cfg.get('variant','V1'),'render_engine':'PIL_AUTHORING_PROOF' if ns.debug_raster else 'BLENDER_CYCLES_CPU'}
    for frame in frames:
        start=time.monotonic();c,anchors=assemble_canvas(frame,cfg.get('variant','V1'));p=dest/f'frame_{frame:06d}.png'
        if ns.debug_raster:
            from canvas import raster_debug
            raster_debug(c,p,width=width,supersample=2)
        else:renderer.render(c,p,frame)
        elapsed=time.monotonic()-start
        entry={'source_frame':frame,'file':p.name,'seconds':round(elapsed,4),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'commands':len(c.commands)}
        manifest['frames'].append(entry);(dest/'render_manifest.json').write_text(json.dumps(manifest,indent=2))
        print('FRAME_DONE '+json.dumps(entry),flush=True)
    manifest['status']='rendered_not_visually_approved';manifest['frame_count']=len(frames);manifest['blender_version']=None if ns.debug_raster else renderer.bpy.app.version_string
    (dest/'render_manifest.json').write_text(json.dumps(manifest,indent=2))

if __name__=='__main__':main()
