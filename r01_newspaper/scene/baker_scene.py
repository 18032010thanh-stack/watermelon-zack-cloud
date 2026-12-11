"""R01 bakery proof: 192 new native animation frames, reference source639:831.

Cuts/observed action anchors come from reference/PROOF_SHOTS.json. World paths,
lenses and interpolation are reconstruction choices. No reference pixels, audio,
caption or default phone prop are inserted by this scene.
"""
from pathlib import Path
import math
import os
import sys

_R01 = Path(__file__).resolve().parents[3]
_AUTHOR = Path(os.environ.get('R01_AUTHOR_ROOT', str(_R01/'author/town-story-engine-main')))
for _part in ('core', 'moves', 'camera'):
    _p = str(_AUTHOR/'bounce'/_part)
    if _p not in sys.path:
        sys.path.insert(0, _p)
import anim
import act as A
import walk as W
import fall as FALL
import shots as C

FPS = 30
DURATION = 192/FPS
CUTS = (0,30,54,88,114,171)
TIER_DIMENSIONS = {
    'bottom': {'radius':1.55, 'height':.95},
    'middle': {'radius':1.15, 'height':.80},
    'top': {'radius':.72, 'height':.65},
}


def _mix(a,b,u):
    u=max(0.0,min(1.0,u))
    return tuple(x+(y-x)*u for x,y in zip(a,b))


def _smooth(u):
    u=max(0.0,min(1.0,u)); return u*u*(3-2*u)


def _matrix_euler_degrees(m):
    """XYZ Euler for a world matrix (=Rz*Ry*Rx), matching renderer XYZ."""
    y=math.asin(max(-1.0,min(1.0,-m[2][0])))
    if abs(math.cos(y))>1e-7:
        x=math.atan2(m[2][1],m[2][2]);z=math.atan2(m[1][0],m[0][0])
    else:
        x=math.atan2(-m[1][2],m[1][1]);z=0.0
    return tuple(math.degrees(q) for q in (x,y,z))


def _head_top_world(actor,t):
    w=actor.world(t)
    tr=anim.euler_matrix(w['eul']['Torso'])
    hr=anim.joint_matrix('Head',w['eul']['Head'])
    yr=anim.euler_matrix((0.0,0.0,w['yaw']))
    local=anim.mat_vec(hr,(0.0,0.0,1.28))
    local=(local[0],local[1],local[2]+1.0)  # head pivot in torso space
    pt=anim.mat_vec(tr,local)
    pt=(pt[0],pt[1],pt[2]+anim.TORSO_H)
    pt=anim.mat_vec(yr,pt)
    pos=tuple(w['loc'][k]+pt[k] for k in range(3))
    mat=anim.mat_mul(yr,anim.mat_mul(tr,hr))
    return pos,_matrix_euler_degrees(mat)


def _held_cake_base(actor,t,base_z_above_feet=1.4):
    p=actor.sample(t); w=actor.world(t);f=actor.forward(t)
    if actor.name=='baker':
        base_z_above_feet=.55
    # Hands grip the side of the cake; its bottom is below hand height.
    return (w['loc'][0]+1.65*f[0],w['loc'][1]+1.65*f[1],
            p['root.z']+base_z_above_feet)


