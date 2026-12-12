"""THE DRILL production episode. Original scripted 2.5D Blender geometry.
KAY V5 header, four source-digitized EP01 skeletons, 2508 frames/60 fps.
No image textures, external footage, or AI-generated visual assets.
All machinery is fictional. Every shard uses the same deterministic frame evaluator.
"""
import os,sys,math,json,argparse,hashlib,time
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from opening import *
from rig import *
from preview import *
OUT=Path(os.getenv('DRILL_OUT','output/episode')).resolve()
OUT.mkdir(parents=True,exist_ok=True)
N=2508
# World distances, in H, root positions. PCHIP-style Hermite interpolation with
# monotone tangents for each monotone segment; hold segments are exact.
# The short retreats are deliberate responses to impacts or strategic decisions.
TRACKS=[
[(0,0),(.45,.12),(1.2,.72),(2,2.38),(4,7.91),(6,13.46),(8,18.82),(8.8,19.35),(9.7,19.55),(10.6,19.32),(11.8,19.0),(12.5,19.04),(13.3,19.65),(14,19.28),(14.7,19.70),(15.8,20.0),(16.5,20.2),(17.6,22.4),(20.3,29.8),(22.6,35.9),(24.0,38.7),(25,39.12),(26.5,39.12),(27.8,37.9),(28.35,37.4),(31.2,37.4),(32.2,37.4),(33.5,38.0),(34.5,38.2),(36.7,38.2),(38.1,39.0),(41.8,39.0)],
[(0,0),(.3,.72),(2,5.48),(4,11.0),(6,16.57),(8,22.13),(10,27.85),(11.8,32.05),(12.4,32.58),(13,32.58),(14.4,32.83),(15.2,32.65),(16.7,32.92),(18,32.74),(20.0,33.05),(21.8,33.13),(23.8,33.25),(25.0,33.44),(25.45,33.84),(26.3,35.8),(27.6,39.45),(41.8,39.45)],
[(0,0),(.65,1.02),(2,4.45),(3.3,7.74),(3.8,8.1),(6.0,8.1),(6.65,8.65),(7.45,9.5),(8.1,9.65),(8.65,9.65),(9.5,10.5),(11.8,15.9),(12.9,18.3),(13.6,18.6),(15.7,18.6),(16.4,19.0),(18.5,24.6),(19.45,26.3),(20.5,24.75),(21.8,24.75),(22.3,25.1),(24.0,29.5),(26.0,35.1),(27,37.8),(27.7,39.4),(41.8,39.4)],
[(0,0),(.6,1.0),(2,4.8),(4,10.26),(6,15.22),(8,20.35),(10,25.5),(11.9,29.83),(12.5,29.93),(13.1,30.4),(14.2,30.4),(17.4,30.4),(18.8,30.65),(20.9,32.6),(23.5,35.2),(25.1,36.4),(26.0,36.8),(27.6,37.0),(29.8,38.65),(31.2,39.45),(41.8,39.45)]]
# Adjust finish order: same four lanes, Discipline first, Obsession second.
TRACKS[2]=[(0,0),(.65,1.02),(2,4.2),(3.7,8.8),(4,9.18),(6,9.18),(6.65,9.6),(7.45,10.25),(8.1,10.4),(8.65,10.4),(9.5,11),(11.8,15.9),(12.9,18.3),(13.6,18.6),(15.7,18.6),(16.4,19.0),(18.5,24.6),(19.45,26.3),(20.3,24.75),(20.9,24.75),(21.3,25.2),(23.4,30.8),(25.2,35.84),(26.4,39.4),(26.9,40.8),(41.8,40.8)]
TRACKS[1][-1:]=[(28.2,41.13),(41.8,41.13)]
TRACKS[3][-1:]=[(32,39.95),(41.8,39.95)]
TRACKS[3][2]=(2,4.0);TRACKS[3][3]=(4,9.8);TRACKS[3][4]=(6,14.8)
FIN=[99,27.6,26.4,31.2]
# Key positions for shared route. Distances in H, not screen positions.
A=3.8;B=7.5;C=14.15;D0=19.45;D1=24.75;E=29.95;F=33.25;G=37.2;EXIT=39.4
GAPS=[
[(0,1.45),(.7,1.15),(3,1.55),(6,1.45),(8,1.6),(10,1.2),(12,1.05),(13,1.15),(15,1.45),(16.5,1.65),(19,1.7),(22,1.8),(25,2.65),(26.5,2.65),(28.35,1.15),(31.2,1.15),(33,1.4),(35,1.15),(36.7,.96),(39.5,1.5),(41.8,1.5)],
[(0,1.45),(2,1.55),(5,1.7),(8,1.9),(11.8,1.8),(13,1.55),(18,1.48),(22,1.46),(24,1.4),(26,1.45),(27.6,1.6),(41.8,1.6)],
[(0,1.45),(2,1.55),(3.8,1.6),(5,1.0),(6,1.0),(8,1.25),(9,1.3),(12,1.55),(14,1.1),(16,1.0),(19.45,2.2),(20.5,.9),(22.3,1.1),(24.5,1.5),(26.4,1.6),(41.8,1.6)],
[(0,1.45),(2,1.65),(5,1.65),(9,1.6),(12,1.65),(14,1.5),(18,1.5),(21,1.35),(25,1.25),(27.5,1.05),(31.2,1.15),(41.8,1.15)]]
def spline(keys,t):
    if t<=keys[0][0]:return keys[0][1]
    if t>=keys[-1][0]:return keys[-1][1]
    for j,((a,x),(b,y)) in enumerate(zip(keys,keys[1:])):
        if t<=b:
            m=(y-x)/(b-a)
            prev=(x-keys[j-1][1])/(a-keys[j-1][0]) if j else m
            nex=(keys[j+2][1]-y)/(keys[j+2][0]-b) if j+2<len(keys) else m
            q=lambda u,v:2*u*v/(u+v) if u*v>0 else 0
            ma=q(prev,m);mb=q(m,nex);u=(t-a)/(b-a)
            return (2*u**3-3*u*u+1)*x+(u**3-2*u*u+u)*(b-a)*ma+(-2*u**3+3*u*u)*y+(u**3-u*u)*(b-a)*mb
