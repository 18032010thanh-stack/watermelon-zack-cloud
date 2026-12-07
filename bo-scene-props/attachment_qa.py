"""Actual red R6 attachment candidate QA. Reuses author rig and baked pose."""
import sys,pathlib,json,math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def actual_cast():
    engine,out=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
    engine=engine.resolve();out=out.resolve();out.mkdir(exist_ok=True,parents=True)
    sys.path[:0]=[str(engine/"bounce/render"),str(engine/"bounce/core"),str(engine/"bounce/moves"),str(engine/"blender"),str(pathlib.Path(__file__).parent)]
    import anim,rbx_import,proplib,propinfo,small_props
    bpy.ops.wm.read_factory_settings(use_empty=True)
    small_props.register()
    sc=bpy.context.scene
    rig=rbx_import.import_avatar(str(engine/"assets/avatars_classic/red"),"Bo")
    assert rig["type"]=="R6" and tuple(rig["root"].scale)==(1.,1.,1.)
    meshes=[o for o in rig["collection"].objects if o.type=="MESH"]
    arm=rig["parts"]["Right Arm"]
    try:sc.render.engine="BLENDER_EEVEE_NEXT"
    except TypeError:sc.render.engine="BLENDER_EEVEE"
    if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    w=bpy.data.worlds.new("Contact QA");w.use_nodes=True;sc.world=w
    w.node_tree.nodes.get("Background").inputs[0].default_value=(.25,.3,.4,1)
    w.node_tree.nodes.get("Background").inputs[1].default_value=.65
    for name,pos,energy,size in [("key",(3,6,7),700,5),("fill",(-5,2,5),350,4),("rim",(0,-4,6),400,4)]:
        d=bpy.data.lights.new(name,"AREA");d.energy=energy;d.size=size
        o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=pos
        o.rotation_euler=(Vector((0,0,3))-o.location).to_track_quat("-Z","Y").to_euler()
    cam=bpy.data.objects.new("QA camera",bpy.data.cameras.new("QA camera"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=7.2
    def tree(o):
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
        try:return BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons])
        finally:e.to_mesh_clear()
    # Delta: keep basket level in world space and align the real handle to the
    # distal R6 arm face. Test only this failed asset, not the flashlight.
    from mathutils import Matrix
    root=proplib.build("bo_bread_basket",parent=arm)
    prop_mesh=[o for o in root.children_recursive if o.type=="MESH"]
    candidates=[]
    for swing in (0,15,30,45):
        for raise_deg in (-30,-15,0,15,30):
            s=anim.Scene("basket_contact",duration=2);a=s.actor("bo",avatar="red")
            pose={"rarm.swing":float(swing),"rarm.raise":float(raise_deg)}
            a.move(0,.3,pose,ease="smooth")
            st=s.bake(fps=24)["frames"][24]["actors"]["bo"]
            rig["root"].location=st["loc"];rig["root"].rotation_euler=(0,0,st["yaw"])
            for name,e in st["joints"].items():
                j=rig["joints"][name];j.rotation_mode=anim.JOINT_ORDER.get(name,"XYZ");j.rotation_euler=e
            bpy.context.view_layer.update()
            actor_trees=[(o,tree(o)) for o in meshes]
            # Handle center touches the underside of the arm, slightly inset.
            target=arm.matrix_world@Vector((0,0,-1.45))
            for yaw in (0,90):
                R=Matrix.Rotation(math.radians(yaw),4,"Z")
                M=Matrix.Translation(target-R.to_3x3()@Vector((0,0,1.11)))@R
                root.matrix_basis=arm.matrix_world.inverted()@M
                bpy.context.view_layer.update()
                other=[];grip=[]
                for p in prop_mesh:
                    pt=tree(p)
                    for o,ot in actor_trees:
                        hits=pt.overlap(ot)
                        if hits:
                            (grip if o==arm else other).append((p.name,o.name,len(hits)))
                distance=tree(arm).find_nearest(target)[3]
                # Permit contact with grip arm only, require no torso/leg/etc collisions.
                candidates.append(dict(pose=pose,yaw=yaw,other=other,grip=grip,distance=float(distance),loc=list(root.location),rot_deg=[math.degrees(v) for v in root.rotation_euler]))
    candidates.sort(key=lambda q:(len(q["other"]),not bool(q["grip"]),len(q["grip"]),abs(q["pose"]["rarm.raise"]),abs(q["pose"]["rarm.swing"]),q["distance"]))
    best=candidates[0]
    s=anim.Scene("basket_contact_selected",duration=2);a=s.actor("bo",avatar="red")
    a.move(0,.3,best["pose"],ease="smooth")
    st=s.bake(fps=24)["frames"][24]["actors"]["bo"]
    rig["root"].location=st["loc"];rig["root"].rotation_euler=(0,0,st["yaw"])
    for name,e in st["joints"].items():
        j=rig["joints"][name];j.rotation_mode=anim.JOINT_ORDER.get(name,"XYZ");j.rotation_euler=e
    root.location=best["loc"];root.rotation_euler=tuple(map(math.radians,best["rot_deg"]))
    bpy.context.view_layer.update()
    focus=Vector((0,0,3));cam.location=focus+Vector((8,12,3))
    cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=str(out/"basket_delta_actual_red.png");bpy.ops.render.render(write_still=True)
    (out/"BASKET_DELTA_QA.json").write_text(json.dumps({"scope":"static candidate; production motion not approved","tested":len(candidates),"best":best,"zero_non_grip_overlaps":not best["other"],"candidates":candidates},indent=2))
    print("Basket delta evidence generated:",best)
    return

    rows=[]
    for kind,pose,grip_point in [
        ("bo_flashlight",{"rarm.swing":88.0,"rarm.raise":-6.0},(0,-.20,.23)),
        ("bo_bread_basket",{"rarm.swing":15.0,"rarm.raise":8.0},(0,0,1.11)),
    ]:
        s=anim.Scene("actual_cast_contact",duration=2);a=s.actor("bo",avatar="red")
        a.move(0,.3,pose,ease="smooth")
        st=s.bake(fps=24)["frames"][24]["actors"]["bo"]
        rig["root"].location=st["loc"];rig["root"].rotation_euler=(0,0,st["yaw"])
        for name,e in st["joints"].items():
            j=rig["joints"][name];j.rotation_mode=anim.JOINT_ORDER.get(name,"XYZ");j.rotation_euler=e
        root=proplib.build(kind,parent=arm)
        loc,rot=propinfo.grip(kind);root.location=loc;root.rotation_euler=tuple(map(math.radians,rot))
        lights=small_props.set_lamps(root,True) if kind=="bo_flashlight" else []
        bpy.context.view_layer.update()
        actor_trees=[(o,tree(o)) for o in meshes]
        prop_mesh=[o for o in root.children_recursive if o.type=="MESH"]
        overlaps=[]
        for p in prop_mesh:
            pt=tree(p)
            for o,ot in actor_trees:
                hits=pt.overlap(ot)
                if hits:overlaps.append(dict(prop=p.name,actor=o.name,is_grip_arm=o==arm,triangle_pairs=len(hits)))
        grip_world=root.matrix_world@Vector(grip_point)
        nearest=tree(arm).find_nearest(grip_world)
        rays=[]
        for l in lights:
            origin=l.matrix_world.translation;direction=l.matrix_world.to_quaternion()@Vector((0,0,-1))
            for o,t in actor_trees:
                hit,normal,idx,dist=t.ray_cast(origin,direction,10)
                if hit is not None:rays.append(dict(actor=o.name,distance=float(dist)))
        # Choose front 3/4 from actual grip side and keep full face/action visible.
        focus=Vector((0,0,3));side=1 if grip_world.x>=0 else -1
        cam.location=focus+Vector((side*8,12,3));cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
        sc.render.filepath=str(out/(kind+"_actual_red.png"));bpy.ops.render.render(write_still=True)
        rows.append(dict(prop=kind,avatar="red",scale=1.0,pose=pose,loc=list(loc),rot_deg=list(rot),grip_reference_world=list(grip_world),grip_reference_to_arm_surface=float(nearest[3]) if nearest[0] is not None else None,overlaps=overlaps,own_body_beam_hits=rays,status="CANDIDATE_VISUAL_QA"))
        for o in list(root.children_recursive):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(root,do_unlink=True)
    (out/"ACTUAL_CAST_ATTACHMENT_QA.json").write_text(json.dumps({"scope":"actual red R6 static contact candidate only; no story scene, no motion sweep or final lighting approval","tests":rows},indent=2))
    print("Actual cast attachment candidate evidence generated")

