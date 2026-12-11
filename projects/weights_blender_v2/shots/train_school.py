"""Academy pull-back and source time-passage shot F18725..18903.

The camera transition is continuous until the observed cut at F18767.
Weather/student phase windows are reconstructed from six-frame source
samples; phase-interior poses are candidates pending full motion comparison.
"""
from __future__ import annotations
import math,random
import bpy
from mathutils import Vector
from assets import rig_helpers as H
from assets.environment_helpers import Batch,Lines,material,empty,collection
from assets.environments import _sky
from assets.characters import bake_pose,finalize_bake
from assets.bake_helpers import keyframe_samples
from shots import train_school_results,train_results_props,train_props as P

SUPPORTED_RANGES=((18725,18904),)
def ease(v):v=max(0,min(1,v));return v*v*(3-2*v)
def aim(cam,loc,target,lens):
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens

def umbrella(coll,index):
    root=empty('Time passage umbrella '+str(index),coll)
    colors=('#86394e','#344d79','#658d66','#c8b477','#426d87');mat=material('Umbrella fabric '+str(index),colors[index])
    rib=material('Umbrella dark ribs','#303244');b=Batch('Native umbrella canopy '+str(index),coll,root);lines=Lines('Umbrella canopy ribs '+str(index),coll,root)
    for i in range(24):
        a=i*math.tau/24;c=(i+1)*math.tau/24
        for k in range(4):
            r=.58*k/4;s=.58*(k+1)/4
            b.poly([(q*math.cos(t),q*math.sin(t),.27*(1-(q/.58)**2)) for q,t in ((r,a),(r,c),(s,c),(s,a))],mat)
    for i in range(8):
        a=i*math.tau/8;lines.add([(r*math.cos(a),r*math.sin(a),.27*(1-(r/.58)**2)+.006) for r in (0,.14,.29,.44,.58)],rib,.005)
    b.cylinder((0,0,-.8),(0,0,.31),.012,rib,8);b.finish();lines.finish();return root

def opacity_materials(rig,index):
    mapped={};inputs=[]
    for obj in rig['objects']:
        if obj.type not in ('MESH','CURVE','FONT'):continue
        for slot in obj.material_slots:
            original=slot.material
            if original is None or not original.use_nodes:continue
            if original.name not in mapped:
                mat=original.copy();mat.name='Time student '+str(index)+' '+original.name
                n=mat.node_tree.nodes;l=mat.node_tree.links
                output=next(x for x in n if x.bl_idname=='ShaderNodeOutputMaterial')
                if not output.inputs['Surface'].links:continue
                source=output.inputs['Surface'].links[0].from_socket
                blend=n.new('ShaderNodeMixShader');clear=n.new('ShaderNodeBsdfTransparent')
                l.new(clear.outputs[0],blend.inputs[1]);l.new(source,blend.inputs[2]);l.new(blend.outputs[0],output.inputs['Surface'])
                blend.inputs[0].default_value=1.;inputs.append(blend.inputs[0]);mapped[original.name]=mat
            slot.material=mapped[original.name]
    return inputs

def build_scene():
    coll=collection('TRAIN_SCHOOL_RESULTS');scene_root=empty('Academy time-passage scene',coll)
    students=[];alpha=[]
    looks=[('#d9bd63','#a57453','#55606c'),('#ede4d2','#d0a582','#526b65'),('#7b9a65','#d9b399','#a6a68e'),('#5e8ca0','#c6a18b','#696e8a'),('#b85f58','#b99479','#556270')]
    for i,(shirt,skin,pants) in enumerate(looks):
        rig=P.spectator('Academy passing student '+str(i),shirt,skin,pants,skirt=i==3)
        students.append(rig);alpha.append(opacity_materials(rig,i))
    env=train_school_results.build(coll);env['root'].parent=scene_root
    board=P.ranking(coll);panel=train_results_props.plaque(coll)
    board.location=(0,-.25,4.55);board.scale=(1.02,1.02,.86)
    panel.location=(0,-.12,6.65);panel.scale=(.18,)*3
    # This assembly is a miniature of the full-scale insert. Keep the
    # illuminance of its attached light invariant under the .18 scale.
    for obj in panel.children_recursive:
        if obj.type=='LIGHT':obj.data.energy*=.18**2
    umbrellas=[umbrella(coll,i) for i in range(5)]
    rain=empty('Time passage rain streaks',coll);snow=empty('Time passage drifting snow',coll)
    rng=random.Random(18767)
    for root,kind in ((rain,'rain'),(snow,'snow')):
        b=Batch('School weather '+kind,coll,root)
        for i in range(100):
            x=rng.uniform(-8,8);y=rng.uniform(-7,1);z=rng.uniform(0,7)
            if kind=='rain':b.cylinder((x,y,z),(x-.025,y,z-.28),.004,material('School rain pale','#a3afc5'),5)
            else:b.ellipsoid((x,y,z),(.018,.012,.022),[material('School snow pale','#d8dce3')],6,3)
        b.finish()
    _sky(coll,scene_root,('#82b5d6','#348ac4'))
    cam=bpy.data.objects.new('Academy source front camera',bpy.data.cameras.new('Academy source front camera'));coll.objects.link(cam)
    cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.01;cam.data.clip_end=1000
    roots=[env['root'],board,panel,*umbrellas,rain,snow]
    objects=[cam,*[o for root in roots for o in [root,*root.children_recursive]]]
    rig={'objects':objects,'deform_meshes':[],'pose_cache':{}}
    color_controls=[];seen=set()
    for obj in [env['root'],*env['root'].children_recursive]:
        if obj.type not in ('MESH','CURVE','FONT'):continue
        for mat in obj.data.materials:
            if mat.name in seen:continue
            seen.add(mat.name)
            for node in mat.node_tree.nodes:
                if node.bl_idname=='ShaderNodeEmission' and not node.inputs['Color'].is_linked:
                    inp=node.inputs['Color'];color_controls.append((inp,tuple(inp.default_value)))
    ctx={'camera':cam,'env':env,'board':board,'plaque':panel,'plaque_hidden':[o for o in panel.children_recursive if o.hide_render],
         'students':students,'alpha':alpha,'umbrellas':umbrellas,'rain':rain,'snow':snow,'props_rig':rig,
         'color_controls':color_controls,'cache':{},'supported_ranges':SUPPORTED_RANGES}
    evaluate(ctx,18725);return ctx

