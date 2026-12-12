"""R7 independent native Blender lane cameras. No reference pixels or image textures."""
import bpy,math,json,sys,os,argparse
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
import r7_motion as Q
import preview as P
import rig as R
import opening as O
import episode as E
H=Q.H;W=972;HEIGHTS=[379,377,375,378];BODY=[h-48 for h in HEIGHTS]
def active(s):bpy.context.window.scene=s
def config(s,w,h):
    active(s);s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
    s.render.fps=60;s.render.fps_base=1
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    if s.world is None:s.world=bpy.data.worlds.new(s.name+'_World')
    s.world.color=(.035,.04,.05);s.display.render_aa='8';s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=12;s.render.dither_intensity=0
    cam=bpy.data.cameras.new(s.name+'_Ortho');ob=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(ob);cam.type='ORTHO';cam.ortho_scale=max(w,h);cam.clip_end=3000;ob.location=(w/2,h/2,1000);s.camera=ob
    return s
def vis(ob,on):
    for c in [ob,*ob.children_recursive]:c.hide_render=not on
def put(ob,x,y,scale=1,angle=0,show=True,z=0):
    ob.location=(x,y,z);ob.scale=(scale,scale,scale);ob.rotation_euler=(0,0,angle);vis(ob,show)
def capture(s,path,percent=100):
    active(s);s.render.resolution_percentage=percent;s.render.filepath=str(path);bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
def ui(out):
    s=bpy.context.scene;active(s);bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s.name='KAY_V5_UI';config(s,1080,1920);P.rect('Canvas',0,0,1080,1920,'#090A0D',-100);P.header()
    top=1715
    for i,hh in enumerate(HEIGHTS):
        P.rect('LaneLabelBG',54,top-48,972,48,'#090A0D',202);P.disk('LaneDot',80,top-24,6,R.COLORS[i],203)
        P.text('LaneLabel',Q.G[i]['name'],98,top-36,36,R.COLORS[i],203,maxw=465)
        P.rect('LaneRule',54,top-48,972,1.4,'#2B303A',204);top-=hh+2
    capture(s,out/'ui_normal.png');top=1715
    for i,hh in enumerate(HEIGHTS):
        if i==0:
            P.rect('StateBG',54,top-48,972,48,'#090A0D',205);P.disk('StateDot',80,top-24,6,R.COLORS[i],206)
            P.text('InsanityLabel','INSANITY',98,top-36,36,'#FFFFFF',206,maxw=465)
        else:P.text('Rank',['','2ND','1ST','3RD'][i],480,top-34,26,'#EDEDF0',206,maxw=140)
        top-=hh+2
    capture(s,out/'ui_states.png')
    return s
def wall_geometry():
    # Fixed world geometry, batched into one mesh for efficient native renders.
    verts=[];faces=[];col=[]
    def tile(x,y,w,h,z,c,c2=None):
        j=len(verts);verts.extend([(x,y,z),(x+w,y,z),(x+w,y+h,z),(x,y+h,z)]);faces.append((j,j+1,j+2,j+3))
        a=R.rgba(c);b=R.rgba(c2 or c);col.extend([a,a,b,b])
    tile(-2500,-300,14000,1100,-100,'#11161F','#191D26')
    themes=[('#181E27','#252E39','#0C1118'),('#1A202A','#303A44','#111921'),('#192129','#303C45','#0D151C'),('#20252A','#383A37','#10171B')]
    for k in range(-6,34):
        x=k*325;zone=0 if x<11*H else 1 if x<25*H else 2 if x<35.8*H else 3;a,b,c=themes[zone]
        tile(x+17,45,303,442,-80,a,b);tile(x+17,45,303,2,-79,'#48515C');tile(x+17,484,303,3,-79,'#515965')
        tile(x+16,47,3,437,-79,'#39434D');tile(x+316,47,4,437,-79,'#090E14')
        tile(x,-8,12,560,-76,c,'#252C36');tile(x+12,-8,4,560,-75,'#414C56','#151C24')
        tile(x+17,0,303,44,-73,'#10151B','#222A32')
        if zone in (1,2):
            tile(x+23,240,293,7,-72,'#46515D');tile(x+23,237,293,3,-71,'#0B1016');tile(x+38,53,83,42,-70,'#0D141C')
            for q in range(5):tile(x+44,58+q*7,70,2,-69,'#475560')
        if zone==2 and k%2==0:
            tile(x+232,82,46,86,-68,'#333D46');tile(x+235,85,40,80,-67,'#162129');tile(x+242,151,26,7,-66,'#D39D41')
        if zone==3:tile(x+20,360,298,13,-72,'#4B4A39','#898062');tile(x+22,355,294,4,-71,'#252823')
        for xx in (x+25,x+307):
            for yy in (55,468):tile(xx,yy,4,4,-69,'#59646D')
    tile(-2500,-35,14000,35,84,'#0A0F16','#1B242D');tile(-2500,-3,14000,3,85,'#596774','#8A939D');tile(-2500,-12,14000,2,85.1,'#303C48')
    for k in range(-43,190):tile(k*58,-23,31,6,85.2,'#3A4754')
    me=bpy.data.meshes.new('WorldCorridor');me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new('WorldCorridor',me);bpy.context.collection.objects.link(ob)
    at=me.color_attributes.new(name='DisplayRGB',type='FLOAT_COLOR',domain='POINT');at.data.foreach_set('color',[v for c in col for v in c]);me.color_attributes.active_color=at
    return ob
