// Diagnostic renderer: one retained region, stock author engine and camera.
// This is a geometry/continuity probe, not a finished scientific visualization.
import {createFilm} from '../engine.js';
import {makeTable,std,contactShadow} from '../props.js';
import {wet,membrane} from '../anatomy.js';
import {piece,knife} from '../pilot/watermelon.js';
import {buildLedger,poseAt,stageOf,anchorFraction} from './cut-ledger.mjs';
const film=await createFilm(),{THREE:T,scene,camera}=film;
const L=buildLedger(),V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);
const table=makeTable({plank:true,x0:-.75,x1:.75,z0:-.5,z1:.5,maps:film.TEX.wood,tint:new T.Color(.65,.68,.71),apron:0x9c5936});scene.add(table);
const sh=contactShadow(scene,0,top,0,.18);sh.userData.noEnv=true;
const blade=knife(film);scene.add(blade);
// V4: neutral stainless steel, restricted to the knife. Retain original geometry,
// scene LOOK and camera. The grayscale reflection map prevents a blue/green blade.
{
 const c=document.createElement('canvas');c.width=512;c.height=256;
 const ctx=c.getContext('2d'),im=ctx.createImageData(c.width,c.height);
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){
  const a=2*Math.PI*x/c.width,b=Math.PI*(y/c.height-.5);
  const panel=(u,v,s,t)=>Math.exp(-.5*((wrap(a-u)/s)**2+((b-v)/t)**2));
  const val=Math.min(255,Math.round(115+118*panel(.8,-.25,.65,.44)+124*panel(3.6,.1,.55,.75)+74*panel(5.4,-.45,.25,.44)));
  const j=(y*c.width+x)*4;im.data[j]=im.data[j+1]=im.data[j+2]=val;im.data[j+3]=255;
 }
 ctx.putImageData(im,0,0);
 const env=new T.CanvasTexture(c);env.mapping=T.EquirectangularReflectionMapping;env.colorSpace=T.SRGBColorSpace;
 const grain=document.createElement('canvas');grain.width=256;grain.height=256;
 const gc=grain.getContext('2d'),gi=gc.createImageData(256,256);
 let seed=72013;
 for(let y=0;y<256;y++){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  const streak=(seed>>>24)/255-.5;
  for(let x=0;x<256;x++){
   const v=Math.round(124+10*streak+3*Math.sin(x*.15+y*.4)),j=4*(y*256+x);
   gi.data[j]=gi.data[j+1]=gi.data[j+2]=v;gi.data[j+3]=255;
  }
 }
 gc.putImageData(gi,0,0);const rough=new T.CanvasTexture(grain);
 rough.wrapS=rough.wrapT=T.RepeatWrapping;rough.repeat.set(1/.36,1/.052);rough.colorSpace=T.NoColorSpace;
 let blades=0;
 blade.traverse(o=>{
  if(!o.isMesh||o.geometry.type!=='ExtrudeGeometry')return;
  blades++;
  o.userData.noEnv=true;
  const face=new T.MeshStandardMaterial({color:'#c4c5c6',metalness:.88,roughness:.68,roughnessMap:rough,envMap:env,envMapIntensity:1.65});
  const edge=new T.MeshStandardMaterial({color:'#e4e5e6',metalness:.9,roughness:.24,envMap:env,envMapIntensity:1.65});
  o.material=[face,edge];
 });
 if(blades!==1)throw Error('Expected one original extruded blade, found '+blades);
 // V5: a narrow polished grind land follows the original quadratic cutting edge.
 // It is attached to the blade in its local coordinates, not a floating highlight.
 const grind=new T.MeshStandardMaterial({color:'#e0e1e2',metalness:.87,roughness:.21,envMap:env,envMapIntensity:1.7,side:T.DoubleSide});
 for(const side of [-1,1]){
  const verts=[];
  const profile=t=>{const u=1-t;return [side*.00127,.006*u*u,.19*u*u+.20*u*t-.145*t*t]};
  const inner=t=>{const p=profile(t);p[1]+=.0068*Math.pow(Math.sin(Math.PI*t),.65);return p};
  for(let j=0;j<36;j++){
   const a=j/36,b=(j+1)/36;
   verts.push(...profile(a),...profile(b),...inner(b),...profile(a),...inner(b),...inner(a));
  }
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(verts,3));geo.computeVertexNormals();
  const m=new T.Mesh(geo,grind);m.userData.noEnv=true;blade.add(m);
 }
}

