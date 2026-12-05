from pathlib import Path
import json,math
root=Path('production');out=root/'energy-v1'
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
macro=r"""
import {energyCan} from './can_props.js';
const can=energyCan();scene.add(can.group);can.group.position.set(0,.75,0);
can.group.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true}});
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.48,.45,.43),apron:0x95633e}));
can.group.position.y=.75;
contactShadow(scene,0,.751,0,.06);
film.subject('can',{c:[0,.817,0],r:.078});
const dewMat=new T.MeshPhysicalMaterial({color:0xe8edf2,roughness:.12,metalness:0,clearcoat:1,transparent:true,opacity:.66,depthWrite:false});
for(let i=0;i<42;i++){const a=hash(i+533)*TAU,y=.014+hash(i+634)*.095,r=.00045+hash(i+735)*.0007;const m=ball(can.group,V(Math.cos(a)*.0266,y,Math.sin(a)*.0266),r,dewMat);m.scale.y*=1.20}
const fluid=station(0,'fluid',.32);
const amber=new T.MeshPhysicalMaterial({color:0xb87c28,roughness:.16,clearcoat:.5,transparent:true,opacity:.46,depthWrite:false,side:T.DoubleSide});
const glass=new T.MeshPhysicalMaterial({color:0xb8d3e9,roughness:.12,clearcoat:.9,transparent:true,opacity:.14,depthWrite:false,side:T.DoubleSide});
mesh(fluid,new T.CylinderGeometry(.17,.17,.45,64,1,true),amber);
mesh(fluid,new T.CircleGeometry(.17,64),amber,V(0,.225,0)).rotation.x=-Math.PI/2;
mesh(fluid,new T.TorusGeometry(.17,.005,12,64),glass,V(0,.225,0)).rotation.x=Math.PI/2;
const bubbles=[],bubbleMat=new T.MeshPhysicalMaterial({color:0xf5e4bb,roughness:.10,clearcoat:1,transparent:true,opacity:.6,depthWrite:false});
for(let i=0;i<34;i++){const a=hash(i+11)*TAU,r=.15*Math.sqrt(hash(i+21)),m=ball(fluid,V(r*Math.cos(a),-.22+hash(i+31)*.44,r*Math.sin(a)),.006+hash(i+41)*.012,bubbleMat);bubbles.push(m)}
const bubble=station(1,'bubble',.27),outer=ball(bubble,V(),.23,new T.MeshPhysicalMaterial({color:0xdde5f1,roughness:.10,clearcoat:1,transparent:true,opacity:.22,depthWrite:false}));
const inner=ball(bubble,V(),.23,new T.MeshPhysicalMaterial({color:0xf5dcb1,roughness:.14,clearcoat:1,transparent:true,opacity:.65,depthWrite:false}));
const rim=mesh(bubble,new T.TorusGeometry(.23,.004,8,72),matte('#f3e8cb'));rim.rotation.y=.16;
const co2=station(2,'co2',.31),molecule=group(co2),O=matte('#d84137'),C=matte('#333b45'),bond=matte('#a6a5a1');
ball(molecule,V(),.072,C);
for(const sign of [-1,1]){
 const p=V(sign*.185,0,0);ball(molecule,p,.083,O);
 for(const y of [-.016,.016])rod(molecule,V(0,y,0),V(p.x,y,0),.009,bond);
}
"""
act=r"""
film.act=t=>{
 can.group.rotation.y=.25+phase(0,t)*.85+phase(1,t)*.35;
 bubbles.forEach((m,i)=>{const k=(t*.38+hash(i+31))%1;m.position.y=-.22+k*.44;m.scale.setScalar((.006+hash(i+41)*.012)*(.65+.65*k))});
 const b=phase(3,t);inner.scale.setScalar(.23*Math.pow(.5,3*b));rim.rotation.y=.16+.16*b;
 molecule.rotation.y=.50*phase(5,t);cloud.material.opacity=.52;cloud.material.size=.024;
 cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=phase(10,t);scale.rotation.set(.15,.4+.2*q,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#edbc62':'#f0e5ca');m.material.opacity=.30+.6*clamp(q*7-j+1);m.scale.setScalar(1-.2*q)});
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+micro+act)
(root/'film.js').write_text("export {ready} from './energy-v1/film.js';\n")
(root/'story.json').write_bytes(Path('energy-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.001/1.616255e-35))==106
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','c4cbdd'),('58abc5','45546e')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);assert n>0;print('Palette replacements:',n)
