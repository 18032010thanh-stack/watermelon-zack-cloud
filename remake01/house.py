"""Custom one-house set for REMAKE01, on the author's native setlib API."""
import math
import bpy
import sets as S
import sets_school as K
import creatures
from sets import Batch, mat, emit_mat, box, plane, cutaway

FPS = 24
DURATION = 22.75

def key(obj, prop, t):
    obj.keyframe_insert(prop, frame=round(t * FPS) + 1)

def build(rng, lk):
    plaster = mat('warm ivory', '#e8d9c6', .82)
    siding = mat('blue sage siding', '#789c9c', .8)
    trim = mat('cream trim', '#f5e8d4', .6)
    wood = mat('walnut', '#69412c', .58)
    oak = S._noise_mat('honey oak', '#bd8b59', '#93603c', scale=6, rough=.58, bump=.04, detail=2)
    seam = mat('board seams', '#765133', .9)
    stone = S.concrete_mat('stone', '#b5b0a6')
    grass = S.grass_mat('night garden')
    roof = mat('slate roof', '#263746', .85)
    window = emit_mat('warm glass', '#ffcf91', 1.15)
    linen = mat('linen sofa', '#c9b49b', .88)
    blue = mat('muted blue fabric', '#7f99a6', .88)
    rug = mat('soft woven rug', '#9baba2', .96)
    brass = mat('brass', '#cda565', .4)
    leaves = mat('dark foliage', '#345949', .9)
    bark = mat('bark', '#604e3b', .9)
    plane('garden', -70,-70,70,70,-.08,grass)
    plane('street', -70,20,70,34,-.05,S.asphalt_mat('street'))
    plane('sidewalk', -70,15,70,19,-.02,stone)
    plane('living floor', -10,-15,10,0,.025,oak)
    B=Batch('foundation and path')
    B.box((0,-7.5,-.30),(20.5,15.3,.60),stone)
    B.box((0,2,-.16),(12.4,4.8,.32),stone)
    B.box((0,9.6,-.045),(5,10.8,.09),stone)
    B.build()
    B=Batch('floorboard seams')
    for i in range(30):
        y=-14.75+i*.5
        B.box((0,y,.031),(20,.02,.008),seam)
        for x in (-8,-4,0,4,8):
            B.box((x+(i%2)*2,y+.25,.031),(.018,.5,.008),seam)
    B.build()
    # Actual opening in a 9-stud wall, with warm windows on both sides.
    B=Batch('front wall')
    for x in (-6.35,6.35):
        B.box((x,0,4.5),(7.3,.5,9),siding)
        B.box((x,-.28,4.5),(7.3,.06,9),plaster)
        for i in range(1,17):
            B.box((x,.27,i*.52),(7.3,.05,.065),trim)
        for side in (-1,1):
            B.box((x,side*.32,5.0),(4.35,.14,4.25),trim)
            B.box((x,side*.42,5.0),(3.9,.08,3.8),window)
            B.box((x,side*.49,5.0),(.14,.09,3.85),trim)
            B.box((x,side*.49,5.0),(3.95,.09,.14),trim)
    B.box((0,0,8.3),(5.4,.5,1.4),siding)
    for x in (-2.7,2.7): B.box((x,0,3.8),(.28,.7,7.6),trim)
    B.box((0,0,7.55),(5.6,.7,.28),trim)
    B.build()
    for x,n in [(-10.25,(1,0,0)),(10.25,(-1,0,0))]:
        B=Batch('side wall')
        B.box((x,-7.5,4.5),(.5,15,9),plaster)
        B.box((x+n[0]*.28,-7.5,.24),(.13,15,.48),trim)
        cutaway(B.build(),(x,0,0),n)
    B=Batch('back wall')
    B.box((0,-15.25,4.5),(20.5,.5,9),plaster)
    B.box((0,-14.95,.24),(20,.13,.48),trim)
    # Two clean framed pictures behind the seating area.
    for x in (-5.0,3.0):
        B.box((x,-14.91,6.1),(2.8,.12,2.1),wood)
        B.box((x,-14.83,6.1),(2.45,.06,1.75),blue)
        B.box((x+.26,-14.78,5.85),(1.25,.04,.75),trim)
    cutaway(B.build(),(0,-15.25,0),(0,1,0))
    B=Batch('ceiling')
    B.box((0,-7.5,9.25),(20.8,15.7,.38),trim)
    cutaway(B.build(),(0,0,9),(0,0,-1))
    # Roof, gables and porch canopy.
    for x,a in [(-5.2,-23),(5.2,23)]:
        ob=box('roof slope',(x,-7.45,10.9),(11.8,16.2,.45),roof)
        ob.rotation_euler[1]=math.radians(a)
    # Triangular end caps avoid an open attic silhouette.
    for y in (-15.55,.55):
        mesh=bpy.data.meshes.new('gable')
        mesh.from_pydata([(-10.3,y,9.15),(10.3,y,9.15),(0,y,13.1)],[],[(0,1,2)])
        mesh.materials.append(siding)
        ob=bpy.data.objects.new('gable',mesh);bpy.context.scene.collection.objects.link(ob)
    box('porch canopy',(0,2.05,8.56),(12.7,4.7,.42),roof)
    for x in (-5.35,5.35):
        box('porch column',(x,3.65,4.25),(.44,.44,8.5),trim)
        box('column base',(x,3.65,.32),(.76,.76,.64),wood)
    # Open at the hook, closes on the final beat. Hinge stays at left jamb.
    hinge=bpy.data.objects.new('front door hinge',None)
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location=(-2.50,-.02,0)
    def door(n,p,d,m):
        o=box(n,p,d,m,bevel=.04);o.parent=hinge;o.location=p;return o
    door('walnut door',(2.49,0,3.67),(4.98,.28,7.34),wood)
    for x in (1.28,3.72):
        for sign in (-1,1):
            door('door inset',(x,sign*.17,2.0),(2.05,.07,2.65),oak)
            door('door glass',(x,sign*.18,5.28),(1.95,.08,2.45),window)
    for sign in (-1,1): door('handle',(4.55,sign*.30,3.45),(.24,.25,.3),brass)
    for t,a in [(0,-105),(20.80,-105),(21.25,0),(DURATION,0)]:
        hinge.rotation_euler[2]=math.radians(a);key(hinge,'rotation_euler',t)
    # Main room: Grandma's armchair behind dog, another sofa against side.
    box('living room rug',(0,-7.2,.08),(11.6,9.0,.12),rug,bevel=.055)
    def sofa(cx,cy,w):
        box('sofa base',(cx,cy,.70),(w,2.7,1.22),linen,bevel=.18)
        box('seat cushion',(cx,cy,1.39),(w-.76,2.1,.48),linen,bevel=.16)
        box('sofa back',(cx,cy-1.08,2.55),(w,.66,2.5),linen,bevel=.18)
        for x in (cx-w/2+.37,cx+w/2-.37):
            box('sofa arm',(x,cy,1.94),(.74,2.72,1.54),linen,bevel=.15)
        for x in (cx-w*.22,cx+w*.22):
            box('soft cushion',(x,cy-.56,2.5),(.88,.55,1.14),blue,bevel=.16)
    sofa(-4.9,-12.1,6.4)
    sofa(3.2,-11.7,4.3)
    # Table out of the dog-to-door route and out of the wide reveal foreground.
    box('coffee table',(-6.1,-6.7,1.40),(3.8,2.3,.23),wood,bevel=.09)
    for x in (-7.5,-4.7):
        for y in (-7.5,-5.9): box('table leg',(x,y,.66),(.24,.24,1.32),wood)
    box('book',(-6.3,-6.65,1.56),(1.0,.72,.09),blue)
    box('side console',(8.35,-7.5,1.45),(1.8,3.2,2.9),wood,bevel=.08)
    B=Batch('table lamp')
    B.cone((8.35,-7.5,3.08),.28,.28,.35,brass,sides=12)
    B.cone((8.35,-7.5,3.65),.67,.43,.85,window,sides=12)
    B.build()
    # Small visible garden, no full town.
    B=Batch('garden silhouettes')
    for x,y,s in [(-14,4,1.3),(14,4,1.4),(-16,17,1.5),(15,18,1.2),(-18,-11,1.3),(18,-10,1.25)]:
        B.box((x,y,2.65*s),(.66*s,.66*s,5.3*s),bark)
        for dx,dy,z,r in [(0,0,6.4,3.7),(-1,.3,5.5,2.7),(1,-.1,5.7,2.6)]:
            B.cone((x+dx*s,y+dy*s,z*s),r*s,.36*s,2.9*s,leaves,sides=8)
    for side in (-1,1):
        for y in (1,3,5,7,9,11,13): B.box((side*10.9,y,.65),(1.15,2.0,1.5),leaves)
    # Two subdued distant facade silhouettes are only used to close wide-shot edges.
    for x,y in [(-26,29),(25,32)]:
        B.box((x,y,3.6),(10,8,7.2),siding)
        B.box((x,y,7.4),(10.8,8.7,.45),roof)
    B.build()
    # Keep skin and faces readable at the threshold; warm interior, cool exterior.
    for x,y in [(-4,-8),(4,-7)]:
        box('ceiling practical',(x,y,8.94),(1.8,1.8,.15),emit_mat('warm ceiling light','#ffe7c9',2.2))
        K.area_light((x,y,8.55),(6,6),1050,'#ffe3c1',shadow=True,square=True)
    S.point((8.35,-7.5,4.25),'#ffd4a1',220,1.2)
    for x in (-3.65,3.65):
        box('porch lantern',(x,.35,6.25),(.47,.4,.85),window)
        S.point((x,.85,6.25),'#ffd3a0',320,.85)
    K.area_light((0,6.5,9.0),(8,8),680,'#9ec8ed',shadow=True,square=True)
    S.point((0,-2.8,6.4),'#ffe3c3',230,1.2)
    S.point((0,6.0,5.0),'#a1d9f1',180,1.5)
    # Author dog: preserve the native model, articulate the original parts into lying and rising poses.
    dog=creatures.build('dog',loc=(.75,-7.1,.07),yaw=0,scale=1.27)
    originals=[(o,o.location.copy(),o.rotation_euler.copy()) for o in dog.children if o.type=='MESH']
    for t,u in [(0,0),(10.85,0),(11.50,.22),(11.92,.2),(12.25,1),(12.60,1),(DURATION,1)]:
        for ob,p,r in originals:
            ob.location=p;ob.rotation_euler=r
            if p.z<1.1: # legs/paws fold to rug while lying
                ob.location.z=.16+(p.z-.16)*u
                if p.z>.2: ob.rotation_euler.x=r.x+(1-u)*math.radians(72 if p.y>0 else -72)
            elif p.z>1.3:
                ob.location.z=p.z-(1-u)*(.78 if p.y<1.15 else .88)
            key(ob,'location',t);key(ob,'rotation_euler',t)
    for t,x,y,z,yaw in [(0,.75,-7.1,.07,0),(12.65,.75,-7.1,.07,0),(15.45,.75,-7.1,.07,0),
          (15.72,.82,-6.5,.10,0),(16.10,.9,-5.55,.22,0),(16.52,.95,-4.65,.07,0),
          (16.85,.95,-4.25,.15,0),(17.13,.95,-4.25,.07,0),(20.75,.95,-4.25,.07,0),
          (21.25,.95,-5.0,.07,0),(DURATION,.95,-5.0,.07,0)]:
        dog.location=(x,y,z);dog.rotation_euler[2]=math.radians(yaw)
        key(dog,'location',t);key(dog,'rotation_euler',t)
