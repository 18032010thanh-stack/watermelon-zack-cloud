// Port of energyCan() from zackd/engine/src/core/can_props.js.
// Same original label, dimensions, geometry and materials; standalone hero only.
import * as THREE from 'three';
const H=0.134,R=0.0265,RN=0.0232,Y0=0.007,Y1=0.116,YT=0.1305;
function labelTexture(){
 const W=1024,Hh=512,c=document.createElement('canvas');c.width=W;c.height=Hh;const g=c.getContext('2d');
 const bg=g.createLinearGradient(0,0,0,Hh);bg.addColorStop(0,'#16161C');bg.addColorStop(.5,'#0B0B10');bg.addColorStop(1,'#16161C');g.fillStyle=bg;g.fillRect(0,0,W,Hh);
 const GOLD='#FFB23F';g.fillStyle=GOLD;g.fillRect(0,10,W,9);g.fillRect(0,Hh-19,W,9);
 for(let rep=0;rep<2;rep++){const ox=rep*W/2;
 g.save();g.translate(ox+150,Hh/2);g.fillStyle=GOLD;g.shadowColor='rgba(255,178,63,0.55)';g.shadowBlur=18;
 g.beginPath();g.moveTo(28,-205);g.lineTo(-62,18);g.lineTo(-6,18);g.lineTo(-34,205);g.lineTo(70,-36);g.lineTo(12,-36);g.lineTo(52,-205);g.closePath();g.fill();g.restore();
 g.save();g.translate(ox+330,Hh/2);g.rotate(-Math.PI/2);g.fillStyle='#F4F1EA';g.font='900 108px Inter, Arial Black, Arial, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('ENERGY',0,0);g.font='700 34px Inter, Arial, sans-serif';g.fillStyle=GOLD;g.fillText('250 ml',0,92);g.restore();
 g.fillStyle='rgba(255,178,63,0.35)';for(let k=0;k<3;k++)g.fillRect(ox+420+k*14,40,4,Hh-80);}
 const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=8;tex.wrapS=THREE.RepeatWrapping;return tex;
}
export function energyCan(){
 const group=new THREE.Group();group.name='energyCan';
 const alu=new THREE.MeshPhysicalMaterial({color:'#C9CED6',metalness:1,roughness:.26,clearcoat:.3,envMapIntensity:1.1});
 const sleeveM=new THREE.MeshPhysicalMaterial({map:labelTexture(),metalness:.55,roughness:.34,clearcoat:.8,clearcoatRoughness:.12,envMapIntensity:.9});
 const body=new THREE.Mesh(new THREE.CylinderGeometry(R,R,Y1-Y0,96,1,true),sleeveM);body.position.y=(Y0+Y1)/2;group.add(body);
 const P0=[],v=(arr,x,y)=>arr.push(new THREE.Vector2(Math.max(1e-4,x),y));v(P0,0,.004);v(P0,.017,.0035);v(P0,.0195,0);for(let i=1;i<=6;i++){const a=i/6*Math.PI/2;v(P0,.0195+(R-.0195)*Math.sin(a),Y0*(1-Math.cos(a)))}v(P0,R,Y0+.0004);
 const aluD=alu.clone();aluD.side=THREE.DoubleSide;group.add(new THREE.Mesh(new THREE.LatheGeometry(P0,96),aluD));
 const base=new THREE.Mesh(new THREE.CircleGeometry(.0196,48).rotateX(Math.PI/2),aluD);base.position.y=.0002;group.add(base);
 const P1=[];v(P1,R,Y1-.0004);for(let i=1;i<=10;i++){const k=i/10,s=k*k*(3-2*k);v(P1,R+(RN-R)*s,Y1+(YT-.001-Y1)*k)}
 v(P1,RN+.0006,YT+.0012);v(P1,RN+.0004,H-.0006);v(P1,RN-.0006,H);v(P1,RN-.0014,H-.0008);v(P1,RN-.0016,YT+.0004);
 group.add(new THREE.Mesh(new THREE.LatheGeometry(P1,96),alu));
 const lid=new THREE.Group();lid.position.y=YT;group.add(lid);lid.add(new THREE.Mesh(new THREE.CircleGeometry(RN-.0015,64).rotateX(-Math.PI/2),alu));
 const holeShape=new THREE.Shape();{const hx=.0128,w=.0062,l=.0105;holeShape.absarc(hx,0,w/2,Math.PI/2,-Math.PI/2,true);holeShape.lineTo(hx-l,-w*.38);holeShape.absarc(hx-l,0,w*.38,-Math.PI/2,Math.PI/2,true);holeShape.closePath()}
 const hole=new THREE.Mesh(new THREE.ShapeGeometry(holeShape,16).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:'#07070A'}));hole.position.y=.0003;lid.add(hole);
 const tabShape=new THREE.Shape();{const w=.0085;tabShape.absarc(.004,0,w/2,Math.PI/2,-Math.PI/2,true);tabShape.lineTo(-.012,-w/2);tabShape.absarc(-.012,0,w/2,-Math.PI/2,Math.PI/2,true);tabShape.closePath();const ring=new THREE.Path();ring.absellipse(-.0115,0,.0028,.0022,0,Math.PI*2,false);tabShape.holes.push(ring)}
 const tab=new THREE.Mesh(new THREE.ExtrudeGeometry(tabShape,{depth:.0006,bevelEnabled:false}).rotateX(-Math.PI/2),alu);tab.position.y=.0008;tab.rotation.z=.04;lid.add(tab);
 const rivet=new THREE.Mesh(new THREE.CylinderGeometry(.0014,.0016,.0012,20),alu);rivet.position.y=.0008;lid.add(rivet);
 return {group,body,lid,H,R,RN};
}
