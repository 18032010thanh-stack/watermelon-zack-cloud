"""Executable master API: author original shots through immutable R01 V8 and Bounce.
No duplicate rig, no procedural proxy asset fallback, no R01 story factories called.
"""
from __future__ import annotations
import hashlib, json, math, os, sys
from pathlib import Path
FPS=30
AUTHOR_PIN='709befbdfc002d8065014fffa1e86fe174f5b930'
R01_PIN='3384988bff211f40483c8842c21b7991a4257aaa'
SETS={'street','home_front','grocery','pool','busroad','townhall','festival_dam','home_room','newsroom_exterior','newsroom_interior','classroom','corridor','baker_front'}
CAST={'hero':('hero','principal'),'friend':('pupil_greencap','pizza_guy'),'student':('pupil_denim','kai'),'child':('pupil_blond','ben'),'mother':('mom','mom'),'teacher':('teacher','mom'),'merchant':('shopkeeper','principal'),'old':('leader','teacher'),'editor':('editor','teacher'),'driver':('driver','dad'),'firefighter':('firefighter','dad')}
PROPS={'backpack','book','cup','saucer','paperboat','torch','padlock','ticket','firetruck','deliverytruck','elephant','umbrella','sandbag','binoculars','watergun','bus','pipe_wrench','bottle','pie','balloon','newspaper'}

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,value):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def configure(project,author):
 global F,PROJECT,AUTHOR
 PROJECT=Path(project).resolve();AUTHOR=Path(author).resolve()
 os.environ['R01_AUTHOR_ROOT']=str(AUTHOR)
 lock=json.loads((PROJECT/'production/author_source_lock.json').read_text())
 if lock['author_pin']!=AUTHOR_PIN:raise ValueError('Wrong engine pin')
 for path,sha in lock['files'].items():
  if digest(AUTHOR/path)!=sha:raise ValueError('Engine source changed: '+path)
 sys.path.insert(0,str(PROJECT/'scene'))
 import full_story as F
 return {'author_pin':AUTHOR_PIN,'r01_pin':R01_PIN,'author_files_verified':len(lock['files'])}

def face(actor,t,meaning):
 file=F.FACE_FILE_FOR_MEANING.get(meaning,meaning)
 if not (AUTHOR/'assets/generated/faces'/f'{file}.png').is_file():raise ValueError(f'Unknown face {meaning}')
 actor.face(t,meaning) # StoryScene uses semantic mapping and replaces duplicate keys
 return file

def pose(actor,t,values,emotion=None,duration=.10):
 if emotion is not None:face(actor,t,emotion)
 F.pose(actor,t,values,dur=duration)

def walk(actor,t,x,y,duration,gait='walk',stop=True):
 if not duration>0:raise ValueError('Invalid motion duration')
 return F.walk_for(actor,t,x,y,duration,gait,stop)

def seat(actor):F.seated(actor)
def idle(actor,duration,amount=.7):F.alive(actor,duration,amount)
def hand(actor,t,joint='Right Arm',local=(0,0,-1)):return F.part_anchor(actor,t,joint,local)
def world(ident,loc,rotation=(0,0,0),scale=(1,1,1),visible=True):return F.world(ident,loc,rotation,scale,visible)
def held(ident,actor,joint='Right Arm',offset=(0,0,-1),rotation=(0,0,0),scale=(1,1,1)):
 return F.held(ident,actor.name,joint=joint,offset=offset,rot=rotation,scale=scale)

def carry_world(ident,actor,t,grip_height,scale=1,joint='Right Arm',yaw=0):
 """World-space upright prop follows native grip; height is measured on fitted mesh."""
 p=hand(actor,t,joint);state=world(ident,(p[0],p[1],p[2]-grip_height),(0,0,yaw),(scale,)*3);state['master_anchor']={'actor':actor.name,'joint':joint,'grip_height':grip_height};return state

def handoff(ident,giver,receiver,t,transfer,grip_height,scale=1,tolerance=.10):
 """Absolute owner; no duplicate prop. Calibrate poses before switching ownership."""
 a=hand(giver,transfer,'Right Arm');b=hand(receiver,transfer,'Left Arm')
 if math.dist(a,b)>tolerance:raise ValueError(f'Handoff anchor gap {math.dist(a,b):.3f}')
 return carry_world(ident,giver if t<transfer else receiver,t,grip_height,scale,'Right Arm' if t<transfer else 'Left Arm')

def track_camera(shot,target,pos,fov=50,target_end=None,pos_end=None):return F.camera(shot.scene,target,pos,fov,target_end,pos_end)

def effect(shot,channel,fn):
 """Absolute sampled state; shared V8 channels for rain, water, fire and doors."""
 allowed={'rain','pool_splash','gate_open','flow_u','flood','fire','smoke','stage_fire','door_open_deg','shutter_open','press_spin_deg','press_paper_feed','wheel_deg'}
 if channel not in allowed:raise ValueError('Unsupported effect: '+channel)
 shot.scene.action(lambda t:{channel:float(fn(t))})

