"""Sequential world-space IK continuity pass; no reference-image rendering."""
import math,json,argparse,numpy as np
from pathlib import Path
H=218.;V=lambda x:np.asarray(x,dtype=float)
G=json.loads((Path(__file__).parent/'gait_data.json').read_text())
def lengths(i):
 g=G[i];t,u,f,l,s=g['lengths'];head=sorted(math.hypot(k[0],k[1]) for k in g['keys'])[len(g['keys'])//2];return [t,head,u,f,u,f,l,s,l,s]
L=[lengths(i) for i in range(4)]
def clamp(x,a,b):return max(a,min(b,x))
def da(a,b):return (b-a+180)%360-180
def angle(v):return math.degrees(math.atan2(v[1],v[0]))
def vec(a,l):a=math.radians(a);return V([math.cos(a)*l,math.sin(a)*l])
def angles(p):return [angle(b-a) for a,b in p]
def make(i,a):
 l=L[i];r=V([0,0]);s=vec(a[0],l[0]);hd=s+vec(a[1],l[1]);en=s+vec(a[2],l[2]);wn=en+vec(a[3],l[3]);ef=s+vec(a[4],l[4]);wf=ef+vec(a[5],l[5]);kn=vec(a[6],l[6]);an=kn+vec(a[7],l[7]);kf=vec(a[8],l[8]);af=kf+vec(a[9],l[9]);return np.array([[r,s],[s,hd],[s,en],[en,wn],[s,ef],[ef,wf],[r,kn],[kn,an],[r,kf],[kf,af]])
def ik(a,b,l1,l2,prefer):
 d=float(np.linalg.norm(b-a));u=(b-a)/d if d>1e-7 else V([0,-1]);dd=clamp(d,abs(l1-l2)+.015,l1+l2-.015);q=(l1*l1-l2*l2+dd*dd)/(2*dd);v=math.sqrt(max(0,l1*l1-q*q));c=a+u*q;k=V([-u[1],u[0]])*v;k1=c+k;k2=c-k
 return (k1 if np.linalg.norm(k1-prefer)<=np.linalg.norm(k2-prefer) else k2),a+u*dd
def floor(x):return 8. if 7.5*H+7<=x<10.3*H-7 else 0.
def limit(a,b,v):
 d=b-a;l=np.linalg.norm(d);return b if l<=v else a+d*v/l
def condition(rows,i):
 prev=None;anchors={};new=[];crawl_start=None
 for r in rows:
  p0=np.array(r['p']);x=r['x'];h0=r['h'];a0=angles(p0);contacts=[dict(c) for c in r['contacts']]
  if i==3 and r['mode']=='crawl':
   if crawl_start is None:crawl_start=x
   u=max(0,(x-crawl_start)/96);k=math.floor(u);f=u-k;anchor=crawl_start+k*96+82
   target=[anchor,4.25] if f<.60 else [anchor+96*((f-.60)/.40)**2*(3-2*(f-.60)/.40),4.25+16*math.sin(math.pi*(f-.60)/.40)]
   w=clamp((r['n']/60-23.7)/.48,0,1);w=w*w*(3-2*w)
   contacts=[c for c in contacts if c['kind']!='hand']+[{'kind':'hand','limb':2,'weight':w,'target':target,'error':0}]
  feet=[c for c in contacts if c['kind']=='foot']
  if prev is None:prev=(p0,h0,x,a0)
  pp,hp,xp,ap=prev;world=pp[:,1]+[xp,hp];a=[old+clamp(da(old,v),-d,d) for old,v,d in zip(ap,a0,[8,12,17,22,17,22,15,18,15,18])];h=clamp(h0,hp-7,hp+7)
  wants={c['limb'] for c in feet};targets={}
  for k in wants:
   j=7+2*k;g=floor(world[j,0])+4.25
   if k in anchors:anchor=anchors[k]
   elif abs(world[j,1]-g)<=18:anchor=V([world[j,0],g])
   else:continue
   if abs(anchor[0]-x)>L[i][j-1]+L[i][j]-7:continue
   if np.linalg.norm(anchor-V([x,hp]))>L[i][j-1]+L[i][j]+8:continue
   targets[k]=anchor
  anchors=targets.copy()
  maxh=min([a[1]+math.sqrt(max(0,(L[i][6]+L[i][7]-.05)**2-(a[0]-x)**2)) for a in targets.values()] or [h+70]);h=min(h,maxh)
  pregrips=[c for c in contacts if c['kind']=='hand' and c['weight']>.03]
  if pregrips:
   goal=[(c['limb'],V(c['target']) if c['weight']>=.95 else limit(world[c['limb']+1],V(c['target']),24.)) for c in pregrips]
   hs=sorted(set([h,min(h0,maxh),*([min(maxh,hp+j) for j in (-9,-6,-3,0,3,6,9)])]));angs=sorted(set([a[0],a0[0],*[ap[0]+d for d in range(-180,181,4)]]))
   HH,AA=np.meshgrid(hs,angs,indexing='ij');AA=AA.ravel();HH=HH.ravel();ar=np.radians(AA);sh=np.stack([x+np.cos(ar)*L[i][0],HH+np.sin(ar)*L[i][0]],axis=1);cost=(HH-h)**2*.4+((AA-a[0]+180)%360-180)**2*.09+((AA-ap[0]+180)%360-180)**2*.2
   for j,b in goal:
    dif=b-sh;dd=np.linalg.norm(dif,axis=1);u=dif/np.maximum(dd[:,None],1e-8);dc=np.clip(dd,abs(L[i][j]-L[i][j+1])+.015,L[i][j]+L[i][j+1]-.015);q=(L[i][j]**2-L[i][j+1]**2+dc**2)/(2*dc);v=np.sqrt(np.maximum(0,L[i][j]**2-q*q));c=sh+u*q[:,None];k=np.stack([-u[:,1],u[:,0]],axis=1)*v[:,None];ed=np.minimum(np.sum((c+k-world[j])**2,axis=1),np.sum((c-k-world[j])**2,axis=1));err=np.maximum(0,dd-(L[i][j]+L[i][j+1]-.06))**2+np.maximum(0,abs(L[i][j]-L[i][j+1])+.06-dd)**2;cost+=err*2000+ed*1.5
   k=int(np.argmin(cost));h,a[0]=float(HH[k]),float(AA[k])
  p=make(i,a);origin=V([x,h]);cc=[]
  for k in range(2):
   j=7+2*k
   if k in targets:target=targets[k]
   else:
    target=limit(world[j],p[j,1]+origin,24.);target[1]=max(target[1],floor(target[0])+4.25)
   kn,an=ik(V([0,0]),target-origin,L[i][j-1],L[i][j],world[j-1]-origin);p[j-1]=[V([0,0]),kn];p[j]=[kn,an]
   if k in targets:cc.append({'kind':'foot','limb':k,'target':target.tolist(),'error':float(np.linalg.norm(an+origin-target))})
  goalmap={c['limb']:c for c in contacts if c['kind']=='hand'};sh=p[0,1]
  for j in (2,4):
   c=goalmap.get(j)
   if c and c['weight']>=.95:target=V(c['target'])
   elif c:target=limit(world[j+1],V(c['target']),24.)
   else:target=limit(world[j+1],p[j+1,1]+origin,26.)
   el,wr=ik(sh,target-origin,L[i][j],L[i][j+1],world[j]-origin);p[j]=[sh,el];p[j+1]=[el,wr]
   if c:
    d=dict(c);d['error']=float(np.linalg.norm(wr+origin-V(c['target'])));cc.append(d)
  r=dict(r,p=p.tolist(),h=float(h),contacts=cc);new.append(r);prev=(p,h,x,angles(p))
 return new
def world(rows):
 p=np.array([a['p'] for a in rows]);p[:,:,:,0]+=np.array([a['x'] for a in rows])[:,None,None];p[:,:,:,1]+=np.array([a['h'] for a in rows])[:,None,None];return p
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--motion-dir',required=True);args=ap.parse_args();d=Path(args.motion_dir);src=json.loads((d/'motion.json').read_text());events=[e for e in json.loads((d/'events.json').read_text()) if e['event']!='foot_plant'];qa=json.loads((d/'motion_qa.json').read_text());out=[];results=[]
 for i,rows in enumerate(src):
  r=condition(rows,i);out.append(r);p=world(r);raw=np.linalg.norm(np.diff(world(rows)[:,:,1,:],axis=0),axis=2).max(1);q=np.linalg.norm(np.diff(p[:,:,1,:],axis=0),axis=2).max(1)
  errs=[c['error'] for a in r for c in a['contacts'] if c['kind']=='hand' and c['weight']>=.95];fe=[c['error'] for a in r for c in a['contacts'] if c['kind']=='foot'];be=float(np.abs(np.linalg.norm(p[:,:,1,:]-p[:,:,0,:],axis=2)-np.array(L[i])[None,:]).max())
  below=int(np.sum(np.min(p[:,[7,9],1,1],axis=1)<-2))
  z={'actor':i,'raw_max_joint_step':float(raw.max()),'conditioned_max_joint_step':float(q.max()),'p95':float(np.percentile(q,95)),'worst_frame':int(q.argmax()+1),'hand_samples':len(errs),'hand_max':max(errs or [0]),'foot_samples':len(fe),'foot_max':max(fe or [0]),'bone_max':be,'below_floor_frames':below};results.append(z)
  assert np.isfinite(p).all() and max(errs or [0])<=5 and max(fe or [0])<=1 and be<.05 and below==0 and q.max()<40,z
  prev={}
  for a in r:
   current={c['limb']:c['target'] for c in a['contacts'] if c['kind']=='foot'}
   for k,v in current.items():
    if prev.get(k)!=v:events.append({'frame':a['n'],'t':a['n']/60,'actor':i,'event':'foot_plant','world_x':a['x'],'detail':k})
   prev=current
 events.sort(key=lambda v:(v['frame'],v['actor'],v['event']))
 qa['continuity']=results;qa['event_counts']={k:sum(e['event']==k for e in events) for k in sorted({e['event'] for e in events})}
 (d/'motion.json').write_text(json.dumps(out,separators=(',',':')));(d/'events.json').write_text(json.dumps(events,separators=(',',':')));(d/'motion_qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(results,indent=2))
if __name__=='__main__':main()
