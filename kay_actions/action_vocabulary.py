"""Native EP01 movement vocabulary: acceleration, obstacle jump, landing, braking.
Single 4s coherent action with explicit support and ballistic pelvis. No source textures.
The crate is an independently authored planar semantic prop. Reuse calibrated rig.
"""
import bpy,math,sys,json,argparse,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_calibration','kay_direction','kay_structured','kay_foundation','kay_machine'):sys.path.insert(0,str(ROOT/d))
from calibrated_run import CalibratedRig
from structured_rig import V,ray,rad,interp,ik,smooth,xy
from native_motion_probe import rect,text
W,H,FPS,N=1080,540,60,240
S=1.2;O=V(40,44);D=(82.4,53.,48.,28.3,44.,43.,9.8,.57)
T,TH,SH,GAP,UP,FORE,WIDTH,FAR=D;R=WIDTH/2
CR=(470.,550.,0.,55.)
KEYS=[(0,100,90,-4,0),(16,104,86,8,.2),(30,140,78,20,.8),(48,215,83,25,1),(66,290,84,24,1),(84,350,82,24,1),(94,380,65,36,1),(100,395,82,22,1),(145,650,75,28,1),(155,668,62,38,1),(166,686,78,23,.7),(184,715,84,10,.3),(200,720,94,0,0),(239,720,94,0,0)]
STEPS={'near':[(23,43,200,34),(52,70,300,35),(78,94,410,30),(165,184,735,24)],'far':[(9,28,152,28),(36,54,250,39),(64,82,375,37),(148,165,700,26)]}
def groundfoot(side,n):
    x=(112 if side=='near' else 90) if n<145 else (665 if side=='near' else 625)
    for a,b,tx,lift in STEPS[side]:
        if n>=145 and b<145:continue
        if n<a:return V(x,R),True
        if n<b:
            u=(n-a)/(b-a);return V(x+(tx-x)*smooth(u),R+lift*math.sin(math.pi*u)**2),False
        x=tx
    return V(x,R),True
def pose(n):
    x,y,lean,eff=[interp(KEYS,n,j) for j in range(1,5)]
    air=100<n<145;u=(n-100)/45
    if air:
        t=(n-100)/FPS;x=395+340*t
        y=82+((75-82+.5*1000*.75**2)/.75)*t-.5*1000*t*t
    h=V(x,y);s=h+ray(rad(90-lean),T);head=s+ray(rad(90-lean*.24),GAP)
    p={'hip':h,'shoulder':s,'head':head};contacts=[]
    for side in ('near','far'):
        if air:
            start=15 if side=='near' else -20;end=15 if side=='near' else -25
            dx=start+(end-start)*smooth(u)+(14 if side=='near' else -8)*math.sin(math.pi*u)
            ddy=(R-82)*(1-u)+(R-75)*u+52*math.sin(math.pi*u)**.9
            a=V(x+dx,y+ddy);planted=False
        else:a,planted=groundfoot(side,n)
        if planted:contacts.append(side)
        k=ik(h,a,TH,SH);toe=a+V(8,0)
        off=max(-1,min(1,(a.x-x)/48));ua=-96-60*off*eff;fa=ua+80*eff+25*(1-eff)
        if air:ua=-150+95*math.sin(math.pi*u);fa=ua+88
        e=s+ray(rad(ua),UP);w=e+ray(rad(fa),FORE)
        p[side+'_leg']=(h,k,a,toe);p[side+'_arm']=(s,e,w)
    return p,contacts,{'frame':n,'root':[x,y],'state':'run' if n<94 else 'takeoff' if n<=100 else 'flight' if n<145 else 'landing_brake' if n<200 else 'stop'}
