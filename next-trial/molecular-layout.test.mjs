import assert from 'node:assert/strict';
import {glucoseAtoms,layoutMolecules} from './molecular-layout.mjs';
const hist=a=>Object.fromEntries(['C','H','O'].map(t=>[t,a.filter(x=>x.type===t).length]));
assert.deepEqual(hist(glucoseAtoms()),{C:6,H:12,O:6});
for(const dims of [[.34,.34,.34],[.34,.17,.34],[.17,.17,.34],[.085,.17,.17]])for(let n=78;n<93;n++){
 const atoms=layoutMolecules(dims,n),groups=new Set(atoms.map(x=>x.group));
 assert.equal(groups.size,n<83?8:n<88?2:1);
 for(const g of groups)assert.deepEqual(hist(atoms.filter(x=>x.group===g)),{C:6,H:12,O:6});
 for(const [i,a] of atoms.entries()){
  assert(a.p.every((p,j)=>Math.abs(p)+a.r<=dims[j]/2+1e-10));
  for(const b of atoms.slice(i+1))assert(Math.hypot(...a.p.map((x,j)=>x-b.p[j]))>=a.r+b.r-1e-10);
 }
}
console.log('PASS: all 24 schematic atoms per molecule, bounded groups, no sphere intersections across 60 layout cases');

for(const dims of [[.34,.34,.34],[.34,.17,.34],[.17,.17,.34]])for(let n=69;n<=75;n++){
 const atoms=layoutMolecules(dims,n,'water');
 for(const g of new Set(atoms.map(a=>a.group)))assert.deepEqual(hist(atoms.filter(a=>a.group===g)),{C:0,H:2,O:1});
 for(const [i,a] of atoms.entries()){
  assert(a.p.every((p,j)=>Math.abs(p)+a.r<=dims[j]/2+1e-10));
  for(const b of atoms.slice(i+1))assert(Math.hypot(...a.p.map((v,j)=>v-b.p[j]))>=a.r+b.r-1e-10);
 }
}
console.log('PASS: bounded water schematic groups, 21 cases');
