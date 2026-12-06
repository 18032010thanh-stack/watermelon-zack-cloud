"""One compact scale-reference check; full native town, no park edits.
These are labelled height rulers, NOT Bo or a replacement rig. No blend saved.
Actual Bo posing remains blocked until approved rig identity is available.
"""
import bpy,sys,pathlib,json,math
from mathutils import Vector
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"bo-modern-city-consolidated"))
from common import hierarchy,mesh_desc,bounds,dump
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
# Use the already checked working copy: full city; only separately reserved monsters are hidden.
targets=["Bus_Stop_01_A","parkBench_A","cafeSet","cafeTableRound_a","Kitchen_DiningChair","Door_Interior_Frame_A_Static","17_bldg","DinnerwareSet_1"]
rows=[]
for n in targets:
    o=sc.objects.get(n)
    if not o:raise RuntimeError("Missing native reference "+n)
    bb=bounds(mesh_desc(o))
    rows.append({"name":n,"path":hierarchy(o),"bounds":bb,"xyz":[bb[1][i]-bb[0][i] for i in range(3)],"mesh_parts":[{"name":x.name,"bounds":bounds([x])} for x in mesh_desc(o)] if n not in ("17_bldg",) else []})
dump(out/"NATIVE_SCALE_REFERENCES.json",rows)
# No new scenery. Temporary ruler objects only for scale comparisons.
rig=bpy.data.collections.new("QA SCALE RULERS NOT BO");sc.collection.children.link(rig)
def into_rig(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    rig.objects.link(o);return o
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=960;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
world=bpy.data.worlds.new("QA daylight");world.use_nodes=True;sc.world=world
bg=world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.55,.65,.8,1);bg.inputs[1].default_value=.65
sun=bpy.data.lights.new("QA Sun","SUN");sun.energy=2.75;sun.angle=math.radians(2)
lamp=bpy.data.objects.new("QA Sun",sun);rig.objects.link(lamp);lamp.rotation_euler=Vector((-.6,.7,-1)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("QA Camera",bpy.data.cameras.new("QA Camera"));rig.objects.link(cam);sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_end=10000
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);return m
mats=[mat("5.1 units",(.12,.65,.95)),mat("6.0 units",(.95,.73,.12)),mat("6.8 units",(.85,.2,.35))]
def rod(loc,scale,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=into_rig(bpy.context.object);o.scale=scale;o.data.materials.append(m);return o
def text_obj(body,loc,m):
    data=bpy.data.curves.new("QA label","FONT");data.body=body;data.align_x="CENTER";data.size=.65
    o=bpy.data.objects.new("QA label",data);rig.objects.link(o);o.location=loc;o.rotation_euler=cam.rotation_euler;o.data.materials.append(m);return o
refs={r["name"]:r for r in rows}
placements=[]
# Place 3 rulers beside each native reference, using its actual base and world bounds. No hidden native meshes.
for name in ["Bus_Stop_01_A","parkBench_A","cafeSet"]:
    bb=refs[name]["bounds"];lo,hi=map(Vector,bb);mid=(lo+hi)/2;size=hi-lo
    major=0 if size.x>=size.y else 1;minor=1-major
    positions=[]
    # Put rulers on the camera-facing side of the asset, near the same ground plane.
    center=mid.copy();center.z=lo.z+max(size.z,6.8)*.5
    center[minor]=hi[minor]+1.0
    distance=max(size.x,size.y,10)*2.2
    cp=center.copy();cp[minor]+=distance;cp[major]+=distance*.32;cp.z+=distance*.22
    cam.location=cp;cam.rotation_euler=(center-cp).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=max(18.,max(size.x,size.y)*1.45)
    added=[]
    for j,h in enumerate([5.1,6.0,6.8]):
        p=mid.copy();p[major]=mid[major]+(j-1)*max(2.2,min(4.4,size[major]/4));p[minor]=hi[minor]+1.3
        # A downward actual scene ray establishes support; if it hits unexpected elevation, report and keep labelled nominal base.
        dg=bpy.context.evaluated_depsgraph_get();hit,pt,no,idx,ob,matx=sc.ray_cast(dg,Vector((p.x,p.y,lo.z+1.2)),Vector((0,0,-1)),distance=4.)
        base=float(pt.z) if hit and abs(pt.z-lo.z)<1.2 else float(lo.z)
        p.z=base+h/2
        added.append(rod(p,(.17,.17,h),mats[j]))
        cap=p.copy();cap.z=base+h;sz=[.22,.22,.12];sz[major]=1.15
        added.append(rod(cap,sz,mats[j]))
        label=cap.copy();label.z+=.45;label[minor]+=.25
        added.append(text_obj(str(h),label,mats[j]))
        positions.append({"height":h,"base_z":base,"ray_hit":ob.name if hit else None,"nominal_base":float(lo.z)})
    bpy.context.view_layer.update()
    sc.render.filepath=str(out/(name+"_height_rulers.png"));bpy.ops.render.render(write_still=True)
    placements.append({"name":name,"rulers":positions,"camera":list(cp),"scope":"measurement-only guides; not actual Bo"})
    for o in added:bpy.data.objects.remove(o,do_unlink=True)
dump(out/"SCALE_GUIDE_STATUS.json",{"status":"HOLD_ACTUAL_BO","candidates_source_units":[5.1,6.,6.8],"reference_placements":placements,"note":"No town edits, no park restoration needed in working copy; no actor seat/hand/roof clearance PASS. Actual approved Bo model required."})
