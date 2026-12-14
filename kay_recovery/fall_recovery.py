"""T04: native 2D fall, support transfer and recovery study.
EP01 Motivation fall/recovery provides the visual vocabulary; this is a compressed
technical exercise, not an exact recreation or a new episode. Reuses T02 rig.
Ballistic hip motion before first collision; authored poses and support locks after.
"""
import bpy,math,sys,json,argparse,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_structured','kay_foundation'):sys.path.insert(0,str(ROOT/d))
from structured_rig import Rig2D,V,ray,rad,interp,xy
from native_motion_probe import rect,text
W,H,FPS,N=1080,720,60,240
S=1.4;ORIGIN=V(98,116);RADIUS=6.55;HEAD_R=22.3
# frame, torso, near thigh/shin, far thigh/shin, near upper/forearm,
# far upper/forearm, near/far foot. All orientations are planar absolute degrees.
RAW=(
(0,84,-80,-98,-108,-78,-75,-55,-108,-140,0,0),
(12,78,-68,-109,-110,-69,-50,-5,-125,-88,0,0),
(24,103,-48,-116,-110,-53,-18,32,-145,-120,0,0),
(38,126,-15,-83,-65,-100,15,35,-160,-150,12,12),
(52,150,22,-46,-22,-55,-40,-110,-150,-50,10,-10),
(66,163,25,-35,-15,-32,-120,-91,-20,-30,0,0),
(84,177,12,-16,-4,-6,-8,-4,12,-20,0,0),
(108,180,5,-8,-4,-6,-5,-8,8,-24,0,0),
(130,145,22,-55,-15,-39,-103,-35,-15,-60,0,0),
(150,101,3,-90,-35,-56,-156,-84,-34,-56,0,0),
(171,57,-28,-116,-25,-125,-130,-91,-50,-55,0,0),
(190,62,-56,-105,-77,-93,-105,-70,-55,-35,0,0),
(216,79,-77,-101,-96,-81,-85,-55,-105,-83,0,0),
(239,84,-80,-98,-108,-78,-75,-55,-108,-140,0,0))
KEYS=[]
for row in RAW:
    if not KEYS:KEYS.append(row);continue
    prev=KEYS[-1]
    KEYS.append((row[0],*[prev[j]+((row[j]-prev[j]+180)%360-180) for j in range(1,len(row))]))
def pose_local(n):
    ta,nt,ns,ft,fs,nu,nf,fu,ff,nfoot,ffoot=[interp(KEYS,n,j) for j in range(1,12)]
    hip=V(0,0);shoulder=ray(rad(ta),79.);head=shoulder+ray(rad(ta),26.)
    p={'hip':hip,'shoulder':shoulder,'head':head}
    for side,t,b,u,f,a in [('near',nt,ns,nu,nf,nfoot),('far',ft,fs,fu,ff,ffoot)]:
        k=ray(rad(t),48.);ank=k+ray(rad(b),48.);toe=ank+ray(rad(a),8.)
        e=shoulder+ray(rad(u),44.);w=e+ray(rad(f),43.)
        p[side+'_leg']=(hip,k,ank,toe);p[side+'_arm']=(shoulder,e,w)
    return p
def points(p):
    q={'root':p['hip'],'torso':p['hip'],'shoulder':p['shoulder'],'head':p['head']}
    for side in ('near','far'):
        h,k,a,t=p[side+'_leg'];s,e,w=p[side+'_arm']
        q.update({side+'_thigh':h,side+'_knee':k,side+'_ankle':a,side+'_toe':t,side+'_upper':s,side+'_elbow':e,side+'_wrist':w})
    return q
def ground(p):
    q=points(p);heights={k:(HEAD_R if k=='head' else RADIUS)-v.y for k,v in q.items()}
    k=max(heights,key=heights.get);return heights[k],k,q[k].x
def offset(p,d):
    return {k:tuple(v+d for v in val) if isinstance(val,tuple) else val+d for k,val in p.items()}
def trajectory():
    poses=[];records=[];prev_x=405.;anchor=None;prev_support=None;impact=None;takeoff=24
    y0=ground(pose_local(takeoff))[0];launch_x=None;impact_x=None
    for n in range(N):
        p=pose_local(n);floor_y,support,sx=ground(p);locked=False
        if n<=takeoff:
            if support!=prev_support:anchor=prev_x+sx
            x=anchor-sx;y=floor_y;locked=True;state='brace'
            if n==takeoff:launch_x=x
        elif impact is None:
            t=(n-takeoff)/FPS;x=launch_x-230*t;y_free=y0+155*t-.5*700*t*t
            if y_free<=floor_y:
                impact=n;impact_x=x;y=floor_y;state='impact';anchor=x+sx
            else:y=y_free;support=None;state='flight'
        elif n<impact+15:
            t=(n-impact)/FPS;x=impact_x-23*(1-math.exp(-t*12));y=floor_y;state='impact_slide'
        else:
            if not records[-1]['locked'] or support!=prev_support:anchor=prev_x+sx
            x=anchor-sx;y=floor_y;locked=True
            state='settle' if n<116 else 'sit_and_brace' if n<165 else 'rise'
        q=offset(p,V(x,y));poses.append(q)
        records.append({'frame':n,'root':[x,y],'state':state,'support':support,'locked':locked,'ground_lift':floor_y})
        prev_x=x;prev_support=support
    assert impact is not None and 45<=impact<=85,impact
    return poses,records,impact