def lever_asset():
    def base():
        P.bevelbox('LockBase',-24,0,48,82,'#56636F',93);P.bolts(-24,0,48,70,94)
        P.disk('LockPivot',0,74,12,'#212B36',95);P.disk('LockBearing',0,74,7,'#A2AEB8',95.1)
    ob=P.snapgroup('LockStand',base)
    def arm():
        P.line('LeverDark',(0,0),(45,0),10,'#1C242D',96);P.line('LeverMetal',(0,0),(45,0),6,'#9AA8B5',96.1);P.disk('LeverGrip',45,0,8,'#CE9C42',96.3)
    return ob,P.snapgroup('LockHandle',arm)
def wheel_spokes(x,y,r,z):
    def f():
        for j in range(5):
            a=j*math.tau/5;P.line('WheelSpoke',(0,0),(r*math.cos(a),r*math.sin(a)),2.6,'#8C99A5',z)
        P.disk('WheelHub',0,0,4,'#CED4DA',z+.1)
    ob=P.snapgroup('WheelMotion',f);ob.location=(x,y,0);return ob
def chain_links():
    result=[]
    for j in range(12):
        def f():
            P.line('LinkDark',(0,-5),(0,5),7,'#141A21',88);P.line('LinkSteel',(0,-4),(0,4),3,'#9CA8B1',89)
        result.append(P.snapgroup('ChainLink',f))
    return result
def detached():
    def cone():
        P.poly('TornCone',[(-70,-32),(-59,30),(-20,27),(20,15),(72,0),(18,-18),(-18,-27),(-44,-34)],'#758492',108)
        P.poly('BrightFacet',[(-56,25),(-19,21),(68,0),(-35,3)],'#AEBBC7',109)
        for j in range(4):
            x=-49+25*j;h=29-5*j;P.line('BrokenHelix',(x-7,-h),(x+7,h),9,'#252E38',110);P.line('BrokenEdge',(x-7,-h),(x+7,h),4,'#BCC7D1',110.1)
    ob=P.snapgroup('DetachedHead',cone);pieces=[]
    for j in range(9):
        def f(j=j):
            w=14+(j*19)%30;h=10+(j*13)%18;P.poly('BrokenPlate',[(-w,-h/2),(-w/2,h),(w,0),(w*.6,-h)],'#65717D',109);P.line('BrokenPlateEdge',(-w/2,h),(w,0),2,'#B1BEC9',110)
        pieces.append(P.snapgroup('Debris',f))
    return ob,pieces
