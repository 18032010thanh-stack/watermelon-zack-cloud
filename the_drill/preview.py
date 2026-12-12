"""Blender preview gate, not full production render. Reuse exact Kay V5 mascot geometry."""
import bpy,math,json,hashlib,os,sys,time,importlib.util,argparse
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent;ROOT=D.parent;sys.path.insert(0,str(D))
from rig import *
spec=importlib.util.spec_from_file_location('approved_kay_header',ROOT/'kay_mascot/render.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
OUT=Path(os.environ.get('DRILL_OUT','output/drill_gate')).resolve();OUT.mkdir(parents=True,exist_ok=True)
W,H0=1080,1920
def poly(name,xy,c,z=0):
    ob=M.mesh(name,xy,[tuple(range(len(xy)))],c,z);apply_color(ob,c);return ob
def rect(name,x,y,w,h,c,z=0):return poly(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,z)
def disk(name,x,y,r,c,z=0,n=40):
    return poly(name,[(x+r*math.cos(j*math.tau/n),y+r*math.sin(j*math.tau/n)) for j in range(n)],c,z)
def line(name,a,b,w,c,z):
    ob=M.capsule(name,a,b,w,c,z);apply_color(ob,c);return ob
def text(name,txt,x,y,h,c,z=0,maxw=None,align='LEFT'):
    ob=M.label(name,txt,x,y,h,c,z,align=align,maxw=maxw)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob.select_set(False);apply_color(ob,c);return ob
def group(name,objects):
    ob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(ob)
    for child in objects:child.parent=ob
    return ob
def snapgroup(name,fun):
    before=set(bpy.data.objects);fun();return group(name,[ob for ob in bpy.data.objects if ob not in before])
def configure():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H0;s.render.resolution_percentage=100
    s.render.fps=60;s.render.fps_base=1;s.frame_start=1;s.frame_end=120
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.world.color=(0,0,0);s.display.render_aa='8';s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=8
    cam=bpy.data.cameras.new('Camera_FullCanvas_Orthographic');ob=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(ob);cam.type='ORTHO';cam.ortho_scale=H0;cam.clip_end=2000;ob.location=(540,960,1000);s.camera=ob
    return s
def header():
    # The already-approved V5 geometry and typography, only main title changes.
    before=set(bpy.data.objects)
    rect('Header',0,0,1080,205,'#101115',210)
    for j in range(205):
        c=round(10+8*(1-j/205));rect('HeaderGradient',0,j,1080,1,'#%02x%02x%02x'%(c,c+1,c+4),210.1)
    rect('BottomRule',0,0,1080,2,'#2A2D35',210.2)
    rect('OrangeRule',30,29,6,153,'#FF9147',210.3)
    text('MainTitle','THE DRILL',53,91,56,'#FF9147',211,maxw=560)
    text('Subtitle','4 MINDSETS. 1 THREAT.',55,43,26,'#EDEDF0',211,maxw=380)
    text('ChannelWordmark','Kay',956,164,35,'#F7F7F7',211,maxw=105,align='CENTER')
    kx=926;ky=10;kh=67;stem=15;kg='#535B68'
    rect('K_stem',kx,ky,stem,kh,kg,211)
    poly('K_upper',[(kx+stem,ky+kh*.48),(kx+42,ky+kh),(kx+62,ky+kh),(kx+stem+12,ky+kh*.53),(kx+stem,ky+kh*.33)],kg,211)
    poly('K_lower',[(kx+stem,ky+kh*.5),(kx+stem+13,ky+kh*.53),(kx+64,ky),(kx+44,ky),(kx+stem,ky+kh*.31)],kg,211)
    b=set(bpy.data.objects);M.build_pose(M.POSES[-1],kx+stem/2,ky+kh+3.7)
    for ob in set(bpy.data.objects)-b:
        apply_color(ob, '#%02x%02x%02x'%tuple(round(v*255) for v in ob.color[:3]));ob.location.z+=210
    for ob in set(bpy.data.objects)-before:ob.location.y+=1715
def bevelbox(name,x,y,w,h,c,z,edge='#080B10'):
    rect(name+'_border',x,y,w,h,edge,z)
    rect(name+'_face',x+2,y+2,w-4,h-4,c,z+.1)
    rect(name+'_highlight',x+3,y+h-4,w-6,2,'#788491',z+.2)
def bolts(x,y,w,h,z):
    for a in (x+8,x+w-8):
        for b in (y+8,y+h-8):
            disk('BoltSeat',a,b,5,'#0B0E13',z);disk('Bolt',a,b,3.1,'#A2AAB4',z+.1);line('BoltSlot',(a-1.8,b),(a+1.8,b),.8,'#343C46',z+.2)
def glow(x,y,rx,ry,z):
    # Flat vertex-color gradient, no banded disk stacking.
    n=64;vs=[(x,y,z)];cs=[(.52,.10,.045,1)];faces=[]
    for k in range(1,9):
        f=k/8;v=(1-f)**2
        for j in range(n):
            a=j*math.tau/n;vs.append((x+rx*f*math.cos(a),y+ry*f*math.sin(a),z));cs.append((.106+v*.414,.122-v*.022,.165-v*.12,1))
    for j in range(n):faces.append((0,1+j,1+(j+1)%n))
    for k in range(7):
        a=1+k*n;b=a+n
        for j in range(n):faces.append((a+j,b+j,b+(j+1)%n,a+(j+1)%n))
    me=bpy.data.meshes.new('WarningGlow');me.from_pydata(vs,[],faces);me.update();ob=bpy.data.objects.new('WarningGlow',me);bpy.context.collection.objects.link(ob)
    at=me.color_attributes.new(name='DisplayRGB',type='FLOAT_COLOR',domain='POINT');at.data.foreach_set('color',[v for c in cs for v in c]);me.color_attributes.active_color=at
    return ob
def drill_model(name):
    """Stylized fictional machine, visible independently rotating conical helix."""
    before=set(bpy.data.objects)
    # Body side plates and rails.
    glow(118,112,245,150,-69.5)
    bevelbox('Underframe',-140,16,232,31,'#353E4B',68)
    bevelbox('BodyBack',-118,44,178,211,'#303945',69)
    poly('ArmorFace',[(-106,55),(22,55),(74,96),(74,214),(20,244),(-106,244)],'#414D5B',70)
    poly('ArmorInset',[(-94,68),(10,68),(60,108),(60,207),(10,230),(-94,230)],'#252D38',71)
    bevelbox('Motor',-86,107,90,100,'#505B68',72)
    bolts(-86,107,90,100,74)
    for j in range(5):
        rect('CoolingFin',-72,120+j*13,57,6,'#141922',74);rect('FinHighlight',-72,126+j*13,57,1.5,'#75808E',74.1)
    # Structural bracket and bearing flange
    poly('Brace',[(-80,64),(14,154),(52,140),(-40,64)],'#667280',75)
    line('BraceEdge',(-78,67),(14,154),3,'#A3ADB6',75.1)
    bevelbox('MainBearing',23,73,64,155,'#495564',77)
    bolts(23,73,64,155,79)
    for x,w,c in [(72,13,'#171D26'),(85,13,'#82909E'),(98,14,'#394552'),(111,12,'#A1ADB8')]:
        rect('AxleRing',x,100,w,100,c,78)
    # Real conical surface, face-color facets. Helix rotates around X.
    cx,cy,cz=122,150,42;start=set(bpy.data.objects)
    rings=13;segments=48;vs=[];colors=[];faces=[]
    for a in range(rings):
        f=a/(rings-1);rad=62*(1-f)+3*f
        for j in range(segments):
            th=j*math.tau/segments;vs.append((148*f,rad*math.cos(th),rad*math.sin(th)))
            shade=.49+.22*max(0,math.sin(th+.4))+.08*math.cos(f*5)
            colors.append((shade*.94,shade,shade*1.08,1))
    for a in range(rings-1):
        for j in range(segments):faces.append((a*segments+j,a*segments+(j+1)%segments,(a+1)*segments+(j+1)%segments,(a+1)*segments+j))
    me=bpy.data.meshes.new('DrillCone');me.from_pydata(vs,[],faces);me.update();ob=bpy.data.objects.new('DrillCone',me);bpy.context.collection.objects.link(ob)
    at=me.color_attributes.new(name='DisplayRGB',type='FLOAT_COLOR',domain='POINT');at.data.foreach_set('color',[v for c in colors for v in c]);me.color_attributes.active_color=at
    for strand in range(2):
        for edge in range(3):
            vs=[];fs=[];N=161
            for j in range(N):
                f=j/(N-1);th=f*math.tau*2.35+strand*math.pi
                for side in (0,1):
                    fx=min(1,max(0,f+(.028 if side else -.028)));r=62*(1-fx)+3*fx+([3,9,11][edge] if f<.96 else 1)
                    shift=[-.09,0,.09][edge]+(-.035 if side==0 else .035)
                    vs.append((148*fx,r*math.cos(th+shift),r*math.sin(th+shift)))
            for j in range(N-1):fs.append((j*2,j*2+1,j*2+3,j*2+2))
            me=bpy.data.meshes.new('HelicalCutter');me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new('HelicalCutter',me);bpy.context.collection.objects.link(ob);apply_color(ob,['#1D2731','#A3B0BD','#C6D0DA'][edge])
    rotor=group('Rotating_Drill_X',[o for o in bpy.data.objects if o not in start]);rotor.location=(cx,cy,cz)
    # Additional recognizable safety details
    bevelbox('StatusPanel',-109,217,45,24,'#2B323B',80);rect('AmberLamp',-102,223,30,10,'#EB813A',81)
    for j in range(5):
        poly('WarningStripe',[(-112+j*22,40),(-101+j*22,40),(-88+j*22,55),(-99+j*22,55)],'#D5A83E' if j%2==0 else '#11151A',80)
    for x in (-90,-29,34):
        disk('RailWheel',x,20,19,'#11161E',80);disk('RailWheelRim',x,20,13,'#6C7886',80.1);disk('Hub',x,20,6,'#2D3540',80.2)
    objects=[o for o in bpy.data.objects if o not in before and (o.parent is None)]
    root=group(name,objects);return root,rotor
def wall_tile(x,y,w,hh):
    rect('WallPanel',x+14,y+21,w-19,hh-39,'#1B1F2A',-70)
    rect('PanelTop',x+14,y+hh-19,w-19,2,'#29313C',-69)
    rect('PanelBase',x+14,y+21,w-19,2,'#242B34',-69)
    rect('VerticalBeam',x,y,12,hh,'#0D1015',-68)
    rect('BeamEdge',x+12,y,3,hh,'#2A3039',-67)
    rect('BeamShadow',x+15,y,4,hh,'#151A22',-68)
def layout(s,asset=False):
    rect('Canvas',0,0,1080,1920,'#090A0D',-120)
    header()
    heights=[379,377,375,378];top=1715
    rigs=[];lanes=[]
    for i,hh in enumerate(heights):
        bottom=top-hh;floor=bottom+13;labelh=48;x0=54;w=972;body_top=top-labelh
        rect('LaneBackdrop',x0,bottom,w,hh,'#1B1F2A',-100)
        def walls():
            for k in range(-2,7):wall_tile(x0+k*325,floor,325,body_top-floor)
            rect('Plinth',-800,floor,3500,52,'#13191F',-66)
            rect('PlinthEdge',-800,floor+52,3500,1.5,'#2C333C',-65)
        wall=snapgroup('ScrollingWall_'+str(i),walls)
        rect('RailBed',x0,bottom,w,12,'#0D1219',85)
        rect('RailTop',x0,floor-2,w,2.4,'#77818D',85.1)
        rect('RailShadow',x0,floor-5,w,2,'#333C46',85.1)
        # Layered rail details scroll with the wall.
        def railties():
            for k in range(-2,30):
                x=x0+k*58
                rect('Tie',x,bottom+3,31,5,'#343E4B',85.2)
        ties=snapgroup('RailTies_'+str(i),railties)
        machine,rotor=drill_model('THE_DRILL_'+str(i));machine.scale=(1.09,1.09,1.09);machine.location=(x0+76,floor,0)
        coll=bpy.data.collections.new('Actor_'+GAITS[i]['name']);s.collection.children.link(coll);r=Rig(i,coll);rigs.append(r)
        # Overlay masks enforce approved Kay V5 lane bounds.
        rect('LaneLabelBG',x0,top-labelh,w,labelh,'#090A0D',202)
        disk('LabelDot',x0+26,top-24,6,COLORS[i],203)
        text('LaneLabel',GAITS[i]['name'],x0+44,top-36,32,COLORS[i],203,maxw=460)
        rect('LaneTopBorder',x0,top-labelh-2,w,1.4,'#2B303A',204)
        rect('LaneBottomBorder',x0,bottom,w,2,'#0B0D12',205)
        lanes.append((wall,ties,machine,rotor,floor))
        top=bottom-2
    # x clipping hides geometry outside the inset without changing character scale.
    rect('LeftMatte',0,200,54,1515,'#090A0D',220);rect('RightMatte',1026,200,54,1515,'#090A0D',220)
    rect('BottomMatte',0,0,1080,200,'#090A0D',220)
    return rigs,lanes
def build_preview(s,rigs,lanes,frames):
    records=[]
    for n in range(frames):
        for i,(r,lane) in enumerate(zip(rigs,lanes)):
            wall,ties,machine,rotor,floor=lane
            # Rig gate: steady speed in measured windows, not the episode start.
            px=GAITS[i]['speed_Hps']*H*n/60*.9
            wall.location.x=-(px%325);ties.location.x=-(px%58)
            wall.keyframe_insert(data_path='location',frame=n+1);ties.keyframe_insert(data_path='location',frame=n+1)
            rotor.rotation_euler.x=n*math.tau*3.0/60;rotor.keyframe_insert(data_path='rotation_euler',frame=n+1)
            x=[620,665,620,620][i];sc=.9*(.80 if i==1 else 1)
            p,h,c=r.set_pose(n,x,floor,sc,keyframe=n+1)
            # Space and camera move at the same scale as the character.
            wall.location.x=-(GAITS[i]['speed_Hps']*H*n/60*sc%325);ties.location.x=-(GAITS[i]['speed_Hps']*H*n/60*sc%58)
            wall.keyframe_insert(data_path='location',frame=n+1);ties.keyframe_insert(data_path='location',frame=n+1)
            if n%3==0:records.append({'frame':n,'actor':GAITS[i]['name'],'root_world_px':GAITS[i]['speed_Hps']*H*n/60,'hip_y_px':h,'stance':[(k,age) for k,_,age in c],'joints':[[list(a),list(b)] for a,b in p]})
    (OUT/'pose_tracks.json').write_text(json.dumps(records,separators=(',',':')))
    s.frame_start=1;s.frame_end=frames;s.frame_set(1)
def render(s,frames):
    # Native stills before lightweight playback proof.
    s.render.resolution_percentage=100
    for n in [1,9,17,25,37,61]:
        s.frame_set(n);s.render.filepath=str(OUT/f'gate_frame_{n-1:03d}.png');bpy.ops.render.render(write_still=True)
    s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'THE_DRILL_RIG_GATE.blend'),compress=True)
    s.render.resolution_percentage=50;s.display.render_aa='8'
    s.render.filepath=str(OUT/'frames'/'frame_');(OUT/'frames').mkdir(exist_ok=True)
    s.frame_start=1;s.frame_end=frames;bpy.ops.render.render(animation=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--frames',type=int,default=120);p.add_argument('--still-only',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    s=configure();rs,ls=layout(s);build_preview(s,rs,ls,a.frames)
    qa=numeric_qa()
    # Numerical gate is restricted to recovered gait/contacts, not whole episode.
    for row in qa:
        assert row['bone_max_abs_error_px']<.02,row
        assert row['foot_min_clearance_px']>-.1,row
        assert row['planted_max_slip_px_per_frame']<.1,row
    (OUT/'motion_qa.json').write_text(json.dumps(qa,indent=2))
    if a.still_only:
        s.frame_set(1);s.render.filepath=str(OUT/'gate_frame_000.png');bpy.ops.render.render(write_still=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'THE_DRILL_RIG_GATE.blend'),compress=True)
    else:render(s,a.frames)
    (OUT/'receipt.json').write_text(json.dumps({'run_id':os.environ.get('GITHUB_RUN_ID'),'head_sha':os.environ.get('GITHUB_SHA'),'blender':bpy.app.version_string,'engine':s.render.engine,'scope':'rig and drill asset preview gate only, not episode animatic or final','source':'EP01 final 0295cb6b6e23050c11d442ed7b4e8c25916d510930a0fb1c94d19aba35a206ec','no_images':not any(im.source in ['FILE','MOVIE','SEQUENCE'] for im in bpy.data.images),'frames':a.frames,'fps':60,'visual_review':'pending after artifact download','qa':qa},indent=2))
if __name__=='__main__':main()
