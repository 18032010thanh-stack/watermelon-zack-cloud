"""Original proxy mesh tests using exact posed R6 corner points from author code.
Not actual cast fit, not a production render, no third-party model assets.
"""
import math,json
import bpy
from mathutils import Vector
import anim,sets,proplib
from scene_continuity import bake_bound_scene,vehicle_camera_layer
from interaction_pose import compact_sit

FACES=((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))
def corners(st):
    pts,_=anim.body_points(st["joints"]);x,y,z=st["loc"];a=st["yaw"];c,s=math.cos(a),math.sin(a)
    return [(x+c*u-s*v,y+s*u+c*v,z+w) for u,v,w in pts]
def proxy(root,name,st,color):
    pts=corners(st);obs=[]
    for i in range(0,len(pts),8):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(pts[i:i+8],[],FACES);mesh.update()
        ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=root
        ob.data.materials.append(proplib._m(color if i!=8 else "#b9c5d2"));obs.append(ob)
    return obs
def remove_group(root):
    for ob in list(root.children_recursive):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.objects.remove(root,do_unlink=True)
def group(name):
    root=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(root);return root
def set_linear(root):
    ad=root.animation_data
    if not ad or not ad.action:return
    try:fcs=list(ad.action.fcurves)
    except AttributeError:fcs=[fc for l in ad.action.layers for strip in l.strips for cb in strip.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points:kp.interpolation="LINEAR"
def run(sc,frame,out):
    fps=24;s=anim.Scene("neutral_interaction",duration=4)
    a=s.actor("a",x=-2.45,y=3.55,yaw=0);b=s.actor("b",x=2.45,y=3.55,yaw=0)
    for actor,x in [(a,-2.45),(b,2.45)]:
        done=compact_sit(actor,.1,dict(h=2.8,x=x,y=3.55,yaw=0),scene=s)
        assert done<1.5
    path=[(1.5,0,0,0,0,0),(2,0,8,0,0,0),(2.5,-6,8,90,0,0),(3.75,-6,8,90,0,0)]
    p=dict(kind="lib",prop="bo_ice_van",pos=(0,0,0),yaw=0,path=path)
    s.props.append(p);s.cam.layer(vehicle_camera_layer(path,fps,36,90))
    native=s.bake(fps=fps);windows=[]
    for name in ("a","b"):
        st=native["frames"][36]["actors"][name]
        windows.append(dict(actor=name,seat_id=name,start_frame=36,end_frame=90,local_root=st["loc"],local_yaw_deg=math.degrees(st["yaw"])))
    baked=bake_bound_scene(s,fps,path,windows)
    root=group("vehicle_test");car=sets.prop(p,fps);car.parent=root;set_linear(car)
    worst={"side_margin":1e9,"between_bodies":1e9,"roof_margin":1e9,"front_margin":1e9,"back_margin":1e9}
    for i in range(36,91):
        sc.frame_set(i+1);bpy.context.view_layer.update();inv=car.matrix_world.inverted()
        arr=[[inv@Vector(v) for v in corners(baked["frames"][i]["actors"][name])] for name in ("a","b")]
        pts=arr[0]+arr[1]
        vals={"side_margin":4.73-max(abs(v.x) for v in pts),"between_bodies":min(v.x for v in arr[1])-max(v.x for v in arr[0]),"roof_margin":8.25-max(v.z for v in pts),"front_margin":6.95-max(v.y for v in pts),"back_margin":min(v.y for v in pts)-2.26}
        for k,v in vals.items():worst[k]=min(worst[k],float(v))
    assert min(worst.values())>.05,worst
    for i in (36,60):
        sc.frame_set(i+1);obs=[]
        for name,color in (("a","#778daa"),("b","#ab8971")):obs+=proxy(root,name,baked["frames"][i]["actors"][name],color)
        frame(root,"vehicle_pose_"+str(i))
        for ob in obs:bpy.data.objects.remove(ob,do_unlink=True)
    remove_group(root)
    sc.frame_set(1)
    q=anim.Scene("neutral_container",duration=2);actor=q.actor("a",x=0,y=-.5,yaw=0)
    compact_sit(actor,.1,dict(h=.24,x=0,y=-.5,yaw=0),scene=q)
    st=q.bake(fps=fps)["frames"][36]["actors"]["a"]
    pts=corners(st);radius=max(math.hypot(x,y) for x,y,z in pts);top=max(z for x,y,z in pts);bottom=min(z for x,y,z in pts)
    assert radius<2.58-.1 and top<5.55-.1 and abs(bottom-.24)<.02,(radius,top,bottom)
    root=group("bin_test");bin=proplib.build("bo_open_bin");bin.parent=root
    proxy(root,"seated_proxy",st,"#778daa")
    frame(root,"bin_pose_open")
    lid=proplib.build("bo_bin_lid");lid.parent=root;lid.location=(0,0,5.55)
    bpy.context.view_layer.update()
    frame(root,"bin_pose_closed")
    remove_group(root)
    (out/"INTERACTION_QA.json").write_text(json.dumps({"scope":"neutral posed body envelope only; no accessory, contact, ingress/egress, wheel animation or production pass","vehicle_frames":55,"vehicle_margins":worst,"bin":{"radius":radius,"wall_margin":2.58-radius,"top":top,"lid_margin":5.55-top,"floor":bottom}},indent=2))
