# Apply only to the unpacked, checksum-verified RC1; never use author ZIPs.
import pathlib as p, json
k=p.Path('production');f=k/'continuous-cut/film.js';s=f.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
# Stronger molecular diagram in the selected region, preserving clipping.
replace("const angle=i=>i*Math.PI/3+rot,ring=Array.from({length:6},(_,i)=>offset(c,.043*Math.cos(angle(i)),.043*Math.sin(angle(i)),.006*(i%2?1:-1)));","const angle=i=>i*Math.PI/3+rot,ring=Array.from({length:6},(_,i)=>offset(c,.066*Math.cos(angle(i)),.066*Math.sin(angle(i)),.009*(i%2?1:-1)));")
replace("const c=offset(target,-.043,0,.006);glucose(c);","const c=offset(target,-.066,0,.009);glucose(c);")
# Denser, soft schematic field rather than scattered sparse dots. Not a measured orbital.
replace("for(let i=0;i<2000;i++){","for(let i=0;i<4200;i++){")
replace("vertexColors:true,size:.012,transparent:true,opacity:.78","vertexColors:true,size:.009,transparent:true,opacity:.65")
# End stage remains unresolved. A bounded colored probe crosshair indicates
# the selected address, NOT a physical particle, size, surface or structure.
replace("if(stage==='quark-region')return; // deliberately unresolved, not invented internal structure", """if(stage==='quark-region'){
  if(inside(target)){
   const pos=toLocal(target),r=.018;
   const mat=new T.LineBasicMaterial({color:0xe6aa48,transparent:true,opacity:.96,depthTest:false});
   const verts=[];for(let a=0;a<3;a++){const lo=pos.slice(),hi=pos.slice();lo[a]-=r;hi[a]+=r;verts.push(...lo,...hi)}
   const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(verts,3));
   const reticle=new T.LineSegments(geo,mat);reticle.renderOrder=8;reticle.userData.noEnv=true;g.add(reticle);
  }
  return; // no invented quark interior
 }""")
replace("info.position.set(0,.15,-d)","info.position.set(0,.181,-d)")
replace("n>=159?'NO OBSERVED SUBSTRUCTURE':n>=24?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY'","n>=159?'PROBE MARKER · NO SUBSTRUCTURE OBSERVED':n>=24?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY'")
replace("[stage.label,277,42]","[stage.label,277,36]")
replace(",350,33]",",350,25]")
# Reduce overall region fill just enough to keep offcuts/edge readable, particularly
# tall half-width cuboids. Keep the stock camera solver and scene style.
f.write_text(s)
for name in ['story.json','continuous-cut/story.diagnostic.json']:
 pth=k/name;d=json.loads(pth.read_text());d['lines'][0]['cam']['from']['fill']=.86;d['lines'][0]['cam']['to']['fill']=.9;pth.write_text(json.dumps(d,indent=2)+'\n')
print('RC1 DELTA V7 APPLIED')

# V8 working overlay: safe HUD margin, quantum marker semantics, settled ending.
s=f.read_text()
replace("info.position.set(0,.181,-d)","info.position.set(0,.156,-d)")
replace("96,92","112,78")
replace("198,53","205,48")
replace("const pos=toLocal(target),r=.018;","const pos=toLocal(target),r=.030;")
replace("color:0xe6aa48,transparent:true,opacity:.96,depthTest:false","color:0xffbf37,transparent:true,opacity:1,depthTest:false")
replace("const reticle=new T.LineSegments(geo,mat);reticle.renderOrder=8;reticle.userData.noEnv=true;g.add(reticle);", """const reticle=new T.LineSegments(geo,mat);reticle.renderOrder=8;reticle.userData.noEnv=true;g.add(reticle);
   const ring=new T.Mesh(new T.RingGeometry(.020,.026,32),new T.MeshBasicMaterial({color:0xffbf37,depthTest:false,depthWrite:false,side:T.DoubleSide}));ring.position.set(...pos);ring.quaternion.copy(camera.quaternion);ring.renderOrder=9;ring.userData.noEnv=true;g.add(ring);""")
