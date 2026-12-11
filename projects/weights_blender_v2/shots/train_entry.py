"""Authored setup shots for the wagon challenge, source frames17712..18057.

The seven edit boundaries are conformed against source prev/current/next
frames. Interior animation timing is a reconstruction and remains visual-QA
pending. The source video is never read by this module.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector,Matrix
from assets import rig_helpers as H
from assets.characters import pose_hero
from assets.environment_helpers import empty
from shots import train_props as P
from shots.train_montage import aim,hide_rig,crowd_reaction,stand_straight

CUTS=[17712,17783,17828,17848,17864,17937,18058]

def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)

def build(coll,montage):
    # These props are independent of the hero's root and remain in world space.
    chalk=empty('Rail challenge chalk force diagram',coll)
    white=H.material('Chalk diagram white','#e8e3df')
    for side in (-1,1):
        x=2.7+side*.28;y=-2.2
        pts=[(x+.14*math.cos(k*math.tau/24),y+.27*math.sin(k*math.tau/24),.04) for k in range(24)]
        H.stroke('Chalk footprint outline',pts,white,chalk,.009,True)
        for yy in (-.08,.03,.13):
            H.stroke('Chalk sole tread',[(x-.11,y+yy,.045),(x+.11,y+yy+.01,.045)],white,chalk,.005)
    H.stroke('Chalk pulling force arrow',[(2.2,-2.2,.04),(1.9,-2.05,.04),(1.65,-2.25,.04),(1.4,-2.13,.04),(.95,-1.9,.04)],white,chalk,.009)
    H.stroke('Chalk pulling force arrowhead',[(1.14,-1.91,.04),(.95,-1.9,.04),(1.01,-2.10,.04)],white,chalk,.009)
    dust=empty('Weighted arrival ground dust',coll)
    for i in range(11):
        a=i*math.tau/11
        H.sphere('Arrival dust puff',(.36*math.cos(a),.24*math.sin(a),.03+.025*(i%3)),(.06,.035,.022),H.material('Arrival dust pale','#c1b4a2'),dust,0,16,8)
    landing=empty('Weighted shoe compression cracks',coll)
    ink=H.material('Landing ground crack ink','#3e3646')
    for i in range(12):
        a=i*math.tau/12
        H.stroke('Weighted shoe ground crack',[(.17*math.cos(a),.08*math.sin(a),.055),(.30*math.cos(a),.18*math.sin(a),.054),(.42*math.cos(a+.10),.25*math.sin(a+.10),.053)],ink,landing,.005)
    collar=empty('Harness collar during placement',coll)
    leather=H.material('Loose harness collar leather','#926545','#694b3f')
    H.stroke('Loose collar loop',[(.24*math.cos(k*math.tau/32),.02*math.sin(k*math.tau/32),.19*math.sin(k*math.tau/32)) for k in range(32)],leather,collar,.026,True)
    montage['roots'].extend([chalk,dust,landing,collar])
    return {'chalk':chalk,'dust':dust,'landing':landing,'collar':collar}

def hide_harness(hero):
    for obj in hero['objects']:
        if obj.name.startswith(('Harness shoulder','Harness rear','Harness chest','Chest buckle','Buckle dark')):obj.hide_render=True

def evaluate(ctx,f):
    hero=ctx['hero'];m=ctx['montage'];cam=ctx['camera'];train=ctx['train'];e=ctx['entry']
    H.set_visible(ctx['root'],True);H.set_visible(ctx['reaction_set'],False)
    H.set_visible(ctx['field'],False);H.set_visible(ctx['school'],False)
    hide_rig(ctx['giant']);train.location.y=0
    ctx['crowd'].scale.x=1
    pose_hero(hero,dict(root=(0,0,.10),mouth='closed',left_hand=(.275,-.01,.732),right_hand=(-.275,-.01,.732)))
    stand_straight(hero)
    if f<17871:hide_harness(hero)
    if f<17848:
        for link in ctx['chain']:H.set_visible(link,False)
    if f<17783:
        # In the arrival insert the boy stands on the gravel beside the
        # first carriage. The camera must not look through a foreground rail.
        ctx['railway'].location.x=1.25;train.location.x=1.25
        ctx['crowd'].scale.x=-1
        H.set_visible(m['landscape'],True)
        m['board']['root'].location=(-14,28,4.6);H.set_visible(m['board']['root'],True);P.counter(m['board'],0)
        # A short weighted foot plant precedes the camera's rise to the face.
        lift=.10*math.sin(math.pi*max(0,min(1,(f-17717)/14)))
        if 17717<=f<=17731:
            pose_hero(hero,dict(root=(0,-.16*smooth((f-17717)/14),.10),mouth='closed',left_foot=(.13,-.10,lift),right_foot=(-.13,0,0),left_hand=(.275,-.01,.732),right_hand=(-.275,-.01,.732)))
        t=smooth((f-17730)/48)
        hero['head_control'].rotation_euler.z=.35
        aim(cam,(1.4,-3.1,.75+.94*t),(-.08,0,.45+1.35*t),54+2*t)
        if f>=17730:H.set_visible(e['landing'],True)
        if 17729<=f<17743:
            H.set_visible(e['dust'],True);u=(f-17729)/14;e['dust'].scale=(1+u*3,1+u*3,1-u*.8)
    elif f<17828:
        # The moving side camera reveals the hero at the end of the wagons.
        u=(f-17783)/44
        y=3.3-3.4*u+.18*math.sin(u*math.pi*2)
        aim(cam,(7.3,y,1.75),(0,y,1.75),40)
    elif f<17848:
        for obj in hero['objects']:obj.hide_render=True
        H.set_visible(train,False);crowd_reaction(ctx,f)
    elif f<17864:
        aim(cam,(10,1.3,2.05),(0,1.3,1.75),34)
    elif f<17937:
        u=smooth((f-17898)/38)
        # The official places the collar, releases it, and steps aside before
        # the continuous overhead dolly. His hand target is tied to the collar.
        close=smooth((f-17864)/12);retreat=smooth((f-17883)/16)
        root=(.55+.75*retreat,.30,.10)
        z=1.72-.56*close
        transform=Matrix.Translation(Vector(root))@Matrix.Rotation(-.38,4,'Z')@Matrix.Scale(.92,4)
        inv=transform.inverted()
        left=inv@Vector((.24,-.12,z));right=inv@Vector((-.24,-.12,z))
        left=left.lerp(Vector((.08,-.20,1.27)),retreat)
        right=right.lerp(Vector((-.10,-.20,1.27)),retreat)
        P.pose_official(m['official'],dict(root=root,scale=.92,yaw=-.38,left_hand=tuple(left),right_hand=tuple(right),costume='red'))
        if f<17878:
            H.set_visible(e['collar'],True);e['collar'].location=(0,-.12,z);e['collar'].rotation_euler.x=.25*(1-close)
        H.set_visible(m['official']['tablet'],False)
        for obj in m['official']['green_cap']:obj.hide_render=True
        for obj in m['official']['red_cap']:obj.hide_render=False
        camloc=Vector((4.5,-4.0,2.4)).lerp(Vector((10,-11,10.5)),u)
        target=Vector((0,.4,1.4)).lerp(Vector((0,7,.6)),u)
        aim(cam,camloc,target,46-14*u)
    elif f<18058:
        H.set_visible(e['landing'],True)
        t=smooth((f-17990)/58)
        camloc=Vector((.8,-2.8,.52)).lerp(Vector((4.2,-5.7,3.2)),t)
        target=Vector((0,0,.50)).lerp(Vector((.8,-.4,.7)),t)
        aim(cam,camloc,target,48-12*t)
        if f>=18018:
            H.set_visible(e['chalk'],True)
            e['chalk'].scale=(1,1,1)
    else:raise ValueError('Unimplemented train entry frame')

