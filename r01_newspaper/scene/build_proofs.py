"""R01 production bakes. Native author timeline, separate from renderer adapters.

Editorial cuts are observed source frames; world paths are reconstruction choices.
Run with the checked author tree on --author-root; never imports source footage.
"""
from pathlib import Path
import argparse, hashlib, json, math, sys

FPS = 30


def read_pose(a, phase=0):
    a.key(0, {'arms.swing':78, 'arms.raise':-6, 'head.nod':18})
    a.layer(lambda _,t: {'head.nod':2*math.sin(2.4*t+phase),
                         'torso.roll':.7*math.sin(1.6*t+phase),
                         'arms.swing':.8*math.sin(2.4*t+phase)})
    a.face(0,'neutral')


def opening(anim):
    S=anim.Scene('r01_opening',duration=192/FPS,set_name='r01_opening')
    hero=S.actor('hero',avatar='principal',x=1.3,y=0,yaw=0)
    read_pose(hero)
    hero.key(0,{'larm.raise':40,'rarm.raise':12})
    hero.key(59/FPS,{'root.x':1.3,'larm.raise':40,'rarm.raise':12})
    hero.key(60/FPS,{'root.x':0,'arms.raise':-6})
    readers=[]
    for i,(x,y,yaw,av) in enumerate([(-4.8,3.6,3,'ben'),(2.8,5.0,0,'dad'),
                                    (.8,9.6,0,'ben'),(-2.4,6.6,0,'mom'),
                                    (-6.8,8.2,-5,'skye')]):
        a=S.actor('reader_%d'%i,avatar=av,x=x,y=y,yaw=yaw)
        read_pose(a,i*.8);a.show(2,False);readers.append(a.name)
    # The breakfast insert has a separate furnished room, not a re-angle of the street.
    for i,(x,y,av) in enumerate([(1001.2,.2,'mom'),(999.4,.2,'dad')]):
        a=S.actor('breakfast_%d'%i,avatar=av,x=x,y=y,yaw=0 if i==0 else 25)
        read_pose(a,i)
        a.key(0,{'root.ground':0,'root.z':.2,'legs.swing':87,'head.nod':22})
        if i==0:
            # The raised yellow portion is the native right forearm. Preserve
            # head/rig proportions; solve the hand in front of the mouth using
            # the author's XZY limb order, including the reading motion layer.
            a.key(0,{'larm.swing':20,'larm.raise':0,'larm.twist':0,
                     'rarm.swing':100.063,'rarm.raise':6.262,'rarm.twist':68.085,
                     'head.nod':6})
        else:
            a.key(0,{'root.z':.45,'head.nod':12,
                     'rarm.swing':52.90570,'rarm.raise':6.65256,'rarm.twist':116.89509})
            readers.append(a.name)
    for i,(x,y,av) in enumerate([(1998.3,0,'teacher'),(2001,.5,'principal'),(2003.7,1,'mom')]):
        a=S.actor('residential_%d'%i,avatar=av,x=x,y=y,yaw=180)
        read_pose(a,i);readers.append(a.name)
    p=S.actor('forecast_reader',avatar='dad',x=28,y=0,yaw=0)
    read_pose(p);readers.append(p.name)
    S.cam=anim.Camera(tx=.25,ty=2.1,tz=3.8,dist=15.5,az=180,el=47,roll=-13,fov=52)
    S.cam.key(.24,roll=0,dist=14.6,el=45)
    S.cam.move(.24,1.72,dist=13,ty=2.6,tz=3.9,el=46)
    c=S.cut(60/FPS,tx=.3,ty=1.0,tz=4.7,dist=10.2,az=245,el=15,fov=49)
    c.move(60/FPS,29/FPS,dist=9.8,az=240,tz=4.7)
    c=S.cut(90/FPS,tx=1000.25,ty=.2,tz=3.8,dist=9.1,az=-25,el=9.5,fov=46)
    c.move(90/FPS,24/FPS,dist=8.95,az=-23)
    c=S.cut(115/FPS,tx=2001,ty=.5,tz=4.0,dist=14.5,az=164,el=12,fov=46)
    c.move(115/FPS,40/FPS,dist=14.1,az=162)
    c=S.cut(156/FPS,tx=28.4,ty=.8,tz=4.5,dist=9.8,az=240,el=25,fov=47)
    c.move(156/FPS,35/FPS,dist=9.4,az=237)
    d=S.bake(fps=FPS)
    d['r01']={'proof':'opening','source_in_frame':0,'readers':['hero']+readers,
              'newspapers':{n:('news_rain.png' if n=='forecast_reader' else 'news_opening.png') for n in ['hero']+readers},
              'source_cuts':[0,60,90,115,156],
              'cast_roles':{'hero':'hero','reader_3':'mom','breakfast_0':'mom','breakfast_1':'dad','residential_2':'mom'},
              'world_parameters':'estimated reconstruction from observed framing'}
    return d


