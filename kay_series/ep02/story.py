"""EP02 REBUILD: new story, same Kay rig. World coordinates in base rig pixels."""
import math,bisect
from core.geometry import smooth,clamp
from core.design_system import HURDLES,STABLE_INSANITY,madness_fx
FPS=60;FRAMES=2508;DURATION=41.8
DECKS=[(-500,1350),(1590,3800),(4120,6400),(6660,8800),(9300,11400)]
# Every node specifies the action used until the following node. Never return to the old lift.
TRACKS=[
[(0,460,0,'run'),(2.6,1300,0,'jump'),(3.55,1640,0,'run'),(9.9,3750,0,'swing'),(11.3,4170,54.3,'land'),(11.65,4240,0,'run'),(18.15,6350,0,'jump'),(19.1,6710,0,'sprint'),(25.65,8680,0,'pry'),(27.1,8680,0,'run'),(27.45,8725,0,'pull'),(29,8725,0,'stumble'),(29.45,8785,0,'rage'),(30.65,8785,0,'jump'),(31.1,8900,0,'swing'),(32.65,9340,105.8,'land'),(33.05,9420,0,'sprint'),(36.95,10620,0,'slide'),(38.05,10830,0,'sprint'),(39.6,11180,0,'exit'),(41.8,11180,0,'exit')],
[(0,445,0,'sprint'),(2.45,1300,0,'jump'),(3.35,1640,0,'sprint'),(9.65,3750,0,'jump'),(10.55,4090,-80,'hang_edge'),(11.85,4170,0,'run'),(18.75,6350,0,'jump'),(19.7,6710,0,'run'),(26.45,8720,0,'pull'),(28.0,8720,0,'stumble'),(28.6,8740,0,'pull'),(30.1,8740,0,'balance'),(31.65,9340,0,'sprint'),(36.4,11180,0,'exit'),(41.8,11180,0,'exit')],
[(0,410,0,'run'),(2.9,1300,0,'jump'),(3.9,1640,0,'run'),(10.55,3720,0,'lever'),(11.2,3720,0,'balance'),(12.45,4160,0,'run'),(18.9,6350,0,'jump'),(19.85,6710,0,'sprint'),(25.2,8680,0,'lever'),(26.0,8680,0,'brace'),(27.4,8760,0,'balance'),(28.9,9340,0,'sprint'),(33.7,11180,0,'exit'),(41.8,11180,0,'exit')],
[(0,510,0,'sprint'),(2.25,1300,0,'jump'),(3.1,1640,0,'sprint'),(9.2,3750,0,'jump'),(10.0,3940,-65,'fall'),(10.7,3970,-170,'hurt'),(11.45,3970,-170,'crawl'),(12.35,4110,-170,'climb'),(13.8,4120,-20,'land'),(14.1,4180,0,'limp'),(15.5,4480,0,'run'),(21.2,6350,0,'jump'),(22.2,6710,0,'run'),(28.6,8680,0,'jump'),(29.2,8820,0,'swing'),(31.2,9340,105.8,'land'),(31.65,9410,0,'stumble'),(32.2,9440,0,'limp'),(33.8,9810,0,'run'),(37.25,10940,0,'stumble'),(37.65,11000,0,'crawl'),(39.0,11180,0,'exit'),(41.8,11180,0,'exit')]
]
# Insert real jumps over the grounded pallet and fallen motor. Retain each
# lane's original time-position mapping, speed and all unrelated actions.
def add_hurdles(track):
    out=[]
    for a,b in zip(track,track[1:]):
        out.append(a)
        if a[3] in ('run','sprint') and a[2]==b[2]==0:
            for left,right,_,_,_,_ in HURDLES:
                if a[1]<left<right<b[1]:
                    t0=a[0]+(b[0]-a[0])*(left-a[1])/(b[1]-a[1])
                    t1=a[0]+(b[0]-a[0])*(right-a[1])/(b[1]-a[1])
                    out.extend([(t0,left,0,'jump'),(t1,right,0,a[3])])
    out.append(track[-1])
    return out
