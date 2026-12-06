// Timing candidate only. No mutation of RC1 or renderer.
// Actual voice.py timeline schema: words=[word,start,end,lineIndex], exactWordTimes.
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const norm=s=>String(s).toLowerCase().replace(/[^0-9a-z]/g,'');
export function createTiming(ledger,timeline,anchors,{minCutFrames=8,minPhaseFrames=3,minHoldFrames=15}={}){
 const fail=m=>{throw Error(m)};
 const fps=ledger.fps,total=Math.round(timeline.total*fps);
 if(timeline.fps!==fps||!Number.isFinite(timeline.total)||total<=0||Math.abs(total/fps-timeline.total)>.001)fail('Voice duration must align to frame grid');
 if(timeline.exactWordTimes!==true)fail('Exact word timestamps required; do not use estimated timings');
 if(!Array.isArray(timeline.words)||!timeline.words.length)fail('Missing word timings');
 let prev=-1;
 for(const w of timeline.words){
  if(!Array.isArray(w)||w.length!==4||!Number.isFinite(w[1])||!Number.isFinite(w[2])||w[1]<prev||w[1]<0||w[2]<w[1]||w[2]>timeline.total+.001)fail('Invalid word timings');
  prev=w[1];
 }
 const pairs=[{source:0,target:0,cut:0}];
 for(const a of anchors){
  if(!Number.isInteger(a.cut)||a.cut<1||a.cut>ledger.end||!Number.isInteger(a.line)||!norm(a.word))fail('Invalid anchor');
  const hits=timeline.words.filter(w=>w[3]===a.line&&norm(w[0])===norm(a.word));
  if(a.occurrence===undefined&&hits.length!==1)fail('Missing or ambiguous word: '+a.word);
  const w=hits[(a.occurrence??1)-1];if(!w)fail('Missing word: '+a.word);
  const offset=a.offsetFrames??0;if(!Number.isInteger(offset))fail('Invalid offsetFrames');
  const p={source:ledger.events[a.cut-1].splitFrame,target:Math.round(w[1]*fps)+offset,cut:a.cut,word:a.word};
  const last=pairs.at(-1);
  if(p.source<=last.source||p.target<=last.target||p.target>=total)fail('Nonmonotonic/out-of-bounds anchor: '+a.word);
  pairs.push(p);
 }
 pairs.push({source:ledger.totalFrames,target:total,cut:null});
 function interpolate(x,from,to){
  const i=pairs.findIndex((p,i)=>i>0&&x<=p[from]);
  if(i<1)return pairs.at(-1)[to];
  const a=pairs[i-1],b=pairs[i];
  return a[to]+(b[to]-a[to])*(x-a[from])/(b[from]-a[from]);
 }
 const mapFrame=f=>Math.round(interpolate(f,'source','target'));
 const issues=[];
 for(const e of ledger.events){
  const start=mapFrame(e.startFrame),split=mapFrame(e.splitFrame),end=mapFrame(e.endFrame);
  if(end-start<minCutFrames||split-start<minPhaseFrames||end-split<minPhaseFrames)issues.push({cut:e.n,frames:end-start,approach:split-start,separation:end-split});
 }
 const hold=total-mapFrame(ledger.cutFrames);
 return {fps,totalFrames:total,sourceFrames:ledger.totalFrames,anchors:pairs,minCutFrames,minPhaseFrames,holdFrames:hold,issues,pass:issues.length===0&&hold>=minHoldFrames,sourceFrameAt:f=>interpolate(Math.max(0,Math.min(total,f)),'target','source')};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const [timelinePath,anchorPath,ledgerPath,outPath]=process.argv.slice(2);
 if(!outPath)throw Error('Usage: node timing.mjs timeline.json anchors.json ledger.mjs output.json');
 const {buildLedger}=await import(pathToFileURL(ledgerPath));
 const t=createTiming(buildLedger(),JSON.parse(fs.readFileSync(timelinePath)),JSON.parse(fs.readFileSync(anchorPath)));
 const {sourceFrameAt,...report}=t;fs.writeFileSync(outPath,JSON.stringify(report,null,2)+'\n');
 console.log('Timing '+(report.pass?'PASS':'FAIL')+', '+report.issues.length+' undersampled cuts; '+report.holdFrames+' hold frames');
 if(!report.pass)process.exitCode=1;
}
