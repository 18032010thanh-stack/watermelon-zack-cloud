// Photogrammetry crust: preserve scanned albedo, roughness and normal maps.
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as T from 'three';
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
function interpolate(a,b,k){return {p:a.p.clone().lerp(b.p,k),n:a.n.clone().lerp(b.n,k).normalize(),u:a.u.clone().lerp(b.u,k)}}
function clip(poly,x,sign){
 const out=[];for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length],ia=(a.p.x-x)*sign>=-1e-9,ib=(b.p.x-x)*sign>=-1e-9;if(ia)out.push(a);if(ia!==ib)out.push(interpolate(a,b,clamp((x-a.p.x)/(b.p.x-a.p.x))))}return out;
}
function hull(points){
 const p=points.map(v=>new T.Vector2(v.z,v.y)).sort((a,b)=>a.x-b.x||a.y-b.y).filter((a,i,all)=>i===0||a.distanceToSquared(all[i-1])>1e-12);
 const cross=(o,a,b)=>(a.x-o.x)*(b.y-o.y)-(a.y-o.y)*(b.x-o.x);
 const l=[],u=[];for(const a of p){while(l.length>=2&&cross(l.at(-2),l.at(-1),a)<=0)l.pop();l.push(a)}for(const a of [...p].reverse()){while(u.length>=2&&cross(u.at(-2),u.at(-1),a)<=0)u.pop();u.push(a)}return l.slice(0,-1).concat(u.slice(0,-1));
}
function cutCap(points,x,sign,material){
 const h=hull(points);if(h.length<3)throw Error('Scan slice missing a closed cross-section at '+x);
 const shape=new T.Shape(h),bb=new T.Box2().setFromPoints(h),s=bb.getSize(new T.Vector2()),small=Math.min(s.x,s.y);
 const randSeed=Math.round(x*1e7)+9221;let rng=randSeed;const rand=()=>((rng=Math.imul(rng,1664525)+1013904223|0)>>>0)/4294967296;
 const inside=p=>{let yes=false;for(let i=0,j=h.length-1;i<h.length;j=i++){const a=h[i],b=h[j];if((a.y>p.y)!==(b.y>p.y)&&p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x)yes=!yes}return yes};
 const pockets=[];for(let i=0;i<190&&pockets.length<18;i++){
  const center=new T.Vector2(bb.min.x+s.x*(.12+.76*rand()),bb.min.y+s.y*(.12+.76*rand()));
  const rx=small*(.035+.09*rand()),ry=rx*(.36+.4*rand()),a=(rand()-.5)*1.2;
  if(pockets.some(p=>p.center.distanceTo(center)<1.12*(p.r+rx)))continue;
  const ring=[];for(let j=0;j<18;j++){const t=-j*Math.PI*2/18,f=1+.12*Math.sin(3*t+i)+.07*Math.cos(5*t+i);const u=rx*f*Math.cos(t),v=ry*f*Math.sin(t);ring.push(center.clone().add(new T.Vector2(u*Math.cos(a)-v*Math.sin(a),u*Math.sin(a)+v*Math.cos(a))))}
  if(!ring.every(p=>inside(p)&&inside(p.clone().sub(center).multiplyScalar(1.16).add(center))))continue;
  const hole=new T.Path();hole.moveTo(ring[0].x,ring[0].y);ring.slice(1).forEach(p=>hole.lineTo(p.x,p.y));hole.closePath();shape.holes.push(hole);pockets.push({center,r:rx,ring});
 }
 const cap=new T.Group(),geo=new T.ShapeGeometry(shape);
 const pos=geo.attributes.position,uv=geo.attributes.uv;
 for(let i=0;i<pos.count;i++){const z=pos.getX(i),y=pos.getY(i);pos.setXYZ(i,x-sign*.000025,y,z);uv.setXY(i,(z-bb.min.x)/Math.max(s.x,.00001),(y-bb.min.y)/Math.max(s.y,.00001))}
 geo.computeVertexNormals();const m=new T.Mesh(geo,material);m.castShadow=m.receiveShadow=true;cap.add(m);
 const innerMat=new T.MeshStandardMaterial({color:0x97602e,roughness:.93,side:T.DoubleSide});
 const walls=[];for(const p of pockets){const depth=Math.min(.0022,p.r*.8),a=x-sign*.000025,b=a-sign*depth,inner=p.ring.map(v=>v.clone().lerp(p.center,.32));for(let j=0;j<p.ring.length;j++){const k=(j+1)%p.ring.length,u=p.ring[j],v=p.ring[k],w=inner[j],z=inner[k];walls.push(a,u.y,u.x,a,v.y,v.x,b,z.y,z.x,a,u.y,u.x,b,z.y,z.x,b,w.y,w.x,b,p.center.y,p.center.x,b,w.y,w.x,b,z.y,z.x)}}
 if(walls.length){const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(walls,3));g.computeVertexNormals();const w=new T.Mesh(g,innerMat);w.receiveShadow=true;cap.add(w)}
 return cap;
}
function pastryMaterial(){
 const c=document.createElement('canvas');c.width=c.height=1024;const ctx=c.getContext('2d'),s=1024;
 ctx.fillStyle='#edc98b';ctx.fillRect(0,0,s,s);
 let rng=531;const random=()=>((rng=Math.imul(rng,1664525)+1013904223|0)>>>0)/4294967296;
 // Curved lamination with variable layer thickness and small toasted bands.
 for(let j=0;j<27;j++){const y=26+j*36;ctx.strokeStyle=j%3===0?'#b57d38':'#f9dda4';ctx.lineWidth=3+random()*8;ctx.beginPath();for(let x=0;x<=s;x+=8){const py=y+40*Math.cos(x/s*Math.PI)+15*Math.sin(x*.013+j*.31);if(x===0)ctx.moveTo(x,py);else ctx.lineTo(x,py)}ctx.stroke()}
 for(let j=0;j<65;j++){const x=random()*s,y=random()*s,rx=4+Math.pow(random(),2)*40,ry=3+Math.pow(random(),2)*23;ctx.save();ctx.translate(x,y);ctx.rotate(-.45+random()*.9);const gr=ctx.createRadialGradient(0,-ry*.2,0,0,0,rx);gr.addColorStop(0,'#6b4525');gr.addColorStop(.55,'#9f723b');gr.addColorStop(.83,'#d8af68');gr.addColorStop(1,'#f2d598');ctx.fillStyle=gr;ctx.beginPath();ctx.ellipse(0,0,rx,ry,0,0,Math.PI*2);ctx.fill();ctx.restore()}
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
 const bump=tex.clone();bump.colorSpace=T.NoColorSpace;bump.needsUpdate=true;
 return new T.MeshPhysicalMaterial({map:tex,bumpMap:bump,bumpScale:.00042,roughness:.84,metalness:0,side:T.DoubleSide});
}
export async function makeCroissant(film){
 const gltf=await new GLTFLoader().loadAsync('./croissant-v1/assets/croissant.gltf');
 gltf.scene.updateMatrixWorld(true);const meshes=[];
 gltf.scene.traverse(o=>{if(o.isMesh){if(Array.isArray(o.material))throw Error('Multiple source materials per mesh require explicit handling');meshes.push(o)}});
 if(!meshes.length)throw Error('No scanned mesh');
 const bounds=new T.Box3().setFromObject(gltf.scene),size=bounds.getSize(new T.Vector3()),center=bounds.getCenter(new T.Vector3());
 const rotate=new T.Matrix4().makeRotationY(size.z>size.x?Math.PI/2:0),factor=.20/Math.max(size.x,size.z);
 const normalize=new T.Matrix4().makeScale(factor,factor,factor).multiply(rotate).multiply(new T.Matrix4().makeTranslation(-center.x,-bounds.min.y,-center.z));
 const baked=meshes.map(o=>{
   const g=o.geometry.clone();g.applyMatrix4(o.matrixWorld);g.applyMatrix4(normalize);g.computeBoundingBox();
   const orig=o.material;if(!orig.map)throw Error('Real scan base-color map missing');
   const m=new T.MeshPhysicalMaterial({color:orig.color,map:orig.map,normalMap:orig.normalMap,normalScale:orig.normalScale,roughnessMap:orig.roughnessMap,roughness:orig.roughnessMap?.valueOf()? .82:.48,metalness:0,aoMap:orig.aoMap,aoMapIntensity:orig.aoMapIntensity??1,clearcoat:.32,clearcoatRoughness:.29,clearcoatRoughnessMap:orig.roughnessMap,clearcoatNormalMap:orig.normalMap,clearcoatNormalScale:new T.Vector2(.65,.65),envMapIntensity:1.0,side:T.DoubleSide});
   return {g:g.index?g.toNonIndexed():g,m};
 });
 const bb=new T.Box3();baked.forEach(({g})=>{g.computeBoundingBox();bb.union(g.boundingBox)});
 const left=bb.min.x,right=bb.max.x;const cuts=[left,(left+right)/2,(left+3*right)/4,(left+7*right)/8,right];
 const pastry=pastryMaterial(),root=new T.Group(),slices=[];
 for(let si=0;si<4;si++){const lo=cuts[si],hi=cuts[si+1],group=new T.Group(),loPoints=[],hiPoints=[];
  for(const {g,m} of baked){const p=g.attributes.position,n=g.attributes.normal,u=g.attributes.uv,positions=[],normals=[],uvs=[];
   if(!n||!u)throw Error('Scan is missing UV or normal data');
   for(let i=0;i<p.count;i+=3){let poly=[0,1,2].map(j=>({p:new T.Vector3().fromBufferAttribute(p,i+j),n:new T.Vector3().fromBufferAttribute(n,i+j),u:new T.Vector2().fromBufferAttribute(u,i+j)}));poly=clip(clip(poly,lo,1),hi,-1);if(poly.length<3)continue;
    for(const v of poly){if(Math.abs(v.p.x-lo)<1e-7)loPoints.push(v.p);if(Math.abs(v.p.x-hi)<1e-7)hiPoints.push(v.p)}
    for(let j=1;j<poly.length-1;j++)for(const v of [poly[0],poly[j],poly[j+1]]){positions.push(...v.p.toArray());normals.push(...v.n.toArray());uvs.push(...v.u.toArray())}
   }
   if(!positions.length)continue;const out=new T.BufferGeometry();out.setAttribute('position',new T.Float32BufferAttribute(positions,3));out.setAttribute('normal',new T.Float32BufferAttribute(normals,3));out.setAttribute('uv',new T.Float32BufferAttribute(uvs,2));const m2=new T.Mesh(out,m);m2.castShadow=m2.receiveShadow=true;group.add(m2);
  }
  if(si>0)group.add(cutCap(loPoints,lo,-1,pastry));if(si<3)group.add(cutCap(hiPoints,hi,1,pastry));
  if(!group.children.length)throw Error('Empty scan segment');root.add(group);slices.push(group)
 }
 const whole=new T.Group();for(const {g,m} of baked){const o=new T.Mesh(g,m);o.castShadow=o.receiveShadow=true;whole.add(o)}root.add(whole);
 return {root,slices,whole,cuts,height:bb.max.y,width:bb.max.z-bb.min.z};
}
