"""Material-specific, event-linked geometry. Every obstacle has a support or anchor."""
import math
from core.geometry import clamp,smooth,mix
from core.design_system import MATERIALS,HURDLES,SAW
from core.industrial import rotated,wheel,hazard_stripe
def rope(l,a,b,sag=0,width=10):
    """Round braided rope. Sag is a quadratic deflection; loaded grip is taut."""
    dx=b[0]-a[0];dy=b[1]-a[1];dist=math.hypot(dx,dy)
    n=max(8,min(34,int(dist/14)+1))
    pts=[(a[0]+dx*j/n,a[1]+dy*j/n-4*sag*j/n*(1-j/n)) for j in range(n+1)]
    for p,q in zip(pts,pts[1:]):l.line(p,q,width+3,'#302219')
    for p,q in zip(pts,pts[1:]):l.line(p,q,width,'#A77447')
    for j,(p,q) in enumerate(zip(pts,pts[1:])):
        vx=q[0]-p[0];vy=q[1]-p[1];r=max(.001,math.hypot(vx,vy));nx=-vy/r;ny=vx/r
        l.line((p[0]+nx*width*.23,p[1]+ny*width*.23),(q[0]+nx*width*.23,q[1]+ny*width*.23),1.8,'#D0A06A')
        if j%2==0:
            mid=((p[0]+q[0])/2,(p[1]+q[1])/2)
            l.line((mid[0]+nx*width*.38-vx/r*2,mid[1]+ny*width*.38-vy/r*2),
                   (mid[0]-nx*width*.38+vx/r*2,mid[1]-ny*width*.38+vy/r*2),1.5,'#765033')
def steel_rod(l,a,b,width=12):
    l.line(a,b,width+3,'#242A33');l.line(a,b,width,'#A7B0B9')
    dx=b[0]-a[0];dy=b[1]-a[1];d=max(1,math.hypot(dx,dy));nx=-dy/d*width*.28;ny=dx/d*width*.28
    l.line((a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),2.1,'#E2E6E9')
def mounted_junction(l,x,y):
    # A wall fitting with obvious backplate, four fixings and a conduit to the ceiling.
    l.line((x+22,y+38),(x+22,y+112),7,'#20262D')
    l.line((x+22,y+38),(x+22,y+112),3,'#687680')
    l.box_outline(x-5,y-5,54,48,'#3D4A56',th=2)
    l.box_outline(x,y,44,38,'#293744',th=2)
    l.rect(x+7,y+26,30,5,'#879BA8')
    l.disk(x+33,y+9,3.3,'#D9A75D',16)
    for a in (x+1,x+43):
        for b in (y+1,y+37):l.disk(a,b,2,'#A6ADB4',10)
class Rigid:
    def __init__(self,l,p,angle,drop):
        self.l=l;self.p=p;self.angle=angle;self.drop=drop
    def P(self,p):
        x,y=rotated(p,self.p,self.angle);return x,y-self.drop
    def poly(self,p,c):self.l.poly([self.P(q) for q in p],c)
    def rect(self,x,y,w,h,c):self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c)
    def line(self,a,b,w,c):self.l.line(self.P(a),self.P(b),w,c)
    def disk(self,x,y,r,c,n=24):
        X,Y=self.P((x,y));self.l.disk(X,Y,r,c,n)
    def box_outline(self,x,y,w,h,c,edge='#15191F',th=2):
        self.rect(x,y,w,h,edge);self.rect(x+th,y+th,w-2*th,h-2*th,c)
def pallet(l,x,w):
    l.box_outline(x,0,w,8,'#88613A',th=1)
    for k in (0,.47,.87):l.box_outline(x+w*k,8,w*.13,17,'#80552E',th=1)
    l.box_outline(x,25,w,9,'#AD8250',th=1)
    for j in range(5):
        xx=x+5+j*(w-10)/5
        l.line((xx,29),(xx+9,29),1.3,'#D3AF76')
    for xx in (x+7,x+w-8):
        l.disk(xx,31,1.8,'#33312B',10)
def motor(l,x,w):
    l.box_outline(x+5,0,w-10,10,'#516471',th=2)
    l.box_outline(x+9,10,w-24,48,'#47768F',th=3)
    l.rect(x+13,52,w-32,6,'#8DA8B7')
    for j in range(6):
        l.box_outline(x+16+j*10,15,5,36,'#345A72',th=1)
    l.disk(x+w-20,33,26,'#1B303D',32);l.disk(x+w-20,33,22,'#718B9B',32)
    l.disk(x+w-20,33,9,'#344A57',20);l.disk(x+w-20,33,5,'#C4CDD2',16)
    l.box_outline(x+28,58,32,7,'#698D9D',th=1)
    for xx in (x+13,x+w-13):l.disk(xx,4,2.5,'#BBC4CA',10)
