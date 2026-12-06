"""Retiming an exact verified narration, preserving the script and pitch.
Re-transcribe the new PCM; never use scaled timestamps as verified ASR.
"""
import sys,json,hashlib,subprocess,wave
from pathlib import Path
root,folder,source,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(root/'tools'))
from voice import tokens,timing
import numpy as np
from captions import srt
from faster_whisper import WhisperModel
script=(folder/'script.txt').read_text();expected=tokens(script);plan=json.loads((folder/'anchors.json').read_text())
m=json.loads((source/'manifest.json').read_text());old=json.loads((source/'shot_timing.json').read_text())
assert m['script_sha256']==hashlib.sha256(script.encode()).hexdigest()
assert m['voice_sha256']==hashlib.sha256((source/'vo.wav').read_bytes()).hexdigest()
assert len(expected)==162 and len(plan['anchors'])==16
assert [t for _,_,w in json.loads((source/'words.json').read_text()) for t in tokens(w)]==expected
out.mkdir(parents=True,exist_ok=False)
rate=old['duration']/60
assert .80<=rate<=1.0
subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(source/'vo.wav'),'-af',f'atempo={rate:.8f}','-ac','1','-ar','16000','-c:a','pcm_s16le',str(out/'vo.wav')],check=True)
with wave.open(str(out/'vo.wav'),'rb') as w:dur=w.getnframes()/w.getframerate()
assert 59<=dur<=61,dur
for name in ('small.en','medium.en'):
    model=WhisperModel(name,device='cpu',compute_type='int8')
    # ffmpeg already created mono 16kHz signed 16-bit PCM. Pass validated
    # waveform directly, bypassing the incompatible PyAV decode API.
    with wave.open(str(out/'vo.wav'),'rb') as w:
        assert w.getnchannels()==1 and w.getsampwidth()==2 and w.getframerate()==16000
        pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float32)/32768.0
    segs,_=model.transcribe(pcm,language='en',word_timestamps=True,condition_on_previous_text=False)
    rows=[[float(w.start),float(w.end),w.word.strip()] for s in segs for w in (s.words or [])]
    (out/f'raw-{name}.json').write_text(json.dumps(rows))
    if [t for _,_,w in rows for t in tokens(w)]==expected:break
    del model
else:raise RuntimeError('Retimed narration did not match exact script')
result=timing(expected,rows,dur,[i for i,w in plan['anchors']])
doc={'segments':[{'words':[{'w':w,'s':s,'e':e} for s,e,w in rows]}]}
(out/'shot_timing.json').write_text(json.dumps(result,indent=2));(out/'transcript.json').write_text(json.dumps(doc));(out/'captions.srt').write_text(srt(doc));(out/'words.json').write_text(json.dumps(rows))
(out/'manifest.json').write_text(json.dumps({'status':'EXACT_TRANSCRIPT_RETIMED_LISTENING_PENDING','original_sha256':m['voice_sha256'],'script_sha256':m['script_sha256'],'voice_sha256':hashlib.sha256((out/'vo.wav').read_bytes()).hexdigest(),'atempo':rate,'duration':dur,'asr':name},indent=2))
print('Verified full voice',dur,'seconds,',result['frame_count'],'frames')
