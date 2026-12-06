// Project-specific liquid drop geometry; visual model, not fluid solver.
import * as T from 'three';
export function coffeeDrop(region,parent,initial,W){
 const count=region.depth.reduce((a,b)=>a+b,0);
 // Each equal split halves modeled liquid volume. Display scale is normalized
 // by the same parent region dimension used by the cut ledger.
 const r=.45*initial*2**(-count/3)*W/Math.max(...parent.size);
 const g=new T.Group(),geo=new T.SphereGeometry(r,48,32);
 const mat=new T.MeshPhysicalMaterial({color:'#643018',roughness:.12,metalness:0,clearcoat:1,clearcoatRoughness:.08,ior:1.333,transmission:.13,thickness:r*.8,envMapIntensity:1});
 const m=new T.Mesh(geo,mat);m.castShadow=true;m.receiveShadow=true;g.add(m);
 // The compact rounded surface is deliberate; no rigid cut face, no bean seam.
 return g;
}
