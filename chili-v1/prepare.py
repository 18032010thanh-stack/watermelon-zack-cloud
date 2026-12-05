from pathlib import Path
import json, math
root=Path('production');out=root/'chili-v1'
source=Path('croissant-v1/croissant.js').read_text()
source=source.replace("loadAsync('./croissant-v1/assets/croissant.gltf')","loadAsync('./chili-v1/pepper.glb')").replace('factor=.20/','factor=.12/')
source=source.replace("const cuts=[left,(left+right)/2,(left+3*right)/4,(left+7*right)/8,right]","const cuts=[left,(left+right)/2,right]")
source=source.replace("si<4;si++","si<2;si++").replace("if(si<3)group.add","if(si<1)group.add")
source=source.replace("const pastry=pastryMaterial()","const pastry=new T.MeshPhysicalMaterial({color:0xe89861,roughness:.55,clearcoat:.18,side:T.DoubleSide})")
source=source.replace("const shape=new T.Shape(h);const geo=new T.ShapeGeometry(shape);","""const shape=new T.Shape(h);
 const c=h.reduce((a,b)=>a.add(b),new T.Vector2()).multiplyScalar(1/h.length);
 shape.holes.push(new T.Path(h.map(v=>v.clone().lerp(c,.19)).reverse()));const geo=new T.ShapeGeometry(shape);""")
source=source.replace("clearcoat:.32","clearcoat:.30").replace("export async function makeCroissant","export async function makePepper")
# Select a single source mesh when the asset has multiple separated peppers.
# If peppers are combined into one mesh, isolate the largest connected welded island.
selector=r"""
const root0=gltf.scene;root0.updateMatrixWorld(true);
const originals=[];root0.traverse(o=>{if(o.isMesh)originals.push(o)});
const candidates=[];
for(const o of originals){
 const geo=o.geometry.clone();geo.applyMatrix4(o.matrixWorld);
 const p=geo.attributes.position,idx=geo.index;const count=idx?idx.count:p.count;
 const parent=Array.from({length:p.count},(_,i)=>i);
 const find=i=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i]}return i};
 const join=(a,b)=>{a=find(a);b=find(b);if(a!==b)parent[b]=a};
 const seen=new Map();
 for(let i=0;i<p.count;i++){const key=[p.getX(i),p.getY(i),p.getZ(i)].map(x=>Math.round(x*1e6)).join(',');if(seen.has(key))join(i,seen.get(key));else seen.set(key,i)}
 for(let k=0;k<count;k+=3){const ids=[0,1,2].map(j=>idx?idx.getX(k+j):k+j);join(ids[0],ids[1]);join(ids[1],ids[2])}
 const islands=new Map();
 for(let k=0;k<count;k+=3){const ids=[0,1,2].map(j=>idx?idx.getX(k+j):k+j);const key=find(ids[0]);if(!islands.has(key))islands.set(key,[]);islands.get(key).push(...ids)}
 for(const ids of islands.values()){if(ids.length<150)continue;
  const g=new T.BufferGeometry();
  for(const name of ['position','normal','uv']){const a=geo.attributes[name];if(!a)continue;const v=[];for(const i of ids)for(let j=0;j<a.itemSize;j++)v.push(a.array[i*a.itemSize+j]);g.setAttribute(name,new T.Float32BufferAttribute(v,a.itemSize))}
  g.computeBoundingBox();const s=g.boundingBox.getSize(new T.Vector3());candidates.push({g,m:o.material,length:Math.max(s.x,s.y,s.z)});
 }
}
candidates.sort((a,b)=>b.length-a.length);
if(!candidates.length)throw Error('No source pepper geometry');
const selected=candidates[0],isolated=new T.Group();isolated.add(new T.Mesh(selected.g,selected.m));
// Retain disconnected small source parts immediately adjacent to the selected pepper (e.g. stem).
const selectedBounds=selected.g.boundingBox, margin=selected.length*.085;
for(const part of candidates.slice(1)){
 if(part.length>selected.length*.46||part.length<selected.length*.045)continue;
 const box=part.g.boundingBox;
 if(selectedBounds.clone().expandByScalar(margin).intersectsBox(box))isolated.add(new T.Mesh(part.g,part.m));
}
gltf.scene=isolated;
"""
source=source.replace("gltf.scene.updateMatrixWorld(true);",selector+"\ngltf.scene.updateMatrixWorld(true);",1)

