"""Original deterministic soundtrack and synchronized synthetic industrial effects; no source music."""
import math,json,wave,sys
from pathlib import Path
import numpy as np
RATE=44100;DURATION=42;N=RATE*DURATION
rng=np.random.default_rng(93125)
def render(out):
    mix=np.zeros((N,2),np.float32)
    def place(signal,t,amp=1,pan=0):
        a=max(0,round(t*RATE));b=min(N,a+len(signal))
        if b<=a:return
        p=(pan+1)*math.pi/4
        mix[a:b,0]+=signal[:b-a]*amp*math.cos(p);mix[a:b,1]+=signal[:b-a]*amp*math.sin(p)
    def env(t,attack=.015,decay=.18):
        return np.minimum(1,t/attack)*np.exp(-t/decay)
    def osc(freq,dur,amp=.1,pan=0,at=0,decay=.3):
        t=np.arange(round(dur*RATE))/RATE
        s=(np.sin(2*np.pi*freq*t)+.18*np.sin(4*np.pi*freq*t))*env(t,.018,decay)
        place(s,at,amp,pan)
    # 132 BPM original minor ostinato. Dynamic breathing around key story moments.
    beat=60/132
    for k in range(math.ceil(DURATION/beat)):
        at=k*beat;quiet=.46 if 9<at<12 or 29<at<33 else 1
        bass=[55,55,65.406,49][(k//4)%4]
        osc(bass,beat*.93,.15*quiet,0,at,.23)
        tt=np.arange(int(RATE*.2))/RATE
        kick=np.sin(2*np.pi*(43*tt+4.5*(1-np.exp(-tt*23))))*np.exp(-tt*28)
        place(kick,at,.19*quiet)
        if k%2==1:
            tt=np.arange(int(RATE*.12))/RATE;n=rng.normal(0,1,len(tt));noise=np.diff(n,prepend=0)*np.exp(-tt*45)
            place(noise,at,.032*quiet,.22)
        pitch=[220,261.626,196,246.94,220,164.81,196,261.626][k%8]
        osc(pitch,.28,.037*quiet,-.27 if k%2 else .27,at+beat*.5,.11)
        if at>=34:osc(pitch*2,.21,.036,.4,at,.13)
    # Air and industrial hum, softly mixed; deterministic events use their own pan.
    tt=np.arange(N)/RATE
    bed=(.015*np.sin(2*np.pi*32*tt)+.008*np.sin(2*np.pi*67*tt))*(.6+.4*np.sin(2*np.pi*.38*tt)**2)
    place(bed,0,.8)
    def fx(at,kind,amp,pan):
        d={'break':.5,'metal':.35,'fall':.42,'chain':.55,'door':.32,'release':.65,'rumble':1.2}[kind]
        t=np.arange(int(d*RATE))/RATE;n=rng.normal(0,1,len(t))
        if kind=='door':
            sig=(np.sin(2*np.pi*440*t)+.6*np.sin(2*np.pi*660*t))*env(t,.018,.13)
        elif kind=='chain':
            sig=(.52*np.sin(2*np.pi*410*t)+.35*np.sin(2*np.pi*713*t)+.15*n)*np.exp(-t*8)*(.45+.55*np.cos(2*np.pi*13*t)**2)
        elif kind in ('break','fall','release','rumble'):
            f=57 if kind!='release' else 89
            sig=(.8*np.sin(2*np.pi*(f*t+2*(1-np.exp(-t*22))))+.14*n+.16*np.sin(2*np.pi*333*t))*np.exp(-t*(3 if kind=='rumble' else 9))
        else:sig=(.52*np.sin(2*np.pi*503*t)+.27*np.sin(2*np.pi*813*t)+.12*n)*np.exp(-t*13)
        place(sig,at,amp,pan)
    events=[(0,'break',.36,-.25),(1.95,'metal',.10,.4),(3.5,'metal',.15,-.4),(6.85,'break',.24,.1),(7.55,'chain',.18,-.55),(8.8,'fall',.38,.5),(9.08,'metal',.18,.17),(10.45,'metal',.15,-.1),(14.05,'metal',.20,-.5),(16.9,'metal',.15,.1),(18.75,'break',.32,.2),(20.2,'chain',.17,-.3),(21.7,'metal',.19,.25),(23.1,'metal',.24,.15),(24.9,'chain',.20,.5),(26.1,'metal',.25,-.2),(26.6,'door',.20,.15),(27.6,'fall',.27,.5),(29.3,'break',.36,-.4),(31,'fall',.31,-.4),(30.8,'door',.19,.45),(31.65,'door',.18,-.15),(34.2,'release',.41,-.2),(34.5,'rumble',.20,-.1),(35.45,'metal',.34,.1),(38.4,'metal',.16,-.3),(40.6,'door',.23,0)]
    for e in events:fx(*e)
    for at in np.arange(0.7,34.8,1.37):fx(float(at),'break',.075,-.18)
    # Fade starts after the payoff and is sample-exact, no clipping or copied source track.
    fade=np.ones(N);fade[-RATE:]=np.linspace(1,0,RATE)
    mix*=fade[:,None]
    peak=float(np.max(np.abs(mix)));mix*=.90/max(peak,.9)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(out),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
    rec={'source':'original procedural synth score and authored sound effects','sample_rate':RATE,'channels':2,'samples':N,'seconds':DURATION,'peak_dbfs':20*math.log10(float(np.max(np.abs(mix)))),'rms_dbfs':20*math.log10(float(np.sqrt(np.mean(mix*mix)))),'events':events}
    out.with_suffix('.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':render(sys.argv[1])
