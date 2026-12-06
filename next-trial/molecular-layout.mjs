// Reference-driven *schematic* molecular layout candidate.
// Preserves the RC1 glucose coordinate recipe and all 24 atom centers.
// No promise of physical packing, actual van der Waals radii, or conformer.
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const offset=(p,x,y,z)=>[p[0]+x,p[1]+y,p[2]+z];
export function glucoseAtoms(rot=0){
 const atoms=[],add=(type,p)=>atoms.push({type,p});
 const a=i=>i*Math.PI/3+rot;
 const ring=Array.from({length:6},(_,i)=>[.043*Math.cos(a(i)),.043*Math.sin(a(i)),.006*(i%2?1:-1)]);
 for(let i=0;i<6;i++)add(i===5?'O':'C',ring[i]);
 for(let i=0;i<5;i++){
  const p=ring[i];add('H',offset(p,0,0,i%2?-.031:.031));
  if(i<4){const o=offset(p,.032*Math.cos(a(i)),.032*Math.sin(a(i)),i%2?.016:-.016);add('O',o);add('H',offset(o,.018*Math.cos(a(i)),.018*Math.sin(a(i)),.009));}
 }
 const c6=offset(ring[4],.045*Math.cos(a(4)),.045*Math.sin(a(4)),.014),o=offset(c6,.029*Math.cos(a(4)),.029*Math.sin(a(4)),.014);
 add('C',c6);add('O',o);add('H',offset(o,0,0,.022));
 for(const sign of [-1,1])add('H',offset(c6,sign*.021,0,-.026));
 // Full, glossy spheres rather than tiny balls attached to long rods.
 // Radius bounds avoid unintended intersections, including between H and O.
 return atoms.map((x,i)=>({...x,r:Math.min({C:.025,O:.022,H:.014}[x.type],.49*Math.min(...atoms.filter((_,j)=>i!==j).map(y=>dist(x.p,y.p))))}));
}
function waterAtoms(rot){
 const a=104.5*Math.PI/360,pts=[{type:'O',p:[0,0,0],r:.019},...[-1,1].map(s=>({type:'H',p:[s*.037*Math.sin(a),.037*Math.cos(a),0],r:.010}))];
 const c=Math.cos(rot),s=Math.sin(rot);
 return pts.map(x=>({...x,p:[c*x.p[0]-s*x.p[1],s*x.p[0]+c*x.p[1],x.p[2]]}));
}
export function layoutMolecules(dims,n,kind='glucose'){
 if(!Array.isArray(dims)||dims.length!==3||dims.some(x=>!Number.isFinite(x)||x<=0)||!Number.isInteger(n))throw Error('invalid sampling region');
 const grid=kind==='water'?(n<73?[2,2,1]:[1,1,1]):n<83?[2,2,2]:n<88?[2,1,1]:[1,1,1];
 const cell=dims.map((x,i)=>x/grid[i]),result=[];
 let group=0;
 for(let x=0;x<grid[0];x++)for(let y=0;y<grid[1];y++)for(let z=0;z<grid[2];z++){
  const atoms=kind==='water'?waterAtoms(.35+group*1.11):glucoseAtoms(.35+group*1.11);
  const lo=dims.map((_,i)=>Math.min(...atoms.map(a=>a.p[i]-a.r)));
  const hi=dims.map((_,i)=>Math.max(...atoms.map(a=>a.p[i]+a.r)));
  const scale=.92*Math.min(...cell.map((v,i)=>v/(hi[i]-lo[i])));
  const center=[x,y,z].map((v,i)=>(v+.5)*cell[i]-dims[i]/2);
  for(const a of atoms)result.push({type:a.type,group,p:a.p.map((v,i)=>center[i]+(v-(hi[i]+lo[i])/2)*scale),r:a.r*scale});
  group++;
 }
 return result;
}