TRACKS=[add_hurdles(tr) for tr in TRACKS]
RANK_TIMES={2:33.7,1:36.4,3:39.0,0:39.6}
RANKS={2:'1ST',1:'2ND',3:'3RD',0:'4TH'}
INSANITY=STABLE_INSANITY
CAPTIONS=[
[(25.65,26.85,'IT WON\'T OPEN.'),(27.5,28.95,'BREAK IT!'),(29.02,29.70,'HA... HA!'),(30.67,31.10,'NO WAY BACK.'),(36.9,38.05,'NOW!')],
[(10.55,11.8,'HOLD ON!'),(26.5,27.9,'PULL!'),(28.6,30.1,'AGAIN!')],
[(10.55,11.2,'EXTEND.'),(26.0,27.4,'FIX THE LOCK.')],
[(0.3,1.7,'EASY!'),(10.7,11.45,'NO...'),(12.0,13.5,'GET UP!'),(37.65,39.0,'KEEP GOING.')]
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
        apex=78 if x0==2530 else 112 if x0==5080 else 120 if a>=28.5 else 105
        s['elev']+=4*apex*u*(1-u)
    if mode=='swing':
        ax,L,ay=(3960,270,460) if x0<5000 else (9050,385,595)
        aa=math.asin(clamp((x0-ax)/L,-1,1));bb=math.asin(clamp((x1-ax)/L,-1,1))
        theta=aa+(bb-aa)*u
        sx=ax+L*math.sin(theta);hy=ay-L*math.cos(theta)
        s.update(x=sx,hand=(sx,hy),anchor=(ax,ay),rope_length=L,elev=hy-236)
    if mode=='hang_edge':
        s['hand']=(4120,8);s['elev']=-175+175*smooth(u)
    if mode=='climb':s['ladder_x']=4110
    if mode in ('pull','lever','brace','pry'):
        if x<5000:s['target']=(3790,63+33*smooth(u))
        elif mode=='brace':s['target']=(8780,72)
        elif mode=='lever':s['target']=(8753,79+33*smooth(u))
        else:s['target']=(x+75,111)
    s['outline']=(i==0 and t>=INSANITY) or (i==1 and 28.6<=t<34.6)
    s['visual_outline']=madness_fx(t)['outline'] if i==0 else s['outline']
    s['injured']=i==3 and t>=10.7
    s['rank']=RANKS[i] if t>=RANK_TIMES[i] else ''
    s['caption']=next((txt for a,b,txt in CAPTIONS[i] if a<=t<b),'')
    return s
# Load-sensitive deck failure in each independent lane. Every crossed plate
# fails just behind the runner; existing cracks continue advancing during a stop.
# The same rules apply to all four characters, with a scripted last-plate break
# tied to Madness's failed pull. Cache the deterministic result once, not per render.
def make_front(i):
    f=state(i,0)['x']-235;rows=[]
    for n in range(FRAMES+1):
        t=n/FPS;s=state(i,t);x=s['x']
        cap=x-112
        # Deck failures follow load with variable delay; the crack continues
        # to gain during stops instead of staying glued to the runner.
        delay=.43+.16*math.sin(t*1.57+i*.61)+.085*math.sin(t*3.2)
        past=state(i,max(0,t-delay))['x']
        target=past-56
        f=max(f,min(cap,max(target,f+(92+22*math.sin(t*1.1))/FPS)))
        if i==0 and t>=30.65:f=max(f,8755)
        f=min(f,11010)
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
    # Follow the loaded wrist with an eased camera. Show a clear brown rope
    # section above the grip, plus the whole actor, rather than cutting hands off.
    for a,b in zip(TRACKS[i],TRACKS[i][1:]):
        if a[3]=='swing' and a[0]-.30<t<b[0]+.30:
            k=smooth((t-a[0]+.30)/.30)*(1-smooth((t-b[0])/.30))
            q=state(i,clamp(t,a[0],b[0]-1e-6))
            z=z*(1-k)+.82*k;y=y*(1-k)+(q['hand'][1]-160/.82)*k
    lead=485+40*math.sin(t*.78+i*.85)+min(105,max(0,(s['x']-front(t,i)-170)*.22)) if not s['rank'] else 600
    if i==0:
        fx=madness_fx(t);z*=1+.43*fx['focus']+.47*fx['black']
        y+=53*fx['focus']+62*fx['black']
        lead=lead*(1-fx['black'])+702*fx['black']
    return x-lead/z,y,z
def bridge_angle(i,t):
    if i==2:return interp([(0,65),(25.2,65),(25.85,0),(26.0,-15),(27.3,0),(41.8,0)],t)
    if i==1:return interp([(0,65),(26.45,65),(27.95,27),(28.6,57),(30.1,0),(41.8,0)],t)
    if i==0:return interp([(0,65),(27.45,65),(28.98,38),(29.05,-72),(41.8,-72)],t)
    if i==3:return interp([(0,65),(27.85,65),(28.50,-85),(41.8,-85)],t)
    return 65
def gate_clearance(t):
    return interp([(0,242),(37.05,242),(37.64,108),(38.18,108),(38.65,28),(41.8,28)],t)
def lift_height(i,t):return -170 # deprecated, retained for old generic caller
