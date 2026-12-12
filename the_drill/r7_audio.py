"""R7 original stereo score and event-derived Foley; no copied soundtrack."""
import numpy as np, math,json,wave,argparse
from pathlib import Path
SR=48000;T=41.8;N=round(SR*T);TAU=math.tau
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--events',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    events=json.loads(Path(a.events).read_text());out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(707);stems={k:np.zeros((N,2),np.float32) for k in ('music','motor','foley','impact','reveal')}
    def add(k,t,d,fn,pan=0,amp=1):
        start=max(0,round(t*SR));count=min(round(d*SR),N-start)
        if count<=0:return
        u=np.arange(count,dtype=np.float64)/SR;z=np.asarray(fn(u,d),np.float32)*amp
        p=(pan+1)*math.pi/4;stems[k][start:start+count,0]+=z*math.cos(p);stems[k][start:start+count,1]+=z*math.sin(p)
    beat=60/128
    def note(u,d,f):return (np.sin(TAU*f*u)+.36*np.sin(TAU*f*2*u)+.16*np.sin(TAU*f*3*u))*np.minimum(1,u/.009)*np.exp(-u*5)
    notes=[55,55,65.406,55,49,49,58.27,49,55,65.406,55,55,49,58.27,49,41.2]
    for j in range(int(T/beat)+1):
        t=j*beat;focus=.65 if 25<t<28.4 else 1.15 if 31<t<39 else 1
        add('music',t,.19,lambda u,d:np.sin(TAU*(49*u+1.9*(1-np.exp(-u*27))))*np.exp(-u*22),amp=.21*focus)
        if j%2:
            add('music',t,.16,lambda u,d:(rng.standard_normal(len(u))*.30+np.sin(TAU*185*u)*.4)*np.exp(-u*29),pan=.09,amp=.10*focus)
        for h in range(2):
            t2=t+h*beat/2;f=notes[(2*j+h)%len(notes)]
            add('music',t2,beat*.43,lambda u,d,f=f:note(u,d,f),pan=-.05,amp=.065*focus)
            add('music',t2,.055,lambda u,d:rng.standard_normal(len(u))*np.exp(-u*62),pan=(-.35 if h else .35),amp=.025*focus)
        # Deliberate higher harmonic and stereo counterline, not bass-only.
        if j%2==0:
            f=notes[(j//2)%len(notes)]*4
            add('music',t,beat*1.5,lambda u,d,f=f:(np.sin(TAU*f*u)+.25*np.sin(TAU*f*2*u))*np.sin(np.pi*u/d)**2,pan=.47,amp=.038*focus)
            add('music',t+.014,beat*1.5,lambda u,d,f=f:np.sin(TAU*f*1.003*u)*np.sin(np.pi*u/d)**2,pan=-.43,amp=.032*focus)
    for j in range(4):
        pan=[-.43,-.16,.16,.43][j];f=67+8*j
        add('motor',0,T,lambda u,d,f=f:(np.sin(TAU*f*u+.55*np.sin(TAU*3.2*u))+.30*np.sin(TAU*f*3*u)+.18*np.sin(TAU*f*6*u))*np.clip((41.8-u)/3,0,1),pan=pan,amp=.010)
    for e in events:
        t=e['frame']/60;i=e['actor'];pan=[-.36,-.12,.12,.36][i];name=e['event']
        if name=='foot_plant':
            add('foley',t,.075,lambda u,d:(.6*np.sin(TAU*(120*u-200*u*u))+.18*rng.standard_normal(len(u)))*np.exp(-u*53),pan,amp=.028)
        elif name=='valve_work':
            add('foley',t,.12,lambda u,d:(np.sin(TAU*470*u)+.33*np.sin(TAU*910*u))*np.exp(-u*32),pan,amp=.022)
        elif name in ('pickup_wedge','place_wedge','pickup_bar','recover_bar','latch1_engaged','latch2_engaged','bar_release','wedge_release','crate_release'):
            add('foley',t,.24,lambda u,d:(.5*np.sin(TAU*620*u)+.26*np.sin(TAU*1241*u)+.19*rng.standard_normal(len(u)))*np.exp(-u*24),pan,amp=.080)
        elif name in ('crate_impact','bar_contact','fictional_machine_break'):
            strength=.21 if name=='fictional_machine_break' else .14
            add('impact',t,.7,lambda u,d:(.45*np.sin(TAU*(93*u+2*(1-np.exp(-u*18))))+.25*np.sin(TAU*270*u)+.27*rng.standard_normal(len(u)))*np.exp(-u*9),pan,strength)
            add('impact',t+.02,.24,lambda u,d:(np.sin(TAU*890*u)+.35*np.sin(TAU*1560*u))*np.exp(-u*22),-pan,.052)
        elif name=='exit_crossing':
            for k,f in enumerate((440,523.25,659.25)):add('reveal',t+.07*k,.27,lambda u,d,f=f:np.sin(TAU*f*u)*np.exp(-u*13),pan,.055)
    for t,d in [(24.7,2.0),(28.15,1.6),(29.72,1.2),(35.35,1.4)]:
        add('reveal',t,d,lambda u,d:(np.sin(TAU*(142*u+107*u*u/d))+.30*np.sin(TAU*(284*u+221*u*u/d)))*np.sin(np.pi*u/d)**2,pan=.18,amp=.045)
    # Section dynamics rather than broadband loudness alone.
    u=np.arange(N)/SR;fade=np.minimum(np.minimum(u/.03,(T-u)/.25),1).clip(0,1)
    musicduck=1-.42*np.clip((u-29.48)/.25,0,1)*(1-np.clip((u-30.75)/.35,0,1))
    stems['music']*=musicduck[:,None];mix=sum(stems.values());gain=min(1,.88/max(.01,float(np.abs(mix).max())))
    def save(name,x):
        x=np.clip(x*fade[:,None],-.98,.98);p=(x*32767).astype('<i2')
        with wave.open(str(out/(name+'.wav')),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(p.tobytes())
    for k,v in stems.items():save(k,v)
    save('mix',mix*gain)
    (out/'audio_receipt.json').write_text(json.dumps({'samples':N,'duration':T,'events':len(events),'channels':2,'original':True,'pre_master_peak':float(np.abs(mix).max()),'stereo_correlation':float(np.corrcoef(mix.T)[0,1]),'stems':list(stems)},indent=2))
if __name__=='__main__':main()
