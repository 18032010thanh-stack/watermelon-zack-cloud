// Pure deterministic cut ledger, independent of renderer. Region sizes, not particle diameters.
// Each retained region is a dyadic child of its preceding region. No huge world coordinates.
export const AXES=[0,2,1], FPS=30, END=174;
export const milestones=[
 {n:0,stage:'fruit',label:'Watermelon'},
 {n:9,stage:'flesh',label:'Watermelon flesh'},
 {n:27,stage:'cells',label:'Plant tissue'},
 {n:42,stage:'wall',label:'Cell wall'},
 {n:63,stage:'fibres',label:'Cellulose microfibrils'},
 {n:78,stage:'molecules',label:'Molecular-scale region'},
 {n:93,stage:'atom',label:'Atomic-scale region'},
 {n:135,stage:'nucleus',label:'Nuclear-scale region'},
 {n:141,stage:'proton',label:'Proton-scale region'},
 {n:144,stage:'quarks',label:'Quarks and gluons (schematic)'},
 {n:159,stage:'quark-region',label:'Region probing quark structure'}
];
// Preserve the original address through 78 cuts; thereafter choose an interior
// rational point with alternating binary digits. This avoids a feature hugging
// the edges of deep probe regions. Exact rational arithmetic, even at 342 cuts.
export function featureAnchor(axis){
 const depth=26n,scale=1n<<depth,old=[43n,47n,41n][axis];
 const prefix=old*scale/100n;
 return {num:3n*prefix+(axis===1?2n:1n),den:3n*scale};
}
export function anchorFraction(region,axis){
 const {num,den}=featureAnchor(axis);
 return Number((num<<BigInt(region.depth[axis]))-den*BigInt(region.index[axis]))/Number(den);
}
export function buildLedger({count=END,start=.32}={}){
 if(!Number.isInteger(count)||count<1||!Number.isFinite(start)||start<=0)throw Error('invalid input');
 const depth=[0,0,0], index=[0n,0n,0n], events=[];
 let frame=0;
 const snapshot=()=>({depth:[...depth],index:index.map(String),size:depth.map(d=>start*2**(-d)),id:depth.map((d,i)=>index[i]+'/'+d).join(':')});
 for(let n=1;n<=count;n++){
  const axis=AXES[(n-1)%3],parent=snapshot();
  // Selected address alternates sides; physical feature anchoring must be implemented by material provider.
  // Fixed interior dyadic address; later material providers must anchor features here.
  // Repeat a rational coordinate indefinitely, without IEEE-754 loss at deep scales.
  const {num,den}=featureAnchor(axis),nextDepth=BigInt(depth[axis]+1);
  const keepSide=Number(((num<<nextDepth)/den)%2n);
  const offIndex=[...index];offIndex[axis]=2n*index[axis]+BigInt(1-keepSide);
  depth[axis]++;index[axis]=2n*index[axis]+BigInt(keepSide);
  const kept=snapshot(),discarded={depth:[...depth],index:offIndex.map(String),size:[...kept.size],id:depth.map((d,i)=>offIndex[i]+'/'+d).join(':')};
  const frames=n<=9?14:n<=42?10:8;
  const splitFrame=frame+Math.floor(frames*.5);
  events.push({n,axis,keepSide,parent,kept,discarded,startFrame:frame,splitFrame,endFrame:frame+frames});
  frame+=frames;
 }
 return {fps:FPS,initialSize:start,end:count,events,cutFrames:frame,totalFrames:frame+90};
}
export function stageOf(n){return milestones.filter(x=>x.n<=n).at(-1);}
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=x=>{x=clamp(x);return x*x*(3-2*x)};
export function poseAt(ledger,frame){
 const f=Math.max(0,Math.min(ledger.totalFrames,frame));
 const e=ledger.events.find(x=>f<x.endFrame)??ledger.events.at(-1);
 const done=f>=e.splitFrame, q=clamp((f-e.startFrame)/(e.endFrame-e.startFrame));
 const k=done?ease((f-e.splitFrame)/(e.endFrame-e.splitFrame)):0;
 const n=done?e.n:e.n-1, region=done?e.kept:e.parent;
 const side=e.keepSide?1:-1;
 // Coordinates in normalized parent frame: unsplit [-.5,.5]^3.
 const keptCenter=[0,0,0],discardedCenter=[0,0,0],cameraCenter=[0,0,0],childExtent=[1,1,1];
 childExtent[e.axis]=.5;
 keptCenter[e.axis]=side*.25;
 discardedCenter[e.axis]=-side*(.25+.65*k);
 cameraCenter[e.axis]=side*.25*k;
 return {n,stage:stageOf(n),region,event:e,phase:q,split:done,separation:k,keptCenter,discardedCenter,cameraCenter,childExtent,
   // A blade or symbolic plane sweeps across the cut surface before completion.
   sweep:clamp((f-e.startFrame)/(e.splitFrame-e.startFrame)),
   // At each event end, renderer must rebase the retained region without changing its appearance.
   displayMagnification:1+(Math.max(...e.parent.size)/Math.max(...e.kept.size)-1)*k};
}
