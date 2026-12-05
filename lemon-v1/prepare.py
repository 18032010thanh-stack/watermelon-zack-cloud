from pathlib import Path
import json,math
root=Path('production');out=root/'lemon-v1'
source=Path('croissant-v1/croissant.js').read_text()
source=source.replace("loadAsync('./croissant-v1/assets/croissant.gltf')","loadAsync('./lemon-v1/assets/lemon.gltf')").replace('factor=.20/','factor=.08/').replace("const cuts=[left,(left+right)/2,(left+3*right)/4,(left+7*right)/8,right]","const cuts=[left,(left+right)/2,right]").replace("si<4;si++","si<2;si++").replace("if(si<3)group.add","if(si<1)group.add").replace("clearcoat:.32","clearcoat:.17").replace("clearcoatRoughness:.29","clearcoatRoughness:.36").replace("export async function makeCroissant","export async function makeLemon")
# Replace only the illustrative cut surface, keeping scanned outside.
start=source.index('function pastryMaterial(){');end=source.index('export async function makeLemon',start)
source=source[:start]+r"""
function pastryMaterial(){
 const c=document.createElement('canvas');c.width=c.height=1024;const ctx=c.getContext('2d');
 const cx=512,cy=512,R=512;
 ctx.fillStyle='#e7ba32';ctx.fillRect(0,0,1024,1024);
 ctx.fillStyle='#fff4c1';ctx.beginPath();ctx.arc(cx,cy,R*.94,0,Math.PI*2);ctx.fill();
 let seed=325;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 const n=9;
 for(let j=0;j<n;j++){
  const a=j*Math.PI*2/n+.026,b=(j+1)*Math.PI*2/n-.026;
  ctx.save();ctx.beginPath();ctx.moveTo(cx+Math.cos(a)*55,cy+Math.sin(a)*55);ctx.arc(cx,cy,R*.87,a,b);ctx.lineTo(cx+Math.cos(b)*55,cy+Math.sin(b)*55);ctx.arc(cx,cy,55,b,a,true);ctx.closePath();ctx.clip();
  const g=ctx.createRadialGradient(cx,cy,30,cx,cy,R*.9);g.addColorStop(0,'#fff3a6');g.addColorStop(.55,'#e9c34a');g.addColorStop(1,'#e6b532');ctx.fillStyle=g;ctx.fillRect(0,0,1024,1024);
  for(let i=0;i<580;i++){const theta=a+rand()*(b-a),r=65+rand()*380;ctx.save();ctx.translate(cx+Math.cos(theta)*r,cy+Math.sin(theta)*r);ctx.rotate(theta);ctx.fillStyle=i%3?'rgba(255,246,182,.38)':'rgba(171,114,30,.21)';ctx.beginPath();ctx.ellipse(0,0,5+rand()*15,2+rand()*4,0,0,Math.PI*2);ctx.fill();ctx.restore()}
  ctx.restore();
 }
 ctx.fillStyle='#fff4cc';ctx.beginPath();ctx.arc(cx,cy,53,0,Math.PI*2);ctx.fill();
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;
 return new T.MeshPhysicalMaterial({map:tex,roughness:.41,clearcoat:.24,clearcoatRoughness:.26,side:T.DoubleSide});
}
"""+source[end:]
(out/'lemon.js').write_text(source)
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
knife=bread[bread.index('const blade=group(scene);'):bread.index('const crumbs=[];')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
coffee=Path('coffee-v1/prepare.py').read_text();mol=coffee[coffee.index("const mol=await"):coffee.index("const mixCaffeine=")].replace("coffee-v1","lemon-v1")
macro=r"""
import {makeLemon} from './lemon.js';
const metal=std('#e1e6ea',.22,.82),handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.54,.54,.52),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.25,.022,.20),std('#9b825e',.82,0),V(0,.761,0));
const scanned=await makeLemon(film),{root:lemon,slices,whole,height,cuts}=scanned;lemon.position.set(0,.773,0);scene.add(lemon);contactShadow(scene,0,.773,0,.065);
film.subject('lemon',{c:[0,.773+height*.53,0],r:.071});
"""
cells=r"""
// Schematic citrus segment and juice vesicles, not microscopy.
const cells=station(0,'cells',.31),pith=matte('#f5e9b4');
const juice=new T.MeshPhysicalMaterial({color:0xf7d65e,roughness:.31,clearcoat:.35,transparent:true,opacity:.88});
const wedge=new T.Shape();wedge.moveTo(0,-.25);wedge.quadraticCurveTo(.29,-.12,.28,.19);wedge.quadraticCurveTo(0,.29,-.28,.19);wedge.quadraticCurveTo(-.29,-.12,0,-.25);
mesh(cells,new T.ExtrudeGeometry(wedge,{depth:.045,bevelEnabled:true,bevelSize:.008,bevelThickness:.008}),pith,V(0,0,-.06));
for(let i=0;i<55;i++){const row=Math.floor(i/9),col=i%9,y=-.14+row*.057,x=(col-4)*.053*(.6+row*.09);if(Math.abs(x)>.25)continue;const v=ball(cells,V(x,y,.018+.018*hash(i+43)),.035,juice);v.scale.set(.018,.045,.027);v.rotation.z=-x*2.8+.14*(hash(i+77)-.5)}
const cell=station(1,'cell',.25);
for(let i=0;i<9;i++){const a=(i-4)*.12,v=ball(cell,V((i-4)*.043,.025+.035*Math.cos(i),.025*(i%2)),.07,juice);v.scale.set(.034,.115,.043);v.rotation.z=a;const stem=rod(cell,V((i-4)*.043,-.04,0),V((i-4)*.024,-.18,-.03),.008,pith)}
const O=matte('#dc534b'),H=matte('#f4f3e9'),C=matte('#424b55'),N=matte('#416ab3'),bond=matte('#a6a5a1');
"""
act=r"""
const acid=station(2,'citric',.32),acidModel=molecule(acid,.078);
film.act=t=>{
 const k=clamp(film.k(1,t)),split=smooth(clamp((k-.49)/.35));whole.visible=t<film.line(1).t0||k<.49;
 slices.forEach((g,i)=>{g.visible=!whole.visible;g.position.set((i===0?-1:1)*.026*split,0,0)});
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(cuts[1],.773+height+.024-(height+.023)*down+(height+.023)*up,0);
 blade.scale.setScalar(.58);blade.visible=t>=film.line(1).t0&&t<film.line(2).t0;
 cells.rotation.y=.20*phase(2,t);cell.rotation.y=.27*phase(3,t);acidModel.rotation.y=.46*phase(5,t);
 cloud.material.opacity=.50;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=phase(10,t);scale.rotation.set(.15,.4+.2*q,.1);cubes.forEach((m,j)=>{m.material.color.set(j===6?'#b4772a':'#31577b');m.material.opacity=.30+.6*clamp(q*7-j+1);m.scale.setScalar(1-.20*q)});
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+knife+cells+mol+micro+act)
(root/'film.js').write_text("export {ready} from './lemon-v1/film.js';\n")
(root/'story.json').write_bytes(Path('lemon-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.08/1.616255e-35))==112
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','bbd6eb'),('58abc5','638fb9')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);print('Palette replacements:',n)