def saw(l,t):
    x,y,r=SAW
    # Bearing pedestal is attached to the pit, not the falling deck.
    l.box_outline(x-43,-142,86,94,'#38434E',th=4)
    l.line((x-95,-95),(x-37,-70),12,'#4B5967')
    l.line((x+95,-95),(x+37,-70),12,'#4B5967')
    angle=-t*3.1;teeth=14
    pts=[]
    for k in range(teeth):
        a=angle+k*math.tau/teeth
        for q,rr in ((0,.75),(.18,1),(.52,.94),(.79,.75)):
            v=a+q*math.tau/teeth;pts.append((x+r*rr*math.cos(v),y+r*rr*math.sin(v)))
    l.poly(pts,'#19232D')
    pts=[(x+(a-x)*.96,y+(b-y)*.96) for a,b in pts]
    l.poly(pts,'#89949F')
    for k in range(teeth):
        a=angle+k*math.tau/teeth
        def P(rr,q):return (x+r*rr*math.cos(a+q*math.tau/teeth),y+r*rr*math.sin(a+q*math.tau/teeth))
        l.poly([P(.67,.04),P(.96,.18),P(.90,.52),P(.74,.35)],'#BDC6CE')
        l.line(P(.77,.03),P(.96,.18),1.5,'#E4E7E9')
    l.disk(x,y,r*.66,'#4D5A66',48);l.disk(x,y,r*.53,'#687784',40)
    l.disk(x,y,r*.36,'#25313D',32);l.disk(x,y,r*.24,'#A9B4BC',28);l.disk(x,y,r*.12,'#26313C',20)
    for k in range(6):
        a=angle+k*math.tau/6;l.disk(x+r*.44*math.cos(a),y+r*.44*math.sin(a),4,'#CBD1D5',12)
def rope_endpoint(i,t,ax,ay,L,s,pose):
    from ep02.story import TRACKS
    if s.get('anchor')==(ax,ay):
        a,b=pose['arms'][0][-1],pose['arms'][1][-1]
        return ((a[0]+b[0])/2,(a[1]+b[1])/2),True
    spans=[(a,b) for a,b in zip(TRACKS[i],TRACKS[i][1:]) if a[3]=='swing' and ((a[1]<5000)==(ax<5000))]
    angle=.12*math.sin(2.1*t+ax*.01)
    for a,b in spans:
        a0=math.asin(clamp((a[1]-ax)/L,-1,1));a1=math.asin(clamp((b[1]-ax)/L,-1,1))
        if a[0]-.8<=t<a[0]:angle=angle*(1-smooth((t-a[0]+.8)/.8))+a0*smooth((t-a[0]+.8)/.8)
        if t>=b[0]:angle=a1*math.exp(-1.2*(t-b[0]))*math.cos(3.0*(t-b[0]))
    return (ax+(L-3)*math.sin(angle),ay-(L-3)*math.cos(angle)),False
def ropes(l,i,t,s,pose):
    for ax,ay,L in ((3960,460,270),(9050,595,385)):
        if not l.visible(ax-L-50,2*L+100):continue
        end,held=rope_endpoint(i,t,ax,ay,L,s,pose)
        # Overhead steel frame and ring. Clip at the lane boundary, not at an arbitrary y.
        l.line((ax-66,ay+24),(ax+66,ay+24),11,'#64727E')
        wheel(l,ax,ay,16)
        rope(l,(ax,ay),end,0 if held else 4.0,10)
        if not held:
            l.disk(end[0],end[1],7.2,'#62432D',20);l.disk(end[0],end[1],4,'#A77A4E',16)
def cargo_transfer(l,i,t):
    from ep02.story import TRACKS
    start=next(a[0] for a in TRACKS[i] if a[1]==6350 and a[3]=='jump')
    trigger=start-.78;u=max(0,t-trigger)
    if u>1.52:return
    # Cable supports a tray with a distinct blue enamel crate; snap, recoil, fall.
    cx=6530;top=292
    l.line((cx-97,top+17),(cx+97,top+17),11,'#626F7A')
    wheel(l,cx,top,15)
    drop=330*u*u
    q=Rigid(l,(cx,-8),-min(62,58*u),drop)
    q.box_outline(6414,-14,232,14,'#727E88',th=2)
    q.box_outline(6465,0,125,48,'#356D91',th=3)
    q.rect(6470,43,115,3,'#78A2BA')
    for x in range(6476,6585,16):q.box_outline(x,7,6,31,'#2A536E',th=1)
    for x in (6472,6583):q.rect(x,4,3,37,'#9DB4BF')
    if u==0:
        l.line((cx,top),(cx,100),7,'#2B3034');l.line((cx,top),(cx,100),3,'#9BA5AE')
        l.line((cx,100),(6430,0),5,'#9AA5AD');l.line((cx,100),(6630,0),5,'#9AA5AD')
        l.disk(cx,100,8,'#B98A4C',20)
    else:
        l.line((cx,top),(cx+18*math.sin(7*u),100+145*smooth(u/.65)),4.5,'#909BA3')
        for j in range(5):
            x=cx+(j-2)*19*u;y=100+90*u-230*u*u+j*3
            l.line((x,y),(x+9,y-5),2.4,'#F4BF78')
def draw_course_props(l,i,t,s,pose):
    from ep02.story import fall_time
    if l.visible(1350,240):saw(l,t)
    for _,_,x0,x1,_,name in HURDLES:
        if not l.visible(x0,x1-x0):continue
        dt=max(0,t-fall_time((x0+x1)/2,i))
        if dt>1.5:continue
        q=Rigid(l,((x0+x1)/2,0),-min(100,108*dt),280*dt*dt)
        if name=='wood':pallet(q,x0,x1-x0)
        else:motor(q,x0,x1-x0)
    if l.visible(6400,290):cargo_transfer(l,i,t)
    ropes(l,i,t,s,pose)
def madness_particles(l,p,t,fx):
    if not fx['tremor'] or fx['black']>.70:return
    x,y=p['shoulder']
    for j in range(9):
        phase=(t*1.9+j*.163)%1
        a=j*2.39996;d=34+58*phase
        X=x+math.cos(a)*d;Y=y+math.sin(a)*d+17*phase
        l.line((X,Y),(X+3*math.cos(a),Y+5),1.4,mix('#272B32','#D3D7DB',.60*(1-phase)*fx['tremor']))
