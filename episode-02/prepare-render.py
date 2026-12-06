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

# D2 corrections from actual D1 stills. No changes to RC1.
s=f.read_text()
rep("marker(target,.012,'P');","""if(inside(target)){
   const m=new T.Mesh(new T.SphereGeometry(Math.min(.012,Math.min(...dims)*.09),20,14),wet(atomColors.P,{roughness:.55}));
   m.position.set(...toLocal(target));g.add(m);
  }""")
rep("const a=coords[0];for(let i=0;i<coords.length;i++){const q=coords[i];marker(offset(target,...q.map((v,j)=>(v-a[j])*.073)),.068,i%2?'N':'P')}","""const a=coords[0];for(let i=0;i<coords.length;i++){
   const q=coords[i],p=offset(target,...q.map((v,j)=>(v-a[j])*.073));
   if(!inside(p))continue;
   const m=new T.Mesh(new T.SphereGeometry(Math.min(.019,Math.min(...dims)*.12),20,14),wet(atomColors[i%2?'N':'P'],{roughness:.5}));
   m.position.set(...toLocal(p));g.add(m);
  }""")
# Avoid an empty 7s region; neutral solute samples are schematic, not measured density.
rep(" if(stage==='solution')return; // dissolved solutes: no solid tissue or false cell structures",""" if(stage==='solution'){
   const xyz=[],rgb=[],colors=['#a26b3e','#ba9b78','#ddcfaf'].map(c=>new T.Color(c));
   for(let i=0;i<240;i++){const q=[hash(i,71,3),hash(i,72,4),hash(i,73,5)];xyz.push(...q.map((x,a)=>(x-.5)*dims[a]));rgb.push(...colors[i%3].toArray());}
   const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(xyz,3));geo.setAttribute('color',new T.Float32BufferAttribute(rgb,3));
   g.add(new T.Points(geo,new T.PointsMaterial({vertexColors:true,size:.009,transparent:true,opacity:.56,depthWrite:false})));
   return;
  }""")
# Volume-preserving flattening at the illustrative split, relaxation afterward.
# Retained/removed drops spread before settling rather than two rigid spheres.
rep("a.parent.visible=!p.split;a.kept.visible=p.split;a.off.visible=p.split&&!(e.n===L.end&&F(t)>=e.endFrame);a.kept.position.copy(keptPos);a.off.position.copy(offPos);","""a.parent.visible=!p.split;a.kept.visible=p.split;a.off.visible=p.split&&!(e.n===L.end&&F(t)>=e.endFrame);
 a.kept.scale.setScalar(1);a.off.scale.setScalar(1);a.parent.scale.setScalar(1);
 if(a.macro){
  const f=p.split?.62+.38*p.separation:1-.12*p.sweep;
  const stretch=1/Math.sqrt(f);
  for(const m of p.split?[a.kept,a.off]:[a.parent]){m.scale.setScalar(stretch);m.scale.setComponent(axis,f);}
  if(p.split){const extra=.22*dims[axis]*p.separation;offPos.setComponent(axis,offPos.getComponent(axis)-side*extra);}
 }
 a.kept.position.copy(keptPos);a.off.position.copy(offPos);""")
# Broader but quieter support surface; not a shared engine change.
rep("tint:new T.Color(.65,.68,.71),apron:0x9c5936","tint:new T.Color(.51,.49,.45),apron:0x785032")
f.write_text(s)
print('COFFEE DROP D2 TRIAL PREPARED')

# D3: liquid surface and less visually empty molecular transition.
s=f.read_text()
rep("for(let i=0;i<240;i++){","for(let i=0;i<480;i++){")
rep("vertexColors:true,size:.009,transparent:true,opacity:.56","vertexColors:true,size:.007,transparent:true,opacity:.72")
# H2O symbols as intact diagrams at selected centers, not huge clipped oxygen fragments.
rep("marker(c,.036,'O');const a=104.5*Math.PI/360;","""if(!inside(c))return;
   const rr=Math.min(.036*factor,Math.min(...dims)*.16);
   const oxygen=new T.Mesh(new T.SphereGeometry(rr,24,16),wet(atomColors.O,{roughness:.40}));
   oxygen.position.set(...toLocal(c));g.add(oxygen);
   const a=104.5*Math.PI/360;""")
