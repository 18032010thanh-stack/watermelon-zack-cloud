"""Reuse RC1 fixed lamp-response implementation; private diagnostic bridge only.
Does not validate moving light coverage or authorize shadow restore.
Invoke after native scene setup, before render; never save changes to raw city.
"""
import math

def validate_lamp_plan(data, profiles):
    plans={}
    for frame,fr in enumerate(data["frames"],1):
        for lens,state in fr["rc1_effect_cues"].get("street_lamps",{}).items():
            if lens not in profiles: raise ValueError("missing reference profile: "+lens)
            if type(state["on"]) is not bool: raise ValueError("invalid on state")
            plans.setdefault(lens,[]).append((frame,state["on"]))
    for lens,states in plans.items():
        if len(states)!=len(data["frames"]): raise ValueError("incomplete lamp cue: "+lens)
    return plans

def bind_reference_lamps(scene,data,profiles,bsets):
    import bpy
    from mathutils import Vector
    plans=validate_lamp_plan(data,profiles)
    for lens in plans:
        p=profiles[lens]
        for name in (lens,p["bulb"]):
            if scene.objects.get(name) is None:raise ValueError("native lamp component missing: "+name)
            if not scene.objects[name].material_slots:raise ValueError("native material missing: "+name)
    result={}
    for lens,states in plans.items():
        p=profiles[lens];name="RC1_ref_"+lens
        if scene.objects.get(name):raise ValueError("duplicate lamp binding")
        light=bpy.data.lights.new(name,"SPOT")
        obj=bpy.data.objects.new(name,light);scene.collection.objects.link(obj)
        obj.location=p["position"]
        obj.rotation_euler=(Vector(p["aim"])-Vector(p["position"])).to_track_quat("-Z","Y").to_euler()
        light.color=p["color"];light.spot_size=math.radians(p["spot_degrees"]);light.spot_blend=p["spot_blend"]
        mat=bsets.emit_mat(name+"_lens",p["lens_hex"],p["emission"])
        for part in (scene.objects[lens],scene.objects[p["bulb"]]):
            for slot in part.material_slots:slot.link="OBJECT";slot.material=mat
        strength=next(n for n in mat.node_tree.nodes if n.type=="EMISSION").inputs["Strength"]
        def key(f,on):
            light.energy=p["energy"] if on else 0
            strength.default_value=p["emission"] if on else 0
            light.keyframe_insert("energy",frame=f);strength.keyframe_insert("default_value",frame=f)
        previous=None
        for f,on in states:
            if previous is not None and previous!=on:key(f-1,previous)
            if previous!=on or f==len(states):key(f,on)
            previous=on
        result[lens]={"light":obj,"strength":strength,"scope":"STATIC_REFERENCE_ONLY"}
    return result
