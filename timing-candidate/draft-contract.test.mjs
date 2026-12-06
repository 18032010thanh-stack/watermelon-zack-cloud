// Validate both unapproved drafts against their real text and immutable ledger.
// This is a lexical and mathematical check, not synthesized voice evidence.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {buildLedger} from './rc1/kit/continuous-cut/cut-ledger.mjs';
import {createTiming} from './timing.mjs';
const norm=s=>String(s).toLowerCase().replace(/[^a-z0-9]/g,'');
const load=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const cases=[{name:'watermelon',story:load('../packaging/story.production.draft.json'),anchors:load('./anchors.draft.json'),ledger:buildLedger()},{name:'coffee-drop',story:load('../episode-02/story.draft.json'),anchors:load('./coffee-anchors.draft.json'),ledger:buildLedger({count:153,start:.003})}];
for(const {name,story,anchors,ledger:l} of cases){
 let prev=-1;
 for(const a of anchors){
  assert(a.cut>prev&&a.cut<=l.end);prev=a.cut;
  const matches=story.lines[a.line].text.split(/\s+/).filter(w=>norm(w)===norm(a.word));
  if(a.occurrence===undefined)assert.equal(matches.length,1,name+': '+a.word);
  else assert(matches.length>=a.occurrence,name+': '+a.word);
 }
 // Synthetic anchor timestamps verify mapping only; explicitly not narration.
 const words=anchors.flatMap(a=>{
  const t=l.events[a.cut-1].splitFrame/l.fps;
  return Array.from({length:a.occurrence??1},(_,i)=>[a.word,t-((a.occurrence??1)-1-i)*.04,t-((a.occurrence??1)-1-i)*.04+.025,a.line]);
 }).sort((a,b)=>a[1]-b[1]);
 // Repeated words shared by more than one anchor can make synthetic matches
 // ambiguous; real word timestamps will be required for production.
 const result=createTiming(l,{fps:l.fps,total:l.totalFrames/l.fps,exactWordTimes:true,words},anchors);
 assert(result.pass,name+': identity test failed');
 console.log(name,JSON.stringify({cuts:l.end,frames:l.totalFrames,seconds:l.totalFrames/l.fps,anchors:anchors.map(a=>({...a,nominalSeconds:l.events[a.cut-1].splitFrame/l.fps})),mode:'synthetic test only'}));
}
