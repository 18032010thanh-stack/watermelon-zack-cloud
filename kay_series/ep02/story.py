"""EP02 REBUILD: new story, same Kay rig. World coordinates in base rig pixels."""
import math,bisect
from core.geometry import smooth,clamp
FPS=60;FRAMES=2508;DURATION=41.8
DECKS=[(-500,1350),(1590,3800),(4120,6400),(6660,8800),(9300,10600)]
# Every node specifies the action used until the following node. Never return to the old lift.
TRACKS=[
[(0,460,0,'run'),(2.6,1300,0,'jump'),(3.55,1640,0,'run'),(9.9,3750,0,'swing'),(11.3,4170,54.3,'land'),(11.65,4240,0,'run'),(18.15,6350,0,'jump'),(19.1,6710,0,'sprint'),(25.65,8680,0,'pry'),(27.1,8680,0,'run'),(27.45,8760,0,'pull'),(29,8760,0,'stumble'),(29.45,8785,0,'look'),(30.05,8785,0,'jump'),(30.8,8900,0,'swing'),(32.65,9340,105.8,'land'),(33.05,9420,0,'sprint'),(35.35,10000,0,'slide'),(36.30,10170,0,'sprint'),(37.6,10400,0,'exit'),(41.8,10400,0,'exit')],
[(0,445,0,'sprint'),(2.45,1300,0,'jump'),(3.35,1640,0,'sprint'),(9.65,3750,0,'jump'),(10.55,4090,-80,'hang_edge'),(11.85,4170,0,'run'),(18.75,6350,0,'jump'),(19.7,6710,0,'run'),(26.45,8720,0,'pull'),(28.0,8720,0,'stumble'),(28.6,8740,0,'pull'),(30.1,8740,0,'balance'),(31.65,9340,0,'sprint'),(34.6,10400,0,'exit'),(41.8,10400,0,'exit')],
[(0,410,0,'run'),(2.9,1300,0,'jump'),(3.9,1640,0,'run'),(10.55,3720,0,'lever'),(11.2,3720,0,'balance'),(12.45,4160,0,'run'),(19.3,6350,0,'jump'),(20.25,6710,0,'run'),(26.0,8680,0,'lever'),(26.8,8680,0,'brace'),(28.2,8760,0,'balance'),(29.7,9340,0,'sprint'),(32.6,10400,0,'exit'),(41.8,10400,0,'exit')],
[(0,510,0,'sprint'),(2.25,1300,0,'jump'),(3.1,1640,0,'sprint'),(9.2,3750,0,'jump'),(10.0,3940,-65,'fall'),(10.7,3970,-170,'hurt'),(11.45,3970,-170,'crawl'),(12.35,4110,-170,'climb'),(14.0,4120,0,'limp'),(15.5,4480,0,'run'),(21.2,6350,0,'jump'),(22.2,6710,0,'run'),(28.6,8680,0,'jump'),(29.2,8820,0,'swing'),(31.2,9340,105.8,'land'),(31.65,9410,0,'stumble'),(32.2,9440,0,'limp'),(34.5,10080,0,'crawl'),(36.4,10400,0,'exit'),(41.8,10400,0,'exit')]
]
RANK_TIMES={2:32.6,1:34.6,3:36.4,0:37.6}
RANKS={2:'1ST',1:'2ND',3:'3RD',0:'4TH'}
INSANITY=29.45
CAPTIONS=[
[(25.7,27.05,'MOVE!'),(27.5,29,'BREAK IT!'),(29.5,30.75,'NO WAY BACK.'),(35.1,36.3,'NOW!'),(37.6,41.8,'STILL ALIVE.')],
[(10.55,11.8,'HOLD ON!'),(26.5,27.9,'PULL!'),(28.6,30.1,'AGAIN!')],
[(10.55,11.2,'EXTEND.'),(26.8,28.2,'FIX THE LOCK.')],
[(0.3,1.7,'EASY!'),(10.7,11.45,'NO...'),(12.0,13.5,'GET UP!'),(34.5,36.35,'KEEP GOING.')]
]
def interp(knots,t):
    if t<=knots[0][0]:return knots[0][1]
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if t<=b:return x+(y-x)*clamp((t-a)/(b-a))
    return knots[-1][1]
