"""T06: integrated native 2D EP01 INSANITY / machine causal-motion study.
Six-second diagnostic, not a new episode or frame-perfect replica.
Reuses T02 component hierarchy, T03b contact approach, T05c rotor mechanics.
The lever stays in its socket and rebounds (intentional diagnostic simplification).
"""
import bpy,math,sys,json,argparse,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_structured','kay_foundation','kay_machine','kay_release'):sys.path.insert(0,str(ROOT/d))
import machine_study as machine
from rotor_release import spin_points,descendants
from structured_rig import Rig2D,V,ray,rad,empty,attach,xy,smooth
from native_motion_probe import rgb,poly,text
W,H,FPS,N=1080,540,60,360
FLOOR=44.;S=1.35;PIVOT=V(357,355);L=290.;RELEASE=186
GRIPS={'near':276.,'far':249.}
# Frame, pelvis x/y, torso lean left, retained lever angle.
KEYS=[(0,680,150,13,-.55),(24,682,151,10,-.55),(49,671,143,24,-.68),(78,685,149,14,-.54),(110,670,139,25,-.72),(142,684,146,13,-.57),(172,673,137,27,-.72),(186,680,146,18,-.65),(202,714,151,-8,0.),(224,764,143,-6,.22),(246,795,150,4,.22),(269,806,163,1,.22),(305,806,163,0,.22),(359,806,163,0,.22)]
def value(n,j):
    i=next((i for i in range(len(KEYS)-1) if n<=KEYS[i+1][0]),len(KEYS)-2)
    a,b=KEYS[i],KEYS[i+1];return a[j]+(b[j]-a[j])*smooth((n-a[0])/(b[0]-a[0]))
def mix(a,b,t):return a*(1-t)+b*t
def solve(a,b,l1,l2,sign):
    d=(b-a).length;assert abs(l1-l2)+.001<d<l1+l2-.001,(a,b,d)
    u=(b-a)/d;k=(l1*l1-l2*l2+d*d)/(2*d)
    return a+u*k+V(-u.y,u.x)*sign*math.sqrt(l1*l1-k*k)
def distance(p,a,b):
    v=b-a;t=max(0,min(1,(p-a).dot(v)/v.length_squared))
    return (p-a-t*v).length
def pose(n):
    h=V(value(n,1),value(n,2));lean=value(n,3);theta=value(n,4)
    sh=h+ray(rad(90+lean),79*S);head=sh+ray(rad(90+lean*.24),26*S)
    p={'hip':h,'shoulder':sh,'head':head};contacts=[]
    for side,st,en,x0,x1,rest in [('near',188,215,625,767,V(-27,-86)),('far',215,246,715,845,V(24,-82))]:
        u=max(0,min(1,(n-st)/(en-st)))
        a=V(x0+(x1-x0)*smooth(u),FLOOR+6.55*S+35*math.sin(math.pi*u)**2)
        k=solve(h,a,48*S,48*S,-1);toe=a+V(-8*S,0)
        w=PIVOT+ray(theta,GRIPS[side]) if n<=RELEASE else mix(PIVOT+ray(-.65,GRIPS[side]),sh+rest,smooth((n-RELEASE)/12))
        e=solve(sh,w,44*S,43*S,1)
        p[side+'_leg']=(h,k,a,toe);p[side+'_arm']=(sh,e,w)
        if n<=st or n>=en:contacts.append(side)
    def local(v):return (v-V(0,FLOOR))/S
    localpose={k:tuple(local(v) for v in val) if isinstance(val,tuple) else local(val) for k,val in p.items()}
    return localpose,p,theta,contacts
def box(name,x,y,w,h,c,par,z):
    return machine.box(name,x,y,w,h,c,par,z)
def colors():
    for o in list(bpy.data.objects):
        if o.type=='FONT':
            bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH')
        if o.type=='MESH' and not o.data.color_attributes.active_color:
            a=o.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
            a.data.foreach_set('color',list(o.color)*len(o.data.vertices));o.data.color_attributes.active_color=a