# Monotonic world pursuit. No backward teleport when a character retreats.
HAZARD=[]
for i in range(4):
    h=-1.45;row=[]
    for n in range(N):
        t=n/60;rt=min(t,FIN[i]);x=spline(TRACKS[i],rt)
        h=max(h,x-sample_curve(GAPS[i],rt))
        row.append(h)
    HAZARD.append(row)
def env(t,a,b,c,d):
    return ramp(t,a,b)*(1-ramp(t,c,d))
def wave(t,rate=1):return .5-.5*math.cos(t*math.tau*rate)
def speed(i,t):return (spline(TRACKS[i],min(41.8,t+.008333))-spline(TRACKS[i],max(0,t-.008333)))/max(.0001,min(41.8,t+.008333)-max(0,t-.008333))
def stationary(i,kind,t):
    # Independent articulated action poses, each with start, effort, recovery.
    g=GAITS[i];w=wave(t,1.3)
    if kind=='idle':a=[88,88,-102,-96,-72,-85,-103,-80,-72,-100]
    elif kind=='ready':a=[66,76,-140,-58,-38,25,-48,-125,-131,-48]
    elif kind=='lift':a=[48+30*w,70+10*w,-53+42*w,12+65*w,-64+40*w,16+60*w,-35,-112,-143,-49]
    elif kind=='brace':a=[123-13*w,100,-155,178,-160,165,-137,-90,-42,-73]
    elif kind=='fall':a=[166,123,-133,-170,35,135,-35,-3,-46,-18]
    elif kind=='kneel':a=[59,75,-65,-125,-140,-71,-26,-131,-151,-27]
    elif kind=='crank':a=[66+7*w,75,-12+40*w,42-72*w,-28+38*w,55-74*w,-42,-108,-131,-65]
    elif kind=='check':a=[72,62,-32,33,-112,-35,-65,-92,-112,-74]
    elif kind=='hurt':
        r=ramp(t,15.0,18.35)
        a=[34+19*r,44+26*r,-119,-10,-83,152,-26-29*r,-136+18*r,-154+23*r,-32-24*r]
    elif kind=='limp':a=[60,72,-120,-3,-84,158,-65+24*math.sin(t*math.tau*1.6),-97,-110-22*math.sin(t*math.tau*1.6),-75]
    elif kind=='crawl':a=[13,48,-36+24*w,-105-22*w,-123,15,-13,-140,-155,-30]
    elif kind=='transform':a=[101+4*math.sin(t*11),99,-117-10*w,-76+13*w,-49+14*w,-91,-112,-75,-72,-107]
    elif kind=='pull':a=[119+10*w,109,165,-174,148,-170,-120,-69,-47,-101]
    elif kind=='victory':a=[85,88,-110,-78,-75,-102,-101,-80,-80,-100]
    else:raise ValueError(kind)
    return make_pose(g,a)
def mirror(p):
    return [(V((-a.x,a.y)),V((-b.x,b.y))) for a,b in p]
