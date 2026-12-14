"""EP01 missing action vocabulary, one four-lane native 2D diagnostic.
Independent lift/release, alternating impact, cable tension/snap, hand-supported crawl.
Not a new episode or exact source reconstruction. Every prop and rig remains editable.
"""
import bpy,math,sys,json,argparse,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_calibration','kay_direction','kay_structured','kay_foundation','kay_machine'):sys.path.insert(0,str(ROOT/d))
from calibrated_run import CalibratedRig
from structured_rig import V,ray,rad,smooth,empty,xy,attach
from native_motion_probe import rect,text,poly,disk,rgb
W,H,FPS,N=1080,1920,60,300
D=(82.4,53.,48.,28.3,44.,43.,9.8,.57)
T,TH,SH,GAP,UP,FO,WIDTH,FAR=D;R=WIDTH/2;S=.93
NAMES=('MADNESS','OBSESSION','DISCIPLINE','MOTIVATION')
COLORS=('#FFFFFF','#DA1452','#3F7FE9','#F6C93A')
ORIGINS=[V(54,y) for y in (1360,981,602,223)]
SIDES=('near','far')
def mix(a,b,t):return a*(1-t)+b*t
def val(keys,n,j):
    if n>=keys[-1][0]:return keys[-1][j]
    i=next(i for i in range(len(keys)-1) if n<=keys[i+1][0]);a,b=keys[i],keys[i+1]
    return a[j]+(b[j]-a[j])*smooth((n-a[0])/(b[0]-a[0]))
def solve(a,b,l1,l2,sign):
    d=(b-a).length
    assert abs(l1-l2)+.001<d<l1+l2-.001,(a,b,d)
    u=(b-a)/d;q=(l1*l1-l2*l2+d*d)/(2*d)
    return a+u*q+V(-u.y,u.x)*sign*math.sqrt(l1*l1-q*q)
def assemble(h,ang,ha,feet,wrists,ls,arms,face):
    sh=h+ray(rad(ang),T);head=sh+ray(rad(ha),GAP)
    p={'hip':h,'shoulder':sh,'head':head}
    for i,side in enumerate(SIDES):
        a=feet[i];k=solve(h,a,TH,SH,ls);w=wrists[i];e=solve(sh,w,UP,FO,arms[i])
        p[side+'_leg']=(h,k,a,a+V(face*8,0));p[side+'_arm']=(sh,e,w)
    return p
LIFT_H=[(0,555,94,0),(20,553,72,22),(38,545,45,50),(60,548,69,38),(86,550,88,25),(112,545,94,10),(136,540,94,12),(150,540,92,15),(164,555,83,0),(190,555,94,0),(299,555,94,0)]
LIFT_C=[(0,450,28),(38,450,28),(60,438,89),(86,435,153),(112,437,225),(136,430,226),(150,435,222)]
def lift(n):
    h=V(val(LIFT_H,n,1),val(LIFT_H,n,2));lean=val(LIFT_H,n,3);ang=90+lean;ha=90+lean*.24;sh=h+ray(rad(ang),T)
    t=max(0.,(n-150)/FPS);land=(90+math.sqrt(90**2+2*850*(222-28)))/850
    c=V(val(LIFT_C,n,1),val(LIFT_C,n,2)) if n<=150 else V(435-220*min(t,land)-30*smooth((t-land)/.5),max(28.,222+90*t-.5*850*t*t))
    g=smooth((n-22)/16)*smooth((164-n)/14);grips=[c+V(37,-7),c+V(37,7)]
    rest=[sh+V(-32,-62),sh+V(10,-66)]
    wrists=[mix(rest[i],grips[i],g) for i in range(2)]
    if n>150:wrists=[mix(V(435,222)+V(37,-7 if i==0 else 7),rest[i],smooth((n-150)/12)) for i in range(2)]
    p=assemble(h,ang,ha,[V(528,R),V(550,R)],wrists,-1,[1,1],-1)
    return p,{'crate':list(c),'grips':[list(v) for v in grips],'held':38<=n<=150,'feet':['near','far']}
