// Project-specific liquid drop geometry; visual model, not fluid solver.
import * as T from 'three';
export function coffeeDrop(region,parent,initial,W){
 const count=region.depth.reduce((a,b)=>a+b,0);
 // Each equal split halves modeled liquid volume. Display scale is normalized
 // by the same parent region dimension used by the cut ledger.
 const r=.45*initial*2**(-count/3)*W/Math.max(...parent.size);
 const g=new T.Group(),geo=new T.SphereGeometry(r,48,32);
 // Gentle shape variation, volume-preserving after the sphere is deformed.
 // No invented solid cut faces or permanent pointed falling-drop silhouette.
 const a=geo.attributes.position;
 for(let i=0;i<a.count;i++){const x=a.getX(i),y=a.getY(i),z=a.getZ(i),u=y/r;
  const s=1+.075*(1-u*u)-.045*u;
  a.setXYZ(i,x*s,y*.91,z*s);
 }
 geo.computeVertexNormals();
 const mat=new T.MeshPhysicalMaterial({color:'#552510',roughness:.085,metalness:0,clearcoat:.8,clearcoatRoughness:.055,ior:1.333,transmission:.32,thickness:r*.65,attenuationColor:new T.Color('#7b3613'),attenuationDistance:r*.85,envMapIntensity:1});
 const m=new T.Mesh(geo,mat);m.castShadow=true;m.receiveShadow=true;g.add(m);
 // The compact rounded surface is deliberate; no rigid cut face, no bean seam.
 return g;
}