def actor_state(i,t,x):
    g=GAITS[i];v=speed(i,t);phase=abs(x)*60/g['speed_Hps']
    p,h,c=contact_pose(i,phase)
    q=stationary(i,'idle',t)
    p=blend_pose(g,q,p,clamp(abs(v)/1.4));h=height(p)
    if abs(v)>.9:
        p,h,c=contact_pose(i,phase)
        if v<0:p=mirror(p)
    # Keep early source-like actions on shared physical locations.
    if A0-.62*H<=x*H<=A1+.62*H and abs(v)>1:
        p,h=jump(i,p,x*H,A0-.62*H,A1+.62*H,.30*H)
    elif i!=2 and B0-.45*H<=x*H<=B0+1.38*H and abs(v)>1:
        p,h=jump(i,p,x*H,B0-.45*H,B0+1.38*H,.23*H)
    elif i!=2 and B0+1.5*H<=x*H<=B1+.48*H and abs(v)>1:
        p,h=jump(i,p,x*H,B0+1.5*H,B1+.48*H,.20*H)
    elif C0-.8*H<=x*H<=C1+.7*H and abs(v)>1:p,h=crouch(i,p,x*H)
    modes=[
      [('lift',7.8,8.45,9.5,10.15),('brace',10.05,10.8,12.65,13.05),('fall',12.75,13.2,14.0,14.5),('kneel',14.0,14.65,15.5,16.3),('check',24,24.7,26.25,26.85),('transform',27.5,28.25,31.1,31.6),('pull',33.1,34.1,36.8,37.6),('victory',38.2,39.0,42,43)],
      [('crank',11.75,12.45,14.65,15.15),('brace',14.8,15.35,17.5,18.1),('crank',17.8,18.45,24.7,25.15),('kneel',24.9,25.25,25.5,26.1)],
      [('kneel',3.4,3.9,5.95,6.55),('fall',7.45,7.9,8.45,8.95),('brace',12.6,13.3,15.6,16.15),('check',19.1,19.45,19.6,20.0),('kneel',20.05,20.4,20.85,21.3),('ready',25.8,26.05,26.2,26.4)],
      [('fall',12.0,12.7,13.55,14.1),('hurt',13.7,14.45,18.2,19.0),('limp',18.4,19.05,25.6,26.15),('fall',25.9,26.45,26.9,27.5),('crawl',26.9,27.65,31.0,31.4)]]
    mode='run' if abs(v)>.8 else 'idle'
    for kind,a,b,c,d in modes[i]:
        e=env(t,a,b,c,d)
        if e>0:
            q=stationary(i,kind,t)
            p=blend_pose(g,p,q,e);h=height(p);mode=kind
    if mode in ('brace','crank','pull') and abs(v)<.5:
        h=min(height(p),84)
        p=set_legs(g,p,h,[-34,38])
    if mode=='crawl':
        h=height(p)
    if mode=='limp':
        h=height(p)
    if mode=='run' and B0<=x*H<=B1:h+=8
    return p,h,mode
def add_wall_detail(wall,floor,bodytop):
    before=set(bpy.data.objects)
    for k in range(-2,7):
        x=54+k*325
        rect('Conduit',x+16,bodytop-20,309,4,'#2D3640',-64)
        rect('ConduitShadow',x+16,bodytop-23,309,3,'#0E141D',-64)
        for y in (floor+62,bodytop-28):
            for a in (x+26,x+306):disk('WallRivet',a,y,2.5,'#414B56',-63,n=12)
        if k%2==0:
            rect('VentBorder',x+235,floor+68,61,32,'#121820',-63)
            for j in range(5):rect('VentSlat',x+241,floor+72+j*5,49,2,'#37434E',-62)
    for ob in set(bpy.data.objects)-before:ob.parent=wall
def group_at(name,fn):return snapgroup(name,fn)
def tool_asset():
    def f():
        line('ToolOutline',(-92,0),(92,0),16,'#0A0E13',93)
        line('ToolSteel',(-92,0),(92,0),11,'#8995A2',94)
        line('ToolHighlight',(-83,3),(89,3),2,'#CDD5DF',94.1)
        poly('ToolHook',[(-105,-6),(-100,-16),(-76,-14),(-76,-4),(-95,-3),(-94,8)],'#A5B0BC',94)
        for j in range(7):rect('RubberGrip',43+j*6,-6,3,12,'#343E48',95)
    return group_at('Steel_Service_Bar',f)
def crate_asset():
    def f():
        bevelbox('CrateOuter',-61,0,122,91,'#906941',92)
        for k in range(3):rect('WoodSeam',-56,20+23*k,112,2,'#513B2C',92.2)
        for x in (-51,43):rect('SteelStrap',x,2,8,86,'#9FA8B0',93)
        line('DiagonalBrace',(-52,7),(52,83),9,'#B38B58',93)
        bolts(-58,3,116,83,94)
    return group_at('SuspendedCrate',f)
def hoist_asset():
    def f():
        bevelbox('HoistTop',-125,282,250,19,'#495460',81)
        for x in (-120,120):bevelbox('HoistPost',x-5,0,10,286,'#3D4855',80)
        bevelbox('HoistTrolley',-32,262,64,22,'#66727F',83)
        disk('HoistMotor',0,270,11,'#CC9F42',85)
    return group_at('CraneFrame',f)
