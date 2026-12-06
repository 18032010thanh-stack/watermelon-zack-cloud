import pathlib as p,json,shutil
k=p.Path('production');c=json.loads(p.Path('episode-02/episode.json').read_text())
f=k/'continuous-cut/film.js';s=f.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
shutil.copy2('episode-02/coffee-bean.js',k/'continuous-cut/coffee-bean.js')
rep("import {piece,knife} from '../pilot/watermelon.js';","import {knife} from '../pilot/watermelon.js';\nimport {coffeePiece as piece} from './coffee-bean.js';")
rep("const L=buildLedger(),V=","const L=buildLedger({count:159,start:.012}),V=")
rep("tint:new T.Color(.65,.68,.71),apron:0x9c5936","tint:new T.Color(.79,.57,.36),apron:0x785032")
rep("const n=e.n-1,stage=stageOf(n).stage,macro=n<9,physical=n<24;","const n=e.n-1,stage=stageOf(n).stage,macro=n<9,physical=n<12;")
rep("n>=159?'NO OBSERVED SUBSTRUCTURE':n>=24?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY'","n>=147?'NO OBSERVED SUBSTRUCTURE':n>=12?'IDEALIZED REGION DIVISION':'MAGNIFIED BEAN · IDEALIZED CUT'")
rep("return[213+31*v,59+33*v,64+31*v];","return[104+72*v,51+48*v,25+28*v];")
rep("return c-a<.12?[242,192,160]:[196+22*Math.min(1,a),84,97];","return c-a<.12?[193,145,95]:[92+32*Math.min(1,a),47,24];")
rep("wet('#ffffff',{map:faceMap(r,sr,i,stage),roughness:.43,clearcoat:.22})","std('#ffffff',.84,0,{map:faceMap(r,sr,i,stage)})")
rep("info.position.set(0,.15,-d)","info.position.set(0,.156,-d)")
rep("96,92","112,78")
rep("198,53","205,48")
# Add a cup and saucer off to the side, only on opening. Original scene lighting retained.
rep("const sh=contactShadow(scene,0,top,0,.18);sh.userData.noEnv=true;", """const sh=contactShadow(scene,0,top,0,.18);sh.userData.noEnv=true;
const cup=new T.Group();cup.position.set(-.30,top,-.25);scene.add(cup);
const ceramic=std('#e9d5b7',.35,0);
const profile=[[0,0],[.073,0],[.086,.012],[.097,.075],[.105,.16],[.097,.16],[.089,.075],[.066,.018],[0,.018]].map(v=>new T.Vector2(...v));
const shell=new T.Mesh(new T.LatheGeometry(profile,48),ceramic);shell.castShadow=true;cup.add(shell);
const saucer=new T.Mesh(new T.CylinderGeometry(.14,.11,.009,48),ceramic);saucer.position.y=.004;cup.add(saucer);
const coffee=new T.Mesh(new T.CircleGeometry(.091,48),std('#3d2113',.27,0));coffee.rotation.x=-Math.PI/2;coffee.position.y=.143;cup.add(coffee);
const handle=new T.Mesh(new T.TorusGeometry(.043,.011,12,32),ceramic);handle.position.set(-.109,.086,0);cup.add(handle);""")
rep("table.visible=sh.visible=base.visible=post.visible=link.visible=blade.visible=a.physical;","table.visible=sh.visible=base.visible=post.visible=link.visible=blade.visible=a.physical;cup.visible=false; // macro display is magnified; avoid false same-scale comparison to cup")
# Coffee palette, not a global engine change. Warm background only on this project.
rep("const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);","const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);scene.background=new T.Color('#d9b992');if(scene.fog)scene.fog.color.set('#d9b992');")
f.write_text(s)
p0=k/'continuous-cut/cut-ledger.mjs';s=p0.read_text()
st=s.index('export const milestones=[');en=s.index('];',st)+2
stages=['fruit','flesh','cells','wall','fibres','molecules','atom','nucleus','proton','quarks','quark-region']
m=[dict(n=x['n'],label=x['label'],stage=stage) for x,stage in zip(c['milestones'],stages)]
s=s[:st]+'export const milestones='+json.dumps(m)+';'+s[en:];p0.write_text(s)
story=json.loads((k/'story.json').read_text());story['title']='Coffee bean — geometry diagnostic';story['lines'][0]['cam']['from']['fill']=.92;story['lines'][0]['cam']['to']['fill']=.90;story['lines'][0]['cam']['from']['az']=12;story['lines'][0]['cam']['from']['el']=42;story['lines'][0]['cam']['to']['az']=38;story['lines'][0]['cam']['to']['el']=30
(k/'story.json').write_text(json.dumps(story))
(k/'timeline.json').write_text(json.dumps({'total':49.4,'lines':[{'i':0,'t0':0,'t1':49.4}],'words':[],'captions':[]}))
print('COFFEE DIAGNOSTIC PREPARED')