def stage():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    c=bpy.data.cameras.new('Fall_ortho');cam=bpy.data.objects.new(c.name,c);s.collection.objects.link(cam);c.type='ORTHO';c.ortho_scale=W;c.clip_end=1000;cam.location=(W/2,H/2,500);s.camera=cam
    rect('canvas',0,0,W,H,'#090A0D',0);rect('wall',34,ORIGIN.y,1012,465,'#181C25',.1)
    for i in range(5):
        x=45+202*i;rect('wall_panel',x,ORIGIN.y+38,190,416,'#202631',.2);rect('wall_beam',x-6,ORIGIN.y,9,465,'#0E131B',.3)
        rect('panel_bottom_edge',x,ORIGIN.y+37,190,2,'#303846',.4)
    rect('floor',34,ORIGIN.y-10,1012,10,'#10141A',.5);rect('floor_edge',34,ORIGIN.y-2,1012,2,'#46505D',.6)
    text('title','KAY / FALL & RECOVERY',38,644,47,'#FF9147',20)
    text('subtitle','T04 / NATIVE 2D MOTION STUDY',42,602,26,'#D4D4D4',20)
    text('footer','BALLISTIC FLIGHT / CONTACT / SUPPORT TRANSFER',42,57,24,'#ABB2BE',20)
    return s,Rig2D('MOTIVATION','#F6C93A',{'scale':S},ORIGIN)
def audit(s,poses,records):
    prefix='CTL_MOTIVATION_';prev=None;min_ground=1e9;max_slip=0.;max_len=0.;max_pose=0.;max_step=0.;last_root=None
    for n,(pose,row) in enumerate(zip(poses,records)):
        s.frame_set(n+1);bpy.context.view_layer.update();p=points(pose)
        for k,v in p.items():
            pos=xy(prefix+k);max_pose=max(max_pose,(pos-(ORIGIN+S*v)).length)
            margin=pos.y-ORIGIN.y-(HEAD_R if k=='head' else RADIUS)*S;min_ground=min(min_ground,margin)
        root=xy(prefix+'root')
        if last_root is not None:max_step=max(max_step,(root-last_root).length)
        last_root=root
        if row['support'] is not None:
            k=row['support'];pos=xy(prefix+k)
            if row['locked'] and prev is not None and prev[0]['locked'] and prev[0]['support']==k:max_slip=max(max_slip,(pos-prev[1]).length)
            prev=(row,pos)
        else:prev=None
        for side in ('near','far'):
            for a,b,l in [('thigh','knee',48.),('knee','ankle',48.),('ankle','toe',8.),('upper','elbow',44.),('elbow','wrist',43.)]:
                max_len=max(max_len,abs((xy(prefix+side+'_'+a)-xy(prefix+side+'_'+b)).length-l*S))
    assert min_ground>-.005 and max(max_slip,max_len,max_pose)<.005,(min_ground,max_slip,max_len,max_pose)
    assert max_step<25.,max_step
    return {'minimum_floor_clearance_px':min_ground,'locked_support_drift_px':max_slip,'max_limb_length_error_px':max_len,'max_pose_error_px':max_pose,'max_root_step_px':max_step}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,r=stage();poses,rows,impact=trajectory()
    for n,p in enumerate(poses):r.bake_pose(p,n+1)
    for k,ob in r.ctl.items():
        if ob.animation_data and ob.animation_data.action:ob.animation_data.action.name='ACT_MOTIVATION_'+k+'_FALL_RECOVERY'
    s.frame_set(1);bpy.context.view_layer.update()
    path=out/'KAY_T04_FALL_RECOVERY.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    metrics=audit(s,poses,rows)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-7 for v in o.data.vertices) for o in bpy.data.objects if o.get('structured_2d_art'))
    risk=sorted({0,12,24,38,52,impact,66,84,108,130,150,171,190,216,239})
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T04_FRAME',n,flush=True)
    rec={'scope':'native planar fall/recovery technical study, ballistic hip then authored support, not full rigid-body simulation or final artistic approval','frames':N,'fps':FPS,'resolution':[W,H],
      'takeoff_frame':24,'impact_frame':impact,'metrics':metrics,'records':rows,'no_reference_images':True,'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':main()