rep("marker(h,.024,'H');bond(c,h,.007)","""if(inside(h)){
     const hydrogen=new T.Mesh(new T.SphereGeometry(rr*.58,20,14),wet(atomColors.H,{roughness:.43}));
     hydrogen.position.set(...toLocal(h));g.add(hydrogen);bond(c,h,.004);
    }""")
rep("vertexColors:true,size:.012,transparent:true,opacity:.78","vertexColors:true,size:.006,transparent:true,opacity:.55")
# Show a transient liquid neck joining the separating drops. Its volume is
# illustrative only; do not assert the deformation is a fluid simulation.
rep("const plane=new T.Mesh(new T.PlaneGeometry(1,1)","const neck=new T.Mesh(new T.CylinderGeometry(1,1,1,24),new T.MeshPhysicalMaterial({color:'#693216',roughness:.16,transmission:.35,ior:1.333,clearcoat:.35}));scene.add(neck);neck.visible=false;\nconst plane=new T.Mesh(new T.PlaneGeometry(1,1)")
rep("table.visible=sh.visible=base.visible=post.visible=link.visible=a.physical;blade.visible=a.physical||F(t)<L.cutFrames;","""neck.visible=a.macro&&p.split&&p.separation<.62;
 if(neck.visible){
  const A=a.kept.position.clone().multiplyScalar(scale).add(root.position),B=a.off.position.clone().multiplyScalar(scale).add(root.position),dir=B.clone().sub(A);
  neck.position.copy(A).add(B).multiplyScalar(.5);neck.quaternion.setFromUnitVectors(V(0,1,0),dir.clone().normalize());
  const r=.025*scale*Math.max(.04,1-p.separation/.62);
  neck.scale.set(r,dir.length(),r);
 }
 table.visible=sh.visible=base.visible=post.visible=link.visible=a.physical;blade.visible=a.physical||F(t)<L.cutFrames;""")
f.write_text(s)
print('COFFEE DROP D3 TRIAL PREPARED')

# D4: comparison against source competitor frames (molecule/atom/nucleus/quark).
# This is an illustrative density visualization, NOT a quantum calculation.
s=f.read_text()
rep("if(stage==='quark-region'){if(inside(target)){const ring=new T.Mesh(new T.RingGeometry(.020,.026,32),new T.MeshBasicMaterial({color:0xffbf37,depthTest:false,depthWrite:false,side:T.DoubleSide}));ring.position.set(...toLocal(target));ring.quaternion.copy(camera.quaternion);ring.userData.noEnv=true;g.add(ring)}return;}","if(stage==='quark-region')return; // no observed internal structure; no unexplained reticle")
rep("const a=coords[0];for(let i=0;i<coords.length;i++){\n   const q=coords[i],p=offset(target,...q.map((v,j)=>(v-a[j])*.073));\n   if(!inside(p))continue;\n   const m=new T.Mesh(new T.SphereGeometry(Math.min(.019,Math.min(...dims)*.12),20,14),wet(atomColors[i%2?'N':'P'],{roughness:.5}));\n   m.position.set(...toLocal(p));g.add(m);\n  }","""const a=coords[0],members=coords.map((q,i)=>({p:offset(target,...q.map((v,j)=>(v-a[j])*.073)),type:i%2?'N':'P'})).filter(x=>inside(x.p));
  const centers=members.map(x=>toLocal(x.p));
  for(let i=0;i<members.length;i++){
   const pos=centers[i],dist=Math.min(Infinity,...centers.filter((_,j)=>i!==j).map(q=>Math.hypot(...q.map((v,k)=>v-pos[k]))));
   const radius=Math.min(.040,Math.min(...dims)*.18,dist*.465);
   const m=new T.Mesh(new T.SphereGeometry(radius,24,16),wet(atomColors[members[i].type],{roughness:.43,clearcoat:.15}));
   m.position.set(...pos);g.add(m);
  }""")
