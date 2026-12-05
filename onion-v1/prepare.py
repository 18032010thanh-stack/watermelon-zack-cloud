from pathlib import Path
import json,math
root=Path('production');out=root/'onion-v1'
source=Path('croissant-v1/croissant.js').read_text()
source=source.replace("loadAsync('./croissant-v1/assets/croissant.gltf')","loadAsync('./onion-v1/assets/onion.gltf')").replace('factor=.20/','factor=.08/').replace("const cuts=[left,(left+right)/2,(left+3*right)/4,(left+7*right)/8,right]","const cuts=[left,(left+right)/2,right]").replace("si<4;si++","si<2;si++").replace("if(si<3)group.add","if(si<1)group.add").replace("clearcoat:.32","clearcoat:.12").replace("clearcoatRoughness:.29","clearcoatRoughness:.45").replace("export async function makeCroissant","export async function makeOnion")
# Replace only the illustrative cut surface, keeping scanned outside.
start=source.index('function pastryMaterial(){');end=source.index('export async function makeOnion',start)
source=source[:start]+r"""
function pastryMaterial(){
 const c=document.createElement('canvas');c.width=c.height=1024;const ctx=c.getContext('2d');
 ctx.fillStyle='#e7e1be';ctx.fillRect(0,0,1024,1024);
 let seed=325;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 for(let j=0;j<18;j++){const r=20+j*29;ctx.fillStyle=j%2?'#f6f2d9':'#eee9ce';ctx.strokeStyle=j%3===0?'#b7b496':'#d9d4b4';ctx.lineWidth=2.5;ctx.beginPath();ctx.ellipse(512,512,r,r*(.98+.018*Math.sin(j)),0,0,Math.PI*2);ctx.stroke()}
 for(let i=0;i<12000;i++){const a=rand()*Math.PI*2,r=rand()*510;ctx.fillStyle=i%2?'rgba(255,255,255,.12)':'rgba(128,112,70,.035)';ctx.fillRect(512+Math.cos(a)*r,512+Math.sin(a)*r,1+rand()*3,1+rand()*5)}
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;return new T.MeshPhysicalMaterial({map:tex,roughness:.40,clearcoat:.22,clearcoatRoughness:.28,side:T.DoubleSide});
}
"""+source[end:]
(out/'onion.js').write_text(source)
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
knife=bread[bread.index('const blade=group(scene);'):bread.index('const crumbs=[];')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
coffee=Path('coffee-v1/prepare.py').read_text();mol=coffee[coffee.index("const mol=await"):coffee.index("const mixCaffeine=")].replace("coffee-v1","onion-v1").replace("({1:H,6:C,7:N,8:O})","({1:H,6:C,7:N,8:O,16:S})")
macro=r"""
import {makeOnion} from './onion.js';
const metal=std('#e1e6ea',.22,.82),handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.54,.54,.52),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.18,.016,.15),std('#9b825e',.82,0),V(0,.764,0));
const scanned=await makeOnion(film),{root:onion,slices,whole,height,cuts}=scanned;onion.position.set(0,.773,0);scene.add(onion);contactShadow(scene,0,.773,0,.065);
film.subject('onion',{c:[0,.773+height*.53,0],r:.052});
"""
cells=r"""
// Schematic concentric onion layers and disrupted plant cells.
const cells=station(0,'layers',.31),layerMat=new T.MeshPhysicalMaterial({color:0xf2eacb,roughness:.43,clearcoat:.22});
for(let i=0;i<8;i++){const r=.037+i*.032;const g=new T.TorusGeometry(r,.010,12,72);mesh(cells,g,layerMat,V(0,0,-i*.001))}
const cell=station(1,'cells',.27),wall=matte('#b9b99b'),fluid=wet('#e8e1bc');
for(let i=0;i<12;i++){const row=Math.floor(i/4),col=i%4,x=(col-1.5)*.111,y=(row-1)*.115-.035;const v=mesh(cell,new T.BoxGeometry(.104,.109,.046),fluid,V(x,y,-.025));const ring=new T.EdgesGeometry(v.geometry);const edge=new T.LineSegments(ring,new T.LineBasicMaterial({color:0x8f9677}));edge.position.copy(v.position);cell.add(edge)}
const vapor=group(cell);for(let i=0;i<20;i++){const m=ball(vapor,V((hash(i+50)-.5)*.33,.03+hash(i+77)*.23,.05+hash(i+90)*.05),.009,wet('#cca43a'));m.userData.phase=hash(i+333)}
const O=matte('#dc534b'),H=matte('#f4f3e9'),C=matte('#424b55'),N=matte('#416ab3'),S=matte('#e9bf39'),bond=matte('#a6a5a1');
"""
act=r"""
const acid=station(2,'factor',.32),acidModel=molecule(acid,.078);
film.act=t=>{
 const k=clamp(film.k(1,t)),split=smooth(clamp((k-.49)/.35));whole.visible=t<film.line(1).t0||k<.49;
 slices.forEach((g,i)=>{g.visible=!whole.visible;g.position.set((i===0?-1:1)*.026*split,0,0)});
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(cuts[1],.773+height+.024-(height+.023)*down+(height+.023)*up,0);
 blade.scale.setScalar(.58);blade.visible=t>=film.line(1).t0&&t<film.line(2).t0;
 cells.rotation.y=.20*phase(2,t);cell.rotation.y=.18*phase(3,t);vapor.children.forEach((m,i)=>{const k=(phase(3,t)+m.userData.phase)%1;m.position.y=.02+k*.22;m.position.x=(hash(i+50)-.5)*(.25+k*.10);m.scale.setScalar(.009*Math.sin(Math.PI*k))});acidModel.rotation.y=.46*phase(5,t);
 cloud.material.opacity=.50;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=phase(10,t);scale.rotation.set(.15,.4+.2*q,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#b4772a':'#234f58');m.material.opacity=.30+.6*clamp(q*7-j+1);m.scale.setScalar(1-.20*q)});
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+knife+cells+mol+micro+act)
(root/'film.js').write_text("export {ready} from './onion-v1/film.js';\n")
(root/'story.json').write_bytes(Path('onion-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.08/1.616255e-35))==112
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','c1d7d9'),('58abc5','527e86')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);print('Palette replacements:',n)
