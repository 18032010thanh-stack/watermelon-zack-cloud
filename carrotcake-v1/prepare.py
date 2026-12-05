from pathlib import Path
import json,math
root=Path('production');out=root/'carrotcake-v1'
source=Path('croissant-v1/croissant.js').read_text()
source=source.replace("loadAsync('./croissant-v1/assets/croissant.gltf')","loadAsync('./carrotcake-v1/assets/carrotcake.gltf')").replace('factor=.20/','factor=.10/').replace("const cuts=[left,(left+right)/2,(left+3*right)/4,(left+7*right)/8,right]","const cuts=[left,(left+right)/2,right]").replace("si<4;si++","si<2;si++").replace("if(si<3)group.add","if(si<1)group.add").replace("clearcoat:.32","clearcoat:.10").replace("clearcoatRoughness:.29","clearcoatRoughness:.45").replace("export async function makeCroissant","export async function makeCake")
# Ring cake scan has two disconnected sections at the central cutting plane.
# Keep the original scan UVs and separate the cross-sectional lobes along z.
source=source.replace('function cutCap(points,x,sign,material){','function cutCapSingle(points,x,sign,material){',1)
source=source.replace('function pastryMaterial(){',r"""
function cutCap(points,x,sign,material){
 const ordered=[...points].sort((a,b)=>a.z-b.z);
 if(ordered.length<6)throw Error('Missing ring cake section');
 let maxGap=0,split=0;
 for(let i=1;i<ordered.length;i++){
   const gap=ordered[i].z-ordered[i-1].z;
   if(gap>maxGap){maxGap=gap;split=i}
 }
 const span=ordered.at(-1).z-ordered[0].z;
 if(split<3||ordered.length-split<3||maxGap<span*.09)
   throw Error('Expected two disconnected cake ring sections; inspect scan cut axis');
 const group=new T.Group();
 group.add(cutCapSingle(ordered.slice(0,split),x,sign,material));
 group.add(cutCapSingle(ordered.slice(split),x,sign,material));
 return group;
}
function pastryMaterial(){
""",1)
# Replace only the illustrative cut surface, keeping scanned outside.
start=source.index('function pastryMaterial(){');end=source.index('export async function makeCake',start)
source=source[:start]+r"""
function pastryMaterial(){
 const c=document.createElement('canvas');c.width=c.height=1024;const ctx=c.getContext('2d');
 ctx.fillStyle='#bd8952';ctx.fillRect(0,0,1024,1024);
 let seed=325;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 for(let i=0;i<12000;i++){const x=rand()*1024,y=rand()*1024;ctx.fillStyle=i%3?'rgba(109,63,29,.10)':'rgba(255,216,147,.13)';ctx.fillRect(x,y,1+rand()*6,1+rand()*5)}
 for(let i=0;i<900;i++){const x=rand()*1024,y=rand()*1024,r=2+Math.pow(rand(),2)*17;const gr=ctx.createRadialGradient(x,y,0,x,y,r);gr.addColorStop(0,'#74461f');gr.addColorStop(.7,'#9c6435');gr.addColorStop(1,'#d39f60');ctx.fillStyle=gr;ctx.beginPath();ctx.ellipse(x,y,r,r*(.5+rand()*.5),rand()*3,0,Math.PI*2);ctx.fill()}
 // Illustrated frosting at the upper edge and a thin intermediate seam.
 ctx.fillStyle='#f1e5c8';ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(1024,0);for(let x=1024;x>=0;x-=16)ctx.lineTo(x,115+7*Math.sin(x*.025));ctx.closePath();ctx.fill();
 ctx.fillStyle='#e8d7b8';ctx.fillRect(0,500,1024,27);
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;
 return new T.MeshPhysicalMaterial({map:tex,roughness:.76,clearcoat:.05,side:T.DoubleSide});
}
"""+source[end:]
(out/'carrotcake.js').write_text(source)
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
knife=bread[bread.index('const blade=group(scene);'):bread.index('const crumbs=[];')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
coffee=Path('coffee-v1/prepare.py').read_text();mol=coffee[coffee.index("const mol=await"):coffee.index("const mixCaffeine=")].replace("coffee-v1","carrotcake-v1")
macro=r"""
import {makeCake} from './carrotcake.js';
const metal=std('#e1e6ea',.22,.82),handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.54,.54,.52),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.19,.016,.16),std('#9b825e',.82,0),V(0,.764,0));
const scanned=await makeCake(film),{root:cake,slices,whole,height,cuts}=scanned;cake.position.set(0,.773,0);scene.add(cake);contactShadow(scene,0,.773,0,.065);
film.subject('cake',{c:[0,.773+height*.53,0],r:.064});
"""
cells=r"""
// Illustrative porous crumb with genuinely recessed holes.
const cells=station(0,'crumb',.31),porous=new T.Shape();porous.moveTo(-.25,-.23);porous.lineTo(.25,-.23);porous.lineTo(.25,.23);porous.lineTo(-.25,.23);porous.closePath();
const pockets=[];
for(let i=0;i<320&&pockets.length<51;i++){const x=(hash(i*7+900)-.5)*.43,y=(hash(i*7+901)-.5)*.39,r=.009+Math.pow(hash(i*7+902),1.6)*.025,ry=r*(.68+hash(i*7+903)*.38);if(pockets.some(p=>Math.hypot(x-p.x,y-p.y)<1.15*(Math.max(r,ry)+p.r)+.003))continue;pockets.push({x,y,r:Math.max(r,ry)});const hole=new T.Path();for(let j=0;j<=16;j++){const a=-j*TAU/16,rr=1+.12*Math.sin(a*3+i),px=x+r*rr*Math.cos(a),py=y+ry*rr*Math.sin(a);if(j===0)hole.moveTo(px,py);else hole.lineTo(px,py)}hole.closePath();porous.holes.push(hole)}
mesh(cells,new T.ExtrudeGeometry(porous,{depth:.065,steps:1,bevelEnabled:true,bevelThickness:.003,bevelSize:.003,bevelSegments:2,curveSegments:8}),[matte('#c99155'),matte('#9c6636')],V(0,0,-.065));
mesh(cells,new T.BoxGeometry(.50,.46,.016),matte('#80542f'),V(0,0,-.069));
const cell=station(1,'frosting',.28),cream=wet('#eee0c2'),fat=wet('#d4b266'),water=wet('#a8cde0');
mesh(cell,new T.BoxGeometry(.48,.40,.075),matte('#ede0c6'),V(0,0,-.07));
for(let i=0;i<24;i++){const p=V((hash(i+75)-.5)*.43,(hash(i+95)-.5)*.33,.025+.01*hash(i+135));ball(cell,p,.022+.016*hash(i+99),i%3===0?fat:water)}
const O=matte('#dc534b'),H=matte('#f4f3e9'),C=matte('#424b55'),N=matte('#416ab3'),bond=matte('#a6a5a1');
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
const dimMat=new T.MeshStandardMaterial({color:0x354a2e,roughness:.44,metalness:0});
const activeMat=new T.MeshPhysicalMaterial({color:0xc47f31,roughness:.28,clearcoat:.35});
mesh(scale,new T.BoxGeometry(.49,.014,.018),dimMat,V(0,.043,0));
const activeBar=mesh(scale,new T.BoxGeometry(.49,.037,.038),activeMat,V(0,-.045,0));
for(const x of [-.245,.245])mesh(scale,new T.BoxGeometry(.012,.060,.021),dimMat,V(x,.043,0));
for(let j=1;j<8;j++)mesh(scale,new T.BoxGeometry(.005,.022,.013),dimMat,V(-.245+j*.49/8,.043,0));
const labelTex=texture((c,s)=>c.clearRect(0,0,s,s),768);
const lc=labelTex.image.getContext('2d');
const label=new T.Sprite(new T.SpriteMaterial({map:labelTex,transparent:true,depthTest:false,depthWrite:false}));
label.position.set(0,.19,.015);label.scale.set(.55,.55,1);label.renderOrder=8;scale.add(label);
const steps=[0,1,2,10,50,100,112,113];let lastStep=-1;
const sup='⁰¹²³⁴⁵⁶⁷⁸⁹';
function drawScale(k){
 const j=Math.min(steps.length-1,Math.floor(k*steps.length)),n=steps[j];
 if(n!==lastStep){
 lastStep=n;lc.clearRect(0,0,768,768);lc.textAlign='center';lc.textBaseline='middle';
 lc.fillStyle='#354a2e';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#263521';lc.fillText(String(n),384,283);
 const d=.10/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#354a2e';lc.fillText(n<=2?String(d*100)+' cm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===113?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

act=r"""
const acid=station(2,'sucrose',.32),acidModel=molecule(acid,.047);
film.act=t=>{
 const k=clamp(film.k(1,t)),split=smooth(clamp((k-.49)/.35));whole.visible=t<film.line(1).t0||k<.49;
 slices.forEach((g,i)=>{g.visible=!whole.visible;g.position.set((i===0?-1:1)*.026*split,0,0)});
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(cuts[1],.773+height+.024-(height+.023)*down+(height+.023)*up,0);
 blade.scale.setScalar(.37);blade.visible=t>=film.line(1).t0&&t<film.line(2).t0&&k>.10&&k<.91;
 cells.rotation.y=.20*phase(2,t);cell.rotation.y=.27*phase(3,t);acidModel.rotation.y=.46*phase(5,t);
 cloud.material.opacity=.50;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=t>=film.line(11).t0?1:phase(10,t);scale.rotation.set(.06,.11+.12*q,0);drawScale(q);gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+knife+cells+mol+micro+lookdev+act)
(root/'film.js').write_text("export {ready} from './carrotcake-v1/film.js';\n")
(root/'story.json').write_bytes(Path('carrotcake-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.10/1.616255e-35))==113
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','d8e0bd'),('58abc5','899b6d')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);print('Palette replacements:',n)

# Direct cut pilot and exact source renderer information fix.
p=root/'engine.js';s=p.read_text();old='const fl = CAM.flipAt(t), tr = CAM.trackAt(t);'
assert s.count(old)==1
p.write_text(s.replace(old,'const fl = 0, tr = CAM.trackAt(t);'))
p=root/'render.mjs';s=p.read_text()
old="log('GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''));"
new="const gpuInfo = 'GPU: ' + gpu + (/swiftshader|llvmpipe|software/i.test(gpu) ? '   <- software rendering: it works, but slowly' : ''); console.log(gpuInfo); fs.appendFileSync('out/gpu-info.log', gpuInfo + '\\n');"
assert s.count(old)==1
p.write_text(s.replace(old,new))

# Start an independent camera track on a remote station; same-station movement remains smooth.
p=root/'cam.js';s=p.read_text()
old='const M = MOVES[s.move], o = s.cam, dur = s.t1 - s.t0, first = !cur, cut = M.cut && !first;'
new="""const M = MOVES[s.move], o = s.cam, dur = s.t1 - s.t0, first = !cur;
    let remote = false;
    if (prev && prev.on !== s.on) {
      const a = subjAt(prev.on, s.t0).c, b = subjAt(s.on, s.t0).c;
      remote = Math.hypot(...a.map((v,i)=>v-b[i])) > 5;
    }
    const cut = !first && (M.cut || remote);"""
assert s.count(old)==1
p.write_text(s.replace(old,new))
