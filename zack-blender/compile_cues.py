"""Compile actual voice-locked cues. Does not claim Blender animation or visual approval."""
import hashlib, json, math, sys, wave
from pathlib import Path
from bisect import bisect_right
from captions import srt
from voice import tokens, timing
VIEWS={
'01': [('kid_eyes',55,2.8),('kid_fridge',35,4),('kid_fridge',35,4),('kid_ear',55,2.8),('kid_eyes',60,2.8),('pair',24,5.6),('kid_fridge',50,4),('pair',35,4),('spoon_table',45,4),('mom_eyes',55,2.8),('kid_table',30,4),('mom_chair',35,4),('knuckle_table',50,4),('mom_eyes',55,2.8)],
'02': [('chair',35,4),('kid_eyes',55,2.8),('kid_eyes',50,2.8),('chair',35,4),('rug',40,4),('mom_grip',35,4),('chair_feet',50,4),('pair',24,4),('kid_grip',45,4),('chair_mom',35,4),('mom_eyes',55,2.8),('pair',24,4)]}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text())
def ease(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)
def partition(t,n):
    require(t['fps']==30 and len(t['shots'])==n,'Shot count/fps mismatch')
    last=0;ends=[]
    for i,s in enumerate(t['shots'],1):
        a,b=s['frame_start'],s['frame_end']
        require(type(a)==type(b)==int and a==last+1 and b>=a and s['id']==f'S{i:02}','Invalid shot partition')
        last=b;ends.append(b)
    require(last==t['frame_count'],'Incomplete frame coverage')
    return ends
def compile_cues(ep,t):
    ends=partition(t,len(VIEWS[ep]))
    def span(j):return (1 if j==1 else ends[j-2]+1,ends[j-1])
    def ramp(f,a,b):return ease((f-a)/max(1,b-a))
    def progress(f,j,k=None,l=0.,r=1.):
        a,b=span(j)[0],span(k or j)[1]
        return ramp(f,a+(b-a)*l,a+(b-a)*r)
    def face(f,keys):
        prev=keys[0][1]
        for j,name in keys[1:]:
            start=span(j)[0]
            if f<start:return [prev,prev,0.]
            if f<start+8:return [prev,name,ramp(f,start,start+8)]
            prev=name
        return [prev,prev,0.]
    impacts=[]
    if ep=='01':
        for j,source in [(1,'hidden_spoon'),(5,'hidden_spoon'),(9,'visible_spoon'),(13,'kid_knuckle')]:
            a,b=span(j);require(b-a>=10,f'S{j:02} too short for knocks')
            gap=min(6,(b-a-4)//2)
            impacts.extend({'frame':a+2+k*gap,'shot':j,'source':source} for k in range(3))
    frames=[]
    for f in range(1,ends[-1]+1):
        j=bisect_right(ends,f-1)+1
        row={'frame':f,'shot':j,'view':VIEWS[ep][j-1],'push':progress(f,j)}
        if ep=='01':
            row.update(kid_approach=progress(f,3),kid_crawl=progress(f,11),mom_sit=progress(f,12),spoon_release=progress(f,10),impacts=[x for x in impacts if x['frame']==f],
                mom_face=face(f,[(1,'neutral'),(8,'happy'),(10,'laugh'),(12,'neutral'),(14,'shock')]),kid_face=face(f,[(1,'shock'),(2,'panic'),(4,'neutral'),(5,'shock'),(7,'panic'),(9,'happy'),(11,'happy'),(14,'laugh')]))
        else:
            d=.10*progress(f,1,r=.35)+.12*progress(f,4,l=.1,r=.75)+.04*progress(f,7,l=.1,r=.55)-.26*progress(f,9,l=.35)
            row.update(travel_m=d,kid_approach=progress(f,5,8),mom_reposition=progress(f,8),mom_retreat=progress(f,11),
                mom_grip=1-progress(f,7,l=.55),kid_grip=progress(f,9,r=.30)*(1-progress(f,10,l=.65)),
                mom_face=face(f,[(1,'neutral'),(6,'happy'),(11,'shock'),(12,'relieved')]),kid_face=face(f,[(1,'shock'),(3,'panic'),(5,'neutral'),(9,'happy'),(12,'laugh')]))
        frames.append(row)
    return {'status':'CUES_ONLY_NOT_BAKED','fps':30,'frame_count':ends[-1],'impacts':impacts,'frames':frames}
def main(ep,base,voice,out):
    folder=Path(__file__).parent/'projects'/ep
    script=(folder/'script.txt').read_text();plan=read(folder/'anchors.json')
    bm=read(base/'manifest.json')
    require(bm['stage']=='baseline' and bm['source_sha256']=='745c1954569c7021ddc9306c434ed2759809e0bf65d917c431389dc761fba05f','Baseline source mismatch')
    for name in ['geometry.json','kitchen.png','pack.log']:
        require(sha(base/name)==bm['files'][name],'Baseline artifact hash mismatch: '+name)
    vm=read(voice/'manifest.json')
    require(vm['episode']==ep and vm['script_sha256']==hashlib.sha256(script.encode()).hexdigest(),'Voice script mismatch')
    require(vm['voice_sha256']==sha(voice/'vo.wav'),'Voice hash mismatch')
    with wave.open(str(voice/'vo.wav'),'rb') as w:
        require(w.getframerate()==16000 and w.getnchannels()==1,'Unexpected audio format')
        duration=w.getnframes()/w.getframerate()
    expected=tokens(script);anchors=[i for i,w in plan['anchors']]
    require(all(expected[i]==w for i,w in plan['anchors']),'Anchor mismatch')
    rows=read(voice/'words.json')
    actual=timing(expected,rows,duration,anchors)
    require(actual==read(voice/'shot_timing.json'),'Timeline recomputation mismatch')
    transcript=read(voice/'transcript.json')
    require([[w['s'],w['e'],w['w']] for s in transcript['segments'] for w in s['words']]==rows,'Transcript mismatch')
    cue=compile_cues(ep,actual)
    out.mkdir(parents=True,exist_ok=True)
    (out/'cues.json').write_text(json.dumps(cue,separators=(',',':')))
    (out/'captions.srt').write_text(srt(transcript))
    (out/'shot_timing.json').write_text(json.dumps(actual,indent=2))
    (out/'status.json').write_text(json.dumps({'episode':ep,'status':'REAL_INPUT_CUES_PASS_BAKE_PENDING','duration':duration,'shots':len(actual['shots']),'frames':actual['frame_count'],'voice_sha256':vm['voice_sha256'],'geometry_sha256':sha(base/'geometry.json'),'baseline_run':bm['run_id'],'visual_approved':False},indent=2))
    print((out/'status.json').read_text())
def self_test():
    for ep,n in [('01',14),('02',12)]:
        t={'fps':30,'frame_count':30*n,'shots':[{'id':f'S{i+1:02}','frame_start':30*i+1,'frame_end':30*(i+1)} for i in range(n)]}
        c=compile_cues(ep,t)
        assert len(c['frames'])==30*n and c['frames'][-1]['shot']==n
        if ep=='01':assert len(c['impacts'])==12
        else:assert abs(c['frames'][-1]['travel_m'])<1e-9 and c['frames'][-1]['mom_retreat']==1
        t['shots'][0]['frame_start']=2
        try:compile_cues(ep,t)
        except ValueError:pass
        else:raise AssertionError('Invalid partition accepted')
    print('Cue compiler self-test PASS (synthetic timing only)')
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:self_test()
    else:main(sys.argv[1],*map(Path,sys.argv[2:]))