class Shot:
 def __init__(self,ident,seconds,set_name,description,*,corridor_desk=False,lighting=None,start=0,subjects=None):
  if set_name not in SETS:raise ValueError('Unknown R01 set '+set_name)
  n=round(seconds*FPS)
  if n<=0 or abs(n/FPS-seconds)>1e-6:raise ValueError('Length must be an integral number of 30fps frames')
  self.scene=F.StoryScene({'id':ident,'in':start,'out':start+n,'set':set_name,'action':'master_'+ident.lower(),'description':description})
  self.ident=ident;self.n=n;self.set=set_name;self.actors={};self.prop_ids=set();self.cues=[];self.step_prefix=None;self.master={'schema':1,'corridor_desk':corridor_desk,'subjects':subjects or [],'lighting':lighting,'bitmap_fx':[]}
 def person(self,name,cast,loc=(0,0,0),yaw=0,emotion='neutral',native_avatar=None):
  if name in self.actors:raise ValueError('Duplicate actor '+name)
  if native_avatar:
   role,av='neutral_native',native_avatar
  else:role,av=CAST[cast]
  if not (AUTHOR/'assets/avatars_classic'/av/'avatar.json').exists():raise FileNotFoundError('Avatar '+av)
  a=self.scene.person(name,role=role,avatar=av,loc=loc,yaw=yaw,face=None);face(a,0,emotion);self.actors[name]=a;return a
 def prop(self,ident,kind,track,**params):
  if ident in self.prop_ids:raise ValueError('Duplicate prop '+ident)
  if kind not in PROPS:raise ValueError('Unsupported acquired asset type '+kind)
  self.prop_ids.add(ident);self.scene.prop(ident,kind,track,**params)
 def bitmap_fx(self,ident,kind,prop,start,end,offset=(0,0,.5),rise=.7,size=.35):
  if kind not in ('fire','smoke','steam') or prop not in self.prop_ids or not 0<=start<end<=self.n/FPS or size<=0:raise ValueError('Invalid FX spec')
  self.master['bitmap_fx'].append(dict(id=ident,kind=kind,prop=prop,start=start,end=end,offset=list(offset),rise=rise,size=size))
 def cue(self,t,sample,gain=.65):
  if not 0<=t<self.n/FPS or not 0<gain<=1 or '/' in sample or '\\' in sample:raise ValueError('Invalid audio cue')
  if not (AUTHOR/'assets/sfx'/f'{sample}.wav').exists():raise FileNotFoundError(sample)
  self.cues.append({'frame':round(t*FPS),'sample':sample,'gain':gain})
 def footsteps(self,prefix='step_tile'):
  if '/' in prefix or '\\' in prefix:raise ValueError('Invalid sample prefix')
  self.step_prefix=prefix
 def bake(self,path):
  d=self.scene.bake(FPS)
  if self.step_prefix:
   samples=sorted((AUTHOR/'assets/sfx').glob(self.step_prefix+'_*.wav'))
   if not samples:raise FileNotFoundError(self.step_prefix)
   for i,event in enumerate(e for e in d.get('events',[]) if e.get('name')=='step'):
    if 0<=event['t']<self.n/FPS:self.cue(event['t'],samples[i%len(samples)].stem,.65)
  d['master_runtime']=dict(self.master,cues=self.cues,author_pin=AUTHOR_PIN,r01_pin=R01_PIN);validate(d);write(path,d);return d

def validate(d):
 """Hard failures for data corruption, duplicate/missing props, bad time, non-finite positions."""
 fr=d['frames'];r=d['r01'];expected=r['source_out_frame_exclusive']-r['source_in_frame']
 if d['fps']!=FPS or len(fr)!=expected:raise ValueError('Frame count mismatch')
 props={p['id'] for p in r['props']};tracks=r['prop_frames'];channels=r['action_frames']
 if len(tracks)!=expected or len(channels)!=expected or len(props)!=len(r['props']):raise ValueError('Track coverage/duplicate definition')
 def finite(value):
  if isinstance(value,float) and not math.isfinite(value):raise ValueError('Nonfinite animation state')
  if isinstance(value,list):
   for v in value:finite(v)
  if isinstance(value,dict):
   for v in value.values():finite(v)
 for i,(f,p,a) in enumerate(zip(fr,tracks,channels)):
  ids=[x['id'] for x in p['props']]
  if len(set(ids))!=len(ids) or not set(ids)<=props:raise ValueError(f'Duplicate/unknown prop at {i}')
  for x in p['props']:
   if x.get('mode')=='held' and x['attach_actor'] not in f['actors']:raise ValueError('Missing prop owner')
  if p['frame']!=i or a['frame']!=i:raise ValueError('Absolute frame order corrupted')
  finite(f);finite(p);finite(a)
 return {'frames':expected,'actors':len(r['cast_roles']),'props':len(props)}
