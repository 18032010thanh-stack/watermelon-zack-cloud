"""T03: reusable planar two-hand grip / anchored lever / recoil study.
Native structured 2D only, no source pixels or new episode.
Authored load response, not a rigid-body physics solver.
"""
import bpy, math, json, argparse, sys, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kay_structured'));sys.path.insert(0,str(ROOT/'kay_foundation'))
from structured_rig import Rig2D, V, ray, rad, interp, smooth, ik, empty, attach, xy
from native_motion_probe import rgb, rect, poly, disk, capsule, text
W,H,FPS,N=1080,720,60,180
S=1.25;ORIGIN=V(300,120);PIVOT=V(233,104);GRIPS={'near':-128.,'far':-112.};BAR_LENGTH=140.
KEYS=[(0,20,82,8,-.08),(22,34,81,20,-.08),(45,40,82,20,-.32),(60,44,80,24,-.32),(100,38,73,33,.10),(112,31,75,28,.06),(130,30,80,17,-.12),(145,30,82,16,-.05),(179,20,82,8,-.05)]
FEET={'near':V(55,6),'far':V(-10,6)}
def model_to_world(v):return ORIGIN+S*v
def arm_ik(a,target,bend):
    d=(target-a).length;u=(target-a)/d
    assert 1.001<d<86.999,('arm reach',d)
    q=(44**2-43**2+d*d)/(2*d);h=math.sqrt(max(0,44**2-q*q))
    return a+u*q+V(-u.y,u.x)*h*bend
def grip(theta,side):return PIVOT+ray(theta,GRIPS[side])
def sample(n):
    x,y,lean,theta=[interp(KEYS,n,c) for c in range(1,5)]
    hip=V(x,y);shoulder=hip+ray(rad(90-lean),79);head=shoulder+ray(rad(90-lean*.25),26)
    p={'hip':hip,'shoulder':shoulder,'head':head}
    g=smooth(n/22)*smooth((166-n)/21)
    for side,rest in [('near',V(24,-68)),('far',V(-14,-73))]:
        ankle=FEET[side];knee=ik(hip,ankle,48.,48.);p[side+'_leg']=(hip,knee,ankle,ankle+V(8,0))
        wrist=(shoulder+rest)*(1-g)+grip(theta,side)*g
        elbow=arm_ik(shoulder,wrist,-1)
        p[side+'_arm']=(shoulder,elbow,wrist)
    previous_angle=interp(KEYS,max(0,n-4),4)
    response=max(0.,previous_angle)*.72 if n>=64 else 0.
    return p,theta,response,22<=n<=145
def shape(name,points,color,p,z):
    return attach(poly(name,points,[tuple(range(len(points)))],rgb(color),0),p,z)
def box(name,x,y,w,h,c,p,z):
    return shape(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,p,z)
def setup():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    cam=bpy.data.cameras.new('Interaction_ortho');o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o)
    cam.type='ORTHO';cam.ortho_scale=W;cam.clip_end=1000;o.location=(W/2,H/2,500);s.camera=o
    rect('canvas',0,0,W,H,'#090A0D',0)
    rect('steel_wall',35,110,1010,477,'#1B1F2A',.1)
    for i in range(5):
        x=45+i*202;rect('wall_panel',x,147,189,414,'#202631',.2);rect('beam',x-4,147,8,414,'#10151D',.3)
    rect('ground',35,110,1010,9,'#0D1118',.4);rect('ground_edge',35,119,1010,2,'#4B5664',.5)
    text('title','KAY / STRUCTURED 2D INTERACTION',38,645,46,'#FF9147',2)
    text('caption','T03B - GRIP / CLEARANCE / LOAD RESPONSE',42,606,26,'#D4D4D4',2)
    text('footer','KINEMATIC CONTACT TEST  |  NOT A FINISHED SCENE',42,60,25,'#B3BBC7',2)
    rig=Rig2D('DISCIPLINE','#3F7FE9',{'scale':S},ORIGIN)
    w=model_to_world(PIVOT)
    jig=empty('CTL_fixed_fixture',loc=(w.x,w.y,0))
    box('fixture_post_outline',-4,-130,74,214,'#0D1118',jig,3)
    box('fixture_post_face',2,-124,62,202,'#363D48',jig,3.1)
    box('fixture_post_recess',16,-112,35,179,'#202631',jig,3.2)
    box('fixture_base',-38,-131,142,20,'#10141C',jig,3.3)
    box('fixture_base_bevel',-34,-115,134,4,'#58616E',jig,3.4)
    for y in (-100,55):
        for x in (9,57):
            ob=disk('fixture_fastener',4.5,rgb('#9CA5B1'),0);attach(ob,jig,3.6);ob.location.x=x;ob.location.y=y
    pad=empty('CTL_load_plate',jig)
    shape('spring_plate_outline',[(0,-19),(73,-33),(85,-2),(11,17)],'#0B1017',pad,4)
    shape('spring_plate_face',[(5,-14),(70,-27),(78,-6),(13,11)],'#687384',pad,4.1)
    # Bar tip sits at the immobile socket. Actual grip controls are children of this planar prop.
    rod=empty('CTL_bar_tip',loc=(w.x,w.y,0))
    box('bar_black_outline',-BAR_LENGTH*S,-6*S,BAR_LENGTH*S,12*S,'#0B1017',rod,6.9)
    box('bar_steel_face',-(BAR_LENGTH-1)*S,-4.2*S,(BAR_LENGTH-2)*S,8.4*S,'#B6BFCC',rod,7.0)
    box('bar_edge',-(BAR_LENGTH-1)*S,2*S,(BAR_LENGTH-2)*S,1.6*S,'#E1E5EC',rod,7.08)
    for side,d in GRIPS.items():
        empty('CTL_grip_'+side,rod,(d*S,0,0))
        box('grip_band_'+side,d*S-4,-5*S,8,10*S,'#6C7786',rod,7.1)
    attach(disk('socket_outline',15,rgb('#10151D'),0),jig,9.6)
    attach(disk('socket_metal',12,rgb('#707B89'),0),jig,9.7)
    attach(disk('socket_hub',7,rgb('#252C37'),0),jig,9.8)
    # A lower mechanical bumper is a visible fixture, not a raster image.
    box('fixture_stop',-6,-55,35,12,'#414B57',jig,4.5)
    return s,rig,rod,pad