def chain_asset():
    def f():
        for j in range(12):
            # Vertically stretched oval links built from layered capsules.
            line('LinkOuter',(-3,-j*14),(3,-j*14-8),8,'#10151C',88)
            line('LinkHighlight',(-3,-j*14),(3,-j*14-8),3.6,'#8D99A5',89)
    return group_at('HoistChain',f)
def transfer_asset():
    def f():
        for x in (-19,165):bevelbox('PortalPost',x,0,19,304,'#53606D',86)
        bevelbox('PortalTop',-19,286,203,18,'#4A5664',86)
        for y in (55,156,259):bolts(-19,y,19,16,87)
    frame=group_at('TransferFrame',f)
    def panel():
        bevelbox('TransferDoor',0,0,165,277,'#3B4755',89)
        for y in (46,103,160,217):rect('DoorRib',4,y,157,9,'#566574',90);rect('DoorLip',4,y+8,157,2,'#8C9AA8',90.1)
        for j in range(7):poly('WarningBand',[(j*23,0),(j*23+12,0),(j*23+22,16),(j*23+10,16)],'#CE9D3D' if j%2==0 else '#111720',91)
    blade=group_at('TransferDoorMoving',panel)
    def wheel():
        disk('ValveBorder',0,0,36,'#131A22',92)
        disk('ValveRim',0,0,32,'#A0AAB5',93)
        disk('ValveInner',0,0,26,'#37414B',93.1)
        for j in range(5):
            a=j*math.tau/5;line('Spoke',(0,0),(27*math.cos(a),27*math.sin(a)),5,'#ADB7C2',94)
        disk('Hub',0,0,9,'#C9D0D7',95)
    wheel=group_at('TransferWheel',wheel)
    return frame,blade,wheel
def exit_asset():
    def f():
        bevelbox('ExitFrame',-16,0,154,259,'#697580',86)
        rect('ExitShadow',0,3,121,236,'#3B3A2C',87)
        # Layered warm depth cue, no texture or bitmap.
        for j in range(14):
            c=round(70+10*j);rect('ExitDepth',7+j*7,4,7,234,'#%02x%02x%02x'%(c,c,max(0,c-31)),88)
        rect('ExitLight',106,5,12,231,'#F4E7BA',89)
        rect('ExitJamb',121,2,9,245,'#A0A6A4',89)
        rect('ExitTop',0,235,130,8,'#C6C4A3',90)
        poly('WarmFloor',[(4,4),(118,4),(163,-10),(-31,-10)],'#6D6751',87)
    return group_at('EmergencyExit',f)
def service_asset():
    def f():
        bevelbox('ServiceTunnel',0,0,205,115,'#566471',87)
        rect('ServiceVoid',9,4,187,99,'#0C1118',88)
        rect('InnerWall',17,7,171,14,'#303C48',89)
        for j in range(6):
            x=9+32*j;poly('WarningTop',[(x,103),(x+13,103),(x+24,114),(x+11,114)],'#D0A644' if j%2==0 else '#1B222A',90)
        rect('TunnelHighlight',5,113,195,2,'#A8B1BD',91)
    return group_at('LowServicePassage',f)
def rail_asset():
    def f():
        bevelbox('HingeRail',0,-9,365,15,'#657281',96)
        for x in (25,90,155,220,285,340):rect('RailTie',x,-14,20,10,'#8E9AA5',96.2)
        line('RailHighlight',(0,7),(365,7),2.5,'#AAB5C1',97)
        disk('Pivot',0,0,13,'#1D252E',97)
        disk('PivotCenter',0,0,7,'#A3ACB6',98)
        bevelbox('RailControl',242,8,37,48,'#535F6C',98)
        disk('ControlLamp',261,44,7,'#CB9E42',99)
    return group_at('FictionalTransferTrack',f)
def latch_asset():
    def f():
        bevelbox('RailServiceStand',-22,0,44,80,'#56626E',93)
        bevelbox('RailLatch',-34,67,68,15,'#C39B47',94)
        disk('Pivot',0,74,9,'#313C47',95)
        line('Handle',(0,74),(45,103),7,'#9AA6B2',95)
    return group_at('ServiceControl',f)
def jam_asset():
    def f():
        for x,y,w,h in [(-30,0,64,27),(-54,18,49,36),(12,5,48,45),(-10,45,46,29)]:
            bevelbox('Scrap',x,y,w,h,'#46525E',91)
            line('ScrapEdge',(x+3,y+h-3),(x+w-3,y+h-3),2,'#ADB8C2',92)
        line('BuckledRod',(-62,0),(44,68),6,'#888F97',92)
    return group_at('MachineJamDebris',f)
