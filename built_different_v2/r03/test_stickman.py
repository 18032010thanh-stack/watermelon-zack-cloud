"""R03 independent native Blender motion gate, 30 fps actual frames."""
import os,sys,argparse,time,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stickman import *
p=argparse.ArgumentParser()
p.add_argument("--test",choices=["walk","reaction","pose"],required=True)
p.add_argument("--frames",required=True);p.add_argument("--out",default="preview")
p.add_argument("--scale",type=int,default=25);p.add_argument("--samples",type=int,default=8)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
os.makedirs(a.out,exist_ok=True)
S.render.resolution_percentage=a.scale;S.cycles.samples=a.samples;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04;S.render.use_persistent_data=True
S.render.fps=30
sky()
cube("Dark reflective contact floor",(0,0,-.08),(30,30,.16),floor)
floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.105
area("Soft neutral key",(-3,-5,5),(0,0,1),430,(.84,.90,1),4)
area("Cool rim",(3,3,4),(0,0,1),600,(.62,.76,1),3)
area("Amber edge",(-4,1,3),(0,0,1),180,(1,.61,.32),2)
camd=bpy.data.cameras.new("Portrait motion QA");cam=bpy.data.objects.new("Portrait motion QA",camd);S.collection.objects.link(cam);S.camera=cam
camd.type="ORTHO";camd.ortho_scale=3.75
cam.location=(3.4,-7.8,2.2);cam.rotation_euler=(Vector((0,0,.84))-cam.location).to_track_quat("-Z","Y").to_euler()
if a.test=="walk":
    actor=Stickman("Walking master",(-.76,0,0));actor.root.rotation_euler.z=pi/2;camd.ortho_scale=4.0
elif a.test=="reaction":
    actor=Stickman("Reaction master",(0,0,0))
else:
    actor=Stickman("Pose master",(0,0,0))
frames=list(map(int,a.frames.split(",")));results=[];last=None;max_drift=0.;max_reach_error=0.
for f in frames:
    S.frame_set(f)
    if a.test=="walk":
        u=ease(f/59);dist=1.52;steps=6;actor.root.location.x=-.76+dist*u
        actor.walk_pose(u,dist,steps)
        bpy.context.view_layer.update()
        k=min(steps-1,int(u*steps));planted="R" if k%2==0 else "L"
        world=actor.root.matrix_world@actor.controls["ankle"+planted].location
        expected=actor.feet_for_travel(u,dist,steps)
        for side in ("L","R"):
            max_reach_error=max(max_reach_error,(actor.controls["ankle"+side].location-Vector(expected[side])).length)
        if last and last[0]==k and last[1]==planted:
            max_drift=max(max_drift,(world-last[2]).length)
        last=(k,planted,world.copy())
    elif a.test=="reaction":
        u=f/44;failure=ease(u/.40)*(1-ease((u-.47)/.21));celebrate=ease((u-.56)/.38)
        actor.pose(reaction=celebrate-failure,gesture=.15*(1-failure),look=.65*failure-.50*celebrate)
    else:
        poses=[dict(),dict(gesture=1,look=-.5),dict(sit=1,phase=2),dict(reaction=-1,look=.8),dict(reaction=1,look=-.6)]
        actor.pose(**poses[f%len(poses)])
    bpy.context.view_layer.update()
    fp=os.path.join(a.out,f"{a.test}_{f:04d}.png");S.render.filepath=os.path.abspath(fp)
    tick=time.monotonic();bpy.ops.render.render(write_still=True)
    results.append({"frame":f,"file":os.path.basename(fp),"seconds":round(time.monotonic()-tick,3)})
if a.test=="walk":
    assert max_drift<.006,(max_drift,"planted foot drift")
    assert max_reach_error<.005,(max_reach_error,"unreachable foot target")
with open(os.path.join(a.out,"receipt.json"),"w") as f:
    json.dump({"test":a.test,"status":"TECHNICAL_GATE_PASS_VISUAL_REVIEW_REQUIRED","fps":30,"frames":results,"max_planted_ankle_drift":max_drift,"max_ik_target_error":max_reach_error},f,indent=2)