HITS=[(25,38,42,65,0,169,5),(80,94,98,120,1,183,8),(145,157,161,183,0,162,6),(205,217,221,245,1,179,10)]
def punch(n):
    u=[0.,0.];wy=[169,183];resp=0.;contacts=[];hits=0
    for st,hit,rel,end,side,y,a in HITS:
        w=smooth((n-st)/(hit-st))*smooth((end-n)/(end-rel))
        if w>0:u[side]=w;wy[side]=y
        if hit<=n<=rel:contacts.append(SIDES[side])
        if n>=hit:resp+=a*smooth((n-hit)/3)*math.exp(-(n-hit)/12);hits+=1
    g=max(u);h=V(610+15*g,92-5*g);ang=90-13-16*g;sh=h+ray(rad(ang),T)
    wrists=[mix(sh+(V(-20,-65) if i==0 else V(17,-65)),V(735+resp-R,wy[i]),u[i]) for i in range(2)]
    p=assemble(h,ang,85,[V(590,R),V(650,R)],wrists,1,[-1,-1],1)
    return p,{'wall_x':735+resp,'contacts':contacts,'hits':hits,'feet':['near','far']}
ANCHOR=V(760,265);SNAP=160;SEG=16;CABLE_W=3.4
def cable_point(t,g):
    grip=V(610-50*g,155-8*g);sag=105-100*g
    return mix(grip,ANCHOR,t)+V(0,-sag*math.sin(math.pi*t))
def cable(n):
    g=smooth((n-45)/115);rec=smooth((n-SNAP)/18)
    h=V(540-30*g+18*rec,92-8*g+6*rec);ang=90-10+18*g-8*rec;sh=h+ray(rad(ang),T)
    a=smooth((n-20)/25)*(1-rec)
    grips=[cable_point(0,g),cable_point(.09,g)]
    wrists=[mix(sh+V(17,-68),grips[0],a),mix(sh+V(-12,-67),grips[1],a)]
    p=assemble(h,ang,90,[V(495,R),V(555,R)],wrists,1,[-1,-1],1)
    left=[cable_point(.5*j/SEG,g) for j in range(SEG+1)]
    right=[cable_point(.5+.5*j/SEG,g) for j in range(SEG+1)]
    if n>SNAP:
        t=(n-SNAP)/FPS;left0=[cable_point(.5*j/SEG,1) for j in range(SEG+1)]
        dy=-420*t*t;dy=max(dy,CABLE_W-min(v.y for v in left0))
        flatten=smooth((n-186)/45)
        left=[V(v.x+24*min(t,.8),mix(v.y+dy,CABLE_W,flatten)) for v in left0]
        end=mix(cable_point(.5,1),V(743,120),smooth((n-SNAP)/22))
        right=[mix(end,ANCHOR,j/SEG)+V(6*math.sin(math.pi*j/SEG)*math.sin(t*10)*math.exp(-2*t),0) for j in range(SEG+1)]
    return p,{'left':[list(v) for v in left],'right':[list(v) for v in right],'grips':[list(v) for v in grips],'held':45<=n<=SNAP,'feet':['near','far']}
def crawl(n):
    ph=4.8*smooth(n/280);x=300+56*ph;h=V(x,24+2.5*math.sin(4*math.pi*ph));ang=15+3*math.sin(2*math.pi*ph)
    feet=[V(x-93,R),V(x-88,R+3+2*math.sin(2*math.pi*ph))];wrists=[];contacts=[]
    for i,off in enumerate((0.,.5)):
        a=ph+off;k=math.floor(a);f=a-k;st=.68;anchor=300+(k-off+st/2)*56+95
        if f<st:wrists.append(V(anchor,R));contacts.append([SIDES[i],k])
        else:
            u=(f-st)/(1-st);wrists.append(V(anchor+56*smooth(u),R+18*math.sin(math.pi*u)**2))
    p=assemble(h,ang,43,feet,wrists,-1,[1,1],1)
    return p,{'hands':contacts,'feet':[]}
