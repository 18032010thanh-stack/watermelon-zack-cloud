"""THE HAMMER: original controllable Blender geometry and choreography, based ONLY on Kay V5."""
import bpy, math, sys, os, json, hashlib, importlib.util
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi, sqrt, floor, atan2, radians
ROOT=Path(__file__).resolve().parents[1]
FPS=60; N=2508; W=1080; H=1920
LANES=[379,377,375,378]; COLORS=['#FDFDFD','#E92951','#357EED','#FBC332']
FAR=['#949795','#94203F','#244F99','#A18125']
NAMES=['MADNESS','OBSESSION','DISCIPLINE','MOTIVATION']
RANKS=['','2ND','1ST','3RD']; FIN=[42.0,23.3,20.6,30.4]
OUT=Path(os.environ.get('KAY_OUT','output')).resolve()
OUT.mkdir(parents=True,exist_ok=True)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def window(t,a,b,r=.22):return smooth((t-a)/r)*smooth((b-t)/r)
def mix(a,b,u):return a+(b-a)*u
def curve(keys,t,linear=False):
    if t<=keys[0][0]:return keys[0][1]
    for (ta,a),(tb,b) in zip(keys,keys[1:]):
        if t<=tb:
            u=clamp((t-ta)/(tb-ta));return mix(a,b,u if linear else smooth(u))
    return keys[-1][1]
def rgba(h):
    if isinstance(h,(tuple,list)):return tuple(h)+(1,) if len(h)==3 else tuple(h)
    h=h.lstrip('#');return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))+(1,)
def shade(h,k):return tuple(clamp(v*k) for v in rgba(h)[:3])
def mesh(name,verts,faces,c,z=0):
    m=bpy.data.meshes.new(name);m.from_pydata([(float(x),float(y),z) for x,y in verts],[],faces);m.update()
    ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob);ob.color=rgba(c);return ob
def poly(n,vs,c,z):return mesh(n,vs,[tuple(range(len(vs)))],c,z)
def rect(n,x,y,w,h,c,z):return poly(n,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,z)
def disk(n,x,y,r,c,z,sx=1,sy=1,num=40):
    return poly(n,[(x+r*sx*cos(2*pi*k/num),y+r*sy*sin(2*pi*k/num)) for k in range(num)],c,z)
def bolt(x,y,z=5,r=3):
    disk('bolt shadow',x,y,r+1.2,'#11151B',z);disk('bolt steel',x,y,r,'#737D88',z+.1)
    disk('bolt inset',x+.5,y-.5,r*.56,'#353D48',z+.2)
    rect('bolt slot',x-r*.6,y-.5,r*1.2,1,'#1B222A',z+.3)
def bevel(n,x,y,w,h,c='#39414B',z=3,b=5):
    rect(n,x,y,w,h,'#12161D',z)
    poly(n+' face',[(x+b,y+b),(x+w-b,y+b),(x+w-b,y+h-b),(x+b,y+h-b)],c,z+.1)
    poly(n+' top bevel',[(x,y+h),(x+w,y+h),(x+w-b,y+h-b),(x+b,y+h-b)],shade(c,1.45),z+.2)
    poly(n+' left bevel',[(x,y),(x+b,y+b),(x+b,y+h-b),(x,y+h)],shade(c,1.2),z+.2)
    poly(n+' lower bevel',[(x,y),(x+w,y),(x+w-b,y+b),(x+b,y+b)],shade(c,.66),z+.2)
def parent_group(name,items):
    ob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(ob)
    for x in items:x.parent=ob
    return ob
def text_obj(n,txt,x,y,h,c,z=30,maxw=600,font=None):
    cu=bpy.data.curves.new(n,'FONT');cu.body=txt if txt.strip() else ('1ST' if n=='rank' else 'Watch the signal.');cu.font=font or FONT;cu.align_x='LEFT'
    ob=bpy.data.objects.new(n,cu);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.color=rgba(c)
    bpy.context.view_layer.update();k=h/max(ob.dimensions.y,.001);ob.scale=(min(k,maxw/max(ob.dimensions.x,.001)),k,k);cu.body=txt
    return ob
def settext(ob,txt):ob.data.body=txt
def segment(name,length,width,c,z):
    r=width/2;pts=[]
    for i in range(17):
        a=-pi/2+pi*i/16;pts.append((length+r*cos(a),r*sin(a)))
    for i in range(17):
        a=pi/2+pi*i/16;pts.append((r*cos(a),r*sin(a)))
    return poly(name,pts,c,z)
def place(ob,a,b,nom):
    d=b-a;ob.location.x=a.x;ob.location.y=a.y;ob.rotation_euler.z=atan2(d.y,d.x);ob.scale.x=max(.001,d.length/nom)
def ik(a,b,l1,l2,bend):
    d=b-a;L=d.length;u=d.normalized() if L>.001 else Vector((0,-1))
    q=clamp(L,abs(l1-l2)+.01,l1+l2-.01);end=a+u*q
    j=(l1*l1-l2*l2+q*q)/(2*q)
    return a+u*j+Vector((-u.y,u.x))*sqrt(max(0,l1*l1-j*j))*bend,end
