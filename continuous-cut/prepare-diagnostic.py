import json, pathlib
p=pathlib.Path('production')
s=json.load(open('continuous-cut/story.diagnostic.json'))
(p/'story.json').write_text(json.dumps(s))
# Deliberately estimated silent geometry probe, not a voice-synced production film.
(p/'timeline.json').write_text(json.dumps({'total':53.4,'lines':[{'i':0,'t0':0,'t1':53.4}],'words':[],'captions':[]}))
(p/'film.js').write_text("export {ready} from './continuous-cut/film.js';\n")