class _BakerScene(anim.Scene):
    def bake(self,fps=30):
        data=super().bake(fps=fps)
        baker=next(a for a in self.actors if a.name=='baker')
        courier=next(a for a in self.actors if a.name=='courier')
        tier_offsets={'bottom':0.0,'middle':.95,'top':1.75}
        split=2.02;contact=2.60
        release_base=_held_cake_base(baker,split)
        landing={
            'bottom':((-4.4,5.3,1.55),(-90.0,0.0,14.0)),
            'middle':((4.1,4.6,1.15),(-90.0,8.0,-22.0)),
        }
        cake_frames=[]
        for i in range(len(data['frames'])):
            t=i/fps
            if t<.40:
                base=_held_cake_base(courier,t)
                stage='courier_carry'
            elif t<.73:
                base=_mix(_held_cake_base(courier,.40),(0.0,-4.9,3.2),_smooth((t-.4)/.33))
                stage='courier_places'
            elif t<1.0:
                base=(0.0,-4.9,3.2);stage='placed_on_landing'
            elif t<1.48:
                base=(0.0,-3.35,3.2);stage='baker_notices_cake'
            elif t<1.66:
                base=_mix((0.0,-3.35,3.2),_held_cake_base(baker,1.66),_smooth((t-1.48)/.18))
                stage='baker_lifts'
            elif t<split:
                base=_held_cake_base(baker,t);stage='baker_carry'
            else:
                base=release_base;stage='separated_air' if t<contact else 'aftermath'
            tiers=[]
            for name in ('bottom','middle','top'):
                if t<split:
                    pos=(base[0],base[1],base[2]+tier_offsets[name]);rot=(0.0,0.0,0.0)
                else:
                    initial=(release_base[0],release_base[1],release_base[2]+tier_offsets[name])
                    if name=='top':
                        end,rotend=_head_top_world(baker,contact if t<contact else t)
                        rotend=(rotend[0]+12,rotend[1]-9,rotend[2]+13)
                    else:
                        end,rotend=landing[name]
                    if t<contact:
                        u=(t-split)/(contact-split)
                        pos=_mix(initial,end,u)
                        h={'bottom':.55,'middle':1.05,'top':1.4}[name]
                        pos=(pos[0],pos[1],pos[2]+h*math.sin(math.pi*u))
                        rot=_mix((0.0,0.0,0.0),rotend,u)
                    else:
                        pos,rot=end,rotend
                entry={'id':name,'visible':True,'loc':[round(v,5) for v in pos],
                       'rot_deg':[round(v,5) for v in rot]}
                if name=='top' and t>=contact:
                    entry.update(attach_actor='baker',attach_joint='Head',attach_local=False,
                                 attachment_note='loc/rot_deg already evaluated in WORLD space; do not transform twice')
                tiers.append(entry)
            cake_frames.append({'frame':i,'t':round(t,6),'stage':stage,'tiers':tiers})
        data['r01']={
            'proof':'baker','source_in_frame':639,'source_cuts':[639+c for c in CUTS],
            'world_parameters':'estimated reconstruction from observed framing and action anchors',
            'cake_tier_dimensions':TIER_DIMENSIONS,'cake_origin':'centre of bottom face of each tier',
            'cake_rotation_order':'XYZ; degrees in world space','cake_frames':cake_frames,
            'disable_default_props':True,'subtitles':False,
            'set_notes':{
                'house_front_y':-6,'landing':[0,-5,3.2],'stairs_to':[0,3,0],
                'hero_mark':[3,6.5,0],'baker_ground_mark':[-.5,5.7,0],
                'first_shot_view':'camera looks outward from house/porch; hide obstructing facade/backwall in frames0:30 if needed',
            },
            'estimated_action_events':[
                {'frame':12,'name':'courier_lower_cake'}, {'frame':22,'name':'cake_set_down'},
                {'frame':30,'name':'cut_baker'}, {'frame':39,'name':'front_camera_punch'},
                {'frame':50,'name':'baker_alarm'}, {'frame':54,'name':'cut_wide_stairs'},
                {'frame':62,'name':'cake_tiers_release'}, {'frame':77,'name':'body_impact'},
                {'frame':78,'name':'cake_top_on_beret'}, {'frame':109,'name':'baker_lift_head'},
                {'frame':114,'name':'hero_two_shot'}, {'frame':171,'name':'hero_close_reaction'},
            ],
        }
        return data