# A valence marker is a schematic symbol at an address, not a divisible sphere.
# Never clip a quark marker into apparent chunks; crop the region, not the symbol.
replace("marker(target,.078,'U');marker(offset(target,.17,.075,.015),.078,'U');marker(offset(target,.075,-.145,-.025),.078,'D');", """function valenceSymbol(p,type){
   if(!inside(p))return;
   const pos=toLocal(p),radius=Math.min(.024,Math.min(...dims)*.15);
   const m=new T.Mesh(new T.SphereGeometry(radius,20,14),wet(atomColors[type],{roughness:.48,clearcoat:.15}));
   m.position.set(...pos);g.add(m);
  }
  valenceSymbol(target,'U');valenceSymbol(offset(target,.17,.075,.015),'U');valenceSymbol(offset(target,.075,-.145,-.025),'D');""")
# An enlarged nucleus locator is a schematic marker only, not a hard sphere sliced apart.
replace("marker(target,.012,'P');", """if(inside(target)){
   const m=new T.Mesh(new T.SphereGeometry(Math.min(.009,Math.min(...dims)*.08),16,12),wet(atomColors.P,{roughness:.55}));
   m.position.set(...toLocal(target));g.add(m);
  }""")
replace("a.parent.visible=!p.split;a.kept.visible=a.off.visible=p.split;","a.parent.visible=!p.split;a.kept.visible=p.split;a.off.visible=p.split&&!(e.n===L.end&&F(t)>=e.endFrame);")
replace("plane.visible=!a.physical&&p.phase<.88;","plane.visible=!a.physical&&p.phase<.88&&F(t)<L.cutFrames;")
f.write_text(s)
print('RC1 DELTA V8 APPLIED')

# V9 visual trial requested by user: keep recognizable steel knife in micro view.
# Mathematical region division is unchanged. No actual physical particle slicing.
s=f.read_text()
replace("table.visible=sh.visible=base.visible=post.visible=link.visible=blade.visible=a.physical;","table.visible=sh.visible=base.visible=post.visible=link.visible=a.physical;blade.visible=a.physical||F(t)<L.cutFrames;")
replace("plane.visible=!a.physical&&p.phase<.88&&F(t)<L.cutFrames;","plane.visible=false; // internal geometric plane only, never rendered")
replace(""" }else{
  plane.quaternion.setFromUnitVectors(V(0,0,1),normal);const u=(axis+1)%3,v=(axis+2)%3;
  // Make the symbolic cutter a finite rectangle on the same midplane, sweeping visibly.
  plane.scale.set(dims[u]*scale*1.10,dims[v]*scale*1.10,1);plane.position.copy(cutter);
 }""",""" }else{
  // Same knife mesh and steel finish; magnified illustrative cutter, not to scale.
  // Span the shared split plane, keep the blade slim in profile, and withdraw
  // after division. Supports/table are hidden for the schematic micro view.
  const span=Math.abs(long.x)*dims[0]+Math.abs(long.y)*dims[1]+Math.abs(long.z)*dims[2];
  const k=1.08*span*scale/.335;
  blade.quaternion.copy(q);blade.scale.setScalar(k);
  blade.position.copy(cutter).addScaledVector(long,-.0225*k);
 }""")
replace("n>=159?'PROBE MARKER · NO SUBSTRUCTURE OBSERVED':n>=24?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY'","n>=159?'NO QUARK SUBSTRUCTURE OBSERVED':n>=24?'SYMBOLIC KNIFE · REGION DIVISION':'GEOMETRY STUDY'")
f.write_text(s)
print('RC1 DELTA V9 KNIFE TRIAL APPLIED')

# V10: field-based material relief, bounded nuclear symbols, no engine edits.
s=f.read_text()
replace("return[213+31*v,59+33*v,64+31*v];","""const pulp=.5+.5*Math.sin(22*x+4*smoothNoise(7)+11*y);
  const grain=.55*v+.45*smoothNoise(94);
  const hi=smooth((grain-.55)/.30);
  return[171+73*grain+10*hi,22+78*grain+12*pulp,31+65*grain+9*pulp];""")
replace("return c-a<.12?[242,192,160]:[196+22*Math.min(1,a),84,97];","""const rim=1-smooth((c-a-.04)/.17),tone=.62+.38*hash(b[0],b[1],b[2]);
  return[172+53*tone+15*rim,42+32*tone+100*rim,51+25*tone+71*rim];""")