def world(i,p):return ORIGINS[i]+S*V(*p)
def local_box(name,x,y,w,h,c,parent,z):
    return attach(poly(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[(0,1,2,3)],rgb(c),0),parent,z)
def set_xy(o,v,n):
    o.location.x=v.x;o.location.y=v.y
    for j in (0,1):o.keyframe_insert('location',index=j,frame=n+1)
def set_angle(o,a,n):
    o.rotation_euler.z=a;o.keyframe_insert('rotation_euler',index=2,frame=n+1)
def cable_chain(name):
    # Fixed planar mesh topology: separately editable native segment transforms and round joints.
    parts=[];joints=[]
    for j in range(SEG):
        p=poly(name+'_segment_'+str(j),[(0,-CABLE_W*S/2),(1,-CABLE_W*S/2),(1,CABLE_W*S/2),(0,CABLE_W*S/2)],[(0,1,2,3)],rgb('#F18B43'),5.0)
        p['native_cable_segment']=True;parts.append(p)
    for j in range(SEG+1):
        o=disk(name+'_joint_'+str(j),CABLE_W*S/2,rgb('#F18B43'),5.03);joints.append(o)
    return parts,joints
def bake_chain(chain,pts,n):
    parts,joints=chain;v=[world(2,p) for p in pts]
    for j,o in enumerate(parts):
        a,b=v[j:j+2];d=b-a;set_xy(o,a,n);set_angle(o,math.atan2(d.y,d.x),n)
        o.scale.x=d.length;o.keyframe_insert('scale',index=0,frame=n+1)
    for j,o in enumerate(joints):set_xy(o,v[j],n)
def stage():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    c=bpy.data.cameras.new('Native_orthographic');cam=bpy.data.objects.new(c.name,c);s.collection.objects.link(cam);c.type='ORTHO';c.ortho_scale=H;c.clip_end=1000;cam.location=(W/2,H/2,500);s.camera=cam
    rect('canvas',0,0,W,H,'#0B0C10',0)
    text('title','KAY / NATIVE ACTION LIBRARY',32,1806,49,'#FF9147',20)
    text('subtitle','EP01 / FOUR INDEPENDENT EDITABLE ACTIONS',35,1756,25,'#D4D4D4',20)
    labels=('LIFT / RELEASE','ALTERNATING IMPACT','CABLE TENSION / SNAP','HAND-SUPPORTED CRAWL');rigs=[]
    for i,(name,color,O) in enumerate(zip(NAMES,COLORS,ORIGINS)):
        rect('wall_'+name,54,O.y,972,318,'#171C25',.1)
        for j in range(5):
            x=60+194*j;rect('panel_'+name,x,O.y+30,179,275,'#1D222C',.2);rect('beam_'+name,x-6,O.y,9,306,'#0E131B',.3)
        rect('floor_'+name,54,O.y-9,972,9,'#10151C',.5);rect('floor_edge_'+name,54,O.y-2,972,2,'#414B56',.6)
        text('name_'+name,name,67,O.y+327,28,color,20);text('action_'+name,labels[i],425,O.y+328,23,'#B4BAC4',20)
        rigs.append(CalibratedRig(name,color,{'scale':S,'dimensions':D},O))
    crate=empty('CTL_crate');crate.location.z=0
    for name,x,y,w,h,c,z in [('border',-37,-28,74,56,'#0B1016',4),('face',-35,-26,70,52,'#687381',4.1),('top',-35,22,70,3,'#AAB2BC',4.2),('base',-35,-25,70,3,'#353F4A',4.2),('slot1',-22,-16,12,32,'#2E3641',4.3),('slot2',-5,-16,12,32,'#2E3641',4.3),('slot3',12,-16,12,32,'#2E3641',4.3)]:
        local_box('crate_'+name,x*S,y*S,w*S,h*S,c,crate,z)
    for i,side in enumerate(SIDES):empty('CTL_crate_grip_'+side,crate,(37*S,(-7 if i==0 else 7)*S,0))
    wall=empty('CTL_impact_panel')
    for name,x,y,w,h,c,z in [('outline',0,0,65,286,'#090D13',3),('face',3,3,59,280,'#3A4350',3.1),('rim',3,3,3,280,'#858F9E',3.2),('recess',13,15,41,252,'#252D38',3.3)]:
        local_box('impact_panel_'+name,x*S,y*S,w*S,h*S,c,wall,z)
    anchor=world(2,ANCHOR);rect('cable_socket',anchor.x-9,anchor.y-5,18,10,'#77818E',5.1)
    left=cable_chain('CABLE_FREE');right=cable_chain('CABLE_ANCHORED')
    # Small non-graphic color accent on the trailing injured lower leg.
    rig=rigs[3];leg=rig.ctl['near_ankle']
    local_box('drag_leg_accent',-5*S,-2*S,7*S,4*S,'#B76D50',leg,8.8)
    text('footer','TECHNICAL STUDY / NO SOURCE FRAME GEOMETRY / 60 FPS',35,90,21,'#AAB2BE',20)
    return s,rigs,crate,wall,left,right
