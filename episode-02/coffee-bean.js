// Episode 02 only. Analytic implicit bean with shared deterministic spatial
// field and closed clipped boundary. All cut children sample identical coordinates.
import * as T from 'three';
const N=56, L=.006, eps=1e-10;
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function hash(x,y,z){let a=Math.imul(x+113,73856093)^Math.imul(y+31,19349663)^Math.imul(z+71,83492791);a=Math.imul(a^(a>>>16),2246822519);return ((a^(a>>>13))>>>0)/4294967295}
function noise(x,y,z,f){
 const q=[x,y,z].map(v=>v*f),b=q.map(Math.floor),t=q.map((v,a)=>{const u=v-b[a];return u*u*(3-2*u)});
 let n=0;for(let i=0;i<2;i++)for(let j=0;j<2;j++)for(let k=0;k<2;k++)n+=hash(b[0]+i,b[1]+j,b[2]+k)*(i?t[0]:1-t[0])*(j?t[1]:1-t[1])*(k?t[2]:1-t[2]);
 return n;
}
function sdf(p){
 const [x,y,z]=p.map(v=>v/L);
 const bend=.09*Math.sin(z*2.6), asym=1+.07*z;
 const oval=Math.sqrt(((x-bend)/(.69*asym))**2+((y+.02)/.48)**2+(z/.96)**2)-1;
 // Rounded longitudinal crease recessed into the upper surface.
 const seamX=.05*Math.sin(z*4.1)+.035*z;
 const groove=(.48+.09*Math.sin(z*3.2))*Math.exp(-(((x-seamX)/.12)**2))*Math.max(0,1-z*z);
 const g=y>0?groove*clamp(y/.28,0,1):0;
 return oval+g+.024*(noise(x,y,z,18)-.5);
}
const tetra=[[0,5,1,6],[0,1,2,6],[0,2,3,6],[0,3,7,6],[0,7,4,6],[0,4,5,6]];
const corners=[[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]];
// Cache full outer mesh once, in a single canonical coordinate frame.
// Subsequent cuts clip triangles and generate cut-plane polygons.
let cached;
function originalTriangles(){
 if(cached)return cached;const faces=[];
 const step=2*L/N;
 for(let i=0;i<N;i++)for(let j=0;j<N;j++)for(let k=0;k<N;k++){
  const pts=corners.map(c=>[i,j,k].map((a,b)=>-L+(a+c[b])*step)),v=pts.map(sdf);
  if(v.every(a=>a<0)||v.every(a=>a>=0))continue;
  for(const ids of tetra){
   const cross=[];
   for(let a=0;a<4;a++)for(let b=a+1;b<4;b++){const A=ids[a],B=ids[b];if((v[A]<0)===(v[B]<0))continue;
    const t=v[A]/(v[A]-v[B]);cross.push(pts[A].map((x,c)=>x+(pts[B][c]-x)*t))}
   if(cross.length<3)continue;
   const center=new T.Vector3(...cross[0]).multiplyScalar(0);for(const p of cross)center.add(new T.Vector3(...p));center.divideScalar(cross.length);
   const c=center.toArray(),gradient=new T.Vector3(...c.map((_,a)=>{const p=c.slice(),q=c.slice();p[a]+=1e-6;q[a]-=1e-6;return sdf(p)-sdf(q)})).normalize();
   if(gradient.lengthSq()<.01)continue;
   const u=new T.Vector3(...cross[0]).sub(center).normalize(),w=gradient.clone().cross(u);
   cross.sort((a,b)=>Math.atan2(new T.Vector3(...a).sub(center).dot(w),new T.Vector3(...a).sub(center).dot(u))-Math.atan2(new T.Vector3(...b).sub(center).dot(w),new T.Vector3(...b).sub(center).dot(u)));
   for(let q=1;q+1<cross.length;q++)faces.push([cross[0],cross[q],cross[q+1]]);
  }
 }
 cached=faces;return faces;
}
function clip(poly,axis,bound,sign){
 const out=[];if(!poly.length)return out;
 let a=poly.at(-1),da=(a[axis]-bound)*sign;
 for(const b of poly){const db=(b[axis]-bound)*sign;
  if((da>=0)!=(db>=0)){const t=da/(da-db);out.push(a.map((v,i)=>v+(b[i]-v)*t))}
  if(db>=0)out.push(b);a=b;da=db;
 }return out;
}
function field(p,inside){
 const [x,y,z]=p.map(v=>v/L);
 const n=.58*noise(x,y,z,15)+.29*noise(x,y,z,48)+.13*noise(x,y,z,117);
 if(!inside){
  const seamX=.05*Math.sin(z*4.1)+.035*z;
  const crease=y>0?Math.exp(-(((x-seamX)/.10)**2))*Math.max(0,1-z*z):0;
  const shade=1-.62*crease;
  return new T.Color().setRGB((.075+.12*n)*shade,(.025+.058*n)*shade,(.009+.025*n)*shade);
 }
 const q=[x,y,z].map(v=>v*29),b=q.map(Math.floor);let d=10;
 for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++){
  const a=b[0]+i,c=b[1]+j,e=b[2]+k;
  d=Math.min(d,Math.hypot(q[0]-a-.22-.56*hash(a,c,e),q[1]-c-.22-.56*hash(c,e,a),q[2]-e-.22-.56*hash(e,a,c)));
 }
 const pore=d<.29?.27:clamp((d-.29)/.19,0,1)*.73+.27;
 return new T.Color().setRGB((.17+.20*n)*pore,(.062+.112*n)*pore,(.023+.058*n)*pore);
}
export function coffeePiece(bounds){
 const g=new T.Group(),positions=[[],[]],colors=[[],[]];
 function triangle(a,b,c,m){
  const x=new T.Vector3(...b).sub(new T.Vector3(...a)),y=new T.Vector3(...c).sub(new T.Vector3(...a));
  if(x.cross(y).lengthSq()<1e-28)return;
  for(const p of [a,b,c]){positions[m].push(...p);colors[m].push(...field(p,m===1).toArray())}
 }
 for(const f of originalTriangles()){
  let poly=f;for(let a=0;a<3&&poly.length;a++){poly=clip(poly,a,bounds[a][0],1);poly=clip(poly,a,bounds[a][1],-1)}
  for(let i=1;i+1<poly.length;i++)triangle(poly[0],poly[i],poly[i+1],0);
 }
 // Cut faces: deterministic adaptive sampling; clipping the implicit surface on
 // the exact plane. This is an approximate cap, not a proven watertight mesh.
 for(let a=0;a<3;a++)for(const side of [0,1]){
  const p=bounds[a][side];if(Math.abs(Math.abs(p)-L)<eps)continue;
  const u=(a+1)%3,v=(a+2)%3;
  const point=(i,j)=>{const q=[0,0,0];q[a]=p;q[u]=bounds[u][0]+(bounds[u][1]-bounds[u][0])*i/N;q[v]=bounds[v][0]+(bounds[v][1]-bounds[v][0])*j/N;return q};
  for(let i=0;i<N;i++)for(let j=0;j<N;j++){
   const q=[point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)];
   for(const ids of [[0,1,2],[0,2,3]]){
    const t=ids.map(id=>q[id]),poly=[];let A=t.at(-1),da=sdf(A);
    for(const B of t){const db=sdf(B);if((da<0)!=(db<0)){const f=da/(da-db);poly.push(A.map((x,k)=>x+(B[k]-x)*f))}if(db<0)poly.push(B);A=B;da=db;}
    for(let k=1;k+1<poly.length;k++)side?triangle(poly[0],poly[k],poly[k+1],1):triangle(poly[0],poly[k+1],poly[k],1);
   }
  }
 }
 for(let m=0;m<2;m++){
  if(!positions[m].length)continue;
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(positions[m],3));geo.setAttribute('color',new T.Float32BufferAttribute(colors[m],3));geo.computeVertexNormals();
  const mesh=new T.Mesh(geo,new T.MeshStandardMaterial({vertexColors:true,roughness:m?.91:.66,metalness:0,side:T.DoubleSide}));mesh.castShadow=mesh.receiveShadow=true;g.add(mesh);
 }
 return g;
}