def state(i,t):
    track=TRACKS[i];j=min(len(track)-2,max(0,bisect.bisect_right([n[0] for n in track],t)-1))
    a,x0,y0,mode=track[j];b,x1,y1,_=track[j+1];u=clamp((t-a)/(b-a))
    v=smooth(u) if mode in ('fall','stumble','hang_edge','land') else u
    x=x0+(x1-x0)*v;g=y0+(y1-y0)*v
    travel=sum(abs(track[k+1][1]-track[k][1])+abs(track[k+1][2]-track[k][2])*.8 for k in range(j))+abs(x-x0)+abs(g-y0)*.8
    s={'x':x,'elev':g,'mode':mode,'u':u,'facing':1,'travel':travel,'speed':(x1-x0)/(b-a)}
    if mode=='jump':
        # Higher, quicker ballistic leap, with feet clear of gap.
        s['elev']+=4*(120 if a>=28.5 else 105)*u*(1-u)
    if mode=='swing':
        ax,L,ay=(3960,270,460) if x0<5000 else (9050,385,595)
        dx=x-ax;hy=ay-math.sqrt(max(0,L*L-dx*dx))
        s.update(hand=(x,hy),anchor=(ax,ay),elev=hy-236)
    if mode=='hang_edge':
        s['hand']=(4120,8);s['elev']=-175+175*smooth(u)
    if mode=='climb':s['ladder_x']=4110
    if mode in ('pull','lever','brace','pry'):
        if x<5000:s['target']=(3790,96)
        elif mode=='brace':s['target']=(8780,72)
        elif mode=='lever':s['target']=(8750,112)
        else:s['target']=(x+75,111)
    s['outline']=(i==0 and t>=INSANITY) or (i==1 and 28.6<=t<34.6)
    s['injured']=i==3 and t>=10.7
    s['rank']=RANKS[i] if t>=RANK_TIMES[i] else ''
    s['caption']=next((txt for a,b,txt in CAPTIONS[i] if a<=t<b),'')
    return s
# Load-sensitive deck failure in each independent lane. Every crossed plate
# fails just behind the runner; existing cracks continue advancing during a stop.
# The same rules apply to all four characters, with a scripted last-plate break
# tied to Madness's failed pull. Cache the deterministic result once, not per render.
def make_front(i):
    f=state(i,0)['x']-180;rows=[]
    for n in range(FRAMES+1):
        t=n/FPS;s=state(i,t);x=s['x']
        cap=x-128
        target=x-185
        f=max(f,min(cap,max(target,f+68/FPS)))
        if i==0 and t>=30.05:f=max(f,8755)
        f=min(f,10220)
        rows.append(f)
    return rows
FRONTS=[make_front(i) for i in range(4)]
def front(t,i=0):
    q=clamp(t*FPS,0,FRAMES);k=int(q);return FRONTS[i][k] if k==FRAMES else FRONTS[i][k]+(FRONTS[i][k+1]-FRONTS[i][k])*(q-k)
def fall_time(x,i=0):
    a=FRONTS[i];n=bisect.bisect_left(a,x)
    if n==0:return (x-a[0])/260
    if n>=len(a):return 100
    d=a[n]-a[n-1]
    return (n-1+(x-a[n-1])/d)/FPS if d>0 else n/FPS
def camera(i,t,s):
    # Short continuous tracking, keep the threat in the shot. No wide ending zoom.
    ts=[clamp(t+d,0,41.799) for d in (-.16,-.08,0,.08,.16)]
    ss=[state(i,q) for q in ts];x=sum(v['x'] for v in ss)/len(ss);e=sum(v['elev'] for v in ss)/len(ss)
    z=.92 if i!=1 else .9
    # Small zoom-out only during an arc so both ledges remain legible.
    if s['mode']=='swing':z-=.035*math.sin(math.pi*s['u'])**2
    y=e*.84
    lead=555 if not s['rank'] else 610
    return x-lead/z,y,z
def bridge_angle(i,t):
    if i==2:return interp([(0,65),(26,65),(26.65,0),(26.8,-15),(28.1,0),(41.8,0)],t)
    if i==1:return interp([(0,65),(26.45,65),(27.95,27),(28.6,57),(30.1,0),(41.8,0)],t)
    if i==0:return interp([(0,65),(27.45,65),(28.98,38),(29.05,-72),(41.8,-72)],t)
    return 65
def gate_clearance(t):
    return interp([(0,228),(35.05,228),(35.8,67),(37.1,67),(38.2,25),(41.8,25)],t)
def lift_height(i,t):return -170 # deprecated, retained for old generic caller