rep("for(let i=0;i<2000;i++){","for(let i=0;i<2200;i++){")
rep("const sigma=stage==='atom'?.22:.24,focus=stage==='atom'?.07:.12;","const sigma=stage==='atom'?.22:.24,focus=stage==='atom'?.07:.12;")
# A radial alpha mask eliminates crisp dot/square appearance.
rep("g.add(new T.Points(geo,new T.PointsMaterial({vertexColors:true,size:.006,transparent:true,opacity:.55,sizeAttenuation:true,depthWrite:false})));","""const c=document.createElement('canvas');c.width=c.height=64;const cx=c.getContext('2d');
 const grad=cx.createRadialGradient(32,32,0,32,32,32);grad.addColorStop(0,'rgba(255,255,255,0.85)');grad.addColorStop(.35,'rgba(255,255,255,0.48)');grad.addColorStop(1,'rgba(255,255,255,0)');
 cx.fillStyle=grad;cx.fillRect(0,0,64,64);
 const cloudMap=new T.CanvasTexture(c);
 g.add(new T.Points(geo,new T.PointsMaterial({map:cloudMap,vertexColors:true,size:.045,transparent:true,opacity:.17,sizeAttenuation:true,depthWrite:false,alphaTest:.002})));""")
# Thin region edges: preserve bounds, don't dominate scientific content.
rep("color:0x203d5c,transparent:true,opacity:1","color:0x54758e,transparent:true,opacity:.65")
rep("new T.CylinderGeometry(.00095,.00095,dims[ax],6)","new T.CylinderGeometry(.00045,.00045,dims[ax],6)")
rep("const k=1.08*span*scale/.335;blade.quaternion.copy(q)","const k=.98*span*scale/.335;blade.quaternion.copy(q)")
f.write_text(s)
print('COFFEE DROP D4 MICRO TRIAL PREPARED')

# D5: targeted dark-micro contrast and continuous field, based on D4 evidence.
s=f.read_text()
shutil.copy2('episode-02/density-volume.js',k/'continuous-cut/density-volume.js')
rep("import {coffeeDrop} from './coffee-drop.js';","import {coffeeDrop} from './coffee-drop.js';\nimport {makeDensityVolume} from './density-volume.js';")
# Replace the point-cloud provider ONLY for atom/proton/quarks; leave
# molecule/nucleus/solution providers and exact cut ledger intact.
a=s.index(" // Probability/field sample visualization.")
b=s.index(" if(stage==='atom'){",a)
s=s[:a]+" g.add(makeDensityVolume(dims,ranges,target,factor,stage));\n"+s[b:]
rep("color:0x54758e,transparent:true,opacity:.65","color:0xb9cde3,transparent:true,opacity:.60")
rep("std('#294d68',.65,.05)","std('#99b1c6',.65,.05)")
# Project-local backdrop. No changes to engine LOOK, lights, or reflection rig.
rep("const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);","""const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);
const microBackdrop=new T.Mesh(new T.SphereGeometry(12,32,20),new T.ShaderMaterial({
 side:T.BackSide,depthWrite:false,toneMapped:false,
 vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec3 p;void main(){float h=clamp(normalize(p).y*.5+.5,0.,1.);gl_FragColor=vec4(mix(vec3(.012,.018,.032),vec3(.045,.060,.10),h),1.);}'
}));microBackdrop.userData.noEnv=true;microBackdrop.renderOrder=-100;microBackdrop.visible=false;scene.add(microBackdrop);""")
rep("const p=poseAt(L,F(t)),e=p.event,a=active?.id===e.n?active:buildEvent(e);","const p=poseAt(L,F(t)),e=p.event,a=active?.id===e.n?active:buildEvent(e);microBackdrop.visible=e.n>69;")
# Keep a true schematic, enlarge the whole H2O graph with proportional
# spacing, not the oxygen ball in isolation.
rep("const rr=Math.min(.036*factor,Math.min(...dims)*.16);","const rr=Math.min(.12*factor,Math.min(...dims)*.20);")
rep("offset(c,.079*Math.cos(angle),.079*Math.sin(angle),0)","offset(c,.255*Math.cos(angle),.255*Math.sin(angle),0)")
rep("[[-.23,.20,.19,.5],[.24,-.21,-.17,1.2],[.22,.22,-.21,2.0],[-.22,-.24,.22,3.2]]","[[-.55,.48,.39,.5],[.56,-.51,-.38,1.2],[.52,.53,-.54,2.0],[-.53,-.49,.50,3.2]]")
# Center explanatory text during final hold, not an unexplained glyph.
rep("const n=p.n,stage=stageOf(p.event.n-1),size=labelSize(Math.max(...p.region.size)),key=n+'|'+stage.stage;","const n=p.n,stage=stageOf(p.event.n-1),size=labelSize(Math.max(...p.region.size)),ending=p.n===L.end&&p.separation>=.999,key=n+'|'+stage.stage+'|'+ending;info.position.y=ending?0:.156;")
rep("for(const [str,y,fs] of [[n+(n===1?' CUT':' CUTS'),112,78],[size+' REGION',205,48],[stage.label,277,36],[n>=141?'NO QUARK SUBSTRUCTURE OBSERVED':n>=42?'SYMBOLIC KNIFE · REGION DIVISION':'IDEALIZED LIQUID DIVISION',350,25]])","for(const [str,y,fs] of (ending?[[n+' CUTS',105,80],[size+' REGION',205,49],['NO OBSERVED',298,43],['QUARK SUBSTRUCTURE',362,38]]:[[n+(n===1?' CUT':' CUTS'),112,78],[size+' REGION',205,48],[stage.label,277,36],[n>=141?'NO QUARK SUBSTRUCTURE OBSERVED':n>=42?'SYMBOLIC KNIFE · REGION DIVISION':'IDEALIZED LIQUID DIVISION',350,25]]))")
f.write_text(s)
print('COFFEE DROP D5 VOLUME CONTRAST TRIAL PREPARED')

