"""Normalize our original synthesized soundtrack, preserve the exact 41.8s sample count."""
from pathlib import Path
import json, subprocess, wave, re
P=Path('output');src=P/'hammer_original.wav';dst=P/'hammer_mix.wav'
def run(args):
    r=subprocess.run(args,capture_output=True,text=True,check=True)
    return r.stderr
def measure(path):
    log=run(['ffmpeg','-nostdin','-hide_banner','-i',str(path),'-af','loudnorm=I=-15:TP=-1.5:LRA=7:print_format=json','-f','null','-'])
    return json.loads(re.findall(r'\{\s*"input_i"[\s\S]*?\}',log)[-1])
first=measure(src)
f='loudnorm=I=-15:TP=-1.5:LRA=7:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true:print_format=json'.format(**first)
run(['ffmpeg','-nostdin','-hide_banner','-y','-i',str(src),'-af',f+',aresample=48000,apad=whole_len=2006400,atrim=end_sample=2006400','-ar','48000','-ac','2','-c:a','pcm_s16le',str(dst)])
with wave.open(str(dst)) as w:assert (w.getnframes(),w.getframerate(),w.getnchannels())==(2006400,48000,2)
m=measure(dst)
i=float(m['input_i']);tp=float(m['input_tp'])
assert -19<=i<=-13 and tp<=-1.0,(i,tp)
report={'method':'original synthesized mix, two-pass EBU R128 normalization','samples':2006400,'sample_rate':48000,'channels':2,'before':first,'after':m}
(P/'audio_report.json').write_text(json.dumps(report,indent=2));dst.replace(src);print(json.dumps(report))
