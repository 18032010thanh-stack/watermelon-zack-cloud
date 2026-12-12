"""EP01 production adapter; reuses the pinned Blender Cycles geometric backend."""
import argparse, hashlib, json, math, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from canvas import Canvas
from renderer_base import BlenderCanvas
from ep01_stage import EP01Stage
from ep01_contract import TASK_ID, FRAME_COUNT, FPS, SEED, REVISION, beat_at

LABELS = {'DISCIPLINE','MOTIVATION','DISTRACTION'}

def _font_dimensions(text, size):
    # Authoring layout uses measured glyph widths. Native geometry receives
    # its own post-build clamp in EP01BlenderCanvas below.
    try:
        from PIL import ImageFont
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', round(size))
        l,t,r,b = font.getbbox(text)
        return r-l,b-t
    except ImportError:
        widths={'DISCIPLINE':224.1,'MOTIVATION':240.3,'DISTRACTION':256.1}
        return widths.get(text, len(text)*size*.64)*(size/36),size*.76

def layout_labels(c, state, frame):
    # Labels belong to a visible actor, never a detached fixed column.
    occupied=[];body_boxes=[];heads={}
    for name,a in state.get('actors',{}).items():
        if a.get('opacity',1)<.05:continue
        hx,hy=c.point(a['pose']['head']);r=32*c.zoom
        heads[name.upper()]=(hx,hy)
        body_boxes.append((hx-r,hy-r,hx+r,hy+r))
        sx,sy=c.point(a['pose']['shoulder']);ix,iy=c.point(a['pose']['hip']);t=14*c.zoom
        body_boxes.append((min(sx,ix)-t,min(sy,iy)-t,max(sx,ix)+t,max(sy,iy)+t))
    for name,prop in state.get('props',{}).items():
        seq=prop if isinstance(prop,list) else [prop]
        for q in seq:
            if not isinstance(q,dict) or not q.get('visible') or q.get('opacity',1)<.05 or 'center' not in q:continue
            if name not in ('clock','trophy','mirror','obstacles'):continue
            x,y=c.point(q['center']);rx,ry={'clock':(67,67),'trophy':(69,91),'mirror':(110,178),'obstacles':(40,40)}[name]
            body_boxes.append((x-rx*c.zoom,y-ry*c.zoom,x+rx*c.zoom,y+ry*c.zoom))
    def collision(box):
        l,t,r,b=box
        return any(l<rr+8 and r>ll-8 and t<bb+8 and b>tt-8 for ll,tt,rr,bb in occupied+body_boxes)
    for q in list(c.commands):
        if q['kind']!='text' or q['text'] not in LABELS:continue
        hx,hy=heads.get(q['text'],(-10000,-10000))
        if not (35<hx<1045 and 0<hy<1920):c.commands.remove(q);continue
        q['size']=36
        w,h=_font_dimensions(q['text'],q['size']);w+=6;h+=6
        x=max(22+w/2,min(1010-w/2,hx));origin=hy-55*c.zoom-12
        candidates=[(x,origin+d) for d in (0,-40,-80,-120,-160,-200,-240)]
        candidates += [(max(22+w/2,min(1010-w/2,x+dx)),origin+dy) for dx,dy in ((-100,-40),(100,-40),(-150,-80),(150,-80))]
        for x,y in candidates:
            y=max(42,min(1750,y));box=(x-w/2,y-h/2,x+w/2,y+h/2)
            if not collision(box):q['x']=x;q['y']=y;occupied.append(box);break
        else:c.commands.remove(q)
    c.label_avoid_boxes=body_boxes

def assemble_canvas(frame, no_fx=False):
    from ep01_motion import root_progress, scene_state, draw_characters
    from ep01_props import draw_props, draw_effects
    st=EP01Stage(frame,root_progress(frame));c=Canvas(st.camera())
    st.draw(c)
    state=scene_state(frame,st)
    state['no_fx']=no_fx
    draw_characters(c,frame,st,state)
    draw_props(c,frame,st,state)
    if not no_fx:draw_effects(c,frame,st,state)
    else:c.commands=[q for q in c.commands if q['kind']!='glow' or q['layer']<0]
    layout_labels(c,state,frame)
    if frame>=1050:
        strength=min(1,max(0,(frame-1050)/10))
        c.emit('text',200,strength,x=510,y=365,text='MOTIVATION STARTS.',size=42,color='#E6C76C',anchor='center',stroke='#03050A',stroke_width=1.5,angle=0,label=True)
        c.emit('text',200,strength,x=510,y=425,text='DISCIPLINE CONTINUES.',size=42,color='#F9FAFF',anchor='center',stroke='#03050A',stroke_width=1.5,angle=0,label=True)
    if frame>=1098:
        u=min(1,(frame-1098)/8);c.overlay('#000000',u*u*(3-2*u))
    state['camera']=st.camera();state['beat']=beat_at(frame);state['frame']=frame
    return c,state