# D6 — D5 molecule graph was cropped to one red sphere in actual stills.
s=f.read_text()
a=s.index("const microBackdrop=new T.Mesh(")
b=s.index("const table=makeTable",a)
s=s[:a]+s[b:]
rep("microBackdrop.visible=e.n>69;","")
a=s.index("  // H2O, bent 104.5 degree schematic;")
b=s.index(" if(stage==='nucleus'){",a)
s=s[:a]+"""  // Whole H2O schematic at selected address. Fits in displayed region
  // without dropping hydrogen markers; not a literal molecule cut.
  if(inside(target)){
   const h=Math.min(...dims),r=h*.15,arm=h*.34,a=104.5*Math.PI/360;
   const ox=V(0,-h*.10,0),hs=[-1,1].map(sign=>V(sign*arm*Math.sin(a),ox.y+arm*Math.cos(a),0));
   function ball(p,r,color){const m=new T.Mesh(new T.SphereGeometry(r,24,16),wet(color,{roughness:.42}));m.position.copy(p);g.add(m)}
   ball(ox,r,atomColors.O);
   for(const h of hs){ball(h,r*.57,atomColors.H);const v=h.clone().sub(ox);
    const m=new T.Mesh(new T.CylinderGeometry(r*.24,r*.24,v.length(),12),std('#a2b4c2',.46,.12));
    m.position.copy(ox).add(h).multiplyScalar(.5);m.quaternion.setFromUnitVectors(V(0,1,0),v.normalize());g.add(m);
   }
  }
  return;
 }
"""+s[b:]
f.write_text(s)

# Latest user direction: scene-scale visual palette; retain tabletop only for
# macroscopic work; invisible region division once the atomic scale is reached.
import shutil
s=f.read_text()
shutil.copy2('visual-trial/stage-look.js',k/'continuous-cut/stage-look.js')

