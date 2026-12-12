"""Deterministic 2.5D Kay seated mascot study. Blender 5.0.1. No generated imagery."""
import bpy, math, json, hashlib, os
from pathlib import Path
from mathutils import Vector
OUT=Path(os.environ.get('KAY_OUT','output/kay_mascot')).resolve()
OUT.mkdir(parents=True,exist_ok=True)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
font=bpy.data.fonts.load(FONT) if Path(FONT).exists() else bpy.data.fonts.get('Bfont')
W,H=1080,205
# EP01 reference proportions: head diameter 40, torso 79, thigh/shin 48, line 8-9.
S=.58
WHITE='#F7F7F7'; FAR='#D4D4D4'; BLACK='#020305'; ORANGE='#FF9147'; KGRAY='#535B68'
POSES=[
 dict(name='01_relaxed',title='Relaxed',lean=-11,head=-2,thigh=[190,211],shin=[-92,-72],hands=[(-29,1),(10,0)],elbows=[-1,1]),
 dict(name='02_lean_back',title='Lean back',lean=14,head=-5,thigh=[186,204],shin=[-114,-82],hands=[(-22,1),(10,0)],elbows=[-1,1]),
 dict(name='03_thoughtful',title='Thoughtful',lean=-31,head=-7,thigh=[155,209],shin=[-86,-78],hands=[(-54,70),(10,0)],elbows=[1,1]),
 dict(name='04_crossed_ankles',title='Crossed ankles',lean=-6,head=1,thigh=[189,204],shin=[-69,-124],hands=[(-35,4),(-12,2)],elbows=[-1,1]),
 dict(name='05_one_leg_extended',title='One leg extended and wave',lean=6,head=-3,thigh=[187,210],shin=[-151,-80],hands=[(-45,100),(10,0)],elbows=[1,1]),
]
def rgba(h):
    h=h.lstrip('#')
    return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))+(1,)
def mesh(name,vs,fs,c,z=0):
    m=bpy.data.meshes.new(name); m.from_pydata([(float(x),float(y),z) for x,y in vs],[],fs);m.update()
    ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob);ob.color=rgba(c)
    return ob
def disk(name,x,y,r,c,z,n=64):
    vs=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n)) for i in range(n)]
    return mesh(name,vs,[tuple(range(n))],c,z)
def rect(name,x,y,w,h,c,z):
    return mesh(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[(0,1,2,3)],c,z)
def capsule(name,p,q,width,c,z):
    p,q=Vector(p),Vector(q);d=q-p
    ang=math.atan2(d.y,d.x);r=width/2
    vs=[]
    for k in range(25):
        a=ang-math.pi/2+math.pi*k/24
        vs.append((q.x+r*math.cos(a),q.y+r*math.sin(a)))
    for k in range(25):
        a=ang+math.pi/2+math.pi*k/24
        vs.append((p.x+r*math.cos(a),p.y+r*math.sin(a)))
    return mesh(name,vs,[tuple(range(len(vs)))],c,z)
def label(name,txt,x,y,height,color,z,align='LEFT',maxw=None):
    cu=bpy.data.curves.new(name,'FONT');cu.body=txt;cu.font=font;cu.align_x=align
    ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob)
    ob.location=(x,y,z);ob.color=rgba(color)
    bpy.context.view_layer.update()
    k=height/max(ob.dimensions.y,.001)
    kx=min(k,maxw/max(ob.dimensions.x,.001)) if maxw else k
    ob.scale=(kx,k,k)
    bpy.context.view_layer.update()
    return ob
def point(p,l,ang):
    a=math.radians(ang);return p+Vector((math.cos(a)*l,math.sin(a)*l))
def ik(root,target,a,b,bend):
    v=target-root;d=v.length
    if d<.01:v=Vector((1,0));d=1
    u=v.normalized();d2=max(abs(a-b)+.1,min(a+b-.1,d))
    end=root+u*d2
    x=(a*a-b*b+d2*d2)/(2*d2);y=math.sqrt(max(0,a*a-x*x))*bend
    return root+u*x+Vector((-u.y,u.x))*y,end
