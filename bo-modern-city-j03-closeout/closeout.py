"""J03 root-cause closeout, source working blend read-only.
Only new adjacent views after exact parent-only dependency check.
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
# The exact ray-hit objects are editor documentation placards, not scenery.
names=["Sign_Background","Sign_Background.001","Sign_Background.002"]
targets=[sc.objects[n] for n in names]
assert all(o.type=="MESH" and hierarchy(o).startswith("Workspace/TempStorage/HelperGUI/Information Placards/") for o in targets)
user_map=bpy.data.user_map(subset=set(targets))
audit=[]
snapshot={}
for o in targets:
    descendants=list(o.children_recursive)
    for c in descendants:
        snapshot[c.name]={"matrix":[list(r) for r in c.matrix_world],"hide_render":c.hide_render,"parent":c.parent.name if c.parent else None}
    users=user_map.get(o,set())
    # A direct child using its parent is expected; hide_render does not unparent it.
    # All other Object/ID users and modifier/constraint edges still block the trial.
    blockers=[{"name":u.name,"type":u.bl_rna.identifier} for u in users if u.bl_rna.identifier not in ("Collection","Scene") and not (isinstance(u,bpy.types.Object) and u.parent==o and u in descendants)]
    refs=[{"object":x.name,**r} for x in sc.objects if x!=o for r in pointer_refs(x) if r["target"]==o.name]
    drivers=[]
    for x in sc.objects:
        ad=x.animation_data
        if not ad:continue
        for fc in ad.drivers:
            for v in fc.driver.variables:
                for t in v.targets:
                    if t.id==o:drivers.append({"object":x.name,"data_path":fc.data_path})
    audit.append({"name":o.name,"path":hierarchy(o),"child_names":[c.name for c in descendants],"blockers":blockers,"pointer_refs":refs,"driver_refs":drivers,"old_hide_render":o.hide_render})
safe=all(not a["blockers"] and not a["pointer_refs"] and not a["driver_refs"] for a in audit)
if safe:
    for o in targets:o.hide_render=True
    bpy.context.view_layer.update()
    for n,old in snapshot.items():
        c=sc.objects[n]
        assert old["parent"]==(c.parent.name if c.parent else None) and old["hide_render"]==c.hide_render
        assert all(abs(old["matrix"][i][j]-c.matrix_world[i][j])<1e-6 for i in range(4) for j in range(4))
dump(out/"J03_EXACT_HELPER_AUDIT.json",{"trial_applied":safe,"audit":audit,"child_snapshots":snapshot,"scope":"Only three documented editor sign backgrounds, no geometry deletion, descendants unchanged. Original source untouched."})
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
