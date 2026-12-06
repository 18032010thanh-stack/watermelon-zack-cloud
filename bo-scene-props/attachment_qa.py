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
