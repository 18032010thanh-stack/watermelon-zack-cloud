// Brewed coffee liquid illustration. Supported cap and free rounded drop
// use equal-volume analytical geometry; not a fluid solver.
import * as T from 'three';
export function coffeeDrop(region,parent,initial,W){
 const count=region.depth.reduce((a,b)=>a+b,0);
 const parentCount=parent.depth.reduce((a,b)=>a+b,0);
 const r=.45*initial*2**(-count/3)*W/Math.max(...parent.size);
 const g=new T.Group();let geo;
 if(parentCount<6){
  // Sessile spherical cap with contact surface and rounded meniscus.
  // Chosen contact angle is illustrative, not measured for the board.
  const theta=1.70,H=1-Math.cos(theta),R=r*Math.cbrt(4/(3*H*H*(1-H/3)));
  const profile=[new T.Vector2(0,0),new T.Vector2(R*Math.sin(theta),0)];
  for(let i=1;i<=40;i++){
   const a=theta*(1-i/40);
   profile.push(new T.Vector2(R*Math.sin(a),R*(Math.cos(a)-Math.cos(theta))));
  }
  geo=new T.LatheGeometry(profile,64);
  geo.translate(0,-R*H*.5,0);
 }else{
  geo=new T.SphereGeometry(r,56,40);
  // Small, approximately volume-preserving deformation.
  geo.scale(1/Math.sqrt(.92),.92,1/Math.sqrt(.92));
 }
 geo.computeVertexNormals();
 const mat=new T.MeshPhysicalMaterial({color:'#77401e',roughness:.09,metalness:0,clearcoat:.15,clearcoatRoughness:.12,ior:1.333,transmission:.72,thickness:r*.72,attenuationColor:new T.Color('#a35b24'),attenuationDistance:r*.55,envMapIntensity:.9});
 const m=new T.Mesh(geo,mat);m.castShadow=true;m.receiveShadow=true;g.add(m);
 return g;
}
