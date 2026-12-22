"""Mix recorded Foley from the pinned author's licensed sample library. No synthesized effects."""
from __future__ import annotations
import array,subprocess,sys,wave,hashlib,json
from pathlib import Path
RATE=48000

def mix(bake,author,out):
 b=json.loads(Path(bake).read_text());count=len(b['frames'])*RATE//b['fps'];track=[0.0]*count;rows=[]
 for c in b['master_runtime']['cues']:
  p=Path(author)/'assets/sfx'/f"{c['sample']}.wav";raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','s16le','-ac','1','-ar',str(RATE),'-']);values=array.array('h');values.frombytes(raw)
  if sys.byteorder!='little':values.byteswap()
  start=c['frame']*RATE//b['fps'];n=min(len(values),count-start)
  for i in range(n):track[start+i]+=values[i]*c['gain']
  rows.append(dict(c,start_sample=start,length_used=n,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source=str(p.relative_to(author))))
 peak=max((abs(x) for x in track),default=0);attenuation=min(1,30000/max(1,peak));encoded=array.array('h',(round(x*attenuation) for x in track))
 if sys.byteorder!='little':encoded.byteswap()
 out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
 with wave.open(str(out),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(encoded.tobytes())
 receipt={'sample_rate':RATE,'samples':count,'peak':peak*attenuation/32768,'gain':attenuation,'source':'recorded author Foley only','cues':rows}
 out.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt
