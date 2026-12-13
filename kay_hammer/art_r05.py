"""R05 industrial chamber. All visible surfaces are native Blender mesh facets.
No photographs, reference video pixels, generated images or downloaded assets."""
import math, random
from math import sin, cos, pi, exp
class RoomArt:
    def __init__(self,i,y,h,g):
        self.i=i;self.y=y;self.F=F=y+24;self.top=top=y+h-52
        self.g=g;self.dynamic=[];self.groups={};self.lit=[]
        rect=g['rect'];poly=g['poly'];disk=g['disk'];bevel=g['bevel'];mesh=g['mesh'];rgba=g['rgba'];self.mix=g['mix'];self.clamp=g['clamp']
        rng=random.Random(52901)
        def rgb(a):return tuple(max(0,min(255,round(x)))/255 for x in a)
        def qcol(c):return tuple(round(x*63)/63 for x in c)
        def patch(points,c,z,light=0):
            key=(qcol(c),z,round(light*12)/12)
            v,f=self.groups.setdefault(key,([],[]));n=len(v);v.extend(points);f.append(tuple(range(n,n+len(points))))
        def box(x,b,w,hh,c,z,light=0):patch([(x,b),(x+w,b),(x+w,b+hh),(x,b+hh)],c,z,light)
        def illumination(x,b):
            # Warm pools near practical lamps; cool ambient, edge shadow and damp base.
            d1=((x-752)/180)**2+((b-(top-55))/138)**2
            d2=((x-186)/145)**2+((b-(top-64))/160)**2
            warm=exp(-d1)*.95+exp(-d2)*.53
            cool=exp(-((x-510)/315)**2)*.25
            edge=1-.20*exp(-((x-60)/80)**2)-.16*exp(-((x-1010)/85)**2)
            damp=.88+.12*min(1,(b-F)/115)
            return warm,cool,edge*damp
        rect('Recess black mortar',54,F,972,top-F,'#11151B',.45)
        # Uneven courses, mortar cavities, beveled faces, subtle cracks and chipping.
        rowh=27;rows=math.ceil((top-F)/rowh)
        for row in range(rows):
            yy=F+row*rowh;hh=min(rowh-2,top-yy-1)
            if hh<3:continue
            x=54-(42 if row%2 else 0);j=0
            while x<1026:
                bw=rng.choice([60,72,84,94,108]);a=max(55,x+1);b=min(1025,x+bw-2)
                if b-a>5:
                    cx=(a+b)/2;cy=yy+hh/2;warm,cool,edge=illumination(cx,cy)
                    jitter=rng.uniform(-6,5);base=[(33+jitter+20*warm+4*cool)*edge,(38+jitter+11*warm+7*cool)*edge,(50+jitter+2*warm+15*cool)*edge]
                    c=rgb(base);hi=rgb([v+8+2*warm for v in base]);lo=rgb([v*.69 for v in base])
                    d=1.5+rng.random()*1.3
                    light=max(0,min(1,exp(-((cx-931)/205)**2-((cy-(F+113))/170)**2)*1.15))
                    box(a,yy+1,b-a,hh,c,.67,light)
                    patch([(a,yy+hh+1),(b,yy+hh+1),(b-d,yy+hh+1-d),(a+d,yy+hh+1-d)],hi,.71,light)
                    patch([(a,yy+1),(a+d,yy+1+d),(a+d,yy+hh+1-d),(a,yy+hh+1)],hi,.71,light)
                    patch([(a,yy+1),(b,yy+1),(b-d,yy+1+d),(a+d,yy+1+d)],lo,.72,light)
                    # Hairline fractures are geometry, not texture images.
                    if rng.random()<.23 and b-a>38:
                        xx=rng.uniform(a+12,b-15);k=rng.uniform(-4,4)
                        pts=[(xx,yy+hh-3),(xx+4,yy+hh*.65),(xx+k,yy+hh*.36),(xx+2,yy+3)]
                        for A,B in zip(pts,pts[1:]):
                            dx=B[0]-A[0];dy=B[1]-A[1];d0=math.hypot(dx,dy);nx=-dy/d0*.65;ny=dx/d0*.65
                            patch([(A[0]+nx,A[1]+ny),(B[0]+nx,B[1]+ny),(B[0]-nx,B[1]-ny),(A[0]-nx,A[1]-ny)],lo,.76,light)
                    for k in range(rng.randint(0,2)):
                        xx=rng.uniform(a+3,b-3);yyy=rng.uniform(yy+4,yy+hh-3)
                        box(xx,yyy,rng.uniform(2,6),.6,rgb([v+3 for v in base]),.77,light)
                x+=bw;j+=1
        # Industrial lintels and pipework, cast shadows on the back wall.
        for x in (65,1001):
            bevel('Masonry corner pier',x,F,22,top-F,'#28303A',1.08,3)
        rect('Ceiling shadow',54,top-9,972,9,'#10141A',1.1)
        rect('Ceiling steel edge',54,top-9,972,1.5,'#414852',1.11)
        for x in (186,752):
            rect('Lamp conduit',x-3,top-36,6,35,'#302E2C',1.25)
            bevel('Lamp cage',x-15,top-49,30,13,'#433A31',1.3,2)
            disk('Lamp halo outer',x,top-51,12,'#63503D',1.35,sy=.43)
            disk('Lamp halo',x,top-51,7,'#BE9760',1.36,sy=.65)
            disk('Lamp warm filament',x,top-51,3.8,'#FFE4A0',1.38)
            for d in (-8,0,8):rect('Lamp guard',x+d-.5,top-57,1,15,'#3B322A',1.4)
        # Vent and steel ducts, back-layer structural details.
        bevel('Vent inset',792,top-40,82,25,'#303845',1.45,3)
        for j in range(10):
            rect('Vent rib',799+j*7,top-35,4.6,15,'#141A24',1.75)
            rect('Vent rim',799+j*7,top-35,1,15,'#59636D',1.76)
        for x in (112,711):
            rect('Pipe contact shadow',x+2,F+16,15,top-F-30,'#181D26',1.12)
            rect('Pipe',x,F+16,11,top-F-30,'#39444F',1.2)
            rect('Pipe edge',x+1,F+16,2,top-F-30,'#687480',1.22)
            rect('Pipe dark edge',x+8,F+16,3,top-F-30,'#232B34',1.23)
            for b in (F+32,F+127,top-42):bevel('Pipe flange',x-4,b,19,8,'#424B55',1.3,1.5)
        # Perspective floor: back seam, long foreground tiles and metallic glints.
        rect('Floor base',54,y+5,972,F-y-5,'#19232D',2.02)
        for k in range(7):
            yy=y+6+k*2.45;v=17+k*3
            box(55,yy,970,2.5,rgb((v,v+5,v+13)),2.04,0)
        for x in range(-100,1201,112):
            a=clamp2(x,54,1026);b=clamp2(540+(x-540)*.74,54,1026)
            patch([(a,y+5),(a+2,y+5),(b+1,F-2),(b,F-2)],rgb((12,18,25)),2.12,0)
        rect('Rear floor seam',54,F-2,972,2,'#79808A',2.14)
        rect('Near floor lip',54,y+5,972,2,'#303D48',2.15)
        for k in range(58):
            xx=rng.uniform(57,1017);yy=rng.uniform(y+8,F-3);ww=rng.uniform(3,18)
            box(xx,yy,min(ww,1026-xx),.7,rgb((40,48,57)),2.13,0)
        # Batch faces of identical quantized material; dynamic light uses the same faces,
        # so the wall texture is preserved as the exit opens.
        for (col,z,light),(verts,faces) in self.groups.items():
            ob=mesh('Room material batch',verts,faces,col,z)
            if light>.07:
                self.dynamic.append(ob);self.lit.append((ob,col,light))
        self.groups.clear()
        bevel('Exit structural surround',886,F,114,228,'#464D54',2.4,6)
        rect('Exit recess',898,F+2,90,216,'#0A0F14',2.65)
        for j in range(27):
            u=j/26
            rect('Exit revealed light',899+j*3.25,F+4,3.3,212,(1.,.82+.15*(1-abs(2*u-1)),.43+.38*(1-abs(2*u-1))),2.72)
        self.shutter=[]
        # One sliding panel anchored at the right jamb: all edges move together.
        for x0,w,c,z in [(0,88,'#1B2129',2.82),(0,3,'#7A8388',2.85),(4,80,'#343A42',2.83),(6,76,'#272D36',2.84),(83,2,'#515B65',2.85)]:
            ob=rect('Sliding exit panel',-88+x0,F+4,w,212,c,z);ob.location.x=987;self.shutter.append(ob)
        for j in range(6):
            ob=rect('Sliding door ribs',-81+j*12,F+6,1.7,207,'#49525B',2.86);ob.location.x=987;self.shutter.append(ob)
        self.dynamic+=self.shutter
        rect('Exit threshold',898,F,89,3,'#9D9783',3.0)
        self.exitlight=disk('Exit status lamp',943,F+229,5,'#894534',3.1)
        self.dynamic.append(self.exitlight)
        # Native geometric light spill on floor, layered facets; hidden until the door opens.
        self.spill=[]
        for j in range(12):
            r=(j+1)/12;left=900-196*r;right=min(1026,987+39*r);y0=F-2-16*r
            ob=poly('Warm exit floor spill',[(900,F-1),(987,F-1),(right,y0),(left,y0)],rgb((55+int(60*(1-r)),45+int(42*(1-r)),28+int(20*(1-r)))),2.18+(11-j)*.002)
            self.spill.append(ob);self.dynamic.append(ob)
        self.contact_shadow=disk('Actor contact shadow',0,F+2,35,'#10151A',12.8,sy=.105);self.dynamic.append(self.contact_shadow)
    def update(self,t,open_amt,x,hip_y,visible=True):
        # Exact output is unchanged; static/fully-open light values need not dirty the scene.
        if getattr(self,'last_open',None)!=open_amt:
            self.last_open=open_amt
            self.exitlight.color=self.g['rgba']('#8AE5B2' if open_amt>.9 else '#B96345')
            for ob in self.shutter:ob.scale.x=max(.001,1-open_amt);ob.hide_render=open_amt>.999
            for ob,base,weight in self.lit:
                a=open_amt*weight
                ob.color=self.g['rgba'](tuple(min(1,base[k]+a*[.43,.30,.10][k]) for k in range(3)))
            for j,ob in enumerate(self.spill):
                ob.hide_render=open_amt<(.04+j*.04)
        self.contact_shadow.location.x=x
        self.contact_shadow.scale.x=max(.35,1-(hip_y-self.F-84)/180)
        self.contact_shadow.hide_render=not visible
def clamp2(v,a,b):return max(a,min(b,v))