replace("const mats=opaque?Array.from({length:6},(_,i)=>wet('#ffffff',{map:faceMap(r,sr,i,stage),roughness:.43,clearcoat:.22})):membrane('#91b9db',.045);","""const mats=opaque?Array.from({length:6},(_,i)=>{
    const map=faceMap(r,sr,i,stage);
    return wet('#ffffff',{map,bumpMap:map,bumpScale:stage==='flesh'?.003:.002,roughness:stage==='flesh'?.34:.55,clearcoat:stage==='flesh'?.30:.10});
   }):membrane('#91b9db',.045);""")
replace("c.width=c.height=96;const ctx=c.getContext('2d'),im=ctx.createImageData(96,96);","c.width=c.height=144;const ctx=c.getContext('2d'),im=ctx.createImageData(144,144);")
replace("for(let y=0;y<96;y++)for(let x=0;x<96;x++){","for(let y=0;y<144;y++)for(let x=0;x<144;x++){")
replace("x/95:1-x/95,v=axes[3]>0?1-y/95:y/95","x/143:1-x/143,v=axes[3]>0?1-y/143:y/143")
replace("i=4*(y*96+x)","i=4*(y*144+x)")
replace("const a=coords[0];for(let i=0;i<coords.length;i++){const q=coords[i];marker(offset(target,...q.map((v,j)=>(v-a[j])*.073)),.068,i%2?'N':'P')}","""const a=coords[0];for(let i=0;i<coords.length;i++){
   const q=coords[i],p=offset(target,...q.map((v,j)=>(v-a[j])*.073));
   if(!inside(p))continue;
   const m=new T.Mesh(new T.SphereGeometry(Math.min(.025,Math.min(...dims)*.14),20,14),wet(atomColors[i%2?'N':'P'],{roughness:.5}));
   m.position.set(...toLocal(p));g.add(m);
  }""")
replace("vertexColors:true,size:.009,transparent:true,opacity:.65","vertexColors:true,size:.006,transparent:true,opacity:.48")
# Keep symbolic knife, reduce broadside occlusion in micro views without changing split plane.
replace("const k=1.08*span*scale/.335;","const k=.94*span*scale/.335;")
f.write_text(s)
print('RC1 DELTA V10 SURFACE AND MARKER TRIAL APPLIED')

# V11: direct-reference micro composition trial. Preserve the steel knife,
# exact region ledger, original lighting and V10 surface improvements.
s=f.read_text()
a=s.index("if(stage==='quark-region'){")
b=s.index(" // Probability/field sample visualization.",a)
s=s[:a]+"if(stage==='quark-region')return; // no unexplained marker or invented quark interior\n"+s[b:]
replace("color:0x203d5c,transparent:true,opacity:1","color:0x54758e,transparent:true,opacity:.65")
replace("new T.CylinderGeometry(.00095,.00095,dims[ax],6)","new T.CylinderGeometry(.00045,.00045,dims[ax],6)")
replace("for(let i=0;i<4200;i++){","for(let i=0;i<2200;i++){")
replace("g.add(new T.Points(geo,new T.PointsMaterial({vertexColors:true,size:.006,transparent:true,opacity:.48,sizeAttenuation:true,depthWrite:false})));","""const c=document.createElement('canvas');c.width=c.height=64;const cx=c.getContext('2d');
 const grad=cx.createRadialGradient(32,32,0,32,32,32);
 grad.addColorStop(0,'rgba(255,255,255,.85)');grad.addColorStop(.35,'rgba(255,255,255,.48)');grad.addColorStop(1,'rgba(255,255,255,0)');
 cx.fillStyle=grad;cx.fillRect(0,0,64,64);
 const cloudMap=new T.CanvasTexture(c);
 g.add(new T.Points(geo,new T.PointsMaterial({map:cloudMap,vertexColors:true,size:.045,transparent:true,opacity:.17,sizeAttenuation:true,depthWrite:false,alphaTest:.002})));""")
