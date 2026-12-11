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
    labels = [q for q in c.commands if q['kind']=='text' and q['text'] in LABELS]
    labels.sort(key=lambda q: {'DISCIPLINE':0,'MOTIVATION':1,'DISTRACTION':2}[q['text']])
    occupied=[]
    body_boxes=[]
    for a in state.get('actors',{}).values():
        if a.get('opacity',1)<.05: continue
        p=a['pose'];hx,hy=c.point(p['head']);r=31*c.zoom
        body_boxes.append((hx-r,hy-r,hx+r,hy+r))
    # Reserve a stable band above the entire clock callback. A short smooth
    # transition happens before the throw and after the prop has fallen away;
    # labels must not chase the spinning clock or jump at each overlap.
    def ease(u):
        u=max(0,min(1,u));return u*u*(3-2*u)
    clock_band=ease((frame-838)/17)*(1-ease((frame-1008)/22))
    mirror_band=ease((frame-155)/10)*(1-ease((frame-245)/30))
    # Raise the companion label before the false reward materializes, then
    # return it smoothly after the cup has dissolved. The solid cup and its
    # handles also participate in the native glyph-bound avoidance.
    trophy_band=ease((frame-63)/12)*(1-ease((frame-140)/25))
    projectile_band=ease((frame-250)/13)*(1-ease((frame-335)/25))
    trophy=state.get('props',{}).get('trophy',{})
    trophy_top=None
    if trophy_band>0 and trophy.get('center') is not None:
        tx,ty=c.point(trophy['center'])
        trophy_top=ty-50*c.zoom
        if trophy.get('visible') and trophy.get('opacity',1)>.05 and frame<128:
            body_boxes.append((tx-69*c.zoom,ty-50*c.zoom,tx+69*c.zoom,ty+91*c.zoom))
    if projectile_band>0:
        for obstacle in state.get('props',{}).get('obstacles',[]):
            if obstacle.get('visible') and obstacle.get('opacity',1)>.05:
                ox,oy=c.point(obstacle['center']);radius=40*c.zoom
                if ox+radius>=0 and ox-radius<=1080 and oy+radius>=0 and oy-radius<=1920:
                    body_boxes.append((ox-radius,oy-radius,ox+radius,oy+radius))
    if mirror_band>0:
        mirror=state.get('props',{}).get('mirror',{})
        if mirror.get('visible') and frame<=238:
            mx,my=c.point(mirror['center'])
            body_boxes.append((mx-110*c.zoom,my-154*c.zoom,mx+110*c.zoom,my+178*c.zoom))
    if clock_band>0:
        clock=state.get('props',{}).get('clock',{})
        if clock.get('visible') and clock.get('opacity',1)>.05:
            px,py=c.point(clock['center']);pr=67*c.zoom
            body_boxes.append((px-pr,py-pr,px+pr,py+pr))
    def collision(box):
        l,t,r,b=box
        return any(l<rr+10 and r>ll-10 and t<bb+9 and b>tt-9 for ll,tt,rr,bb in occupied+body_boxes)
    for q in labels:
        q['size']=34
        w,h=_font_dimensions(q['text'],q['size']);w+=6;h+=6
        q['x']=max(24+w/2,min(980-w/2,q['x']))
        if trophy_top is not None and q['text']=='MOTIVATION':
            band=trophy_top-h/2-24
            q['y']+=(min(q['y'],band)-q['y'])*trophy_band
        if mirror_band>0 and q['text'] in {'DISCIPLINE','MOTIVATION'}:
            band={'DISCIPLINE':650,'MOTIVATION':580}[q['text']]
            q['y']+=(min(q['y'],band)-q['y'])*mirror_band
        if clock_band>0:
            band={'DISCIPLINE':690,'MOTIVATION':550,'DISTRACTION':420}[q['text']]
            q['y']+=(min(q['y'],band)-q['y'])*clock_band
        if projectile_band>0 and q['text'] in {'DISCIPLINE','MOTIVATION'}:
            # A short, stable left-side column keeps names near the climbers
            # while the three projectile routes cross their usual head labels.
            band={'DISCIPLINE':790,'MOTIVATION':720}[q['text']]
            target_x=max(24+w/2,140)
            q['x']+=(target_x-q['x'])*projectile_band
            q['y']+=(band-q['y'])*projectile_band
        origin=q['y']
        for d in (0,-42,-84,-126,-168,-210,-252,-294,-336,-378,-420,42,84):
            y=max(50,min(1680,origin+d));box=(q['x']-w/2,y-h/2,q['x']+w/2,y+h/2)
            if not collision(box):q['y']=y;occupied.append(box);break
        else:
            q['y']=110+len(occupied)*45
            box=(q['x']-w/2,q['y']-h/2,q['x']+w/2,q['y']+h/2)
            occupied.append(box)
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
