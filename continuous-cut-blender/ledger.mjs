import {buildLedger} from '../continuous-cut/cut-ledger.mjs';
import {writeFileSync,mkdirSync} from 'node:fs';
const episode=process.argv[2],out=process.argv[3];
mkdirSync(out,{recursive:true});
const ledger=buildLedger({count:6,start:episode==='watermelon'?.32:.003});
for(const e of ledger.events){
 if(e.kept.depth[e.axis]!==e.parent.depth[e.axis]+1)throw Error('depth');
 if(Math.abs(e.kept.size[e.axis]*2-e.parent.size[e.axis])>1e-12)throw Error('size');
}
writeFileSync(out+'/ledger.json',JSON.stringify(ledger,null,2));
let frames=[];for(let f=1;f<=90;f++){const n=ledger.events.filter(e=>e.splitFrame+1<=f).length;const region=n?ledger.events[n-1].kept.size:ledger.events[0].parent.size;frames.push({frame:f,cut:n,regionMeters:Math.max(...region)});}
writeFileSync(out+'/frames.json',JSON.stringify(frames,null,2));
const stamp=f=>{const ms=Math.round((f-1)*1000/30);return '00:00:'+String(Math.floor(ms/1000)).padStart(2,'0')+','+String(ms%1000).padStart(3,'0')};
const starts=[1,...ledger.events.map(e=>e.splitFrame+1),91];
writeFileSync(out+'/counter.srt',starts.slice(0,-1).map((f,i)=>{const size=frames[f-1].regionMeters;return (i+1)+'\n'+stamp(f)+' --> '+stamp(starts[i+1])+'\n'+i+' CUTS | '+(size*1000).toFixed(2)+' mm region\n'}).join('\n'));
