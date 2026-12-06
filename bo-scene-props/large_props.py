"""Original large interaction props, using the existing author Kit.
Not a replacement for native city objects. Proposed dimensions in studs.
Cabin interior and removable bin lid are real geometry. No character fit PASS.
"""
import math
import bpy
import bmesh
import proplib

def cab(k, color):
    dark="#303944"; trim="#bfc9d1"; glassframe="#536b78"
    # Open-sided cabin: no solid block across the seating volume.
    k.box((9.8,6.8,.45),(0,4.4,1.65),dark,bevel=.10)
    k.box((10.2,2.7,2.1),(0,8.9,2.7),color,bevel=.19)
    k.box((9.8,.30,2.1),(0,7.65,3.0),dark,bevel=.07)
    k.box((10.4,6.9,.40),(0,4.4,8.45),color,bevel=.14)
    for x in (-4.85,4.85):
        for y in (1.15,7.55):
            k.box((.34,.42,6.35),(x,y,5.07),color,bevel=.07)
        k.box((.30,6.4,.38),(x,4.4,1.92),color,bevel=.08)
    k.box((9.8,.35,2.9),(0,1.15,3.35),color,bevel=.12)
    k.box((9.8,.30,.30),(0,7.55,5.3),glassframe,bevel=.05)
    k.box((.20,.30,2.8),(0,7.55,6.75),glassframe,bevel=.04)
    for x in (-2.45,2.45):
        # Separate seat surface, back, headrest. Actual occupied pose measured later.
        o=k.box((4.25,2.65,.40),(x,3.55,2.6),"#566576",bevel=.15);o.name="seat_pad"
        k.box((4.25,.42,3.0),(x,2.05,4.10),"#566576",bevel=.13)
        k.box((1.45,.55,.85),(x,2.05,5.9),"#414e5c",bevel=.12)
    k.box((9.6,.72,.65),(0,7.05,4.38),dark,bevel=.10)
    k.torus(.77,.085,(-2.45,6.35,4.75),"#20262d",rot=(60,0,0),seg=24,ring=8)
    k.box((.15,.60,.15),(-2.45,6.35,4.75),dark,bevel=.03)
    k.box((10.4,.40,.52),(0,10.3,1.6),trim,bevel=.08)
    for x in (-3.65,3.65):
        k.box((1.25,.18,.62),(x,10.22,3.15),"#fff2c5",rough=.24,emit=1.2,bevel=.09)
    # Door leaves as separately hinged empties, optional open pose by caller.
    for side in (-1,1):
        x=side*4.91
        hinge=bpy.data.objects.new("door_L" if side<0 else "door_R",None)
        bpy.context.scene.collection.objects.link(hinge);hinge.parent=k.root;hinge.location=(x,7.35,2.08)
        before=set(k.root.children)
        k.box((.24,5.45,2.65),(x,4.50,3.40),color,bevel=.09)
        k.box((.24,.20,2.25),(x,1.86,5.80),color,bevel=.045)
        k.box((.24,5.45,.20),(x,4.50,6.9),color,bevel=.045)
        k.box((.27,.68,.15),(x+side*.11,2.35,4.45),trim,bevel=.035)
        for ob in list(k.root.children):
            if ob not in before:
                ob.parent=hinge;ob.location-=hinge.location
        hinge["open_yaw_deg"]=side*75
    # Window apertures intentionally open: don't obscure the passengers with opaque glass.

def chassis(k,color):
    k.box((9.4,19.0,.60),(0,0,1.20),"#303944",bevel=.12)
    for y in (-6.55,7.05):
        for x in (-4.8,4.8):
            k.cyl(1.30,1.24,(x,y,1.30),"#23272c",rot=(0,90,0),sides=24,bevel=.12)
            k.cyl(.68,1.28,(x,y,1.30),"#aab6bf",rot=(0,90,0),sides=16,rough=.3,bevel=.035)
    k.box((10.1,.45,.60),(0,-9.6,1.6),"#bfc9d1",bevel=.07)
    for x in (-3.9,3.9):
        k.box((.9,.16,.52),(x,-9.86,2.12),"#c7463e",bevel=.06,emit=.25)
    cab(k,color)

