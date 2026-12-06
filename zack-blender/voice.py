"""User-approved Edge TTS substitution; retain original word timing and QA."""
import argparse, hashlib, json, math, os, re, subprocess, sys, wave
from pathlib import Path
MODEL='edge-tts'
VOICE='en-US-GuyNeural'
def tokens(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z0-9]+)?",text.lower().replace('’',"'"))
def trim_start(expected, rows):
    observed=[(t,i) for i,(_,_,w) in enumerate(rows) for t in tokens(w)]
    actual=[t for t,i in observed]
    matches=[j for j in range(len(actual)-len(expected)+1) if actual[j:j+len(expected)]==expected]
    if len(matches)!=1 or matches[0]+len(expected)!=len(actual):
        raise ValueError('Narration mismatch or ambiguous start; review raw audio')
    return rows[observed[matches[0]][1]][0]
def timing(expected, rows, duration, anchors):
    actual=[t for _,_,w in rows for t in tokens(w)]
    if actual!=expected:raise ValueError('Final narration mismatch')
    last=0
    for start,end,_ in rows:
        if not (math.isfinite(start) and math.isfinite(end) and last<=start<end<=duration+1e-6):
            raise ValueError('Invalid word timestamps')
        last=end
    starts=[a for a,b,w in rows for _ in tokens(w)]
    if not anchors or anchors[0]!=0 or sorted(set(anchors))!=anchors or anchors[-1]>=len(expected):raise ValueError('Invalid cut anchors')
    cuts=[0]+[math.floor(starts[i]*30) for i in anchors[1:]]+[math.ceil(duration*30)]
    if any(a>=b for a,b in zip(cuts,cuts[1:])):raise ValueError('Invalid shot frame range')
    return {'fps':30,'duration':duration,'frame_count':cuts[-1],'shots':[{'id':f'S{i+1:02}','word_index':n,'anchor':expected[n],'frame_start':cuts[i]+1,'frame_end':cuts[i+1]} for i,n in enumerate(anchors)]}
def generate(script, path):
    subprocess.run([sys.executable, '-m', 'edge_tts', '--voice', VOICE, '--rate=+10%', '--text', script, '--write-media', str(path)], check=True, timeout=180)
    if not path.is_file() or path.stat().st_size < 1000:
        raise ValueError('Missing or empty synthesized audio')
def transcribe(model,path):
    segs,_=model.transcribe(str(path),language='en',word_timestamps=True,condition_on_previous_text=False)
    return [[float(w.start),float(w.end),w.word.strip()] for s in segs for w in (s.words or [])]
def ffmpeg(src,dst,offset=0):
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-ss',str(offset),'-i',str(src),'-ac','1','-ar','16000','-c:a','pcm_s16le',str(dst)],check=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--episode');p.add_argument('--out',type=Path);a=p.parse_args()
    if a.self_test:
        rows=[[0,.1,'style'],[.2,.3,'Hello'],[.3,.4,'world!']]
        assert trim_start(['hello','world'],rows)==.2
        assert timing(['hello','world'],rows[1:],.4,[0,1])['frame_count']==12
        for fn in (lambda:trim_start(['wrong'],rows),lambda:timing(['hello'],rows,.4,[0]),lambda:timing(['hello','world'],rows[1:],.4,[1])):
            try:fn()
            except ValueError:pass
            else:raise AssertionError('Bad data accepted')
        for episode in ('01','02'):
            folder=Path(__file__).resolve().parent/'projects'/episode
            script=(folder/'script.txt').read_text()
            plan=json.loads((folder/'anchors.json').read_text())
            assert all(tokens(script)[i]==w for i,w in plan['anchors'])
            assert len(tokens(script))==plan['word_count']
        print('Voice adapter self-test PASS (no network calls)');return
    if a.episode not in ('01','02') or not a.out:raise ValueError('Episode/output required')
    from faster_whisper import WhisperModel
    folder=Path(__file__).resolve().parent/'projects'/a.episode
    script=(folder/'script.txt').read_text();expected=tokens(script)
    plan=json.loads((folder/'anchors.json').read_text());anchors=[i for i,w in plan['anchors']]
    assert all(expected[i]==w for i,w in plan['anchors'])
    a.out.mkdir(parents=True,exist_ok=False)
    raw=a.out/'raw.mp3';candidate=a.out/'candidate.wav';final=a.out/'vo.wav'
    generate(script,raw)
    ffmpeg(raw,candidate)
    model=WhisperModel('small.en',device='cpu',compute_type='int8')
    rows=transcribe(model,candidate)
    (a.out/'raw_words.json').write_text(json.dumps(rows))
    start=trim_start(expected,rows)
    ffmpeg(candidate,final,max(0,start-.03))
    clean=transcribe(model,final)
    with wave.open(str(final),'rb') as f: duration=f.getnframes()/f.getframerate()
    result=timing(expected,clean,duration,anchors)
    (a.out/'words.json').write_text(json.dumps(clean,indent=2))
    (a.out/'transcript.json').write_text(json.dumps({'segments':[{'words':[{'w':w,'s':s,'e':e} for s,e,w in clean]}]},indent=2))
    (a.out/'shot_timing.json').write_text(json.dumps(result,indent=2))
    (a.out/'manifest.json').write_text(json.dumps({'status':'TRANSCRIPT_MATCH_AUDIO_LISTENING_PENDING','model':MODEL,'voice':VOICE,'script_sha256':hashlib.sha256(script.encode()).hexdigest(),'voice_sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'episode':a.episode,'commit':os.environ.get('GITHUB_SHA')},indent=2))
    print('Exact transcript match; audio listening and shot review pending')
if __name__=='__main__':main()
