"""Bounded public B06 diagnostic. No edits to original adapter, native city, or author engine."""
from pathlib import Path
import hashlib
src=Path("rc1-native-pilot/ep02_b06_b07_stills.py")
source=src.read_text()
def replace_once(old,new):
    global source
    assert source.count(old)==1, "adapter anchor drift: "+old
    source=source.replace(old,new,1)

# No repeat camera search or expression override: retain original public checkpoint camera.
a=source.index("# Native ray-checked camera candidate search")
b=source.index('bake=out/"sample_bake.json"',a)
source=source[:a]+source[b:]
hook='''
audit_selected=[]
def survey_render(scene,cam,rigs,data):
    import time
    t0=time.monotonic()
    ob,lights=prop_roots["jax_flashlight"]
    require(bool(lights),"flashlight lights missing")
    owner=rigs["dad"]
    target_names={o.name for o in owner["collection"].objects}
    states=[bool(row["jax_flashlight"]["on"]) for row in payload["prop_states"]]
    ons=[i for i,on in enumerate(states,1) if on]
    offs=[i for i,on in enumerate(states,1) if not on]
    selected=sorted({ons[0],min(offs,key=lambda i:abs(i-ons[0]))}) if ons and offs else [1,last]
    audit_selected.extend(selected)
    rows=[]
    for i in range(1,last+1):
        scene.frame_set(i);bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        rays=[]
        for light in lights:
            origin=light.matrix_world.translation.copy()
            axis=light.matrix_world.to_quaternion()@Vector((0,0,-1))
            for part in ("Head","Torso"):
                mesh=owner["parts"][part]
                points=[mesh.matrix_world@Vector(v) for v in mesh.bound_box]
                target=sum(points,Vector((0,0,0)))/len(points)
                delta=target-origin
                require(delta.length>.1,"coincident lens and target")
                angle=math.degrees(axis.angle(delta))
                hit,loc,n,idx,block,m=scene.ray_cast(dg,origin+delta.normalized()*.04,delta.normalized(),distance=delta.length-.05)
                hit_name=block.name if hit else None
                clear=not hit or hit_name in target_names
                rays.append(dict(part=part,angle_deg=angle,distance=delta.length,inside_cone=angle<=math.degrees(light.data.spot_size)/2,energy=light.data.energy,first_hit=hit_name,target_ray_clear=clear))
        row=dict(local_frame=i,source_frame=payload["source_frames"][i-1],on=states[i-1],rays=rays)
        rows.append(row)
        print("DYNAMIC_BEAM",json.dumps(row),flush=True)
    (out/"DYNAMIC_BEAM_RECEIPT.json").write_text(json.dumps(dict(scope="public B06 sparse source only; original input cameras; no private R5D4 bake or restore approval",rows=rows,selected=selected,survey_seconds=time.monotonic()-t0),indent=2))
    folder=out/"frames";folder.mkdir(exist_ok=True)
    for i in selected:
        scene.frame_set(i);bpy.context.view_layer.update()
        scene.render.filepath=str(folder/f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)
'''
replace_once("def finish():",hook+"\ndef finish():")
replace_once('require(len(files)==last,"missing frames")','require([f.name for f in files]==[f"{i:04d}.png" for i in audit_selected],"missing or extra diagnostic frames")')
replace_once('status="TECHNICAL_RENDER_COMPLETE",files=', 'status="TECHNICAL_RENDER_COMPLETE",diagnostic_selected=audit_selected,files=')
replace_once('sc=bpy.context.scene;sc.render.fps_base=1;', 'require(code.count("bpy.ops.render.render(animation=True)")==1,"render hook drift");code=code.replace("bpy.ops.render.render(animation=True)","EP02_DYNAMIC(scene,cam,rigs,data)",1)\nsc=bpy.context.scene;sc.render.fps_base=1;')
replace_once('EP02_PROPS=bind_props))','EP02_PROPS=bind_props,EP02_DYNAMIC=survey_render))')
exec(compile(source,str(src),"exec"),{"__name__":"__main__","__file__":str(src)})