if "ACTUAL_CAST_CONTACT_V1" in pathlib.Path(__file__).with_name("REQUEST.txt").read_text():
    actual_cast()
    raise SystemExit(0)

"""Targeted attachment regression. Neutral empties only, no real avatar assets."""
import sys,pathlib,json
import bpy
engine=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve()
sys.path[:0]=[str(engine/"bounce/render"),str(engine/"bounce/core"),str(pathlib.Path(__file__).parent)]
import small_props
from lit_attachments import attach_lit_props
bpy.ops.wm.read_factory_settings(use_empty=True)
small_props.register()
scene=bpy.context.scene
def empty(n):
    ob=bpy.data.objects.new(n,None);scene.collection.objects.link(ob);return ob
arm=empty("neutral_arm");head=empty("neutral_head")
fps=24
data={"fps":fps,"frames":[{"actors":{"a":{"vis":i!=3}}} for i in range(7)],"bo_lit_attachments":[
    {"actor":"a","prop":"bo_flashlight","part":"Right Arm","start":1/fps,"end":5/fps,"loc":[0,0,-1.38],"rot_deg":[-90,0,0],"light_keys":[[1/fps,True],[4/fps,False]]},
    {"actor":"a","prop":"bo_four_lamp_hat","part":"Head","start":0,"end":6/fps,"loc":[0,0,0],"rot_deg":[0,0,0],"light_keys":[[0,True]]}
]}
held={}
built=list(attach_lit_props(data,{"a":{"parts":{"Right Arm":arm,"Head":head}}},held))
assert len(built)==2 and len(held["a"])==2
assert built[0][0].parent==arm and built[1][0].parent==head
assert [len(x[1]) for x in built]==[1,4]
expected=[[False,True,True,False,False,False,False],[True,True,True,False,True,True,True]]
for i in range(7):
    scene.frame_set(i+1)
    for j,(_,lights,_) in enumerate(built):
        assert all((l.data.energy>0)==expected[j][i] for l in lights),(i,j,[l.data.energy for l in lights])
# Parent motion must move the real light with the prop.
scene.frame_set(2);bpy.context.view_layer.update()
old=built[0][1][0].matrix_world.translation.copy()
arm.location.x+=2;bpy.context.view_layer.update()
assert abs((built[0][1][0].matrix_world.translation-old).x-2)<1e-5
# Duplicate attachment in same slot must be rejected.
try:list(attach_lit_props({**data,"bo_lit_attachments":[data["bo_lit_attachments"][0]]}, {"a":{"parts":{"Right Arm":arm}}},held))
except ValueError:pass
else:raise AssertionError("overlap accepted")
out=pathlib.Path(sys.argv[sys.argv.index("--")+2]);out.mkdir(exist_ok=True,parents=True)
(out/"attachment_qa.json").write_text(json.dumps({"status":"PASS","scope":"neutral parent empties, not cast fit","frames":7,"light_counts":[1,4],"states":expected,"parent_motion":True,"duplicate_hand_slot_rejected":True},indent=2))
print("Attachment light-state and parent-motion checks PASS")