def scene_config():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.frame_start=1;s.frame_end=N
    s.display.shading.light='FLAT';s.display.shading.color_type='OBJECT'
    s.display.shading.show_shadows=False;s.display.shading.show_cavity=False
    s.display.shading.show_object_outline=False;s.display.shading.show_specular_highlight=False
    s.display.shading.background_type='WORLD';s.world.color=(0,0,0)
    s.display.render_aa='16';s.view_settings.view_transform='Raw';s.view_settings.look='None'
    s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=15
    cam=bpy.data.cameras.new('Kay portrait ortho');ob=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(ob)
    cam.type='ORTHO';cam.ortho_scale=H;cam.clip_end=3000;ob.location=(W/2,H/2,1000);s.camera=ob
    return s
FONT=None
def header():
    # Reuse the exact approved pose and header construction, with new title only.
    spec=importlib.util.spec_from_file_location('approved_kay_mascot',ROOT/'kay_mascot/render.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    before=set(bpy.data.objects)
    m.rect('Background',0,0,W,205,'#101115',0)
    for i in range(205):
        c=round(10+8*(1-i/205));m.rect('BackgroundGradient',0,i,W,1,'#%02x%02x%02x'%(c,c+1,c+4),.1)
    m.rect('BottomRule',0,0,W,2,'#2A2D35',.2);m.rect('OrangeRule',30,29,6,153,m.ORANGE,.3)
    m.label('MainTitle','THE HAMMER',53,91,56,m.ORANGE,1,maxw=560)
    m.label('Subtitle','4 MINDSETS. 1 THREAT.',55,43,26,'#EDEDF0',1,maxw=380)
    m.label('ChannelWordmark','Kay',956,164,35,m.WHITE,1,align='CENTER',maxw=105)
    kx=926;ky=10;kh=67;stem=15
    m.rect('K_stem',kx,ky,stem,kh,m.KGRAY,1)
    m.mesh('K_upper',[(kx+stem,ky+kh*.48),(kx+42,ky+kh),(kx+62,ky+kh),(kx+stem+12,ky+kh*.53),(kx+stem,ky+kh*.33)],[(0,1,2,3,4)],m.KGRAY,1)
    m.mesh('K_lower',[(kx+stem,ky+kh*.5),(kx+stem+13,ky+kh*.53),(kx+64,ky),(kx+44,ky),(kx+stem,ky+kh*.31)],[(0,1,2,3,4)],m.KGRAY,1)
    m.build_pose(m.POSES[4],kx+stem/2,ky+kh+3.7)
    for ob in set(bpy.data.objects)-before:ob.location.y+=1715
    rect('Bottom matte',0,0,W,200,'#090A0D',.3)
PATHS=[
 [(0,230),(3.2,365),(6.7,365),(8.1,295),(9.6,278),(10.6,278),(13.1,365),(14.5,365),(14.82,344),(15.35,350),(16,365),(18.2,292),(20.6,344),(31.8,344),(32.4,344),(36.0,850),(38.6,800),(41.8,800)],
 [(0,242),(2.8,350),(4.5,288),(5.3,288),(7.0,350),(8.1,350),(9.6,300),(11.6,300),(13.4,350),(14.2,350),(15.4,302),(18.8,302),(19.7,367),(21.45,793),(23.1,935),(41.8,935)],
 [(0,220),(4.5,320),(7.2,320),(10,320),(13,350),(15.7,350),(18.8,770),(20.4,935),(41.8,935)],
 [(0,243),(4.4,354),(7.9,350),(8.65,360),(9.10,360),(9.34,338),(10.5,272),(14.0,272),(16.7,272),(18.6,350),(20.2,292),(22.3,350),(25.2,350),(28.8,777),(30.2,935),(41.8,935)]
]
# Hammer underside clearance (above floor). All crossings use independently phased open windows.
PRESS=[
 [(0,242),(.38,2),(.75,2),(1.8,242),(3.3,242),(3.65,2),(4.15,2),(5.5,242),(6.4,242),(6.7,2),(7.25,2),(8.5,242),(10.0,242),(10.4,2),(10.75,2),(12.0,242),(14.1,242),(14.5,2),(15.35,2),(16.8,242),(18,242),(18.35,2),(18.75,2),(20,242),(21,242),(21.32,2),(21.65,2),(22.8,242),(23.6,242),(23.9,2),(24.25,2),(25.15,242),(25.75,242),(26.05,2),(26.4,2),(27.3,242),(27.7,242),(28.0,2),(28.35,2),(29.6,242),(41.8,242)],
 [(0,242),(.38,2),(.75,2),(1.7,242),(2.7,242),(3.03,2),(3.45,2),(4.45,242),(5.9,242),(6.22,2),(6.6,2),(7.7,242),(8.1,242),(8.4,2),(8.8,2),(9.9,242),(11,242),(11.3,2),(11.7,2),(12.7,242),(13.3,242),(13.6,2),(14.0,2),(15,242),(16,242),(16.3,2),(16.6,2),(17.5,242),(18.2,242),(18.48,2),(18.76,2),(19.55,242),(21.6,242),(21.9,2),(22.2,2),(23.0,242)],
 [(0,242),(.38,2),(.75,2),(1.8,242),(3.1,242),(3.45,2),(3.9,2),(5.2,242),(6.5,242),(6.9,2),(7.3,2),(8.8,242),(9.22,2),(9.7,2),(11.1,242),(12.2,242),(12.5,2),(12.95,2),(14.3,242),(14.7,2),(15.1,2),(15.65,242),(19.1,242),(19.45,2),(19.8,2),(20.8,242)],
 [(0,242),(.38,2),(.75,2),(1.8,242),(3.3,242),(3.65,2),(4.15,2),(5.5,242),(6.8,242),(7.13,2),(7.5,2),(8.55,242),(8.95,2),(9.45,2),(10.7,242),(12.0,242),(12.35,2),(12.8,2),(14,242),(15.0,242),(15.35,2),(15.75,2),(16.9,242),(18.0,242),(18.35,2),(18.7,2),(19.8,242),(20.5,242),(20.85,2),(21.2,2),(22.25,242),(23,242),(23.3,2),(23.7,2),(24.6,242),(24.95,2),(25.25,2),(25.65,242),(29.05,242),(29.4,2),(29.8,2),(30.8,242)]
]
def clearance(i,t):
    keys=PRESS[i]
    if t>keys[-1][0] and i:
        # Hold final open state, rather than a discontinuous reset of the piston.
        return keys[-1][1]
    return curve(keys,t)
def movement(i,t):
    p=PATHS[i];x=curve(p,t);vel=(curve(p,t+.005)-curve(p,t-.005))/.01
    # A displacement-based gait phase uses stance anchors, not a constant-rate run loop.
    for (a,xa),(b,xb) in zip(p,p[1:]):
        if a<=t<=b:
            sign=1 if xb>=xa else -1;return x,vel,abs(x-xa),sign,abs(xb-xa)/(b-a)
    return x,vel,0,1,0
class Character:
    def __init__(self,i):
        self.i=i;self.c=COLORS[i];self.f=FAR[i];self.parts=[]
        self.seg={};self.out={}
        for n,l,z,col in [('far_thigh',46,16,self.f),('far_shin',46,16.1,self.f),('far_arm',43,16.2,self.f),('far_fore',42,16.3,self.f),('torso',70,17,self.c),('near_thigh',46,18,self.c),('near_shin',46,18.1,self.c),('near_arm',43,18.2,self.c),('near_fore',42,18.3,self.c)]:
            self.seg[n]=(segment(n,l,8.5,col,z),l,col);self.out[n]=segment(n+' outline',l,12.2,'#F7F7F3',z-.05);self.out[n].hide_render=True
        r=14.2 if i==1 else (17.6 if i==3 else 18.2)
        self.head=disk('head',0,0,r,self.c,19);self.houtline=disk('head outline',0,0,r+2,'#F7F7F3',18.95);self.houtline.hide_render=True
        self.parts=[v[0] for v in self.seg.values()]+list(self.out.values())+[self.head,self.houtline]
    def update(self,t,F):
        i=self.i;x,v,dist,sgn,avg=movement(i,t);speed=abs(v)
        walk=clamp(speed/35);running=clamp((speed-95)/95);gait=clamp((avg-55)/100)
        direction=sgn if speed>3 else (-1 if i==0 and t>36 else 1)
        hip_y=F+86+2*sin(dist/80*2*pi)*walk+0.85*sin(t*2.8+i*.9)*(1-walk)
        lean=direction*(4+13*running)*walk+[-4,10,2,-3][i]*(1-walk)
        crouch=0;fall=0;climb=0;reach=None;carry=False
        if i==0:
            crouch=curve([(0,0),(6.1,0),(6.9,.48),(8.1,.65),(9.3,.3),(10.1,.54),(10.7,0),(13.1,.15),(14.45,.5),(16,.4),(18.2,0)],t)
            if 3.6<t<6.55:reach=(400,F+curve([(3.6,111),(5.5,145),(6.55,98)],t));lean=15
            if 9.65<=t<15.65:
                carry=True
                reach=(curve([(9.65,286),(10.15,286),(10.6,340),(13.1,408),(14.45,408),(15.65,402)],t),F+curve([(9.65,9),(10.15,23),(10.6,112),(13.1,115),(15.0,100),(15.65,90)],t))
            if 20.6<=t<=31.8:
                climb=curve([(20.6,0),(21.1,0),(25.8,1),(28.9,1),(31.8,0)],t);lean=4;hip_y=F+84+89*climb
                reach=(362,F+min(177,hip_y-F+70))
                if 26.6<=t<=28.9:
                    # The wrist and the lever tip use the same angle and anchor.
                    turn=curve([(0,0),(26.6,0),(28.35,1),(41.8,1)],t)
                    a=mix(1.1,-.65,turn);reach=(351+20*cos(a),F+218+20*sin(a))
        if i==0 and t>38.6:reach=(x-46,F+168+4*sin((t-38.6)*2));lean=-5
        if i==1:
            crouch=curve([(0,.24),(2.4,.16),(3.05,.63),(4.5,0),(6.9,.18),(8.35,.72),(9.6,0),(13.55,.55),(15.4,0),(18.8,.26),(19.5,.15),(21.0,0)],t)
        if i==2:
            crouch=curve([(0,0),(5.0,0),(6.8,.48),(7.6,.32),(8.3,0),(15.2,.1),(16.0,0)],t)
            if 6.0<t<7.6:reach=(x+54,F+28);lean=22
            if 10.0<t<12.5:reach=(x+48,F+151);lean=8
        if i==3:
            crouch=curve([(0,0),(8.0,.1),(9.0,.4),(10.5,.96),(13.7,.96),(15.7,.62),(16.7,0),(20.1,.2),(24,.24),(25.4,0)],t)
            fall=curve([(0,0),(9.10,0),(9.55,.5),(10.5,1),(13.7,1),(16.0,0)],t)
        hip_y-=30*crouch
        if i==0:
            pickup=curve([(0,0),(9.0,0),(9.65,1),(10.15,1),(10.6,0)],t)
            hip_y=mix(hip_y,F+39,pickup);lean=mix(lean,63,pickup)
        if fall>.01:hip_y=mix(hip_y,F+19,fall);lean=mix(lean,-83,fall)
        # Weight shifts, anticipation and recovery are lane-specific, not a shared idle pose.
        if i==1:lean+=direction*5*window(t,17.5,19.45,.45)
        if i==2:lean-=5*window(t,12.2,15.5,.5)
        if i==3:lean+=5*window(t,16.0,18.0,.45)
        finished=i!=0 and t>=FIN[i]
        if finished:hip_y=F+87+.75*sin(t*2.3+i);lean=[0,-4,2,-5][i]
        hip=Vector((x,hip_y));shoulder=hip+Vector((70*sin(radians(lean)),70*cos(radians(lean))))
        neck=[26,22,26,25][i]
        head=shoulder+Vector((neck*sin(radians(lean*.65)),neck*cos(radians(lean*.65))))
        joints={}
        stride=mix(87,136,gait);stance=mix(.64,.49,gait)
        for j,prefix in enumerate(('near','far')):
            phase=(dist/stride+j*.5)%1
            if phase<stance:rx=(stance*.5-phase)*stride;lift=0
            else:
                u=(phase-stance)/(1-stance);rx=mix(-stance*stride*.5,stance*stride*.5,smooth(u));lift=sin(pi*u)*mix(16,32,running)
            foot=Vector((x+mix((j-.5)*25,rx*direction,walk),F+4+lift*walk))
            if fall>.01:foot=Vector((x+mix((j-.5)*19,54+j*19,fall),F+4+12*fall))
            if climb>.001:
                q=climb*1.85+j*.5;u=q-floor(q)
                rung=12+48*floor(q)+48*smooth((u-.58)/.42)
                foot=Vector((x+(-9 if j==0 else 13),F+mix(4,rung,smooth(climb*12))))
            knee,foot=ik(hip,foot,46,46,direction if fall<.5 else -direction)
            a=2*pi*phase;armx=-cos(a)*mix(18,33,running)*direction*walk
            wrist=shoulder+Vector((armx+direction*(12+9*crouch),-mix(72,45,running)+sin(a)*9*walk))
            if reach and j==0:wrist=Vector(reach)
            if carry and j==1:wrist=Vector((reach[0]-27,reach[1]-15))
            if climb>.001 and j==1:wrist=Vector((x-12,F+min(174,hip_y-F+52)))
            if fall>.05:wrist=Vector((shoulder.x-24*j+17, F+8+8*j))
            if (reach and j==0) or carry or climb>.001 or fall>.05:
                elbow,wrist=ik(shoulder,wrist,43,42,(-direction if i==0 and j==0 and 3.6<t<6.55 else (direction if j==0 else -direction)))
            else:
                # Free swing: elbow flexes forward, arms oppose the advancing leg.
                idle_a=(-16 if j==0 else 12)+[0,-8,4,6][i]
                idle_b=(42 if j==0 else 12)+[0,14,-7,3][i]
                if i==0 and j==1:
                    tuck=window(t,3.6,6.55,.24)
                    idle_a=mix(idle_a,-35,tuck);idle_b=mix(idle_b,20,tuck)
                aa=radians(direction*mix(idle_a,-cos(a)*mix(24,45,running)-3,walk))
                bb=aa+radians(direction*mix(idle_b,mix(19,79,running),walk))
                elbow=shoulder+Vector((43*sin(aa),-43*cos(aa)))
                wrist=elbow+Vector((42*sin(bb),-42*cos(bb)))
                # Distinct visual acting during pauses, safely away from the press core.
                gesture=0;target=None
                if i==1 and j==0:
                    gesture=max(window(t,4.55,5.28),window(t,10.05,11.5),window(t,16.35,18.7,.5))
                    target=shoulder+Vector((22,-5))
                if i==2 and j==0:
                    gesture=window(t,12.5,15.25,.4);target=shoulder+Vector((14,13))
                if i==3:
                    gesture=max(window(t,0.6,2.3,.32),window(t,22.1,24.8,.4))
                    target=shoulder+Vector((27 if j==0 else -26,27 if j==0 else 13))
                if i==0 and j==0:
                    gesture=max(window(t,8.0,9.0),window(t,18.3,20.4,.4))
                    target=shoulder+Vector((-22,16))
                if finished:
                    gesture=window(t,FIN[i]+.15,FIN[i]+1.65,.3)
                    target=shoulder+Vector((26 if j==0 else -15,22 if i==3 and j==0 else -22))
                if target is not None and gesture>.001:
                    target=wrist.lerp(target,gesture)
                    elbow,wrist=ik(shoulder,target,43,42,-direction if j==0 else direction)
            joints[prefix+'_thigh']=(hip,knee);joints[prefix+'_shin']=(knee,foot)
            joints[prefix+'_arm']=(shoulder,elbow);joints[prefix+'_fore']=(elbow,wrist)
        joints['torso']=(hip,shoulder)
        if os.environ.get('KAY_CONTINUITY_PATCH')=='1':
            if not hasattr(self,'continuity'):
                spec=importlib.util.spec_from_file_location('kay_continuity',ROOT/'kay_hammer/continuity.py')
                self.continuity=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.continuity)
            head=self.continuity.apply(joints,i,round(t*FPS),head)
            if os.environ.get('KAY_LEG_PATCH')=='1':self.continuity.apply_legs(joints,i,round(t*FPS))
        ins=i==0 and t>=28.85
        hidden=False
        for name,(a,b) in joints.items():
            ob,l,col=self.seg[name];place(ob,a,b,l);place(self.out[name],a,b,l)
            ob.color=rgba('#121418' if ins else col);ob.hide_render=hidden;self.out[name].hide_render=hidden or not ins
        self.head.location.x=head.x;self.head.location.y=head.y;self.head.color=rgba('#101114' if ins else self.c);self.head.hide_render=hidden
        self.houtline.location.x=head.x;self.houtline.location.y=head.y;self.houtline.hide_render=hidden or not ins
        return {'x':x,'hip':list(hip),'head':list(head),'joints':{n:[list(a),list(b)] for n,(a,b) in joints.items()},'hidden':hidden,'speed':v}