def particle(j):
    def f():line('Spark',(0,0),(8+5*(j%4),0),1.5+(j%3)*.5,'#FFC35B' if j%3 else '#FFF3CB',120)
    return group_at('Spark',f)
def setvis(ob,v):
    hide=not v
    for ch in [ob,*ob.children_recursive]:
        if ch.hide_render!=hide:ch.hide_render=hide
def grip(i,p,h,tx,ty,other=None,weight=1.0):
    # Inverse kinematics to the visible contact target, with bounded reach.
    L=lengths(GAITS[i]);sh=p[0][1]
    for j,target in ((2,V((tx,ty-h))),(4,V(other) if other is not None else None)):
        if target is None:continue
        e,w=ik(sh,target,L[j],L[j+1],-1 if j==2 else 1)
        old=p[j][1];end=p[j+1][1]
        if weight<1:
            goal=end.lerp(w,weight);e,w=ik(sh,goal,L[j],L[j+1],-1 if j==2 else 1)
        p[j]=(sh,e);p[j+1]=(e,w)
    return p
def door_progress(i,t):
    if i==1:
        return clamp(.05+.16*ramp(t,13,14.3)-.12*ramp(t,14.4,15.1)+.20*ramp(t,16,17.2)-.10*ramp(t,17.2,18)+.25*ramp(t,20,22.3)+.56*ramp(t,23.2,25.2))
    return .98 if i in (0,2) else .53
def dim_finished(l,done):
    if l.get('dimmed',False)==done:return
    l['dimmed']=done
    factor=.48 if done else 1.0
    for k in ('wall','ties','machine','plate','roll','gate','blade','wedge','rack','tool','hoist','chain','crate','door','doorpanel','wheel','exit','service','rail','latch','latch2','jam'):
        ob=l[k]
        for ch in [ob,*ob.children_recursive]:
            if ch.type!='MESH':continue
            at=ch.data.color_attributes.get('DisplayRGB')
            if at is None:continue
            if ch.name not in l['original_colors']:
                values=[0.]*(len(at.data)*4);at.data.foreach_get('color',values);l['original_colors'][ch.name]=values
            values=l['original_colors'][ch.name]
            at.data.foreach_set('color',[v*factor if j%4!=3 else v for j,v in enumerate(values)])
            ch.data.update()

def place(ob,x,y,scale=1,ang=0,visible=True,sy=None):
    # Cull offscreen objects, not render them across neighboring lanes.
    ob.location=(x,y,0);ob.rotation_euler=(0,0,ang);ob.scale=(scale,scale if sy is None else sy,1)
    setvis(ob,visible and -550<x<1600)
def text_variant(name,txt,x,y,h,color,z,maxw=600):
    ob=text(name,txt,x,y,h,color,z,maxw=maxw);ob.hide_render=True;return ob
def duplicate_mesh(ob,name,c,shrink=1):
    cp=ob.copy();cp.data=ob.data.copy();cp.name=name
    ob.users_collection[0].objects.link(cp);apply_color(cp,c)
    if shrink<1:
        bone=ob.parent.data.bones[ob.vertex_groups[0].name];a=bone.head_local;b=bone.tail_local
        for v in cp.data.vertices:
            p=v.co.copy()
            if bone.name=='head':p.xy=b.xy+(p.xy-b.xy)*shrink
            else:
                u=(b-a).normalized();q=a+u*max(0,min((p-a).dot(u),bone.length));p.xy=q.xy+(p.xy-q.xy)*shrink
            p.z+=.025;v.co=p
    cp.hide_render=True;return cp
def variants(r):
    base=[o for o in r.collection.objects if o.type=='MESH']
    outer=[];inner=[];dim=[]
    for ob in base:
        far=any(k in ob.name for k in ['.far'])
        if r.i in (0,1):
            outer.append(duplicate_mesh(ob,ob.name+'_Outline',FAR[r.i] if far else COLORS[r.i]))
            inner.append(duplicate_mesh(ob,ob.name+'_BlackInterior','#080A0D',.72 if 'head' in ob.name else .53))
        if r.i==3:dim.append(duplicate_mesh(ob,ob.name+'_Injured','#807044' if far else '#B4A06A'))
    return base,outer,inner,dim
def style(v,mode):
    base,outer,inner,dim=v
    for ob in base:ob.hide_render=mode!='normal'
    for ob in outer+inner:ob.hide_render=mode!='outline'
    for ob in dim:ob.hide_render=mode!='dim'
