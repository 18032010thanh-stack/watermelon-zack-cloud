from plan import *
import sys,math,os
root=base.parent
sys.path.insert(0,str(root/'r01_newspaper/scene'))
os.environ.setdefault('R01_AUTHOR_ROOT',str((root/'author').resolve()))
import full_story as F
from math import sin,cos,radians,pi
C=F.clamp
mouth=json.loads((base/'mouth.json').read_text()) if (base/'mouth.json').exists() else {}
def tween(a,b,t):return F.mix(a,b,F.smooth(C(t)))
def drive(t):
 # Approach lasts exactly ten seconds, each normal release rewinds ten.
 if t<35:t=345+min(10,t*.4)
 if t<300:return 0
 if t>=396:return min(18,t-396)-8
 if t>=383:return 10-18*F.smooth(C((t-383)/13))
 if t>=355:return 10
 q=(t-300)%15
 return q if q<=10 else 10-10*F.smooth((q-10)/5)
def road(u):
 b=C(u/9);x=13.65-9*b
 ball=(x,-1.39+.65*b,.79+max(0,2.12-2.1*max(0,u)**2)+1.3*abs(sin(pi*max(0,u-1)/1.7))*(1-b))
 kid=(13.65-7.25*C((u-1)/8.8),-2.85+1.05*b,.1 if u<4 else .035)
 van=(5.1, -10.1-6.6*(10-u),.035)
 return ball,kid,van
marks={'market':dict(hero=(13.3,-3.7,.10,28),old=(13.3,3.7,.10,150)),'empty':dict(hero=(13.3,-3.7,.1,42)),'street':dict(hero=(8,0,0,5)),'class':dict(hero=(0,0,.2,0),friend=(4,.5,.2,23),teacher=(-3.6,5,0,-135)),'shop':dict(hero=(3.8,4.35,0,-158),keeper=(3.9,-.4,0,17)),'hall':dict(hero=(-2.3,-4,0,-45),friend=(2.3,-4,0,45)),'relic':dict(old=(13.45,3.5,.10,143),next=(13.3,-4,.10,32)),'road':dict(hero=(12,3,.1,128),kid=(13.65,-2.85,.1,76))}
uses=[97.6,127,145.5,166.5,179,209,227,311,326,341]
def state(t):
 t=345+min(10,t*.4) if t<35 else t
 n=sum(t>=k for k in uses)
 rev=sum(13*C((t-k)/3) for k in uses)
 return dict(cracks=n,rewind=max([sin(pi*C((t-k)/3)) for k in uses]+[sin(pi*C((t-383)/13))]),angle=(t-rev-18*F.smooth(C((t-383)/13)) if t<355 else 355-130-18*F.smooth(C((t-383)/13)))*6,press=max([1-C(abs(t-k)/.42) for k in uses+[27.2,356.2]]+[C((t-381)/2)*C((397-t)/2)]),red=C((t-382)/6),breakage=C((t-416)/1.7),lid=1-C((t-77)/2) if t<80 else C((t-456)/3),clock_hour_deg=145-27*(t-245),clock_minute_deg=80+68*(t-245),time=t)
