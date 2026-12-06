"""Repair ONLY verified ASR clock spelling, not narration or timing.
Input is the exact original failed voice artifact. Preserve candidate PCM.
"""
import sys,json,wave,hashlib,shutil
from pathlib import Path
root,src,folder,out=map(Path,sys.argv[1:]);sys.path.insert(0,str(root/'tools'))
from voice import tokens,timing
from captions import srt
script=(folder/'script.txt').read_text();expected=tokens(script)
rows=json.loads((src/'raw_words.json').read_text());raw=json.loads(json.dumps(rows));fixed=[]
for i in range(len(rows)-1):
    if rows[i][2]=='2' and rows[i+1][2]=='.13':
        rows[i][2]='two';rows[i+1][2]='thirteen';fixed.append(i)
assert len(fixed)==2, fixed
assert [t for _,_,w in rows for t in tokens(w)]==expected,'Unexpected mismatch; no bypass'
plan=json.loads((folder/'anchors.json').read_text());assert len(expected)==plan['word_count']
assert all(expected[i]==w for i,w in plan['anchors'])
out.mkdir(parents=True,exist_ok=True)
shutil.copy2(src/'candidate.wav',out/'vo.wav')
with wave.open(str(out/'vo.wav'),'rb') as w:
    assert w.getframerate()==16000 and w.getnchannels()==1 and w.getsampwidth()==2
    dur=w.getnframes()/w.getframerate()
result=timing(expected,rows,dur,[i for i,w in plan['anchors']]);assert 55<=dur<=65
doc={'segments':[{'words':[{'w':w,'s':s,'e':e} for s,e,w in rows]}]}
(out/'shot_timing.json').write_text(json.dumps(result,indent=2));(out/'transcript.json').write_text(json.dumps(doc,indent=2))
(out/'captions.srt').write_text(srt(doc));(out/'raw_words.json').write_text(json.dumps(raw))
(out/'manifest.json').write_text(json.dumps({'status':'ASR_CLOCK_NOTATION_NORMALIZED_LISTENING_PENDING','source_run':47620511606,'source_artifact':15975119061,'changes':fixed,'duration':dur,'voice_sha256':hashlib.sha256((out/'vo.wav').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(script.encode()).hexdigest()},indent=2))
print('Exact normalized match, same PCM, actual duration',dur)