rep("const film=await createFilm(),{THREE:T,scene,camera}=film;","import {makeStageLook} from './stage-look.js';\nconst film=await createFilm(),{THREE:T,scene,camera}=film;")
rep("const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);","const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);\nconst MICRO_START=75,updateStageLook=makeStageLook(scene,'coffee');")
rep("scene.add(table);","""scene.add(table);
const board=new T.Mesh(new T.BoxGeometry(.68,.024,.48),new T.MeshPhysicalMaterial({color:'#8b6848',map:film.TEX.wood.col,roughness:.54,clearcoat:.18}));
board.position.set(0,top-.012,0);board.castShadow=board.receiveShadow=true;scene.add(board);
table.position.y-=.024;""")
rep("blade.visible=a.physical||F(t)<L.cutFrames;","blade.visible=e.n<=MICRO_START&&F(t)<L.cutFrames;board.visible=a.physical;updateStageLook(e.n-1+p.phase);")
# Replace HUD only; keep actual region/counter labels and scale ledger.
a=s.index("const hud=document.createElement('canvas');")
b=s.index("const F=t=>",a)
s=s[:a]+"const d=.6,hw=2*d*Math.tan(42*Math.PI/360)*9/16;\nfunction panel(y){\n const c=document.createElement('canvas');c.width=1024;c.height=384;\n const ctx=c.getContext('2d'),tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;\n const mesh=new T.Mesh(new T.PlaneGeometry(hw,hw*384/1024),new T.MeshBasicMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false,toneMapped:false}));\n mesh.position.set(0,y,-d);mesh.renderOrder=1000;mesh.userData.noEnv=true;camera.add(mesh);\n return {ctx,tex,mesh};\n}\nconst upper=panel(.185),lower=panel(-.166);scene.add(camera);\nlet lastLabel='';\nfunction drawPanel(o,rows){\n const ctx=o.ctx;ctx.clearRect(0,0,1024,384);ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';\n for(const [str,y,fs,color] of rows){\n  ctx.font='900 '+fs+'px Arial';ctx.lineWidth=8;ctx.strokeStyle='rgba(14,20,35,.86)';ctx.strokeText(str,512,y,950);ctx.fillStyle=color;ctx.fillText(str,512,y,950);\n }o.tex.needsUpdate=true;\n}\nfunction hudAt(p){\n const n=p.n,stage=stageOf(p.event.n-1),size=labelSize(Math.max(...p.region.size)),ending=n===L.end&&p.separation>=.999;\n const key=n+'|'+stage.stage+'|'+ending;if(key===lastLabel)return;lastLabel=key;\n upper.mesh.visible=!ending;lower.mesh.position.y=ending?-.015:-.166;\n const accent=stage.stage==='fruit'||stage.stage==='flesh'?'#ffc1ac':stage.stage==='wall'||stage.stage==='fibres'?'#f4dca5':stage.stage==='proton'||stage.stage==='quarks'?'#f0b1dc':'#badbff';\n drawPanel(upper,[[String(n),130,158,'#ffffff'],['CUTS',256,48,accent]]);\n if(ending)drawPanel(lower,[[String(n)+' CUTS',65,83,'#ffffff'],[size+' REGION',155,69,accent],['NO OBSERVED QUARK',248,52,'#ffffff'],['SUBSTRUCTURE',310,48,'#ffffff']]);\n else drawPanel(lower,[[stage.label.toUpperCase(),75,61,'#ffffff'],[size+' REGION',170,78,accent],[p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY',272,34,'#ffffff']]);\n}\n"+s[b:]
# Compress last schematic cuts by 25%; saved frames become an explicit final hold.
# Exact event IDs/sizes preserved. Earlier cuts unchanged.
rep("const F=t=>Math.min(L.totalFrames-1e-5,t*L.fps);","const lateStart=L.events[141].startFrame;const F=t=>{const f=t*L.fps;return Math.min(L.totalFrames-1e-5,f<=lateStart?f:lateStart+(f-lateStart)*4/3);};")
f.write_text(s)
print('D6 STAGE LOOK TRIAL APPLIED')

