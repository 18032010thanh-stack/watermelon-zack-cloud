"""Prepare independent full film from the verified author kit and current pilot revisions."""
import json
from pathlib import Path
root=Path('production')
source=Path('full-film')
pilot=root/'pilot'
(pilot/'micro-scenes.js').write_bytes((source/'micro-scenes.js').read_bytes())
story=json.loads((source/'story.draft.json').read_text())
opening=json.loads((pilot/'story.json').read_text())
assert [x['text'] for x in story['lines'][:4]]==[x['text'] for x in opening['lines']]
story['lines'][:4]=opening['lines']
# Stations change location: use the original card-flip transition.
for i in (4,5,6,7,9,10,11): story['lines'][i]['move']='flip'
# Avoid three consecutive flip lines by grouping the wall-to-chain transition
# into a distinct flip with two same-station shot subdivisions if required.
# The original Skill requires flip whenever location changes; its repeat rule excludes flip.
story['lines'][4]['cam']={'from':{'az':35,'el':22,'fill':.70},'to':{'az':45,'el':30,'fill':.78}}
story['lines'][5]['cam']={'from':{'az':-5,'el':8,'fill':.72},'to':{'az':12,'el':18,'fill':.86}}
story['lines'][6]['cam']={'from':{'az':-12,'el':10,'fill':.70},'to':{'az':8,'el':23,'fill':.82}}
story['lines'][7]['cam']={'from':{'az':-15,'el':8,'fill':.83},'to':{'az':9,'el':12,'fill':.89}}
story['lines'][8]['cam']={'from':{'az':-10,'el':12,'fill':.66},'to':{'az':18,'el':16,'fill':.80}}
story['lines'][9]['cam']={'from':{'az':-8,'el':8,'fill':.68},'to':{'az':8,'el':13,'fill':.81}}
story['lines'][10]['cam']={'from':{'az':-12,'el':9,'fill':.65},'to':{'az':15,'el':20,'fill':.76}}
story['lines'][11]['cam']={'from':{'az':-8,'el':7,'fill':.68},'to':{'az':10,'el':14,'fill':.80}}
story['lines'][12]['cam']={'from':{'az':10,'el':14,'fill':.64},'to':{'az':15,'el':17,'fill':.75}}
story.pop('status',None);story.pop('estimatedNarrationWords',None)
(root/'story.json').write_text(json.dumps(story,indent=2)+'\n')
f=pilot/'film.js'
s=f.read_text()
assert s.count('export const ready=film.start();')==1
s="import { addMicroScenes } from './micro-scenes.js';\n"+s.replace('export const ready=film.start();',"""const macroAct=film.act, microAct=addMicroScenes(film);
film.act=t=>{macroAct(t);microAct(t);};
export const ready=film.start();""")
f.write_text(s)
(root/'film.js').write_text("export {ready} from './pilot/film.js';\n")
print('Prepared complete 13-line film; opening revision preserved; seven magnified stations.')
