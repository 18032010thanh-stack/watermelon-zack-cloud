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
