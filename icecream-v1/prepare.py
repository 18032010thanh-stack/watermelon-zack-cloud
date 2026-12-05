from pathlib import Path
import json,math
root=Path('production');out=root/'icecream-v1'
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
# Replace carbon nucleon cluster with oxygen-16; preserve existing proton scene.
start=micro.index('const coords=');end=micro.index('const proton=station',start)
micro=micro[:start]+r"""
const coords=[];
for(let i=0;i<16;i++){const z=1-2*(i+.5)/16,a=i*Math.PI*(3-Math.sqrt(5)),r=.104;coords.push([r*Math.sqrt(1-z*z)*Math.cos(a),r*Math.sqrt(1-z*z)*Math.sin(a),r*z])}
coords.forEach((xyz,i)=>{const p=V(...xyz);nucleons.push({p,m:ball(nucleus,p,.065,i%2?wet('#899db3'):wet('#d96c5a'))})});
if(nucleons.length!==16)throw Error('Oxygen-16 must contain 16 nucleons');
"""+micro[end:]
macro=r"""
import {iceCream} from './icecream.js';
const cone=iceCream();cone.position.set(0,.78,0);scene.add(cone);
const holder=std('#ded8cc',.44,0);
mesh(scene,new T.CylinderGeometry(.045,.055,.024,64),holder,V(0,.762,0));
mesh(scene,new T.CylinderGeometry(.022,.037,.067,64),holder,V(0,.80,0));
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.56,.51,.49),apron:0x95633e}));
contactShadow(scene,0,.751,0,.06);
film.subject('cone',{c:[0,.895,0],r:.112});
film.subject('scoop',{c:[0,.97,0],r:.041});
const structure=station(0,'structure',.32),creamMat=matte('#f5e6cc'),ice=new T.MeshPhysicalMaterial({color:0x9dd6f4,roughness:.24,clearcoat:.6,transparent:true,opacity:.83}),fat=wet('#e9c471'),airMat=new T.MeshPhysicalMaterial({color:0xc5d4e6,roughness:.25,transparent:true,opacity:.23,depthWrite:false});
mesh(structure,new T.BoxGeometry(.48,.44,.09),creamMat,V(0,0,-.07));
for(let i=0;i<24;i++){const p=V((hash(i+21)-.5)*.43,(hash(i+73)-.5)*.39,.008+hash(i+90)*.025);const m=i%3===0?ball(structure,p,.025+hash(i+12)*.021,fat):i%3===1?ball(structure,p,.040+hash(i+12)*.012,airMat):mesh(structure,new T.IcosahedronGeometry(.033+hash(i+2)*.02,0),ice,p);m.rotation.y=hash(i+11)*TAU}
const crystals=station(1,'crystals',.32);
for(let j=0;j<6;j++){const a=TAU*j/6;const p=V(.12*Math.cos(a),.12*Math.sin(a),0);const m=mesh(crystals,new T.IcosahedronGeometry(.091,0),ice,p);m.scale.set(.65,1.25,.65);m.rotation.z=a}
mesh(crystals,new T.IcosahedronGeometry(.085,0),ice);
const water=station(2,'water',.30),molecule=group(water),O=wet('#dc4c42'),H=matte('#f7f6f1'),bond=matte('#a6a5a1');
ball(molecule,V(),.085,O);
const ang=104.5*Math.PI/360;for(const sign of [-1,1]){const p=V(sign*.18*Math.sin(ang),-.18*Math.cos(ang),0);ball(molecule,p,.049,H);rod(molecule,V(),p,.014,bond)}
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
const dimMat=new T.MeshStandardMaterial({color:0x49365d,roughness:.44,metalness:0});
const activeMat=new T.MeshPhysicalMaterial({color:0xc47f31,roughness:.28,clearcoat:.35});
mesh(scale,new T.BoxGeometry(.49,.014,.018),dimMat,V(0,.043,0));
const activeBar=mesh(scale,new T.BoxGeometry(.49,.037,.038),activeMat,V(0,-.045,0));
for(const x of [-.245,.245])mesh(scale,new T.BoxGeometry(.012,.060,.021),dimMat,V(x,.043,0));
for(let j=1;j<8;j++)mesh(scale,new T.BoxGeometry(.005,.022,.013),dimMat,V(-.245+j*.49/8,.043,0));
const labelTex=texture((c,s)=>c.clearRect(0,0,s,s),768);
const lc=labelTex.image.getContext('2d');
const label=new T.Sprite(new T.SpriteMaterial({map:labelTex,transparent:true,depthTest:false,depthWrite:false}));
label.position.set(0,.19,.015);label.scale.set(.55,.55,1);label.renderOrder=8;scale.add(label);
const steps=[0,1,2,10,50,100,111,112];let lastStep=-1;
const sup='⁰¹²³⁴⁵⁶⁷⁸⁹';
function drawScale(k){
 const j=Math.min(steps.length-1,Math.floor(k*steps.length)),n=steps[j];
 if(n!==lastStep){
 lastStep=n;lc.clearRect(0,0,768,768);lc.textAlign='center';lc.textBaseline='middle';
 lc.fillStyle='#49365d';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#49365d';lc.fillText(String(n),384,283);
 const d=.076/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#49365d';lc.fillText(n<=2?String(d*1000)+' mm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===112?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

act=r"""
film.act=t=>{
 cone.rotation.y=.3+.6*phase(0,t)+.25*phase(1,t);
 structure.rotation.y=.22*phase(2,t);crystals.rotation.y=.37*phase(3,t);molecule.rotation.y=.60*phase(5,t);
 cloud.material.opacity=.52;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.30*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=t>=film.line(11).t0?1:phase(10,t);scale.rotation.set(.06,.11+.12*q,0);drawScale(q);gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+micro+lookdev+act)
(root/'film.js').write_text("export {ready} from './icecream-v1/film.js';\n")
(root/'story.json').write_bytes(Path('icecream-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.076/1.616255e-35))==112
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','ded1e9'),('58abc5','917ea8')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);assert n>0;print('Palette replacements:',n)

# Preserve camera tracking, disable the full-screen flip.
p=root/'engine.js';s=p.read_text();old='const fl = CAM.flipAt(t), tr = CAM.trackAt(t);'
assert s.count(old)==1
p.write_text(s.replace(old,'const fl = 0, tr = CAM.trackAt(t);'))
# The original render.mjs logs renderer identification into its error-scanned log.
# Route ONLY that informational record to a separate file; retain all real errors.
p=root/'render.mjs';s=p.read_text()
old="log('GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''));"
new="const gpuInfo = 'GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''); console.log(gpuInfo); fs.appendFileSync('out/gpu-info.log', gpuInfo + '\\n');"
assert s.count(old)==1, 'Unexpected original GPU logging implementation'
p.write_text(s.replace(old,new))
print('Renderer information separated; original QA error predicates unchanged.')