# No cut-off shell fragments: keep a molecular sphere only when its center
# lies in the retained region. Limit the display radius to the local box.
a=s.index(" function marker(p,rr,type){")
b=s.index(" function bond(a,b,rr=.005){",a)
s=s[:a]+""" function marker(p,rr,type){
  if(!inside(p))return;
  const mat=wet(atomColors[type],{roughness:.40,clearcoat:.15});
  const m=new T.Mesh(new T.SphereGeometry(Math.min(rr*factor,Math.min(...dims)*.14),24,16),mat);
  m.position.set(...toLocal(p));g.add(m);
 }
"""+s[b:]
replace(" function bond(a,b,rr=.005){\n  const d="," function bond(a,b,rr=.005){\n  if(!inside(a)||!inside(b))return;\n  const d=")
# Scale all coordinates of the glucose schematic coherently around its center;
# do not enlarge individual spheres alone. Keep its selected C1 at the anchor.
a=s.index(" function glucose(c,rot=0){")
b=s.index(" if(stage==='molecules'){",a)
g=s[a:b]
g=g.replace(" function glucose(c,rot=0){",""" function glucose(c,rot=0){
  const zoom=2.1;
  const place=p=>p.map((v,i)=>c[i]+zoom*(v-c[i]));
  const atom=(p,r,t)=>marker(place(p),r*zoom,t);
  const link=(a,b,r=.005)=>bond(place(a),place(b),r*zoom);""")
# Replace only call sites in the body, not wrappers.
q=g.index("  // Schematic")
g=g[:q]+g[q:].replace("marker(","atom(").replace("bond(","link(")
s=s[:a]+g+s[b:]
replace("const c=offset(target,-.066,0,.009);glucose(c);","const c=offset(target,-.1386,0,.0189);glucose(c);")
replace("[[-.23,.20,.19,.5],[.24,-.21,-.17,1.2],[.22,.22,-.21,2.0],[-.22,-.24,.22,3.2]]","[[-.62,.47,.36,.5],[.61,-.52,-.38,1.2],[.53,.57,-.58,2.0],[-.58,-.50,.53,3.2]]")
# Nearest-neighbor bounded nucleus symbols (no unintended mesh intersections).
replace("""const a=coords[0];for(let i=0;i<coords.length;i++){
   const q=coords[i],p=offset(target,...q.map((v,j)=>(v-a[j])*.073));
   if(!inside(p))continue;
   const m=new T.Mesh(new T.SphereGeometry(Math.min(.025,Math.min(...dims)*.14),20,14),wet(atomColors[i%2?'N':'P'],{roughness:.5}));
   m.position.set(...toLocal(p));g.add(m);
  }""","""const a=coords[0],members=coords.map((q,i)=>({p:offset(target,...q.map((v,j)=>(v-a[j])*.073)),type:i%2?'N':'P'})).filter(x=>inside(x.p));
  const centers=members.map(x=>toLocal(x.p));
  for(let i=0;i<members.length;i++){
   const pos=centers[i],dist=Math.min(Infinity,...centers.filter((_,j)=>i!==j).map(q=>Math.hypot(...q.map((v,k)=>v-pos[k]))));
   const radius=Math.min(.040,Math.min(...dims)*.18,dist*.465);
   const m=new T.Mesh(new T.SphereGeometry(radius,24,16),wet(atomColors[members[i].type],{roughness:.43,clearcoat:.15}));
   m.position.set(...pos);g.add(m);
  }""")
f.write_text(s)
print('RC1 DELTA V11 MICRO COMPOSITION TRIAL APPLIED')

# V12 — reference-derived stage palette, readable split HUD, invisible micro division.
s=f.read_text()
a=s.index(" // Probability/field sample visualization.")
b=s.index(" if(stage==='atom'){",a)
s=s[:a]+" g.add(makeDensityVolume(dims,ranges,target,factor,stage));\n"+s[b:]
replace("color:0x54758e,transparent:true,opacity:.65","color:0xb9cde3,transparent:true,opacity:.60")
replace("std('#294d68',.65,.05)","std('#99b1c6',.65,.05)")
f.write_text(s)

# Latest user direction: scene-scale visual palette; retain tabletop only for
# macroscopic work; invisible region division once the atomic scale is reached.
import shutil
s=f.read_text()
shutil.copy2('visual-trial/stage-look.js',k/'continuous-cut/stage-look.js')
shutil.copy2('episode-02/density-volume.js',k/'continuous-cut/density-volume.js')

