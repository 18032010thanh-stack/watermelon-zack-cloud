import json,pathlib,hashlib
base=pathlib.Path(__file__).resolve().parent
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
edges=[0,35,80,135,190,245,300,360,420,480]
cast=dict(hero=('hero','principal','Minh'),old=('leader','teacher','Ông bán đồ cũ'),kid=('pupil_blond','ben','Tí'),friend=('pupil_greencap','pizza_guy','Lan'),keeper=('shopkeeper','principal','Chủ tiệm'),teacher=('teacher','mom','Cô giáo'),next=('pupil_denim','kai','Khách mới'))
stages=dict(road=('street','hero kid','van ball watch'),market=('street','hero old','table case coin watch'),empty=('street','hero','watch'),street=('street','hero','clock coin watch'),shop=('grocery','keeper hero','tickets coin watch'),hall=('corridor','hero friend','coin backpack watch'),relic=('street','old next','case shards'),**{'class':('classroom','hero friend','cup book water')})
shots=[];lines=[];fx=[];start=0
for row in (base/'edit.txt').read_text().splitlines():
 if row.startswith('#'):continue
 h,v,s=row.split('|');end,stage,cam,act=h.split(' ',3);end=int(end)
 assert end>start
 loc,actors,props=stages[stage]
 if stage=='class' and start<420:props+=' watch'
 if 120<=start<135:props+=' coin'
 if 135<=start<155:actors+=' teacher'
 if stage=='relic' and start<467:actors='old'
 if 35<=start<61:props=props.replace(' watch','')
 if 420<=start<444:props+=' cloth'
 i='RC%03d'%(len(shots)+1)
 def cues(txt,delimiter,kind):
    out=[]
    for cue in txt.strip().split(delimiter) if txt.strip() else []:
      who,detail=cue.split('@');at,_,body=detail.partition(':')
      frame=start*30+round(float(at)*30)
      assert frame<end*30
      if kind=='voice':assert who in cast or who=='echo'
      out.append(dict(shot=i,frame=frame,id=who,text=body,limit=end*30))
    for a,b in zip(out,out[1:]):a['limit']=b['frame']
    return out
 voice=cues(v,';','voice');sounds=cues(s,',','sfx');lines+=voice;fx+=sounds
 shots.append(dict(id=i,beat=sum(start>=e for e in edges),start=start*30,end=end*30,stage=stage,set=loc,cast=actors.split(),props=props.split(),action=act,camera=cam,look='dusk' if stage=='relic' else 'interior' if loc!='street' else 'sun',dialogue=voice,sfx=sounds,dependency=['r01_newspaper','ep01_gravity','author','rewind'],state='planned'))
 start=end
assert start==480 and set(edges)<=set([0]+[x['end']//30 for x in shots])
if __name__=='__main__':
 write(base/'SHOT_MANIFEST.json',shots);write(base/'audio_cues.json',dict(voice=lines,sfx=fx))
 print(len(shots),len(lines),len(fx))
 print([(x['id'],x['start']//30,x['camera']) for x in shots if x['camera'] in ['watch','cup','wide','tickets','case','pair']])