def build(s):
    rs,ls=layout(s);result=[]
    for i,(rig,lane) in enumerate(zip(rs,ls)):
        wall,ties,machine,rotor,floor=lane
        add_wall_detail(wall,floor,floor+318)
        plate=scrap_asset();roll=roller_asset();g,blade=gate_asset();wedge=wedge_asset();rack=rack_asset()
        tool=tool_asset();hoist=hoist_asset();chain=chain_asset();crate=crate_asset();door,doorpanel,wheel=transfer_asset();exit=exit_asset();service=service_asset();rail=rail_asset();latch=latch_asset();latch2=latch_asset();jam=jam_asset()
        spark=[particle(j) for j in range(15)]
        v=variants(rig)
        top=[1715,1334,955,578][i]
        # Original lane label remains; replace only the text band when rank/state changes.
        lbl=group_at('StateBand',lambda:rect('StateBandBackground',54,top-48,972,48,'#090A0D',204.5))
        dot=disk('StateDot',80,top-24,6,COLORS[i],205)
        state=text_variant('StateText','INSANITY' if i==0 else GAITS[i]['name'],98,top-36,32,COLORS[i],205.1,460)
        rank=text_variant('Rank', ['','2ND','1ST','3RD'][i],440,top-33,24,'#F4F4F4',205.2,130) if i else None
        dark=rect('FinishedLaneDim',54,top-379,972,330,'#090C11',155)
        # A final lane retains the exit and machine; use a dark backdrop + dim actor by disappearance.
        # A black panel during the Insanity reveal is in front of props, behind character.
        blackout=rect('PsychologicalBlackout',54,floor-9,972,330,'#050608',99)
        callout=text_variant('InsanityCallout','INSANITY',109,floor+155,75,'#FFFFFF',150,570)
        laugh=text_variant('Laugh','HA HA HA',625,floor+248,27,'#F2F2F2',151,320)
        exit_text=text_variant('DecisionText','An exit...?',450,floor+245,28,'#F4F4F4',151,340)
        # Extra narrative caption only when needed; all events readable with text disabled.
        result.append(dict(rig=rig,wall=wall,ties=ties,machine=machine,rotor=rotor,floor=floor,plate=plate,roll=roll,gate=g,blade=blade,wedge=wedge,rack=rack,tool=tool,hoist=hoist,chain=chain,crate=crate,door=door,doorpanel=doorpanel,wheel=wheel,exit=exit,service=service,rail=rail,latch=latch,latch2=latch2,jam=jam,sparks=spark,original_colors={},dimmed=False,variants=v,band=lbl,dot=dot,state=state,rank=rank,dark=dark,blackout=blackout,callout=callout,callout_scale=callout.scale.copy(),laugh=laugh,exit_text=exit_text))
    return result
