// Test actual speech against unchanged V14/D8 stage windows. No invented timestamps.
import fs from 'node:fs';
import {buildLedger} from '../../rc1/kit/continuous-cut/cut-ledger.mjs';
const episode=process.argv[2],read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
if(!['watermelon','coffee'].includes(episode))throw Error('invalid episode');
const l=episode==='coffee'?buildLedger({count:153,start:.003}):buildLedger();
const late=l.events[episode==='coffee'?141:159].startFrame;
const toOutput=f=>f<=late?f:late+(f-late)*.75;
const story=read('voice-candidate/story.json'),tl=read('voice-candidate/timeline.json');
const starts=story.startCuts.map(n=>toOutput(n?l.events[n].startFrame:0)/l.fps);
const end=l.totalFrames/l.fps;
if(tl.lines.length!==starts.length)throw Error('line count mismatch');
const slots=tl.lines.map((line,i)=>{
 const slotStart=starts[i],slotEnd=starts[i+1]??end;
 const speech=line.speechEnd-line.t0,available=slotEnd-slotStart-.12;
 return {line:i,stageCut:story.startCuts[i],slotStart,slotEnd,speech,available,spare:available-speech,pass:speech<=available};
});
const report={episode,exactWordTimes:tl.exactWordTimes,voice:tl.voice,sourceAudioSeconds:tl.total,videoSeconds:end,slots,pass:tl.exactWordTimes===true&&slots.every(s=>s.pass),mode:'STAGE_SLOT_REAL_AUDIO_CANDIDATE_ONLY'};
fs.writeFileSync('voice-candidate/timing-report.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));