def stage():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    cam=bpy.data.cameras.new('Motion_ortho');o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o);cam.type='ORTHO';cam.ortho_scale=W;cam.clip_end=1000;o.location=(W/2,H/2,500);s.camera=o
    rect('canvas',0,0,W,H,'#090A0D',0);rect('wall',0,O.y,W,455,'#181C25',.1)
    for i in range(6):
        x=8+180*i;rect('wall_panel',x,O.y+38,166,412,'#1B202A',.2);rect('beam',x-5,O.y,9,455,'#0E131B',.3)
        rect('panel_lower_edge',x,O.y+37,166,2,'#303846',.4)
    rect('floor',0,O.y-11,W,11,'#11151C',.5);rect('floor_edge',0,O.y-2,W,2,'#3B444F',.6)
    # Local AABB exactly matches outer prop geometry; decorative subparts lie inside it.
    x=O.x+CR[0]*S;y=O.y;w=(CR[1]-CR[0])*S;h=CR[3]*S
    rect('CRATE_outer',x,y,w,h,'#10131A',2)
    rect('CRATE_face',x+2,y+2,w-4,h-4,'#66717E',2.1)
    rect('CRATE_top_rim',x+1,y+h-5,w-2,4,'#A0A8B1',2.2)
    rect('CRATE_base_rim',x+2,y+3,w-4,3,'#39424F',2.2)
    for j in range(3):rect('CRATE_recess_'+str(j),x+11+27*j,y+13,15,h-25,'#343C48',2.3)
    text('title','MADNESS',28,500,29,'#FFFFFF',20)
    text('caption','KAY / NATIVE ACTION VOCABULARY',28,14,16,'#AAB2BE',20)
    return s,CalibratedRig('MADNESS','#FFFFFF',{'scale':S,'dimensions':D},O)
def margin_to_crate(p):
    x,y=p;return math.hypot(max(CR[0]-x,0,x-CR[1]),max(CR[2]-y,0,y-CR[3]))
def audit(s,records):
    prev={};maxslip=0.;maxlen=0.;minfloor=1e9;mincrate=1e9;prefix='CTL_MADNESS_'
    def local(k):return (xy(prefix+k)-O)/S
    for n,row in enumerate(records):
        s.frame_set(n+1);bpy.context.view_layer.update()
        chains=[('root','shoulder',R),('shoulder','head',20.)]
        for side in ('near','far'):
            a=local(side+'_ankle')
            if side in row['contacts'] and side in prev and prev[side][0]==n-1:maxslip=max(maxslip,(a-prev[side][1]).length*S)
            if side in row['contacts']:prev[side]=(n,a)
            for j,k,d in [('thigh','knee',TH),('knee','ankle',SH),('upper','elbow',UP),('elbow','wrist',FORE)]:
                j,k=side+'_'+j,side+'_'+k;maxlen=max(maxlen,abs((local(j)-local(k)).length-d)*S);chains.append((j,k,R))
        for j,k,r in chains:
            a,b=local(j),local(k);minfloor=min(minfloor,(min(a.y,b.y)-r)*S)
            # Lipschitz lower bound from sampled centerline distances, minus radius.
            m=min(margin_to_crate(a+(b-a)*i/64) for i in range(65))-r-(b-a).length/128
            mincrate=min(mincrate,m*S)
    assert max(maxslip,maxlen)<.005 and minfloor>-.005 and mincrate>5,(maxslip,maxlen,minfloor,mincrate)
    return {'planted_foot_drift_px':maxslip,'limb_length_error_px':maxlen,'minimum_floor_clearance_px':minfloor,'minimum_crate_clearance_lower_bound_px':mincrate}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,rig=stage();rows=[]
    for n in range(N):
        p,ct,row=pose(n);rig.bake_pose(p,n+1);row['contacts']=ct;rows.append(row)
    for k,o in rig.ctl.items():
        if o.animation_data and o.animation_data.action:o.animation_data.action.name='ACT_MADNESS_'+k+'_RUN_JUMP_BRAKE'
    s.frame_set(1);bpy.context.view_layer.update();path=out/'KAY_T07_ACTIONS.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    metrics=audit(s,rows)
    assert not any(i.source in ('FILE','MOVIE','SEQUENCE') for i in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-7 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    risk=[0,24,48,84,94,100,107,122,135,145,155,166,184,200,239]
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T07_FRAME',n,flush=True)
    rec={'scope':'native run, obstacle jump, landing and braking vocabulary; not an exact EP01 reconstruction or artistic approval',
      'frames':N,'fps':FPS,'resolution':[W,H],'takeoff_frame':100,'landing_frame':145,'metrics':metrics,'records':rows,
      'no_reference_images':True,'all_planar':True,'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':main()
