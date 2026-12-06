import assert from 'node:assert/strict';
import {buildLedger,poseAt,END,AXES,anchorFraction} from './cut-ledger.mjs';
const l=buildLedger();
assert.equal(l.events.length,174);
let last=0;
for(const [i,e] of l.events.entries()){
 assert.equal(e.n,i+1);assert.equal(e.axis,AXES[i%3]);
 assert.equal(e.startFrame,last);assert(e.splitFrame>e.startFrame&&e.endFrame>e.splitFrame);
 if(i)assert.deepEqual(e.parent,l.events[i-1].kept);
 assert.notEqual(e.kept.id,e.discarded.id);
 const volume=x=>x.size.reduce((a,b)=>a*b,1);
 assert(Math.abs((volume(e.kept)+volume(e.discarded))/volume(e.parent)-1)<1e-12);
 for(let j=0;j<3;j++){
  assert.equal(e.kept.size[j],e.parent.size[j]*(j===e.axis?.5:1));
  assert.equal(e.discarded.size[j],e.kept.size[j]);
  if(j===e.axis){
   assert.equal(BigInt(e.kept.index[j])+BigInt(e.discarded.index[j]),4n*BigInt(e.parent.index[j])+1n);
  }else assert.equal(e.kept.index[j],e.parent.index[j]);
 }
 assert.equal(poseAt(l,e.splitFrame-.001).n,i);
 assert.equal(poseAt(l,e.splitFrame).n,i+1);
 assert.equal(poseAt(l,e.endFrame-.001).region.id,e.kept.id);
 last=e.endFrame;
}
let prev=0;
for(let f=0;f<=l.totalFrames;f++){
 const p=poseAt(l,f);assert(p.n>=prev&&p.n-prev<=1);prev=p.n;
 assert.equal(Math.max(...p.region.size),.32*2**(-Math.floor(p.n/3)));
 assert(p.event.endFrame-p.event.startFrame>=8);
}
assert.equal(prev,END);
for(const e of l.events){
 for(let a=0;a<3;a++){
  const q=anchorFraction(e.kept,a);
  assert(q>=0&&q<1,'anchor left retained child');
  if(e.n>=78)assert(Math.abs(q-1/3)<1e-12||Math.abs(q-2/3)<1e-12,'deep feature near edge');
 }
}
assert.equal(poseAt(l,l.totalFrames).stage.stage,'quark-region');
const p=buildLedger({count:342});assert.equal(Math.max(...p.events.at(-1).kept.size),.32*2**(-114));
console.log(JSON.stringify({status:'PASS',cuts:l.events.length,cutFrames:l.cutFrames,totalFrames:l.totalFrames,duration:l.totalFrames/l.fps,lastRegionMetres:Math.max(...l.events.at(-1).kept.size),planckCheck:Math.max(...p.events.at(-1).kept.size)},null,2));
