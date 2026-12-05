from pathlib import Path
import json,math
root=Path('production');out=root/'icecream-v1'
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
# Replace carbon nucleon cluster with oxygen-16; preserve existing proton scene.
start=micro.index('const coords=');end=micro.index('const proton=station',start)
micro=micro[:start]+r"""
const coords=[];
for(let i=0;i<8;i++){const a=TAU*i/8;coords.push([.13*Math.cos(a),.13*Math.sin(a),-.064]);coords.push([.13*Math.cos(a+.30),.13*Math.sin(a+.30),.064])}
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
film.subject('cone',{c:[0,.895,0],r:.126});
film.subject('scoop',{c:[0,.97,0],r:.046});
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
act=r"""
film.act=t=>{
 cone.rotation.y=.3+.6*phase(0,t)+.25*phase(1,t);
 structure.rotation.y=.22*phase(2,t);crystals.rotation.y=.37*phase(3,t);molecule.rotation.y=.60*phase(5,t);
 cloud.material.opacity=.52;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.30*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=phase(10,t);scale.rotation.set(.15,.4+.2*q,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#ae7636':'#59436c');m.material.opacity=.30+.6*clamp(q*7-j+1);m.scale.setScalar(1-.2*q)});
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+micro+act)
(root/'film.js').write_text("export {ready} from './icecream-v1/film.js';\n")
(root/'story.json').write_bytes(Path('icecream-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.076/1.616255e-35))==112
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','ded1e9'),('58abc5','917ea8')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);assert n>0;print('Palette replacements:',n)
