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
    hero=S.actor('hero',avatar='principal',x=0,y=0,yaw=0)
    read_pose(hero)
    readers=[]
    for i,(x,y,yaw,av) in enumerate([(-3.6,4.5,10,'ben'),(2.9,4.2,-10,'dad'),
                                    (-.5,8.2,0,'teacher'),(5,8.8,18,'mom'),
                                    (-5.6,10.4,-5,'skye')]):
        a=S.actor('reader_%d'%i,avatar=av,x=x,y=y,yaw=yaw)
        read_pose(a,i*.8);a.show(2,False);readers.append(a.name)
    # The breakfast insert has a separate furnished room, not a re-angle of the street.
    for i,(x,y,av) in enumerate([(97.5,0,'dad'),(102.3,.4,'mom')]):
        a=S.actor('breakfast_%d'%i,avatar=av,x=x,y=y,yaw=0)
        read_pose(a,i)
        a.key(0,{'root.ground':0,'root.z':.25,'legs.swing':87,'head.nod':22})
        readers.append(a.name)
    for i,(x,y,av) in enumerate([(197,0,'teacher'),(201,.5,'gary'),(204.8,1,'mom')]):
        a=S.actor('residential_%d'%i,avatar=av,x=x,y=y,yaw=180)
        read_pose(a,i);readers.append(a.name)
    p=S.actor('forecast_reader',avatar='dad',x=28,y=0,yaw=0)
    read_pose(p);readers.append(p.name)
    S.cam=anim.Camera(tx=0,ty=2.1,tz=3.8,dist=15.5,az=191,el=47,roll=-13,fov=52)
    S.cam.key(.24,roll=0,dist=14.6,el=45)
    S.cam.move(.24,1.72,dist=13,ty=2.6,tz=3.9,el=46)
    c=S.cut(60/FPS,tx=.2,ty=1.1,tz=4.2,dist=10.6,az=148,el=20,fov=49)
    c.move(60/FPS,29/FPS,dist=9.6,az=153,tz=4.4)
    c=S.cut(90/FPS,tx=100,ty=1,tz=3.7,dist=12.5,az=15,el=24,fov=48)
    c.move(90/FPS,24/FPS,dist=11.8,az=11)
    c=S.cut(115/FPS,tx=201,ty=0,tz=3.1,dist=16.5,az=175,el=12,fov=49)
    c.move(115/FPS,40/FPS,dist=15.3,az=178)
    c=S.cut(156/FPS,tx=28.4,ty=1.2,tz=4.5,dist=9.2,az=143,el=20,fov=47)
    c.move(156/FPS,35/FPS,dist=8.6,az=149)
    d=S.bake(fps=FPS)
    d['r01']={'proof':'opening','source_in_frame':0,'readers':['hero']+readers,
              'newspapers':{n:('news_rain.png' if n=='forecast_reader' else 'news_opening.png') for n in ['hero']+readers},
              'source_cuts':[0,60,90,115,156],
              'world_parameters':'estimated reconstruction from observed framing'}
    return d


def climax(anim):
    S=anim.Scene('r01_climax',duration=274/FPS,set_name='r01_climax')
    a=S.actor('hero',avatar='principal',x=1.4,y=2.2,yaw=0)
    a.key(0,{'root.z':18,'arms.swing':83,'arms.raise':-8,'head.nod':-4})
    a.face(0,'worried')
    # Braced feet and alternating arm/torso effort, then a visible release.
    for t,pitch,roll,ls,rs in [(0,9,-6,95,78),(.45,18,7,73,105),(.9,8,-5,106,74),
                               (1.4,21,8,74,108),(2.13,13,-8,103,75),
                               (2.55,28,12,71,110),(2.9,3,-12,115,66),
                               (3.25,13,0,85,92)]:
        a.key(t,{'torso.pitch':pitch,'torso.roll':roll,'larm.swing':ls,'rarm.swing':rs,
                 'head.nod':-pitch*.55,'legs.swing':pitch*.4})
    a.face(2.65,'angry');a.face(3.2,'shock')
    # Citizens are staged below the dam, and visibly react after the flood.
    for i,(x,y,av) in enumerate([(-2,-42,'teacher'),(-6,-44,'dad'),(2.5,-45,'mom'),
                                (7,-46,'ben'),(-11,-47,'fogg'),(12,-43,'lunchlady'),
                                (-16,-38,'skye'),(17,-38,'gary')]):
        n='leader' if i==0 else 'wet_citizen_%d'%i
        p=S.actor(n,avatar=av,x=x,y=y,yaw=180)
        p.face(0,'terror');p.key(0,{'arms.raise':30,'head.nod':-10})
        p.move(5.2,.7,{'arms.raise':5,'head.nod':25,'torso.pitch':5})
        p.face(6.0,'shock')
        p.key(7.5,{'head.nod':25,'arms.raise':3})
        p.move(8.45,.55,{'head.nod':-6,'arms.raise':42,'arms.swing':25})
        p.layer(lambda _,t,ph=i: {'head.tilt':2*math.sin(t*3+ph)})
    # Seven observed cuts. Camera travel and lens are reconstruction estimates.
    S.cam=anim.Camera(tx=1.9,ty=2.6,tz=20.8,dist=15,az=68,el=5,fov=48)
    S.cam.move(0,2.1,dist=13.4,az=73,tx=1.7)
    c=S.cut(64/FPS,tx=.6,ty=4.1,tz=21.2,dist=13,az=150,el=32,fov=48)
    c.move(64/FPS,37/FPS,dist=11.7,az=143)
    c=S.cut(102/FPS,tx=0,ty=-1.7,tz=8,dist=24,az=145,el=4,fov=46)
    c.move(102/FPS,21/FPS,dist=23,tz=7.6)
    c=S.cut(124/FPS,tx=0,ty=-21,tz=13,dist=69,az=-112,el=28,fov=50)
    c.move(124/FPS,25/FPS,dist=63,az=-117,ty=-23)
    c=S.cut(150/FPS,tx=0,ty=-37,tz=8.5,dist=74,az=181,el=34,fov=50)
    c.move(150/FPS,41/FPS,dist=67,el=30,ty=-36)
    c=S.cut(192/FPS,tx=0,ty=-29,tz=6.3,dist=26,az=180,el=15,fov=48)
    c.move(192/FPS,32/FPS,dist=23.7,tz=5.7)
    c=S.cut(225/FPS,tx=-1.8,ty=-42.7,tz=3.3,dist=15.7,az=180,el=10,fov=49)
    c.move(225/FPS,48/FPS,dist=14.3,tz=3.1)
    d=S.bake(fps=FPS)
    d['r01']={'proof':'climax','source_in_frame':4188,
              'source_cuts':[4188,4252,4290,4312,4338,4380,4413],
              'wheel_center':[0,4.7,21.2], 'wheel_radius':3.2,
              'world_parameters':'estimated reconstruction; controlled mesh water and stylized effects'}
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
