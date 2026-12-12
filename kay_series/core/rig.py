"""Shared articulated 2D rig. All joint lengths are fixed; no copied movie poses.
The pure-Python solver drives both the shot geometry and the editable armature export."""
import math
from .geometry import clamp,smooth,mix
TORSO,HEAD_RADIUS,HEAD_OFFSET,THIGH,SHIN,UPPER_ARM,FOREARM,STROKE=79,20,26,48,48,44,43,8.5
def add(a,b):return a[0]+b[0],a[1]+b[1]
def sub(a,b):return a[0]-b[0],a[1]-b[1]
def mul(a,k):return a[0]*k,a[1]*k
def length(a):return math.hypot(*a)
def polar(l,deg):a=math.radians(deg);return l*math.cos(a),l*math.sin(a)
def ik(root,target,a,b,bend=1):
    v=sub(target,root);d=length(v)
    if d<1e-6:v=(1,0);d=1
    u=mul(v,1/d);dd=clamp(d,abs(a-b)+.02,a+b-.02)
    end=add(root,mul(u,dd));along=(a*a-b*b+dd*dd)/(2*dd)
    side=math.sqrt(max(0,a*a-along*along))*bend
    joint=add(root,add(mul(u,along),(-u[1]*side,u[0]*side)))
    return joint,end,max(0,d-dd)
def gait_targets(x,y,travel,kind,direction):
    stride={'run':166,'sprint':184,'walk':92,'limp':83,'balance':74,'carry':88}.get(kind,112)
    stance=.60 if kind in ('walk','limp','carry','balance') else .48
    phase=(travel/stride)%1
    feet=[]
    for i in range(2):
        p=(phase+i*.5)%1
        reach=stride*stance*.5
        if p<stance:dx=reach-stride*p;dy=0
        else:
            u=(p-stance)/(1-stance);dx=-reach+2*reach*smooth(u)
            dy=math.sin(math.pi*u)*({'sprint':45,'run':34,'limp':18,'walk':20,'balance':14,'carry':20}.get(kind,30))
        if kind=='limp' and i==1:dy*=.32
        feet.append((x+direction*dx,y+dy))
    return feet,phase