def evaluate(s,lanes,n):
    t=n/60;metrics=[]
    for i,l in enumerate(lanes):
        done=t>=FIN[i];x=spline(TRACKS[i],min(t,FIN[i]));hz=HAZARD[i][n]
        if done:hz+=.85*ramp(t,FIN[i],FIN[i]+.9)
        gap=x-hz
        # Position-relative framing, bounded threat and clear look-ahead.
        zoom=1
        if i==0:zoom+=.17*env(t,24.9,26.1,27.0,28.0)
        if i==1:zoom+=.20*env(t,21.5,22.3,24.1,25.1)
        sc=SCALE[i]*zoom;sx=clamp(590+(gap-1.3)*35,555,650)
        if done:sx=735
        if i==0:sx+=145*ramp(t,36.7,38.5)
        if i==0 and 29.7<=t<31.2:sx=770;sc=1.24
        cam=x-sx/(sc*H);screen=lambda wx:(wx-cam)*H*sc
        floor=l['floor']
        l['wall'].location.x=-(cam*H*sc%325);l['ties'].location.x=-(cam*H*sc%58)
        p,h,mode=actor_state(i,t,x)
        op=door_progress(i,t)
        if i==1 and 12.2<t<25.2:
            a=-op*math.tau*2
            cx=(F-.12-x)*H
            # Hands track two spokes of the same rotating wheel.
            a1=a+math.pi; a2=a+math.pi*1.55
            w=env(t,12.2,12.65,24.9,25.2)
            p=grip(i,p,h,cx+27*math.cos(a1),118+27*math.sin(a1),(cx+27*math.cos(a2),118+27*math.sin(a2)-h),w)
        if i==2 and 12.8<t<16.2:
            w=env(t,12.8,13.3,15.65,16.2);p=grip(i,p,h,(18.65-x)*H+40,101,None,w)
        if i==2 and 20.1<t<21.35:
            w=env(t,20.1,20.43,20.9,21.35);p=grip(i,p,h,(D1-x)*H+40,101,None,w)
        if i==2 and 4.0<t<4.8:
            p=grip(i,p,h,(9.25-x)*H,24,None,env(t,4,4.12,4.55,4.8))
        l['rig'].apply_pose(p,h,sx,floor,sc,contacts=[])
        # Actor visibility and state, persistent after injury or transformation.
        outline=(i==0 and (t>=29.7 or 28.35<=t<28.65 or 29.05<=t<29.35)) or (i==1 and t>=22.15)
        st='outline' if outline else 'dim' if i==3 and 13.1<=t else 'normal'
        style(l['variants'],st)
        if done:
            for group in l['variants']:
                for ob in group:ob.hide_render=True
        # Moving helical drill, always in view until intentionally stopped.
        msc=.89 if i!=1 else .84
        tip=screen(hz);theta=0;drop=0;destroy=i==0 and t>=36.7
        if destroy:
            e=ramp(t,36.7,39.5);theta=-.32*e;drop=-22*e
            # Keep the entire damaged machine inside its own lane; final camera
            # reveals wreckage instead of simply sliding the threat offscreen.
            tip=tip*(1-e)+455*e
        l['machine'].location=(tip-270*msc,floor-drop,0);l['machine'].scale=(msc,msc,msc);l['machine'].rotation_euler=(0,0,theta)
        setvis(l['machine'],True)
        l['rotor'].rotation_euler.x=math.tau*(3.2*min(t,36.7)+3.2*max(0,min(t-36.7,2.8))*(1-.45*clamp((t-36.7)/2.8))) if i==0 else math.tau*3.2*min(t,FIN[i])
        # Source-like aftermath: the threat remains near the exit, but motor stops.
        # Obstacles in world coordinates. Each lane has the same geometry.
        tilt=-.75*ramp(hz,A-.2,A+.7)
        place(l['plate'],screen(A),floor,sc,tilt)
        place(l['roll'],screen(B),floor-15*sc,sc)
        ga=ramp(x,C-1.15,C-.45)*(1-ramp(x,C+.55,C+1.0));clear=244-98*ga
        place(l['gate'],screen(C),floor,sc);place(l['blade'],screen(C),floor+clear*sc,sc,sy=(286-clear)/136*sc)
        place(l['rack'],screen(D0+.5),floor,sc)
        # Discipline uses wedge at early stop, later a visible latch.
        if i==2:
            wx=9.25;wy=0;rot=0
            if 3.9<=t<4.8:
                w=p[3][1];wx=x+w.x/H;wy=h+w.y
            elif 4.8<=t<7.75:wx=8.08
            elif t>=7.75:wx=8.08+.45*ramp(t,7.75,8.05);wy=58*math.sin(math.pi*ramp(t,7.75,8.05));rot=-1.5*ramp(t,7.75,8.05)
            place(l['wedge'],screen(wx),floor+wy*sc,sc,rot)
        else:place(l['wedge'],screen(7.9),floor,sc,visible=False)
        # The bar follows the exact near wrist during pickup/holding.
        if i==0:
            if 8.4<=t<12.8 or 15.4<=t<28.25 or 33.1<=t<36.9:
                w=p[3][1];tx=sx+w.x*sc;ty=floor+(h+w.y)*sc;ang=degrees(p[3][1]-p[3][0])*math.pi/180
                if 10.35<=t<12.8 or 33.1<=t<36.9:
                    ang=math.pi+.07*math.sin(t*5)
                    tx-=58*sc
                place(l['tool'],tx,ty,sc,ang)
            elif 12.8<=t<15.4:
                q=clamp((t-12.8)/.8);place(l['tool'],screen(19.6+.55*q),floor+sc*(8+70*math.sin(q*math.pi)),sc,-2.0*q)
            elif 28.25<=t<33.1:place(l['tool'],screen(37.0),floor+9,sc,.03)
            elif t>=36.9:place(l['tool'],screen(38.0),floor+9,sc,-.18)
            else:place(l['tool'],screen(D0),floor+105*sc,sc,math.pi/2)
        else:place(l['tool'],screen(D0),floor+105*sc,sc,math.pi/2)
        place(l['latch'],screen(D1),floor,sc)
        place(l['latch2'],screen(18.65),floor,sc)
        # Hoisted crate swings down after its support shifts, remains as an obstacle.
        ca=env(t,11.65,12.2,12.7,13.2) if i==3 else 0
        cf=ramp(t,12.0,13.15) if i==3 else 0
        crate_x=E+.36+.60*cf;crate_y=179*(1-cf)
        place(l['hoist'],screen(E+.36),floor,sc)
        place(l['chain'],screen(E+.36),floor+264*sc,sc,ang=.22*ca,visible=cf<.96)
        place(l['crate'],screen(crate_x),floor+crate_y*sc,sc,-.52*cf)
        # Obsession's blocked gate, progressive movement and slipping.
        op=door_progress(i,t)
        dh=clamp(op)*245
        place(l['door'],screen(F),floor,sc)
        place(l['doorpanel'],screen(F),floor+dh*sc,sc,sy=(277-dh)/277*sc)
        # Wheel near the actor side of the door, rotation corresponds to progress.
        place(l['wheel'],screen(F-.12),floor+118*sc,sc,-op*math.tau*2)
        place(l['service'],screen(36.25),floor,sc,visible=i==3)
        place(l['exit'],screen(EXIT),floor,sc)
        # Fictional track introduced before the finale. Local pivot animation.
        railturn=ramp(t,36.7,38.5) if i==0 else 0
        place(l['rail'],screen(36.0),floor+96*railturn,sc,-.26*railturn,visible=i==0)
        # Visible jam accounts for the reduced relative advance during interactions.
        isjam=(mode not in ['run','idle','transform','victory'] and abs(speed(i,t))<1.15 and 3<t<29.7)
        place(l['jam'],460 if i==0 and t>=38.2 else screen(hz+.20),floor,sc,visible=isjam or (i==0 and t>=38.2))
        # Sparks from the machinery contact zone; no repeated screen-wide flashes.
        hit=isjam or (A-.12<hz<A+.42) or (B-.1<hz<B+2.8) or (i==0 and 36.4<t<39.8)
        for j,sp in enumerate(l['sparks']):
            life=((n+j*3)%19)/19;ang=.4+j*.57;rx=(20+6*j)*life*math.cos(ang);ry=(12+5*j)*life*math.sin(ang)
            place(sp,tip+rx,floor+125*msc+ry,.8,ang,visible=hit and life<.62 and (j+n//5)%3!=0)
        change=i==0 and t>=29.7 or done
        setvis(l['band'],change);l['dot'].hide_render=not change;l['state'].hide_render=not change
        if l['rank'] is not None:l['rank'].hide_render=not done
        # Keep completed lanes legible; use low contrast by stopping motion,
        # not a full opaque overlay hiding the result.
        l['dark'].hide_render=True
        dim_finished(l,done)
        b=i==0 and 29.7<=t<31.2
        l['blackout'].hide_render=not b;l['callout'].hide_render=not(b and t<31.0)
        if b:
            for k in ('machine','plate','roll','gate','blade','wedge','rack','tool','hoist','chain','crate','door','doorpanel','wheel','exit','service','rail','latch','latch2','jam'):
                setvis(l[k],False)
            for ob in l['sparks']:setvis(ob,False)
            l['callout'].scale=l['callout_scale']*(.83+.17*ramp(t,29.7,30.0))
            apply_color(l['callout'],'#%02x%02x%02x'%tuple([round(255*(1-ramp(t,30.67,31.0)))]*3))
        
        l['laugh'].hide_render=not(i==0 and 28.65<=t<29.7)
        l['exit_text'].hide_render=not(i==0 and 25.2<=t<26.9)
        metrics.append({'actor':GAITS[i]['name'],'x_H':round(x,5),'speed_Hps':round(speed(i,t),4),'gap_H':round(gap,4),'mode':mode,'style':st,'finished':done,'hip':round(h,4)})
    return metrics
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['review','final'],default='review');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=N-1)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    assert 0<=a.start<=a.end<N
    s=configure();s.frame_start=1;s.frame_end=N;s.render.image_settings.compression=12;s.display.render_aa='8'
    lanes=build(s)
    samples=[0,60,180,300,479,510,600,720,798,840,960,1110,1230,1332,1440,1515,1590,1656,1705,1760,1794,1830,1872,1920,2040,2190,2265,2340,2410,2507]
    if a.mode=='review':frames=[n for n in samples if a.start<=n<=a.end]
    else:frames=list(range(a.start,a.end+1))
    assert frames
    s.render.resolution_percentage=100
    out=OUT/'frames';out.mkdir(exist_ok=True)
    report=[];t0=time.monotonic()
    for n in frames:
        s.frame_set(n+1);metrics=evaluate(s,lanes,n);bpy.context.view_layer.update()
        s.render.filepath=str(out/f'f_{n:04d}.png');bpy.ops.render.render(write_still=True)
        report.append({'frame':n,'actors':metrics})
        if n%30==0:print('FRAME',n,'elapsed',round(time.monotonic()-t0,1),flush=True)
    if a.mode=='review' and a.start==0:
        s.frame_set(1);evaluate(s,lanes,0);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'THE_DRILL_SCENE.blend'),compress=True)
    rec={'run_id':os.getenv('GITHUB_RUN_ID'),'commit':os.getenv('GITHUB_SHA'),'blender':bpy.app.version_string,'mode':a.mode,'start':a.start,'end':a.end,'frames':frames,'fps':60,'no_images':not any(im.source in ['FILE','MOVIE','SEQUENCE'] for im in bpy.data.images),'image_sha256':{f.name:sha(f) for f in out.glob('*.png')},'motion':report,'quality_gate':'full-resolution Blender render; no generated imagery'}
    (OUT/'receipt.json').write_text(json.dumps(rec,separators=(',',':')))
if __name__=='__main__':main()
