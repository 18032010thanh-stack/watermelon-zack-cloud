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
const amber=new T.MeshPhysicalMaterial({color:0xb87c28,roughness:.16,clearcoat:.5,transparent:true,opacity:.32,depthWrite:false,side:T.DoubleSide});
const glass=new T.MeshPhysicalMaterial({color:0xb8d3e9,roughness:.12,clearcoat:.9,transparent:true,opacity:.14,depthWrite:false,side:T.DoubleSide});
mesh(fluid,new T.CylinderGeometry(.17,.17,.45,64,1,true),amber);
mesh(fluid,new T.CircleGeometry(.17,64),amber,V(0,.225,0)).rotation.x=-Math.PI/2;
mesh(fluid,new T.TorusGeometry(.17,.005,12,64),glass,V(0,.225,0)).rotation.x=Math.PI/2;
const bubbles=[],bubbleMat=new T.MeshPhysicalMaterial({color:0xf8ecd3,roughness:.06,clearcoat:1,transparent:true,opacity:.40,depthWrite:false});
for(let i=0;i<34;i++){const a=hash(i+11)*TAU,r=.15*Math.sqrt(hash(i+21)),m=ball(fluid,V(r*Math.cos(a),-.22+hash(i+31)*.44,r*Math.sin(a)),.006+hash(i+41)*.012,bubbleMat);bubbles.push(m)}
const bubble=station(1,'bubble',.27);
// A view-dependent boundary keeps the gas volume transparent while making its interface readable.
const bubbleInterface=new T.ShaderMaterial({transparent:true,depthWrite:false,vertexShader:`varying vec3 vN; varying vec3 vV; void main(){vec4 p=modelViewMatrix*vec4(position,1.0);vN=normalize(normalMatrix*normal);vV=normalize(-p.xyz);gl_Position=projectionMatrix*p;}`,fragmentShader:`varying vec3 vN; varying vec3 vV; void main(){vec3 N=normalize(vN);float facing=max(dot(N,normalize(vV)),0.0);float edge=pow(1.0-facing,1.8);float glint=pow(max(dot(N,normalize(vec3(-0.48,0.65,0.59))),0.0),55.0);vec3 tint=mix(vec3(0.92,0.97,1.0),vec3(0.13,0.24,0.37),edge);tint=mix(tint,vec3(1.0),glint);gl_FragColor=vec4(tint,clamp(0.055+0.84*edge+0.78*glint,0.0,0.95));}`});
const outer=ball(bubble,V(),.23,bubbleInterface);outer.castShadow=false;outer.receiveShadow=false;
const inner=ball(bubble,V(),.23,new T.MeshPhysicalMaterial({color:0xf5dcb1,roughness:.095,clearcoat:.8,transparent:true,opacity:.04,depthWrite:false}));
const rim=mesh(bubble,new T.TorusGeometry(.23,.0025,8,72),new T.MeshPhysicalMaterial({color:0xf3e8cb,roughness:.14,clearcoat:1,transparent:true,opacity:.48,depthWrite:false}));rim.rotation.y=.16;rim.visible=false;
const co2=station(2,'co2',.31),molecule=group(co2),O=matte('#d84137'),C=matte('#333b45'),bond=matte('#a6a5a1');
ball(molecule,V(),.072,C);
for(const sign of [-1,1]){
 const p=V(sign*.185,0,0);ball(molecule,p,.083,O);
 for(const y of [-.016,.016])rod(molecule,V(0,y,0),V(p.x,y,0),.009,bond);
}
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
const dimMat=new T.MeshStandardMaterial({color:0x17273e,roughness:.44,metalness:0});
const activeMat=new T.MeshPhysicalMaterial({color:0xc47f31,roughness:.28,clearcoat:.35});
mesh(scale,new T.BoxGeometry(.49,.014,.018),dimMat,V(0,.043,0));
const activeBar=mesh(scale,new T.BoxGeometry(.49,.037,.038),activeMat,V(0,-.045,0));
for(const x of [-.245,.245])mesh(scale,new T.BoxGeometry(.012,.060,.021),dimMat,V(x,.043,0));
for(let j=1;j<8;j++)mesh(scale,new T.BoxGeometry(.005,.022,.013),dimMat,V(-.245+j*.49/8,.043,0));
const labelTex=texture((c,s)=>c.clearRect(0,0,s,s),768);
const lc=labelTex.image.getContext('2d');
const label=new T.Sprite(new T.SpriteMaterial({map:labelTex,transparent:true,depthTest:false,depthWrite:false}));
label.position.set(0,.19,.015);label.scale.set(.55,.55,1);label.renderOrder=8;scale.add(label);
const steps=[0,1,2,10,50,100,105,106];let lastStep=-1;
const sup='⁰¹²³⁴⁵⁶⁷⁸⁹';
function drawScale(k){
 const j=Math.min(steps.length-1,Math.floor(k*steps.length)),n=steps[j];
 if(n!==lastStep){
 lastStep=n;lc.clearRect(0,0,768,768);lc.textAlign='center';lc.textBaseline='middle';
 lc.fillStyle='#17273e';lc.font='700 43px Arial';lc.fillText('DIAMETER HALVINGS',384,192);
 lc.font='900 104px Arial';lc.fillStyle='#17273e';lc.fillText(String(n),384,283);
 const d=.001/Math.pow(2,n),[mant,exp]=d.toExponential(2).split('e');
 const e=String(Number(exp)).replace('-','⁻').replace(/[0-9]/g,x=>sup[Number(x)]);
 lc.font='700 52px Arial';lc.fillStyle='#17273e';lc.fillText(n<=2?String(d*1000)+' mm':mant+' × 10'+e+' m',384,374);
 lc.font='700 29px Arial';lc.fillText(n===106?'BELOW PLANCK LENGTH':'SCHEMATIC · NOT TO SCALE',384,434);
 labelTex.needsUpdate=true;
 }
 activeBar.scale.x=n===0?1:.5;activeBar.position.x=-.245+.245*activeBar.scale.x;
}
"""

act=r"""
film.act=t=>{
 can.group.rotation.y=.25+phase(0,t)*.85+phase(1,t)*.35;
 bubbles.forEach((m,i)=>{const k=(t*.38+hash(i+31))%1;m.position.y=-.22+k*.44;m.scale.setScalar((.006+hash(i+41)*.012)*(.65+.65*k))});
 const b=phase(3,t),rad=Math.pow(.5,3*b);inner.scale.setScalar(.23*rad);outer.scale.setScalar(.23*rad);rim.scale.setScalar(rad);rim.rotation.y=.16+.16*b;
 molecule.rotation.y=.50*phase(5,t);cloud.material.opacity=.52;cloud.material.size=.024;
 cloud.scale.setScalar(1+.045*Math.sin(Math.PI*phase(6,t)));nucleus.rotation.y=.26*phase(7,t);
 for(const a of nucleons)a.m.position.copy(a.p);
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.04*Math.sin(t*3+i)));
 const q=t>=film.line(11).t0?1:phase(10,t);scale.rotation.set(.06,.11+.12*q,0);drawScale(q);gluonLines.children.forEach((m,j)=>m.material.emissiveIntensity=.12+.08*(.5+.5*Math.sin(t*4+j)));
};
export const ready=film.start();
"""
(out/'film.js').write_text(prefix+macro+micro+lookdev+act)
(root/'film.js').write_text("export {ready} from './energy-v1/film.js';\n")
(root/'story.json').write_bytes(Path('energy-v1/story.json').read_bytes())
assert len(json.loads((root/'story.json').read_text())['lines'])==12
assert math.ceil(math.log2(.001/1.616255e-35))==106
p=root/'engine.js';s=p.read_text();n=0
for old,new in [('98bfd0','c4cbdd'),('58abc5','45546e')]:
 for a,b in [(old,new),(old.upper(),new.upper())]:n+=s.count(a);s=s.replace(a,b)
p.write_text(s);assert n>0;print('Palette replacements:',n)

# Preserve camera tracking, disable the full-screen flip.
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