class Lane:
    def __init__(self,i,y,h):
        self.i=i;self.y=y;self.h=h;F=y+24;self.F=F;top=y+h-52
        rect('lane matte',0,y,W,h,'#090A0D',0)
        rect('room frame',54,y+5,972,h-57,'#10151D',.3)
        # New native art system, reference-derived lighting and geometry (not reference footage).
        import importlib.util
        spec=importlib.util.spec_from_file_location('kay_art_r05',ROOT/'kay_hammer/art_r05.py')
        art=importlib.util.module_from_spec(spec);spec.loader.exec_module(art)
        self.room=art.RoomArt(i,y,h,globals())
        text_obj('exit label','EXIT',918,F+238,12,'#CBC5AF',3.3,maxw=65)
        # Fixed press frame: columns, rail slots, rivets, grating, motor casing and warning plate.
        for x in (394,658):
            bevel('column base',x-11,F,35,top-F-8,'#3A424E',4,5)
            rect('guide channel',x+1,F+18,13,top-F-44,'#141921',4.4)
            rect('guide shine',x+1,F+18,2,top-F-44,'#6C7783',4.5)
            for yy in (F+12,F+58,top-40,top-17):bolt(x+17,yy,4.7,3.8)
        bevel('upper beam',378,top-27,319,27,'#424D5A',5,5)
        bevel('hydraulic head mount',480,top-41,115,34,'#313B47',5,5)
        for x in (395,419,665,683):bolt(x,top-14,5.8,3.4)
        rect('press anvil',410,F-2,248,9,'#3B444B',4.2)
        for j in range(12):
            x=412+j*20
            poly('hazard stripe',[(x,F-2),(x+10,F-2),(x+18,F+6),(x+8,F+6)],'#9D7A35',4.4)
        # Pressure indicator and ladder for the Madness override.
        bevel('control enclosure',317,F+175,62,55,'#38444D',4,4)
        rect('control screen',325,F+202,46,21,'#0F171C',4.6)
        self.light=disk('status indicator',334,F+188,5,'#E54931',5.2)
        disk('status ring',351,F+188,5,'#29343D',5.2)
        for x in (321,365):bolt(x,F+181,5.0,2.3)
        for x in (324,362):rect('ladder vertical',x,F,4,174,'#525D68',3.2)
        for j in range(7):rect('ladder rung',324,F+12+j*24,42,4,'#626C75',3.3)
        self.lever=segment('override lever',20,6,'#9BA6AF',6.5)
        self.lock_pins=[rect('mechanical safety lock',0,0,35,8,'#93A2AD',9),rect('mechanical safety lock',0,0,35,8,'#93A2AD',9)]
        self.lock_indicators=[rect('lock indicator',0,0,22,3,'#6FE2A3',9.1),rect('lock indicator',0,0,22,3,'#6FE2A3',9.1)]
        self.lock_label=text_obj('lock screen','LOCKED',326,F+207,7,'#6FE2A3',9,maxw=44)
        self.lock_label.hide_render=True
        # Head assembly animated as a single rigid body. Piston is independently extensible.
        old=set(bpy.data.objects)
        bevel('press head',413,0,243,56,'#424A55',7,6)
        bevel('press face',422,10,225,35,'#353F4B',7.4,4)
        rect('press bottom edge',414,0,241,5,'#77818B',7.7)
        rect('press bottom shadow',415,5,239,3,'#11161D',7.8)
        for x in (431,470,599,638):
            bolt(x,27,8.1,6)
        for j in range(7):
            x=491+j*13
            rect('vent slit',x,18,5,19,'#1B222B',8.0)
            rect('vent rim',x,36,5,1,'#717B86',8.1)
        for x in (418,650):
            rect('slide shoe',x-5,7,10,42,'#67727E',7.8)
        # Steel strike plate and angled ribs make the moving part readable even when retracted.
        for x,sgn in [(434,1),(636,-1)]:
            poly('reinforcing cheek',[(x-9,9),(x+9,9),(x+sgn*14,46),(x-sgn*5,46)],'#53606C',7.9)
            poly('cheek bevel',[(x-9,9),(x-6,12),(x+sgn*14,46),(x+sgn*11,43)],'#7A8792',8.0)
        rect('strike plate',420,0,229,4,'#9FA8AF',8.2)
        for j in range(10):
            x=434+j*20
            poly('lower warning stripe',[(x,5),(x+10,5),(x+14,11),(x+4,11)],'#997239',8.3)
        self.hammer=parent_group('PRESS_HEAD_RIG',set(bpy.data.objects)-old)
        self.piston=rect('piston shaft',522,0,28,1,'#A0A9B3',6)
        self.piston_dark=rect('piston shadow',522,0,7,1,'#626C78',6.1)
        self.piston_hi=rect('piston highlight',545,0,3,1,'#D0D5DA',6.2)
        self.top=top
        self.alerts=[]
        for x in (406,656):
            for j in range(5):
                ob=rect('rail reflected alert',x-1+j*1.5,F+13,1.6,top-F-48,'#303942',6.6)
                self.alerts.append((ob,j))
        self.warning=disk('warning beacon',684,top-14,5.8,'#8A3728',7)
        self.warning_core=disk('warning beacon core',684,top-14,2.9,'#D8623E',7.1)
        # Shadow pool under machine and impact fragments.
        self.shadow=disk('press floor shadow',534,F+5,121,'#10151B',4.7,sy=.055)
        self.fx=[segment('impact spark',12,2.4,'#F1AE60',14) for j in range(12)]
        self.dust=[disk('impact dust',0,0,3.5,'#747982',13) for j in range(8)]
        self.bar1=segment('steel tool A',68,7,'#A1ABB5',15)
        self.bar2=segment('steel tool B',68,7,'#697681',15)
        self.probe=rect('test block',0,0,24,17,'#687784',14)
        self.probe_face=rect('test block bevel',0,0,22,3,'#A7B1B8',14.1)
        self.eject=rect('ejected steel fragment',-12,-6,24,12,'#717D87',14.5)
        self.character=Character(i)
        self.label=text_obj('lane label',NAMES[i],98,y+h-36,31,COLORS[i],30,maxw=435)
        disk('lane label dot',80,y+h-24,6,COLORS[i],30)
        bpy.context.view_layer.update()
        self.rank=text_obj('rank',' ',self.label.location.x+self.label.dimensions.x+17,y+h-33,17,'#F1F2F5',30,maxw=100)
        self.caption=text_obj('story caption',' ',95,top-65,18,'#F0F0F0',22,maxw=285)
        self.caption_shadow=text_obj('caption shadow',' ',96.3,top-66.5,18,'#101217',21.9,maxw=285)
        self.flash=rect('override flash',54,y+5,972,h-57,'#F3F3EA',15.5);self.flash.hide_render=True
        self.lastcaption=None
    def update(self,t):
        i=self.i;F=self.F;c=clearance(i,t);self.hammer.location.y=F+c
        a=F+c+55;b=self.top-31
        for ob in [self.piston,self.piston_dark,self.piston_hi]:ob.location.y=a;ob.scale.y=max(1,b-a)
        safe=c>225;self.light.color=rgba('#59AC82' if safe else '#E54931')
        danger=clamp((215-c)/170)
        lock=curve([(0,0),(29.48,0),(29.88,1),(41.8,1)],t) if i==0 else 0
        for j,(pin,led) in enumerate(zip(self.lock_pins,self.lock_indicators)):
            direction=1 if j==0 else -1;px=404 if j==0 else 665
            for ob,yy in [(pin,F+234),(led,F+236)]:
                ob.hide_render=lock<.005;ob.location.x=px;ob.location.y=yy;ob.scale.x=direction*max(.001,lock)
        self.lock_label.hide_render=lock<.98
        self.warning.color=rgba((mix(.17,.64,danger),mix(.20,.18,danger),mix(.23,.10,danger)))
        self.warning_core.color=rgba('#6FE2A3' if lock>.98 else (mix(.24,.99,danger),mix(.33,.38,danger),mix(.31,.14,danger)))
        for ob,j in self.alerts:
            glow=danger*(1-j/5)*.75
            ob.color=rgba((mix(.20,.68,glow),mix(.25,.27,glow),mix(.29,.17,glow)))
        l=curve([(0,0),(26.6,0),(28.35,1),(41.8,1)],t) if i==0 else 0
        place(self.lever,Vector((351,F+218)),Vector((351+20*cos(mix(1.1,-.65,l)),F+218+20*sin(mix(1.1,-.65,l)))),20)
        info=self.character.update(t,F)
        arrival=(36.1 if i==0 else FIN[i]-.65)
        open_amt=curve([(0,0),(arrival,0),(arrival+.55,1),(42,1)],t)
        if os.environ.get('AUDIT_ONLY')!='1':self.room.update(t,open_amt,info['x'],info['hip'][1],True)
        # Props follow wrist contact rather than detached screen-space motion.
        self.bar1.hide_render=self.bar2.hide_render=i!=0
        if i==0:
            if t<9.65:A=Vector((218,F+9));B=Vector((286,F+9));C=Vector((354,F+9))
            elif t<15.65:
                B=Vector(info['joints']['near_fore'][1]);angle=curve([(9.65,0),(10.6,1.1),(13.1,.14),(14.45,.14),(15.0,-.58),(15.65,-.48)],t)
                A=B-Vector((68*cos(angle),68*sin(angle)));a2=angle+(0 if t<14.5 else 1.05*smooth((t-14.5)/.5));C=B+Vector((68*cos(a2),68*sin(a2)))
            else:
                dt=max(0,t-15.65);B=Vector((402,F+max(10,90-490*dt*dt)));angle=-.48;a2=angle+1.05
                A=B-Vector((68*cos(angle),68*sin(angle)));C=B+Vector((68*cos(a2),68*sin(a2)))
                A.y=max(F+5,A.y);C.y=max(F+5,C.y)
            place(self.bar1,A,B,68);place(self.bar2,B,C,68)
        self.eject.hide_render=i!=3
        if i==3:
            if t<8.95:xx,yy,angle=427,F+9,0
            else:
                dt=t-8.95;xx=curve([(0,427),(.23,350),(.45,318),(.68,302),(1.0,300)],dt,True);yy=F+max(7,9+95*dt-260*dt*dt);angle=min(dt,1)*5.2
            self.eject.location.x=xx;self.eject.location.y=yy;self.eject.rotation_euler.z=angle
        self.probe.hide_render=self.probe_face.hide_render=i!=2
        if i==2:
            px=curve([(0,290),(6.6,290),(7.2,374),(8.6,525),(41.8,525)],t)
            sy=curve([(0,1),(9.2,1),(9.34,.25),(41.8,.25)],t)
            self.probe.location=(px,F+1,0);self.probe.scale.y=sy
            self.probe_face.location=(px+1,F+1+14*sy,0);self.probe_face.scale.y=sy
        # Impacts are triggered at the actual end of the downstroke, with short-lived dust.
        impact=max([a for (a,b) in PRESS[i] if b==2 and a<=t] or [-99]);age=t-impact
        active=0<=age<.28
        for j,ob in enumerate(self.fx):
            ob.hide_render=not active
            if active:
                side=-1 if j%2==0 else 1;vx=side*(55+(j%6)*17);vy=30+(j%5)*20
                p=Vector((534+side*95+vx*age,F+7+vy*age-180*age*age));q=p+Vector((side*(7+j%5),4+j%4));place(ob,p,q,12)
        for j,ob in enumerate(self.dust):
            ob.hide_render=not active
            if active:
                ob.location.x=534+(j-3.5)*(23+age*22);ob.location.y=F+8+age*(25+j*3);ob.scale=(1+age*3,1+age,1)
        self.flash.hide_render=not(i==0 and 28.85<=t<28.95)
        if not self.flash.hide_render:self.flash.color=rgba('#242A30')
        self.label.data.body='INSANITY' if i==0 and t>=28.85 else NAMES[i]
        self.rank.data.body=('· '+RANKS[i]) if i and t>=FIN[i] else ' '
        captions=[
            [(0,3,' '),(3.5,6.5,'It never stops.'),(10.8,14,'Jam the mechanism.'),(18.2,21,'There is another way.'),(26.6,28.8,'OVERRIDE'),(29.9,32.3,'SYSTEM LOCKED.'),(33,42,'Break the pattern.')],
            [(0,3,' '),(4.7,7,'Again.'),(10.2,13,'Faster.'),(16,19,'One opening.'),(19.7,22,'NOW.')],
            [(0,3,' '),(5.2,7.5,'Test the cycle.'),(9.4,12.6,'Watch the signal.'),(14,16,'Wait...'),(16,19,'Go.')],
            [(0,3,' '),(4.8,7.8,'I can do this.'),(11.3,14,' '),(16.2,19,'Get up.'),(22,25,'One more try.'),(26,29,'Keep moving.')]
        ][i]
        cap=next((c for a,b,c in captions if a<=t<b),' ')
        if cap!=self.lastcaption:
            self.caption.data.body=cap;self.caption_shadow.data.body=cap;self.lastcaption=cap
        cx=clamp(info['x']-115,75,720)
        cy=self.top-65
        if i==0 and 21<t<31.8:cx=100;cy=self.F+98
        self.caption.location.x=cx;self.caption.location.y=cy
        self.caption_shadow.location.x=cx+1.3;self.caption_shadow.location.y=cy-1.5
        info['clearance']=c;info['t']=t;return info
