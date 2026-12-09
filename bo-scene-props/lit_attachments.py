"""Reuse author rig part parenting and HELD visibility windows for lit props.
Transforms are measured per cast/pose; no guessed fitting or beam coverage.
No story rules encoded here. Only explicit shot events drive lighting.
"""
import math
import proplib
from runtime_lights import apply_light_keys

ALLOWED={"bo_flashlight":"Right Arm","bo_headlamp":"Head","bo_four_lamp_hat":"Head"}

def attach_lit_props(data,rigs,held):
    fps=data["fps"];frames=data["frames"];n=len(frames)
    occupied=set()
    for spec in data.get("bo_lit_attachments",[]):
        name,kind,part=spec["actor"],spec["prop"],spec["part"]
        if ALLOWED.get(kind)!=part:raise ValueError("unsupported attachment")
        start,end=round(spec["start"]*fps),round(spec["end"]*fps)
        if not 0<=start<=end<n:raise ValueError("attachment window outside bake")
        for i in range(start,end+1):
            slot=(name,part,i)
            if slot in occupied:raise ValueError("overlapping attachments")
            occupied.add(slot)
        if part=="Right Arm":
            for _,t0,t1 in held.get(name,[]):
                if t0<=end/fps and t1>=start/fps:raise ValueError("already has native held item in window")
        loc=tuple(map(float,spec["loc"]));rot=tuple(map(float,spec["rot_deg"]));scale=float(spec.get("scale",1))
        if len(loc)!=3 or len(rot)!=3 or not all(map(math.isfinite,loc+rot+(scale,))) or scale<=0:raise ValueError("invalid measured attachment transform")
        keys={}
        for t,on in spec["light_keys"]:
            i=round(t*fps)
            if type(on) is not bool or i in keys or not start<=i<=end:raise ValueError("invalid attachment light event")
            keys[i]=on
        if start not in keys:raise ValueError("initial attachment light state required")
        root=proplib.build(kind,parent=rigs[name]["parts"][part]);root.location=loc;root.rotation_euler=tuple(map(math.radians,rot));root.scale=(scale,)*3
        # Gate actual illumination by exact baked actor visibility and the
        # authored window, not just hide_render of the prop mesh.
        on=False;previous=None;events=[]
        for i,fr in enumerate(frames):
            on=keys.get(i,on)
            active=bool(start<=i<=end and fr["actors"][name].get("vis",True) and on)
            if active!=previous:events.append([i/fps,active]);previous=active
        lamps=apply_light_keys(root,events,fps)
        held.setdefault(name,[]).append(([root]+list(root.children_recursive),start/fps,end/fps))
        yield root,lamps,events