(out/'pepper.js').write_text(source)
bread=Path('bread-v3/film.js').read_text()
prefix=bread[:bread.index('const crustMap=')]
knife=bread[bread.index('const blade=group(scene);'):bread.index('const crumbs=[];')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
coffee=Path('coffee-v1/prepare.py').read_text()
mol=coffee[coffee.index("const mol=await"):coffee.index("const mixCaffeine=")].replace("coffee-v1","chili-v1")
macro=r"""
import {makePepper} from './pepper.js';
const metal=std('#e1e6ea',.22,.82),handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.54,.54,.52),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.24,.016,.17),std('#9b825e',.82,0),V(0,.764,0));
const scanned=await makePepper(film),{root:pepper,slices,whole,height,cuts}=scanned;
pepper.position.set(0,.773,0);scene.add(pepper);contactShadow(scene,0,.773,0,.095);
film.subject('pepper',{c:[0,.773+height*.54,0],r:.063});
"""
anatomy=r"""
// Schematic cross-section: thin fleshy wall, hollow chamber, placental tissue and seeds.
const section=station(0,'section',.30);
const red=std('#bd2426',.38,0),flesh=std('#e47556',.56,0),placental=matte('#eac59b'),seed=std('#f2dfad',.55,0);
const outline=new T.Shape(),hole=new T.Path();
for(let i=0;i<=64;i++){const a=i/64*TAU,r=.24*(1+.05*Math.cos(a*3));const x=r*Math.cos(a),y=r*.77*Math.sin(a);if(!i)outline.moveTo(x,y);else outline.lineTo(x,y)}
for(let i=0;i<=64;i++){const a=-i/64*TAU,r=.195*(1+.05*Math.cos(a*3));const x=r*Math.cos(a),y=r*.77*Math.sin(a);if(!i)hole.moveTo(x,y);else hole.lineTo(x,y)}
outline.closePath();hole.closePath();outline.holes.push(hole);
mesh(section,new T.ExtrudeGeometry(outline,{depth:.085,bevelEnabled:true,bevelSize:.009,bevelThickness:.008,bevelSegments:2}),[flesh,red],V(0,0,-.08));
const rib=group(section);for(let i=0;i<3;i++){const a=TAU*i/3;rod(rib,V(),V(.18*Math.cos(a),.14*Math.sin(a),-.015),.018,placental)}
for(let i=0;i<15;i++){const a=TAU*(i%3)/3,r=.045+.09*hash(i+34);const p=V(r*Math.cos(a)+.018*(hash(i+103)-.5),r*.8*Math.sin(a),.01+.018*hash(i+61));const m=ball(rib,p,.020,seed);m.scale.set(.019,.013,.005);m.rotation.z=a+.4}
const tissue=station(1,'placenta',.25);
for(let i=0;i<12;i++){const p=V((hash(i+234)-.5)*.27,(hash(i+345)-.5)*.21,(hash(i+456)-.5)*.08);ball(tissue,p,.064,placental)}
for(let i=0;i<9;i++){const m=ball(tissue,V((hash(i+67)-.5)*.24,(hash(i+78)-.5)*.20,.075),.024,seed);m.scale.set(.022,.017,.006)}
const O=matte('#dc534b'),H=matte('#f4f3e9'),C=matte('#424b55'),N=matte('#416ab3'),bond=matte('#a6a5a1');
"""
act=r"""
const cap=station(2,'capsaicin',.37),capModel=molecule(cap,.042);
film.act=t=>{
 const k=clamp(film.k(1,t)),split=smooth(clamp((k-.49)/.35));
 whole.visible=t<film.line(1).t0||k<.49;
 slices.forEach((g,i)=>{g.visible=!whole.visible;g.position.set((i===0?-1:1)*.029*split,0,0)});
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(cuts[1],.773+height+.024-(height+.023)*down+(height+.023)*up,0);
 blade.scale.setScalar(.68);blade.visible=t>=film.line(1).t0&&t<film.line(2).t0;
 section.rotation.y=.24*phase(2,t);tissue.rotation.y=.20*phase(3,t);capModel.rotation.y=.45*phase(5,t);
 cloud.material.opacity=.52;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=phase(10,t);scale.rotation.set(.15,.4+.2*q,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#c98d38':'#366d61');m.material.opacity=.30+.6*clamp(q*7-j+1);m.scale.setScalar(1-.20*q)});
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+knife+anatomy+mol+micro+act)
(root/'film.js').write_text("export {ready} from './chili-v1/film.js';\n")
(root/'story.json').write_bytes(Path('chili-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.12/1.616255e-35))==113
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','d3e7d5'),('58abc5','79a895')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:
  n+=s.count(a);s=s.replace(a,b)
p.write_text(s);print('Palette replacements:',n)