def merge_static_geometry(lanes):
    # Preserve the exact layered mesh and object colors. Only static objects
    # are batched; moving press, prop, characters and captions remain editable.
    dyn=set()
    for q in lanes:
        dyn.update(q.character.parts)
        dyn.update(q.room.dynamic)
        dyn.update(q.fx+q.dust+[q.light,q.lever,q.piston,q.piston_dark,q.piston_hi,q.bar1,q.bar2,q.probe,q.probe_face,q.eject,q.flash,q.warning,q.warning_core]+q.lock_pins+q.lock_indicators+[a for a,j in q.alerts])
    bpy.context.view_layer.update()
    buckets={}
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH' or ob.parent or ob in dyn:continue
        key=tuple(round(v,6) for v in ob.color)
        buckets.setdefault(key,[]).append(ob)
    old=0;new=0
    for color,objs in buckets.items():
        if len(objs)<2:continue
        verts=[];faces=[]
        for ob in objs:
            n=len(verts);verts.extend(tuple(ob.matrix_world@v.co) for v in ob.data.vertices)
            faces.extend(tuple(n+k for k in p.vertices) for p in ob.data.polygons)
        md=bpy.data.meshes.new('Static color batch');md.from_pydata(verts,[],faces);md.update()
        ob=bpy.data.objects.new('Static color batch',md);bpy.context.collection.objects.link(ob);ob.color=color
        new+=1;old+=len(objs)
        for q in objs:
            md=q.data;bpy.data.objects.remove(q,do_unlink=True)
            if md.users==0:bpy.data.meshes.remove(md)
    print('Static geometry batch',old,'objects ->',new,flush=True)
