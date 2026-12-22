"""New independent module fixtures, no R01 episode re-render."""
import argparse,math
from pathlib import Path
import core as M

def build(project,author,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);identity=M.configure(project,author)
 # 1. Character styling, semantic face mapping, moving camera, walk, contact.
 s=M.Shot('MOTION',2,'corridor','Student carries a real bag towards camera, then reacts',subjects=['student'])
 a=s.person('student','student',(-1,-6,0),0,'worried');M.idle(a,2,.4)
 a.key(0,{'arms.swing':65,'arms.raise':-6,'head.nod':-4});a.nospring('arms',0,2)
 M.walk(a,.05,-1,-2,1.4,gait='carry',stop=True)
 M.face(a,1.1,'sad');M.face(a,1.5,'happy');M.pose(a,1.5,{'head.nod':8,'head.turn':12},duration=.25)
 s.prop('bag','backpack',lambda t:M.carry_world('bag',a,t,1.36,.8));M.track_camera(s,(-1,-4,2.65),(-1,8,5.0),49,(-1,-2,2.65),(-1,9,4.8))
 s.footsteps('step_tile')
 d=s.bake(out/'MOTION.json')
 # 2. Two distinct R01 characters; actual bag on joint, transfer ownership at calibrated overlap.
 s=M.Shot('ATTACH',1,'corridor','Two students, book follows arm socket',subjects=['student','friend'])
 a=s.person('student','student',(-1.75,-2,0),-18,'neutral');b=s.person('friend','friend',(2.0,-2.1,0),8,'angry')
 a.key(0,{'rarm.swing':72,'rarm.raise':0,'head.turn':-15});a.move(.1,.5,{'rarm.swing':95,'head.turn':-25});b.key(0,{'head.turn':20});M.face(b,.53,'happy')
 s.prop('book','book',lambda t:M.held('book',a,'Right Arm',(0,0,-1.24),(90,0,0),(1.15,1.15,1.15)))
 M.track_camera(s,(0,-2,2.6),(3,14.0,5.0),47);s.bake(out/'ATTACH.json')
 # 3. Exterior model geometry and R01 V8 rain/lighting.
 s=M.Shot('RAIN',1,'street','Student reacts to a sudden shower in a deep street',subjects=['student'])
 a=s.person('student','student',(0,0,0),0,'shock');a.key(0,{'rarm.swing':60,'rarm.raise':12,'head.nod':-4});M.face(a,.5,'worried')
 M.effect(s,'rain',lambda t:1.0);M.track_camera(s,(0,0,3.1),(6,16,6.2),51);s.bake(out/'RAIN.json')
 # 4. Native recorded steam texture with prop-relative timing and shadow policy.
 s=M.Shot('STEAM',1,'corridor','Close-up of a student holding a warm cup',subjects=['student'])
 a=s.person('student','student',(0,-2,0),0,'happy');a.key(0,{'rarm.swing':86,'rarm.raise':-6,'head.nod':4})
 s.prop('cup','cup',lambda t:M.carry_world('cup',a,t,.3,1),saucer=False)
 s.bitmap_fx('steam','steam','cup',.17,.97,offset=(0,0,.75),rise=.6,size=.45)
 M.track_camera(s,(0,-2,3.2),(2.4,10,5.1),48);s.bake(out/'STEAM.json')
 M.write(out/'receipt.json',dict(identity,shots={x.stem:M.validate(__import__('json').loads(x.read_text())) for x in out.glob('*.json') if x.name!='receipt.json'}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--project',type=Path,required=True);p.add_argument('--author',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.project,a.author,a.out)
