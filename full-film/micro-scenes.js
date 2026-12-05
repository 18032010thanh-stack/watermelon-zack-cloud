// Story-specific scientific models; all rendering and camera settings are from the author kit.
// Magnified schematic stations, NOT physically scaled relative to one another.
import { wet, matte, membrane } from '../anatomy.js';
import { piece, split, wholeBounds } from './watermelon.js';
import { contactShadow } from '../props.js';

export function addMicroScenes(film){
 const {THREE:T,scene}=film, V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
 const TAU=2*Math.PI, clamp=x=>Math.max(0,Math.min(1,x)), ease=x=>{x=clamp(x);return x*x*(3-2*x)};
 const actions=[], station=i=>{const g=new T.Group();g.position.copy(film.station(i));scene.add(g);return g};
 const group=(g)=>{const a=new T.Group();g.add(a);return a};
 function mesh(g,geo,mat,p=V()){const m=new T.Mesh(geo,mat);m.position.copy(p);m.castShadow=m.receiveShadow=true;g.add(m);return m}
 const sphereGeo=new T.SphereGeometry(1,24,16);
 function ball(g,p,r,mat){const m=mesh(g,sphereGeo,mat,p);m.scale.setScalar(r);return m}
 function rod(g,a,b,r,mat){const d=b.clone().sub(a);if(d.length()<1e-6)return;const m=mesh(g,new T.CylinderGeometry(r,r,d.length(),10),mat,a.clone().add(b).multiplyScalar(.5));m.quaternion.setFromUnitVectors(V(0,1,0),d.normalize());return m}
 function tube(g,points,r,mat){return mesh(g,new T.TubeGeometry(new T.CatmullRomCurve3(points),Math.max(24,points.length*3),r,8,false),mat)}
 function subject(name,g,local,r){film.subject(name,()=>({c:g.localToWorld(local.clone()),r}))}
 const phase=(i,t)=>ease(film.k(i,t));
 const flesh=wet('#df5556',{roughness:.48,clearcoat:.22});
 const rind=wet('#d7b9a4',{roughness:.46,clearcoat:.2});
 // Repeated split diagram: all retained/offcut geometry really partitions the original bounds.
 const chunks=station(0);let bounds=wholeBounds();for(const ax of [0,2,1])bounds=split(bounds,ax,0)[0];
 const cuts=[];
 for(let i=0;i<4;i++){
   const ax=i%3,mid=(bounds[ax][0]+bounds[ax][1])/2, [a,b]=split(bounds,ax,mid);
   const layer=group(chunks), center=V(...bounds.map(([l,h])=>(l+h)/2));
   const aa=piece(a),bb=piece(b);layer.add(aa,bb);
   const width=Math.max(...bounds.map(([l,h])=>h-l)), factor=.43/width;
   aa.position.copy(center).negate();bb.position.copy(center).negate();
   const d=V();d.setComponent(ax,1);
   layer.scale.setScalar(factor);
   cuts.push({layer,aa,bb,center,d,width});
   bounds=a;
 }
 subject('smallPiece',chunks,V(),.21);
 actions.push(t=>{const x=clamp(film.k(4,t))*cuts.length;const i=Math.min(cuts.length-1,Math.floor(x));cuts.forEach((c,j)=>{c.layer.visible=j===i;const k=ease(x-j);c.aa.position.copy(c.center).negate().addScaledVector(c.d,-.035*k/c.layer.scale.x);c.bb.position.copy(c.center).negate().addScaledVector(c.d,.035*k/c.layer.scale.x);});});
 // Plant tissue: staggered honeycomb cross-section, thick cell walls and inset vacuoles.
 const tissue=station(1), cells=[];const wall=wet('#d4917b',{roughness:.48,clearcoat:.2}), vac=wet('#e88487',{roughness:.37,clearcoat:.3}), nuc=wet('#b25c69');
 const R=.094,depth=.10;
 for(let row=-2;row<=2;row++)for(let col=-2;col<=2;col++){
   const c=group(tissue);c.position.set(col*R*1.5,row*R*Math.sqrt(3)+(col%2)*R*Math.sqrt(3)/2,0);
   // Shared spatial warp keeps adjacent cell boundaries coherent while breaking perfect symmetry.
   const poly=(r)=>Array.from({length:6},(_,j)=>{
     const x=r*Math.cos(TAU*j/6),y=r*Math.sin(TAU*j/6),gx=x+c.position.x,gy=y+c.position.y;
     return [x+.012*Math.sin(gx*19+gy*11)+.007*Math.sin(gy*32),
             y+.014*Math.sin(gx*13-gy*17)+.006*Math.cos(gx*27)];
   });
   const outer=poly(R*.98),inner=poly(R*.83),shape=new T.Shape();
   outer.forEach(([x,y],i)=>i?shape.lineTo(x,y):shape.moveTo(x,y));shape.closePath();
   const hole=new T.Path();inner.reverse().forEach(([x,y],i)=>i?hole.lineTo(x,y):hole.moveTo(x,y));hole.closePath();shape.holes.push(hole);
   const shell=mesh(c,new T.ExtrudeGeometry(shape,{depth,bevelEnabled:true,bevelSize:.003,bevelThickness:.003,bevelSegments:2,steps:1}),wall,V(0,0,-depth/2));
   const v=ball(c,V(.005*Math.sin(row*4+col),.007*Math.cos(col*3-row),0),R*.75,vac);v.scale.z=depth*.43;
   const n=ball(c,V(R*.55,R*.21,.031),.013,nuc);cells.push({c,v,n,shell,base:c.position.clone()});
 }
 subject('plantCells',tissue,V(),.34);
 actions.push(t=>{const k=phase(5,t);for(const a of cells){a.c.position.copy(a.base).multiplyScalar(1+.05*k);a.v.scale.set(R*.75*(.94+.06*Math.sin(a.base.y*16)+.025*Math.sin(t*2+a.base.x*8)),R*.75*(.95+.05*Math.cos(a.base.x*20)),depth*.43)}});
 // Wall microfibrils: bundles in an organic matrix, with the top layer peeling back schematically.
 const wallG=station(2), fibreMat=wet('#ded5ad',{roughness:.49,clearcoat:.22}), matrixMat=membrane('#d69687',.23), fibres=group(wallG), cover=group(wallG);
 const matrix=mesh(cover,new T.BoxGeometry(.77,.47,.085),matrixMat,V(0,0,.085));matrix.castShadow=false;
 for(let j=0;j<8;j++)for(let strand=0;strand<3;strand++){
   const points=[];for(let i=0;i<=20;i++){const x=-.35+.7*i/20;points.push(V(x,(j-3.5)*.052+.006*Math.sin(i*.45+j)+.006*strand,-.025+strand*.016));}
   tube(fibres,points,.009,fibreMat);
 }
 for(let j=0;j<6;j++){const pts=[];for(let i=0;i<=14;i++)pts.push(V((j-2.5)*.13+.01*Math.sin(i*.5),-.22+.44*i/14,-.07));tube(wallG,pts,.007,rind)}
 wallG.rotation.z=.28;subject('cellWall',wallG,V(),.35);
 actions.push(t=>{const k=phase(6,t);cover.position.y=.28*k;cover.position.z=.11*k;matrix.material.opacity=.23*(1-.6*k)});
 // Cellulose chain: alternating glucose residues, five carbons + one ring oxygen,
 // C6 side group, three hydroxyl oxygens, and glycosidic bridge oxygen.
 const mol=station(3), cMat=matte('#52616a'),oMat=wet('#d94d4d'),hMat=wet('#f6f1e8'),bondMat=matte('#9babb4'), residues=[];
 const atom=(g,p,kind)=>ball(g,p,kind==='C'?.045:kind==='O'?.038:.024,kind==='C'?cMat:kind==='O'?oMat:hMat);
 const bond=(g,a,b)=>rod(g,a,b,.012,bondMat);
 const spacing=.33;
 for(let k=0;k<5;k++){
   const g=group(mol);g.position.x=(k-2)*spacing;g.rotation.x=k%2?Math.PI:0;
   const pts=Array.from({length:6},(_,j)=>V(.118*Math.cos(TAU*j/6),.118*Math.sin(TAU*j/6),j%2?.019:-.019));
   const atoms=pts.map((p,j)=>atom(g,p,j===5?'O':'C'));
   for(let j=0;j<6;j++)bond(g,pts[j],pts[(j+1)%6]);
   // Five carbon-bound H on ring, C6 carries two H and one OH. Three OH total.
   for(let j=0;j<5;j++){const p=pts[j],q=p.clone().add(V(0,0,j%2?-.083:.083));bond(g,p,q);atom(g,q,'H')}
   for(const j of [1,2]){const p=pts[j],q=p.clone().add(V(0,.075,.055)),h=q.clone().add(V(0,.06,.03));bond(g,p,q);atom(g,q,'O');bond(g,q,h);atom(g,h,'H')}
   const p=pts[4],c6=p.clone().add(V(0,-.105,.025)),o=c6.clone().add(V(0,-.083,.03)),h=o.clone().add(V(0,-.055,0));
   bond(g,p,c6);atom(g,c6,'C');bond(g,c6,o);atom(g,o,'O');bond(g,o,h);atom(g,h,'H');
   for(const sign of [-1,1]){const hh=c6.clone().add(V(sign*.065,0,-.05));bond(g,c6,hh);atom(g,hh,'H')}
   residues.push({g,atoms,pts});
 }
 // End residues are cropped polymer segments, not isolated free glucose molecules.
 for(let j=0;j<4;j++){
   const a=residues[j].g,b=residues[j+1].g;
   const pa=V(a.position.x+.118,0,j%2?.019:-.019),pb=V(b.position.x-.118,0,j%2?.019:-.019),mid=pa.clone().lerp(pb,.5);mid.y=.025;
   atom(mol,mid,'O');bond(mol,pa,mid);bond(mol,mid,pb);
 }
 mol.rotation.z=.55;subject('cellulose',mol,V(),.73);subject('glucoseUnit',mol,V(),.28);
 const highlighted=residues[2].atoms[0];highlighted.material=highlighted.material.clone();
 actions.push(t=>{const k=phase(7,t);mol.rotation.y=.12*Math.sin(k*Math.PI);const h=phase(8,t);highlighted.material.emissive.set('#5f8ea4');highlighted.material.emissiveIntensity=.24*h;highlighted.scale.setScalar(.045*(1+.12*h))});
 // Atomic probability density: deterministic static sample of a diffuse density,
 // not particles following orbital tracks. Schematic nucleus enlarged for legibility.
 const atomG=station(4), cloud=group(atomG), core=ball(atomG,V(),.035,wet('#d87f69'));
 const cloudMat=membrane('#a2c9ed',.10);const cloudShell=ball(cloud,V(),.32,cloudMat);cloudShell.castShadow=false;
 // Soft point sprites represent sampled density, not individual electrons.
 function densityMaterial(color,size,opacity){
   const c=document.createElement('canvas');c.width=c.height=64;const ctx=c.getContext('2d');
   const gr=ctx.createRadialGradient(32,32,0,32,32,31);
   gr.addColorStop(0,'rgba(255,255,255,0.95)');gr.addColorStop(.38,'rgba(255,255,255,0.4)');gr.addColorStop(1,'rgba(255,255,255,0)');
   ctx.fillStyle=gr;ctx.fillRect(0,0,64,64);
   return new T.PointsMaterial({color,size,map:new T.CanvasTexture(c),transparent:true,opacity,depthWrite:false,sizeAttenuation:true});
 }
 const count=3200, positions=new Float32Array(count*3);
 let state=9173;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return(state+.5)/4294967296};
 for(let i=0;i<count;i++){
   const z=2*rand()-1,phi=TAU*rand(),r=.31*Math.pow(rand(),1.15);
   positions[i*3]=r*Math.sqrt(1-z*z)*Math.cos(phi);positions[i*3+1]=r*z;positions[i*3+2]=r*Math.sqrt(1-z*z)*Math.sin(phi);
 }
 const cloudGeo=new T.BufferGeometry();cloudGeo.setAttribute('position',new T.BufferAttribute(positions,3));
 const dots=new T.Points(cloudGeo,densityMaterial('#385a9c',.032,.46));cloud.add(dots);
 cloudShell.visible=false;
 subject('carbonAtom',atomG,V(),.30);
 actions.push(t=>{const k=phase(9,t);cloud.scale.setScalar(1+.04*Math.sin(k*Math.PI));cloudMat.opacity=.13-.04*k;core.scale.setScalar(.035*(1+.13*k))});
 // Carbon-12 nucleus: six protons, six neutrons, schematic close-packed arrangement.
 const nucleus=station(5), protons=[], neutrons=[], nucleons=[];
 const pm=wet('#d8695d'), nm=wet('#8799af');
 const coords=[[-1,-1,0],[-1,1,0],[1,-1,0],[1,1,0],[-1,0,-1],[-1,0,1],[1,0,-1],[1,0,1],[0,-1,-1],[0,-1,1],[0,1,-1],[0,1,1]];
 coords.forEach((v,i)=>{const p=V(...v).multiplyScalar(.116),m=ball(nucleus,p,.083,i%2?nm:pm);(i%2?neutrons:protons).push(m);nucleons.push({m,p})});
 subject('carbonNucleus',nucleus,V(),.27);
 actions.push(t=>{const k=phase(10,t);for(const a of nucleons)a.m.position.copy(a.p).multiplyScalar(1+.08*Math.sin(Math.PI*k));nucleus.rotation.y=.22*k});
 // Proton: convention-colored valence quarks in an enclosing gluon/sea schematic.
 // These are NOT hard spheres, measured positions, or classical strings.
 const proton=station(6), qGroup=group(proton), field=group(proton), fieldMat=membrane('#9daed5',.16);
 const envelope=ball(proton,V(),.30,fieldMat);envelope.castShadow=false;
 const up=wet('#e3a14c'),down=wet('#7498d3'), quarks=[];
 for(let i=0;i<3;i++){const a=TAU*i/3+.4,p=V(.127*Math.cos(a),.127*Math.sin(a),i===0?.04:-.025);quarks.push({p,m:ball(qGroup,p,.066,i===2?down:up)})}
 // A diffuse field illustration; no misleading orbital or string trajectories.
 const fieldPositions=new Float32Array(2100*3);
 for(let i=0;i<2100;i++){
   const theta=TAU*rand(),z=2*rand()-1,r=.27*Math.cbrt(rand());
   fieldPositions[i*3]=r*Math.sqrt(1-z*z)*Math.cos(theta);
   fieldPositions[i*3+1]=r*Math.sqrt(1-z*z)*Math.sin(theta);fieldPositions[i*3+2]=r*z;
 }
 const fieldGeo=new T.BufferGeometry();fieldGeo.setAttribute('position',new T.BufferAttribute(fieldPositions,3));
 field.add(new T.Points(fieldGeo,densityMaterial('#7466ad',.024,.34)));
 const sea=group(proton);
 for(let i=0;i<18;i++){const a=i*2.39996,r=.11+.10*(i%5)/4;ball(sea,V(r*Math.cos(a),r*Math.sin(a),.14*Math.sin(i*1.8)),.012,membrane(i%2?'#dfb784':'#a8b6da',.32)).castShadow=false}
 subject('proton',proton,V(),.28);subject('quark',qGroup,quarks[0].p,.105);
 actions.push(t=>{const k=phase(11,t),h=phase(12,t);field.rotation.set(.15*Math.sin(t*1.1),.25*Math.sin(t*.8),.25*k);sea.rotation.z=.15*Math.sin(t*1.4);for(let i=0;i<3;i++){const q=quarks[i];q.m.position.copy(q.p);q.m.scale.setScalar(.066*(1+(i===0?.13*h:0)+.035*Math.sin(4*t+i)))}});
 return t=>{for(const f of actions)f(t)};
}