def key(o,field,i,n):o.keyframe_insert(field,index=i,frame=n+1)
def show(o,n,yes):o.hide_render=not yes;o.keyframe_insert('hide_render',frame=n+1)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,frame,up,dn=machine.stage();s.frame_end=N;frame.location.x=100.
    bpy.data.objects['AUTHORED_RADIAL_RED_GLOW'].location.x-=228
    # Native persistent character art, recolored to the EP01 INSANITY outline state.
    rig=Rig2D('INSANITY','#080B10',{'scale':S},V(0,FLOOR))
    for o in rig.art:
        if '_outline' in o.name:o.color=rgb('#C5CBD0' if '_far_' in o.name else '#FFFFFF')
        elif '_fill' in o.name:o.color=rgb('#080B10')
    head=rig.head;r=18.8*S
    pts=[(r*math.cos(rad(a)),r*math.sin(rad(a))) for a in range(30,75,3)]+[((r-2.5)*math.cos(rad(a)),(r-2.5)*math.sin(rad(a))) for a in range(72,27,-3)]
    attach(poly('INSANITY_red_head_accent',pts,[tuple(range(len(pts)))],rgb('#BC2145'),0),head,9.2)
    text('rank','INSANITY',32,498,31,'#FFFFFF',25)
    text('diagnostic_caption','KAY / EP01 NATIVE 2D INTEGRATION STUDY',32,13,16,'#ABB3BF',25)
    # A fixed bearing socket and retained lever, all separate editable 2D components.
    rod=empty('CTL_Lever_pivot',loc=(PIVOT.x,PIVOT.y,0))
    box('lever_outline',0,-6,L,12,'#080A0E',rod,12.)
    box('lever_metal',2,-4.2,L-4,8.4,'#B9C2CE',rod,12.03)
    box('lever_edge',2,2.2,L-4,1.4,'#EDF0F5',rod,12.06)
    for side,d in GRIPS.items():empty('CTL_Lever_grip_'+side,rod,(d,0,0))
    machine.circ('bearing_socket_outline',PIVOT.x,PIVOT.y,9,'#10141A',z=12.3)
    machine.circ('bearing_socket',PIVOT.x,PIVOT.y,5,'#9FA8B4',z=12.4)
    # Decoupled moving cutter uses the verified T05c ballistic/drop/roll method.
    upper,spin,marker=up;lower,lowspin,lowmarker=dn
    carrier=empty('CTL_T06_rotor_release',frame,(169,322,0));spin.parent=carrier;marker.parent=carrier
    spin.location=(0,0,0);marker.location=(0,0,0)
    bpy.context.view_layer.update();base=carrier.matrix_world.translation.copy();rotpts=spin_points(spin)
    radius=max(math.hypot(x,y) for x,y in rotpts)
    plate=bpy.data.objects['CTL_upper_bearing']
    for j,(a,b) in enumerate([((-24,19),(-11,8)),((-11,8),(-19,-1)),((-19,-1),(-4,-18))]):
        o=machine.strip('fracture_line_'+str(j),a,b,2.3,'#090B0F',plate,11.4);o['fracture_line']=True
    sparks=[]
    for i in range(18):
        o=empty('CTL_spark_'+str(i))
        shape=machine.polygon('spark_'+str(i),[(-3,-.7),(3,-.5),(4,.6),(-2,.8)],'#FFD18A' if i%3==0 else '#EF8D44',o,18)
        sparks.append((o,shape))
    colors()
    vx,vy,g,decel=290.,100.,880.,1100.;impact=None;impact_dx=None;impact_angle=None
    # A native authored force pulse drives fracture after the last strain peak.
    pulses=(49,110,172);release_spin=.25+math.tau*(.82*RELEASE/FPS)
    rows=[]
    for n in range(N):
        pp,world,theta,ct=pose(n);rig.bake_pose(pp,n+1)
        rod.rotation_euler.z=theta;key(rod,'rotation_euler',2,n)
        load=max(math.exp(-((n-p)/8)**2) for p in pulses)
        plate.rotation_euler.z=.035*load+.14*smooth((n-RELEASE)/10);key(plate,'rotation_euler',2,n)
        for ob in bpy.data.objects:
            if ob.get('fracture_line'):show(ob,n,n>=RELEASE-8)
        dt=max(0.,(n-RELEASE)/FPS)
        if n<=RELEASE:dx=0.;angle=.25+math.tau*.82*n/FPS
        elif impact is None:dx=vx*dt;angle=release_spin+math.tau*.95*(1-math.exp(-.85*dt))/.85
        else:
            roll=min((n-impact)/FPS,vx/decel);dx=impact_dx+vx*roll-.5*decel*roll*roll;angle=impact_angle-(dx-impact_dx)/98.
        lo=min(x*math.sin(angle)+y*math.cos(angle) for x,y in rotpts)
        yy=base.y+vy*dt-.5*g*dt*dt
        if n>RELEASE and impact is None and yy+lo<=FLOOR:impact=n;impact_dx=dx;impact_angle=angle
        if impact is not None:yy=FLOOR-lo
        carrier.location=(169+dx,322+yy-base.y,0)
        for i in (0,1):key(carrier,'location',i,n)
        for ob in (spin,marker):ob.rotation_euler.z=angle;key(ob,'rotation_euler',2,n)
        for ob in (lowspin,lowmarker):ob.rotation_euler.z=.65-math.tau*.93*n/FPS;key(ob,'rotation_euler',2,n)
        for i,(o,shape) in enumerate(sparks):
            start=(49,110,172,186)[i%4]+i%3
            age=(n-start)/FPS;alive=0<=age<.27
            age=max(0,age);theta_s=rad(12+(i*37)%120)
            d=ray(theta_s,85+i*7)
            o.location=(PIVOT.x+d.x*age,PIVOT.y+d.y*age-320*age*age,0)
            o.rotation_euler.z=theta_s;scale=max(.02,1-age*3.6);o.scale=(scale,scale,1)
            for k in (0,1):key(o,'location',k,n);key(o,'scale',k,n)
            key(o,'rotation_euler',2,n);show(shape,n,alive)
        # Orthographic directing only; camera transforms do not alter scene contacts.
        zoom=18*max(math.exp(-((n-p)/20)**2) for p in pulses)
        shake=2.8*math.sin((n-RELEASE)*1.8)*math.exp(-(n-RELEASE)/9) if n>=RELEASE else 0.
        s.camera.data.ortho_scale=W-zoom;s.camera.data.keyframe_insert('ortho_scale',frame=n+1)
        s.camera.location.x=W/2+shake;s.camera.keyframe_insert('location',index=0,frame=n+1)
        rows.append({'frame':n,'phase':'pry' if n<=RELEASE else 'release' if impact is None else 'ground_roll',
                     'gripping':n<=RELEASE,'planted':ct,'force_pulse':load,'rotor':[base.x+dx,yy,angle],'impact':impact})
    assert impact is not None and RELEASE+20<impact<RELEASE+75,impact
    for k,o in rig.ctl.items():
        if o.animation_data and o.animation_data.action:o.animation_data.action.name='ACT_INSANITY_'+k+'_T06'
    s.frame_set(1);bpy.context.view_layer.update();path=out/'KAY_T06_INTEGRATED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    spin=bpy.data.objects['CTL_upper_spin'];low=bpy.data.objects['CTL_lower_carrier'];prefix='CTL_INSANITY_';meshes=[o for o in descendants(spin) if o.type=='MESH']
    minhead=1e9;mintorso=1e9;minfloor=1e9;minrotor=1e9;minlower=1e9;maxgrip=0.;maxfoot=0.;maxlimb=0.;maxcontact=0.;minbladefloor=1e9;prev={}
    for n,row in enumerate(rows):
        s.frame_set(n+1);bpy.context.view_layer.update()
        rod=bpy.data.objects['CTL_Lever_pivot'];a=xy('CTL_Lever_pivot');q=rod.matrix_world@Vector((L,0,0));b=V(q.x,q.y)
        h=xy(prefix+'head');hip=xy(prefix+'root');sh=xy(prefix+'shoulder')
        minhead=min(minhead,distance(h,a,b)-22.3*S-6)
        mintorso=min(mintorso,min(distance(mix(hip,sh,i/64),a,b) for i in range(65))-6.55*S-6-(sh-hip).length/128)
        actual={k:xy(prefix+k) for k in ('root','shoulder','head','near_thigh','near_knee','near_ankle','near_toe','near_upper','near_elbow','near_wrist','far_thigh','far_knee','far_ankle','far_toe','far_upper','far_elbow','far_wrist')}
        for k,q in actual.items():minfloor=min(minfloor,q.y-FLOOR-(22.3 if k=='head' else 6.55)*S)
        for side in ('near','far'):
            if row['gripping']:maxgrip=max(maxgrip,(actual[side+'_wrist']-xy('CTL_Lever_grip_'+side)).length)
            if side in row['planted'] and side in prev and prev[side][0]==n-1:maxfoot=max(maxfoot,(actual[side+'_ankle']-prev[side][1]).length)
            if side in row['planted']:prev[side]=(n,actual[side+'_ankle'])
            for j,l,d in [('thigh','knee',48),('knee','ankle',48),('upper','elbow',44),('elbow','wrist',43)]:
                maxlimb=max(maxlimb,abs((actual[side+'_'+j]-actual[side+'_'+l]).length-d*S))
        center=xy('CTL_upper_spin')
        if n>=RELEASE+18:minlower=min(minlower,(center-xy('CTL_lower_carrier')).length-2*radius)
        if n>=RELEASE:
            # Conservative clearance between cutter envelope and all body segment centerlines.
            chains=[('root','shoulder'),('shoulder','head')]
            for side in ('near','far'):
                chains.extend([(side+'_'+a,side+'_'+b) for a,b in [('thigh','knee'),('knee','ankle'),('ankle','toe'),('upper','elbow'),('elbow','wrist')]])
            minrotor=min(minrotor,*[distance(center,actual[a],actual[b])-radius-(22.3 if b=='head' else 6.55)*S for a,b in chains])
        floor=min((o.matrix_world@v.co).y for o in meshes for v in o.data.vertices)
        minbladefloor=min(minbladefloor,floor-FLOOR)
        if n>=impact:maxcontact=max(maxcontact,abs(floor-FLOOR))
    assert minhead>5 and mintorso>5 and minfloor>-.005 and minrotor>5 and minlower>1 and minbladefloor>-.005,(minhead,mintorso,minfloor,minrotor,minlower,minbladefloor)
    assert max(maxgrip,maxfoot,maxlimb,maxcontact)<.005,(maxgrip,maxfoot,maxlimb,maxcontact)
    assert not any(i.source in ('FILE','MOVIE','SEQUENCE') for i in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-6 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    metrics={'head_bar_clearance_px':minhead,'torso_bar_clearance_px':mintorso,'minimum_body_floor_margin_px':minfloor,
       'rotor_body_clearance_lower_bound_px':minrotor,'lower_rotor_separation_px':minlower,'wrist_grip_error_px':maxgrip,
       'planted_foot_drift_px':maxfoot,'limb_length_error_px':maxlimb,'rotor_ground_error_px':maxcontact,'blade_floor_margin_px':minbladefloor}
    rec={'scope':'T06 native six-second EP01 causal interaction diagnostic. Lever retained rather than thrown; no rigid-body simulation or full replica.',
      'frames':N,'fps':FPS,'resolution':[W,H],'release_frame':RELEASE,'impact_frame':impact,'metrics':metrics,'records':rows,
      'no_reference_images':True,'all_planar':True,'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
    # Persist all-scene technical proof first, render only requested segment to support parallel shards.
    risk=[0,49,110,172,186,202,224,246,269,305,359]
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T06_FRAME',n,flush=True)
if __name__=='__main__':main()
