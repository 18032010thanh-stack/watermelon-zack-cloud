"""Bind verified ASR timestamps to an existing shot plan, never invent timestamps."""
import argparse, copy, hashlib, json, pathlib

def bind(source, alignment, groups, visual):
    digest=hashlib.sha256(source).hexdigest()
    if alignment.get('source_sha256')!=digest: raise ValueError('source hash mismatch')
    lines=[x.strip() for x in source.decode('utf-8-sig').splitlines() if x.strip()]
    timing={x['line']:x for x in alignment['lines']}
    if len(timing)!=len(alignment['lines']) or set(timing)!=set(range(1,len(lines)+1)): raise ValueError('line coverage mismatch')
    expected=[(i,w) for i,s in enumerate(lines,1) for w in s.split()]
    if [(x['line'],x['word']) for x in alignment['words']]!=expected: raise ValueError('word sequence mismatch')
    def index(s): return int(s.rsplit('-',1)[-1])
    if sorted(index(x['line_id']) for x in visual)!=list(range(1,len(lines)+1)): raise ValueError('visual coverage mismatch')
    if sorted(index(x['line_id']) for g in groups for x in g['visual_coverage'])!=list(range(1,len(lines)+1)): raise ValueError('shot coverage mismatch')
    duration=alignment['duration_s']; valid={}
    prev=0.0
    for i in range(1,len(lines)+1):
        t=timing[i]; ws=[w for w in alignment['words'] if w['line']==i]
        a,b=t['start'],t['end']
        ok=bool(ws) and t['status'] in ('ASR_MATCHED_NEEDS_AUDIO_QA','PROVIDER_MATCHED_NEEDS_AUDIO_QA') and all(w['start'] is not None and w['end'] is not None and 0<=w['start']<=w['end']<=duration+.1 for w in ws)
        ok=ok and a is not None and b is not None and 0<=a<=b<=duration+.1 and a>=prev-.03 and abs(a-ws[0]['start'])<1e-6 and abs(b-ws[-1]['end'])<1e-6
        ok=ok and all(x['end']<=y['start']+.03 for x,y in zip(ws,ws[1:]))
        valid[i]=(a,b) if ok else (None,None)
        if ok:prev=b
    def row(x):
        y=copy.deepcopy(x);i=index(y['line_id']);a,b=valid[i]
        if 'narration' in y and y['narration']!=lines[i-1]:raise ValueError('visual narration mismatch')
        y.update(tts_start_s=a,tts_end_s=b,timing_status=timing[i]['status'] if a is not None else 'HOLD_ALIGNMENT')
        return y
    vg=[row(x) for x in visual];gg=[]
    for g in groups:
        g=copy.deepcopy(g);g['visual_coverage']=[row(x) for x in g['visual_coverage']]
        ids=[index(x['line_id']) for x in g['visual_coverage']]
        if ids!=list(range(g['source_lines'][0],g['source_lines'][1]+1)):raise ValueError('group range mismatch')
        complete=all(valid[i][0] is not None for i in ids)
        g.update(tts_start_s=valid[ids[0]][0] if complete else None,tts_end_s=valid[ids[-1]][1] if complete else None,timing_status=alignment['status'] if complete else 'HOLD_ALIGNMENT')
        gg.append(g)
    return {'source_sha256':digest,'duration_s':duration,'matched_lines':sum(a is not None for a,b in valid.values()),'total_lines':len(lines),'status':'HOLD_AUDIO_VISUAL_QA','visual':vg,'groups':gg}

def main():
    p=argparse.ArgumentParser();p.add_argument('episode',type=pathlib.Path);p.add_argument('alignment',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    read=lambda f:json.loads(f.read_text(encoding='utf-8-sig'))
    out=bind((a.episode/'narration.txt').read_bytes(),read(a.alignment),read(a.episode/'shot_groups.json'),read(a.episode/'sentence_visual_map.json'))
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
