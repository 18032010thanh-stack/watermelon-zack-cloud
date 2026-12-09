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
    # Closed-thickness, open-bottom ellipsoidal shell, not a solid sphere.
    import bmesh
    bm=bmesh.new();n=40;levels=8
    rings=[]
    for inner in (False,True):
        rx,ry,h=(.99,1.16,.65) if inner else (1.07,1.24,.73)
        rs=[]
        for j in range(levels):
            a=(math.pi/2)*j/levels
            rs.append([bm.verts.new((rx*math.cos(a)*math.cos(2*math.pi*i/n),ry*math.cos(a)*math.sin(2*math.pi*i/n),.04+h*math.sin(a))) for i in range(n)])
        pole=bm.verts.new((0,0,.04+h))
        for j in range(levels-1):
            for i in range(n):
                face=(rs[j][i],rs[j][(i+1)%n],rs[j+1][(i+1)%n],rs[j+1][i])
                bm.faces.new(tuple(reversed(face)) if inner else face)
        for i in range(n):
            face=(rs[-1][i],rs[-1][(i+1)%n],pole)
            bm.faces.new(tuple(reversed(face)) if inner else face)
        rings.append(rs[0])
    # Annular lip joins inner and outer surfaces; center remains open.
    for i in range(n):
        j=(i+1)%n;bm.faces.new((rings[0][j],rings[0][i],rings[1][i],rings[1][j]))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    k._ob(bm,"#d7a02d",(0,0,0),(0,0,0),.5,0,0,True)
    brim=k.torus(1.10,.065,(0,0,.06),"#e4b742",seg=40,ring=10)
    brim.scale.y=1.16
    for x in (-.55,.55):
        for z,y in ((.27,1.12),(.60,.82)):
            _lamp(k,x,y,z,.92)
    k.box((.45,.24,.19),(0,-1.10,.22),"#263746",bevel=.04)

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
    for x,y,a in ((-.50,-.02,5),(0,.02,-5),(.50,-.02,5)):
        ob=k.sphere(.30,(x,y,.52),"#d89d48",scale=(.74,1.22,.83),rough=.72)
        ob.rotation_euler.z=math.radians(a)
        for dy in (-.10,.10):
            k.box((.17,.03,.016),(x,y+dy,.759),"#f3cc81",rot=(0,0,a-25),bevel=.004)

BUILDERS={"bo_flashlight":flashlight,"bo_headlamp":headlamp,"bo_four_lamp_hat":four_lamp_hat,"bo_bread_basket":bread_basket}

def register():
    import propinfo
    overlap=set(BUILDERS)&set(proplib.BUILDERS)
    if overlap:raise ValueError("prop name collision: "+str(overlap))
    proplib.BUILDERS.update(BUILDERS)
    from prop_metadata import register as register_metadata, SMALL
    register_metadata(SMALL)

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

def remove_bo_beanie(rig, actor_name):
    """Remove only Bo's separate red bear beanie mesh; keep source and hair."""
    prefix=actor_name+"_"
    matches=[o for o in rig["collection"].objects if o.type=="MESH" and o.name==prefix+"Red Bear Beanie"]
    hair=[o for o in rig["collection"].objects if o.type=="MESH" and o.name==prefix+"Messy Hair"]
    if len(matches)!=1 or len(hair)!=1:
        raise ValueError("Expected exact Bo beanie and hair objects: "+str([o.name for o in rig["collection"].objects]))
    bpy.data.objects.remove(matches[0],do_unlink=True)
    assert hair[0].name in rig["collection"].objects
    return hair[0].name