def point_segment_distance(p,a,b):
    v=b-a;t=max(0.,min(1.,(p-a).dot(v)/v.length_squared));return (p-a-t*v).length

def audit(scene,records):
    max_grip=0.;max_foot=0.;max_pivot=0.;max_len=0.;first_load=None;first_response=None;min_head_clearance=1e9;min_torso_clearance=1e9
    pivot=model_to_world(PIVOT);prefix='CTL_DISCIPLINE_'
    for n,row in enumerate(records):
        scene.frame_set(n+1);bpy.context.view_layer.update()
        max_pivot=max(max_pivot,(xy('CTL_bar_tip')-pivot).length)
        rod=bpy.data.objects['CTL_bar_tip'];end=rod.matrix_world@Vector((-BAR_LENGTH*S,0,0));b=V(end.x,end.y);a=xy('CTL_bar_tip')
        h=xy(prefix+'head');hip=xy(prefix+'root');sh=xy(prefix+'shoulder')
        min_head_clearance=min(min_head_clearance,point_segment_distance(h,a,b)-(22.3+6)*S)
        # Conservative lower bound: samples plus half spacing for continuous torso centerline.
        min_torso_clearance=min(min_torso_clearance,min(point_segment_distance(hip+(sh-hip)*i/64,a,b) for i in range(65))-(6.55+6)*S-(sh-hip).length/128)
        if row['theta']>1e-3 and row['attached'] and first_load is None:first_load=n
        if abs(bpy.data.objects['CTL_load_plate'].rotation_euler.z)>1e-4 and first_response is None:first_response=n
        for side,ankle in FEET.items():
            max_foot=max(max_foot,(xy(prefix+side+'_ankle')-model_to_world(ankle)).length)
            if row['attached']:max_grip=max(max_grip,(xy(prefix+side+'_wrist')-xy('CTL_grip_'+side)).length)
            for a,b,length in [('upper','elbow',44.),('elbow','wrist',43.),('thigh','knee',48.),('knee','ankle',48.)]:
                max_len=max(max_len,abs((xy(prefix+side+'_'+a)-xy(prefix+side+'_'+b)).length-S*length))
    assert max(max_grip,max_foot,max_pivot,max_len)<.005
    assert min_head_clearance>5. and min_torso_clearance>5.,(min_head_clearance,min_torso_clearance)
    assert first_load is not None and first_response is not None and first_response>=first_load
    return {'max_attached_wrist_grip_error_px':max_grip,'max_planted_ankle_drift_px':max_foot,'max_pivot_drift_px':max_pivot,
      'max_segment_length_error_px':max_len,'min_head_bar_clearance_px':min_head_clearance,'min_torso_bar_clearance_lower_bound_px':min_torso_clearance,'first_positive_load_frame':first_load,'first_fixture_response_frame':first_response}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(a.out).resolve();root.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,rig,rod,pad=setup();records=[]
    for n in range(N):
        p,theta,response,attached=sample(n);rig.bake_pose(p,n+1)
        for ob,v in ((rod,theta),(pad,response)):
            ob.rotation_euler.z=v;ob.keyframe_insert('rotation_euler',index=2,frame=n+1)
        records.append(dict(frame=n,theta=theta,fixture_response=response,attached=attached))
    rig.name_actions();s.frame_set(1);bpy.context.view_layer.update()
    path=root/'KAY_T03_INTERACTION.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    metrics=audit(s,records)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-7 for v in o.data.vertices) for o in bpy.data.objects if o.get('structured_2d_art'))
    # Render every authored frame, with risk poses first.
    risk=[0,22,45,60,100,112,145,166,179]
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(root/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T03_FRAME',n,flush=True)
    receipt={'scope':'T03B collision-corrected technical 2D interaction test; authored kinematic response, no rigid-body simulation or production approval',
      'blender':bpy.app.version_string,'frames':N,'fps':FPS,'resolution':[W,H],'metrics':metrics,
      'native_structured_planar':True,'no_reference_images':True,'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'records':records}
    (root/'receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