def build_lane(i):
    s=config(bpy.data.scenes.new('R7_'+Q.G[i]['name']),W,BODY[i]);wall=wall_geometry()
    machine,rotor=P.drill_model('DrillWorld_'+str(i))
    def armor():
        P.poly('FrontArmor',[(-115,40),(-110,247),(29,247),(76,215),(76,174),(47,171),(29,225),(-90,225),(-90,59)],'#242E38',82)
        P.line('ArmorEdge',(-109,245),(29,245),3,'#8996A3',83);P.line('ArmorEdge',(29,245),(75,214),3,'#8996A3',83)
        for y in (76,203):P.line('Rib',(-97,y),(21,y),7,'#65717F',83)
        P.bevelbox('HeatVent',-98,164,54,30,'#333E49',84)
        for j in range(4):P.rect('HeatSlat',-94,168+j*5,46,2,'#9C5E3A',85)
    armor=P.snapgroup('R7Armor',armor);armor.parent=machine;mw=[]
    for x in (-90,-29,34):
        ob=wheel_spokes(x,20,12,82);ob.parent=machine;mw.append(ob)
    for c in rotor.children_recursive:
        if c.type=='MESH':
            at=c.data.color_attributes.get('DisplayRGB')
            if at:
                v=[0.]*(len(at.data)*4);at.data.foreach_get('color',v);at.data.foreach_set('color',[x*.81 if j%4!=3 else x for j,x in enumerate(v)])
    coll=bpy.data.collections.new('RecoveredActor_'+str(i));s.collection.children.link(coll);actor=R.Rig(i,coll);variants=E.variants(actor)
    for ob in variants[2]:
        for v in ob.data.vertices:v.co.z=1.05
        ob.data.update()
    plate=O.scrap_asset();roll=O.roller_asset();rollers=[]
    for j in range(11):
        ob=wheel_spokes(29+j*54,1,12,90.2);ob.parent=roll;rollers.append(ob)
    gate,shutter=O.gate_asset();door,doorpanel,wheel=E.transfer_asset()
    gh=P.snapgroup('GateHousing',lambda:P.bevelbox('ShutterHousing',-25,280,187,235,'#2B3642',96))
    dh=P.snapgroup('TransferHousing',lambda:P.bevelbox('TransferHousing',-19,280,203,235,'#303B47',96))
    wedge=O.wedge_asset();rack=O.rack_asset();bar=E.tool_asset();latch1,handle1=lever_asset();latch2,handle2=lever_asset()
    crate=E.crate_asset();hoist=E.hoist_asset();chain=chain_links();exit=E.exit_asset();service=E.service_asset();rail=E.rail_asset();jam=E.jam_asset()
    def jamb():
        P.rect('ExitForeground',0,0,36,255,'#272D32',130);P.rect('ExitEdge',0,0,3,255,'#AAA891',131)
    exitcover=P.snapgroup('ExitOcclusion',jamb);sparks=[E.particle(j) for j in range(16)];head,pieces=detached()
    blackout=P.rect('RevealBlack',-2000,-600,14000,2000,'#060709',99);blackout.hide_render=True
    laughs=[P.text('LaughStage','HA'*j,0,0,28,'#F6F6F6',151,maxw=250) for j in range(1,5)]
    reveals=[P.text('RevealStage','INSANITY'[:j],0,0,75,'#FFFFFF',151,maxw=600) for j in range(1,9)]
    decision=P.text('Decision','THE EXIT?',0,0,34,'#FFFFFF',151,maxw=400)
    for ob in [*laughs,*reveals,decision]:ob.hide_render=True
    return locals()