def build_pose(p,cx,cy,scale=S):
    hip=Vector((0.,0.));shoulder=point(hip,79,90-p['lean'])
    head=point(shoulder,26,90-p['head'])
    world=lambda v:(cx+scale*v.x,cy+scale*v.y)
    # Rear limbs are drawn first; each entire limb has a continuous black outer stroke.
    def limb(name,points,fill,z):
        for i in range(len(points)-1):
            capsule(name+'_outline_'+str(i),world(points[i]),world(points[i+1]),(8.5+4.6)*scale,BLACK,z)
        for i in range(len(points)-1):
            capsule(name+'_fill_'+str(i),world(points[i]),world(points[i+1]),8.5*scale,fill,z+.1)
    legs=[]
    arms=[]
    for i in range(2):
        knee=point(hip,48,p['thigh'][i]);ankle=point(knee,48,p['shin'][i]);toe=point(ankle,8,190 if p['shin'][i] > -100 else 170);legs.append((hip,knee,ankle,toe))
        wrist=Vector(p['hands'][i]);elbow,wrist=ik(shoulder,wrist,44,43,p['elbows'][i]);arms.append((shoulder,elbow,wrist))
    limb('FarLeg',legs[1],FAR,3)
    limb('FarArm',arms[1],FAR,4)
    limb('Torso',[hip,shoulder],WHITE,5)
    limb('NearLeg',legs[0],WHITE,6)
    limb('NearArm',arms[0],WHITE,7)
    hx,hy=world(head)
    disk('Head_black_outline',hx,hy,22.3*scale,BLACK,8)
    disk('Head_white_fill',hx,hy,20*scale,WHITE,8.1)
    # Small scarf from previous approved design, no orange dot in the wordmark.
    sh=shoulder+Vector((0.,1.5));a=world(sh+Vector((-6,0)));b=world(sh+Vector((6,0)));q=world(sh+Vector((16,-9)))
    capsule('Scarf_black',a,b,7*scale,BLACK,9)
    capsule('Scarf_orange',a,b,4.1*scale,ORANGE,9.1)
    capsule('Scarf_tail_black',b,q,6.5*scale,BLACK,9)
    capsule('Scarf_tail_orange',b,q,3.8*scale,ORANGE,9.1)
    return dict(head=[float(v) for v in head],hip=[0,0],shoulder=list(shoulder),
      legs=[[list(v) for v in chain] for chain in legs],arms=[[list(v) for v in chain] for chain in arms])
def configure():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene
    s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False
    sh.background_type='WORLD';s.world.color=(0,0,0)
    s.display.render_aa='32'
    s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.film_transparent=False
    cam=bpy.data.cameras.new('HeaderOrthographic');ob=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(ob)
    cam.type='ORTHO';cam.ortho_scale=W;cam.clip_end=1000;ob.location=(W/2,H/2,500);s.camera=ob
    return s,ob
def draw_header(p):
    s,cam=configure()
    # Exact same dimensions and nearly identical palette to prior approved header.
    # Original top micro-caption removed, orange punctuation removed.
    # The orange separator is retained.
    rect('Background',0,0,W,H,'#101115',0)
    for i in range(H):
        c=round(10+8*(1-i/H));rect('BackgroundGradient',0,i,W,1,'#%02x%02x%02x'%(c,c+1,c+4),.1)
    rect('BottomRule',0,0,W,2,'#2A2D35',.2)
    rect('OrangeRule',30,29,6,153,ORANGE,.3)
    # Preserve main/subtitle, no "MINDSET TEST 01".
    label('MainTitle','THE SHREDDER',53,91,56,ORANGE,1,maxw=560)
    label('Subtitle','4 MINDSETS. 1 THREAT.',55,43,26,'#EDEDF0',1,maxw=380)
    label('ChannelWordmark','Kay',956,164,35,WHITE,1,align='CENTER',maxw=105)
    # K is a graphic seat. The hip is just above the top of its vertical stem.
    # Mesh construction yields exact contact and is not an image texture.
    kx=926; ky=10; kh=67; stem=15
    rect('K_stem',kx,ky,stem,kh,KGRAY,1)
    mesh('K_upper',[(kx+stem,ky+kh*.48),(kx+42,ky+kh),(kx+62,ky+kh),(kx+stem+12,ky+kh*.53),(kx+stem,ky+kh*.33)],[(0,1,2,3,4)],KGRAY,1)
    mesh('K_lower',[(kx+stem,ky+kh*.5),(kx+stem+13,ky+kh*.53),(kx+64,ky),(kx+44,ky),(kx+stem,ky+kh*.31)],[(0,1,2,3,4)],KGRAY,1)
    joints=build_pose(p,kx+stem/2,ky+kh+3.7)
    s['pose']=p['name'];s['method']='Hand-authored planar geometry, fixed segment lengths, no image generation';s['reference']='EP01 approximate reference proportions, not the original rig'
    s.render.filepath=str(OUT/('header_'+p['name']+'.png'));bpy.ops.render.render(write_still=True)
    # Save an enlarged exact crop with same geometry and camera. 4x close-up.
    s.render.resolution_x=960;s.render.resolution_y=820;cam.data.ortho_scale=240;cam.location=(954,H/2,500)
    s.render.filepath=str(OUT/('mascot_'+p['name']+'.png'));bpy.ops.render.render(write_still=True)
    # Restore header camera for editable .blend.
    s.render.resolution_x=W;s.render.resolution_y=H;cam.data.ortho_scale=W;cam.location=(W/2,H/2,500)
    s.render.filepath=str(OUT/('header_'+p['name']+'.png'))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('pose_'+p['name']+'.blend')),compress=True)
    return joints
def main():
    records=[]
    for p in POSES:
        joints=draw_header(p)
        records.append({'name':p['name'],'joints':joints,'seat_contact':'hip outer stroke meets top of K stem','scale':S})
    files={}
    for f in sorted(OUT.glob('*.png')):
        files[f.name]={'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
    assert len(files)==10
    (OUT/'receipt.json').write_text(json.dumps({'blender':bpy.app.version_string,'engine':'BLENDER_WORKBENCH','commit':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID'),'poses':records,'images':files},indent=2))
if __name__=='__main__': main()