def make(q):
 start=q['start']/30;end=q['end']/30;d=end-start;stage=q['stage'];target=q['camera'];num=int(q['id'][2:])
 S=F.StoryScene({'id':q['id'],'in':q['start'],'out':q['end'],'set':q['set'],'description':q['action'],'action':'traffic_walk' if stage in ['road','market','empty','relic'] else 'rewind'})
 act={}
 mood='worried' if start<35 or 86<=start<105 or 224<=start<408 or 420<=start<432 else 'happy' if 135<=start<224 or 408<=start<414 or start>=432 else 'neutral'
 for name in q['cast']:
    x,y,z,yaw=marks[stage][name]
    face=mood if name=='hero' else 'neutral'
    if name=='kid':face='happy' if start>=402 or start==300 else 'shock'
    if name=='friend':face='worried' if 86<=start<105 or 420<=start<432 else 'sus' if start<150 else 'happy'
    if name=='old':face='happy' if start<66 or start>460 else 'neutral'
    walk=None
    if stage=='road':
        a=drive(start);b=drive(end-.001)
        def heroPos(u):
            if start>=396:return (12+1.15*C((u+8)/5),4.3-min(4.35,max(0,u+8)*.95))
            v=C(u/9.7)
            if 315<=start<330:return (12-8*v,4.3-2.2*v)
            if 330<=start<345:return (12-5.6*v,4.3-.3*v)
            return (12-4.1*v,4.3-2.15*v)
        def path(u):
            if name=='hero':return heroPos(u)
            if start>=396:return (13.65,-2.85)
            return road(u)[1][:2]
        x,y=path(a);tx,ty=path(b)
        z=.1 if x>=11 else .035
        if name=='kid' and start>=396:yaw=30
        if name=='hero' and start>=396:yaw=166
        if name=='hero' and start in (330,335):yaw=154
        if name=='kid' and start<396:yaw=83
        if a>b:tx,ty=x,y
        if name=='kid' and start>=396:tx,ty=x,y
        if math.hypot(tx-x,ty-y)>.28 and target!='watch':walk=(tx,ty,d,'run' if name=='hero' else 'scurry')
    if start in [35,272,444,467] and name=={35:'hero',272:'hero',444:'old',467:'next'}[start]:walk=(x,y,d*.76,'walk' if start!=272 else 'run');y-=10;yaw=0
    if stage=='hall' and name=='hero' and start==181:walk=(-.4,-1.5,d*.72,'walk')
    if stage=='hall' and name=='hero' and start==185:x,y=-.4,-1.5
    if stage=='hall' and name=='friend' and start in [155,161,166,171]:yaw=27
    actor=act[name]=S.person(name,role=cast[name][0],avatar=cast[name][1],loc=(x,y,z),yaw=yaw,face=face)
    F.alive(actor,d,.75)
    if stage=='class' and name!='teacher':F.seated(actor);actor.key(0,{'arms.swing':58})
    if walk:F.walk_for(actor,0,*walk[:3],gait=walk[3],stop=False)
    if name=='hero' and stage=='road' and start in (16,21,315,320,345,350):
        actor.move(d*.49,.52,{'rarm.swing':83,'rarm.twist':13,'head.turn':-14})
        actor.move(d*.82,.38,{'head.turn':10,'rarm.swing':52})
    if start==450 and name=='old':
        actor.key(0,{'root.y':3.5})
    if start==390 and name=='kid':actor.move(3,.65,{'arms.swing':75,'arms.twist':36})
    speak=[l for l in q['dialogue'] if l['id']==name]
    if not walk:
        direction=(-1 if name in ['friend','keeper','old'] else 1)
        actor.key(0,{'head.turn':direction*(8 if num%2 else -6),'head.nod':9 if target in ('cup','watch','coin','case','tickets') else 0})
        actor.move(.25,.54,{'head.turn':direction*(-14 if num%2 else 16),'head.nod':-6 if speak else 12,'torso.pitch':5 if speak else 2})
        actor.move(d*.51,.4,{'head.nod':11 if speak else -5,'head.turn':direction*8,'torso.twist':direction*7})
        actor.move(d*.73,.55,{'head.nod':-2,'torso.pitch':0,'head.turn':direction*(-4),'torso.twist':0})
        if speak and target!='watch' and not (stage=='road' and start>=396):
            arm='larm' if num%2 else 'rarm'
            actor.move(.6,.45,{arm+'.swing':92 if num%3 else 118,arm+'.raise':10})
            actor.move(d*.62,.6,{arm+'.swing':62 if stage=='class' else 17,arm+'.raise':3})
    if name=='hero' and stage=='shop' and target=='tickets':
        actor.move(.25,1.2,{'rarm.swing':88,'rarm.twist':12,'torso.pitch':12})
        actor.move(2.3,.8,{'rarm.swing':83,'rarm.twist':24,'head.nod':20})
        actor.move(3.4,.7,{'rarm.swing':62,'rarm.twist':8})
    if name=='hero' and target=='watch':
        actor.nospring(['arms','head','torso'],0,d)
        actor.key(0,{'larm.swing':72,'larm.twist':36,'rarm.swing':88,'rarm.twist':9})
        actor.layer(lambda a,t:{'head.nod':22})
    if name=='hero' and start in [86,420,426]:
        actor.move(.2,.72,{'rarm.swing':83,'rarm.twist':13});actor.move(1,.4,{'rarm.swing':108,'rarm.twist':28});actor.face(1.23,'shock');actor.move(2.2,.6,{'rarm.swing':62,'head.nod':20})
    if name=='hero' and start==176:
        actor.move(.75,.46,{'torso.pitch':-45,'arms.swing':133,'legs.swing':36});actor.face(1,'shock');actor.move(3,.65,{'torso.pitch':0,'arms.swing':8,'legs.swing':0})
    if name=='old' and start==450:
        actor.move(.2,1,{'torso.pitch':42,'legs.swing':-64,'rarm.swing':45,'head.nod':14})
        actor.move(2.7,1,{'torso.pitch':0,'legs.swing':0,'rarm.swing':86})
    if name=='old' and start==473:
        actor.move(1.35,1.35,{'rarm.swing':88,'rarm.twist':21,'head.tilt':12})
        actor.face(4.4,'smug');actor.move(4.85,1.28,{'rarm.swing':103,'head.turn':-10,'head.nod':6})
    if stage=='hall' and name=='hero' and start in [161,166,171]:
        actor.move(.22,.5,{'rarm.swing':90,'rarm.twist':14 if start==161 else -12})
    if name=='hero' and start in [120,130,256]:
        actor.move(.1,.66,{'rarm.swing':88,'rarm.twist':15,'head.nod':14})
    if name=='hero' and start in [245,266,377]:
        actor.move(.45,.7,{'larm.swing':76,'larm.twist':28,'head.turn':19,'head.nod':23})
    if name=='hero' and start in [330,335]:actor.move(.1,.5,{'arms.swing':148,'arms.raise':29})
    if name=='kid' and start>=396:actor.key(0,{'arms.swing':75,'arms.twist':36})
    if name=='hero' and start in [396,402]:
        actor.move(.4,.53,{'arms.swing':59,'head.nod':13})
        actor.move(1.75,.6,{'rarm.swing':29,'larm.swing':26,'head.nod':17})
        actor.move(3.8,.5,{'arms.swing':14,'head.nod':10})
    if name=='hero' and start in [40,245,261,290,432]:actor.move(.42,.51,{'torso.pitch':17,'head.nod':28})
    if name=='hero' and start in [140,150,171,218,408,438]:actor.face(d*.65,'happy' if start!=140 else 'worried')
    if name=='friend' and start in [150,166,171]:actor.face(1.1,'shock')
 if 'hero' in act and target=='watch':
    # Last layer uses the same press function as the crown.
    act['hero'].layer(lambda a,t:{'rarm.twist':52*state(start+t)['press'],'rarm.swing':26*state(start+t)['press']})
 if stage=='hall':
    act['friend'].nospring('arms',0,d)
    act['friend'].move(0,.53,{'arms.swing':88,'arms.raise':-3})
 if 'van' in q['props']:S.prop('van','deliverytruck',lambda t:F.world('van',road(drive(start+t))[2],(0,0,0)))
 if stage=='class':
    S.prop('book','book',lambda t:F.world('book',(-.47,1.66,3.05)))
    S.prop('cup','cup',lambda t:F.world('cup',(.94-.39*spill(start+t),1.77,3.05+.44*sin(spill(start+t)*pi/2)),(0,-89*spill(start+t),0)),saucer=False)
 if stage=='hall':S.prop('bag','backpack',lambda t:F.world('bag',(-2.7,-5.4,0),scale=(.8,)*3))
 S.action(lambda t:dict(**state(start+t),spill=spill(start+t),ball=road(drive(start+t))[0]))
 F.camera(S,(0,0,3),(0,12,5))
 data=S.bake(30);meta=data['r01'];meta['rewind']=q;meta['world_parameters']='Clock / original 30 fps. Global time is zero based.'
 for j,fr in enumerate(data['frames']):
    t=j/30;g=start+t;f=t/d
    who=mouth.get(str(q['start']+j))
    if stage=='road' and start in (0,26,310,325,340,383,390):
        # Reverse the world and both bodies on a shared clock. No incremental state.
        delta=drive(g)
        for key,entry in fr['actors'].items():
            dest=heroPos(delta) if key=='hero' else road(delta)[1][:2]
            orig=entry['loc']
            entry['loc']=(*dest,.1 if dest[0]>11 else .035)
        if target=='watch':
            shift=tuple(v-w for v,w in zip(fr['actors']['hero']['loc'],act['hero'].world(t)['loc']))
    if who in fr['actors']:
        # Keep the brows/eyes of the semantic base decal. The speech material
        # switches only the mouth, scaled by the measured syllable envelope.
        fr['speaker']=who
    nm=target if target in act else ('hero' if 'hero' in act else 'old')
    actor=act[nm];w=actor.world(t);yaw=w['yaw'];x,y,z=w['loc']
    def forward(a):return (-sin(a),cos(a),0)
    def offset(a,b,s=1):return tuple(x+y*s for x,y in zip(a,b))
    def aim(point,delta,zoom=.09):
        cam=fr['cam'];cam['target']=point;cam['pos']=offset(point,delta,1-zoom*F.smooth(f));cam['fov']=48
    if target=='watch':
        wrist=F.part_anchor(actor,t,'Left Arm',(0,.64,-.52))
        if stage=='road' and start in (0,26,310,325,340,383):wrist=offset(wrist,shift)
        aim(wrist,offset((0,0,2.85),forward(yaw+.12-f*.27),1.58),.14)
    elif target=='cup':aim((.12,1.73,3.37),(-.8+f,4.9,4.2))
    elif target=='tickets':aim((3.9,1.88,3.25),(.5-f,1.9,7.35))
    elif target=='case':
        point=(13.3,0,3.53) if stage=='market' else (12.45,.15,.72)
        aim(point,(-5.4,1.5-3*f,8.4) if start!=461 else (-2.4,-1.5+2.5*f,8.97),.08)
    elif target=='shards':aim((12.3,.4,.24),(-3.8,1,3.2))
    elif target=='clock':aim((8.5,-7.8,11.7),(2-4*f,9,1))
    elif target=='coin':
        point=F.part_anchor(actor,t)
        if stage=='class':point=tween(point,(.37,1.13,3.27),C((g-122)/.62)*(1-C((g-127)/2)))
        if stage=='street':point=(point[0],point[1],max(.06,point[2]-3*C((g-256.8)/.64)*(1-C((g-258.2)/.17))))
        aim(point,offset((0,0,3.7),forward(yaw+.38),3.3))
    elif target=='ball':aim(road(drive(g))[0],(-5.5,3,1.65))
    elif target=='truck':aim(offset(road(drive(g))[2],(0,3,3.1)),(-4.6,16.5,1.35))
    elif target in ['pair','wide']:
        cen,delta={'road':((9.1,0,2.45),(-10,18,8)) if start<396 else ((13.4,-1.7,2.6),(-16,5,5)),'class':((1.95,.45,3.38),(-1.5,17,3.7)),'market':((13.3,0,3),(-23,1,5)),'empty':((13.4,-3,2.9),(-14,6,4)),'street':((8,-2,6),(-5,23,5)),'relic':((13.3,-1,2.8),(-18,-2,6)),'hall':((0,-4,2.4),(2,18,4)),'shop':((3.9,1.8,3.25),(-15,1.7,5))}[stage]
        if stage=='road' and target=='pair' and start<396:cen=(8.55,1,2.8);delta=(-13,4,4)
        if stage=='road' and start>=396 and target=='wide':cen=(10.65,-1.5,2.65);delta=(-7,17,6)
        if stage=='relic' and start==444:cen=(13.3,-3.7,2.25);delta=(-21,7,5)
        if stage=='relic' and start==467:cen=(13.3,-4.5+4*f,2.6);delta=(-25,2,6)
        if stage=='market' and start==35:cen=(13.3,-6.5+6*f,2.85);delta=(-25,4,5)
        if target=='wide' and stage not in ('shop','market','relic','empty'):delta=tuple(v*1.32 for v in delta)
        aim(cen,offset(delta,forward(yaw+pi/2),1.4*f),.12)
        if stage in ('market','relic','empty','shop'):fr['cam']['fov']=56
    else:
        close=target=='eyes';dist=4.9 if close else 8.9
        head=F.part_anchor(actor,t,'Head',(0,0,0))
        angle=yaw+(.29 if num%2 else -.32)+f*.14
        if stage=='road' and target=='hero':angle=yaw-.78 if start<396 else yaw+.78
        if stage=='road' and target=='kid':angle=yaw+.48 if start<396 else 1.56+f*.14
        if stage=='shop' and target in ['hero','keeper']:angle=yaw+(.78 if target=='hero' else -.74)
        if stage=='market' and target in ['hero','old']:angle=yaw+(.49 if target=='hero' else -.49)
        if stage=='class' and target=='teacher':angle=yaw+.56;dist=6.4
        if stage=='relic' and target=='old':angle=yaw-.45
        if nm=='kid':head=offset(head,(0,0,-.92));dist*=.85
        aim(offset(head,(0,0,-.08 if close else -.62)),offset((0,0,.58 if close else 1.2),forward(angle),dist),.12)
 assert len(data['frames'])==q['end']-q['start']
 return data
def spill(g):
 if g<80:return 0
 if g<120:return min(C((g-87)/1.1),1-C((g-101.5)/2))
 if 420<=g<444:return C((g-421)/1.1)
 return 0
if __name__=='__main__':
 dst=pathlib.Path(sys.argv[1]);dst.mkdir(parents=True,exist_ok=True)
 for q in shots:
    if sys.argv[2:] and q['id'] not in sys.argv[2:]:continue
    data=make(q);path=dst/(q['id']+'.json');path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False));print(q['id'],sha(path),flush=True)
