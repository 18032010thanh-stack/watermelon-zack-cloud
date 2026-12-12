"""EP02 story, deterministic per-frame scene states; x/elevation in EP01-derived pixel units."""
import math,bisect
from core.geometry import smooth,clamp
FPS=60;FRAMES=2520;DURATION=42
# Node mode applies until next node; all four lanes initially share one factory.
TRACKS=[
[(0,445,0,'run'),(2.4,770,0,'jump'),(3.5,1040,0,'run'),(7.5,1680,0,'swing'),(9.4,2070,0,'run'),(13.1,2550,0,'walk'),(14.0,2660,0,'pry'),(17.2,2660,0,'turn'),(17.8,2660,0,'run'),(18.5,2740,0,'swing'),(20.5,3180,0,'run'),(24.2,3515,0,'look'),(25.6,3515,0,'run'),(27.3,3180,0,'swing'),(29.3,2740,0,'fall'),(31.0,2690,-170,'hurt'),(31.8,2690,-170,'look'),(33.0,2690,-170,'release'),(34.2,2690,-170,'lift'),(38.4,2690,240,'walk'),(40.6,3050,240,'exit'),(42,3050,240,'exit')],
[(0,430,0,'sprint'),(2.1,770,0,'jump'),(3.1,1040,0,'sprint'),(6.9,1720,0,'jump'),(8.0,2010,-170,'hang_edge'),(10.5,2065,0,'run'),(15.7,2670,0,'pull'),(18.0,2670,0,'stumble'),(18.7,2635,0,'walk'),(19.1,2670,0,'pull'),(22.9,2670,0,'pull'),(26.1,2670,0,'run'),(26.8,2775,0,'balance'),(29.0,3180,0,'run'),(31.65,3620,0,'exit'),(42,3620,0,'exit')],
[(0,410,0,'run'),(3.0,770,0,'jump'),(4.1,1040,0,'run'),(8.4,1715,0,'lever'),(9.1,1715,0,'balance'),(11.5,2065,0,'run'),(15.9,2650,0,'lever'),(18.7,2650,0,'look'),(19.3,2650,0,'run'),(20.15,2530,0,'carry'),(21.65,2680,0,'brace'),(23.1,2680,0,'walk'),(23.7,2790,0,'balance'),(25.0,3170,0,'run'),(26.6,3620,0,'exit'),(42,3620,0,'exit')],
[(0,485,0,'sprint'),(1.95,775,0,'jump'),(2.95,1040,0,'sprint'),(6.7,1700,0,'jump'),(7.8,1895,-65,'fall'),(8.8,1930,-170,'hurt'),(11.0,1930,-170,'crawl'),(14.0,2018,-170,'climb'),(18.4,2032,0,'limp'),(24.9,2740,0,'swing'),(27.1,3180,0,'stumble'),(27.8,3260,0,'crawl'),(30.8,3620,0,'exit'),(42,3620,0,'exit')]
]
FRONT=[(0,160),(3,400),(6,840),(9,1440),(12,1740),(18.4,1940),(21,2100),(24,2350),(27,2630),(29.3,2745),(32,3050),(36,3380),(40,3500),(42,3500)]
RANK_TIMES={2:26.6,3:30.8,1:31.65,0:40.6}
RANKS={2:'1ST',3:'2ND',1:'3RD',0:'ALT EXIT'}
CAPTIONS=[
[(14.3,16.5,'MOVE.'),(16.5,17.4,'NOT ENOUGH.'),(24.3,25.5,'AN EXIT...'),(25.6,27.2,'I AM NOT DONE.'),(29.6,31.1,'INSANITY'),(32.0,33.4,'WAIT.'),(34.15,35.65,'LET IT FALL.'),(35.8,37.3,'IT STOPS HERE.'),(40.0,42,'GRAVITY WORKS BOTH WAYS.')],
[(8.1,10.2,'NOT THIS TIME.'),(16.0,18.0,'I CAN PULL IT.'),(19.4,21.4,'AGAIN.'),(23.0,26.0,'I WILL MAKE IT.')],
[(8.5,10.3,'EXTEND THE RAIL.'),(16.3,18.4,'THAT SHOULD WORK.'),(18.8,20.4,'THE LOCK FAILED.'),(21.7,23.1,'ONE MORE BRACE.')],
[(3.2,5.0,'TOO EASY!'),(9.0,11.0,'I CANNOT...'),(13.0,15.0,'COME ON.'),(20.1,22.1,'ONE STEP AT A TIME.'),(28.1,30.7,'JUST A LITTLE FURTHER.')]
]
def interp(knots,t):
    if t<=knots[0][0]:return knots[0][1]
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if t<=b:return x+(y-x)*clamp((t-a)/(b-a))
    return knots[-1][1]
