// Standalone port of sets.js iceCream() and sdf.js surface nets from zackd-skill.zip.
import * as THREE from 'three';
const len=(x,y,z)=>Math.sqrt(x*x+y*y+z*z);
const sphere=(p,c,r)=>len(p[0]-c[0],p[1]-c[1],p[2]-c[2])-r;
function capsule(p,a,b,ra,rb=ra){const bax=b[0]-a[0],bay=b[1]-a[1],baz=b[2]-a[2],pax=p[0]-a[0],pay=p[1]-a[1],paz=p[2]-a[2];const h=Math.max(0,Math.min(1,(pax*bax+pay*bay+paz*baz)/(bax*bax+bay*bay+baz*baz)));return len(pax-bax*h,pay-bay*h,paz-baz*h)-(ra+(rb-ra)*h)}
function smin(a,b,k){const h=Math.max(k-Math.abs(a-b),0)/k;return Math.min(a,b)-h*h*k*.25}
function noise3(x,y,z){const h=(i,j,k)=>{const s=Math.sin(i*127.1+j*311.7+k*74.7)*43758.5453;return(s-Math.floor(s))*2-1};const xi=Math.floor(x),yi=Math.floor(y),zi=Math.floor(z),xf=x-xi,yf=y-yi,zf=z-zi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf),w=zf*zf*(3-2*zf),L=(a,b,t)=>a+(b-a)*t;return L(L(L(h(xi,yi,zi),h(xi+1,yi,zi),u),L(h(xi,yi+1,zi),h(xi+1,yi+1,zi),u),v),L(L(h(xi,yi,zi+1),h(xi+1,yi,zi+1),u),L(h(xi,yi+1,zi+1),h(xi+1,yi+1,zi+1),u),v),w)}
function mesh(f,bounds,step){
 const [mn,mx]=bounds,nx=Math.ceil((mx[0]-mn[0])/step)+1,ny=Math.ceil((mx[1]-mn[1])/step)+1,nz=Math.ceil((mx[2]-mn[2])/step)+1;
 const V=new Float32Array(nx*ny*nz),id=(i,j,k)=>i+nx*(j+ny*k),p=[0,0,0];
 for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){p[0]=mn[0]+i*step;p[1]=mn[1]+j*step;p[2]=mn[2]+k*step;V[id(i,j,k)]=f(p)}
 const cell=new Int32Array((nx-1)*(ny-1)*(nz-1)).fill(-1),cid=(i,j,k)=>i+(nx-1)*(j+(ny-1)*k);
 const pos=[],EDGES=[[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]],cv=new Float32Array(8);
 for(let k=0;k<nz-1;k++)for(let j=0;j<ny-1;j++)for(let i=0;i<nx-1;i++){
 let mask=0;for(let c=0;c<8;c++){cv[c]=V[id(i+(c&1),j+((c>>1)&1),k+((c>>2)&1))];if(cv[c]<0)mask|=1<<c}if(mask===0||mask===255)continue;
 let sx=0,sy=0,sz=0,n=0;for(const [a,b] of EDGES){if((cv[a]<0)===(cv[b]<0))continue;const t=cv[a]/(cv[a]-cv[b]);sx+=(a&1)+t*((b&1)-(a&1));sy+=((a>>1)&1)+t*(((b>>1)&1)-((a>>1)&1));sz+=((a>>2)&1)+t*(((b>>2)&1)-((a>>2)&1));n++}cell[cid(i,j,k)]=pos.length/3;pos.push(mn[0]+(i+sx/n)*step,mn[1]+(j+sy/n)*step,mn[2]+(k+sz/n)*step)}
 const idx=[],quad=(a,b,c,d,flip)=>{if(a<0||b<0||c<0||d<0)return;flip?idx.push(a,c,b,a,d,c):idx.push(a,b,c,a,c,d)};
 for(let k=1;k<nz-1;k++)for(let j=1;j<ny-1;j++)for(let i=0;i<nx-1;i++){const s=V[id(i,j,k)]<0;if(s===(V[id(i+1,j,k)]<0))continue;quad(cell[cid(i,j-1,k-1)],cell[cid(i,j,k-1)],cell[cid(i,j,k)],cell[cid(i,j-1,k)],!s)}
 for(let k=1;k<nz-1;k++)for(let j=0;j<ny-1;j++)for(let i=1;i<nx-1;i++){const s=V[id(i,j,k)]<0;if(s===(V[id(i,j+1,k)]<0))continue;quad(cell[cid(i-1,j,k-1)],cell[cid(i-1,j,k)],cell[cid(i,j,k)],cell[cid(i,j,k-1)],!s)}
 for(let k=0;k<nz-1;k++)for(let j=1;j<ny-1;j++)for(let i=1;i<nx-1;i++){const s=V[id(i,j,k)]<0;if(s===(V[id(i,j,k+1)]<0))continue;quad(cell[cid(i-1,j-1,k)],cell[cid(i,j-1,k)],cell[cid(i,j,k)],cell[cid(i-1,j,k)],!s)}
 const nrm=new Float32Array(pos.length),e=step*.5,q=[0,0,0];
 for(let v=0;v<pos.length;v+=3){const x=pos[v],y=pos[v+1],z=pos[v+2],g=(dx,dy,dz)=>{q[0]=x+dx;q[1]=y+dy;q[2]=z+dz;return f(q)};const gx=g(e,0,0)-g(-e,0,0),gy=g(0,e,0)-g(0,-e,0),gz=g(0,0,e)-g(0,0,-e),l=Math.hypot(gx,gy,gz)||1;nrm[v]=gx/l;nrm[v+1]=gy/l;nrm[v+2]=gz/l}
 const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geo.setAttribute('normal',new THREE.BufferAttribute(nrm,3));geo.setIndex(idx);return geo
}
function canvasTex(w,h,draw,rep=[1,1]){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(...rep);t.anisotropy=8;return t}
export function iceCream(){
 const g=new THREE.Group();
 const waffle=canvasTex(256,256,(c,w,h)=>{c.fillStyle='#D9A15A';c.fillRect(0,0,w,h);c.strokeStyle='#A8702F';c.lineWidth=7;for(let i=-w;i<w*2;i+=40){c.beginPath();c.moveTo(i,0);c.lineTo(i+h,h);c.stroke();c.beginPath();c.moveTo(i,h);c.lineTo(i+h,0);c.stroke()}},[2,2]);
 const cone=new THREE.Mesh(new THREE.ConeGeometry(.04,.13,32,1,true),new THREE.MeshStandardMaterial({map:waffle,roughness:.8,side:THREE.DoubleSide}));cone.rotation.x=Math.PI;cone.position.y=.065;cone.castShadow=true;g.add(cone);
 const cream=(col,y,r)=>{const m=new THREE.Mesh(mesh(p=>{let d=sphere(p,[0,0,0],r);d+=.004*noise3(p[0]*60,p[1]*60,p[2]*60);return smin(d,capsule(p,[r*.6,-r*.3,r*.4],[r*.65,-r*.9,r*.45],r*.18),.01)},[[-r-.01,-r-.02,-r-.01],[r+.01,r+.01,r+.01]],.003),new THREE.MeshPhysicalMaterial({color:col,roughness:.76,clearcoat:.08,sheen:.15,sheenColor:new THREE.Color('#e0c8b0')}));m.position.y=y;m.castShadow=true;g.add(m);return m};
 cream('#F7B6C8',.14,.046);cream('#DCC6A7',.19,.038);return g;
}
