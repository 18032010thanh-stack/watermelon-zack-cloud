"""Ground-fixed splash/ripple geometry, evaluated by absolute source frame."""
from __future__ import annotations
import math
import random
import bpy
from mathutils import Vector
from assets import rig_helpers as H


def build(root_fn):
    root=H.empty('Walk water effects')
    pale=H.material('Splash cool white','#d8e2e6')
    shade=H.material('Splash blue-grey','#9eb5bd')
    events=[]
    rng=random.Random(903975)
    for side in ('left','right'):
        for lag in (0,1):
            group=H.empty('Splash '+side+' '+str(lag),root)
            rings=[]
            for j in range(2):
                pts=[(math.cos(i*math.tau/48),math.sin(i*math.tau/48),.035+j*.001) for i in range(48)]
                rings.append(H.stroke('Water contact ring',pts,pale,group,.004,True))
            drops=[]
            for j in range(12):
                theta=math.tau*j/12+rng.uniform(-.15,.15)
                speed=rng.uniform(.45,.9)
                obj=H.sphere('White water droplet',(0,0,0),(.016,.012,.023),pale,group,.002,12,8)
                drops.append((obj,theta,speed,rng.uniform(.65,1.1)))
            # A scalloped 3D crown makes the early contact readable at 1080p.
            n=40;verts=[]
            for radius,z in ((.16,.025),(.21,.15)):
                for j in range(n):
                    theta=math.tau*j/n
                    zz=z if z<.1 else z*(.45+.55*(.5+.5*math.cos(theta*8)))
                    verts.append((radius*math.cos(theta),radius*math.sin(theta),zz))
            faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
            crown=H.mesh_object('Impact splash crown',verts,faces,shade,group)
            events.append(dict(side=side,lag=lag,root=group,rings=rings,drops=drops,crown=crown))
    return dict(root=root,events=events,root_fn=root_fn)


def evaluate(ctx,frame):
    for event in ctx['events']:
        offset=10 if event['side']=='left' else 0
        contact=900+offset+math.floor((frame-900-offset)/20)*20-20*event['lag']
        age=(frame-contact)/30
        group=event['root']
        position=Vector(ctx['root_fn'](contact))+Vector((.135 if event['side']=='left' else -.135,-.33,0))
        group.location=position
        alive=0<=age<.8
        H.set_visible(group,alive)
        if not alive:continue
        for j,ring in enumerate(event['rings']):
            r=.10+age*(1.0+j*.22)
            ring.scale=(r,r,1)
            ring.data.bevel_depth=max(.001,.005*(1-age/.8))
        event['crown'].scale=(1+age*2.8,1+age*2.8,max(0,1-age/.20))
        event['crown'].hide_render=age>.20
        for obj,theta,speed,vertical in event['drops']:
            z=.055+vertical*age-2.9*age*age
            obj.hide_render=z<.027 or age>.42
            obj.location=(math.cos(theta)*speed*age,math.sin(theta)*speed*age,z)
            obj.rotation_euler=(.2*math.cos(theta),.55*math.sin(theta),theta)


def bake(ctx,frame):
    for obj in [ctx['root'],*ctx['root'].children_recursive]:
        for field in ('location','rotation_euler','scale','hide_render','hide_viewport'):
            obj.keyframe_insert(data_path=field,frame=frame)
        if obj.type=='CURVE':obj.data.keyframe_insert(data_path='bevel_depth',frame=frame)
