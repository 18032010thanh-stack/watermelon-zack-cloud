"""Actual Blender opening-scene preview, 0-8 seconds, 60fps. No final render.
Uses recovered EP01 articulated mesh/pose controller and approved Kay header.
Coordinates in nominal EP01 pixels (H=218). Animation is deterministic.
"""
import os,sys,json,math,argparse,hashlib
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preview import *
from rig import *
SCALE=[.9,.72,.9,.9]
A0,A1=3.65*H,4.12*H
B0,B1=7.5*H,10.3*H
C0,C1=14.15*H,14.78*H
SPEEDS=[
[(0,.25),(.5,.35),(1.15,1.2),(1.8,2.8),(4,2.8),(8,2.73)],
[(0,2.1),(.3,2.8),(8,2.8)],
[(0,.55),(.65,2.6),(3.25,2.6),(3.8,0),(6.05,0),(6.7,1.3),(7.4,1.5),(7.75,0),(8,0)],
[(0,.45),(.5,2.25),(1.1,2.8),(4,2.9),(4.7,2.5),(8,2.5)]]
def clamp(x,a=0,b=1):return min(b,max(a,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def ramp(t,a,b):return ease((t-a)/(b-a))
def sample_curve(curve,t):
    for (a,x),(b,y) in zip(curve,curve[1:]):
        if t<=b:return x+(y-x)*ease((t-a)/(b-a))
    return curve[-1][1]
def degrees(v):return math.degrees(math.atan2(v.y,v.x))
def make_pose(g,angs):
    L=lengths(g);root=V((0,0));sh=vec(angs[0],L[0]);head=sh+vec(angs[1],L[1])
    en=sh+vec(angs[2],L[2]);wn=en+vec(angs[3],L[3])
    ef=sh+vec(angs[4],L[4]);wf=ef+vec(angs[5],L[5])
    kn=vec(angs[6],L[6]);an=kn+vec(angs[7],L[7]);kf=vec(angs[8],L[8]);af=kf+vec(angs[9],L[9])
    return [(root,sh),(sh,head),(sh,en),(en,wn),(sh,ef),(ef,wf),(root,kn),(kn,an),(root,kf),(kf,af)]
def blend_pose(g,p,q,a):
    return make_pose(g,[degrees(b-u)+dangle(degrees(b-u),degrees(d-c))*a for (u,b),(c,d) in zip(p,q)])
def height(p):return 4.25-min(p[7][1].y,p[9][1].y)
def set_legs(g,p,h,feet):
    L=lengths(g)
    for k,fx in enumerate(feet):
        j=7+2*k;knee,ankle=ik(V((0,0)),V((fx,4.25-h)),L[j-1],L[j],1)
        p[j-1]=(V((0,0)),knee);p[j]=(knee,ankle)
    return p
def jump(i,p,x,a,b,apex):
    u=clamp((x-a)/(b-a));g=GAITS[i]
    # anticipation -> takeoff -> tuck -> reach -> landing, no length change
    prep=make_pose(g,[61,72,-110,8,-130,22,-34,-120,-130,-65])
    tuck=make_pose(g,[70,75,-38,62,-148,36,5,-120,-152,-65])
    reach=make_pose(g,[73,81,-58,52,-138,-25,-39,-95,-126,-153])
    if u<.12:q=blend_pose(g,p,prep,ease(u/.12))
    elif u<.45:q=blend_pose(g,prep,tuck,ease((u-.12)/.33))
    elif u<.78:q=blend_pose(g,tuck,reach,ease((u-.45)/.33))
    else:q=blend_pose(g,reach,p,ease((u-.78)/.22))
    return q,height(q)+apex*4*u*(1-u)
def crouch(i,p,x):
    g=GAITS[i];amount=ramp(x,C0-.8*H,C0-.22*H)*(1-ramp(x,C1+.1*H,C1+.7*H))
    q=make_pose(g,[42,67,-24,28,-110,12,-30,-119,-136,-45]);q=blend_pose(g,p,q,amount)
    return q,height(q)
def key_obj(ob,n,location=None,rotation=None,scale=None,visible=None):
    if location is not None:ob.location=location;ob.keyframe_insert(data_path='location',frame=n)
    if rotation is not None:ob.rotation_euler=rotation;ob.keyframe_insert(data_path='rotation_euler',frame=n)
    if scale is not None:ob.scale=scale;ob.keyframe_insert(data_path='scale',frame=n)
    if visible is not None:
        for child in [ob,*ob.children_recursive]:
            child.hide_render=not visible;child.keyframe_insert(data_path='hide_render',frame=n)
def panel_asset(name,x,y,w,h):
    bevelbox(name,x,y,w,h,'#4B5765',88);bolts(x,y,w,h,90)
def scrap_asset():
    def f():
        poly('LoosePlate',[(-4,2),(8,29),(55,38),(97,15),(87,2)],'#353F4C',87)
        poly('SteelFace',[(1,4),(10,26),(55,34),(92,15),(84,4)],'#758291',88)
        line('FracturedEdge',(9,26),(55,34),2.3,'#C1CCD6',89)
        line('LowerRib',(10,8),(80,8),3,'#252D38',89)
        disk('Bolt',21,17,4,'#26303C',90);disk('Bolt',70,17,4,'#26303C',90)
    return snapgroup('A_LooseSteelPlate',f)
def roller_asset():
    def f():
        bevelbox('ConveyorFrame',0,-15,B1-B0,18,'#414C58',87)
        rect('ConveyorDarkGap',0,-2,B1-B0,9,'#151B22',88)
        for j in range(11):
            x=29+j*54
            disk('RollerBearing',x,1,22,'#151A20',88)
            disk('RollerSteel',x,1,19,'#788593',89)
            disk('RollerFace',x,1,14,'#4D5967',89.1)
            disk('RollerAxle',x,1,5,'#B1BAC3',90)
            line('RollerGlint',(x-11,11),(x+4,15),2,'#A6B4C2',90)
            rect('RollerMount',x-7,-17,14,9,'#29313D',90)
        for x in range(0,int(B1-B0)-20,30):
            poly('CautionRail',[(x,-14),(x+12,-14),(x+20,-5),(x+8,-5)],'#D0A644' if (x//30)%2==0 else '#171D24',91)
    return snapgroup('B_PoweredRollers',f)
def gate_asset():
    before=set(bpy.data.objects)
    for x in (-22,137):
        bevelbox('GateGuide',x,0,24,286,'#384451',83);rect('GuideChannel',x+8,7,7,274,'#171E26',84)
        bolts(x,0,24,286,85)
    bevelbox('GateMotor',-25,263,191,25,'#465260',85)
    disk('WarningLamp',70,273,8,'#3D2419',86);disk('WarningLamp',70,273,4.7,'#FF923F',86.1)
    base=group('C_GateFrame',[o for o in bpy.data.objects if o not in before])
    def moving():
        bevelbox('GateShutter',0,0,137,136,'#637180',88)
        for j in range(4):
            rect('Reinforcement',4,19+j*27,129,5,'#353F49',89);rect('Lip',4,24+j*27,129,1.6,'#A0ADBA',89.1)
        for j in range(7):
            poly('WarningStrip',[(j*20,0),(j*20+10,0),(j*20+18,12),(j*20+8,12)],'#D8AD42' if j%2==0 else '#1B2028',90)
    blade=snapgroup('C_MovingShutter',moving);return base,blade
def wedge_asset():
    def f():
        poly('WedgeBlack',[(-28,0),(30,0),(30,34),(-13,17)],'#0D1217',92)
        poly('WedgeSteel',[(-25,3),(27,3),(27,30),(-12,15)],'#C69B3C',93)
        line('WearEdge',(-23,5),(24,5),2,'#D9E0E4',94)
        disk('HandleHole',11,13,6,'#303942',94)
    return snapgroup('D_FictionalRailChock',f)
def rack_asset():
    def f():
        for x in (0,105):
            bevelbox('RackPost',x,0,8,190,'#495461',81)
        for y in (6,72,137):bevelbox('RackShelf',0,y,113,9,'#525D6A',82)
        for j,c in enumerate(['#816040','#B28A59','#42505D']):
            bevelbox('Crate',9+j*32,14,27,36,c,84)
            line('BoxBand',(11+j*32,16),(11+j*32,47),3,'#B4B9BF',85)
        for j in range(3):
            line('HangingTool',(20+j*34,145),(20+j*34,176),5,'#9FAAB6',85)
            disk('ToolJoint',20+j*34,177,5,'#5C6772',85)
        rect('ToolNotice',12,92,88,29,'#202A34',85)
        text('Notice','TOOLS',19,99,14,'#DBB44C',86,maxw=76)
    return snapgroup('D_MaintenanceRack',f)
def spark_asset(j):
    def f():
        line('Spark',(0,0),(13+j%4*3,0),2.2,'#F8B83C' if j%3 else '#FFF1C0',120)
    return snapgroup('ContactSpark_'+str(j),f)
def trajectories():
    rows=[];x=[0.]*4;haz=[-1.55*H]*4;last=[0.]*4
    # Integrate actual speeds; derive fixed scene events from position, not teleport.
    ds=0.0
    for n in range(480):
        t=n/60;rv=[sample_curve(SPEEDS[i],t)*H/60 for i in range(4)]
        if n:
            for i in range(4):x[i]+=rv[i]
        if n==228:ds=x[2]
        rows.append({'n':n,'t':t,'x':list(x),'vel':[v*60/H for v in rv]})
    # The wedge pickup/placement is anchored to Discipline's computed stop position.
    ds=rows[228]['x'][2];wedge=ds-.62*H
    for r in rows:
        n=r['n'];t=r['t']
        for i in range(4):
            if n:
                v=sample_curve([(0,.3),(.45,1.1),(1.15,2.48),(8,2.48)],t)*H/60
                # Metal scrap and roller contacts reduce the machine's progression.
                if A0-10<haz[i]<A1+12:v*=.72
                if B0-10<haz[i]<B1:v*=.86
                nxt=haz[i]+v
                if i==2 and 4.3<=t<7.7:nxt=min(nxt,wedge-13)
                # This is a story preview. Enforce a minimum clearance; log this
                # safeguard rather than claiming the hazard timing is final.
                if nxt>r['x'][i]-.52*H:nxt=r['x'][i]-.52*H
                haz[i]=max(haz[i],nxt)
        r['haz']=list(haz);r['wedge_world']=wedge;r['discipline_stop']=ds
    return rows
def actor_pose(i,r):
    t=r['t'];x=r['x'][i];g=GAITS[i];phase=x/(g['speed_Hps']*H/60)
    p,h,c=contact_pose(i,phase)
    # Each jump is defined by real spatial boundaries and advances continuously.
    if A0-.62*H<=x<=A1+.62*H:
        p,h=jump(i,p,x,A0-.62*H,A1+.62*H,.30*H)
    elif i!=2 and B0-.45*H<=x<=B0+1.38*H:
        p,h=jump(i,p,x,B0-.45*H,B0+1.38*H,.23*H)
    elif i!=2 and B0+1.50*H<=x<=B1+.48*H:
        p,h=jump(i,p,x,B0+1.50*H,B1+.48*H,.20*H)
    elif C0-.8*H<=x<=C1+.7*H:
        p,h=crouch(i,p,x)
    # Disciplined handling is a crouch with two planted feet and articulated reach.
    if i==2 and 3.45<t<6.5:
        a=ramp(t,3.45,4.0)*(1-ramp(t,6.0,6.5))
        q=make_pose(g,[55,72,-135,-75,-160,-65,-33,-116,-136,-39]);p=blend_pose(g,p,q,a)
        h=height(p);h=min(h,70+12*(1-a))
        p=set_legs(g,p,h,[34,-41])
        # Reach the fictional chock, carry it back toward the rail and release.
        if t<4.35:
            reach=V((20,12-h))
        elif t<4.85:
            q=ramp(t,4.35,4.85);reach=V((20-77*q,12+29*math.sin(q*math.pi)-h))
        elif t<5.35:
            reach=V((-57,12-h))
        else:
            reach=V((-25,40-h))
        sh=p[0][1];L=lengths(g);e,w=ik(sh,reach,L[2],L[3],-1);p[2]=(sh,e);p[3]=(e,w)
        e,w=ik(sh,reach+V((9,9)),L[4],L[5],1);p[4]=(sh,e);p[5]=(e,w)
    if i==2 and t>=7.55:
        a=ramp(t,7.55,7.9);q=make_pose(g,[119,90,147,82,32,74,-54,-108,-129,-54]);p=blend_pose(g,p,q,a);h=height(p)
    # roller support is a shallow continuous lift; no hard height snap
    support=8*ramp(x,B0-18,B0+18)*(1-ramp(x,B1-18,B1+18))
    return p,h+support
def scene_opening(s,start,end):
    rigs,lanes=layout(s)
    extras=[]
    for i in range(4):
        plate=scrap_asset();roll=roller_asset();gate,blade=gate_asset();wedge=wedge_asset();rack=rack_asset()
        sparks=[spark_asset(j) for j in range(12)]
        extras.append((plate,roll,gate,blade,wedge,rack,sparks))
    rows=trajectories();rec=[]
    for n in range(start,end+1):
        r=rows[n];t=r['t'];f=n-start+1
        for i,(actor,lane,extra) in enumerate(zip(rigs,lanes,extras)):
            wall,ties,machine,rotor,floor=lane;plate,roll,gate,blade,wedge,rack,sparks=extra
            sc=SCALE[i];x=r['x'][i];hz=r['haz'][i];gap=(x-hz)/H
            sx=clamp(545+max(0,gap-1.4)*65,545,770) if i!=1 else clamp(615+max(0,gap-1.5)*58,615,800)
            # world-to-screen transform. Root and props share this camera.
            camera=x-sx/sc;screen=lambda wx:(wx-camera)*sc
            key_obj(wall,f,(-(camera*sc%325),0,0));key_obj(ties,f,(-(camera*sc%58),0,0))
            msc=1.09 if i!=1 else .96
            key_obj(machine,f,(screen(hz)-270*msc,floor,0),scale=(msc,msc,msc))
            key_obj(rotor,f,rotation=(n*math.tau*3/60,0,0))
            p,h=actor_pose(i,r)
            actor.apply_pose(p,h,sx,floor,sc,keyframe=f,contacts=[])
            # Components and their movement.
            tilt=0;drop=0
            if hz>A0-18:
                a=clamp((hz-(A0-18))/(.38*H));tilt=-1.3*ease(a);drop=14*ease(a)
            key_obj(plate,f,(screen(A0),floor-drop,0),rotation=(0,0,tilt),scale=(sc,sc,1))
            key_obj(roll,f,(screen(B0),floor-15*sc,0),scale=(sc,sc,1))
            # Gate shuts as the actor approaches, leaving a narrow crouch passage.
            a=ramp(x,C0-1.2*H,C0-.4*H)*(1-ramp(x,C1+.25*H,C1+.8*H))
            clear=244-98*a
            key_obj(gate,f,(screen(C0),floor,0),scale=(sc,sc,1))
            key_obj(blade,f,(screen(C0),floor+clear*sc,0),scale=(sc,(286-clear)/136*sc,1))
            key_obj(rack,f,(screen(18.6*H),floor,0),scale=(sc,sc,1))
            if i==2:
                wx=r['wedge_world'];wy=0;rot=0
                if t<3.92:wx=r['discipline_stop']+.12*H;wy=28
                elif t<4.85:
                    w=p[3][1];wx=x+w.x;wy=h+w.y
                elif t<5.20:
                    q=ramp(t,4.85,5.2);wx=x+(r['wedge_world']-x)*q;wy=13*(1-q)
                elif t>=7.7:
                    q=clamp((t-7.7)/.3);wx+=.38*H*q;wy=65*math.sin(q*math.pi);rot=-2*q
                key_obj(wedge,f,(screen(wx),floor+wy*sc,0),rotation=(0,0,rot),scale=(sc,sc,1))
            else:key_obj(wedge,f,(-4000,-4000,0),visible=False)
            # Deterministic particles only near active metal contact.
            hit=(A0-24<hz<A1+15) or (B0-18<hz<B1) or (i==2 and 4.5<t<7.7 and abs(hz-(r['wedge_world']-13))<18)
            for j,sp in enumerate(sparks):
                life=((n+j*3)%13)/13
                a=(.4+j*.51);dx=(12+j*4)*life*math.cos(a);dy=(20+j*6)*life*math.sin(a)
                shown=hit and life<.80 and j%2==n//4%2
                key_obj(sp,f,(screen(hz)+dx,floor+150*msc+dy,0),rotation=(0,0,a),visible=shown)
            if n%3==0:rec.append({'frame':n,'actor':GAITS[i]['name'],'root_H':x/H,'speed_Hps':r['vel'][i],'hazard_front_H':hz/H,'gap_H':gap,'hip_height_px':h,'joints':[[list(a),list(b)] for a,b in p]})
    return rec
def main():
    p=argparse.ArgumentParser();p.add_argument('--start',type=int,required=True);p.add_argument('--end',type=int,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    assert 0<=a.start<=a.end<480
    s=configure();rec=scene_opening(s,a.start,a.end)
    s.frame_start=1;s.frame_end=a.end-a.start+1
    for n in (0,60,120,180,239,240,300,360,420,479):
        if a.start<=n<=a.end:
            s.frame_set(n-a.start+1);s.render.resolution_percentage=100;s.render.filepath=str(OUT/f'opening_{n:03d}.png');bpy.ops.render.render(write_still=True)
    s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'OPENING_{a.start:03d}.blend'),compress=True)
    s.render.resolution_percentage=50;s.display.render_aa='8';(OUT/'frames').mkdir(exist_ok=True);s.render.filepath=str(OUT/'frames'/'f_')
    bpy.ops.render.render(animation=True)
    (OUT/'opening_motion.json').write_text(json.dumps(rec,separators=(',',':')))
    (OUT/'receipt.json').write_text(json.dumps({'run_id':os.environ.get('GITHUB_RUN_ID'),'commit':os.environ.get('GITHUB_SHA'),'blender':bpy.app.version_string,'start':a.start,'end':a.end,'frames':a.end-a.start+1,'fps':60,'scope':'opening scene animatic 0-8s only; not complete episode','no_images':not any(im.source in ['FILE','MOVIE','SEQUENCE'] for im in bpy.data.images)},indent=2))
if __name__=='__main__':main()
