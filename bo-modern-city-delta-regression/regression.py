"""Targeted V3 delta regression, source working blend read-only.
No previous trial rerun; test only new helper dependency audit and author-style night lighting.
All output is evidence, not a production preset or town freeze.
"""
import bpy,sys,pathlib,json,math,time
from mathutils import Vector
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/"bo-modern-city-consolidated"))
from common import hierarchy,mesh_desc,bounds,pointer_refs,dump
out,src=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
out=out.resolve(); out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
names=["Sign_Background","Sign_Background.001","Sign_Background.002"]
targets=[sc.objects[n] for n in names]
assert all(o.type=="MESH" and hierarchy(o).startswith("Workspace/TempStorage/HelperGUI/Information Placards/") for o in targets)
user_map=bpy.data.user_map(subset=set(targets))
audit=[]
for o in targets:
    users=[{"name":u.name,"type":u.bl_rna.identifier} for u in user_map.get(o,set())]
    external=[u for u in users if u["type"] not in ("Collection","Scene")]
    refs=[{"object":x.name,**r} for x in sc.objects if x!=o for r in pointer_refs(x) if r["target"]==o.name]
    audit.append({"name":o.name,"path":hierarchy(o),"users":users,"external_users":external,"pointer_refs":refs,"children":[x.name for x in o.children],"prior_hide_render":o.hide_render})
dump(out/"HELPER_DEPENDENCY_AUDIT.json",audit)
safe=all(not a["external_users"] and not a["pointer_refs"] and not a["children"] for a in audit)
if safe:
    for o in targets:o.hide_render=True
# Record unknowns but never alter them.
dump(out/"DELTA_STATUS.json",{"helper_hide_trial":safe,"foliage":"A retained; root-pivot .8 rejected pending trunk contact","B19":"native only, hold clearance and lighting","unknowns_retained":["Part.023","Decal"],"gate":"HOLD"})
sc.render.engine="BLENDER_EEVEE"
if hasattr(sc,"eevee") and hasattr(sc.eevee,"taa_render_samples"):sc.eevee.taa_render_samples=16
sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.film_transparent=False
rig=bpy.data.collections.new("QA V3 DELTA ONLY");sc.collection.children.link(rig)
cam=bpy.data.objects.new("QA V3 camera",bpy.data.cameras.new("QA V3 camera"));rig.objects.link(cam);sc.camera=cam;cam.data.lens=30;cam.data.clip_start=.1;cam.data.clip_end=10000
sun=bpy.data.lights.new("QA V3 sun","SUN");lamp=bpy.data.objects.new("QA V3 sun",sun);rig.objects.link(lamp)
world=bpy.data.worlds.new("QA V3 world");world.use_nodes=True;sc.world=world
def hexcol(h):
    v=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in v)
def lighting(energy,elev,az,color,angle,ambient,strength,sky):
    sun.energy=energy;sun.color=hexcol(color);sun.angle=math.radians(angle)
    a,e=map(math.radians,(az,elev));d=Vector((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
    lamp.rotation_mode="QUATERNION";lamp.rotation_quaternion=d.to_track_quat("Z","Y")
    nt=world.node_tree;nt.nodes.clear()
    outnode=nt.nodes.new("ShaderNodeOutputWorld");amb=nt.nodes.new("ShaderNodeBackground");amb.inputs[0].default_value=(*hexcol(ambient),1);amb.inputs[1].default_value=strength
    skybg=nt.nodes.new("ShaderNodeBackground");skybg.inputs[0].default_value=(*hexcol(sky),1)
    lp=nt.nodes.new("ShaderNodeLightPath");mix=nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"],mix.inputs[0]);nt.links.new(amb.outputs[0],mix.inputs[1]);nt.links.new(skybg.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],outnode.inputs["Surface"])
frames=[]
def render(name,p,q):
    cam.location=Vector(p);cam.rotation_euler=(Vector(q)-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=str(out/(name+".png"));bpy.context.view_layer.update()
    t=time.monotonic();bpy.ops.render.render(write_still=True);frames.append({"name":name,"seconds":time.monotonic()-t,"camera":list(p),"target":list(q)});dump(out/"FRAME_INDEX.json",frames)
survey=json.loads((src/"render-index.json").read_text())
cfg=json.loads((root/"bo-modern-city-benchmark/config.json").read_text())
# Author day/night sun and ambient values from uploaded source bounce/render/sets.py LOOKS.
# Flat sky approximation, no haze/material mutation or compositor: lighting-only trial.
lighting(2.75,52,-38,"#fff1dc",2,"#a7aef0",.62,"#9ba9b6")
s=next(x for x in survey if x["name"]=="J03_street")
if safe:
    p,q=Vector(s["camera"]),Vector(s["target"])
    v=(q-p);v.z=0;side=Vector((-v.y,v.x,0)).normalized()
    render("J03_delta_left",p+side*4,q+side*4)
    render("J03_delta_right",p-side*4,q-side*4)
# Author night sun 4.5, not the old .18; no extra 25 spotlights.
lighting(4.5,50,35,"#eef0ff",2,"#565cb0",.36,"#030c16")
for c in (cfg["cameras"][0],cfg["cameras"][3]):
    render("night_author_key_"+c["name"],c["camera"],c["target"])
# Native interior existing furniture; test exposure .7 and an isolated local fill near actual ceiling.
lighting(1.8,60,-20,"#fff4ec",6,"#f2e4ec",.9,"#9ba9b6")
sc.view_settings.exposure=.7
ld=bpy.data.lights.new("QA B19 fill","POINT");ld.energy=1800;ld.shadow_soft_size=2.0
li=bpy.data.objects.new("QA B19 fill",ld);rig.objects.link(li);li.location=(410,-248,10)
render("B19_author_interior_counter",(410,-245,7),(420,-237,5))
render("B19_author_interior_room",(405,-265,7),(421,-250,6))
# No save-as: source and candidate blend untouched; all decisions remain pending visual QA.