def solve(s,i=0):
    x=s['x'];g=s['elev'];kind=s['mode'];f=s.get('facing',1);travel=s.get('travel',0)+[0,41,76,18][i];u=s.get('u',0)
    hip=(x,g+85);lean=0;headtilt=0;feet=[(x-19,g),(x+19,g)];hand_targets=None
    if kind in ('run','sprint','walk','limp','balance','carry'):
        feet,p=gait_targets(x,g,travel,kind,f)
        if s.get('injured') and kind in ('run','sprint'):
            feet[1]=(feet[1][0],g+(feet[1][1]-g)*.58)
        # Extend the supporting leg while keeping exact foot contact.
        h0=(88.5 if kind=='run' else 87 if kind=='sprint' else 84)+2*math.cos(4*math.pi*p)
        limit=min((q[1]-g)+math.sqrt(max(1,95.4**2-(q[0]-x)**2)) for q in feet)
        hip=(x,g+min(h0,limit))
        lean=f*({'run':17,'sprint':28,'walk':3,'limp':10,'balance':2,'carry':9}[kind]+([5,6,-4,3][i] if kind in ('run','sprint') else 0))
        if kind=='limp':hip=add(hip,(0,-5));headtilt=-6*f
        elif s.get('injured') and kind in ('run','sprint'):headtilt=7+4*math.sin(math.tau*p)
    elif kind=='jump':
        # Same rig, distinct effort language for the four mindsets.
        lean=f*[27,35,10,18][i]
        hip=(x,g+[82,79,84,81][i])
        lift=math.sin(math.pi*u)
        dx1,dx2,dy1,dy2=[(36,30,27,15),(25,23,36,23),(22,25,26,12),(28,25,20,18)][i]
        if s.get('injured'):dy1=14;dx1=31
        feet=[(x-dx1*f,g+dy1+14*lift),(x+dx2*f,g+dy2)]
    elif kind=='swing':
        hand=s['hand'];hip=(x,hand[1]-151);lean=0
        feet=[(x-24*f,hip[1]-74),(x+27*f,hip[1]-57)]
        hand_targets=[(hand[0]-4,hand[1]),(hand[0]+4,hand[1])]
    elif kind=='hang_edge':
        hand=s['hand'];hip=(x,-90+175*smooth(u));lean=f*(10+25*math.sin(math.pi*u))
        feet=[(hip[0]-20*f,max(-168,min(0,hip[1]-79))),(hip[0]+20*f,max(-168,min(0,hip[1]-72)))]
        if u<.68:hand_targets=[hand,(hand[0]-10*f,hand[1])]
        else:
            k=smooth((u-.68)/.32);hand_targets=[(hand[0]*(1-k)+(x+16)*k,hand[1]*(1-k)+(hip[1]-4)*k),(hand[0]-10*(1-k),hand[1]*(1-k)+(hip[1]-3)*k)]
    elif kind=='climb':
        hip=(x,g+74);lean=f*8;ladder_x=s.get('ladder_x',2030)
        def rung(base,phase):
            n=math.floor((base+170)/27);u=(base+170)/27-n
            return -170+27*(n+smooth(clamp((u-phase)/.50)))
        feet=[(ladder_x-14,rung(g+10,.32)),(ladder_x+14,rung(g+23,.05))]
        hand_targets=[(ladder_x+14,min(108,rung(g+171,.1))),(ladder_x-14,min(108,rung(g+157,.36)))]
    elif kind in ('fall','stumble'):
        hip=(x,g+70-33*math.sin(math.pi*u/2));lean=f*(18+55*math.sin(math.pi*u/2))
        feet=[(x-38*f,g+12),(x+20*f,g+18)]
    elif kind=='land':
        hip=(x,g+80-10*math.sin(math.pi*u));lean=f*17
        feet=[(x-28*f,g+2),(x+22*f,g+2)]
    elif kind=='slide':
        # Compact dive under a closing gate. Fixed limbs, no return movement.
        hip=(x,g+24);lean=f*76
        feet=[(x-87*f,g+3),(x-70*f,g+8)]
        hand_targets=[(x+83*f,g+14),(x+64*f,g+10)]
    elif kind=='hurt':
        hip=(x,g+28);lean=-f*28;headtilt=f*17
        feet=[(x+86*f,g+3),(x+62*f,g+6)]
        hand_targets=[(x-36*f,g+5),(x+34*f,g+12)]
    elif kind=='crawl':
        p=travel/70*2*math.pi;hip=(x,g+22);lean=f*78
        feet=[(x-88*f,g+2),(x-70*f,g+4+7*(1+math.sin(p)))]
        hand_targets=[(x+99*f+16*f*math.sin(p),g+4),(x+86*f-15*f*math.sin(p),g+6)]
    elif kind in ('pull','lever','brace','push','pry','release'):
        hip=(x,g+76-5*math.sin(4*math.pi*u));lean=f*(14+10*math.sin(2*math.pi*u))
        feet=[(x-40*f,g),(x+34*f,g)]
        target=s.get('target',(x+78*f,g+112))
        hand_targets=[target,(target[0]-10*f,target[1]-10)]
    elif kind=='rage':
        # A planted, tense pose with restrained shoulder tremor.
        wave=math.sin(math.tau*3*u)
        hip=(x,g+83+1.5*wave);lean=5+4*wave;headtilt=12+3*wave
        feet=[(x-24,g),(x+23,g)]
        hand_targets=[(x+18,g+88+3*wave),(x-16,g+90-3*wave)]
    elif kind in ('look','turn','lift','wait','exit'):
        hip=(x,g+85+1.4*math.sin(travel/20));lean=f*(2 if kind!='turn' else -7)
        if kind=='lift':feet=[(x-22,g),(x+21,g)];lean=-8
    shoulder=add(hip,polar(TORSO,90-lean))
    head=add(shoulder,polar(HEAD_OFFSET,90-lean*.35-headtilt))
    if hand_targets is None:
        if kind in ('run','sprint','walk','limp','balance','carry'):
            if kind=='carry':hand_targets=[(x+57*f,g+111),(x+35*f,g+106)]
            elif kind=='balance':hand_targets=[(shoulder[0]+75*f,shoulder[1]-10),(shoulder[0]-70*f,shoulder[1]-13)]
            else:
                a=math.sin(2*math.pi*p);amp=44 if kind=='sprint' else 38 if kind=='run' else 25;low=55 if kind in ('run','sprint') else 73;hand_targets=[(shoulder[0]+f*(amp*a+10),shoulder[1]-low+18*a),(shoulder[0]-f*(amp*a-10),shoulder[1]-low-18*a)]
        elif kind=='jump':
            arm=[((60,18),(-42,-12)),((57,7),(32,25)),((46,9),(-50,4)),((38,30),(-32,22))][i]
            if s.get('injured'):arm=((40,16),(-20,-26))
            hand_targets=[(shoulder[0]+a*f,shoulder[1]+b) for a,b in arm]
        elif kind=='land':hand_targets=[(shoulder[0]+45*f,shoulder[1]-55),(shoulder[0]-39*f,shoulder[1]-63)]
        elif kind in ('fall','stumble'):hand_targets=[(shoulder[0]+64*f,shoulder[1]-12),(shoulder[0]-37*f,shoulder[1]+14)]
        else:hand_targets=[(shoulder[0]+14*f,shoulder[1]-84),(shoulder[0]-12*f,shoulder[1]-82)]
    legs=[];arms=[];errors=[]
    for j,target in enumerate(feet):
        knee,ankle,err=ik(hip,target,THIGH,SHIN,f)
        if kind=='crawl':
            alt=ik(hip,target,THIGH,SHIN,-f)
            if alt[0][1]>knee[1]:knee,ankle,err=alt
        legs.append((hip,knee,ankle));errors.append(err)
    for j,target in enumerate(hand_targets):
        elbow,wrist,err=ik(shoulder,target,UPPER_ARM,FOREARM,-f if kind not in ('swing','hang_edge','climb') else (-1 if j==0 else 1))
        if kind=='crawl':
            # Stable elbow bend branch: never switch based on a single-frame ground test.
            elbow,wrist,err=ik(shoulder,target,UPPER_ARM,FOREARM,f)
        arms.append((shoulder,elbow,wrist));errors.append(err)
    return {'hip':hip,'shoulder':shoulder,'head':head,'legs':legs,'arms':arms,'mode':kind,'errors':errors,'facing':f}
