from pathlib import Path
import json,math
root=Path('production');out=root/'apple-v1'
source=Path('croissant-v1/croissant.js').read_text()
source=source.replace("loadAsync('./croissant-v1/assets/croissant.gltf')","loadAsync('./apple-v1/assets/apple.gltf')").replace('factor=.20/','factor=.08/').replace("const cuts=[left,(left+right)/2,(left+3*right)/4,(left+7*right)/8,right]","const cuts=[left,(left+right)/2,right]").replace("si<4;si++","si<2;si++").replace("if(si<3)group.add","if(si<1)group.add").replace("clearcoat:.32","clearcoat:.24").replace("clearcoatRoughness:.29","clearcoatRoughness:.30").replace("export async function makeCroissant","export async function makeApple")
# Replace only the illustrative cut surface, keeping scanned outside.
start=source.index('function pastryMaterial(){');end=source.index('export async function makeApple',start)
source=source[:start]+r"""
function pastryMaterial(){
 const c=document.createElement('canvas');c.width=c.height=1024;const ctx=c.getContext('2d');
 const grad=ctx.createRadialGradient(512,512,65,512,512,600);grad.addColorStop(0,'#e0d4ad');grad.addColorStop(.45,'#fff0ca');grad.addColorStop(1,'#f0dcb0');ctx.fillStyle=grad;ctx.fillRect(0,0,1024,1024);
 let seed=325;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 for(let i=0;i<10000;i++){ctx.fillStyle=i%2?'rgba(173,132,83,.045)':'rgba(255,255,255,.09)';ctx.fillRect(rand()*1024,rand()*1024,1+rand()*4,1+rand()*8)}
 for(const s of [-1,1]){ctx.save();ctx.translate(512+s*65,530);ctx.rotate(s*.30);ctx.fillStyle='#c2a678';ctx.beginPath();ctx.ellipse(0,0,42,98,0,0,Math.PI*2);ctx.fill();ctx.fillStyle='#72421c';ctx.beginPath();ctx.ellipse(0,15,16,45,0,0,Math.PI*2);ctx.fill();ctx.restore()}
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;return new T.MeshPhysicalMaterial({map:tex,roughness:.55,clearcoat:.15,clearcoatRoughness:.30,side:T.DoubleSide});
}
"""+source[end:]
(out/'apple.js').write_text(source)
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
knife=bread[bread.index('const blade=group(scene);'):bread.index('const crumbs=[];')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
coffee=Path('coffee-v1/prepare.py').read_text();mol=coffee[coffee.index("const mol=await"):coffee.index("const mixCaffeine=")].replace("coffee-v1","apple-v1")
macro=r"""
import {makeApple} from './apple.js';
const metal=std('#e1e6ea',.22,.82),handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.54,.54,.52),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.17,.022,.14),std('#9b825e',.82,0),V(0,.761,0));
const scanned=await makeApple(film),{root:apple,slices,whole,height,cuts}=scanned;apple.position.set(0,.773,0);scene.add(apple);contactShadow(scene,0,.773,0,.065);
film.subject('apple',{c:[0,.773+height*.53,0],r:.054});
"""
cells=r"""
// Schematic cellular structure, NOT microscopy.
const cells=station(0,'cells',.31),wall=matte('#b6a762'),sap=new T.MeshPhysicalMaterial({color:0xe8e5a8,roughness:.30,clearcoat:.25,transparent:true,opacity:.78}),nuc=wet('#b28398');
function polygon(g,x,y,r,z,i){
 const pts=[];for(let j=0;j<6;j++){const a=TAU*j/6;pts.push(V(x+r*Math.cos(a),y+r*Math.sin(a),z+.005*Math.sin(j+i)))}pts.push(pts[0].clone());tube(g,pts,.006,wall);const v=ball(g,V(x,y,z-.018),r*.83,sap);v.scale.z*=.40;const n=ball(g,V(x+r*.4,y-r*.20,z+.01),r*.13,nuc);return v;
}
for(let i=0;i<20;i++){const row=Math.floor(i/5),col=i%5;polygon(cells,(col-2)*.095+(row%2)*.047,(row-1.5)*.083,.057,0,i)}
const cell=station(1,'cell',.25);polygon(cell,0,0,.205,0,3);const vac=ball(cell,V(-.025,.014,.025),.14,sap);vac.scale.set(.14,.115,.048);ball(cell,V(.12,-.07,.055),.029,nuc);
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
const dimMat=new T.MeshStandardMaterial({color:0x3e315b,roughness:.44,metalness:0});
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
 lc.fillStyle='#3e315b';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#3e315b';lc.fillText(String(n),384,283);
 const d=.08/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#3e315b';lc.fillText(n<=2?String(d*100)+' cm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===112?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

act=r"""
const acid=station(2,'malic',.32),acidModel=molecule(acid,.078);
film.act=t=>{
 const k=clamp(film.k(1,t)),split=smooth(clamp((k-.49)/.35));whole.visible=t<film.line(1).t0||k<.49;
 slices.forEach((g,i)=>{g.visible=!whole.visible;g.position.set((i===0?-1:1)*.015*split,0,0)});
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(cuts[1],.773+height+.024-(height+.023)*down+(height+.023)*up,0);
 blade.scale.setScalar(.35);blade.visible=t>=film.line(1).t0&&t<film.line(2).t0&&k>.10&&k<.91;
 cells.rotation.y=.20*phase(2,t);cell.rotation.y=.27*phase(3,t);acidModel.rotation.y=.46*phase(5,t);
 cloud.material.opacity=.50;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=t>=film.line(11).t0?1:phase(10,t);scale.rotation.set(.06,.11+.12*q,0);drawScale(q);gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+knife+cells+mol+micro+lookdev+act)
(root/'film.js').write_text("export {ready} from './apple-v1/film.js';\n")
(root/'story.json').write_bytes(Path('apple-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.08/1.616255e-35))==112
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','e5ddf0'),('58abc5','a79dc8')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);print('Palette replacements:',n)

# Disable only the full-screen flip; preserve original camera tracking.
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
