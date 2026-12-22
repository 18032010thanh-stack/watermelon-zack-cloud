"""Blender callback bridge to V8. Episode-specific modifications opt in, never mutate source."""
from __future__ import annotations
import json, math, os
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import full_sets as V8
import r01_sets as R
import lighting_v8


def build(name,scene,look,data):
 options=data['master_runtime']
 requested=options.get('lighting')
 original=lighting_v8.profile_for
 if requested is not None:
  if requested not in lighting_v8.PROFILES:raise ValueError('Unknown V8 light profile '+requested)
  lighting_v8.profile_for=lambda *args,**kw:requested
 try:result=V8.build(name,scene,look,data)
 finally:lighting_v8.profile_for=original
 # New scenes can request rain independently of R01 action-specific story names.
 if scene.get('r01_v8_light_profile')=='rain':
  for ob in scene.objects:
   if ob.type=='MESH' and ob.name.startswith(('street_road','long_street_road')):
    for mat in ob.data.materials:
     if mat and mat.use_nodes:
      node=mat.node_tree.nodes.get('Principled BSDF')
      if node:node.inputs['Roughness'].default_value=.32
 if data['r01']['set_variant']=='corridor' and not options.get('corridor_desk'):
  desk=R.STATE['set_handles'].pop('corridor_desk',None)
  R.STATE['set_handles'].pop('hero_desk',None)
  if desk is not None:R.hide_tree(desk,True)
 return result

def style_actor(rig,name,data):return V8.style_actor(rig,name,data)
def setup_props(rigs,data):
 V8.setup_props(rigs,data)
 if data['master_runtime'].get('bitmap_fx'):
  import fx_particles_v7 as FX
  R.STATE['master_bitmap_fx']=[(spec,FX.create_particle(R,spec['kind'],(0,0,0),(spec['size'],)*3)) for spec in data['master_runtime']['bitmap_fx']]
def update(scene,rigs,data):
 V8.update(scene,rigs,data)
 # Applied state is sampled in actual Blender matrices, not only the input bake.
 bpy.context.view_layer.update()
 i=max(0,min(len(data['frames'])-1,scene.frame_current-1))
 t=i/data['fps'];fxrows={}
 if R.STATE.get('master_bitmap_fx'):
  import fx_particles_v7 as FX
  for spec,obj in R.STATE['master_bitmap_fx']:
   active=spec['start']<=t<spec['end'];source=R.STATE['props'][spec['prop']]
   obj.hide_render=not active or source.hide_render
   u=max(0,min(1,(t-spec['start'])/(spec['end']-spec['start'])))
   obj.location=source.matrix_world.translation+Vector(spec['offset'])+Vector((0,0,u*spec['rise']))
   k=spec['size']*(.6+.4*u);obj.scale=(k,k,k)
   obj.rotation_euler=(scene.camera.matrix_world.translation-obj.location).to_track_quat('Z','Y').to_euler()
   fxrows[spec['id']]={'visible':not obj.hide_render,'origin':list(obj.location),'kind':spec['kind'],'shadow':bool(obj.visible_shadow),'texture':obj.get('r01_fx_bitmap')}
  FX.update(R,t)
 rows={}
 for name in data['master_runtime'].get('subjects',[]):
  if name not in rigs:raise ValueError('Unknown camera subject '+name)
  head=rigs[name]['parts']['Head'];co=world_to_camera_view(scene,scene.camera,head.matrix_world.translation)
  rows[name]={'head_ndc':[float(x) for x in co],'head_in_frame':bool(0<co.x<1 and 0<co.y<1 and co.z>0)}
 props={}
 for st in data['r01']['prop_frames'][i]['props']:
  obj=R.STATE['props'][st['id']];props[st['id']]={'origin':list(obj.matrix_world.translation),'visible':not obj.hide_render,'mode':st['mode']}
  if st['mode']=='held' and st.get('attach_joint') not in ('hands',None):
   expected=rigs[st['attach_actor']]['parts'][st['attach_joint']].matrix_world @ Vector(st.get('offset',(0,0,0)))
   props[st['id']]['attachment_error']=float((obj.matrix_world.translation-expected).length)
   if props[st['id']]['attachment_error']>.001:raise ValueError('Held prop transform diverges')
  if st.get('master_anchor'):
   a=st['master_anchor'];expected=rigs[a['actor']]['parts'][a['joint']].matrix_world @ Vector((0,0,-1))
   got=obj.matrix_world.translation+Vector((0,0,a['grip_height']))
   props[st['id']]['nominal_grip_error']=float((expected-got).length)
   if props[st['id']]['nominal_grip_error']>.08:raise ValueError('World carry anchor diverges')
 path=Path(data['_r01_runtime']['output_root'])/'master_observations.jsonl';path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('a',encoding='utf-8') as h:h.write(json.dumps({'frame':i+1,'light':scene.get('r01_v8_light_profile'),'subjects':rows,'props':props,'bitmap_fx':fxrows,'channels':data['r01']['action_frames'][i]['channels']},ensure_ascii=False)+'\n')
