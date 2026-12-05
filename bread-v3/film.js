// Bread-to-Planck story; uses the unchanged author engine and camera.
import {createFilm} from '../engine.js';
import {makeTable,std,contactShadow} from '../props.js';
import {matte,wet,membrane} from '../anatomy.js';
import {clamp,smooth,hash} from '../lib.js';
const film=await createFilm(),{THREE:T,scene}=film;
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z), TAU=Math.PI*2;
const mesh=(g,geo,mat,p=V())=>{const m=new T.Mesh(geo,mat);m.position.copy(p);m.castShadow=true;m.receiveShadow=true;g.add(m);return m};
const group=g=>{const a=new T.Group();g.add(a);return a};
const sphere=new T.SphereGeometry(1,24,16);
function ball(g,p,r,mat){const m=mesh(g,sphere,mat,p);m.scale.setScalar(r);return m}
function rod(g,a,b,r,mat){const d=b.clone().sub(a);if(d.length()<1e-7)return;const m=mesh(g,new T.CylinderGeometry(r,r,d.length(),10),mat,a.clone().add(b).multiplyScalar(.5));m.quaternion.setFromUnitVectors(V(0,1,0),d.normalize());return m}
function tube(g,points,r,mat){return mesh(g,new T.TubeGeometry(new T.CatmullRomCurve3(points),Math.max(20,points.length*3),r,7,false),mat)}
const phase=(i,t)=>smooth(clamp(film.k(i,t)));
function station(i,name,r){const g=group(scene);g.position.copy(film.station(i));film.subject(name,{c:g.position.toArray(),r});return g}
function texture(draw,size=512){const c=document.createElement('canvas');c.width=c.height=size;const ctx=c.getContext('2d');draw(ctx,size);const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;return tex}
const crustMap=texture((c,s)=>{c.fillStyle='#a65b25';c.fillRect(0,0,s,s);for(let i=0;i<15500;i++){const x=hash(i*6+1)*s,y=hash(i*6+2)*s,r=.6+hash(i*6+3)*3; c.fillStyle=i%3===0?'rgba(70,24,7,.20)':'rgba(255,206,124,.13)';c.beginPath();c.ellipse(x,y,r*1.5,r,hash(i*6+4)*TAU,0,TAU);c.fill()}for(let j=0;j<3;j++){c.save();c.translate((.24+j*.26)*s,.50*s);c.rotate(-.29);c.fillStyle='#6e3617';c.beginPath();c.ellipse(0,0,.12*s,.032*s,0,0,TAU);c.fill();c.fillStyle='#e1a362';c.beginPath();c.ellipse(0,-.012*s,.115*s,.017*s,0,0,TAU);c.fill();c.restore()}});
const crumbMap=texture((c,s)=>{c.fillStyle='#f1d9a3';c.fillRect(0,0,s,s);for(let i=0;i<1700;i++){const x=hash(i*7+15)*s,y=hash(i*7+16)*s,r=1+Math.pow(hash(i*7+17),4)*20,ry=r*(.45+.65*hash(i*7+18));c.save();c.translate(x,y);c.rotate(hash(i*7+19)*TAU);const grad=c.createRadialGradient(0,-ry*.2,0,0,0,r);grad.addColorStop(0,'#8e663a');grad.addColorStop(.48,'#b38a54');grad.addColorStop(.82,'#dfc18a');grad.addColorStop(1,'#f4dda8');c.fillStyle=grad;c.beginPath();c.ellipse(0,0,r,ry,0,0,TAU);c.fill();c.restore()}});
const bump=crumbMap.clone();bump.colorSpace=T.NoColorSpace;bump.needsUpdate=true;
const crust=std('#ffffff',.65,0,{map:crustMap,bumpMap:crustMap,bumpScale:.0012,side:T.DoubleSide});
const crumb=std('#ffffff',.92,0,{map:crumbMap,bumpMap:bump,bumpScale:.0018,side:T.DoubleSide});
const crumbPlain=matte('#e2ba79'), boardMat=std('#96764e',.84,0), metal=std('#e9edf0',.19,.72), handleMat=std('#363b40',.47,.12);
scene.add(makeTable({plank:true,x0:-.62,x1:.62,z0:-.42,z1:.42,maps:film.TEX.wood,tint:new T.Color(.56,.55,.54),apron:0x95633e}));
mesh(scene,new T.BoxGeometry(.55,.022,.36),boardMat,V(0,.761,0));
const origin=V(0,.831,0);const bread=group(scene);bread.position.copy(origin);
contactShadow(scene,0,.773,0,.18);
function radius(x){return Math.pow(Math.max(.00001,1-Math.pow(Math.abs(x)/.16,5)),.43)}
function surface(x,a){const score=[-.083,0,.083].reduce((q,c)=>q+Math.exp(-Math.pow((x-c-.014*Math.sin(a))/.007,2))*Math.pow(Math.max(0,Math.cos(a)),12),0);const rr=radius(x)*(1+.025*Math.sin(5*a+18*x)+.014*Math.sin(11*a-31*x)-.075*score);return V(x,.057*rr*Math.cos(a),.045*rr*Math.sin(a))}
function segment(lo,hi){
 const g=group(bread),nx=Math.max(6,Math.ceil((hi-lo)*120)),na=64,pos=[],uv=[],idx=[];
 for(let j=0;j<=nx;j++){const x=lo+(hi-lo)*j/nx;for(let k=0;k<=na;k++){const a=k/na*TAU-Math.PI,p=surface(x,a);pos.push(...p.toArray());uv.push((x+.16)/.32,k/na)}}
 for(let j=0;j<nx;j++)for(let k=0;k<na;k++){const a=j*(na+1)+k,b=a+na+1;idx.push(a,a+1,b,b,a+1,b+1)}
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(idx);geo.computeVertexNormals();mesh(g,geo,crust);
 for(const [x,sign] of [[lo,-1],[hi,1]]){if(Math.abs(x)>.15999)continue;const p=[x,0,0],u=[.5,.5],ind=[];for(let k=0;k<=na;k++){const q=surface(x,k/na*TAU);p.push(...q.toArray());u.push(.5+q.z/.10,.5+q.y/.12)}for(let k=0;k<na;k++){if(sign>0)ind.push(0,k+1,k+2);else ind.push(0,k+2,k+1)}const cap=new T.BufferGeometry();cap.setAttribute('position',new T.Float32BufferAttribute(p,3));cap.setAttribute('uv',new T.Float32BufferAttribute(u,2));cap.setIndex(ind);cap.computeVertexNormals();mesh(g,cap,crumb)}
 return g
}
const slices=[segment(-.16,0),segment(0,.08),segment(.08,.12),segment(.12,.16)];
const blade=group(scene);
const shape=new T.Shape();shape.moveTo(-.12,0);
for(let j=0;j<30;j++){const x=-.12+j*.008;shape.lineTo(x+.0025,.0026);shape.lineTo(x+.008,0)}
shape.lineTo(.13,0);shape.quadraticCurveTo(.155,.005,.13,.045);shape.lineTo(-.12,.045);shape.closePath();
const steelGeo=new T.ExtrudeGeometry(shape,{depth:.002,bevelEnabled:true,bevelThickness:.0006,bevelSize:.0006,bevelSegments:2,steps:1});steelGeo.rotateY(Math.PI/2);
mesh(blade,steelGeo,metal);
mesh(blade,new T.BoxGeometry(.025,.027,.105),handleMat,V(0,.023,.165));
for(let i=0;i<3;i++){const pin=mesh(blade,new T.CylinderGeometry(.003,.003,.026,12),metal,V(0,.023,.13+i*.035));pin.rotation.z=Math.PI/2}
const crumbs=[];for(let i=0;i<48;i++){const c=ball(scene,V(),.0015+hash(i+31)*.0028,crumbPlain);c.scale.y*=.65;crumbs.push(c)}
const cutXs=[0,.08,.12];
film.subject('bread',t=>{const i=t<film.line(2).t0?0:t<film.line(3).t0?1:2;const p=phase(i+1,t);const lo=i===0?-.16:cutXs[i-1];const x=(lo+.16)/2+(cutXs[i]-lo)*p*.5;return {c:V(x,.844,0),r:Math.max(.065,(.16-lo)/2+.025)}});
const crumbStation=station(0,'crumb',.30);
// Macro crumb: physically recessed, irregular air pockets rather than flat discs.
const porous=new T.Shape();porous.moveTo(-.25,-.23);porous.lineTo(.25,-.23);porous.lineTo(.25,.23);porous.lineTo(-.25,.23);porous.closePath();
const pockets=[];
for(let i=0;i<240&&pockets.length<44;i++){
 const x=(hash(i*7+900)-.5)*.43,y=(hash(i*7+901)-.5)*.39,r=.010+Math.pow(hash(i*7+902),1.4)*.028,ry=r*(.68+hash(i*7+903)*.38);
 if(pockets.some(p=>Math.hypot(x-p.x,y-p.y)<1.19*(Math.max(r,ry)+p.r)+.003))continue;
 pockets.push({x,y,r:Math.max(r,ry)});
 const hole=new T.Path();for(let j=0;j<=16;j++){const a=-j*TAU/16,rr=1+.13*Math.sin(a*3+i)+.07*Math.cos(a*5+i*2),px=x+r*rr*Math.cos(a),py=y+ry*rr*Math.sin(a);if(j===0)hole.moveTo(px,py);else hole.lineTo(px,py)}hole.closePath();porous.holes.push(hole);
}
const cavityGeo=new T.ExtrudeGeometry(porous,{depth:.065,steps:1,bevelEnabled:true,bevelThickness:.003,bevelSize:.003,bevelSegments:2,curveSegments:8});
const cavityUV=cavityGeo.attributes.uv,cavityP=cavityGeo.attributes.position;
for(let i=0;i<cavityUV.count;i++)cavityUV.setXY(i,cavityP.getX(i)/.50+.5,cavityP.getY(i)/.46+.5);
cavityUV.needsUpdate=true;
mesh(crumbStation,cavityGeo,[std('#e9cc93',.9,0,{bumpMap:bump,bumpScale:.0013}),matte('#c29a63')],V(0,0,-.065));
mesh(crumbStation,new T.BoxGeometry(.50,.46,.016),matte('#967248'),V(0,0,-.069));
const starch=station(1,'starch',.31), starchMat=matte('#e9dcb5'),protein=matte('#b9915f');
for(let i=0;i<30;i++){const a=ball(starch,V((hash(i*6+200)-.5)*.48,(hash(i*6+201)-.5)*.35,(hash(i*6+202)-.5)*.18),.027+hash(i*6+203)*.036,starchMat);a.scale.y*=.74;a.scale.z*=.77}
for(let j=0;j<9;j++){const pts=[];for(let i=0;i<12;i++)pts.push(V(-.25+.5*i/11,(j-4)*.045+.025*Math.sin(i*.7+j),.09+.025*Math.cos(i*.8+j)));tube(starch,pts,.009,protein)}
const chain=station(2,'chain',.42), carbon=matte('#52616a'),oxygen=wet('#d94d4d'),hydrogen=wet('#f6f1e8'),bondMat=matte('#9babb4');
const atoms=(g,p,k)=>ball(g,p,k==='C'?.031:k==='O'?.028:.018,k==='C'?carbon:k==='O'?oxygen:hydrogen);
const bonds=(g,a,b)=>rod(g,a,b,.008,bondMat);
for(let i=0;i<4;i++){const g=group(chain);g.position.x=(i-1.5)*.205;const pts=Array.from({length:6},(_,j)=>V(.078*Math.cos(TAU*j/6),.078*Math.sin(TAU*j/6),j%2?.014:-.014));for(let j=0;j<6;j++){atoms(g,pts[j],j===5?'O':'C');bonds(g,pts[j],pts[(j+1)%6])}for(const j of [1,2]){const p=pts[j],q=p.clone().add(V(0,.022,.057));bonds(g,p,q);atoms(g,q,'O');const h=q.clone().add(V(0,.04,.025));bonds(g,q,h);atoms(g,h,'H')}const p=pts[4],q=p.clone().add(V(0,-.064,.02));bonds(g,p,q);atoms(g,q,'C');const o=q.clone().add(V(0,-.055,.025));bonds(g,q,o);atoms(g,o,'O');const h=o.clone().add(V(0,-.04,.02));bonds(g,o,h);atoms(g,h,'H');for(const side of [-1,1]){const hh=q.clone().add(V(side*.043,0,-.035));bonds(g,q,hh);atoms(g,hh,'H')}for(let j=0;j<5;j++){const q=pts[j].clone().add(V(0,0,j%2?-.052:.052));bonds(g,pts[j],q);atoms(g,q,'H')}if(i<3){const a=V(g.position.x+.078,0,-.014),b=V(g.position.x+.205-.078,0,.014),o=a.clone().lerp(b,.5);atoms(chain,o,'O');bonds(chain,a,o);bonds(chain,o,b)}}
film.subject('glucose',{c:chain.position.clone().add(V(.1025,0,0)).toArray(),r:.14});
const atom=station(3,'atom',.30),core=ball(atom,V(),.026,wet('#c98064'));
const dotTex=texture((c,s)=>{const g=c.createRadialGradient(s/2,s/2,0,s/2,s/2,s/2);g.addColorStop(0,'rgba(255,255,255,.95)');g.addColorStop(1,'rgba(255,255,255,0)');c.fillStyle=g;c.fillRect(0,0,s,s)},64);
function density(g,count,r,color,seed){const p=[];for(let i=0;i<count;i++){const z=2*hash(seed+i*3)-1,a=TAU*hash(seed+i*3+1),q=r*Math.pow(hash(seed+i*3+2),.8);p.push(q*Math.sqrt(1-z*z)*Math.cos(a),q*z,q*Math.sqrt(1-z*z)*Math.sin(a))}const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(p,3));const dots=new T.Points(geo,new T.PointsMaterial({color,map:dotTex,size:.019,opacity:.36,transparent:true,depthWrite:false}));g.add(dots);return dots}
const cloud=density(atom,3800,.29,'#456b9b',700);cloud.material.opacity=.42;cloud.material.size=.022;
const nucleus=station(4,'nucleus',.28),nucleons=[];
const coords=[[-1,-1,0],[-1,1,0],[1,-1,0],[1,1,0],[-1,0,-1],[-1,0,1],[1,0,-1],[1,0,1],[0,-1,-1],[0,-1,1],[0,1,-1],[0,1,1]];
coords.forEach((xyz,i)=>{const p=V(...xyz).multiplyScalar(.116);nucleons.push({p,m:ball(nucleus,p,.083,i%2?wet('#899db3'):wet('#d96c5a'))})});
const proton=station(5,'proton',.30),quarks=[];for(let i=0;i<3;i++){const a=TAU*i/3+.4,p=V(.125*Math.cos(a),.125*Math.sin(a),i===0?.04:-.025);quarks.push({p,m:ball(proton,p,.063,i===2?wet('#7796d0'):wet('#e0a04b'))})}
const field=density(proton,1900,.28,'#d6cced',8700);
const scale=station(6,'scale',.31),cubes=[];
for(let i=0;i<7;i++){const r=.54/Math.pow(1.53,i),edges=new T.EdgesGeometry(new T.BoxGeometry(r,r,r));const m=new T.LineSegments(edges,new T.LineBasicMaterial({color:i===6?'#f5d78c':'#e9f3ff',transparent:true,opacity:.8}));scale.add(m);cubes.push(m)}
const marker=ball(scale,V(),.012,wet('#f5c36a'));const splitVis=group(scale);const splitParts=[-1,1].map(sign=>{const g=group(splitVis);const geo=new T.BoxGeometry(.25,.50,.50);mesh(g,geo,new T.MeshPhysicalMaterial({color:sign<0?'#77b0d2':'#f1ce83',transparent:true,opacity:.22,roughness:.45,depthWrite:false}));g.add(new T.LineSegments(new T.EdgesGeometry(geo),new T.LineBasicMaterial({color:sign<0?'#e1f4ff':'#ffe2a2'})));g.position.x=sign*.125;return {g,sign}});
const divisionPlanes=['#e8c36d','#65d6c5','#a6b8ea'].map((color,i)=>{const p=mesh(scale,new T.PlaneGeometry(.49,.49),new T.MeshBasicMaterial({color,transparent:true,opacity:0,side:T.DoubleSide,depthWrite:false}));p.castShadow=p.receiveShadow=false;if(i===0)p.rotation.y=Math.PI/2;if(i===1)p.rotation.x=Math.PI/2;p.visible=false;return p});
film.act=t=>{
 for(let j=0;j<slices.length;j++){const g=slices[j],k=j<3?smooth(clamp((film.k(j+1,t)-.51)/.30)):0;const offsets=[[-.075,-.025],[-.032,-.105],[.008,.115],[0,0]];g.position.set(offsets[j][0]*k,0,offsets[j][1]*k);g.rotation.set(0,0,0)}
 let i=t<film.line(2).t0?0:t<film.line(3).t0?1:2;let k=t<film.line(1).t0?0:clamp(film.k(i+1,t));
 const descend=smooth(clamp((k-.10)/.40)),rise=smooth(clamp((k-.56)/.32));
 blade.position.set(cutXs[i],.98-.207*descend+.207*rise,0);
 blade.visible=t<film.line(4).t0;blade.rotation.x=.025*Math.sin(k*TAU);blade.position.z=.025*Math.sin(k*TAU*3)*Math.sin(Math.PI*descend)*(1-rise);
 crumbs.forEach((m,j)=>{const cut=j%3,local=clamp(film.k(cut+1,t)),p=clamp((local-.49)/.42),h=hash(j*3+51);m.visible=local>.49&&t<film.line(4).t0;m.position.set(cutXs[cut]+(hash(j*3+52)-.5)*.09*p,.776+.055*Math.sin(Math.PI*p)*h,(hash(j*3+53)-.5)*.16*p);m.rotation.set(p*4+j,p*2,0)});
 crumbStation.rotation.y=.17*phase(4,t);starch.rotation.y=.19*phase(5,t);chain.rotation.y=.13*phase(6,t);
 cloud.scale.setScalar(1+.055*Math.sin(Math.PI*phase(8,t)));
 nucleus.rotation.y=.24*phase(9,t);for(const a of nucleons)a.m.position.copy(a.p).multiplyScalar(1+.05*Math.sin(Math.PI*phase(9,t)));
 field.rotation.y=.19*Math.sin(t*.6);for(let i=0;i<quarks.length;i++)quarks[i].m.scale.setScalar(.063*(1+.045*Math.sin(t*3+i)));
 const k2=phase(11,t),k3=phase(12,t),last=t>=film.line(13).t0,k4=clamp(film.k(13,t));
 scale.rotation.set(.2,.35+.24*k2,.1);cubes.forEach((m,j)=>{m.visible=!last;m.material.color.set(j===6?'#f5d78c':'#306787');m.material.opacity=.32+.55*clamp(k2*7-j+1);m.scale.setScalar(1-.22*k3)});marker.visible=!last;marker.scale.setScalar(.012*(1+.3*k3));
 splitVis.visible=last;const axis=Math.min(2,Math.floor(k4*3)),part=smooth(clamp(k4*3-axis));splitVis.rotation.set(axis===1?Math.PI/2:0,axis===2?Math.PI/2:0,axis===1?Math.PI/2:0);splitParts.forEach(({g,sign})=>{g.position.x=sign*(.125+.09*part);g.visible=true;});
 divisionPlanes.forEach((p,i)=>{p.visible=last&&i===axis;p.material.opacity=.14;});
};
export const ready=film.start();
