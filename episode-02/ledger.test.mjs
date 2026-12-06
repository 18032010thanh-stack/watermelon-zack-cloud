import assert from 'node:assert/strict';
import fs from 'node:fs';
import {buildLedger,anchorFraction,poseAt} from './rc1/kit/continuous-cut/cut-ledger.mjs';
const c=JSON.parse(fs.readFileSync(new URL('./episode.json',import.meta.url),'utf8'));
const l=buildLedger({count:c.cutCount,start:c.initialRegionMeters});
assert.equal(l.totalFrames,c.expectedFrames);
assert.equal(l.fps,c.fps);
for(let i=0;i<l.events.length;i++){
 const e=l.events[i];
 assert.equal(e.n,i+1);
 if(i)assert.equal(e.parent.id,l.events[i-1].kept.id);
 assert.equal(e.kept.size[e.axis]*2,e.parent.size[e.axis]);
 assert.equal(e.discarded.size[e.axis]*2,e.parent.size[e.axis]);
 assert.notEqual(e.kept.id,e.discarded.id);
 assert.equal(poseAt(l,e.splitFrame-1).n,e.n-1);
 assert.equal(poseAt(l,e.splitFrame).n,e.n);
 for(let a=0;a<3;a++){const q=anchorFraction(e.kept,a);assert(q>=0&&q<1);}
}
const last=l.events.at(-1);
assert.equal(Math.max(...last.kept.size),c.initialRegionMeters*2**(-Math.floor(c.cutCount/3)));
assert(c.milestones.every((m,i)=>m.n>=0&&m.n<=c.cutCount&&(!i||m.n>c.milestones[i-1].n)));
const result={status:'NUMERIC_CONTRACT_ONLY',frames:l.totalFrames,duration:l.totalFrames/l.fps,cuts:l.end,endpointMeters:Math.max(...last.kept.size),milestones:c.milestones.map(m=>({...m,regionMeters:c.initialRegionMeters*2**(-Math.floor(m.n/3)),time:m.n?l.events[m.n-1].splitFrame/l.fps:0}))};
fs.writeFileSync(new URL('./ledger-evidence.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
console.log(result);