def build():
    S=_BakerScene('r01_baker',duration=DURATION,set_name='r01_baker')
    S.look='day';S.skybox=True
    courier=S.actor('courier',avatar='principal',x=2.8,y=-4.0,yaw=90)
    baker=S.actor('baker',avatar='lunchlady',x=0,y=-5,yaw=0)
    hero=S.actor('hero',avatar='principal',x=3,y=6.5,yaw=0)
    for a in S.actors:
        a.held=[]
    courier.key(0,{'root.z':2.8,'arms.swing':80,'arms.raise':-3,'arms.twist':8,'head.nod':6})
    courier.face(0,'neutral')
    arrival=W.walk(courier,0,1.8,-4.0,gait='carry',stop_at_end=False)
    courier.key(arrival,{'root.z':2.8})
    A.pose(courier,.40,{'torso.pitch':26,'head.nod':18,'arms.swing':52,'arms.raise':-3},dur=.16,dip=False)
    A.pose(courier,.73,{'torso.pitch':0,'head.nod':0,'larm.swing':0,'rarm.swing':90,'rarm.raise':4},dur=.12,dip=False)
    courier.show(1.0,False)

    baker.show(0,False);baker.show(1.0,True)
    baker.key(0,{'root.z':3.2,'head.nod':10,'arms.raise':3})
    baker.face(1.0,'sleep')
    A.pose(baker,1.14,{'torso.pitch':2,'head.nod':9,'arms.swing':9,'arms.raise':12,'arms.twist':0},dur=.15,dip=False)
    A.pose(baker,1.50,{'arms.swing':60,'arms.raise':-5,'arms.twist':7,'torso.pitch':0,'head.nod':0},dur=.15,dip=False)
    baker.face(1.67,'shock')
    baker.key(1.8,{'torso.pitch':10,'head.nod':-4,'arms.swing':60,'arms.raise':-4,'legs.swing':8})
    A.pose(baker,1.94,'both_arms_up',dur=.12,dip=False)
    baker.key(2.20,{'torso.pitch':19,'lleg.swing':24,'rleg.swing':-18,'torso.roll':-9})
    # Native fall supplies impact/rebound/limb flop. A separate root path supplies the stair travel.
    FALL.trip_fall(baker,2.21,scene=None)
    baker.key(2.21,{'root.pivot':0.0})
    # Native set_pivot inserted an old door-position hold at 2.2099.
    # This explicit world path overrides that hold as well as the pivot.
    for channel in ('root.x','root.y'):
        baker.ch[channel].keys=[k for k in baker.ch[channel].keys if abs(k[0]-(2.21-1e-4))>1e-6]
    FALL.rigid(baker,1.80,DURATION+.1)
    for t,x,y,z in [(1.0,0,-5,3.2),(1.80,0,-4.75,3.2),(1.96,0,-3.9,3.10),
                     (2.20,-.12,-1.6,2.45),(2.40,-.35,1.25,.86),(77/30,-.5,5.7,0.0)]:
        baker.key(t,{'root.x':x,'root.y':y,'root.z':z,'root.ground':1.0},ease='linear')
    baker.key(2.80,{'torso.roll':0,'torso.twist':0})
    baker.face(2.34,'pain');baker.face(2.72,'pain')
    # The native airborne topple reaches its pose before physical ground contact.
    for event in baker.events:
        if event.get('name')=='impact':event['t']=77/30
    baker.move(2.95,.18,{'torso.pitch':80,'head.nod':-40,'head.tilt':-8,
                          'larm.raise':103,'rarm.raise':101,'legs.swing':-12},ease='out')
    baker.move(3.62,.35,{'torso.pitch':69,'head.nod':-50,'head.tilt':-7,
                         'lleg.swing':-21,'rleg.swing':-21,'larm.raise':101,'rarm.raise':98,
                         'larm.swing':10,'rarm.swing':8},ease='out')
    baker.face(3.97,'worried')
    baker.move(4.35,.18,{'head.turn':18,'head.tilt':0},ease='smooth')
    baker.move(5.05,.24,{'head.turn':4,'head.nod':-29},ease='smooth')

    hero.show(0,False);hero.show(114/30,True)
    hero.key(0,{'arms.raise':3,'head.turn':22})
    hero.face(114/30,'shock')
    A.pose(hero,4.18,{'head.turn':30,'rarm.swing':102,'rarm.twist':36,'larm.swing':4,'head.tilt':6},dur=.10,dip=False)
    hero.face(4.55,'talk')
    A.pose(hero,4.69,{'head.turn':0,'rarm.swing':118,'rarm.raise':-24,'rarm.twist':-14,
                       'larm.swing':24,'larm.raise':26,'torso.twist':-5,'head.tilt':-6},dur=.10,dip=False)
    hero.face(5.15,'smug')
    A.pose(hero,5.33,{'rarm.swing':88,'rarm.raise':28,'larm.swing':92,'larm.raise':23,
                       'head.turn':0,'head.nod':-4,'torso.twist':0},dur=.10,dip=False)
    hero.face(6.22,'neutral')
    A.pose(hero,6.20,'rest',dur=.12,dip=False)

    # Six observed setups. Native frame sizing and beat helpers, no EP01-style fixed-target drift substitute.
    C.shot(S,0,courier,size=.55,height='chest',az=146,world_az=True,el=13,
           fov=55,top_y=.23,move='push',amount=.06,drift=.04,pose_t=.30,follow=True)
    front=C.shot(S,1.0,baker,size=.68,height='chest',az=0,world_az=True,el=3,
                 fov=50,top_y=.20,move='hold',drift=0,pose_t=1.05)
    C.punch(front,1.27,amount=.08,frames=4,dolly=.03,anchor=(.5,.40))
    stair_box={'pos':(0,-1.0,0),'size':(6.2,8.0,8.9)}
    fallcam=C.shot(S,54/30,[baker,stair_box],size='group',height='ground',az=0,world_az=True,
                   el=-14,fov=50,width=.94,move='hold',drift=0)
    fallcam.key(1.80,dist=fallcam.ch['dist'].sample(1.80)*1.25,sy=-.18)
    fallcam.move(2.00,.47,tx=-.2,ty=2.0,tz=3.0,dist=20.0,az=-12,el=9,roll=-4,sy=0)
    fallcam.move(2.47,.16,tx=-.4,ty=5.3,tz=1.5,dist=17.8,az=-14,el=12,roll=0,sy=0)
    C.shake(fallcam,2.12,2.57,amp=.014,vamp=.011,seed=17)
    aftermath=S.cut(88/30,tx=-.5,ty=7.2,tz=1.5,dist=12.5,az=-24,el=24,fov=50)
    aftermath.move(88/30,25/30,dist=11.9,az=-20,tz=1.6)
    C.shot(S,114/30,[hero,baker],size=.62,height='chest',az=0,world_az=True,el=6,fov=48,
           width=.98,move='push',amount=.045,drift=.035,pose_t=4.05)
    C.shot(S,171/30,hero,size=.88,height='chest',az=0,world_az=True,el=3,fov=50,
           top_y=.21,move='push',amount=.04,drift=.035,pose_t=5.75)
    return S


if __name__=='__main__':
    import json
    target=Path(__file__).with_name('baker_native_preview_bake.json')
    d=build().bake(FPS)
    target.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
    print(json.dumps({'path':str(target),'frames':len(d['frames']),'cuts':[round(t*FPS) for t,_ in build().cuts],
                      'actors':d['actors'],'cake_frames':len(d['r01']['cake_frames'])}))
