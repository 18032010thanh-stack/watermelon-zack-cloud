// Real-audio candidate review only; never change RC1 or render timeline.
import fs from 'node:fs';
import {buildLedger} from '../rc1/kit/continuous-cut/cut-ledger.mjs';
import {createTiming} from './timing.mjs';
const episode=process.argv[2],read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
if(!['watermelon','coffee'].includes(episode))throw Error('invalid episode');
const ledger=episode==='coffee'?buildLedger({count:153,start:.003}):buildLedger();
const tl=read('voice-candidate/timeline.json');
const anchors=read('timing-candidate/'+(episode==='coffee'?'coffee-anchors.draft.json':'anchors.draft.json'));
let report;
try {const {sourceFrameAt,...result}=createTiming(ledger,tl,anchors);report=result;}
catch(e){report={pass:false,error:String(e.message)};}
report={episode,voice:tl.voice,exactWordTimes:tl.exactWordTimes,seconds:tl.total,lufs:tl.lufs,peak:tl.peak,...report,mode:'REAL_AUDIO_DRAFT_NOT_PRODUCTION'};
fs.writeFileSync('voice-candidate/timing-report.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));
if(!report.pass)console.log('Draft needs pacing/anchor revision; do not use unvalidated timing.');