def wrist(r):return (r['x']+r['p'][3][1][0],r['h']+r['p'][3][1][1])
def evaluate(i,l,r,track):
    s=l['s'];active(s);n=r['n'];t=n/60;x=r['x'];hz=r['hz'];done=r['finished'];h=r['h'];s.frame_set(n+1)
    base=[.9,.72,.9,.9][i];close=Q.env(t,24.65,25.40,26.42,27.20) if i==0 else 0
    reveal=Q.env(t,29.55,29.78,30.96,31.30) if i==0 else 0
    if i==1:close=.34*Q.env(t,21.35,22.15,24.15,25.15)
    scale=base*(1+.78*close+.55*reveal);sx=615-130*close+105*reveal+90*Q.ramp(t,36.4,38.2)*(i==0)
    if done:sx=660
    floor=13-57*close-18*reveal;cx=x+(W/2-sx)/scale;cy=(BODY[i]/2-floor)/scale
    s.camera.location=(cx,cy,1000);s.camera.data.ortho_scale=W/scale
    p=[(Vector(a),Vector(b)) for a,b in r['p']];l['actor'].apply_pose(p,h,x,0,1,z=100,contacts=[])
    st='outline' if (i==0 and (t>=29.7 or 28.35<t<28.65 or 29.05<t<29.35) or i==1 and t>=22.15) else 'dim' if i==3 and r['injured'] else 'normal'
    E.style(l['variants'],st)
    if done:
        for g in l['variants']:
            for ob in g:ob.hide_render=True
    msc=1.12;broken=r['broken'];br=0 if broken is None else Q.ramp(n,broken,broken+95)
    if broken is not None:hz=track[broken]['hz']
    put(l['machine'],hz-270*msc,0,msc,-.18*br);l['rotor'].rotation_euler.x=math.tau*3.2*min(t,(broken or 99999)/60)*(1 if not done else .25);vis(l['rotor'],broken is None)
    for ob in l['mw']:ob.rotation_euler.z=-hz/19
    hitplate=Q.ramp(hz,H*3.7,H*4.4);put(l['plate'],H*3.8+95*hitplate,-4*hitplate,1,-.80*hitplate)
    put(l['roll'],H*7.5,-15)
    for j,ob in enumerate(l['rollers']):ob.rotation_euler.z=-t*5.5+j*.35
    a,b=[(5.70,6.85),(4.65,5.68),(10.55,11.75),(5.25,6.40)][i];clear=244-64*Q.env(t,a,a+.22,b-.20,b)
    put(l['gate'],H*14.15,0);put(l['shutter'],H*14.15,clear);put(l['gh'],H*14.15,0);put(l['rack'],H*19.95,0)
    if i==2:
        wx,wy=9.42*H,8
        if r['wedge']=='held':wx,wy=wrist(r);wy-=13
        elif r['wedge']=='placed':wx,wy=9*H,8
        elif r['wedge']=='released':
            u=Q.ramp(t,7.7,8.25);wx=(9+.65*u)*H;wy=8+60*math.sin(math.pi*u)
        put(l['wedge'],wx,wy,1,-1.45*Q.ramp(t,7.7,8.25) if r['wedge']=='released' else 0)
    else:vis(l['wedge'],False)
    for k,wx,pr in [('1',18.65*H,r['latch1']),('2',24.75*H,r['latch2'])]:
        put(l['latch'+k],wx,0);put(l['handle'+k],wx,74,1,-.9*pr)
    if i==0:
        if r['bar']=='rack':put(l['bar'],19.55*H,95,1,math.pi/2)
        elif r['bar']=='dropped':put(l['bar'],19.78*H,9,1,-.15)
        elif r['bar']=='contact' and (10.15<t<12.76 or 33.35<t<37.4):
            wx,wy=wrist(r);px,py=hz,150*msc;a=math.atan2(wy-py,wx-px);put(l['bar'],(px+wx)/2,(py+wy)/2,1,a)
        elif broken is not None:put(l['bar'],track[broken]['x']+35,10,1,-.16)
        else:
            wx,wy=wrist(r);put(l['bar'],wx+45,wy,1,.6*math.sin(t*4))
    else:put(l['bar'],19.55*H,95,1,math.pi/2)
    cf=0 if r['drop_at'] is None else Q.clamp((n-r['drop_at'])/37);wx=(29.95+.36+.4*cf)*H;wy=179*(1-cf*cf)
    put(l['hoist'],(29.95+.36)*H,0);put(l['crate'],wx,wy,1,-.5*cf)
    for j,ob in enumerate(l['chain']):
        u=(j+.5)/12;put(ob,(29.95+.36)*H*(1-u)+wx*u,264*(1-u)+(wy+91)*u,max(.6,abs(264-(wy+91))/144),show=cf<.94)
    op=r['wheel'] if i==1 else .98 if i!=3 else .53+.40*Q.env(t,20.7,21.0,22.45,22.9)
    put(l['door'],H*33.25,0);put(l['doorpanel'],H*33.25,245*op);put(l['dh'],H*33.25,0);put(l['wheel'],H*33.13,118,1,r['wheel_angle'] if i==1 else -.2)
    put(l['service'],H*36.25,0,show=i==3);put(l['exit'],H*39.4,0);put(l['exitcover'],H*39.4+120,0);put(l['rail'],H*36,96*br,1,-.26*br,show=i==0)
    jam=(i==2 and r['wedge']=='placed') or (i==1 and 12.6<t<25 and op<.96) or (i==0 and r['bar']=='contact' and (10.4<t<12.8 or 34<t<37.3)) or (i==3 and r['injured'] and t<18)
    put(l['jam'],hz+25,0,show=jam or broken is not None);vis(l['head'],False)
    for ob in l['pieces']:vis(ob,False)
    if broken is not None:
        b=track[broken];u=Q.clamp((n-broken)/82);e=Q.ease(u)
        put(l['head'],b['hz']-70+128*e,150*msc*(1-e)+40*e+65*math.sin(math.pi*u),1.04,e)
        for j,ob in enumerate(l['pieces']):
            q=Q.clamp((n-broken-2*j)/(40+5*j));put(ob,b['hz']-22+((j*49)%170)*Q.ease(q),20+55*(1+j%3)*math.sin(math.pi*q),.85,2*q+j*.4,show=n>=broken+2*j)
    hit=jam or 3.65<hz/H<4.45 or 7.45<hz/H<10.3 or (broken is not None and n<broken+90)
    for j,ob in enumerate(l['sparks']):
        life=((n+j*4)%19)/19;a=.55+j*.76;put(ob,hz+(17+5*j)*life*math.cos(a),150*msc+(12+5*j)*life*math.sin(a)-20*life*life,.9,a,show=hit and life<.64)
    black=i==0 and 29.72<=t<31.12;l['blackout'].hide_render=not black
    for j,ob in enumerate(l['laughs']):put(ob,x+65,h+110,1,show=i==0 and 28.62<t<29.70 and j==min(3,int((t-28.62)*4)))
    for j,ob in enumerate(l['reveals']):put(ob,cx-W/scale*.45,cy-28,1/scale,show=black and j==min(7,max(0,int((t-29.72)*12))))
    put(l['decision'],x-120,h+98,.75,show=i==0 and 25.1<t<26.65)
    if black:
        for k in ('machine','plate','roll','gate','shutter','gh','door','doorpanel','dh','wheel','wedge','rack','bar','latch1','latch2','handle1','handle2','crate','hoist','exit','service','rail','jam','exitcover','head'):vis(l[k],False)
        for ob in l['sparks']+l['chain']+l['pieces']:vis(ob,False)
    bpy.context.view_layer.update();ev=l['actor'].ob.evaluated_get(bpy.context.evaluated_depsgraph_get());err=0.
    for j,name in enumerate(R.BONE_NAMES):
        tail=ev.matrix_world@ev.pose.bones[name].tail;target=Vector((x+r['p'][j][1][0],h+r['p'][j][1][1],100));err=max(err,(tail-target).length)
    uv=world_to_camera_view(s,s.camera,Vector((x,0,0)));proj=max(abs(uv.x*W-sx),abs(uv.y*BODY[i]-floor))
    return {'frame':n,'actor':i,'bone_projection_error':err,'camera_projection_error_px':proj,'camera_x':cx,'camera_y':cy,'scale':scale,'state':st,'gate_clear':clear,'finished':done}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--motion',required=True);ap.add_argument('--out',required=True);ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=2507);ap.add_argument('--mode',choices=['gate','full'],default='gate');a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);tracks=json.loads(Path(a.motion).read_text());assert len(tracks)==4 and all(len(t)==2508 for t in tracks)
    ui(out);lanes=[build_lane(i) for i in range(4)];receipts=[]
    if a.mode=='gate':
        native={0,60,180,300,510,625,750,840,1000,1240,1310,1490,1530,1597,1667,1710,1750,1795,1830,1896,2040,2190,2215,2250,2300,2410,2507}
        micro=set(range(738,799,2))|set(range(1692,1855,2))|set(range(2184,2305,2))
        frames=sorted((native|micro)&set(range(a.start,a.end+1)))
    else:native=set(range(a.start,a.end+1));frames=sorted(native)
    for i,l in enumerate(lanes):
        d=out/f'lane_{i}';d.mkdir(exist_ok=True)
        for n in frames:
            r=evaluate(i,l,tracks[i][n],tracks[i]);receipts.append(r)
            assert r['bone_projection_error']<.08,(i,n,r)
            assert r['camera_projection_error_px']<.08,(i,n,r)
            capture(l['s'],d/f'f_{n:04d}.png',100 if n in native else 50)
            if n%30==0:print('FRAME',i,n,flush=True)
    (out/'render_receipt.json').write_text(json.dumps({'commit':os.getenv('GITHUB_SHA'),'run':os.getenv('GITHUB_RUN_ID'),'blender':bpy.app.version_string,'mode':a.mode,'frames':frames,'lanes':[0,1,2,3],'no_images':not any(im.source in ['FILE','MOVIE','SEQUENCE'] for im in bpy.data.images),'records':receipts},separators=(',',':')))
    if a.mode=='gate':
        active(lanes[0]['s']);bpy.ops.wm.save_as_mainfile(filepath=str(out/'R7_WORLD_SCENES_SNAPSHOT.blend'),compress=True)
if __name__=='__main__':main()
