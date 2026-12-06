"""Replacement for absent captions.py: three uppercase words, actual ASR timing."""
import json, math, sys
from pathlib import Path

def cues(doc):
    rows=[]
    last=0.0
    for seg in doc['segments']:
        for w in seg['words']:
            s,e=float(w['s']),float(w['e']); t=w['w'].strip()
            if not t or not all(map(math.isfinite,(s,e))) or not (last<=s<e):
                raise ValueError('Invalid word timing or empty word')
            rows.append((s,e,t));last=e
    if not rows:raise ValueError('No words')
    return [(round(rows[i][0]*1000),round(rows[min(i+2,len(rows)-1)][1]*1000),' '.join(r[2].upper() for r in rows[i:i+3])) for i in range(0,len(rows),3)]

def stamp(ms):
    s,m=divmod(ms,1000);h,s=divmod(s,3600);m0,s=divmod(s,60)
    return f'{h:02}:{m0:02}:{s:02},{m:03}'

def srt(doc):
    out=[]
    for i,(a,b,t) in enumerate(cues(doc),1):
        if a>=b or '\n' in t or '\r' in t:raise ValueError('Invalid cue')
        out.append(f'{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n')
    return '\n'.join(out)

if __name__=='__main__':
    source,target=map(Path,sys.argv[1:]);target.write_text(srt(json.loads(source.read_text())),encoding='utf-8')
