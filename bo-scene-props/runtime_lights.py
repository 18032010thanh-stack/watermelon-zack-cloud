"""Discrete standalone prop illumination using the existing lens/spot helper."""
import math
from small_props import set_lamps

def _constant(id_block):
    ad=id_block.animation_data
    if not ad or not ad.action:return
    try:fcs=list(ad.action.fcurves)
    except AttributeError:fcs=[fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points:kp.interpolation="CONSTANT"

def apply_light_keys(root,keys,fps):
    if not keys or float(keys[0][0])!=0:raise ValueError("explicit initial light state at t=0 required")
    last=0
    for t,on in keys:
        if type(on) is not bool or not math.isfinite(float(t)) or t<0:raise ValueError("invalid light state")
        fr=round(t*fps)+1
        if fr<=last:raise ValueError("duplicate/out-of-order light event")
        last=fr
        lamps=set_lamps(root,on,frame=fr)
    for lamp in lamps:_constant(lamp.data)
    for lens in root.children_recursive:
        if lens.get("bo_lens"):_constant(lens.data.materials[0].node_tree)
    return lamps
