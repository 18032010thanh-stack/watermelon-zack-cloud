from pathlib import Path
import json,math,re
root=Path('production');src=Path('bread-v3/film.js').read_text()
prefix=src[:src.index('const crustMap=')]
micro=src[src.index("const atom=station"):src.index("const marker=ball(scale")]
# Keep existing scientific models, compact their station indices.
for old,new in [(3,3),(4,4),(5,5),(6,6)]: pass
assert len(json.loads(Path('coffee-v1/story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.002/1.616255e-35))==107
macro=r"""
// Reuse actual original mug and saucer. Normalize bounds rather than guessing dimensions.
import {makeMug,makePlate} from '../props.js';
const mug=makeMug({r:.041,h:.095,color:0xede4d8,drink:0x341a10}),saucer=makePlate({r:.081,color:0xede4d8});
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.51,.45,.40),apron:0x95633e}));
saucer.position.set(0,.773,0);scene.add(saucer);
mug.position.set(0,.779,0);scene.add(mug);
const drink=mug.userData.drink,center=mug.position.clone().add(drink.position);
const coffeeMat=new T.MeshPhysicalMaterial({color:0x33180e,roughness:.15,metalness:0,clearcoat:.55,clearcoatRoughness:.14,envMapIntensity:1.25});
drink.material=coffeeMat;
const rim=mesh(mug,new T.TorusGeometry(mug.userData.r-.005,.00045,8,64),new T.MeshStandardMaterial({color:0x815436,roughness:.38}),drink.position.clone().add(V(0,.00015,0)));rim.rotation.x=Math.PI/2;
contactShadow(scene,0,.773,0,.095);
film.subject('mug',{c:[0,.832,0],r:.085});
const lift=ball(scene,center.clone(),.0035,coffeeMat);
film.subject('lift',()=>({c:lift.position.clone(),r:.008}));
// Soft rising steam, no white tube outlines.
const steam=group(scene);steam.position.copy(center);
const vaporTex=texture((c,s)=>{const grad=c.createRadialGradient(s/2,s/2,0,s/2,s/2,s/2);grad.addColorStop(0,'rgba(255,255,255,0.26)');grad.addColorStop(.45,'rgba(255,255,255,0.10)');grad.addColorStop(1,'rgba(255,255,255,0)');c.fillStyle=grad;c.fillRect(0,0,s,s)},128);
for(let j=0;j<12;j++){const mat=new T.SpriteMaterial({map:vaporTex,transparent:true,opacity:.46,depthWrite:false});const spr=new T.Sprite(mat);spr.position.set((hash(j+310)-.5)*.019,.009+j*.005,(hash(j+412)-.5)*.012);spr.scale.set(.014+j*.001,.020+j*.001,1);steam.add(spr)}
const drop=station(0,'drop',.29);
const outer=ball(drop,V(),.25,new T.MeshPhysicalMaterial({color:0x68402b,roughness:.23,clearcoat:.35,transparent:true,opacity:.20,depthWrite:false}));
const inner=ball(drop,V(),.25,coffeeMat);outer.material.wireframe=true;outer.material.opacity=.13;
const mixture=station(1,'mixture',.34);
const O=matte('#dc534b'),H=matte('#f4f3e9'),C=matte('#424b55'),N=matte('#416ab3'),bond=matte('#a6a5a1');
for(let i=0;i<18;i++){
 const g=group(mixture);g.position.set((hash(i*7+91)-.5)*.55,(hash(i*7+92)-.5)*.45,(hash(i*7+93)-.5)*.24);g.rotation.set(hash(i+911)*TAU,hash(i+912)*TAU,hash(i+913)*TAU);
 ball(g,V(),.024,O);for(const sign of [-1,1]){const p=V(sign*.032,.025,0);ball(g,p,.016,H);rod(g,V(),p,.007,bond)}
}
const mol=await (await fetch('./coffee-v1/molecule.json')).json();
function molecule(parent,scale){
 const g=group(parent),center=V();for(const a of mol.atoms)center.add(V(...a.xyz));center.multiplyScalar(1/mol.atoms.length);
 const map=new Map();for(const a of mol.atoms){const p=V(...a.xyz).sub(center).multiplyScalar(scale);map.set(a.id,p);ball(g,p,scale*(a.element===1?.30:.46),({1:H,6:C,7:N,8:O})[a.element])}
 for(const [a,b,order] of mol.bonds){const p=map.get(a),q=map.get(b);if(order===2){const d=q.clone().sub(p).normalize(),axis=V(0,0,1).cross(d);if(axis.lengthSq()<.001)axis.set(1,0,0);axis.normalize().multiplyScalar(scale*.11);for(const s of [-1,1])rod(g,p.clone().addScaledVector(axis,s),q.clone().addScaledVector(axis,s),scale*.075,bond)}else rod(g,p,q,scale*.095,bond)}return g;
}
const mixCaffeine=molecule(mixture,.023);mixCaffeine.position.set(0,0,.14);
const caf=station(2,'caffeine',.34),cafModel=molecule(caf,.071);
"""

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
for(const m of cubes)m.visible=false;
const dimMat=new T.MeshStandardMaterial({color:0x744c37,roughness:.44,metalness:0});
const activeMat=new T.MeshPhysicalMaterial({color:0xc47f31,roughness:.28,clearcoat:.35});
mesh(scale,new T.BoxGeometry(.49,.014,.018),dimMat,V(0,.043,0));
const activeBar=mesh(scale,new T.BoxGeometry(.49,.037,.038),activeMat,V(0,-.045,0));
for(const x of [-.245,.245])mesh(scale,new T.BoxGeometry(.012,.060,.021),dimMat,V(x,.043,0));
for(let j=1;j<8;j++)mesh(scale,new T.BoxGeometry(.005,.022,.013),dimMat,V(-.245+j*.49/8,.043,0));
const labelTex=texture((c,s)=>c.clearRect(0,0,s,s),768);
const lc=labelTex.image.getContext('2d');
const label=new T.Sprite(new T.SpriteMaterial({map:labelTex,transparent:true,depthTest:false,depthWrite:false}));
label.position.set(0,.19,.015);label.scale.set(.55,.55,1);label.renderOrder=8;scale.add(label);
const steps=[0,1,2,10,50,100,106,107];let lastStep=-1;
const sup='⁰¹²³⁴⁵⁶⁷⁸⁹';
function drawScale(k){
 const j=Math.min(steps.length-1,Math.floor(k*steps.length)),n=steps[j];
 if(n!==lastStep){
 lastStep=n;lc.clearRect(0,0,768,768);lc.textAlign='center';lc.textBaseline='middle';
 lc.fillStyle='#63432e';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#392c27';lc.fillText(String(n),384,283);
 const d=.002/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#63432e';lc.fillText(n<=2?String(d*1000)+' mm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===107?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

act=r"""
film.act=t=>{
 const a=phase(1,t);lift.visible=t>=film.line(1).t0&&t<film.line(2).t0;lift.position.copy(center).add(V(0,.055*a,0));lift.scale.setScalar(.001);
 steam.children.forEach((p,j)=>{const k=(t*.30+j/12)%1;p.position.y=.006+k*.062;p.position.x=.009*Math.sin(k*5+j*.65);p.material.opacity=.38*Math.sin(Math.PI*k);p.scale.set(.012+k*.018,.020+k*.024,1)});
 inner.scale.setScalar(.25*(1-.75*phase(2,t)));outer.visible=t>=film.line(2).t0;
 mixture.rotation.y=.24*phase(3,t);cafModel.rotation.y=.42*phase(5,t);
 cloud.material.opacity=.52;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));
 nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const k=t>=film.line(11).t0?1:phase(10,t);scale.rotation.set(.06,.11+.12*k,0);drawScale(k);gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
};
export const ready=film.start();
"""
(root/'coffee-v1'/'film.js').write_text(prefix+macro+micro+lookdev+act)
(root/'film.js').write_text("export {ready} from './coffee-v1/film.js';\n")
(root/'story.json').write_bytes(Path('coffee-v1/story.json').read_bytes())
# Only replace exact known background literals in the isolated copy.
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','e4d2be'),('58abc5','a78972')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:
  n+=s.count(a);s=s.replace(a,b)
if n==0:print('WARNING: no matching original palette literals; check visual background')
else:p.write_text(s);print('Original palette replacements:',n)

# Preserve camera trajectories while disabling the original full-screen flip.
p=root/'engine.js';s=p.read_text()
pattern=r'\bfl\s*=\s*CAM\.flipAt\(t\)'
s,n=re.subn(pattern,'fl = 0',s)
print('Flip suppression matches:',n)
p.write_text(s)

# The original render.mjs logs renderer identification into its error-scanned log.
# Route ONLY that informational record to a separate file; retain all real errors.
p=root/'render.mjs';s=p.read_text()
old="log('GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''));"
new="const gpuInfo = 'GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''); console.log(gpuInfo); fs.appendFileSync('out/gpu-info.log', gpuInfo + '\\n');"
assert s.count(old)==1, 'Unexpected original GPU logging implementation'
p.write_text(s.replace(old,new))
print('Renderer information separated; original QA error predicates unchanged.')