def evaluate(ctx,source_frame):
    f=int(source_frame)
    if not 18725<=f<18904:raise ValueError('Outside academy result range')
    cam=ctx['camera'];H.set_visible(ctx['env']['root'],True)
    for r in (ctx['board'],ctx['plaque']):H.set_visible(r,True)
    for obj in ctx['plaque_hidden']:obj.hide_render=True
    for root in [*ctx['umbrellas'],ctx['rain'],ctx['snow']]:H.set_visible(root,False)
    for rig in ctx['students']:
        for obj in rig['objects']:obj.hide_render=True
    for values in ctx['alpha']:
        for inp in values:inp.default_value=0
    for inp,base in ctx['color_controls']:inp.default_value=base
    cam.data.dof.use_dof=False
    if f<18767:
        ctx['env']['root'].scale.z=.85
        ctx['board'].location.z=4.55*.85;ctx['board'].scale.z=.86*.85
        ctx['plaque'].location.z=6.65*.85;ctx['plaque'].scale.z=.18*.85
        u=ease((f-18725)/25);distance=math.exp(math.log(1.04)+(math.log(46)-math.log(1.04))*u)
        z=(6.59*.85)*(1-u)+3.0*u
        aim(cam,(0,-distance,z+.10*u),(0,0,z),50-8*u)
    else:
        ctx['env']['root'].scale.z=1
        ctx['board'].location.z=4.55;ctx['board'].scale.z=.86
        ctx['plaque'].location.z=6.65;ctx['plaque'].scale.z=.18
        H.set_visible(ctx['env']['field'],False)
        H.set_visible(ctx['env']['wide_crowd'],False)
        aim(cam,(1.45,-8.9,1.35),(0,0,.40),42)
        if 18804<=f<18892:
            phase=0 if f<18824 else 1 if f<18842 else 2 if f<18860 else 3
            start=(18804,18824,18842,18860)[phase];t=f-start
            for i,rig in enumerate(ctx['students']):
                q=(t-i*3)%25;opacity=min(ease(q/3),ease((24-q)/3))
                x=(-2.0,-.9,.05,1.1,2.0)[(i+phase)%5];y=.8-.15*q
                z=min(0,(y+.35)/.32*.055)
                angle=q*math.tau/14+i
                swing=.30*math.sin(angle)
                pose=dict(root=(x,y,z),yaw=.06*math.sin(i),scale=.91 if i==3 else 1,
                          left_foot=(.13,swing,max(0,.08*math.cos(angle))),right_foot=(-.13,-swing,max(0,-.08*math.cos(angle))),
                          left_hand=(.20,-.06-swing*.4,1.02),right_hand=(-.20,-.06+swing*.4,1.02))
                if phase==1:pose.update(right_hand=(-.08,-.19,1.51))
                P.pose_spectator(rig,pose)
                for inp in ctx['alpha'][i]:inp.default_value=opacity
                if phase==1 and opacity>.35:
                    canopy=ctx['umbrellas'][i];H.set_visible(canopy,True);canopy.location=(x-.08,y-.05,z+2.10)
            if phase==0:
                for inp,base in ctx['color_controls']:
                    grey=sum(base[:3])/3;inp.default_value=tuple((base[k]*.72+grey*.28)*(1.,.91,.75)[k] for k in range(3))+(1,)
            elif phase in (1,2):
                for inp,base in ctx['color_controls']:inp.default_value=tuple(base[k]*(.79,.84,.95)[k] for k in range(3))+(1,)
            if phase==1:
                H.set_visible(ctx['rain'],True);ctx['rain'].location.z=-(t*.24)%1.5-1.5
            if phase==2:
                H.set_visible(ctx['snow'],True);ctx['snow'].location=(.1*math.sin(t*.15),0,-(t*.06)%1-1)
    bpy.context.view_layer.update()
    return {'frame':f,'visual_approved':False,'time_passage_phases':'coarse source-sampled candidates; full movement comparison pending'}

def bake(ctx,blender_frame):
    for rig in ctx['students']:bake_pose(rig,blender_frame)
    bake_pose(ctx['props_rig'],blender_frame)
    ctx['cache'][blender_frame]={'lens':ctx['camera'].data.lens,
        'alpha':[[inp.default_value for inp in group] for group in ctx['alpha']],
        'color':[tuple(inp.default_value) for inp,base in ctx['color_controls']]}

def finalize(ctx):
    for rig in ctx['students']:finalize_bake(rig)
    finalize_bake(ctx['props_rig']);states=ctx['cache']
    keyframe_samples(ctx['camera'].data,'lens',[(f,s['lens']) for f,s in states.items()])
    for i,group in enumerate(ctx['alpha']):
        for j,inp in enumerate(group):keyframe_samples(inp,'default_value',[(f,s['alpha'][i][j]) for f,s in states.items()])
    for j,(inp,base) in enumerate(ctx['color_controls']):keyframe_samples(inp,'default_value',[(f,s['color'][j]) for f,s in states.items()])

