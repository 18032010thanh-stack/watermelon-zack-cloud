// Diagnostic renderer: one retained region, stock author engine and camera.
// This is a geometry/continuity probe, not a finished scientific visualization.
import {createFilm} from '../engine.js';
import {makeTable,std,contactShadow} from '../props.js';
import {wet,membrane} from '../anatomy.js';
import {piece,knife} from '../pilot/watermelon.js';
import {buildLedger,poseAt,stageOf} from './cut-ledger.mjs';
const film=await createFilm(),{THREE:T,scene,camera}=film;
const L=buildLedger(),V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const W=.34,top=.75,EPS=1e-7,root=new T.Group();scene.add(root);
const table=makeTable({plank:true,x0:-.75,x1:.75,z0:-.5,z1:.5,maps:film.TEX.wood,tint:new T.Color(.65,.68,.71),apron:0x9c5936});scene.add(table);
const sh=contactShadow(scene,0,top,0,.18);sh.userData.noEnv=true;
const blade=knife(film);scene.add(blade);
const steel=std('#a9b8bf',.32,.7),dark=std('#42515a',.46,.22);
function solid(geo,mat){const m=new T.Mesh(geo,mat);m.castShadow=m.receiveShadow=true;scene.add(m);return m}
const base=solid(new T.BoxGeometry(.14,.035,.13),dark),post=solid(new T.CylinderGeometry(.018,.025,.60,24),steel),link=solid(new T.CylinderGeometry(.011,.011,1,16),steel);
base.position.set(.48,top+.0175,-.30);post.position.set(.48,top+.335,-.30);
const mount=V(.48,top+.635,-.30);
function rod(m,a,b){const d=b.clone().sub(a);m.position.copy(a).add(b).multiplyScalar(.5);m.quaternion.setFromUnitVectors(V(0,1,0),d.clone().normalize());m.scale.set(1,d.length(),1)}
const plane=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({color:0x316e9a,transparent:true,opacity:.095,side:T.DoubleSide,depthWrite:false}));scene.add(plane);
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
 if(stage==='flesh'){const v=.5+.5*Math.sin(x*73+Math.sin(z*83))*Math.sin(y*61+z*29);return[216+24*v,62+25*v,66+25*v]}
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
  const a=.5+.5*Math.cos(85*y+2*Math.sin(30*x)+3*z),b=.5+.5*Math.cos(79*z+Math.sin(38*x));
  const k=Math.pow(Math.max(a,b),5);return[151+92*k,119+94*k,79+95*k];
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
const edgeMat=new T.LineBasicMaterial({color:0x254e70,transparent:true,opacity:.94});
function sampleCloud(g,r,sr,dims,stage){
 // Density samples are visualization markers, not particles or measured distributions.
 // Sample the same continuous field in parent and children; resampling is not motion.
 const ranges=[0,1,2].map(a=>localRange(r,sr,a)),points=[],colors=[];
 const target=[0,1,2].map(a=>{
  const den=100n,depth=BigInt(sr.depth[a]),prefix=BigInt(sr.index[a]);
  return Number([43n,47n,41n][a]*(1n<<depth)-den*prefix)/100;
 });
 const palette=(stage==='molecules'?['#c13f44','#f2e5cd','#324355']:stage==='atom'?['#315284','#5275b2','#30446b']:stage==='nucleus'?['#c9584b','#53749b']:['#ad7045','#5264a7','#695b9c']).map(x=>new T.Color(x));
 // Relative density field in stage coordinates; no discrete particle paths.
 const sigma=stage==='atom'?.28:stage==='quark-region'?.13:.23;
 const focus=stage==='atom'?.085:stage==='quark-region'?.035:.12;
 const size=Math.max(...ranges.map(([a,b])=>b-a));
 for(let i=0;i<2000;i++){
  const uv=[hash(i,8,2),hash(i,9,3),hash(i,10,4)];
  const q=uv.map((v,a)=>ranges[a][0]+v*(ranges[a][1]-ranges[a][0]));
  const d=q.reduce((sum,v,a)=>sum+(v-target[a])**2,0);
  const density=.64*Math.exp(-d/(2*sigma*sigma))+.25*Math.exp(-d/(2*focus*focus));
  if(hash(i,11,5)>density)continue;
  // Once the probe region becomes smaller than the nominal field scale, it
  // shows unresolved density, not a new invented particle or internal structure.
  const c=palette[Math.floor(hash(i,12,6)*palette.length)%palette.length];
  points.push(...uv.map((v,a)=>(v-.5)*dims[a]));colors.push(...c.toArray());
 }
 const geometry=new T.BufferGeometry();geometry.setAttribute('position',new T.Float32BufferAttribute(points,3));geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3));
 const material=new T.PointsMaterial({vertexColors:true,size:.0085,transparent:true,opacity:.72,sizeAttenuation:true,depthWrite:false});
 g.add(new T.Points(geometry,material));
 // A schematic feature marker at a persistent region address, only where
 // meaningful. Do not render an isolated quark or a quark surface.
 if(stage==='atom'||stage==='nucleus'||stage==='proton'){
  if(target.every((v,i)=>v>=ranges[i][0]&&v<ranges[i][1])){
   const p=target.map((v,i)=>((v-ranges[i][0])/(ranges[i][1]-ranges[i][0])-.5)*dims[i]);
   const rr=Math.min(Math.min(...dims)*.13,.018*Math.max(1,1/(size*10)));
   const m=new T.Mesh(new T.SphereGeometry(rr,16,12),wet(stage==='atom'?'#d87f69':'#d49a59',{roughness:.48,clearcoat:.16}));m.position.set(...p);g.add(m);
  }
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
   if(!opaque){g.add(new T.LineSegments(new T.EdgesGeometry(geo),edgeMat));sampleCloud(g,r,sr,dims,stage)}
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
 const n=e.n-1,stage=stageOf(n).stage,macro=n<9;
 const parent=makeRegion(e.parent,e.parent,stage,n,macro),kept=makeRegion(e.kept,e.parent,stage,n,macro),off=makeRegion(e.discarded,e.parent,stage,n,macro);
 root.add(parent,kept,off);
 active={id:e.n,parent,kept,off,macro,stage};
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
 for(const [str,y,fs] of [[n+' CUTS',96,92],[size+' REGION',198,53],[stage.label,277,42],[n>=9?'IDEALIZED REGION DIVISION':'GEOMETRY STUDY',350,33]]){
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
 if(axis===1&&a.macro){offPos.x+=.32*p.separation;offPos.y=-dims[1]/4;}
 else offPos.setComponent(axis,-centerOffset-side*offGap);
 // Reframe retained child by moving the local region, not by swapping to a new model.
 const scale=1+(Math.max(...e.parent.size)/Math.max(...e.kept.size)-1)*p.separation;
 root.scale.setScalar(scale);root.position.set(0,top+.17,0);
 if(p.split)root.position.addScaledVector(keptPos,-p.separation*scale);
 a.parent.visible=!p.split;a.kept.visible=a.off.visible=p.split;a.kept.position.copy(keptPos);a.off.position.copy(offPos);
 if(a.macro){
   // Rest retained piece on the support; offcut moves down to the same support.
   const main=p.split?a.kept:a.parent;root.updateMatrixWorld(true);
   const box=new T.Box3().setFromObject(main);root.position.y+=top-box.min.y;
   if(p.split&&p.separation>.1){root.updateMatrixWorld(true);const ob=new T.Box3().setFromObject(a.off);a.off.position.y+=Math.max(0,top-ob.min.y)/scale;}
 }
 table.visible=sh.visible=base.visible=post.visible=link.visible=blade.visible=a.macro;
 plane.visible=!a.macro&&p.phase<.88;
 const normal=V();normal.setComponent(axis,1);const travel=axis===1?2:1,up=V();up.setComponent(travel,1);const long=normal.clone().cross(up);
 const q=new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(normal,up,long));
 const cutter=V();cutter.copy(root.position);const sweep=p.split?1-smooth((p.phase-.5)*2):p.sweep;
 cutter.setComponent(travel,cutter.getComponent(travel)+(0.78-1.36*sweep)*dims[travel]*scale);
 if(a.macro){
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