def segment_intersects_box(a,b,x1,y1,x2,y2):
    lo,hi=0.,1.
    for p,d,m,M in ((a[0],b[0]-a[0],x1,x2),(a[1],b[1]-a[1],y1,y2)):
        if abs(d)<1e-9:
            if not m<=p<=M:return False
        else:
            u,v=sorted(((m-p)/d,(M-p)/d));lo=max(lo,u);hi=min(hi,v)
            if lo>hi:return False
    return True
def main():
    global FONT
    scene=scene_config()
    fp=Path('/usr/share/fonts/truetype/lato/Lato-Black.ttf')
    FONT=bpy.data.fonts.load(str(fp)) if fp.exists() else bpy.data.fonts.get('Bfont')
    header();lanes=[];y=1715
    for i,h in enumerate(LANES):
        y-=h;lanes.append(Lane(i,y,h));y-=2
    merge_static_geometry(lanes)
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    frames=[int(v) for v in args[0].split(',')] if args and ':' not in args[0] else list(range(*map(int,args[0].split(':')))) if args else [0]
    stats=[];risks=[]
    for n in frames:
        t=n/FPS
        if os.environ.get('AUDIT_ONLY')!='1':scene.frame_set(n+1)
        state=[lane.update(t) for lane in lanes]
        # Audit geometric intersection independently from visual rendering.
        for i,st in enumerate(state):
            if st['hidden']:continue
            # Conservative full-capsule/round-head test, including the actual width of limbs.
            x1,x2=413.,656.;y1=lanes[i].F+st['clearance'];y2=y1+56
            ins=i==0 and t>=28.85;rad=[18.2,14.2,18.2,17.6][i]+(2 if ins else 0)
            x,yy=st['head'];dx=x-clamp(x,x1,x2);dy=yy-clamp(yy,y1,y2)
            if dx*dx+dy*dy<rad*rad:
                risks.append({'frame':n,'lane':NAMES[i],'reason':'head circle intersects press'})
            pad=6.1 if ins else 4.25
            for part,(a,b) in st['joints'].items():
                if segment_intersects_box(a,b,x1-pad,y1-pad,x2+pad,y2+pad):
                    risks.append({'frame':n,'lane':NAMES[i],'reason':'limb capsule may intersect press','part':part})
        if os.environ.get('AUDIT_ONLY')!='1':
            scene.render.filepath=str(OUT/f'{n:06d}.png');bpy.ops.render.render(write_still=True)
        if os.environ.get('AUDIT_ONLY')!='1' or os.environ.get('AUDIT_DENSE')=='1' or n%60==0 or n==frames[-1]:stats.append({'frame':n,'states':state})
        if n==frames[0] and os.environ.get('SAVE_BLEND')=='1':
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'KAY_HAMMER_EDITABLE.blend'),compress=True)
    (OUT/'receipt.json').write_text(json.dumps({'blender':bpy.app.version_string,'frames':frames,'states':stats,'collision_risks':risks,'commit':os.environ.get('GITHUB_SHA'),'method':'native Blender layered geometry; fixed-length two-bone IK; new choreographed trajectories; no reference-frame replay'},indent=2))
    print('HAMMER_RENDER_COMPLETE',len(frames),'risks',len(risks),flush=True)
if __name__=='__main__':main()
