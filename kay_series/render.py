"""Native Blender render of authored geometry. No source MP4, copied motion, movie texture or image generation."""
import bpy,sys,os,math,json,argparse,hashlib,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from core.geometry import *
from core.rig import solve,draw,validate
from core.industrial import background,machinery,collapse
from core.brand import build_brand
from ep02.story import *
from ep02.pose import pose_at
from core.design_system import madness_fx,zone_at
from ep02.visual_props import draw_course_props,madness_particles
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def configure():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=W;scene.render.resolution_y=H;scene.render.resolution_percentage=100
    scene.render.fps=60;scene.render.fps_base=1;scene.frame_start=1;scene.frame_end=FRAMES
    sh=scene.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False
    sh.background_type='WORLD';scene.world.color=(0,0,0);scene.display.render_aa='FXAA'
    scene.view_settings.view_transform='Raw';scene.view_settings.look='None';scene.view_settings.exposure=0;scene.view_settings.gamma=1
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='8';scene.render.image_settings.compression=10
    scene.render.dither_intensity=0
    cam=bpy.data.cameras.new('FullCanvas_Orthographic');ob=bpy.data.objects.new(cam.name,cam);scene.collection.objects.link(ob);ob.location=(W/2,H/2,500);cam.type='ORTHO';cam.ortho_scale=H;cam.clip_end=1000;scene.camera=ob
    scene['project']='KAY EP02 THE COLLAPSE FOUNDATION V4';scene['method']='Procedural articulated stick figures and deterministic planar machinery; original story and assets'
    build_brand('THE COLLAPSE')
    return scene
