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
