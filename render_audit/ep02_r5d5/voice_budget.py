"""Measured beat-budget voice candidate; no invented word boundaries and no retiming of animation."""
import hashlib,json,pathlib,subprocess,sys,wave
from gtts import gTTS
from faster_whisper import WhisperModel
sys.path.insert(0,'bo-production-voice')
from google_vi import match
P=pathlib.Path('voice-out');P.mkdir(exist_ok=True)
src=pathlib.Path('render_audit/ep02_r5d5/narration_r5d7.txt');raw=src.read_bytes()
lines=raw.decode().splitlines();frames=[288,218,246,88,297,233,195,190,270,214,297]
assert len(lines)==len(frames)==11 and sum(frames)==2536
rows=[];chunks=[];sr=24000;global_sample=0
for i,(line,n) in enumerate(zip(lines,frames),1):
    tag=f'B{i:02d}';mp3=P/(tag+'.mp3')
    gTTS(line,lang='vi',slow=False,timeout=30).save(str(mp3))
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(mp3),'-f','s16le','-ac','1','-ar',str(sr),'-'])
    actual=len(pcm)//2;budget=n*1000;fit=actual<=budget
    rows.append({'beat':tag,'source':line,'duration_s':actual/sr,'budget_s':n/24,'fits':fit,'start_s':global_sample/sr,'end_s':(global_sample+actual)/sr,'word_count':len(line.split()),'sha256':hashlib.sha256(mp3.read_bytes()).hexdigest()})
    chunks.append(pcm+b'\0'*(2*max(0,budget-actual)));global_sample+=budget
    print('VOICE_BEAT',json.dumps(rows[-1],ensure_ascii=False),flush=True)
report={'scope':'draft alternative voice, not Edge or approval','input_sha256':hashlib.sha256(raw).hexdigest(),'fps':24,'frames':2536,'beats':rows,'all_fit':all(x['fits'] for x in rows)}
(P/'beat-budget.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
if not report['all_fit']:
    print('VOICE_BUDGET_HOLD', [r['beat'] for r in rows if not r['fits']]);sys.exit(0)
with wave.open(str(P/'narration.wav'),'wb') as f:
    f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes(b''.join(chunks))
assert (P/'narration.wav').stat().st_size==44+2536*1000*2
model=WhisperModel('small',device='cpu',compute_type='int8')
segments,_=model.transcribe(str(P/'narration.wav'),language='vi',word_timestamps=True,vad_filter=False,beam_size=5)
heard=[{'word':w.word.strip(),'start':float(w.start),'end':float(w.end)} for seg in segments for w in seg.words]
a=match(lines,heard,2536/24);a.update(method='faster-whisper actual ASR words, beat timing measured from PCM',source_sha256=report['input_sha256'],asr_words=heard)
(P/'alignment.json').write_text(json.dumps(a,indent=2,ensure_ascii=False))
report.update(audio_sha256=hashlib.sha256((P/'narration.wav').read_bytes()).hexdigest(),coverage=a['coverage'],monotonic=a['monotonic'])
(P/'beat-budget.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print('VOICE_BUDGET_COMPLETE',json.dumps({'beats':11,'all_fit':True,'coverage':a['coverage'],'monotonic':a['monotonic']}),flush=True)
