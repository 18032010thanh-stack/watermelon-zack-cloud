"""Build isolated project from verified author kit and existing micro scene code."""
from pathlib import Path
import json, math
root=Path('production')
src=Path('bread-v3/film.js').read_text()
prefix=src[:src.index('const crustMap=')]
texture=src[src.index('const crumbMap='):src.index('const crust=')]
knife=src[src.index('const blade=group(scene);'):src.index('const cutXs=')]
micro=src[src.index("const crumbStation=station"):src.index("film.act=t=>{")]
microact=src[src.index(" crumbStation.rotation.y="):]
assert len(json.loads(Path('croissant-v1/story.json').read_text())['lines'])==14
assert math.ceil(math.log2(.20/1.616255e-35))==114
macro=r"""
const crumbPlain=matte('#d7a063'), metal=std('#e1e6ea',.22,.82), handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.58,.57,.56),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.40,.022,.29),std('#987954',.78,0),V(0,.761,0));
const scanned=await makeCroissant(film);const {root:pastry,slices,whole,height,cuts}=scanned;
pastry.position.set(0,.773,0);scene.add(pastry);contactShadow(scene,0,.773,0,.13);
const cutXs=cuts.slice(1,4);
film.subject('croissant',t=>{
 const i=t<film.line(2).t0?0:t<film.line(3).t0?1:2;
 const start=t<film.line(1).t0, k=start?0:phase(i+1,t), lo=cuts[i], hi=cuts[4], mid=(lo+hi)/2;
 return {c:V(mid+(cutXs[i]-lo)*.5*k,.773+height*.56,0),r:Math.max(.043,(hi-lo)*.53+.012)};
});
"""
act=r"""
film.act=t=>{
 const first=clamp(film.k(1,t)), showWhole=t<film.line(1).t0||first<.49;
 whole.visible=showWhole;
 for(let j=0;j<slices.length;j++){
  const g=slices[j],k=j<3?smooth(clamp((film.k(j+1,t)-.49)/.31)):0;
  const offsets=[[-.085,-.018],[-.040,-.085],[.005,.085],[0,0]];
  g.visible=!showWhole;g.position.set(offsets[j][0]*k,0,offsets[j][1]*k);
 }
 const i=t<film.line(2).t0?0:t<film.line(3).t0?1:2;
 const k=t<film.line(1).t0?0:clamp(film.k(i+1,t));
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(cutXs[i],.773+height+.035-(height+.034)*down+(height+.034)*up,.025*Math.sin(k*TAU*3)*Math.sin(Math.PI*down));
 blade.visible=t>=film.line(1).t0&&t<film.line(4).t0;blade.rotation.x=.018*Math.sin(k*TAU);
 crumbs.forEach((m,j)=>{const cut=j%3,local=clamp(film.k(cut+1,t)),p=clamp((local-.49)/.42),h=hash(j*3+51);m.visible=local>.49&&t<film.line(4).t0;m.position.set(cutXs[cut]+(hash(j*3+52)-.5)*.08*p,.775+.045*Math.sin(Math.PI*p)*h,(hash(j*3+53)-.5)*.14*p);m.scale.y=m.scale.x*(.27+.32*hash(j+615));m.scale.z=m.scale.x*(.62+.38*hash(j+616));m.rotation.set(p*4+j,p*2,0)});
"""
# Add a laminated micro-cutaway in the same magnified crumb station.
# The walls of the air pockets are from the V3 porous geometry; layered bands are schematic.
lam=r"""
const layerMat=matte('#c49a5b');
for(let j=0;j<5;j++){
 const pts=[];for(let i=0;i<=24;i++){const x=-.23+.46*i/24;pts.push(V(x,.224-j*.009,-.070+.006*Math.sin(i*.5+j)))}
 tube(crumbStation,pts,.003,layerMat);
}
"""
micro=micro.replace("const starch=station",lam+"\nconst starch=station",1)
# Existing scientific stations remain unchanged except the final three-axis rotation:
microact=microact.replace("splitVis.rotation.set(axis===1?Math.PI/2:0,axis===2?Math.PI/2:0,axis===1?Math.PI/2:0)","splitVis.rotation.set(0,axis===2?Math.PI/2:0,axis===1?Math.PI/2:0)")
knife=knife.replace('mesh(blade,steelGeo,metal);','mesh(blade,steelGeo,metal);blade.scale.set(.83,.83,.83);')
result="import {makeCroissant} from './croissant.js';\n"+prefix+texture+macro+knife+micro+act+microact
out=root/'croissant-v1'/'film.js';out.write_text(result)
(root/'film.js').write_text("export {ready} from './croissant-v1/film.js';\n")
(root/'story.json').write_bytes(Path('croissant-v1/story.json').read_bytes())
print('Full croissant film assembled: real scan, cut geometry, 7 reused micro stations, 14 narration lines.')
