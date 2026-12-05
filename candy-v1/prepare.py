from pathlib import Path
import json,math
root=Path('production');out=root/'candy-v1'
bread=Path('bread-v3/film.js').read_text();prefix=bread[:bread.index('const crustMap=')]
knife=bread[bread.index('const blade=group(scene);'):bread.index('const crumbs=[];')]
micro=bread[bread.index('const atom=station'):bread.index('const marker=ball(scale')]
coffee=Path('coffee-v1/prepare.py').read_text();mol=coffee[coffee.index("const mol=await"):coffee.index("const mixCaffeine=")].replace("coffee-v1","candy-v1")
macro=r"""
// Adapt the original standalone bean from zackd/engine/src/core/candy_props.js:
// SphereGeometry(1,20,14), scale .0095,.006,.006, original blue palette and glaze.
const beanGeo=new T.SphereGeometry(1,20,14);beanGeo.scale(.0095,.006,.006);
const beanMat=new T.MeshPhysicalMaterial({color:'#1F7BFF',roughness:.18,clearcoat:1,clearcoatRoughness:.05,sheen:.3});
const metal=std('#e1e6ea',.22,.82),handleMat=std('#363b40',.48,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.58,.54,.51),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.042,.010,.036),std('#a88c68',.82,0),V(0,.768,0));
const whole=mesh(scene,beanGeo,beanMat,V(0,.779,0)),slices=[];
for(const sign of [-1,1]){
 const g=group(scene);g.position.set(0,.779,0);
 const geo=new T.SphereGeometry(1,20,14,sign===-1?-Math.PI/2:Math.PI/2,Math.PI);geo.scale(.0095,.006,.006);mesh(g,geo,beanMat);
 const cap=mesh(g,new T.CircleGeometry(.006,40),new T.MeshStandardMaterial({color:0x1f7bff,roughness:.34,side:T.DoubleSide}));cap.rotation.y=Math.PI/2;
 const flesh=mesh(g,new T.CircleGeometry(.00535,40),new T.MeshPhysicalMaterial({color:0xf3e5d0,roughness:.55,clearcoat:.19,side:T.DoubleSide}),V(-sign*.000015,0,0));flesh.rotation.y=Math.PI/2;
 slices.push(g);
}
film.subject('candy',{c:[0,.779,0],r:.0105});
"""
section=r"""
const shell=station(0,'shell',.29),blue=wet('#1f7bff'),inside=matte('#f3e5d0');
const shellGeo=new T.SphereGeometry(1,40,32,0,Math.PI);shellGeo.scale(.235,.16,.16);
mesh(shell,shellGeo,blue);
const shellCap=blue.clone();shellCap.side=T.DoubleSide;
const innerCap=inside.clone();innerCap.side=T.DoubleSide;
const shellCapGeo=new T.CircleGeometry(.16,64);shellCapGeo.scale(.235/.16,1,1);
const innerCapGeo=new T.CircleGeometry(.143,64);innerCapGeo.scale(.235/.16,1,1);
mesh(shell,shellCapGeo,shellCap,V(0,0,-.001));
mesh(shell,innerCapGeo,innerCap,V(0,0,-.003));
shell.rotation.y=Math.PI;
const grains=station(1,'grains',.28),sugar=new T.MeshPhysicalMaterial({color:0xf9f0e3,roughness:.35,clearcoat:.35,transparent:true,opacity:.88});
for(let i=0;i<38;i++){const p=V((hash(i+104)-.5)*.43,(hash(i+205)-.5)*.36,(hash(i+306)-.5)*.14);const r=.021+.023*hash(i+89);const m=mesh(grains,new T.BoxGeometry(r,r*.75,r*.93),sugar,p);m.rotation.set(hash(i+15)*3,hash(i+25)*3,hash(i+35)*3)}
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
const dimMat=new T.MeshStandardMaterial({color:0x67364e,roughness:.44,metalness:0});
const activeMat=new T.MeshPhysicalMaterial({color:0xc47f31,roughness:.28,clearcoat:.35});
mesh(scale,new T.BoxGeometry(.49,.014,.018),dimMat,V(0,.043,0));
const activeBar=mesh(scale,new T.BoxGeometry(.49,.037,.038),activeMat,V(0,-.045,0));
for(const x of [-.245,.245])mesh(scale,new T.BoxGeometry(.012,.060,.021),dimMat,V(x,.043,0));
for(let j=1;j<8;j++)mesh(scale,new T.BoxGeometry(.005,.022,.013),dimMat,V(-.245+j*.49/8,.043,0));
const labelTex=texture((c,s)=>c.clearRect(0,0,s,s),768);
const lc=labelTex.image.getContext('2d');
const label=new T.Sprite(new T.SpriteMaterial({map:labelTex,transparent:true,depthTest:false,depthWrite:false}));
label.position.set(0,.19,.015);label.scale.set(.55,.55,1);label.renderOrder=8;scale.add(label);
const steps=[0,1,2,10,50,100,109,110];let lastStep=-1;
const sup='⁰¹²³⁴⁵⁶⁷⁸⁹';
function drawScale(k){
 const j=Math.min(steps.length-1,Math.floor(k*steps.length)),n=steps[j];
 if(n!==lastStep){
 lastStep=n;lc.clearRect(0,0,768,768);lc.textAlign='center';lc.textBaseline='middle';
 lc.fillStyle='#67364e';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#67364e';lc.fillText(String(n),384,283);
 const d=.019/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#67364e';lc.fillText(n<=2?String(d*1000)+' mm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===110?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

act=r"""
const suc=station(2,'sucrose',.33),sucModel=molecule(suc,.047);
film.act=t=>{
 const k=clamp(film.k(1,t)),split=smooth(clamp((k-.49)/.35));whole.visible=t<film.line(1).t0||k<.49;
 slices.forEach((g,i)=>{g.visible=!whole.visible;g.position.set((i===0?-1:1)*.0038*split,.779,0)});
 const down=smooth(clamp((k-.10)/.39)),up=smooth(clamp((k-.61)/.32));
 blade.position.set(0,.791+.006-.023*down+.023*up,0);blade.scale.setScalar(.12);blade.visible=t>=film.line(1).t0&&t<film.line(2).t0&&k>.10&&k<.91;
 shell.rotation.y=Math.PI+.22*phase(2,t);grains.rotation.y=.27*phase(3,t);sucModel.rotation.y=.46*phase(5,t);
 cloud.material.opacity=.52;cloud.material.size=.024;cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=t>=film.line(11).t0?1:phase(10,t);scale.rotation.set(.06,.11+.12*q,0);drawScale(q);gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+knife+section+mol+micro+lookdev+act)
(root/'film.js').write_text("export {ready} from './candy-v1/film.js';\n")
(root/'story.json').write_bytes(Path('candy-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.019/1.616255e-35))==110
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','f2d5df'),('58abc5','bd819d')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);print('Palette replacements:',n)

# Disable only full-screen flip; keep original camera tracking.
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
