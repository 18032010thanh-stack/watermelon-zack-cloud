"""Native outlined spectators for the train grandstand.

Each figure has an authored torso contour, articulated limb silhouette,
hair, face and clothing seams. These are procedural mesh/curve details,
not a raster crowd plate. The generator is deterministic.
"""
import math
from assets.environment_helpers import material

def person(batch,lines,x,y,z,h,rng,shirt,skin,hair,pants,index):
    ink=material('Audience outline','#333144')
    white=material('Audience eye white','#eee5d8')
    # The stadium faces +X. Local u is the left/right screen direction.
    def at(u,v,depth=0):return (x+depth,y+u*h,z+v*h)
    def path(points,mat=ink,width=.009,depth=.19):
        lines.add([at(u,v,depth) for u,v in points],mat,width*h)
    def contour(points,mat,depth=.12,thick=.12):
        batch.poly([at(u,v,depth) for u,v in points],mat)
        for a,b in zip(points,points[1:]+points[:1]):
            batch.poly([at(*a,depth-thick),at(*b,depth-thick),at(*b,depth),at(*a,depth)],mat)
        lines.add([at(u,v,depth+.003) for u,v in points],ink,.007*h,True)
    # Knees and individual feet remain readable at medium distance.
    for side in (-1,1):
        thigh=at(side*.105,.49,.025);knee=at(side*.12,.25,.075);ankle=at(side*.14,.06,.09)
        batch.cylinder(thigh,knee,.080*h,ink,10)
        batch.cylinder(thigh,knee,.072*h,pants,10)
        batch.cylinder(knee,ankle,.062*h,ink,10)
        batch.cylinder(knee,ankle,.054*h,pants if index%3 else skin,10)
        batch.ellipsoid(at(side*.14,.033,.14),(.12,.072*h,.048*h),[ink],12,6)
    body=[(-.20,.44),(-.23,.70),(-.255,.78),(-.18,.84),(-.09,.88),(.09,.88),(.18,.84),(.255,.78),(.23,.69),(.20,.44)]
    contour(body,shirt)
    path([(-.15,.46),(.01,.45),(.16,.465)],width=.004)
    path([(-.085,.86),(-.05,.815),(0,.80),(.05,.815),(.085,.86)],width=.005)
    path([(-.17,.69),(-.12,.60),(-.14,.55)],width=.003)
    # Four restrained arm gestures prevent a repeated rectangular pattern.
    gesture=index%5
    for side in (-1,1):
        shoulder=(side*.21,.78)
        elbow=(side*.33,.56)
        wrist=(side*.28,.44)
        if gesture==1 and side>0:elbow=(.37,.66);wrist=(.15,.77)
        if gesture==2:elbow=(side*.30,.56);wrist=(side*.06,.59)
        if gesture==3 and side<0:elbow=(-.40,.83);wrist=(-.36,1.10)
        if gesture==4 and side>0:elbow=(.37,.73);wrist=(.36,.97)
        upper=at(*shoulder,.11);middle=at(*elbow,.145);end=at(*wrist,.17)
        batch.cylinder(upper,middle,.067*h,ink,10);batch.cylinder(upper,middle,.058*h,skin,10)
        batch.cylinder(middle,end,.052*h,ink,10);batch.cylinder(middle,end,.044*h,skin,10)
        sleeve_end=tuple(upper[k]*.55+middle[k]*.45 for k in range(3))
        batch.cylinder(upper,sleeve_end,.077*h,ink,10);batch.cylinder(upper,sleeve_end,.070*h,shirt,10)
        batch.ellipsoid(end,(.045*h,.048*h,.058*h),[skin],10,5)
    batch.cylinder(at(0,.83,.06),at(0,.96,.06),.062*h,skin,12)
    # Smooth silhouette with a restrained shadow crescent, ears and eyebrows.
    batch.ellipsoid(at(0,1.055,.05),(.13*h,.143*h,.182*h),[ink],18,10)
    batch.ellipsoid(at(0,1.055,.068),(.13*h,.132*h,.171*h),[skin],18,10)
    for side in (-1,1):batch.ellipsoid(at(side*.14,1.065,.09),(.042*h,.033*h,.050*h),[skin],10,6)
    front=.205
    hairline=[(-.137,1.075),(-.139,1.15),(-.10,1.205),(-.04,1.225),(.035,1.226),(.105,1.20),(.14,1.15),(.137,1.075),(.112,1.12),(.095,1.165),(.035,1.17),(-.015,1.155),(-.075,1.17),(-.113,1.13)]
    if index%4==1:
        hairline=[(-.14,1.04),(-.15,1.18),(-.09,1.225),(.08,1.23),(.145,1.18),(.15,1.02),(.115,1.075),(.10,1.155),(.03,1.185),(-.06,1.16),(-.10,1.08)]
    contour(hairline,hair,front,.04)
    if index%7==0:
        cap=shirt if index%2 else white
        contour([(-.155,1.14),(-.13,1.22),(0,1.25),(.13,1.22),(.155,1.14)],cap,.24,.04)
        contour([(-.18,1.145),(.18,1.145),(.19,1.125),(-.17,1.12)],cap,.27,.035)
    for side in (-1,1):
        batch.ellipsoid(at(side*.052,1.075,.205),(.010*h,.028*h,.014*h),[white],10,5)
        batch.ellipsoid(at(side*.052,1.075,.217),(.007*h,.012*h,.013*h),[ink],10,5)
        path([(side*.078,1.11),(side*.051,1.12),(side*.026,1.11)],width=.005,depth=.22)
    path([(.004,1.065),(-.012,1.025),(.007,1.022)],width=.003,depth=.22)
    path([(-.032,.991),(0,.982),(.034,.992)],width=.004,depth=.215)
    if index%9==0:path([(-.08,1.00),(-.07,.965),(0,.94),(.07,.965),(.08,1.00)],mat=hair,width=.009,depth=.21)
