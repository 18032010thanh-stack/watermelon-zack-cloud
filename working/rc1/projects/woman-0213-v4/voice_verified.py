"""Working-only full narration verification with narrowly scoped clock spelling normalization."""
import sys,json,hashlib,wave,os,re
from pathlib import Path
root,folder,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(root/'tools'))
from voice import generate,ffmpeg,transcribe,tokens,timing,trim_start
from captions import srt
from faster_whisper import WhisperModel
script=(folder/'script.txt').read_text();expected=tokens(script);p=json.loads((folder/'anchors.json').read_text())
assert len(expected)==p['word_count'] and all(expected[i]==w for i,w in p['anchors'])
out.mkdir(parents=True,exist_ok=False)
generate(script,out/'raw.mp3');ffmpeg(out/'raw.mp3',out/'candidate.wav')
def normalize(rows):
    result=[];i=0;changes=[]
    while i<len(rows):
        a,b,w=rows[i]
        if re.fullmatch(r'2[:.]13[.,!?]?',w):
            m=(a+b)/2;result.extend([[a,m,'two'],[m,b,'thirteen']]);changes.append({'index':i,'observed':w,'normalized':'two thirteen','boundary':'midpoint approximation'});i+=1;continue
        if i+1<len(rows) and w=='2' and re.fullmatch(r'[.:]13[.,!?]?',rows[i+1][2]):
            result.extend([[a,b,'two'],[rows[i+1][0],rows[i+1][1],'thirteen']]);changes.append({'index':i,'observed':[w,rows[i+1][2]],'normalized':'two thirteen'});i+=2;continue
        result.append([a,b,w]);i+=1
    assert len(changes)<=1,'Unexpected repeated clock token'
    return result,changes
with wave.open(str(out/'candidate.wav'),'rb') as a:duration=a.getnframes()/a.getframerate()
assert 55<=duration<=65, duration
for model_id in ('small.en','medium.en'):
    model=WhisperModel(model_id,device='cpu',compute_type='int8');raw=transcribe(model,out/'candidate.wav')
    (out/f'raw-{model_id}.json').write_text(json.dumps(raw))
    rows,changes=normalize(raw)
    if [t for _,_,w in rows for t in tokens(w)]==expected:break
    del model
else:raise RuntimeError('Voice differs beyond clock notation; review audio')
result=timing(expected,rows,duration,[i for i,w in p['anchors']])
import shutil
shutil.copy2(out/'candidate.wav',out/'vo.wav')
doc={'segments':[{'words':[{'w':w,'s':s,'e':e} for s,e,w in rows]}]}
(out/'transcript.json').write_text(json.dumps(doc,indent=2));(out/'shot_timing.json').write_text(json.dumps(result,indent=2));(out/'captions.srt').write_text(srt(doc))
(out/'manifest.json').write_text(json.dumps({'status':'NORMALIZED_TRANSCRIPT_MATCH_LISTENING_PENDING','asr':model_id,'changes':changes,'duration':duration,'script_sha256':hashlib.sha256(script.encode()).hexdigest(),'voice_sha256':hashlib.sha256((out/'vo.wav').read_bytes()).hexdigest()},indent=2))
print('Exact normalized transcript; actual duration',duration)