def draw(l,p,color,outline=False,injured=False):
    back=mix(color,'#11151A',.34);front=color
    if injured:front=mix(color,'#A7A194',.39);back=mix(front,'#10141A',.34)
    def limb(chain,c):
        if outline:
            for a,b in zip(chain,chain[1:]):l.line(a,b,12,c)
            for a,b in zip(chain,chain[1:]):l.line(a,b,6.4,'#080A0D')
        else:
            for a,b in zip(chain,chain[1:]):l.line(a,b,STROKE,c)
    limb(p['legs'][1],back);limb(p['arms'][1],back)
    limb((p['hip'],p['shoulder']),front);limb(p['legs'][0],front);limb(p['arms'][0],front)
    x,y=p['head']
    l.disk(x,y,HEAD_RADIUS,front,n=40)
    if outline:l.disk(x,y,HEAD_RADIUS-3,'#080A0D',n=40)
    if injured:
        a=p['legs'][1][-2];b=p['legs'][1][-1];l.line(add(a,mul(sub(b,a),.64)),b,8,'#AD4039')
def validate(p):
    chains=[(p['hip'],p['shoulder'],TORSO)]
    chains += [(a,b,n) for arm in p['arms'] for a,b,n in ((arm[0],arm[1],UPPER_ARM),(arm[1],arm[2],FOREARM))]
    chains += [(a,b,n) for leg in p['legs'] for a,b,n in ((leg[0],leg[1],THIGH),(leg[1],leg[2],SHIN))]
    return max(abs(length(sub(a,b))-n) for a,b,n in chains)

def blend_pose(a,b,u):
    """Blend the local joint angles, never bone lengths. Used at shot action transitions."""
    u=smooth(u)
    def lerp(p,q):return (p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)
    def end(root,A,B,C,D,L):
        alpha=math.atan2(B[1]-A[1],B[0]-A[0])
        beta=math.atan2(D[1]-C[1],D[0]-C[0])
        delta=(beta-alpha+math.pi)%(2*math.pi)-math.pi
        theta=alpha+delta*u
        return root[0]+L*math.cos(theta),root[1]+L*math.sin(theta)
    hip=lerp(a['hip'],b['hip'])
    shoulder=end(hip,a['hip'],a['shoulder'],b['hip'],b['shoulder'],TORSO)
    head=end(shoulder,a['shoulder'],a['head'],b['shoulder'],b['head'],HEAD_OFFSET)
    def chains(key,root,l1,l2):
        ret=[]
        for A,B in zip(a[key],b[key]):
            j=end(root,A[0],A[1],B[0],B[1],l1)
            e=end(j,A[1],A[2],B[1],B[2],l2)
            ret.append((root,j,e))
        return ret
    return {'hip':hip,'shoulder':shoulder,'head':head,'legs':chains('legs',hip,THIGH,SHIN),'arms':chains('arms',shoulder,UPPER_ARM,FOREARM),'mode':b['mode'] if u>.5 else a['mode'],'facing':b['facing'] if u>.5 else a['facing'],'errors':a['errors'] if u<.5 else b['errors'],'transition':True}