def ice_van(k):
    chassis(k,"#81cbd9")
    # Distinct rear serving compartment, away from front cabin.
    k.box((10.0,10.0,5.9),(0,-4.4,4.75),"#f8ead6",bevel=.15)
    k.box((10.4,10.2,.36),(0,-4.4,7.9),"#eeb0c0",bevel=.11)
    k.box((.15,6.2,2.85),(5.08,-4.9,5.45),"#54727a",bevel=.06)
    k.box((.50,6.55,.20),(5.25,-4.9,3.95),"#eeb0c0",bevel=.07)
    for x in (-5.08,5.08):
        k.box((.13,9.65,.52),(x,-4.4,3.18),"#81cbd9",bevel=.035)
    # Stylized ice cream cone and two speaker housings on roof.
    k.cyl(.95,2.4,(0,-4.1,9.25),"#cc9554",r2=1.30,bevel=.06)
    k.sphere(1.38,(0,-4.1,10.70),"#fff1da",scale=(1,1,.85))
    k.sphere(1.03,(0,-4.1,11.69),"#eea1b6",scale=(1,1,.75))
    for x in (-2.0,2.0):
        k.cyl(.55,.75,(x,-2.7,8.6),"#3b4b57",rot=(-90,0,0),r2=.82,bevel=.05)
        k.cyl(.63,.06,(x,-2.25,8.6),"#27353e",rot=(-90,0,0),bevel=.012)

def rescue_truck(k):
    chassis(k,"#d8a83e")
    k.box((9.95,10.1,.65),(0,-4.4,2.05),"#586774",bevel=.10)
    for x in (-4.65,4.65):
        k.box((.34,9.7,.38),(x,-4.4,2.58),"#e0b54c",bevel=.06)
    k.box((9.5,.65,1.45),(0,.15,2.93),"#d8a83e",bevel=.09)
    # Visual tow equipment only; no actual recovery operation represented.
    for x in (-.75,.75):
        k.box((.42,5.4,.46),(x,-3.15,3.82),"#475663",rot=(-29,0,0),bevel=.08)
    k.box((2.8,.42,.46),(0,-5.52,5.08),"#475663",bevel=.07)
    k.box((4.2,.50,.44),(0,4.5,8.92),"#53616d",bevel=.08)
    for x in (-1.35,1.35):
        k.box((1.35,.65,.50),(x,4.5,9.13),"#f0b743",emit=.4,bevel=.08)

def cargo_truck(k):
    chassis(k,"#6a879a")
    k.box((9.9,10.15,5.85),(0,-4.5,4.72),"#e4e6e7",bevel=.15)
    k.box((9.7,.15,5.50),(0,-9.62,4.7),"#adb8bf",bevel=.06)
    k.box((.15,.15,5.4),(0,-9.73,4.7),"#687681",bevel=.03)
    for x in (-2.1,2.1):
        k.box((.65,.22,.16),(x,-9.8,4.2),"#475663",bevel=.04)

def open_bin(k):
    # Closed thickness wall + base, no filled cylinder in the interior.
    n=40;bm=bmesh.new();rings=[]
    for r,z in ((2.9,.22),(2.9,5.55),(2.58,5.55),(2.58,.22)):
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z)) for i in range(n)])
    for a,b in zip(rings,rings[1:]+rings[:1]):
        for i in range(n):
            j=(i+1)%n;bm.faces.new((a[i],a[j],b[j],b[i]))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    k._ob(bm,"#587669",(0,0,0),(0,0,0),.62,0,.025,True)
    k.cyl(2.90,.24,(0,0,.12),"#41594f",sides=n,bevel=.04)
    for z in (.48,5.42):
        k.torus(2.80,.13,(0,0,z),"#41594f",seg=n,ring=8)
    for i in range(12):
        a=2*math.pi*i/12
        k.box((.18,.24,4.65),(2.89*math.cos(a),2.89*math.sin(a),2.98),"#648475",rot=(0,0,math.degrees(a)),bevel=.04)
    # Lid is a separate root in the authored scene, NOT a fused shell.

def bin_lid(k):
    k.cyl(2.99,.24,(0,0,.12),"#41594f",sides=40,bevel=.07)
    k.cyl(2.68,.11,(0,0,.295),"#587669",sides=40,bevel=.035)
    for x in (-.44,.44):
        k.box((.18,.25,.38),(x,0,.52),"#34483e",bevel=.045)
    k.box((1.06,.25,.18),(0,0,.72),"#34483e",bevel=.055)

BUILDERS={"bo_ice_van":ice_van,"bo_rescue_truck":rescue_truck,"bo_cargo_truck":cargo_truck,"bo_open_bin":open_bin,"bo_bin_lid":bin_lid}
def register():
    import propinfo
    if set(BUILDERS)&set(proplib.BUILDERS):raise ValueError("duplicate large prop")
    proplib.BUILDERS.update(BUILDERS)
    propinfo.PROPS.update({
        "bo_ice_van":dict(size=(11.1,20.3,12.5)),
        "bo_rescue_truck":dict(size=(11.1,20.3,9.5)),
        "bo_cargo_truck":dict(size=(11.1,20.3,8.7)),
        "bo_open_bin":dict(size=(6.1,6.1,5.55)),
        "bo_bin_lid":dict(size=(5.98,5.98,.81)),
    })