# D7 micro composition trial from actual V12/D6 evidence.
s=f.read_text()
# In microscopic scenes use subtle corner guides, not a full glass cuboid.
rep("const m=new T.Mesh(geo,mats);m.castShadow=opaque;m.receiveShadow=opaque;g.add(m);","const m=new T.Mesh(geo,mats);m.castShadow=opaque;m.receiveShadow=opaque;if(opaque)g.add(m);else {m.geometry.dispose();m.material.dispose();}")
a=s.index("    g.add(new T.LineSegments(new T.EdgesGeometry(geo),edgeMat));")
b=s.index("    sampleCloud(g,r,sr,dims,stage);",a)
s=s[:a]+"""    // Only short, quiet corner guides show the abstract sampling region.
    const marks=[];
    for(const sx of [-1,1])for(const sy of [-1,1])for(const sz of [-1,1]){
     const corner=[sx*dims[0]/2,sy*dims[1]/2,sz*dims[2]/2];
     for(let ax=0;ax<3;ax++){const q=corner.slice();q[ax]-=Math.sign(corner[ax])*dims[ax]*.15;marks.push(...corner,...q);}
    }
    const guides=new T.BufferGeometry();guides.setAttribute('position',new T.Float32BufferAttribute(marks,3));
    const lines=new T.LineSegments(guides,new T.LineBasicMaterial({color:0xb9cde3,transparent:true,opacity:stage==='quark-region'?.55:.23,depthWrite:false}));
    lines.userData.guide=true;g.add(lines);
"""+s[b:]
# The entire schematic nucleus is shown at its selected address. No physical
# hard-particle claim. Preserve all 12 / 16 symbols in the diagram, avoid
# unintended intersections, keep only one schematic across the split.
a=s.index("  const a=coords[0],members=coords.map(")
b=s.index("  return;",a)
s=s[:a]+"""  if(inside(target)){
   const h=Math.min(...dims),scale=h*.32;
   const centers=coords.map(q=>q.map(x=>x*scale));
   for(let i=0;i<centers.length;i++){
    const pos=centers[i],dist=Math.min(...centers.filter((_,j)=>i!==j).map(q=>Math.hypot(...q.map((v,k)=>v-pos[k]))));
    const radius=Math.min(h*.115,dist*.465);
    const m=new T.Mesh(new T.SphereGeometry(radius,24,16),wet(atomColors[i%2?'N':'P'],{roughness:.37,clearcoat:.18}));
    m.position.set(...pos);g.add(m);
   }
  }
"""+s[b:]
# Keep the real count and region dimension, explicitly label schematic scale.
rep("p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY'","['molecules','atom','nucleus','proton','quarks'].includes(stage.stage)?'SCHEMATIC • NOT TO SCALE':p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY'")
# At the final hold, leave legible text and environment, no empty cage.
rep("hudAt(p);","if(p.n===L.end&&p.separation>=.999){for(const g of [a.parent,a.kept,a.off])g.visible=false;}\n hudAt(p);")
f.write_text(s)
print('D7 COMPOSITION TRIAL APPLIED')

# D7 liquid: the D6 rigid cylindrical bridge failed visually.
# Remove the bridge; retain only rounded, animated liquid volumes.
s=f.read_text()
rep("neck.visible=a.macro&&p.split&&p.separation<.62;","neck.visible=false;")
rep("const f=p.split?.62+.38*p.separation:1-.12*p.sweep;","const f=p.split?.80+.20*p.separation:1-.20*p.sweep;")
f.write_text(s)
print('D7 LIQUID BRIDGE REMOVED')

