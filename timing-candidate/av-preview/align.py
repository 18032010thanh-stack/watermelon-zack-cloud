"""Stage-align the already synthesized, approved-by-test V3 audio.
No time stretching, re-synthesis, guessed word timestamps or visual retiming.
"""
import json, pathlib, sys, wave
src=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
report=json.loads((src/'timing-report.json').read_text())
tl=json.loads((src/'timeline.json').read_text())
assert report['pass'] is True and tl['exactWordTimes'] is True
assert len(report['slots'])==len(tl['lines']) and tl['fps']==30
with wave.open(str(src/'sound/mix.wav'),'rb') as f:
    params=f.getparams(); pcm=f.readframes(f.getnframes())
assert params.nchannels==1 and params.sampwidth==2 and params.framerate==48000
rate=params.framerate
sample=lambda t:round(t*rate)
total=sample(report['videoSeconds'])
assert len(pcm)==2*sample(tl['total'])
aligned=bytearray(total*2); shifts={}; lines=[]; last=0
for i,(slot,line) in enumerate(zip(report['slots'],tl['lines'])):
    assert slot['pass'] and slot['line']==line['i']==i
    start=sample(slot['slotStart']); end=sample(slot['slotEnd'])
    old0=sample(line['t0']); old1=sample(line['t1']); speech_end=sample(line['speechEnd'])
    assert start>=last and 0<=old0<=speech_end<=old1<=len(pcm)//2 and end<=total
    count=min(old1-old0,end-start)
    assert count>=speech_end-old0, 'Would truncate actual speech'
    aligned[2*start:2*(start+count)]=pcm[2*old0:2*(old0+count)]
    shift=(start-old0)/rate; shifts[i]=shift
    lines.append(dict(i=i,t0=start/rate,speechEnd=(start+speech_end-old0)/rate,t1=end/rate))
    last=end
with wave.open(str(out/'aligned.wav'),'wb') as f:
    f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(aligned)
words=[]
for word,a,b,i in tl['words']:
    shift=shifts[i];a+=shift;b+=shift
    assert lines[i]['t0']-.002<=a<=b<=lines[i]['speechEnd']+.002
    words.append([word,round(a,4),round(b,4),i])
# Generate small caption phrases within one line only, from real word boundaries.
captions=[]
for i in range(len(lines)):
    row=[w for w in words if w[3]==i]; group=[]
    for w in row:
        if group and (len(group)>=5 or len(' '.join(x[0] for x in group+[w]))>36 or w[1]-group[-1][2]>.35):
            captions.append([' '.join(x[0] for x in group),group[0][1],group[-1][2]]);group=[]
        group.append(w)
    if group:captions.append([' '.join(x[0] for x in group),group[0][1],group[-1][2]])
def stamp(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
(out/'captions.srt').write_text('\n\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}' for i,(text,a,b) in enumerate(captions,1))+'\n',encoding='utf-8')
result={**tl,'total':total/rate,'lines':lines,'words':words,'captions':captions,
        'mode':'REAL_TTS_STAGE_ALIGNED_PREVIEW','sourceAudioSeconds':tl['total'],
        'sourceLufs':tl.get('lufs'),'sourcePeak':tl.get('peak')}
result.pop('lufs',None);result.pop('peak',None)
(out/'aligned-timeline.json').write_text(json.dumps(result,indent=2)+'\n')
(out/'alignment-report.json').write_text(json.dumps({'pass':True,'episode':report['episode'],'sourceAudioSeconds':tl['total'],'outputSeconds':total/rate,'lineCount':len(lines),'wordCount':len(words),'captionCount':len(captions),'slots':report['slots'],'note':'PCM copied without time stretch. Final AAC loudness to be measured. Visual/audio listening review pending.'},indent=2)+'\n')
print('ALIGNED',report['episode'],total/rate,len(lines),'lines',len(words),'words')
