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
const mug=makeMug(), saucer=makePlate();
function normalize(obj,width,x,y,z){
 const parent=group(scene);parent.add(obj);obj.updateMatrixWorld(true);
 const b=new T.Box3().setFromObject(obj),s=b.getSize(V()),c=b.getCenter(V());
 if(!Number.isFinite(s.x)||s.x<=0)throw Error('Empty original asset');
 const f=width/Math.max(s.x,s.z);obj.scale.multiplyScalar(f);obj.position.sub(c.multiplyScalar(f));obj.position.y+=s.y*f/2;
 parent.position.set(x,y,z);return {parent,h:s.y*f,w:width};
}
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.58,.52,.47),apron:0x95633e}));
const plate=normalize(saucer,.18,0,.773,0), cup=normalize(mug,.125,0,.773+plate.h,0);
const center=V(0,.773+plate.h+cup.h*.93,0);
const coffeeMat=new T.MeshPhysicalMaterial({color:0x33180e,roughness:.17,metalness:0,clearcoat:.43,clearcoatRoughness:.18,envMapIntensity:1.15});
const surface=mesh(scene,new T.CircleGeometry(.038,64),coffeeMat,center);surface.rotation.x=-Math.PI/2;
const rim=mesh(scene,new T.TorusGeometry(.037,.0010,8,64),new T.MeshStandardMaterial({color:0x99613c,roughness:.38}),center.clone().add(V(0,.0002,0)));rim.rotation.x=Math.PI/2;
contactShadow(scene,0,.773,0,.12);
film.subject('mug',{c:[0,.773+plate.h+cup.h*.60,0],r:.102});
const lift=ball(scene,center.clone(),.0035,coffeeMat);
const steamMat=new T.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.12,depthWrite:false});
const steam=group(scene);steam.position.copy(center);
for(let j=0;j<3;j++){const pts=[];for(let i=0;i<13;i++)pts.push(V((j-1)*.012+.004*Math.sin(i*.45+j),.006+i*.006,.003*Math.cos(i*.7+j)));const m=tube(steam,pts,.0008,steamMat);m.castShadow=false}
const drop=station(0,'drop',.29);
const outer=ball(drop,V(),.25,new T.MeshPhysicalMaterial({color:0x68402b,roughness:.23,clearcoat:.35,transparent:true,opacity:.20,depthWrite:false}));
const inner=ball(drop,V(),.25,coffeeMat);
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
act=r"""
film.act=t=>{
 const a=phase(1,t);lift.visible=t>=film.line(1).t0&&t<film.line(2).t0;lift.position.copy(center).add(V(0,.055*a,0));lift.scale.setScalar(.0035);
 steam.position.y=center.y+.009*Math.sin(t*.6);steam.rotation.y=t*.15;
 inner.scale.setScalar(.25*(1-.75*phase(2,t)));outer.visible=t>=film.line(2).t0;
 mixture.rotation.y=.24*phase(3,t);cafModel.rotation.y=.42*phase(5,t);
 cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));
 nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const k=phase(10,t);scale.rotation.set(.15,.4+.2*k,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#c98d38':'#6c4e39');m.material.opacity=.30+.6*clamp(k*7-j+1);m.scale.setScalar(1-.20*k)});
};
export const ready=film.start();
"""
(root/'coffee-v1'/'film.js').write_text(prefix+macro+micro+act)
(root/'film.js').write_text("export {ready} from './coffee-v1/film.js';\n")
(root/'story.json').write_bytes(Path('coffee-v1/story.json').read_bytes())
# Only replace exact known background literals in the isolated copy.
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','e4d2be'),('58abc5','a78972')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:
  n+=s.count(a);s=s.replace(a,b)
if n==0:print('WARNING: no matching original palette literals; check visual background')
else:p.write_text(s);print('Original palette replacements:',n)
