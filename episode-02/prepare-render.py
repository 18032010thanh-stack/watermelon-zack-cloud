# Standalone episode-02 DROP overlay from exact frozen RC1.
import pathlib as p,json,shutil
k=p.Path('production');c=json.loads(p.Path('episode-02/episode.json').read_text())
f=k/'continuous-cut/film.js';s=f.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
shutil.copy2('episode-02/coffee-drop.js',k/'continuous-cut/coffee-drop.js')
rep("import {piece,knife} from '../pilot/watermelon.js';","import {knife} from '../pilot/watermelon.js';\nimport {coffeeDrop} from './coffee-drop.js';")
rep("const L=buildLedger(),V=","const L=buildLedger({count:153,start:.003}),V=")
rep("const n=e.n-1,stage=stageOf(n).stage,macro=n<9,physical=n<24;","const n=e.n-1,stage=stageOf(n).stage,macro=n<42,physical=n<6;")
rep("const m=piece(bounds(r)),ctr=center(r);m.scale.setScalar(W/max);m.position.set(...ctr.map(x=>-x*W/max));g.add(m);","g.add(coffeeDrop(r,parent,L.initialSize,W));")
rep("const sr=stageRoot(n),opaque=['flesh','cells','wall','fibres'].includes(stage);","const sr=stageRoot(n),opaque=false;")
rep("membrane('#91b9db',.045)","membrane(stage==='solution'?'#ad7849':'#91b9db',stage==='solution'?.085:.045)")
rep(" const ranges=[0,1,2].map(a=>localRange(r,sr,a));\n const target="," if(stage==='solution')return; // dissolved solutes: no solid tissue or false cell structures\n const ranges=[0,1,2].map(a=>localRange(r,sr,a));\n const target=")
rep("  // Place C1 of one glucose molecule at the persistent feature anchor.\n  const c=offset(target,-.043,0,.006);glucose(c);\n  for(const [x,y,z,rot] of [[-.23,.20,.19,.5],[.24,-.21,-.17,1.2],[.22,.22,-.21,2.0],[-.22,-.24,.22,3.2]])glucose(offset(c,x,y,z),rot);\n  return;","  // H2O, bent 104.5 degree schematic; not a quantitative liquid packing model.\n  function water(c,rot=0){\n   marker(c,.036,'O');const a=104.5*Math.PI/360;\n   for(const side of [-1,1]){const angle=rot+side*a,h=offset(c,.079*Math.cos(angle),.079*Math.sin(angle),0);marker(h,.024,'H');bond(c,h,.007)}\n  }\n  water(target);for(const [x,y,z,rot] of [[-.23,.20,.19,.5],[.24,-.21,-.17,1.2],[.22,.22,-.21,2.0],[-.22,-.24,.22,3.2]])water(offset(target,x,y,z),rot);\n  return;")
rep("const coords=[[-1,-1,0],[-1,1,0],[1,-1,0],[1,1,0],[-1,0,-1],[-1,0,1],[1,0,-1],[1,0,1],[0,-1,-1],[0,-1,1],[0,1,-1],[0,1,1]];","const coords=Array.from({length:16},(_,i)=>{const y=1-2*(i+.5)/16,a=i*2.39996323,r=Math.sqrt(1-y*y);return [r*Math.cos(a),y,r*Math.sin(a)]});")
rep("marker(target,.078,'U');marker(offset(target,.17,.075,.015),.078,'U');marker(offset(target,.075,-.145,-.025),.078,'D');","function valence(p,type){if(!inside(p))return;const m=new T.Mesh(new T.SphereGeometry(Math.min(.024,Math.min(...dims)*.15),20,14),wet(atomColors[type],{roughness:.48,clearcoat:.15}));m.position.set(...toLocal(p));g.add(m)}valence(target,'U');valence(offset(target,.17,.075,.015),'U');valence(offset(target,.075,-.145,-.025),'D');")
rep("if(stage==='quark-region')return; // deliberately unresolved, not invented internal structure","if(stage==='quark-region'){if(inside(target)){const ring=new T.Mesh(new T.RingGeometry(.020,.026,32),new T.MeshBasicMaterial({color:0xffbf37,depthTest:false,depthWrite:false,side:T.DoubleSide}));ring.position.set(...toLocal(target));ring.quaternion.copy(camera.quaternion);ring.userData.noEnv=true;g.add(ring)}return;}")
rep("info.position.set(0,.15,-d)","info.position.set(0,.156,-d)")
rep("96,92","112,78")
rep("198,53","205,48")
rep("[stage.label,277,42]","[stage.label,277,36]")
rep(",350,33]",",350,25]")
rep("n>=159?'NO OBSERVED SUBSTRUCTURE':n>=24?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY'","n>=141?'NO QUARK SUBSTRUCTURE OBSERVED':n>=42?'SYMBOLIC KNIFE · REGION DIVISION':'IDEALIZED LIQUID DIVISION'")
rep("a.parent.visible=!p.split;a.kept.visible=a.off.visible=p.split;","a.parent.visible=!p.split;a.kept.visible=p.split;a.off.visible=p.split&&!(e.n===L.end&&F(t)>=e.endFrame);")
rep("table.visible=sh.visible=base.visible=post.visible=link.visible=blade.visible=a.physical;","table.visible=sh.visible=base.visible=post.visible=link.visible=a.physical;blade.visible=a.physical||F(t)<L.cutFrames;")
rep("plane.visible=!a.physical&&p.phase<.88;","plane.visible=false;")
rep(" }else{\n  plane.quaternion.setFromUnitVectors(V(0,0,1),normal);const u=(axis+1)%3,v=(axis+2)%3;\n  // Make the symbolic cutter a finite rectangle on the same midplane, sweeping visibly.\n  plane.scale.set(dims[u]*scale*1.10,dims[v]*scale*1.10,1);plane.position.copy(cutter);\n }"," }else{\n  const span=Math.abs(long.x)*dims[0]+Math.abs(long.y)*dims[1]+Math.abs(long.z)*dims[2];\n  const k=1.08*span*scale/.335;blade.quaternion.copy(q);blade.scale.setScalar(k);blade.position.copy(cutter).addScaledVector(long,-.0225*k);\n }")
f.write_text(s)
p0=k/'continuous-cut/cut-ledger.mjs';s=p0.read_text()
a=s.index('export const milestones=[');b=s.index('];',a)+2
p0.write_text(s[:a]+'export const milestones='+json.dumps(c['milestones'])+';'+s[b:])
story=json.loads((k/'story.json').read_text());story['title']='Coffee droplet — geometry diagnostic';story['lines'][0]['cam']['from']['fill']=.90;story['lines'][0]['cam']['to']['fill']=.9
(k/'story.json').write_text(json.dumps(story))
(k/'timeline.json').write_text(json.dumps({'total':47.8,'lines':[{'i':0,'t0':0,'t1':47.8}],'words':[],'captions':[]}))
print('COFFEE DROP D1 TRIAL PREPARED')
