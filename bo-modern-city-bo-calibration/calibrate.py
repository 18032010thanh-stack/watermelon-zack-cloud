"""Calibrate the actual red R6 used by both earlier Bo openings.
No native object changes, no save. Same actor source, three candidate scales.
Visual candidates only; seated/roof contact needs review.
"""
import bpy,sys,pathlib,json,math
from mathutils import Vector
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/"bo-modern-city-consolidated"))
from common import hierarchy,mesh_desc,bounds,dump
out,engine=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
out=out.resolve();engine=engine.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(engine/"blender"))
import rbx_import
sc=bpy.context.scene
names=["Bus_Stop_01_A","parkBench_A","cafeSet","cafeTableRound_a","Kitchen_DiningChair","Door_Interior_Frame_A_Static","DinnerwareSet_1"]
refs={}
for n in names:
    o=sc.objects.get(n)
    if o:
        bb=bounds(mesh_desc(o))
        if bb: refs[n]={"name":n,"path":hierarchy(o),"bounds":bb,"parts":[{"name":p.name,"bounds":bounds([p])} for p in mesh_desc(o)]}
dump(out/"NATIVE_REFERENCE_BOUNDS.json",refs)
rig=rbx_import.import_avatar(str(engine/"assets/avatars_classic/red"),"Bo_calibration")
actor=rig["root"];parts=rig["parts"];joints=rig["joints"]
bpy.context.view_layer.update()
base=bounds(list(parts.values()));allbase=bounds([o for o in rig["collection"].objects if o.type=="MESH"])
height=base[1][2]-base[0][2]
assert rig["type"]=="R6" and height>0
# Body height not accessory-inclusive; hair clearance recorded separately.
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=960;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
qa=bpy.data.collections.new("QA LIGHT CAMERA ONLY");sc.collection.children.link(qa)
world=bpy.data.worlds.new("QA daylight");world.use_nodes=True;sc.world=world
bg=world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.55,.65,.8,1);bg.inputs[1].default_value=.65
sun=bpy.data.lights.new("QA Sun","SUN");sun.energy=2.75;sun.angle=math.radians(2)
lamp=bpy.data.objects.new("QA Sun",sun);qa.objects.link(lamp);lamp.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));qa.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_end=10000
rows=[]
def aim(center,cp,ortho):
    cam.location=cp;cam.rotation_euler=(center-cp).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=ortho
def pose(h,p,yaw,sit=False):
    for j in joints.values():j.rotation_euler=(0,0,0)
    if sit:
        # R6 legs forward (+Y) about local X; seated test uses actual rigid limbs.
        for k in ("Left Leg","Right Leg"):
            joints[k].rotation_euler.x=math.pi/2
    s=h/height;actor.scale=(s,)*3;actor.rotation_euler=(0,0,yaw);actor.location=p
    bpy.context.view_layer.update()
    return bounds(list(parts.values()))
def render(name):
    sc.render.filepath=str(out/(name+".png"));bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
def ground(x,y,z):
    # Exclude temporary actor geometry from ray by placing it outside the test view first.
    actor.location=(0,0,10000);bpy.context.view_layer.update()
    ok,p,_,_,ob,_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z+3)),Vector((0,0,-1)),distance=10)
    return (float(p.z),ob.name) if ok else (z,None)
# Actual actor next to each reference, same camera per scale to isolate scale effect.
# Exterior A/B/C in the same job: no added items or deleted foliage.
for name in ["Bus_Stop_01_A","parkBench_A","cafeSet"]:
    if name not in refs:continue
    lo,hi=map(Vector,refs[name]["bounds"]);mid=(lo+hi)/2;size=hi-lo
    major=0 if size.x>=size.y else 1;minor=1-major
    center=mid.copy();center.z=lo.z+max(size.z,6.8)*.5;center[minor]+=1.2
    distance=max(size.x,size.y,10)*2.2
    cp=center.copy();cp[minor]+=distance;cp[major]+=distance*.18;cp.z+=distance*.15
    aim(center,cp,max(16.,max(size.x,size.y)*1.55))
    p=mid.copy();p[major]=mid[major];p[minor]=hi[minor]+1.6
    g,hit=ground(p.x,p.y,lo.z)
    # face camera, keep exact same xy for candidates. Ray hit recorded for QA.
    yaw=math.atan2(-(cp.x-p.x),cp.y-p.y)
    for h in (5.1,6.,6.8):
        p.z=g-base[0][2]*(h/height)
        b=pose(h,p,yaw)
        rows.append({"reference":name,"body_height":h,"root_scale":h/height,"ground_hit":hit,"ground_z":g,"actor_bounds":b,"including_accessories":bounds([o for o in rig["collection"].objects if o.type=="MESH"]),"status":"VISUAL_CANDIDATE"})
        render(name+"_Bo_"+str(h).replace(".","p"))
# Interior asset measurements only; do not place extra objects in an unverified room.
dump(out/"BO_SCALE_EVIDENCE.json",{"source":"assets/avatars_classic/red; same ID as install_preview.py EP01 and EP02","rig_type":rig["type"],"body_neutral_bounds":base,"accessory_inclusive_neutral_bounds":allbase,"measurements":rows,"status":"HOLD_REVIEW","note":"Standing candidates only, seating and sheltered roof clearance require actual native surface/pose selection. No props invented. Fruit not present in verified source; defer until script requires."})