class TextPool:
    def __init__(self):
        paths=['/usr/share/fonts/truetype/lato/Lato-Black.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
        self.font=bpy.data.fonts.load(next(p for p in paths if Path(p).exists()))
        self.objects={}
    def text(self,key,body,x,y,size,color,align='LEFT',z=85,offset=0):
        ob=self.objects.get(key)
        if ob is None:
            cu=bpy.data.curves.new(key,'FONT');cu.font=self.font;ob=bpy.data.objects.new(key,cu);bpy.context.collection.objects.link(ob);self.objects[key]=ob
        cu=ob.data;cu.body=body;cu.size=size;cu.align_x=align;cu.offset=offset
        ob.location=(x,H-y,z);ob.color=rgb(color);ob.hide_render=not bool(body)
        return ob
    def caption(self,key,body,x,y,color,size=26):
        self.text(key+'_outline',body,x,y,size,'#06080A','CENTER',83,1.6)
        self.text(key,body,x,y,size,color,'CENTER',84)
class MeshPool:
    def __init__(self):self.objects={}
    def update(self,b):
        for c,ob in self.objects.items():
            if c not in b.data:ob.hide_render=True
        for c,(verts,faces) in b.data.items():
            me=bpy.data.meshes.new('Planar_'+c[1:]);me.from_pydata(verts,[],faces);me.update()
            ob=self.objects.get(c)
            if ob is None:
                ob=bpy.data.objects.new('Material_'+c[1:],me);bpy.context.collection.objects.link(ob);self.objects[c]=ob;ob.color=rgb(c)
            else:
                old=ob.data;ob.data=me
                if old.users==0:bpy.data.meshes.remove(old)
            ob.hide_render=False
def compose(t,txt):
    b=Batch();b.rect(0,205,W,H-205,'#090A0D');states=[]
    for i in range(4):
        s=state(i,t);pose=pose_at(i,t);err=validate(pose);assert err<1e-5,(i,t,err)
        cx,cy,z=camera(i,t,s);l=Lane(b,i,cx,cy,z)
        fx=madness_fx(t) if i==0 else {'black':0,'tremor':0}
        rank_fade=.48 if s['rank'] and (i!=0 or t>=RANK_TIMES[0]+.3) else 0
        b.fade=1-(1-rank_fade)*(1-fx['black'])
        background(l,t,front(t,i))
        machinery(l,i,t,s,bridge_angle(i,t),lift_height(i,t),pose)
        collapse(l,t,front(t,i),lambda x:fall_time(x,i))
        draw_course_props(l,i,t,s,pose)
        b.fade=rank_fade
        if fx['black']>.97:
            b.fade=0;b.rect(l.box[0],l.box[1],l.box[2]-l.box[0],l.box[3]-l.box[1],'#030405',l.box)
        if not s['rank']:
            if i==0:madness_particles(l,pose,t,fx)
            draw(l,pose,PALETTE[i],s['visual_outline'],s['injured'])
        elif i==0 and t<RANK_TIMES[0]+.3:
            draw(l,pose,PALETTE[i],True,False)
        b.fade=0
        y=l.top;h=l.height
        b.rect(l.margin,y,W-2*l.margin,61,'#0B0D12')
        b.rect(l.margin,y+59,W-2*l.margin,2,'#242A33')
        b.rect(l.margin,y+h-2,W-2*l.margin,2,'#282E35')
        b.disk(l.margin+26,y+30,8,PALETTE[i],n=20)
        name='INSANITY' if i==0 and s['outline'] else NAMES[i]
        if name=='INSANITY':
            txt.text('ins_outline',name,l.margin+44,y+46,58,'#FFFFFF',z=89,offset=2.0)
            txt.text('label'+str(i),name,l.margin+44,y+46,58,'#0B0D12',z=90)
        else:
            if i==0:txt.text('ins_outline','',0,0,58,'#FFFFFF')
            txt.text('label'+str(i),name,l.margin+44,y+46,58,PALETTE[i],z=90)
        txt.text('rank'+str(i),s['rank'],W-l.margin-25,y+45,53,'#FFFFFF','RIGHT',90)
        # Speech belongs near the actor; the label strip remains a clear scoreboard.
        speech=s['caption'] if not s['rank'] and fx['black']<.25 else ''
        hx,hy=l.xy(pose['head']);size=43
        half=min(315,max(80,len(speech)*size*.29))
        sx=clamp(hx+135,l.margin+half+12,W-l.margin-half-12)
        sy=clamp(hy-27,y+102,y+h-27)
        if hy<y+119:sy=clamp(hy+21,y+112,y+h-27)
        txt.caption('speech'+str(i),speech,sx,sy,PALETTE[i],size)
        if i==0:
            title='INSANITY' if fx['black']>.62 else ''
            txt.text('state_reveal_outline',title,l.margin+35,y+h*.63,112,'#F4F4F4',z=94,offset=2.1)
            txt.text('state_reveal_inner',title,l.margin+35,y+h*.63,112,'#030405',z=95)
        states.append({'lane':i,'x':round(s['x'],3),'elev':round(s['elev'],3),'mode':s['mode'],'rank':s['rank'],'bone_error':err,'ik_clamp':max(pose['errors']),'zone':zone_at(s['x'])['id'],'visual_outline':s['visual_outline'],'state_black':round(fx['black'],4)})
    return b,states
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--frames',default='');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=0);p.add_argument('--step',type=int,default=1);p.add_argument('--scale',type=int,default=100);p.add_argument('--blend',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    ids=[int(n) for n in a.frames.split(',') if n] or list(range(a.start,a.end+1,a.step));assert ids and all(0<=n<FRAMES for n in ids)
    scene=configure();scene.render.resolution_percentage=a.scale;txt=TextPool();mp=MeshPool();rows=[];t0=time.monotonic()
    for n in ids:
        scene.frame_set(n+1);b,states=compose(n/60,txt);mp.update(b)
        scene.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True)
        rows.append({'frame':n,'shapes':b.shapes,'sha256':sha(scene.render.filepath),'states':states})
        if len(rows)%60==0 or len(ids)<25:print('RENDERED',n,len(rows),round(time.monotonic()-t0,2),flush=True)
    if a.blend:bpy.ops.wm.save_as_mainfile(filepath=str(out/'EP02_SCENE_SNAPSHOT.blend'),compress=True)
    receipt={'blender':bpy.app.version_string,'engine':scene.render.engine,'commit':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID'),'fps':60,'scale':a.scale,'no_input_video':True,'frames':rows,'seconds':time.monotonic()-t0}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