replace("const film=await createFilm(),{THREE:T,scene,camera}=film;","import {makeStageLook} from './stage-look.js';\nimport {makeDensityVolume} from './density-volume.js';\nconst film=await createFilm(),{THREE:T,scene,camera}=film;")
replace("const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);","const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);\nconst MICRO_START=93,updateStageLook=makeStageLook(scene,'watermelon');")
replace("scene.add(table);","""scene.add(table);
const board=new T.Mesh(new T.BoxGeometry(.68,.024,.48),new T.MeshPhysicalMaterial({color:'#b88653',map:film.TEX.wood.col,roughness:.54,clearcoat:.18}));
board.position.set(0,top-.012,0);board.castShadow=board.receiveShadow=true;scene.add(board);
table.position.y-=.024;""")
replace("blade.visible=a.physical||F(t)<L.cutFrames;","blade.visible=e.n<=MICRO_START&&F(t)<L.cutFrames;board.visible=a.physical;updateStageLook(e.n-1+p.phase);")
# Replace HUD only; keep actual region/counter labels and scale ledger.
a=s.index("const hud=document.createElement('canvas');")
b=s.index("const F=t=>",a)
s=s[:a]+"const d=.6,hw=2*d*Math.tan(42*Math.PI/360)*9/16;\nfunction panel(y){\n const c=document.createElement('canvas');c.width=1024;c.height=384;\n const ctx=c.getContext('2d'),tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;\n const mesh=new T.Mesh(new T.PlaneGeometry(hw,hw*384/1024),new T.MeshBasicMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false,toneMapped:false}));\n mesh.position.set(0,y,-d);mesh.renderOrder=1000;mesh.userData.noEnv=true;camera.add(mesh);\n return {ctx,tex,mesh};\n}\nconst upper=panel(.185),lower=panel(-.166);scene.add(camera);\nlet lastLabel='';\nfunction drawPanel(o,rows){\n const ctx=o.ctx;ctx.clearRect(0,0,1024,384);ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';\n for(const [str,y,fs,color] of rows){\n  ctx.font='900 '+fs+'px Arial';ctx.lineWidth=8;ctx.strokeStyle='rgba(14,20,35,.86)';ctx.strokeText(str,512,y,950);ctx.fillStyle=color;ctx.fillText(str,512,y,950);\n }o.tex.needsUpdate=true;\n}\nfunction hudAt(p){\n const n=p.n,stage=stageOf(p.event.n-1),size=labelSize(Math.max(...p.region.size)),ending=n===L.end&&p.separation>=.999;\n const key=n+'|'+stage.stage+'|'+ending;if(key===lastLabel)return;lastLabel=key;\n upper.mesh.visible=!ending;lower.mesh.position.y=ending?-.015:-.166;\n const accent=stage.stage==='fruit'||stage.stage==='flesh'?'#ffc1ac':stage.stage==='wall'||stage.stage==='fibres'?'#f4dca5':stage.stage==='proton'||stage.stage==='quarks'?'#f0b1dc':'#badbff';\n drawPanel(upper,[[String(n),130,158,'#ffffff'],['CUTS',256,48,accent]]);\n if(ending)drawPanel(lower,[[String(n)+' CUTS',65,83,'#ffffff'],[size+' REGION',155,69,accent],['NO OBSERVED QUARK',248,52,'#ffffff'],['SUBSTRUCTURE',310,48,'#ffffff']]);\n else drawPanel(lower,[[stage.label.toUpperCase(),75,61,'#ffffff'],[size+' REGION',170,78,accent],[p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY',272,34,'#ffffff']]);\n}\n"+s[b:]
# Compress last schematic cuts by 25%; saved frames become an explicit final hold.
# Exact event IDs/sizes preserved. Earlier cuts unchanged.
replace("const F=t=>Math.min(L.totalFrames-1e-5,t*L.fps);","const lateStart=L.events[159].startFrame;const F=t=>{const f=t*L.fps;return Math.min(L.totalFrames-1e-5,f<=lateStart?f:lateStart+(f-lateStart)*4/3);};")
f.write_text(s)
print('V12 STAGE LOOK TRIAL APPLIED')

