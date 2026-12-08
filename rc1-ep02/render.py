"""Bind the locked Modern City scene to the pinned Bounce renderer."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import lamp_reference, shadow_candidate_adapter


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


req = require


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("beat")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("resolution")
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    require(os.environ.get("GITHUB_ACTIONS") == "true", "Use GitHub Actions")
    episode = Path(__file__).resolve().parent
    root = episode.parent
    data = json.loads((episode / "bakes" / (args.beat + ".json")).read_text())
    frames = data["frames"]
    n = len(frames)
    if args.beat == "B01":
        changes = json.loads((episode / "b01-camera.json").read_text())
        for number, camera in changes.items():
            frames[int(number) - 1]["cam"] = camera
    require(1 <= args.first <= args.last <= n, "Invalid render range")
    profiles = json.loads((episode / "runtime/LAMP_REFERENCE_PROFILES.json").read_text())
    native = set(bpy.context.scene.objects)
    require(bool(native), "Native scene failed to load")
    author = root / "engine/bounce/render/blender_render.py"
    sys.path[:0] = [str(root / "engine/bounce" / p) for p in ("core", "moves", "camera", "render")]
    sys.path.insert(0, str(root / "engine/blender"))
    import sets as bsets

    bsets.SET_LOOK["modern_city_native"] = "night"
    lights, props = {}, {}
    modules = {
        "lamp_reference": {"bind_reference_lamps": lamp_reference.bind_reference_lamps},
        "shadow_candidate_adapter": {"bind": shadow_candidate_adapter.bind},
    }
    cars={'light_white':(((281.6654357910156,-343.7611083984375,4.10630464553833),(281.6758728027344,-338.7420959472656,4.07164192199707)),(296.6706848144531,-346.2516174316406,4.250007629394531),38,10000,0), 'light_white.001':(((372.9338073730469,-256.41790771484375,4.106303691864014),(367.914794921875,-256.4075012207031,4.0716400146484375)),None,64,3500,1)}
    def build(name,scene,look):
        req(name=='modern_city_native','wrong set');bsets.sky(scene,'night',look);v=look['sun'];bsets.sun(v['energy'],v['elev'],v['az'],v['color'],v['angle'],v.get('shadow',True))
        for k,p in modules['lamp_reference']['bind_reference_lamps'](scene,data,profiles,bsets).items():lights[k]=[p['light']]
        keys={k for f in frames for k in f['rc1_effect_cues'].get('headlights',{})}
        for k in sorted(keys):
            req(k in cars and scene.objects.get(k) is not None,'unknown headlight')
            origins,target,cone,power,axis=cars[k];obs=[]
            for j,p in enumerate(origins):
                l=bpy.data.lights.new('EP02_'+k+'_'+str(j),'SPOT');o=bpy.data.objects.new(l.name,l);scene.collection.objects.link(o);o.location=p
                direction=(Vector(target)-o.location) if target else Vector((0,1,0));o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler();l.spot_size=math.radians(cone);l.spot_blend=.25 if target else .32;l.color=(1,.88,.70) if target else (1,.92,.8)
                for i,f in enumerate(frames,1):
                    on=f['rc1_effect_cues'].get('headlights',{}).get(k,{}).get('on',False);l.energy=power if on else 0;l.keyframe_insert('energy',frame=i)
                obs.append(o)
            lights[k]=obs
        return dict(night=True,look=look)
    bsets.build=build
    def bind(rigs,d):modules['shadow_candidate_adapter']['bind'](rigs,d,bsets,diagnostic_only=True)
    def bind_props(rigs,d,held):
        sys.path.insert(0,str(root/'bo-scene-props'));import small_props,proplib;small_props.register()
        allkeys={k for f in frames for k in f['rc1_effect_cues'].get('props', {})}
        for k in sorted(allkeys):
            spec=next(f['rc1_effect_cues'].get('props', {})[k] for f in frames if k in f['rc1_effect_cues'].get('props', {}));owner=spec['parent_actor'];rig=rigs[owner]
            if spec.get('remove_only_original_beanie'):small_props.remove_bo_beanie(rig,owner)
            o=proplib.build(spec['kind'],parent=rig['parts'][spec['parent_part']]);o.location=spec.get('grip',spec.get('local_position'));o.rotation_euler=tuple(math.radians(x) for x in spec['rotation_degrees']);o.scale=(spec['scale'],)*3
            ls=[]
            for i,f in enumerate(frames,1):
                q=f['rc1_effect_cues'].get('props', {}).get(k,{});req(q and all(q.get(x)==spec.get(x) for x in ('kind','parent_actor','parent_part','grip','local_position','rotation_degrees','scale')),'prop topology changed')
                ls=small_props.set_lamps(o,q['on'] and f['actors'][owner]['vis'],frame=i);req(bool(ls),'prop lights missing')
            props[k]=(o,ls,spec);lights[k]=ls;held.setdefault(owner,[]).append(([o]+list(o.children_recursive),0,(n-1)/24+.0001))
    def aim(scene,rigs):
        for k,(o,ls,spec) in props.items():
            target=spec.get('target_actor')
            if not target:continue
            for i,f in enumerate(frames,1):
                scene.frame_set(i);bpy.context.view_layer.update();q=f['rc1_effect_cues'].get('props', {})[k];
                origin=o.matrix_world.translation.copy()
                targets=[]
                for part in ('Head','Torso'):
                    mesh=rigs[target]['parts'][part]; pts=[mesh.matrix_world@Vector(v) for v in mesh.bound_box];targets.append(sum(pts,Vector())/len(pts))
                # Aim physical flashlight from existing grip; two passes refine using the real lens origin.
                for step in range(2):
                    origin=o.matrix_world.translation.copy() if step==0 else ls[0].matrix_world.translation.copy()
                    rays=[(p-origin).normalized() for p in targets];v=sum(rays,Vector());req(v.length>.1,'degenerate target');local=o.parent.matrix_world.to_quaternion().inverted()@v.normalized();o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector((0,1,0)).rotation_difference(local);bpy.context.view_layer.update()
                o.keyframe_insert('rotation_quaternion',frame=i)
                for l in ls:l.data.energy=300. if q['on'] else 0.;l.data.keyframe_insert('energy',frame=i)

    def render_range(scene, cam, rigs, data, samples, resolution):
        aim(scene, rigs)
        bpy.ops.render.render(animation=True)

    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bake = out.parent / "full-bake.json"
    bake.write_text(json.dumps(data))
    replacements = {
        "bpy.ops.wm.read_factory_settings(use_empty=True)": "# Retain the loaded native scene",
        "# hand props (phone / camera)": "EP02_BIND(rigs,data)\n# hand props (phone / camera)",
        "HELD = {}": "HELD = {}\nEP02_PROPS(rigs,data,HELD)",
        "for ob in list(bpy.data.objects) + [cam.data]:": "for ob in [o for o in bpy.data.objects if o not in EP02_NATIVE] + [cam.data]:",
        "bpy.ops.render.render(animation=True)": "EP02_RENDER(scene,cam,rigs,data,SAMPLES,RES)",
    }
    source = author.read_text()
    for original, replacement in replacements.items():
        require(source.count(original) == 1, "Pinned author renderer changed: " + original)
        source = source.replace(original, replacement, 1)
    scene = bpy.context.scene
    scene.render.fps_base = 1
    scene.frame_step = 1
    sys.argv = [
        "blender", "--", str(bake), str(out), "--frames", f"{args.first}-{args.last}",
        "--res", args.resolution, "--samples", "16", "--quality", "preview", "--blur", "0", "--dof", "-1",
    ]
    exec(compile(source, str(author), "exec"), {
        "__file__": str(author), "__name__": "__main__", "EP02_NATIVE": native,
        "EP02_BIND": bind, "EP02_PROPS": bind_props, "EP02_RENDER": render_range,
    })


if __name__ == "__main__":
    main()
