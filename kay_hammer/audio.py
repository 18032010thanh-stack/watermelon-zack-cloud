"""Original procedural industrial soundtrack; no external samples or reference audio."""
import math, random, wave, struct, re, ast
from pathlib import Path
from array import array
from math import sin, pi, exp
SR=48000; DUR=41.8; N=round(SR*DUR)
ROOT=Path(__file__).resolve().parent
# Parse source timing, without importing bpy or duplicating event schedules.
tree=ast.parse((ROOT/'render.py').read_text())
vals={}
for n in tree.body:
    if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('PRESS','PATHS','FIN'):
        vals[n.targets[0].id]=ast.literal_eval(n.value)
PRESS=vals['PRESS']; PATHS=vals['PATHS']; FIN=vals['FIN']
L=array('f',[0.])*N;R=array('f',[0.])*N
rng=random.Random(7319)
def event(t,d,vol,pan,fn):
    a=max(0,round(t*SR));b=min(N,a+round(d*SR));pl=math.sqrt((1-pan)/2);pr=math.sqrt((1+pan)/2)
    for k in range(a,b):
        u=(k-a)/SR;s=vol*fn(u)
        L[k]+=s*pl;R[k]+=s*pr
def slam(t,vol,pan):
    event(t,.54,vol,pan,lambda u: (sin(2*pi*(65*u-28*u*u))*.7+sin(2*pi*122*u)*.17+(rng.random()*2-1)*.31)*exp(-u*12)*min(u*160,1))
    event(t+.006,.22,vol*.26,pan,lambda u:(sin(2*pi*541*u)+sin(2*pi*881*u)*.38)*exp(-u*29)*min(u*220,1))
def beep(t,hz,vol=.055,pan=0):
    event(t,.105,vol,pan,lambda u:sin(2*pi*hz*u)*min(1,u*160)*exp(-u*19))
def step(t,pan,vol=.035):
    event(t,.095,vol,pan,lambda u:((rng.random()*2-1)*.48+sin(2*pi*118*u)*.52)*exp(-u*45)*min(u*350,1))
# restrained original pulse, with increasing subdivisions in the last act
for beat in range(84):
    t=beat*.5
    if t>=DUR:break
    v=.06 if t<28 else .095
    event(t,.33,v,0,lambda u:sin(2*pi*(51*u-18*u*u))*exp(-u*13)*min(u*160,1))
    if beat%2==1 or t>29:
        event(t+.25,.08,.027,.18,lambda u:(rng.random()*2-1)*exp(-u*60)*min(u*400,1))
    if beat%4==0:
        for h,amp in [(55,.019),(82.41,.012),(110,.008)]:
            event(t,1.9,amp,0,lambda u,h=h:sin(2*pi*h*u)*min(u*8,1)*exp(-u*1.6))
# Combine simultaneous lane impacts rather than clipping four identical transients.
events={}
for i,keys in enumerate(PRESS):
    for (t,h) in keys:
        if h==2 and t<FIN[i]:
            k=round(t*20)/20;events.setdefault(k,[]).append(i)
for t,idx in sorted(events.items()):
    slam(t,.17+min(.13,(len(idx)-1)*.044),sum([-.58,-.2,.2,.58][i] for i in idx)/len(idx))
for i,path in enumerate(PATHS):
    pan=[-.55,-.18,.18,.55][i]
    for (a,x),(b,y) in zip(path,path[1:]):
        dist=abs(y-x)
        if dist<20:continue
        count=max(1,round(dist/(52 if dist/(b-a)>120 else 42)))
        for j in range(count):
            # Step density varies with speed and duration of actual movement interval.
            t=a+(b-a)*(j+.5)/count
            if t<FIN[i]:step(t,pan,.028 if dist/(b-a)<120 else .044)
for t in [5.3,8.7,12.2,15.55,19.45,25.55]:beep(t,740,.032)
for t in FIN[1:]:beep(t,659,.06);beep(t+.12,880,.058)
for t in [9.22,14.5,15.0]:
    event(t,.32,.07,-.35,lambda u:(sin(2*pi*(940*u-800*u*u))+.4*(rng.random()*2-1))*exp(-u*13)*min(u*110,1))
event(28.6,.38,.13,-.3,lambda u:sin(2*pi*(100*u+600*u*u))*exp(-u*4)*min(u*100,1))
beep(28.98,330,.085);beep(29.12,660,.085)
for t,h in [(38.6,110),(38.8,164.81),(39.0,220)]:
    event(t,1.8,.037,0,lambda u,h=h:sin(2*pi*h*u)*min(u*15,1)*exp(-u*2))
out=Path('output/hammer_original.wav');out.parent.mkdir(parents=True,exist_ok=True)
peak=max(max(abs(x) for x in L),max(abs(x) for x in R),.001);gain=min(1.6,.83/peak)
with wave.open(str(out),'wb') as f:
    f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR)
    chunk=array('h')
    for k,(l,r) in enumerate(zip(L,R)):
        fade=min(1,k/(SR*.05),(N-k)/(SR*.35))
        chunk.extend([round(max(-1,min(1,l*gain*fade))*32767),round(max(-1,min(1,r*gain*fade))*32767)])
        if len(chunk)>=96000:f.writeframes(chunk.tobytes());chunk=array('h')
    if chunk:f.writeframes(chunk.tobytes())
print('Original soundtrack:',out,N,SR,'peak',peak,'gain',gain)