const steel=std('#a9b8bf',.32,.7),dark=std('#42515a',.46,.22);
function solid(geo,mat){const m=new T.Mesh(geo,mat);m.castShadow=m.receiveShadow=true;scene.add(m);return m}
const base=solid(new T.BoxGeometry(.14,.035,.13),dark),post=solid(new T.CylinderGeometry(.018,.025,.60,24),steel),link=solid(new T.CylinderGeometry(.011,.011,1,16),steel);
base.position.set(.48,top+.0175,-.30);post.position.set(.48,top+.335,-.30);
const mount=V(.48,top+.635,-.30);
function rod(m,a,b){const d=b.clone().sub(a);m.position.copy(a).add(b).multiplyScalar(.5);m.quaternion.setFromUnitVectors(V(0,1,0),d.clone().normalize());m.scale.set(1,d.length(),1)}
const plane=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({color:0x316e9a,transparent:true,opacity:.14,side:T.DoubleSide,depthWrite:false}));scene.add(plane);
const planeEdges=new T.LineSegments(new T.EdgesGeometry(new T.PlaneGeometry(1,1)),new T.LineBasicMaterial({color:0x225575,transparent:true,opacity:.95}));plane.add(planeEdges);
const smooth=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)};
const bounds=r=>r.depth.map((d,i)=>{const lo=Number(BigInt(r.index[i]))*L.initialSize*2**(-d)-L.initialSize/2;return[lo,lo+r.size[i]]});
const extent=(r,max)=>r.size.map(x=>W*x/max);
const center=r=>bounds(r).map(([a,b])=>(a+b)/2);
function stageRoot(n){const s=stageOf(n);return s.n===0?L.events[0].parent:L.events[s.n-1].kept}
function localRange(r,sr,axis){
 const delta=r.depth[axis]-sr.depth[axis];
 const scale=2**(-delta);
 const j=BigInt(r.index[axis])-(BigInt(sr.index[axis])<<BigInt(delta));
 const lo=Number(j)*scale;return [lo,lo+scale];
}
function hash(x,y,z){let a=Math.imul(x+113,73856093)^Math.imul(y+31,19349663)^Math.imul(z+71,83492791);a=Math.imul(a^(a>>>16),2246822519);return ((a^(a>>>13))>>>0)/4294967295}
function field(p,stage){
 const [x,y,z]=p;
 if(stage==='flesh'){
  const smoothNoise=(freq)=>{
   const q=p.map(v=>v*freq),b=q.map(Math.floor),t=q.map((v,a)=>smooth(v-b[a]));
   let sum=0;
   for(let i=0;i<2;i++)for(let j=0;j<2;j++)for(let k=0;k<2;k++)
    sum+=hash(b[0]+i,b[1]+j,b[2]+k)*(i?t[0]:1-t[0])*(j?t[1]:1-t[1])*(k?t[2]:1-t[2]);
   return sum;
  };
  const v=.65*smoothNoise(22)+.25*smoothNoise(67)+.10*smoothNoise(163);
  return[213+31*v,59+33*v,64+31*v];
 }
 if(stage==='cells'){
  // 3D Voronoi boundary field. Both children sample the same coordinates.
  const q=p.map(v=>v*9),b=q.map(Math.floor);let a=1e9,c=1e9;
  for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++){
   const u=b[0]+i,v=b[1]+j,w=b[2]+k,dd=(q[0]-u-.22-.56*hash(u,v,w))**2+(q[1]-v-.22-.56*hash(v,w,u))**2+(q[2]-w-.22-.56*hash(w,u,v))**2;
   if(dd<a){c=a;a=dd}else if(dd<c)c=dd;
  }
  return c-a<.12?[242,192,160]:[196+22*Math.min(1,a),84,97];
 }
 if(stage==='wall'||stage==='fibres'){
  // Schematic cross-sections of microfibril bundles, sampled in a common 3D
  // coordinate field. Avoid the previous repeating decorative weave.
  const q=stage==='wall'?[y+.08*Math.sin(x*9+z*4),z+.06*Math.sin(x*11+y*5)]:[y+.04*Math.sin(x*7),z+.035*Math.cos(x*9)];
  const n=stage==='wall'?12:7,uv=q.map(v=>v*n),base=uv.map(Math.floor);
  let d=1e6;
  for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){
   const u=base[0]+i,v=base[1]+j;
   const cy=u+.26+.48*hash(u,v,9),cz=v+.26+.48*hash(v,u,11);
   d=Math.min(d,Math.hypot(uv[0]-cy,uv[1]-cz));
  }
  const k=1-smooth((d-.22)/.25),m=.5+.5*Math.sin(x*19+q[0]*4+q[1]*7);
  return stage==='wall'?[154+77*k+7*m,116+84*k+6*m,83+92*k]:[173+64*k+8*m,145+78*k,102+116*k];
 }
 return[159,191,216];
}
function faceMap(r,sr,face,stage){
 const c=document.createElement('canvas');c.width=c.height=96;const ctx=c.getContext('2d'),im=ctx.createImageData(96,96);
 const axis=Math.floor(face/2),plus=face%2===0, ranges=[0,1,2].map(a=>localRange(r,sr,a));
 // Three.js BoxGeometry face UV orientation, preserving a common coordinate field.
 const axes=[[2,1,-1,1],[2,1,1,1],[0,2,1,-1],[0,2,1,1],[0,1,1,1],[0,1,-1,1]][face];
 for(let y=0;y<96;y++)for(let x=0;x<96;x++){
  const p=[0,0,0];p[axis]=ranges[axis][plus?1:0];
  const u=axes[2]>0?x/95:1-x/95,v=axes[3]>0?1-y/95:y/95;
  for(const [a,k] of [[axes[0],u],[axes[1],v]])p[a]=ranges[a][0]+(ranges[a][1]-ranges[a][0])*k;
  const rgb=field(p,stage),i=4*(y*96+x);im.data.set([...rgb,255],i);
 }
 ctx.putImageData(im,0,0);const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;return tex;
}
const geoSphere=new T.SphereGeometry(1,12,8);
const edgeMat=new T.LineBasicMaterial({color:0x203d5c,transparent:true,opacity:1});
function sampleCloud(g,r,sr,dims,stage){
 const ranges=[0,1,2].map(a=>localRange(r,sr,a));
 const target=[0,1,2].map(a=>anchorFraction(sr,a));
 const factor=dims[0]/(ranges[0][1]-ranges[0][0]);
 const toLocal=p=>p.map((v,a)=>(v-(ranges[a][0]+ranges[a][1])/2)*factor);
 const offset=(p,x,y,z)=>[p[0]+x,p[1]+y,p[2]+z];
 const inside=p=>p.every((v,a)=>v>=ranges[a][0]&&v<=ranges[a][1]);
 // Clip all triangle surfaces to the same AABB. No fake new particle is created.
 function clipPoly(poly,axis,bound,sign){
  const out=[];if(!poly.length)return out;
  let a=poly.at(-1),da=(a[axis]-bound)*sign;
  for(const b of poly){
   const db=(b[axis]-bound)*sign;
   if((da>=0)!=(db>=0)){const k=da/(da-db);out.push(a.map((v,i)=>v+(b[i]-v)*k))}
   if(db>=0)out.push(b);
   a=b;da=db;
  }return out;
 }
 function clippedGeometry(base,transform){
  const a=base.attributes.position,idx=base.index,verts=[];
  const len=idx?idx.count:a.count;
  for(let i=0;i<len;i+=3){
   let p=[0,1,2].map(j=>{const q=idx?idx.getX(i+j):i+j;return transform([a.getX(q),a.getY(q),a.getZ(q)])});
   for(let ax=0;ax<3&&p.length;ax++){p=clipPoly(p,ax,ranges[ax][0],1);p=clipPoly(p,ax,ranges[ax][1],-1)}
   for(let k=1;k+1<p.length;k++)verts.push(...toLocal(p[0]),...toLocal(p[k]),...toLocal(p[k+1]));
  }
  if(!verts.length)return null;
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(verts,3));geo.computeVertexNormals();return geo;
 }
 const atomColors={C:'#374c5a',O:'#db4847',H:'#f8f4ea',P:'#dc6158',N:'#7899c0',U:'#e5a04b',D:'#6588c9'};
 function marker(p,rr,type){
  if(p.some((v,a)=>v+rr<ranges[a][0]||v-rr>ranges[a][1]))return;
  const color=atomColors[type],mat=wet(color,{roughness:.42,clearcoat:.23,side:T.DoubleSide});
  if(p.every((v,a)=>v-rr>=ranges[a][0]&&v+rr<=ranges[a][1])){
   const m=new T.Mesh(new T.SphereGeometry(rr*factor,20,14),mat);m.position.set(...toLocal(p));g.add(m);return;
  }
  const base=new T.SphereGeometry(1,20,14),geo=clippedGeometry(base,v=>offset(p,...v.map(x=>x*rr)));base.dispose();
  if(geo)g.add(new T.Mesh(geo,mat));else mat.dispose();
 }
 function bond(a,b,rr=.005){
  const d=new T.Vector3(...b).sub(new T.Vector3(...a)),mid=a.map((v,i)=>(v+b[i])/2),q=new T.Quaternion().setFromUnitVectors(V(0,1,0),d.clone().normalize());
  const base=new T.CylinderGeometry(rr,rr,d.length(),8,1,false);
  const geo=clippedGeometry(base,v=>offset(mid,...new T.Vector3(...v).applyQuaternion(q).toArray()));base.dispose();
  if(geo)g.add(new T.Mesh(geo,std('#a2b4c2',.46,.12)));
 }
 function glucose(c,rot=0){
  // Schematic glucopyranose graph: C1..C5, O5 ring, C6 branch,
  // five hydroxyl groups and seven C-bound hydrogens. Not an exact conformer.
  const angle=i=>i*Math.PI/3+rot,ring=Array.from({length:6},(_,i)=>offset(c,.043*Math.cos(angle(i)),.043*Math.sin(angle(i)),.006*(i%2?1:-1)));
  const types=['C','C','C','C','C','O'];
  for(let i=0;i<6;i++){marker(ring[i],types[i]==='C'?.017:.015,types[i]);bond(ring[i],ring[(i+1)%6])}
  for(let i=0;i<5;i++){
   const p=ring[i],h=offset(p,0,0,i%2?-.031:.031);marker(h,.009,'H');bond(p,h,.0035);
   if(i<4){const o=offset(p,.032*Math.cos(angle(i)),.032*Math.sin(angle(i)),i%2?.016:-.016),hh=offset(o,.018*Math.cos(angle(i)),.018*Math.sin(angle(i)),.009);marker(o,.015,'O');marker(hh,.009,'H');bond(p,o);bond(o,hh,.0035)}
  }
  const p=ring[4],c6=offset(p,.045*Math.cos(angle(4)),.045*Math.sin(angle(4)),.014),o=offset(c6,.029*Math.cos(angle(4)),.029*Math.sin(angle(4)),.014),h=offset(o,0,0,.022);
  marker(c6,.017,'C');marker(o,.015,'O');marker(h,.009,'H');bond(p,c6);bond(c6,o);bond(o,h,.0035);
  for(const sign of [-1,1]){const hh=offset(c6,sign*.021,0,-.026);marker(hh,.009,'H');bond(c6,hh,.0035)}
 }
 if(stage==='molecules'){
  // Place C1 of one glucose molecule at the persistent feature anchor.
  const c=offset(target,-.043,0,.006);glucose(c);
  for(const [x,y,z,rot] of [[-.23,.20,.19,.5],[.24,-.21,-.17,1.2],[.22,.22,-.21,2.0],[-.22,-.24,.22,3.2]])glucose(offset(c,x,y,z),rot);
  return;
 }
 if(stage==='nucleus'){
  // Carbon-12 schematic, not a measured classical arrangement of nucleons.
  const coords=[[-1,-1,0],[-1,1,0],[1,-1,0],[1,1,0],[-1,0,-1],[-1,0,1],[1,0,-1],[1,0,1],[0,-1,-1],[0,-1,1],[0,1,-1],[0,1,1]];
  const a=coords[0];for(let i=0;i<coords.length;i++){const q=coords[i];marker(offset(target,...q.map((v,j)=>(v-a[j])*.073)),.068,i%2?'N':'P')}
  return;
 }
 if(stage==='proton'||stage==='quarks'){
  // Valence-content markers, NOT hard particles or measured locations.
  // Keep the highlighted feature inside the proton field; no free quark.
  marker(target,.078,'U');marker(offset(target,.17,.075,.015),.078,'U');marker(offset(target,.075,-.145,-.025),.078,'D');
 }
 if(stage==='quark-region')return; // deliberately unresolved, not invented internal structure
 // Probability/field sample visualization. No trajectories or measured density.
 const points=[],colors=[],palette=(stage==='atom'?['#244a85','#446ba8','#203d69']:['#624d93','#8463ab','#b98152']).map(x=>new T.Color(x));
 const sigma=stage==='atom'?.22:.24,focus=stage==='atom'?.07:.12;
 for(let i=0;i<2000;i++){
  const uv=[hash(i,8,2),hash(i,9,3),hash(i,10,4)],q=uv.map((v,a)=>ranges[a][0]+v*(ranges[a][1]-ranges[a][0]));
  const d=q.reduce((sum,v,a)=>sum+(v-target[a])**2,0),density=.66*Math.exp(-d/(2*sigma*sigma))+.23*Math.exp(-d/(2*focus*focus));
  if(hash(i,11,5)>density)continue;
  points.push(...uv.map((v,a)=>(v-.5)*dims[a]));colors.push(...palette[Math.floor(hash(i,12,6)*palette.length)%palette.length].toArray());
 }
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(points,3));geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
 g.add(new T.Points(geo,new T.PointsMaterial({vertexColors:true,size:.012,transparent:true,opacity:.78,sizeAttenuation:true,depthWrite:false})));
 if(stage==='atom'){
  // Nucleus marker intentionally enlarged for legibility, not to scale.
  marker(target,.012,'P');
 }
}
function makeRegion(r,parent,stage,n,macro){
 const g=new T.Group(),max=Math.max(...parent.size),dims=extent(r,max);
 if(macro){
   const m=piece(bounds(r)),ctr=center(r);m.scale.setScalar(W/max);m.position.set(...ctr.map(x=>-x*W/max));g.add(m);
 }else{
   const sr=stageRoot(n),opaque=['flesh','cells','wall','fibres'].includes(stage);
   const geo=new T.BoxGeometry(...dims);
   const mats=opaque?Array.from({length:6},(_,i)=>wet('#ffffff',{map:faceMap(r,sr,i,stage),roughness:.43,clearcoat:.22})):membrane('#91b9db',.045);
   const m=new T.Mesh(geo,mats);m.castShadow=opaque;m.receiveShadow=opaque;g.add(m);
   if(!opaque){
    g.add(new T.LineSegments(new T.EdgesGeometry(geo),edgeMat));
    // Real thin rods keep region boundaries legible at preview resolution.
    for(let ax=0;ax<3;ax++){
     const u=(ax+1)%3,v=(ax+2)%3;
     for(const a of [-1,1])for(const b of [-1,1]){
      const pos=V();pos.setComponent(u,a*dims[u]/2);pos.setComponent(v,b*dims[v]/2);
      const e=new T.Mesh(new T.CylinderGeometry(.00095,.00095,dims[ax],6),std('#294d68',.65,.05));
      e.quaternion.setFromUnitVectors(V(0,1,0),V().setComponent(ax,1));e.position.copy(pos);g.add(e);
     }
    }
    sampleCloud(g,r,sr,dims,stage);
   }
 }
 return g;
}
function dispose(g){
 g.traverse(o=>{if(o.geometry&&o.geometry!==geoSphere)o.geometry.dispose();for(const m of Array.isArray(o.material)?o.material:[o.material]){if(!m||m===edgeMat)continue;if(m.map)m.map.dispose();m.dispose()}});
 root.remove(g);
}
let active=null;
function buildEvent(e){
 if(active){for(const g of [active.parent,active.kept,active.off])dispose(g)}
 const n=e.n-1,stage=stageOf(n).stage,macro=n<9,physical=n<24;
 const parent=makeRegion(e.parent,e.parent,stage,n,macro),kept=makeRegion(e.kept,e.parent,stage,n,macro),off=makeRegion(e.discarded,e.parent,stage,n,macro);
 root.add(parent,kept,off);
 active={id:e.n,parent,kept,off,macro,physical,stage};
 return active;
}
function labelSize(m){if(m>=.01)return(m*100).toPrecision(3)+' cm';if(m>=.001)return(m*1000).toPrecision(3)+' mm';if(m>=1e-6)return(m*1e6).toPrecision(3)+' µm';if(m>=1e-9)return(m*1e9).toPrecision(3)+' nm';if(m>=1e-12)return(m*1e12).toPrecision(3)+' pm';if(m>=1e-15)return(m*1e15).toPrecision(3)+' fm';return m.toExponential(2)+' m'}
const hud=document.createElement('canvas');hud.width=1024;hud.height=512;const ctx=hud.getContext('2d'),tex=new T.CanvasTexture(hud);tex.colorSpace=T.SRGBColorSpace;
const d=.6,hw=2*d*Math.tan(42*Math.PI/360)*9/16;
const info=new T.Mesh(new T.PlaneGeometry(hw,hw/2),new T.MeshBasicMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false,toneMapped:false}));info.position.set(0,.15,-d);info.renderOrder=1000;info.userData.noEnv=true;camera.add(info);scene.add(camera);
let lastLabel='';
function hudAt(p){
 const n=p.n,stage=stageOf(p.event.n-1),size=labelSize(Math.max(...p.region.size)),key=n+'|'+stage.stage;
 if(key===lastLabel)return;lastLabel=key;ctx.clearRect(0,0,1024,512);ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';
 for(const [str,y,fs] of [[n+(n===1?' CUT':' CUTS'),96,92],[size+' REGION',198,53],[stage.label,277,42],[n>=159?'NO OBSERVED SUBSTRUCTURE':n>=24?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY',350,33]]){
  ctx.font='700 '+fs+'px Arial';ctx.lineWidth=9;ctx.strokeStyle='#18384d';ctx.strokeText(str,512,y);ctx.fillStyle='#ffffff';ctx.fillText(str,512,y)
 }tex.needsUpdate=true;
}
const F=t=>Math.min(L.totalFrames-1e-5,t*L.fps);
film.subject('region',()=>({c:V(0,top+.16,0),r:.18}));
film.act=t=>{
 const p=poseAt(L,F(t)),e=p.event,a=active?.id===e.n?active:buildEvent(e);
 const max=Math.max(...e.parent.size),dims=extent(e.parent,max),dimChild=extent(e.kept,max),side=e.keepSide?1:-1,axis=e.axis;
 const offGap=.65*dims[axis]*p.separation,centerOffset=side*dims[axis]/4;
 const keptPos=V(),offPos=V();keptPos.setComponent(axis,centerOffset);offPos.setComponent(axis,-centerOffset);
 if(axis===1&&a.physical){offPos.x+=.32*p.separation;offPos.y=-dims[1]/4;}
 else offPos.setComponent(axis,-centerOffset-side*offGap);
 // Reframe retained child by moving the local region, not by swapping to a new model.
 const scale=1+(Math.max(...e.parent.size)/Math.max(...e.kept.size)-1)*p.separation;
 root.scale.setScalar(scale);root.position.set(0,top+.17,0);
 if(p.split)root.position.addScaledVector(keptPos,-p.separation*scale);
 a.parent.visible=!p.split;a.kept.visible=a.off.visible=p.split;a.kept.position.copy(keptPos);a.off.position.copy(offPos);
 if(a.physical){
   // Rest retained piece on the support; offcut moves down to the same support.
   const main=p.split?a.kept:a.parent;root.updateMatrixWorld(true);
   const box=new T.Box3().setFromObject(main);root.position.y+=top-box.min.y;
   if(p.split&&p.separation>.1){root.updateMatrixWorld(true);const ob=new T.Box3().setFromObject(a.off);a.off.position.y+=Math.max(0,top-ob.min.y)/scale;}
 }
 table.visible=sh.visible=base.visible=post.visible=link.visible=blade.visible=a.physical;
 plane.visible=!a.physical&&p.phase<.88;
 const normal=V();normal.setComponent(axis,1);const travel=axis===1?2:1,up=V();up.setComponent(travel,1);const long=normal.clone().cross(up);
 const q=new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(normal,up,long));
 const cutter=V();cutter.copy(root.position);const sweep=p.split?1-smooth((p.phase-.5)*2):p.sweep;
 cutter.setComponent(travel,cutter.getComponent(travel)+(0.78-1.36*sweep)*dims[travel]*scale);
 if(a.physical){
  blade.quaternion.copy(q);blade.position.copy(cutter);blade.scale.setScalar(1.12);rod(link,mount,V(0,.032,-.29).multiplyScalar(1.12).applyQuaternion(q).add(cutter));
 }else{
  plane.quaternion.setFromUnitVectors(V(0,0,1),normal);const u=(axis+1)%3,v=(axis+2)%3;
  // Make the symbolic cutter a finite rectangle on the same midplane, sweeping visibly.
  plane.scale.set(dims[u]*scale*1.10,dims[v]*scale*1.10,1);plane.position.copy(cutter);
 }
 hudAt(p);
 window.cutDiagnostic={n:p.n,region:p.region.id,parent:e.parent.id,kept:e.kept.id,discarded:e.discarded.id,axis,split:p.split,stage:a.stage,size:p.region.size};
};
export const ready=film.start();
