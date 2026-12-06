"""Original small-prop additions built with the author's existing MIT-licensed Kit.
No imported Modern City/Roblox assets. Dimensions are proposed studs; actual
hand/head fit must be checked with approved character during shot QA.
All axes: +Y forward; base at Z=0 unless noted for head attachment.
"""
import math
import bpy
from mathutils import Vector
import proplib

def _lamp(k,x,y,z,scale=1.0):
    # Lamp casing and separate lens; +Y beam direction.
    k.cyl(.19*scale,.23*scale,(x,y,z),"#263746",rot=(-90,0,0),bevel=.025*scale)
    k.cyl(.155*scale,.035*scale,(x,y+.132*scale,z),"#d8e6ed",rot=(-90,0,0),rough=.18,bevel=.008*scale)
    ob=k.cyl(.125*scale,.025*scale,(x,y+.151*scale,z),"#fff4cf",rot=(-90,0,0),emit=2.2,rough=.22,bevel=.005*scale)
    ob.name="lamp_lens";ob["bo_lens"]=True
    return ob

def flashlight(k):
    k.cyl(.18,.82,(0,-.20,.23),"#263746",rot=(-90,0,0),rough=.54)
    for y in (-.50,-.37,-.24,-.11):
        k.torus(.178,.016,(0,y,.23),"#536777",rot=(-90,0,0),seg=20,ring=8)
    k.cyl(.205,.12,(0,-.63,.23),"#15222d",rot=(-90,0,0))
    k.cyl(.26,.25,(0,.32,.26),"#d6a23e",rot=(-90,0,0),r2=.29)
    k.cyl(.29,.10,(0,.50,.26),"#263746",rot=(-90,0,0))
    _lamp(k,0,.52,.26,1.34)
    k.box((.13,.19,.06),(0,-.07,.43),"#e4aa45",bevel=.025)

def headlamp(k):
    # Adjustable band with lamp at front. Worn fit is not assumed.
    k.torus(.76,.075,(0,0,.12),"#293848",seg=28,ring=8)
    k.box((.56,.15,.36),(0,.78,.26),"#263746",bevel=.06)
    _lamp(k,0,.91,.28,1.0)
    k.box((.15,.13,.06),(.16,.79,.46),"#e2b74f",bevel=.02)

def four_lamp_hat(k):
    k.cyl(1.02,.16,(0,0,.08),"#e4b742",sides=28,bevel=.04)
    k.sphere(.87,(0,0,.16),"#d7a02d",scale=(1,1,.73),rough=.5)
    # Four independent visible fixtures across brim: two rows, forward lenses.
    for x in (-.53,.53):
        for z,y in ((.29,.91),(.70,.64)):
            _lamp(k,x,y,z,.92)
    k.box((.45,.36,.19),(0,-.69,.23),"#263746",bevel=.04)

def bread_basket(k):
    # Real open interior, no solid cube masquerading as a container.
    wood="#a36c3e"; edge="#78502e"; weave="#c69559"
    k.box((1.70,1.12,.13),(0,0,.065),edge,bevel=.04)
    for x in (-.85,.85):
        k.box((.11,1.12,.55),(x,0,.34),wood,bevel=.035)
        for z in (.19,.33,.47):
            k.box((.025,1.13,.065),(x*1.07,0,z),weave,bevel=.008)
    for y in (-.56,.56):
        k.box((1.60,.11,.55),(0,y,.34),wood,bevel=.035)
        for z in (.19,.33,.47):
            k.box((1.65,.025,.065),(0,y*1.1,z),weave,bevel=.008)
    for x in (-.85,.85):
        k.box((.14,1.26,.12),(x,0,.65),edge,bevel=.035)
    for y in (-.56,.56):
        k.box((1.84,.14,.12),(0,y,.65),edge,bevel=.035)
    # Solid handle arch, open grip in middle, over the bread.
    for x in (-.83,.83):
        k.box((.12,.16,.48),(x,0,.87),edge,bevel=.04)
    k.box((1.66,.16,.14),(0,0,1.11),edge,bevel=.04)
    for x,y,a in ((-.46,-.16,12),(.36,.06,-15),(.02,.32,5)):
        ob=k.sphere(.37,(x,y,.55),"#d89d48",scale=(.78,1.34,.8),rough=.72)
        ob.rotation_euler.z=math.radians(a)
        for dy in (-.18,.13):
            k.box((.24,.045,.012),(x,y+dy,.813),"#f3cc81",rot=(0,0,a-25),bevel=.004)

BUILDERS={"bo_flashlight":flashlight,"bo_headlamp":headlamp,"bo_four_lamp_hat":four_lamp_hat,"bo_bread_basket":bread_basket}

def register():
    import propinfo
    overlap=set(BUILDERS)&set(proplib.BUILDERS)
    if overlap:raise ValueError("prop name collision: "+str(overlap))
    proplib.BUILDERS.update(BUILDERS)
    propinfo.PROPS.update({
        "bo_flashlight":dict(size=(.60,1.37,.56),hand=True,grip=(0,0,-1.38),hold_rot=(-90,0,0)),
        "bo_headlamp":dict(size=(1.67,1.93,.51)),
        "bo_four_lamp_hat":dict(size=(2.04,2.13,.90)),
        "bo_bread_basket":dict(size=(1.84,1.26,1.18),hand=True,grip=(0,0,-1.45),hold_rot=(-90,0,0)),
    })
    propinfo.HAND.update(("bo_flashlight","bo_bread_basket"))

def set_lamps(root,on,frame=None,energy=30.0,angle_deg=38.0):
    """Use real Spot lights anchored to actual lens transforms, one per lens.
    Default energy is only a prop QA setting, not verified scene illumination.
    The renderer/scene must explicitly call this; it is not an automatic story rule.
    """
    bpy.context.view_layer.update()
    out=[]
    for lens in [o for o in root.children_recursive if o.get("bo_lens")]:
        # Make one unique material per lens; never toggle the Kit's shared material.
        if not lens.get("bo_private_lens"):
            lens.data=lens.data.copy();m=lens.data.materials[0].copy();lens.data.materials[0]=m;lens["bo_private_lens"]=True
        m=lens.data.materials[0]
        node=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        sock=node.inputs.get("Emission Strength")
        if sock is None:raise RuntimeError("no emission strength")
        sock.default_value=2.2 if on else 0.0
        if frame is not None:sock.keyframe_insert("default_value",frame=frame)
        lights=[o for o in lens.children if o.type=="LIGHT" and o.get("bo_light")]
        if not lights:
            d=bpy.data.lights.new("prop_beam","SPOT");o=bpy.data.objects.new("prop_beam",d)
            bpy.context.scene.collection.objects.link(o);o.parent=lens;o.location=(0,0,.04)
            # Cylinder local +Z is +Y in the root; Blender spot points local -Z.
            o.rotation_euler=(math.pi,0,0);o["bo_light"]=True
        else:o=lights[0];d=o.data
        d.energy=energy if on else 0.0;d.spot_size=math.radians(angle_deg);d.spot_blend=.3
        if frame is not None:d.keyframe_insert("energy",frame=frame)
        out.append(o)
    return out
