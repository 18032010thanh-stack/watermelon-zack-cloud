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
 const k=phase(10,t);scale.rotation.set(.15,.4+.2*k,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#aa5b19':'#60402d');m.material.opacity=.22+.72*clamp(k*7-j+1);m.scale.setScalar(1-.35*k)});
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
