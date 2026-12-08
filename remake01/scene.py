"""REMAKE01: source-grounded 14-shot, 546-frame timeline using author Bounce."""
import json, os, sys
from pathlib import Path
ENGINE=Path(os.environ.get('ENGINE_ROOT','engine')).resolve()/'bounce'
sys.path[:0]=[str(ENGINE/p) for p in ('core','moves','camera')]
import anim
import act as A
import sit as SI
import walk as W

DURATION=22.75
FPS=24

def build():
    S=anim.Scene('grandpa_refuses_death',duration=DURATION,set_name='grandpa_house')
    S.look='night'
    g=S.actor('grandpa',avatar='gary',x=.35,y=-1.65,yaw=0)
    m=S.actor('grandma',avatar='grandma',x=3.2,y=-11.7,yaw=0)
    r=S.actor('reaper',avatar='fogg',x=0,y=3.35,yaw=180)
    # Source opens at the doorway; no long establishing walk.
    g.key(0,{'arms.raise':4,'head.nod':-4});g.face(0,'neutral')
    r.key(0,{'rarm.swing':80,'rarm.twist':-7,'head.nod':3});r.face(0,'neutral')
    gm=SI.sit(m,-1.15,seat=dict(h=1.63,x=3.2,y=-11.7,yaw=0,box=False),scene=S,face='happy')
    SI.sit_idle(m,0,DURATION)
    # Native spring and face-first acting. Sustained poses between reactions.
    A.look(r,.42,turn=-6,nod=8)
    A.look(r,1.68,turn=3,nod=1)
    A.pose(g,2.82,{'rarm.swing':58,'rarm.twist':35,'head.nod':-6},dur=.16,face='worried')
    A.nod(g,3.4,deg=9)
    A.pose(g,3.85,'rest',dur=.15,face='neutral')
    A.look(r,4.25,turn=-9,nod=-3)
    A.pose(g,5.28,{'rarm.swing':65,'rarm.twist':38,'head.tilt':-8},dur=.18,face='shock')
    A.point(g,5.75,at_xy=(3.2,-11.7),hold=.85,face='smug',scene=S)
    # A short actual body turn makes the inside gesture legible.
    g.move(5.72,.22,{'root.yaw':-105});g.move(6.6,.24,{'root.yaw':0})
    A.look(m,6.75,turn=-9,nod=-3,body=0)
    m.face(6.75,'happy')
    m.move(7.15,.15,{'rarm.swing':132,'rarm.raise':14});m.move(7.65,.24,{'rarm.swing':34,'rarm.raise':16})
    A.pose(g,6.9,'rest',dur=.15,face='happy')
    A.look(r,8.68,turn=12,nod=7)
    A.look(g,9.78,turn=5,nod=-4)
    A.pose(g,10.03,{'rarm.swing':54,'rarm.raise':22,'head.tilt':8},dur=.19,face='grin')
    g.move(10.32,.19,{'root.yaw':-90})
    A.point(g,10.53,at_xy=(.75,-7.1),hold=.7,face='happy',scene=S)
    g.move(11.32,.20,{'root.yaw':0});A.pose(g,11.45,'rest',dur=.2,face='happy')
    A.look(r,11.80,turn=0,nod=14)
    A.pose(g,13.45,'hips',dur=.18,face='angry')
    A.look(g,14.35,turn=-2,nod=4)
    A.pose(r,15.3,{'larm.swing':95,'larm.raise':30,'rarm.swing':77,'torso.pitch':-10,'head.nod':-12},dur=.12,face='shock')
    A.look(r,15.95,turn=-8,nod=11)
    # Retreat from the porch, leaving the grandfather calm and inside the house.
    # Make a clear separate lane for the dog, then leave both safely behind the door.
    g.move(15.35,.65,{'root.x':-1.55,'root.y':-2.0})
    g.move(16.55,.40,{'root.x':-1.65,'root.y':-2.35})
    r.move(16.55,.30,{'root.y':5.0,'torso.pitch':-8})
    r.face(16.6,'terror')
    end=W.walk(r,17.04,1.4,11.5,scene=S,gait='scurry')
    W.release(r,end)
    A.look(r,19.1,turn=35,nod=-5)
    r.show(20.02,False)
    A.pose(g,19.55,{'rarm.swing':50,'rarm.raise':8},dur=.19,face='smug')
    A.pose(g,21.2,'rest',dur=.17,face='happy')
    # 14 motivated camera angles; native camera drift, no empty establishing shots.
    def cut(t,x,y,z,d,az,el,fov=48,rate=.18):
        c=S.cut(t,tx=x,ty=y,tz=z,dist=d,az=az,el=el,fov=fov)
        c.layer(anim.drift(t,dist=-rate,az=.48));return c
    cut(0,0,3.15,3.8,9.0,205,3,53,.16)        # clear right-side shoulder, Death beyond door
    cut(1.55,0,3.35,4.25,4.3,180,1,43,.15)    # Reaper hood and face
    cut(2.70,.35,-1.65,3.96,4.7,-23,2,47,.14)   # Grandpa front
    cut(4.15,0,3.35,4.32,4.0,180,1,41,.13)
    cut(5.30,.35,-1.65,3.75,5.0,-24,2,49,.16)
    cut(6.75,1.65,-8.8,2.65,5.9,-6,18,70,.10) # inside the room, dog foreground and Grandma behind
    cut(8.65,0,3.35,4.25,4.4,180,1,43,.14)
    cut(9.75,.35,-1.65,4.18,4.5,-19,2,42,.12)
    cut(11.60,.75,-6.2,1.65,5.0,-37,7,59,.08) # unobstructed low three-quarter dog reaction
    cut(13.45,.35,-1.65,4.2,4.5,-21,1,42,.11)
    cut(15.25,0,3.55,3.85,3.5,222,4,65,.08)  # outside threshold, clear Reaper reaction
    cut(17.00,0,1.8,5.1,22.0,-8,5,52,.14)   # porch and yard
    cut(19.60,0,3.0,4.9,22.6,-5,5,52,.10)
    cut(21.15,0,1.8,5.25,21.9,-5,5,52,.07)
    S.caption(0,DURATION,'WAIT FOR THE END...','title')
    # The author's post tool applies the flash over the frame, not an extra render.
    S.effect(20.0,'flash',color='#fff9ec',half=2.8,peak=1,frames=18)
    return S

if __name__=='__main__':
    bake=build().bake(FPS)
    assert len(bake['frames'])==546
    with open(sys.argv[1],'w',encoding='utf-8') as f: json.dump(bake,f,separators=(',',':'))
