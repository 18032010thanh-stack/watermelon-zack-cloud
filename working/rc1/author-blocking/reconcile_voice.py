"""Strict two-block ASR reconciliation for one unchanged retimed PCM artifact.
No fuzzy match and no deleting words from a selected recognition block.
Full listening still pending; source original was exact transcript."""
import json,hashlib,sys,wave
from pathlib import Path
root,project,original,retry,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(root/'tools'))
from voice import tokens,timing
from captions import srt
out.mkdir(parents=True,exist_ok=True)
expected=tokens((project/'script.txt').read_text())
plan=json.loads((project/'anchors.json').read_text())
m=json.loads((original/'manifest.json').read_text())
assert hashlib.sha256((project/'script.txt').read_bytes()).hexdigest()==m['script_sha256']
assert hashlib.sha256((original/'vo.wav').read_bytes()).hexdigest()==m['voice_sha256']
assert [t for _,_,w in json.loads((original/'words.json').read_text()) for t in tokens(w)]==expected
raw=(retry/'vo.wav').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='402ecf951e4e84913accfe2d23b8fbf8cd1c5ff2d147f6fae911a6048d62cb7c'
s=json.loads((retry/'raw-small.en.json').read_text())
b=json.loads((retry/'raw-medium.en.json').read_text())
assert all(len(tokens(w))==1 for _,_,w in s+b)
st=[tokens(w)[0] for _,_,w in s];bt=[tokens(w)[0] for _,_,w in b]
assert len(expected)==162 and st==expected[:157]+['voice']+expected[157:]
assert bt==expected[:72]+['thing']+expected[72:]
# Split at the S14 anchor (135). Small recognizes the complete first
# block verbatim; medium recognizes complete last block verbatim.
cut=135
assert st[:cut]==expected[:cut] and bt[cut+1:]==expected[cut:]
rows=s[:cut]+b[cut+1:]
assert [tokens(w)[0] for _,_,w in rows]==expected
assert rows[cut-1][1]<=rows[cut][0]
(out/'vo.wav').write_bytes(raw)
with wave.open(str(out/'vo.wav'),'rb') as w:
    assert w.getnchannels()==1 and w.getframerate()==16000 and w.getsampwidth()==2
    dur=w.getnframes()/w.getframerate()
assert 59<=dur<=61
t=timing(expected,rows,dur,[i for i,w in plan['anchors']])
doc={'segments':[{'words':[{'w':w,'s':a,'e':b} for a,b,w in rows]}]}
(out/'shot_timing.json').write_text(json.dumps(t,indent=2))
(out/'words.json').write_text(json.dumps(rows))
(out/'transcript.json').write_text(json.dumps(doc))
(out/'captions.srt').write_text(srt(doc))
(out/'manifest.json').write_text(json.dumps({'status':'EXACT_BLOCKWISE_ASR_MATCH_LISTENING_PENDING','duration':dur,'voice_sha256':hashlib.sha256(raw).hexdigest(),'original_voice_sha256':m['voice_sha256'],'method':'small words 0–134; medium words 135–161; each selected block exact, unmodified PCM; model disagreement retained as evidence','limitation':'Not an exact single-model recognition or listening approval'},indent=2))
print('Exact blockwise ASR match',dur,'seconds;',t['frame_count'],'frames; listening pending')
