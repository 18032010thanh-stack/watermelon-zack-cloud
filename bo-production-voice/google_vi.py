"""Google Translate Vietnamese TTS, no provider fallback.
Run only on a private/authorized input. Timing is ASR-derived, not provider marks.
Never publish an actual episode on a public CI probe.
"""
import argparse,json,pathlib,subprocess,unicodedata,re,difflib,hashlib
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFC',s).casefold() if c.isalnum())
def duration(p):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(p)]))
def match(lines,heard,dur):
    expected=[(i+1,w) for i,l in enumerate(lines) for w in l.split()]
    a=[norm(w) for _,w in expected];b=[norm(x['word']) for x in heard]
    result=[{'line':i,'word':w,'start':None,'end':None} for i,w in expected]
    for m in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for k in range(m.size):
            x=heard[m.b+k];r=result[m.a+k]
            if a[m.a+k] and 0<=x['start']<=x['end']<=dur+.1:
                r.update(start=x['start'],end=x['end'])
    matched=sum(r['start'] is not None for r in result)
    monotonic=all(x['end']<=y['start']+.03 for x,y in zip(result,result[1:]) if x['end'] is not None and y['start'] is not None)
    bounds=[]
    for i in range(1,len(lines)+1):
        w=[x for x in result if x['line']==i]
        complete=all(x['start'] is not None for x in w) and bool(w)
        bounds.append({'line':i,'start':w[0]['start'] if complete else None,'end':w[-1]['end'] if complete else None,'status':'ASR_MATCHED_NEEDS_AUDIO_QA' if complete else 'HOLD_ALIGNMENT'})
    return {'status':'ASR_MATCHED_NEEDS_AUDIO_QA' if matched==len(result) and monotonic else 'HOLD_ALIGNMENT','coverage':matched/max(1,len(result)),'monotonic':monotonic,'duration_s':dur,'words':result,'lines':bounds}
def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--model',default='small');p.add_argument('--synthesize-only',action='store_true');p.add_argument('--reuse-audio',action='store_true');a=p.parse_args()
    src=a.input.read_bytes();lines=[l.strip() for l in src.decode('utf-8-sig').splitlines() if l.strip()]
    if not lines:raise ValueError('empty narration')
    a.output.mkdir(parents=True,exist_ok=True)
    from gtts import gTTS
    audio=a.output/'narration.mp3'
    if a.reuse_audio:
        if not audio.is_file():raise FileNotFoundError(audio)
        old=json.loads((a.output/'voice.json').read_text())
        if old['sha256_input']!=hashlib.sha256(src).hexdigest() or old['sha256_audio']!=hashlib.sha256(audio.read_bytes()).hexdigest():raise RuntimeError('audio or source digest mismatch')
    else:
        gTTS(text='\n'.join(lines),lang='vi',slow=False,timeout=30).save(str(audio))
    d=duration(audio)
    if not d>0:raise RuntimeError('invalid audio')
    meta={'provider':'Google Translate TTS via gTTS (unofficial endpoint, not Google Cloud TTS)','sha256_input':hashlib.sha256(src).hexdigest(),'sha256_audio':hashlib.sha256(audio.read_bytes()).hexdigest(),'duration_s':d,'line_count':len(lines),'status':'VOICE_GENERATED_UNREVIEWED'}
    (a.output/'voice.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
    if a.synthesize_only:return
    from faster_whisper import WhisperModel
    model=WhisperModel(a.model,device='cpu',compute_type='int8')
    segments,info=model.transcribe(str(audio),language='vi',word_timestamps=True,vad_filter=False,beam_size=5)
    heard=[{'word':w.word.strip(),'start':float(w.start),'end':float(w.end)} for seg in segments for w in seg.words]
    report=match(lines,heard,d)
    report['model']=a.model
    report['asr_words']=heard
    report['unmatched_words']=[x for x in report['words'] if x['start'] is None]
    report['source_sha256']=meta['sha256_input'];report['method']='faster-whisper ASR token matching, no fabricated timing'
    (a.output/'alignment.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