# V13 micro composition trial from actual V12/D6 evidence.
s=f.read_text()
# In microscopic scenes use subtle corner guides, not a full glass cuboid.
replace("const m=new T.Mesh(geo,mats);m.castShadow=opaque;m.receiveShadow=opaque;g.add(m);","const m=new T.Mesh(geo,mats);m.castShadow=opaque;m.receiveShadow=opaque;if(opaque)g.add(m);else {m.geometry.dispose();m.material.dispose();}")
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
replace("p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY'","['molecules','atom','nucleus','proton','quarks'].includes(stage.stage)?'SCHEMATIC • NOT TO SCALE':p.event.n-1>=MICRO_START?'ILLUSTRATIVE REGION DIVISION':'GEOMETRY STUDY'")
# At the final hold, leave legible text and environment, no empty cage.
replace("hudAt(p);","if(p.n===L.end&&p.separation>=.999){for(const g of [a.parent,a.kept,a.off])g.visible=false;}\n hudAt(p);")
f.write_text(s)
print('V13 COMPOSITION TRIAL APPLIED')

# V14: keep complete schematic valence content, not isolated hard quark pieces.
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
replace("const h=Math.min(...dims),scale=h*.32;","const h=Math.min(...dims),scale=h*.35;")
replace("const radius=Math.min(h*.115,dist*.465);","const radius=Math.min(h*.145,dist*.465);")
# The moving field in the ending is background only, never an invented
# substructure inside the sampling region.
replace("updateStageLook(e.n-1+p.phase);","updateStageLook(e.n-1+p.phase,t,e.n>=160);")
# Slightly brighten region guides on the actual division phase only.
replace("hudAt(p);","for(const g of [a.parent,a.kept,a.off])for(const o of g.children)if(o.userData.guide)o.material.opacity=a.stage==='quark-region'?.42:(p.split?.37:.20);\n hudAt(p);")
f.write_text(s)
print('V14 SCHEMATIC AND ENDING TRIAL APPLIED')

# V15: retain a complete glucose schematic, not a cropped fragment.
s=f.read_text()
a=s.index(" function marker(p,rr,type){")
b=s.index(" function glucose(c,rot=0){",a)
s=s[:a]+""" function marker(p,rr,type){
  const m=new T.Mesh(new T.SphereGeometry(rr,24,16),wet(atomColors[type],{roughness:.36,clearcoat:.22}));
  m.position.set(...p);g.add(m);
 }
 function bond(a,b,rr=.005){
  const av=V(...a),bv=V(...b),v=bv.clone().sub(av);
  const m=new T.Mesh(new T.CylinderGeometry(rr,rr,v.length(),12),std('#a2b4c2',.46,.12));
  m.position.copy(av).add(bv).multiplyScalar(.5);m.quaternion.setFromUnitVectors(V(0,1,0),v.normalize());g.add(m);
 }
"""+s[b:]
replace("const zoom=2.1;","const zoom=Math.min(...dims)*2.4;")
a=s.index(" if(stage==='molecules'){")
b=s.index(" if(stage==='nucleus'){",a)
s=s[:a]+""" if(stage==='molecules'){
  if(inside(target))glucose([0,0,0],.35);
  return;
 }
"""+s[b:]
f.write_text(s)
print('V15 COMPLETE MOLECULAR GRAPH TRIAL')

# V16 — isolated molecular visual trial: whole glossy diagrams, no rods
# or blade occlusion. These are illustrative groups, not measured packing.
s=f.read_text()
shutil.copy2('next-trial/molecular-layout.mjs',k/'continuous-cut/molecular-layout.mjs')
replace("import {makeStageLook} from './stage-look.js';","import {makeStageLook} from './stage-look.js';\nimport {layoutMolecules} from './molecular-layout.mjs';")
a=s.index(" if(stage==='molecules'){")
b=s.index(" if(stage==='nucleus'){",a)
s=s[:a]+""" if(stage==='molecules'){
  const n=r.depth.reduce((a,b)=>a+b,0);
  for(const atom of layoutMolecules(dims,n,'glucose')){
   const mat=wet(atomColors[atom.type],{roughness:.26,clearcoat:.35});
   const m=new T.Mesh(new T.SphereGeometry(atom.r,24,16),mat);
   m.position.set(...atom.p);g.add(m);
  }
  return;
 }
"""+s[b:]
replace("blade.visible=e.n<=MICRO_START&&F(t)<L.cutFrames;","blade.visible=e.n<=78&&F(t)<L.cutFrames;")
f.write_text(s)
print('V16 MOLECULAR COMPOSITION TRIAL')