def audit(s,rows):
    minfloor=1e9;maxlen=0.;maxlock=0.;maxgrip=0.;wallgap=1e9;crate_gap=1e9;maxwallhit=0.;maxcable=0.;anchor_error=0.;seam_error=0.;final_gap=0.;cable_floor=1e9;max_segment_join=0.;max_cable_path_grip=0.;crate_floor=1e9;prev={}
    for n,row in enumerate(rows):
        s.frame_set(n+1);bpy.context.view_layer.update()
        for i,name in enumerate(NAMES):
            pref='CTL_'+name+'_';O=ORIGINS[i];r=row[i]
            def pos(k):return (xy(pref+k)-O)/S
            chains=[('root','shoulder',R),('head','head',20.)]
            for side in SIDES:
                for a,b,l in [('thigh','knee',TH),('knee','ankle',SH),('upper','elbow',UP),('elbow','wrist',FO)]:
                    aa,bb=side+'_'+a,side+'_'+b;maxlen=max(maxlen,abs((pos(aa)-pos(bb)).length-l)*S);chains.append((aa,bb,R))
                if side in r.get('feet',[]):
                    p=pos(side+'_ankle');key0=(i,side,'foot')
                    if key0 in prev and prev[key0][0]==n-1:maxlock=max(maxlock,(p-prev[key0][1]).length*S)
                    prev[key0]=(n,p)
            for side,anchor_id in r.get('hands',[]):
                p=pos(side+'_wrist');key0=(i,side,'wrist',anchor_id)
                if key0 in prev and prev[key0][0]==n-1:maxlock=max(maxlock,(p-prev[key0][1]).length*S)
                prev[key0]=(n,p)
            for a,b,rad0 in chains:
                p,q=pos(a),pos(b);minfloor=min(minfloor,(min(p.y,q.y)-rad0)*S)
                if i==1:wallgap=min(wallgap,(r['wall_x']-max(p.x,q.x)-rad0)*S)
                if i==0 and (a=='root' or a=='head' or '_thigh' in a or '_knee' in a):
                    cx,cy=r['crate']
                    def gap(v):return math.hypot(max(cx-37-v.x,0,v.x-cx-37),max(cy-28-v.y,0,v.y-cy-28))
                    margin=min(gap(mix(p,q,j/40)) for j in range(41))-rad0-(q-p).length/80
                    crate_gap=min(crate_gap,margin*S)
            if i==0:
                crate_floor=min(crate_floor,xy('CTL_crate').y-O.y-28*S)
            if i==0 and r['held']:
                for side in SIDES:maxgrip=max(maxgrip,(xy(pref+side+'_wrist')-xy('CTL_crate_grip_'+side)).length)
            if i==1:
                for side in r['contacts']:maxwallhit=max(maxwallhit,abs(pos(side+'_wrist').x+R-r['wall_x'])*S)
            if i==2:
                if r['held']:
                    for j,side in enumerate(SIDES):maxcable=max(maxcable,(xy(pref+side+'_wrist')-world(2,r['grips'][j])).length)
                # Verify the actual persisted segment endpoints and lower edge against the floor.
                path_points=[]
                for chain in ('CABLE_FREE','CABLE_ANCHORED'):
                    for j in range(SEG):
                        o=bpy.data.objects[chain+'_segment_'+str(j)]
                        v=o.matrix_world@Vector((1,0,0));start=xy(chain+'_joint_'+str(j));end_joint=xy(chain+'_joint_'+str(j+1))
                        max_segment_join=max(max_segment_join,(xy(o.name)-start).length,(V(v.x,v.y)-end_joint).length)
                        cable_floor=min(cable_floor,start.y-O.y-CABLE_W*S/2,end_joint.y-O.y-CABLE_W*S/2)
                        if chain=='CABLE_FREE':path_points.append((start,end_joint))
                if r['held']:
                    for side in SIDES:
                        wrist=xy(pref+side+'_wrist');dd=1e9
                        for a0,b0 in path_points:
                            d=b0-a0;t=max(0.,min(1.,(wrist-a0).dot(d)/d.length_squared));dd=min(dd,(wrist-a0-d*t).length)
                        max_cable_path_grip=max(max_cable_path_grip,dd)
                # Verify persisted cable endpoints rather than only authored equations.
                a=xy('CABLE_FREE_joint_'+str(SEG));b=xy('CABLE_ANCHORED_joint_0')
                end=xy('CABLE_ANCHORED_joint_'+str(SEG));anchor_error=max(anchor_error,(end-world(2,ANCHOR)).length)
                if n<=SNAP:seam_error=max(seam_error,(a-b).length)
                if n==N-1:final_gap=(a-b).length
    assert max(maxlen,maxlock,maxgrip,maxwallhit,maxcable,anchor_error,seam_error,max_segment_join)<.005,(maxlen,maxlock,maxgrip,maxwallhit,maxcable,anchor_error,seam_error)
    assert minfloor>-.005 and wallgap>-.005 and crate_gap>-.005 and cable_floor>-.005 and crate_floor>-.005 and max_cable_path_grip<.5 and final_gap>20,(minfloor,wallgap,crate_gap,final_gap)
    return {'min_body_floor_margin_px':minfloor,'max_segment_length_error_px':maxlen,'max_locked_support_drift_px':maxlock,
      'max_crate_grip_error_px':maxgrip,'min_crate_body_clearance_px':crate_gap,'min_wall_clearance_px':wallgap,'max_punch_contact_error_px':maxwallhit,
      'max_cable_grip_error_px':maxcable,'max_cable_anchor_error_px':anchor_error,'pre_snap_seam_error_px':seam_error,'final_split_gap_px':final_gap,'minimum_cable_floor_margin_px':cable_floor,'maximum_segment_join_error_px':max_segment_join,'max_wrist_to_cable_path_px':max_cable_path_grip,'minimum_crate_floor_margin_px':crate_floor}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,rigs,crate,wall,left,right=stage();rows=[]
    for n in range(N):
        row=[]
        for i,fn in enumerate((lift,punch,cable,crawl)):
            p,r=fn(n);rigs[i].bake_pose(p,n+1);row.append(r)
        set_xy(crate,world(0,row[0]['crate']),n);set_xy(wall,world(1,(row[1]['wall_x'],0)),n)
        bake_chain(left,row[2]['left'],n);bake_chain(right,row[2]['right'],n);rows.append(row)
    for r in rigs:r.name_actions()
    s.frame_set(1);bpy.context.view_layer.update();path=out/'KAY_NATIVE_ACTION_LIBRARY.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    metrics=audit(s,rows)
    assert not any(i.source in ('FILE','MOVIE','SEQUENCE') for i in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-6 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    rec={'scope':'native 2D EP01 action vocabulary, independent technical studies, not full episode or final artistic approval',
      'frames':N,'fps':FPS,'resolution':[W,H],'metrics':metrics,'no_reference_images':True,'all_planar':True,
      'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'records':rows}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
    risk=[0,25,38,60,86,112,145,150,160,161,180,205,217,250,299]
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('ACTION_LIBRARY_FRAME',n,flush=True)
if __name__=='__main__':main()
