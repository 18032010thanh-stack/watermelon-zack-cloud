"""T05b: independent planar rotor release, clearance and ground contact study.
Reuse T05a art. No source image input, no QMS, no rigid-body solver claim.
Authored release timing plus gravity and exact transformed blade floor bounds.
"""
import bpy,math,sys,json,argparse,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_machine','kay_structured','kay_foundation'):sys.path.insert(0,str(ROOT/d))
from machine_study import stage,empty,polygon,strip,box,circ,TAU
from structured_rig import interp,smooth
W,H,FPS,N=1080,540,60,180
RELEASE=48;DROP=48;CLEAR_FRAME=75;FLOOR=44.
VX=390.;VY=90.;GRAVITY=880.;ROLL_DECEL=680.

def descendants(o):
    for c in o.children:
        yield c;yield from descendants(c)
def spin_points(spin):
    bpy.context.view_layer.update();inv=spin.matrix_world.inverted();pts=[]
    for o in descendants(spin):
        if o.type!='MESH':continue
        m=inv@o.matrix_world
        for v in o.data.vertices:
            w=m@v.co;pts.append((w.x,w.y))
    assert len(pts)>500;return pts
def key(ob,field,i,n):
    ob.keyframe_insert(field,index=i,frame=n+1)
def visibility(ob,visible,n):
    ob.hide_render=not visible;ob.keyframe_insert('hide_render',frame=n+1)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,frame,up,dn=stage();s.frame_end=N
    upper,spin,marker=up;lower,lower_spin,lower_marker=dn
    # Independent release root; frame bearing and lower cutter retain their own identity.
    carrier=empty('CTL_UPPER_RELEASE_ROOT',frame,(169,322));carrier['release_frame']=RELEASE
    spin.parent=carrier;marker.parent=carrier
    spin.location=(0,0,0);marker.location=(0,0,0)
    pts=spin_points(spin);base=carrier.matrix_world.translation.copy()
    plate=bpy.data.objects['CTL_upper_bearing']
    seam=[]
    for j,(a,b) in enumerate([((-24,19),(-11,8)),((-11,8),(-19,-1)),((-19,-1),(-4,-18))]):
        seam.append(strip('bearing_fracture_'+str(j),a,b,2.6,'#0A0D12',plate,11.4))
    debris=[]
    for i in range(9):
        ob=empty('CTL_RELEASE_FRAGMENT_'+str(i))
        shape=polygon('release_fragment_'+str(i),[(-4,-2),(5,-1),(3,2),(-3,3)],'#E3AB5C' if i<4 else '#8995A5',ob,14)
        debris.append((ob,shape))
    impact=None;impact_x=None;impact_angle=None;rows=[]
    ar=.25+TAU*(.75*RELEASE/FPS+.28*(RELEASE/FPS)**2)
    omega=TAU*(.75+.56*RELEASE/FPS)
    for n in range(N):
        t=n/FPS;tt=max(0.,(n-RELEASE)/FPS)
        if n<=RELEASE:dx=0.;angle=.25+TAU*(.75*t+.28*t*t)
        elif impact is None:
            dx=VX*tt;angle=ar+omega*(1-math.exp(-.85*tt))/.85
        else:
            dt=min((n-impact)/FPS,VX/ROLL_DECEL);dx=impact_x+VX*dt-.5*ROLL_DECEL*dt*dt
            angle=impact_angle-(dx-impact_x)/98.
        lo=min(x*math.sin(angle)+y*math.cos(angle) for x,y in pts)
        free_y=base.y+VY*tt-.5*GRAVITY*tt*tt
        if impact is None and n>=DROP and free_y+lo<=FLOOR:
            impact=n;impact_x=dx;impact_angle=angle
        y=FLOOR-lo if impact is not None else free_y
        carrier.location=(169+dx,322+y-base.y,0)
        for i in (0,1):key(carrier,'location',i,n)
        for o in (spin,marker):o.rotation_euler.z=angle;key(o,'rotation_euler',2,n)
        ad=.65-TAU*(1.02*t+.08*math.sin(t*2.5))
        for o in (lower_spin,lower_marker):o.rotation_euler.z=ad;key(o,'rotation_euler',2,n)
        plate.rotation_euler.z=.12*smooth((n-RELEASE)/14)
        key(plate,'rotation_euler',2,n)
        for ob in seam:visibility(ob,n>=RELEASE-5,n)
        for i,(ob,shape) in enumerate(debris):
            start=RELEASE+(i%3)*2;dt=max(0,(n-start)/FPS);alive=start<=n<start+24+i%3
            vx=105+i*19;vy=150+((i*43)%170)
            ob.location=(base.x+vx*dt,base.y+vy*dt-500*dt*dt,0)
            ob.rotation_euler.z=(i*.61+dt*(7+i*.4))
            ob.scale=(max(.01,1-dt*1.7),)*2+(1.,)
            for k in (0,1):key(ob,'location',k,n);key(ob,'scale',k,n)
            key(ob,'rotation_euler',2,n);visibility(shape,alive,n)
        rows.append({'frame':n,'x':base.x+dx,'y':y,'angle':angle,'released':n>=RELEASE,'contact':impact is not None})
    assert impact is not None and CLEAR_FRAME<impact<135,impact
    s.frame_set(1);bpy.context.view_layer.update()
    path=out/'SHREDDER_T05B_RELEASE.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    spin=bpy.data.objects['CTL_upper_spin'];low=bpy.data.objects['CTL_lower_carrier'];fr=bpy.data.objects['CTL_machine_frame']
    s.frame_set(1);bpy.context.view_layer.update();low0=low.matrix_world.translation.copy();fr0=fr.matrix_world.translation.copy()
    minfloor=1e9;minframegap=1e9;minright=1e9;maxfix=0.;maxpose=0.;maxcontact=0.;min_lower_disc_gap=1e9
    rotor_radius=max(math.hypot(x,y) for x,y in pts)
    meshes=[o for o in descendants(spin) if o.type=='MESH']
    for n,row in enumerate(rows):
        s.frame_set(n+1);bpy.context.view_layer.update()
        maxfix=max(maxfix,(low.matrix_world.translation-low0).length,(fr.matrix_world.translation-fr0).length)
        w=spin.matrix_world.translation
        maxpose=max(maxpose,math.hypot(w.x-row['x'],w.y-row['y']))
        # Re-evaluate every actual mesh point from the persisted Blender hierarchy.
        verts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
        fy=min(v.y for v in verts);minfloor=min(minfloor,fy-FLOOR);minright=min(minright,W-max(v.x for v in verts))
        if n>=CLEAR_FRAME:minframegap=min(minframegap,min(v.x for v in verts)-(fr0.x+210))
        if n>=RELEASE+12:min_lower_disc_gap=min(min_lower_disc_gap,(w-low0).length-2*rotor_radius)
        if n>=impact:maxcontact=max(maxcontact,abs(fy-FLOOR))
    assert minfloor>-.005 and minright>4 and minframegap>5 and min_lower_disc_gap>1 and max(maxfix,maxpose,maxcontact)<.005,(minfloor,minright,minframegap,min_lower_disc_gap,maxfix,maxpose,maxcontact)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-7 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    risks=sorted({0,36,47,48,60,75,90,104,115,130,impact,150,179})
    for n in risks+[i for i in range(N) if i not in risks]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T05B_FRAME',n,flush=True)
    rec={'scope':'T05c immediate ballistic rotor release and damped ground roll; constrained native 2D mechanics, not full rigid-body simulation',
      'frames':N,'fps':FPS,'resolution':[W,H],'release_frame':RELEASE,'fall_start_frame':DROP,'clearance_frame':CLEAR_FRAME,'impact_frame':impact,'launch_velocity_px_s':[VX,VY],'gravity_px_s2':GRAVITY,'roll_deceleration_px_s2':ROLL_DECEL,
      'metrics':{'min_floor_margin_px':minfloor,'min_clear_frame_after_drop_px':minframegap,'min_lower_rotor_disc_separation_px':min_lower_disc_gap,'min_right_border_margin_px':minright,'max_stationary_lower_frame_drift_px':maxfix,'max_root_pose_error_px':maxpose,'max_ground_contact_error_px':maxcontact},
      'mesh_points_audited_per_frame':len(pts),'no_reference_images':True,'all_planar':True,'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'records':rows}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':main()
