"""Layered, editable Blender set for the fixed railway reaction camera.

Screen landmarks measured from source F18135 are converted into geometry at
separate background depths. This is authored 2.5D artwork, without image files.
"""
import math,random
from assets.environment_helpers import Batch,Lines,material,empty
from shots.cloud_curves import build_reaction_cloud


def build(coll):
    root=empty('Reaction stadium layered background',coll)
    b=Batch('Reaction architecture and crowd',coll,root)
    l=Lines('Reaction drawing contours',coll,root)
    colors={}
    def mat(c):
        if c not in colors:colors[c]=material('Reaction pigment '+c,c)
        return colors[c]
    def xyz(px,py,depth):
        w=(depth-.6)*36/50
        return (12.9+(px/960-.5)*w,depth,3.1+(.5-py/540)*w*540/960)
    def poly(points,color,depth):b.poly([xyz(x,y,depth) for x,y in points],mat(color))
    def rect(x0,y0,x1,y1,color,depth):poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color,depth)
    def line(points,color,depth,width=1.):
        l.add([xyz(x,y,depth) for x,y in points],mat(color),width*(depth-.6)*36/50/960/2)
    def ellipse(cx,cy,rx,ry,color,depth,n=14):
        poly([(cx+rx*math.cos(i*math.tau/n),cy+ry*math.sin(i*math.tau/n)) for i in range(n)],color,depth)
    rect(-1200,-1000,2200,1800,'#3a8bc1',65)
    build_reaction_cloud(coll,root)
    # Left school wing; trees and the cream wall occlude its lower half.
    poly([(1,250),(106,216),(148,225),(277,236),(312,258),(309,410),(1,410)],'#873c3e',42)
    poly([(0,249),(105,215),(146,223),(277,236),(313,258),(146,250)],'#687481',41.9)
    line([(0,249),(105,215),(146,223),(277,236),(313,258)],'#3c4d63',41.8,1.7)
    rect(224,211,263,242,'#d7d7c3',42)
    poly([(218,211),(244,200),(267,210),(263,216),(226,216)],'#93b0a4',41.9)
    for x in (229,237,245,253,260):line([(x,214),(x,240)],'#a5a99c',41.8,.9)
    for row in range(3):
        yy=272+row*43
        for x in (24,59,94,129,166,201,236,272):
            rect(x,yy,x+16,yy+28,'#45566d',41.8)
            line([(x,yy),(x+16,yy),(x+16,yy+28),(x,yy+28),(x,yy)],'#c7978c',41.7,1.)
    # Trees are layered painted mesh clusters with a few explicit trunk branches.
    rng=random.Random(18135)
    for cx,cy,s in ((129,274,29),(161,278,33),(197,270,34),(235,278,34),(268,290,28)):
        poly([(cx-4,cy+20),(cx-6,410),(cx+5,410),(cx+4,cy+20)],'#514b56',39)
        for dx,dy in ((-20,-7),(18,-12),(-12,14),(11,17)):
            line([(cx,cy+48),(cx+dx,cy+dy)],'#514b56',38.9,4)
        perimeter=[]
        for j in range(23):
            a=j*math.tau/23;r=s*(.91+rng.uniform(-.13,.12))
            perimeter.append((cx+math.cos(a)*r,cy+math.sin(a)*r*.85))
        poly(perimeter,'#537c66',38.8)
        line(perimeter+[perimeter[0]],'#425b5b',38.7,1.3)
        for k in range(11):
            dx=rng.uniform(-.6,.6)*s;dy=rng.uniform(-.6,.5)*s;rr=rng.uniform(.20,.40)*s
            pts=[]
            for j in range(9):
                a=j*math.tau/9;r=rr*rng.uniform(.75,1.15);pts.append((cx+dx+math.cos(a)*r,cy+dy+math.sin(a)*r*.75))
            poly(pts,('#749a69','#83a270','#638c67','#93ac78')[k%4],38.6-k*.003)
    # Crowd at the left edge, arranged in receding rows rather than one strip.
    rect(-20,246,150,408,'#c2c9c0',37)
    shirt=['#e1e2ce','#679baf','#b7464b','#618365','#dbbc69','#797b96','#3f5876','#b57f6c']
    skin=['#e7bc9b','#b9846f','#8e6e61','#d8c3ac'];hair=['#4b4142','#9a7a5e','#d1bc8e']
    for row in range(14):
        y=251+row*11.0;h=7.0+row*.28
        for col in range(21):
            x=-8+col*8+(row%2)*3+rng.uniform(-1.5,1.5)
            if x>154-row*.35:continue
            cc=shirt[rng.randrange(len(shirt))];ss=skin[rng.randrange(len(skin))]
            poly([(x-2,y+2),(x-4,y+h),(x-2,y+h+4),(x+3,y+h+4),(x+4,y+h),(x+2,y+2)],'#475363',36.9)
            poly([(x-1.5,y+3),(x-3.3,y+h),(x+2.8,y+h),(x+1.5,y+3)],cc,36.8)
            ellipse(x,y,2.2,2.8,'#414650',36.7,9);ellipse(x+.15,y+.3,1.85,2.35,ss,36.6,9)
            poly([(x-2,y),(x-1.5,y-2.8),(x+1.5,y-2.8),(x+2,y-1),(x,y-1.3)],hair[(row+col)%3],36.5)
            line([(x-3,y+4),(x-5,y+7),(x-2,y+8)],ss,36.4,1.1)
            line([(x+2,y+4),(x+4,y+6),(x+1,y+7)],ss,36.4,1.1)
    for x in (6,43,81,120,154):line([(x,373),(x,425)],'#53637a',35,2.3)
    for y in (374,399,414):line([(-12,y),(158,y)],'#bec7cd',34.9,2.)
    rect(165,251,184,404,'#2d5974',36)
    line([(162,245),(164,419)],'#6e6b69',35.9,1.7)
    # Cream stadium wall with perspective slope and irregular fine weathering.
    poly([(300,279),(960,229),(1100,228),(1100,424),(300,426)],'#d5c6af',30)
    line([(300,279),(960,229),(1100,228)],'#596371',29.9,2.0)
    for j in range(1,5):
        ya=279+j*29.4;yb=229+j*39
        line([(300,ya),(960,yb)],'#c6b6a0',29.8,.65)
    for i in range(17):
        x=300+i*42;y=279-(x-300)*50/660
        line([(x,y),(x+3,425)],'#baa991',29.7,.65)
    for k in range(180):
        x=rng.uniform(304,960);top=279-(x-300)*50/660;y=rng.uniform(top+4,421)
        line([(x,y),(x+rng.uniform(-1,1),y+rng.uniform(2,10))],('#cdbca4','#daccb7')[k%2],29.6,.4)
    # Screen-space track and field contours remain at background depth. The
    # podium below is real 3D geometry for the low camera at the start of cut.
    poly([(-300,424),(1300,424),(1300,800),(-300,800)],'#75a54d',28)
    poly([(-300,424),(1300,424),(1300,448),(160,434),(-300,443)],'#aa564e',27.9)
    for yy in (426,433,440):line([(-300,yy),(1300,yy+5)],'#dedbd0',27.8,.9)
    for points in [[(0,470),(960,500)],[(0,488),(960,522)],[(0,507),(960,545)],[(223,442),(715,650)],[(250,441),(820,650)]]:
        line(points,'#c3d18b',27.7,.8)
    # Right floodlight and the clipped LED scoreboard at the frame edge.
    poly([(716,234),(718,234),(719,74),(717,74)],'#75695d',33)
    poly([(710,40),(776,25),(778,68),(712,85)],'#eee3cf',32.9)
    line([(710,40),(776,25),(778,68),(712,85),(710,40)],'#5f5d60',32.8,1.4)
    for x in (719,728,737,746,755,764,773):line([(x,40-(x-710)*15/66),(x+1,82-(x-710)*17/66)],'#6f6865',32.7,1.)
    for y in (107,134,162,190):
        rect(842,y,869,y+25,'#3b455e',32.6);line([(842,y),(868,y),(868,y+24),(842,y+24),(842,y)],'#2b3448',32.5,1.7)
    rect(881,31,1040,230,'#263752',32.4)
    line([(880,30),(1010,22)],'#dfd3bc',32.3,3.)
    for row in range(32):
        for col in range(19):ellipse(889+col*5,43+row*5,.75,.75,'#3b4963',32.2,6)
    for yy in range(75,178,6):
        for xx in range(944,960,6):ellipse(xx,yy,1.7,1.7,'#f4dc85',32.1,7)
    b.finish();l.finish()
    podium=Batch('Reaction podium geometry',coll,root)
    podium.box((13,5,.32),(3.1,2.3,.64),mat('#275590'))
    podium.box((13,5,.66),(3.1,2.3,.06),mat('#edc72f'))
    podium.box((13,3.84,.32),(2.65,.02,.42),mat('#ebdabc'))
    podium.finish()
    return root
