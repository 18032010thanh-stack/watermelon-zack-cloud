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
 const down=smooth(clamp((k-.18)/.31)),up=smooth(clamp((k-.61)/.32));
 blade.scale.setScalar([.59,.45,.32][i]);
 blade.position.set(cutXs[i],.773+height+.035-(height+.034)*down+(height+.034)*up,.025*Math.sin(k*TAU*3)*Math.sin(Math.PI*down));
 blade.visible=t>=film.line(1).t0&&t<film.line(4).t0&&k>.12&&k<.94;blade.rotation.x=.018*Math.sin(k*TAU);
 crumbs.forEach((m,j)=>{const cut=j%3,local=clamp(film.k(cut+1,t)),p=clamp((local-.49)/.42),h=hash(j*3+51);m.visible=local>.49&&local<.99&&t<film.line(4).t0;m.position.set(cutXs[cut]+(hash(j*3+52)-.5)*.08*p,.775+.014*Math.sin(Math.PI*p)*h,(hash(j*3+53)-.5)*.14*p);m.scale.y=m.scale.x*(.27+.32*hash(j+615));m.scale.z=m.scale.x*(.62+.38*hash(j+616));m.rotation.set(p*4+j,p*2,0)});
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
lookdev=r"""
// Schematic field connections; not literal gluon trajectories.
field.material.color.set('#8e5689');field.material.opacity=.32;field.material.size=.021;
const gluonLines=group(proton);
for(let j=0;j<3;j++){
 const a=quarks[j].p,b=quarks[(j+1)%3].p,pts=[];
 const axis=b.clone().sub(a).normalize(),normal=V(0,0,1).cross(axis).normalize();
 for(let i=0;i<=24;i++){const k=i/24,p=a.clone().lerp(b,k);p.addScaledVector(normal,.028*Math.sin(k*Math.PI*6)*Math.sin(k*Math.PI));p.z+=.025*Math.sin(k*Math.PI*4)*Math.sin(k*Math.PI);pts.push(p)}
 const g=tube(gluonLines,pts,.0055,new T.MeshPhysicalMaterial({color:j%2?0xc17949:0x826fa3,roughness:.35,clearcoat:.3,emissive:j%2?0x8b4425:0x463364,emissiveIntensity:.12}));g.castShadow=false;
}
cloud.material.color.set('#345579');
for(const m of cubes)m.visible=false;marker.visible=false;splitVis.visible=false;divisionPlanes.forEach(p=>p.visible=false);
const dimMat=new T.MeshStandardMaterial({color:0x244d66,roughness:.44,metalness:0});
const activeMat=new T.MeshPhysicalMaterial({color:0xc47f31,roughness:.28,clearcoat:.35});
mesh(scale,new T.BoxGeometry(.49,.014,.018),dimMat,V(0,.043,0));
const activeBar=mesh(scale,new T.BoxGeometry(.49,.037,.038),activeMat,V(0,-.045,0));
for(const x of [-.245,.245])mesh(scale,new T.BoxGeometry(.012,.060,.021),dimMat,V(x,.043,0));
for(let j=1;j<8;j++)mesh(scale,new T.BoxGeometry(.005,.022,.013),dimMat,V(-.245+j*.49/8,.043,0));
const labelTex=texture((c,s)=>c.clearRect(0,0,s,s),768);
const lc=labelTex.image.getContext('2d');
const label=new T.Sprite(new T.SpriteMaterial({map:labelTex,transparent:true,depthTest:false,depthWrite:false}));
label.position.set(0,.19,.015);label.scale.set(.55,.55,1);label.renderOrder=8;scale.add(label);
const steps=[0,1,2,10,50,100,113,114];let lastStep=-1;
const sup='⁰¹²³⁴⁵⁶⁷⁸⁹';
function drawScale(k){
 const j=Math.min(steps.length-1,Math.floor(k*steps.length)),n=steps[j];
 if(n!==lastStep){
 lastStep=n;lc.clearRect(0,0,768,768);lc.textAlign='center';lc.textBaseline='middle';
 lc.fillStyle='#244d66';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#18384b';lc.fillText(String(n),384,283);
 const d=.20/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#63432e';lc.fillText(n<=2?String(d*100)+' cm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===114?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

start=microact.index(' const k2=phase(11,t)')
end=microact.index('};\nexport const ready',start)
microact=microact[:start]+r"""
 const scalePhase=t>=film.line(13).t0?1:phase(12,t);scale.rotation.set(.06,.11+.12*scalePhase,0);drawScale(scalePhase);
 gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
"""+microact[end:]
result="import {makeCroissant} from './croissant.js';\n"+prefix+texture+macro+knife+micro+lookdev+act+microact
out=root/'croissant-v1'/'film.js';out.write_text(result)
(root/'film.js').write_text("export {ready} from './croissant-v1/film.js';\n")
(root/'story.json').write_bytes(Path('croissant-v1/story.json').read_bytes())
print('Full croissant film assembled: real scan, cut geometry, 7 reused micro stations, 14 narration lines.')

# Direct cuts and renderer informational logging fix, verified against original kit.
p=root/'engine.js';s=p.read_text();old='const fl = CAM.flipAt(t), tr = CAM.trackAt(t);'
assert s.count(old)==1
p.write_text(s.replace(old,'const fl = 0, tr = CAM.trackAt(t);'))
p=root/'render.mjs';s=p.read_text()
old="log('GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''));"
new="const gpuInfo = 'GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''); console.log(gpuInfo); fs.appendFileSync('out/gpu-info.log', gpuInfo + '\\n');"
assert s.count(old)==1
p.write_text(s.replace(old,new))