# D8: keep complete schematic valence content, not isolated hard quark pieces.
s=f.read_text()
a=s.index(" if(stage==='proton'||stage==='quarks'){")
b=s.index(" if(stage==='quark-region')",a)
s=s[:a]+""" if(stage==='proton'||stage==='quarks'){
  // A complete illustrative 2u+1d symbol diagram, never physically isolated.
  if(inside(target)){
   const h=Math.min(...dims),r=h*.102;
   const points=[V(-h*.13,h*.06,0),V(h*.13,h*.06,0),V(0,-h*.16,h*.045)];
   for(let i=0;i<3;i++){
    const m=new T.Mesh(new T.SphereGeometry(r,28,20),wet(atomColors[i===2?'D':'U'],{roughness:.34,clearcoat:.20}));
    m.position.copy(points[i]);g.add(m);
   }
  }
 }
"""+s[b:]
# Strengthen the illustrative nucleus while maintaining pairwise non-intersection.
rep("const h=Math.min(...dims),scale=h*.32;","const h=Math.min(...dims),scale=h*.35;")
rep("const radius=Math.min(h*.115,dist*.465);","const radius=Math.min(h*.145,dist*.465);")
# The moving field in the ending is background only, never an invented
# substructure inside the sampling region.
rep("updateStageLook(e.n-1+p.phase);","updateStageLook(e.n-1+p.phase,t,e.n>=142);")
# Slightly brighten region guides on the actual division phase only.
rep("hudAt(p);","for(const g of [a.parent,a.kept,a.off])for(const o of g.children)if(o.userData.guide)o.material.opacity=a.stage==='quark-region'?.42:(p.split?.37:.20);\n hudAt(p);")
f.write_text(s)
print('D8 SCHEMATIC AND ENDING TRIAL APPLIED')

# D9: separate daughter drop surfaces, preserving analytical region ledger.
s=f.read_text()
rep("const scale=1+(Math.max(...e.parent.size)/Math.max(...e.kept.size)-1)*p.separation;","""if(a.macro&&p.split){
  const sepAxis=a.physical&&axis===1?0:axis;
  const geom=a.kept.children[0].children[0].geometry;
  geom.computeBoundingBox();
  const size=geom.boundingBox.getSize(V()).getComponent(sepAxis);
  const distance=size/Math.sqrt(.80)+.08*dims[sepAxis]*p.separation;
  keptPos.set(0,0,0);offPos.set(0,0,0);
  keptPos.setComponent(sepAxis,side*distance*.5);
  offPos.setComponent(sepAxis,-side*distance*.5);
 }
 const scale=1+(Math.max(...e.parent.size)/Math.max(...e.kept.size)-1)*p.separation;""")
rep("if(p.split){const extra=.22*dims[axis]*p.separation;offPos.setComponent(axis,offPos.getComponent(axis)-side*extra);}","// D9 clearance calculated before camera recentering.")
rep("['molecules','atom','nucleus','proton','quarks'].includes(stage.stage)?'SCHEMATIC • NOT TO SCALE':p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY'","['molecules','atom','nucleus','proton','quarks'].includes(stage.stage)?'SCHEMATIC • NOT TO SCALE':p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':p.event.n-1<42?'ILLUSTRATIVE LIQUID DIVISION':'MAGNIFIED SOLUTION'")
f.write_text(s)
print('D9 DAUGHTER DROP CLEARANCE TRIAL')

# D10 — isolated molecular visual trial: whole glossy diagrams, no rods
# or blade occlusion. These are illustrative groups, not measured packing.
s=f.read_text()
shutil.copy2('next-trial/molecular-layout.mjs',k/'continuous-cut/molecular-layout.mjs')
rep("import {makeStageLook} from './stage-look.js';","import {makeStageLook} from './stage-look.js';\nimport {layoutMolecules} from './molecular-layout.mjs';")
a=s.index(" if(stage==='molecules'){")
b=s.index(" if(stage==='nucleus'){",a)
s=s[:a]+""" if(stage==='molecules'){
  const n=r.depth.reduce((a,b)=>a+b,0);
  for(const atom of layoutMolecules(dims,n,'water')){
   const mat=wet(atomColors[atom.type],{roughness:.26,clearcoat:.35});
   const m=new T.Mesh(new T.SphereGeometry(atom.r,24,16),mat);
   m.position.set(...atom.p);g.add(m);
  }
  return;
 }
"""+s[b:]
rep("blade.visible=e.n<=MICRO_START&&F(t)<L.cutFrames;","blade.visible=e.n<=69&&F(t)<L.cutFrames;")
f.write_text(s)
print('D10 MOLECULAR COMPOSITION TRIAL')