class EP01BlenderCanvas(BlenderCanvas):
    def build(self,canvas):
        super().build(canvas)
        bpy=self.bpy;bpy.context.view_layer.update()
        # Text curves have exact rendered font bounds. Clamp both outline and
        # fill as a group in camera space; do not change glyph size mid-shot.
        groups={}
        for ob in self.objects:
            if ob.type=='FONT' and ob.data.body in LABELS:
                groups.setdefault(ob.data.body,[]).append(ob)
        self.label_bounds={}
        from mathutils import Vector
        occupied=list(getattr(canvas,'label_avoid_boxes',[]))
        for text in ['DISCIPLINE','MOTIVATION','DISTRACTION']:
            obs=groups.get(text,[])
            if not obs:continue
            pts=[ob.matrix_world @ Vector(v) for ob in obs for v in ob.bound_box]
            l=min(v.x for v in pts)*100+540;r=max(v.x for v in pts)*100+540
            t=960-max(v.y for v in pts)*100;b=960-min(v.y for v in pts)*100
            dx=max(0,24-l)+min(0,980-r);dy=0
            for shift in (0,-45,-90,-135,-180,-225,-270,-315,-360,-405,45,90):
                if not any(l+dx<rr+8 and r+dx>ll-8 and t+shift<bb+8 and b+shift>tt-8 for ll,tt,rr,bb in occupied):dy=shift;break
            for ob in obs:ob.location.x+=dx/100;ob.location.y-=dy/100
            box=(l+dx,t+dy,r+dx,b+dy);occupied.append(box);self.label_bounds[text]=box

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    ap=argparse.ArgumentParser();ap.add_argument('--config');ap.add_argument('--start',type=int,default=0);ap.add_argument('--end-exclusive',type=int,default=1);ap.add_argument('--frames');ap.add_argument('--output',required=True);ap.add_argument('--width',type=int);ap.add_argument('--debug-raster',action='store_true');ap.add_argument('--no-fx',action='store_true');ns=ap.parse_args(args)
    cfg=json.loads(Path(ns.config).read_text()) if ns.config else {}
    width=ns.width or cfg.get('width',1080);height=round(width*16/9);samples=cfg.get('samples',32);no_fx=ns.no_fx or cfg.get('no_fx',False)
    frames=[int(x) for x in ns.frames.split(',')] if ns.frames else list(range(ns.start,ns.end_exclusive))
    assert frames and len(frames)==len(set(frames)) and all(0<=x<FRAME_COUNT for x in frames)
    dest=Path(ns.output);dest.mkdir(parents=True,exist_ok=True)
    renderer=None if ns.debug_raster else EP01BlenderCanvas(width,height,samples,threads=int(cfg.get('threads',4)))
    if renderer:renderer.base_seed=int(cfg.get('seed',SEED))
    manifest={'task_id':TASK_ID,'episode_revision':cfg.get('episode_revision',REVISION),'source_frame_mapping':'blender=source+1','width':width,'height':height,'fps':FPS,'samples':samples,'seed':cfg.get('seed',SEED),'frames':[],'reference_pixels_used':False,'no_fx':no_fx,'render_engine':'PIL_AUTHORING_PROOF' if ns.debug_raster else 'BLENDER_CYCLES_CPU','head_sha':os.environ.get('GITHUB_SHA')}
    for frame in frames:
        start=time.monotonic();c,state=assemble_canvas(frame,no_fx=no_fx);p=dest/f'frame_{frame:06d}.png'
        if ns.debug_raster:
            from canvas import raster_debug
            raster_debug(c,p,width=width,supersample=2)
        else:renderer.render(c,p,frame)
        entry={'source_frame':frame,'file':p.name,'seconds':round(time.monotonic()-start,4),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'commands':len(c.commands),'beat':state['beat'],'label_bounds':getattr(renderer,'label_bounds',None)}
        if cfg.get('paired_no_fx') and not no_fx:
            debugdir=dest/'no_fx';debugdir.mkdir(exist_ok=True)
            dc,_=assemble_canvas(frame,no_fx=True);dp=debugdir/p.name
            if ns.debug_raster:raster_debug(dc,dp,width=width,supersample=2)
            else:renderer.render(dc,dp,frame)
            entry['no_fx']={'file':'no_fx/'+p.name,'sha256':hashlib.sha256(dp.read_bytes()).hexdigest(),'bytes':dp.stat().st_size}
            entry['seconds_including_no_fx']=round(time.monotonic()-start,4)
        manifest['frames'].append(entry)
        (dest/'render_manifest.json').write_text(json.dumps(manifest,indent=2))
        print('FRAME_DONE '+json.dumps(entry),flush=True)
    manifest['status']='rendered_not_visually_approved';manifest['frame_count']=len(frames);manifest['blender_version']=None if ns.debug_raster else renderer.bpy.app.version_string
    (dest/'render_manifest.json').write_text(json.dumps(manifest,indent=2))

if __name__=='__main__':main()