def climax(anim):
    S=anim.Scene('r01_climax',duration=274/FPS,set_name='r01_climax')
    a=S.actor('hero',avatar='principal',x=-10.6,y=3.15,yaw=0)
    a.key(0,{'root.z':18,'arms.swing':83,'arms.raise':-8,'head.nod':-4})
    a.face(0,'worried')
    # Braced feet and alternating arm/torso effort, then a visible release.
    for t,pitch,roll,ls,rs in [(0,9,-6,95,78),(.45,18,7,73,105),(.9,8,-5,106,74),
                               (1.4,21,8,74,108),(2.13,13,-8,103,75),
                               (2.55,28,12,71,110),(2.9,3,-12,115,66),
                               (3.25,13,0,85,92)]:
        a.key(t,{'torso.pitch':pitch,'torso.roll':roll,'larm.swing':ls,'rarm.swing':rs,
                 'head.nod':-pitch*.55,'legs.swing':pitch*.4})
    # The supplied sad.png has the inward angry brows; angry.png reads sad.
    a.face(2.65,'sad');a.face(3.2,'shock')
    # The previous wrist tips stopped a whole stud in front of the wheel.
    # Derive the small fore/aft brace from the posed R6 geometry, keeping hands
    # at the physical wheel plane without changing the author rig or renderer.
    def wheel_contact(actor,t):
        if t>3.46:return {}
        p={key:actor._raw(key,t) for key in anim.ALL}
        e=anim.joint_eulers(p);T=anim.euler_matrix(e['Torso'])
        Y=anim.euler_matrix((0,0,math.radians(p['root.yaw'])))
        ys=[]
        for name in ('Left Arm','Right Arm'):
            pivot,_,centre=anim.PARTS[name]
            q=anim.mat_vec(anim.joint_matrix(name,e[name]),(centre[0],centre[1],centre[2]-1))
            q=anim.mat_vec(T,tuple(pivot[i]+q[i] for i in range(3)))
            q=anim.mat_vec(Y,q);ys.append(p['root.y']+q[1])
        fade=1-max(0,min(1,(t-3.28)/.18))
        return {'root.y':(4.60-sum(ys)/2)*fade}
    a.layer(wheel_contact)
    a.move(3.28,.18,{'arms.swing':15,'arms.raise':5,'torso.pitch':0,'head.nod':0})
    # Citizens are staged below the dam, and visibly react after the flood.
    from climax_fidelity_v8 import CROWD_MARKS
    for i,(x,y,av) in enumerate(CROWD_MARKS):
        n='leader' if i==0 else 'wet_citizen_%d'%i
        p=S.actor(n,avatar=av,x=x,y=y,yaw=180)
        p.face(0,'terror');p.key(0,{'arms.raise':30,'head.nod':-10})
        p.move(5.2,.7,{'arms.raise':5,'head.nod':25,'torso.pitch':5})
        p.face(6.0,'shock')
        p.key(7.5,{'head.nod':8,'arms.raise':3,'torso.pitch':0})
        p.move(8.45,.55,{'head.nod':-6,'arms.raise':42,'arms.swing':25})
        p.layer(lambda _,t,ph=i: {'head.tilt':2*math.sin(t*3+ph)})
    # Seven observed cuts. Camera travel and lens are reconstruction estimates.
    S.cam=anim.Camera(tx=-11.7,ty=4.0,tz=21.5,dist=14.9,az=135,el=11,fov=48)
    S.cam.move(0,2.1,dist=14.2,az=140,tx=-11.4)
    c=S.cut(64/FPS,tx=-11.4,ty=4.1,tz=21.4,dist=14.8,az=154,el=22,fov=48)
    c.move(64/FPS,37/FPS,dist=14.2,az=159)
    c=S.cut(102/FPS,tx=0,ty=-2,tz=7.8,dist=24,az=164,el=5,fov=46)
    c.move(102/FPS,21/FPS,dist=22,tz=7.2,az=160)
    c=S.cut(124/FPS,tx=-2,ty=-20,tz=8.8,dist=83,az=225,el=38,fov=54)
    c.move(124/FPS,25/FPS,dist=79,az=222,ty=-22)
    c=S.cut(150/FPS,tx=-1,ty=-27,tz=7,dist=89,az=180,el=38,fov=54)
    c.move(150/FPS,41/FPS,dist=83,el=35,ty=-30)
    # Front-facing insert: visible planks, hanging curtain, upper banner and
    # extinguishing steam match the observed subject of the source cut.
    c=S.cut(192/FPS,tx=-22.3,ty=-28.0,tz=5.0,dist=21.0,az=176,el=16,fov=50)
    c.move(192/FPS,32/FPS,dist=20.7,tz=4.95)
    c=S.cut(225/FPS,tx=-1.8,ty=-42.7,tz=3.3,dist=15.7,az=180,el=10,fov=49)
    c.move(225/FPS,48/FPS,dist=14.3,tz=3.1)
    d=S.bake(fps=FPS)
    d['r01']={'proof':'climax','source_in_frame':4188,
              'source_cuts':[4188,4252,4290,4312,4338,4380,4413],
              'wheel_center':[-12,4.7,21.2], 'wheel_radius':3.2,
              'cast_roles':{'hero':'hero','leader':'leader','wet_citizen_2':'mom'},
              'world_parameters':'estimated reconstruction; controlled mesh water and stylized effects'}
    from wheel_view_v7 import fit_climax_bake
    d=fit_climax_bake(d)
    from climax_fidelity_v8 import fit_bake as fit_climax_layout_v8
    d=fit_climax_layout_v8(d)
    return d


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--author-root',required=True)
    ap.add_argument('--outdir',default=str(Path(__file__).resolve().parents[1]/'bakes'))
    ap.add_argument('--proof',choices=['all','opening','baker','climax'],default='all')
    args=ap.parse_args();root=Path(args.author_root).resolve()
    sys.path[:0]=[str(root/'bounce/core'),str(root/'bounce/moves'),str(root/'bounce/camera')]
    import anim
    out=Path(args.outdir);out.mkdir(parents=True,exist_ok=True)
    for name in (['opening','baker','climax'] if args.proof=='all' else [args.proof]):
        if name=='baker':
            from baker_scene import build
            d=build().bake(fps=FPS)
        else:d=globals()[name](anim)
        p=out/(name+'.json');p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
        print(json.dumps({'proof':name,'frames':len(d['frames']),'fps':d['fps'],
                          'actors':len(d['actors']),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))


if __name__=='__main__':main()