def front(t,i=None):
    f=interp(FRONT,t)
    return min(f,3340) if i==0 else f
def fall_time(x,i=None):
    if i==0 and x>=3340:return 100
    if x<=FRONT[0][1]:return (x-FRONT[0][1])/120
    for (a,p),(b,q) in zip(FRONT,FRONT[1:]):
        if p<=x<q:return a+(b-a)*(x-p)/(q-p)
    return 100
def state(i,t):
    track=TRACKS[i];j=min(len(track)-2,max(0,bisect.bisect_right([n[0] for n in track],t)-1))
    a,x0,y0,mode=track[j];b,x1,y1,_=track[j+1]
    u=clamp((t-a)/(b-a));f=1 if x1>=x0 else -1
    if mode=='look' and i==0 and t>31:f=1
    v=smooth(u) if mode in ('fall','stumble','lift','hang_edge','turn') else u
    x=x0+(x1-x0)*v;g=y0+(y1-y0)*v
    travel=sum(abs(track[k+1][1]-track[k][1])+abs(track[k+1][2]-track[k][2])*.8 for k in range(j))+abs(x-x0)+abs(g-y0)*.8
    s={'x':x,'elev':g,'mode':mode,'u':u,'facing':f,'travel':travel,'speed':(x1-x0)/(b-a)}
    if mode=='jump':
        s['elev']+=4*(92 if i==1 and a>6 else 76)*u*(1-u)
    if mode=='swing':
        ax,L,ay=(1875,250,410) if x0<2100 else (2960,285,455)
        dx=x-ax;hy=ay-math.sqrt(max(0,L*L-dx*dx))
        s.update(hand=(x,hy),anchor=(ax,ay),elev=hy-236)
    if mode=='hang_edge':
        s['hand']=(2037,10);s['elev']=-175+175*smooth(u)
    if mode=='climb':
        s['travel']=travel
    if mode in ('pull','lever','brace','pry','release'):
        if mode=='release':target=(2760,-62)
        elif mode=='pull':target=(2740,114)
        elif mode=='brace':target=(2750,66)
        elif mode=='pry':target=(2740,100)
        else:target=(1738,56+33*smooth((t-8.4)/.65)) if x<2000 else (2731,78+33*smooth((t-15.9)/2.55))
        s['target']=target
    s['outline']=(i==0 and t>=28.25) or (i==1 and 22.9<=t<29.05)
    s['injured']=i==3 and t>=8.8
    s['rank']=RANKS[i] if t>=RANK_TIMES[i] else ''
    s['caption']=next((txt for a,b,txt in CAPTIONS[i] if a<=t<b),'')
    return s
def camera(i,t,s):
    # Continuous look-ahead sampled from adjacent poses, avoids mode-cut camera jumps.
    ts=[clamp(t+d,0,41.999) for d in (-.36,-.24,-.12,0,.12,.24,.36)]
    states=[state(i,q) for q in ts]
    x=sum(v['x'] for v in states)/len(states)
    elev=sum(v['elev'] for v in states)/len(states)
    vx=sum(v['speed'] for v in states)/len(states)
    z=.9 if i!=1 else .85
    wide=0
    if i==0:
        wide=smooth((t-31.7)/1.4)*(1-smooth((t-36.8)/1.35))
        z=.9-.46*wide
    cam_y=elev*.78*(1-wide)-48*wide
    # Show the actual failure edge whenever it is within practical range of a lane.
    dist=(x-front(t,i))*z
    lead=400+min(210,max(0,dist-370))*(1-wide)
    if vx<-40:lead=max(lead,490)
    if s['rank']:lead=400
    cam_x=x-lead/z
    return cam_x,cam_y,z
def bridge_angle(i,t):
    if i==2:return interp([(0,83),(15.9,83),(18.45,0),(19.05,-24),(21.65,-24),(23.1,0),(42,0)],t)
    if i==1:return interp([(0,83),(15.7,83),(17.9,63),(18.7,81),(22.9,67),(26.1,0),(42,0)],t)
    return 83
def lift_height(i,t):
    return -170+410*smooth((t-34.2)/4.2) if i==0 else -170
