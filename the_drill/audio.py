"""Original procedural dark industrial score and Foley. No source music copied."""
import math,random,wave,array,sys
SR=48000;T=41.8;N=round(SR*T);rng=random.Random(7081);tau=math.tau
mix=array.array('f',[0])*N
def add(t,d,f):
    a=max(0,round(t*SR));b=min(N,a+round(d*SR))
    for j in range(a,b):
        s=(j-a)/SR;mix[j]+=f(s,d)
def decay(s,d):return max(0,1-s/d)**2
# A new 128 bpm minor-mode rhythm, not the EP01 melody.
beat=60/128
for k in range(int(T/beat)+1):
    t=k*beat;strong=1 if k%4==0 else .78
    add(t,.19,lambda s,d,strong=strong: .30*strong*math.sin(tau*(49*s+2.1*(1-math.exp(-s*27))))*math.exp(-s*21))
    if k%2==1:add(t,.14,lambda s,d:.10*(rng.random()*2-1)*math.exp(-s*30)+.035*math.sin(tau*178*s)*math.exp(-s*45))
    for f in (0,.5):
        add(t+f*beat,.045,lambda s,d:.038*(rng.random()*2-1)*decay(s,d))
notes=[55,55,65.406,55,49,49,58.27,49,55,65.406,55,55,49,58.27,49,41.2]
for k in range(int(T/(beat/2))+1):
    t=k*beat/2;f=notes[k%len(notes)]
    amp=.12*(1.15 if 28<t<39 else .8 if t<8 else 1)
    add(t,beat*.64,lambda s,d,f=f,amp=amp:amp*math.tanh(2*(math.sin(tau*f*s)+.22*math.sin(tau*f*2*s)))*min(1,s/.012)*decay(s,d))
# Mechanical motor bed, fades as the fictional machine shuts down.
add(0,T,lambda s,d:(.025*math.sin(tau*74*s+.8*math.sin(tau*3.2*s))+.014*math.sin(tau*148*s))*(1 if s<39.5 else max(0,(41.8-s)/2.3)))
# Non-vocal rising spectral cue at psychological decision and transformation.
for t,d in [(24.9,2.2),(28.2,1.5),(35.4,1.3)]:
    add(t,d,lambda s,d:.055*math.sin(tau*(130*s+105*s*s/d))*math.sin(math.pi*s/d)**2)
for t,amp in [(1.7,.13),(3.3,.16),(4.7,.15),(7.75,.24),(8.65,.11),(10.7,.16),(12.8,.29),(13.15,.23),(14.4,.18),(16.1,.18),(17.2,.17),(20.8,.15),(22.2,.22),(25.1,.18),(26.4,.18),(27.6,.18),(29.7,.28),(31.2,.19),(34.1,.25),(36.7,.27),(37.55,.31),(38.5,.3),(39.5,.24)]:
    add(t,.34,lambda s,d,amp=amp:amp*(.48*(rng.random()*2-1)+.35*math.sin(tau*92*s)+.17*math.sin(tau*231*s))*math.exp(-s*14))
# Short confirmation sounds at three finishes; original pitched design.
for t in (26.4,27.6,31.2):
    for j,f in enumerate((440,523.25,659.25)):
        add(t+.065*j,.22,lambda s,d,f=f:.047*math.sin(tau*f*s)*math.exp(-s*14))
# Gentle fade, bounded output. A single global normalization preserves dynamics.
peak=max(abs(x) for x in mix);gain=min(1,.87/max(peak,.01))
pcm=array.array('h')
for i,x in enumerate(mix):
    t=i/SR;fade=min(1,t/.035,(T-t)/.25);pcm.append(round(max(-.97,min(.97,x*gain*fade))*32767))
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(pcm.tobytes())
print('Original score',N,'samples', 'peak',peak,'gain',gain)
