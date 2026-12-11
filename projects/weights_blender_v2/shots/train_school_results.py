"""Authored frontal academy and open entrance for the result time passage.

The courtyard facade is separately proportioned for the observed front view;
it does not reuse a side-view photograph or render as an image plane.
"""
import math,random
from assets import rig_helpers as H
from assets.environment_helpers import Batch,Lines,material,empty

def build(coll):
    root=empty('Academy frontal result set',coll)
    b=Batch('Academy front masonry windows and roof',coll,root)
    lines=Lines('Academy front masonry courses',coll,root)
    red=material('Result academy brick','#814356');dark=material('Result academy brick shadow','#67374b')
    cream=material('Result academy pale stone','#bbb8cd');shade=material('Result academy stone shadow','#8a8ca9')
    blue=material('Result academy blue glass','#2b4c7f');glass_dark=material('Result academy glass shade','#20365b')
    slate=material('Result academy slate','#6d6b82');roofdark=material('Result academy roof shade','#4b4d65')
    mortar=material('Result academy fine mortar','#945667');ink=material('Result academy fine blue outline','#41445e')
    # Split front walls leave an actual opening into the hall.
    b.box((-8.1,.18,4.6),(12.8,.36,9.2),red,dark)
    b.box((8.1,.18,4.6),(12.8,.36,9.2),red,dark)
    b.box((0,.18,6.20),(3.4,.36,6.0),red,dark)
    for x in (-14.5,14.5):b.box((x,4.5,4.6),(.35,9,9.2),dark)
    for z in (.15,3.15,6.12,9.16):b.box((0,-.13,z),(29.3,.26,.14),cream,shade)
    for x in (-14.4,-4.6,4.6,14.4):
        b.box((x,-.18,4.6),(.25,.32,9.2),cream,shade)
        for z in (.2,3.15,6.12,9.1):b.box((x,-.24,z),(.4,.4,.20),cream,shade)
    for row in range(38):
        z=row*.24
        for xa,xb in [(-14.5,-1.75),(1.75,14.5)]+([(-1.75,1.75)] if z>3.2 else []):
            lines.add([(xa,-.015,z),(xb,-.015,z)],mortar,.005)
            start=xa+(.18 if row%2 else 0)
            for i in range(int((xb-start)/.38)):
                x=start+i*.38;lines.add([(x,-.016,z),(x,-.016,z+.23)],mortar,.004)
    def window(x,z,w=1.0,h=1.65):
        b.box((x,-.10,z),(w+.20,.17,h+.20),cream,shade)
        b.box((x,-.21,z),(w,.05,h),blue,glass_dark)
        b.box((x,-.25,z),(.033,.03,h),cream)
        for dz in (-h*.25,h*.25):b.box((x,-.25,z+dz),(w,.03,.035),cream)
        b.box((x,-.29,z-h*.5-.06),(w+.35,.18,.10),cream,shade)
        lines.add([(x-w*.5,-.26,z-h*.5),(x-w*.5,-.26,z+h*.5),(x+w*.5,-.26,z+h*.5),(x+w*.5,-.26,z-h*.5)],ink,.010)
    for x in (-12.7,-10.8,-8.9,-7.,-5.1,5.1,7.,8.9,10.8,12.7):
        for z in (1.7,4.60,7.70):window(x,z,.91,1.55 if z>7 else 1.7)
    for x in (-3.1,-1.55,0,1.55,3.1):window(x,7.70,.73,1.33)
    for x in (-3.0,3.0):window(x,1.70,.92,1.7)
    # Open green double doors and a separate, lit hall beyond the opening.
    b.box((0,2.55,2.0),(3.4,.15,4),material('School interior upper plaster','#aaa6bc'))
    for x in (-1.7,1.7):b.box((x,1.3,1.65),(.12,2.65,3.3),material('School interior upper plaster','#aaa6bc'))
    b.box((0,2.42,.66),(3.4,.10,1.30),material('School interior lower tiles','#c6c1d0'))
    b.box((0,2.35,1.30),(3.4,.06,.045),material('School hall blue stripe','#35456d'))
    for x in (-1.65,.55,1.65):b.box((x,2.27,1.65),(.12,.18,3.3),cream,shade)
    for row in range(9):
        z=.08+row*.14;lines.add([(-1.64,2.30,z),(1.64,2.30,z)],shade,.004)
        for j in range(20):
            x=-1.6+j*.16+(row%2)*.08;lines.add([(x,2.30,z),(x,2.30,z+.14)],shade,.004)
    b.box((0,1.0,-.05),(3.4,3.0,.10),shade)
    for x in (-1.78,1.78):b.box((x,-.10,1.6),(.18,.30,3.2),cream,shade)
    b.box((0,-.10,3.25),(3.75,.3,.18),cream,shade)
    for x in (-1.1,0,1.1):b.box((x,-.15,3.50),(1.04,.08,.40),blue)
    b.box((0,-.13,3.77),(3.75,.25,.12),cream)
    doors=[]
    for sign in (-1,1):
        pivot=empty('Open academy door hinge',coll,root);pivot.location=(sign*1.7,-.15,0);pivot.rotation_euler.z=sign*math.radians(71)
        door=Batch('Open door leaf',coll,pivot);green=material('School entry green paint','#305568');gshadow=material('School door paint dark','#254454')
        cx=-sign*.78
        door.box((cx,0,1.58),(1.56,.10,3.16),green,gshadow)
        for z in (1.72,2.36,2.94):
            door.box((cx,-.065,z),(1.30,.025,.48),material('School door window reflection','#4e79a6'))
            door.box((cx,-.079,z-.255),(1.34,.025,.035),gshadow)
        door.box((cx,-.065,.80),(1.27,.025,1.14),green)
        for x in (cx-.65,cx+.65):door.box((x,-.08,.80),(.025,.02,1.16),gshadow)
        door.box((cx+sign*.57,-.13,1.52),(.035,.065,.45),shade)
        door.finish();doors.append(pivot)
    # Receding broad stone stairs; every tread has its own visible edge.
    for j in range(10):
        y=-.35-j*.32;z=-j*.055
        b.box((0,y,z-.08),(29.5,.34,.16),cream,shade)
        lines.add([(-14.7,y-.18,z),(14.7,y-.18,z)],ink,.009)
    # Cupola, symmetric central gable and hipped slate wings.
    b.poly([(-14.8,-.25,9.25),(14.8,-.25,9.25),(13.5,4.2,11.2),(-13.5,4.2,11.2)],slate)
    b.poly([(-14.8,9.2,9.25),(14.8,9.2,9.25),(13.5,4.2,11.2),(-13.5,4.2,11.2)],roofdark)
    b.poly([(-5,-.37,9.23),(0,-.37,11.7),(5,-.37,9.23)],cream)
    b.poly([(-4.6,-.40,9.38),(0,-.40,11.48),(4.6,-.40,9.38)],red)
    lines.add([(-5,-.43,9.23),(0,-.43,11.7),(5,-.43,9.23)],cream,.06)
    b.cylinder((0,-.47,10.24),(0,-.55,10.24),.57,cream,40,shade)
    b.cylinder((0,-.56,10.24),(0,-.57,10.24),.44,material('School clock pale face','#c7c0c9'),40)
    for x in (-11,-5.4,5.4,11):
        b.box((x,3.8,11.50),(.75,.85,1.4),red,dark);b.box((x,3.8,12.23),(.94,1,.14),cream)
    for x in (-10.4,-7.0,7.0,10.4):
        b.box((x,1.2,10.1),(.72,.8,.92),cream,shade);b.box((x,.76,10.1),(.50,.05,.70),glass_dark)
        b.poly([(x-.60,.71,10.55),(x,.71,11.08),(x+.60,.71,10.55)],cream)
        b.poly([(x-.62,.70,10.58),(x,.70,11.1),(x,1.8,11.1),(x-.62,1.8,10.58)],slate)
    b.cylinder((0,3.6,11.1),(0,3.6,13.25),.78,cream,16,shade)
    for j in range(8):
        a=j*math.tau/8;x=.79*math.cos(a);y=3.6+.79*math.sin(a)
        b.cylinder((x,y,11.45),(x,y,12.95),.065,cream,8)
        b.box((x*.88,3.6+(y-3.6)*.88,12.2),(.22,.22,1.3),glass_dark)
    copper=material('School cupola aged copper','#709990')
    for j in range(24):
        for k in range(6):
            a=j*math.tau/24;c=(j+1)*math.tau/24;p=k*math.pi/12;q=(k+1)*math.pi/12
            b.poly([(.93*math.cos(t)*math.cos(v),3.6+.93*math.cos(t)*math.sin(v),13.03+.83*math.sin(t)) for t,v in ((p,a),(p,c),(q,c),(q,a))],copper)
    b.cylinder((0,3.6,13.8),(0,3.6,16),.018,ink,8)
    b.finish();lines.finish()
    # A small framed sepia drawing hangs in the hall, all vector relief.
    picture=empty('School hall framed memory',coll,root);picture.location=(.75,2.18,1.8);picture.rotation_euler.y=-.06
    H.box('Memory dark wood frame',(0,0,0),(.65,.07,.83),H.material('Memory frame brown','#5c453b'),picture,.015,.008)
    H.box('Memory cream paper',(0,-.05,0),(.54,.018,.70),H.material('Memory paper sepia','#d2bd85'),picture,.002,0)
    cottage=H.material('Memory cottage ink','#6b583c')
    H.profile('Memory cabin roof',[(-.22,.04),(-.08,.23),(.20,.10),(.23,.03)],.006,cottage,picture,.002,0).location.y=-.067
    H.box('Memory cabin walls',(.02,-.068,-.08),(.34,.008,.22),H.material('Memory wood walls','#a18757'),picture,0,0)
    for x in (-.10,.02,.14):H.stroke('Memory drawing house posts',[(x,-.08,-.20),(x,-.08,.03)],cottage,picture,.006)
    # Foreground turf, track and athletic poles used by the wide view.
    field=empty('School wide field',coll,root);b=Batch('School wide grass and track',coll,field)
    green=material('School front turf','#70a345');grassshade=material('School field broad shadow','#3e7551')
    b.box((0,-30,-.60),(100,90,.10),green)
    b.box((0,-5.0,-.53),(75,3.2,.07),material('School front red track','#a65449'))
    for y in (-5.9,-5.1,-4.3):b.box((0,y,-.48),(74,.035,.008),cream)
    for y in (-13,-24,-36):b.box((0,y,-.54),(75,.035,.008),cream)
    b.poly([(-8,-20,-.53),(-2,-14,-.53),(48,-10,-.53),(48,-60,-.53),(-45,-60,-.53),(-12,-31,-.53)],grassshade)
    for x in (-1.55,1.55):
        b.cylinder((x,-27,-.55),(x,-27,16),.035,shade,8)
        b.box((x,-27,-.05),(.22,.22,1.0),material('School field pole padding','#254d82'))
    b.finish()
    from assets.environments import _academy_tree,palette
    p=palette();tb=Batch('School front trees',coll,root);tl=Lines('School tree twig outlines',coll,root)
    for i,x in enumerate((-20,-17,17,20)):_academy_tree(tb,tl,p,x,1.8,6.6,1.0,8820+i)
    tb.finish();tl.finish()
    from shots.train_audience import person
    crowd=empty('Small students at academy entrance',coll,root);crowd.rotation_euler.z=-math.pi/2
    cb=Batch('Academy entrance student silhouettes',coll,crowd);cl=Lines('Academy entrance student clothing',coll,crowd)
    rng=random.Random(18750)
    for i in range(25):
        row,col=divmod(i,5);x=.45+row*.52;y=(col-2)*.65+rng.uniform(-.12,.12)
        z=min(0,(-x+.35)/.32*.055)
        shirt=material('Small academy shirt '+str(i%5),('#648599','#c6bb7e','#887685','#72976e','#bc8f78')[i%5])
        skin=material('Small academy skin '+str(i%3),('#d2ae8e','#a77b63','#c8ac93')[i%3])
        hair=material('Small academy hair','#494051');pants=material('Small academy trousers','#545e73')
        person(cb,cl,x,y,z,1.25+rng.uniform(-.1,.12),rng,shirt,skin,hair,pants,i)
    cb.finish();cl.finish()
    return {'root':root,'doors':doors,'picture':picture,'field':field,'wide_crowd':crowd}

