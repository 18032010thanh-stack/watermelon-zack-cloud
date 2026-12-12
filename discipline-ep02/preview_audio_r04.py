"""Temporary original procedural music/SFX, no copied reference soundtrack."""
from array import array
import math,random,wave,sys
SR=44100;D=36.9;N=round(D*SR);TAU=math.tau
mix=array('f',[0])*N
rng=random.Random(4813)
def tone(t,d,f,a,kind=0):
    start=round(t*SR);n=min(round(d*SR),N-start)
    if n<=0:return
    for j in range(n):
        x=j/SR;u=x/d
        env=min(1,x/.018)*min(1,(d-x)/.10)
        if kind==0:y=math.sin(TAU*f*x)+.18*math.sin(TAU*f*2*x+.4)
        elif kind==1:y=(math.sin(TAU*f*x)+.35*math.sin(TAU*f*1.5*x))*(1-u)**1.7
        else:y=math.sin(TAU*(f*x-20*x*x))*math.exp(-13*x)
        mix[start+j]+=a*env*y
def hit(t,a,d=.18,low=70):
    start=round(t*SR);n=min(round(d*SR),N-start)
    prev=0
    for j in range(n):
        x=j/SR;noise=rng.uniform(-1,1);prev=.74*prev+.26*noise
        env=math.exp(-x/(d*.18));y=.65*math.sin(TAU*(low*x-18*x*x))+.9*prev
        mix[start+j]+=a*env*y
# Four original minor/major chord voicings, with purposeful pauses and build.
chords=[(110,130.81,164.81),(98,123.47,146.83),(87.31,110,130.81),(82.41,103.83,123.47)]
beat=.5
for b in range(74):
    t=b*beat
    if t>=D:break
    gain=(.42 if 13.5<t<15.0 else .85 if t<28.5 else 1.15 if t<33 else .65)
    chord=chords[(b//8)%4]
    if b%4==0:
        for f in chord:tone(t,min(1.97,D-t),f,.035*gain,0)
    if b%2==0:tone(t,.42,chord[0]*.5,.11*gain,1)
    tone(t,.34,chord[(b%4)%3]*2,.047*gain,1)
    if not 13.4<t<15.0:hit(t,.12*gain,.16,52 if b%4==0 else 104)
    if b%2==1:hit(t+.24,.032*gain,.055,170)
# Impact and contact events follow the exact authored timeline.
for f,a,d,low in [(20,.14,.24,90),(78,.23,.22,68),(183,.15,.26,66),(266,.24,.27,63),(369,.11,.36,84),(402,.40,.34,44),(432,.045,.15,80),(450,.065,.13,75),(550,.12,.16,126),(570,.18,.12,150),(585,.1,.27,103),(605,.1,.14,145),(700,.13,.20,85),(810,.16,.36,56),(889,.12,.15,150),(901,.19,.12,177),(927,.19,.25,61),(948,.26,.25,53),(972,.48,.37,46),(978,.09,.1,160)]:
    hit(f/30,a,d,low)
# R04: distinct original motifs and environmental cues, restrained below score.
# Soft comfort lamp / cup, digital feed, reward shimmer, food steam, approval,
# fake summit and final stop invitation; all sync to the established timeline.
for f,freq,a,d in [(8,523.25,.035,.31),(18,659.25,.032,.34),(68,392,.040,.25),(141,783.99,.033,.12),(159,987.77,.024,.1),(176,659.25,.025,.12),(198,783.99,.026,.1),(221,1046.5,.026,.11),(235,587.33,.031,.13),(266,261.63,.045,.27),(352,880,.037,.25),(364,1174.66,.035,.30),(383,1318.5,.03,.16),(402,440,.05,.16),(466,523.25,.032,.35),(483,659.25,.03,.22),(550,880,.037,.15),(561,1108.73,.032,.18),(570,1318.5,.033,.22),(585,987.77,.024,.16),(675,587.33,.036,.36),(682,880,.032,.30),(700,196,.075,.25),(807,392,.027,.60),(823,329.63,.026,.58),(948,523.25,.026,.2),(972,392,.054,.45),(1030,523.25,.031,.70),(1060,659.25,.035,.65)]:
    tone(f/30,d,freq,a,1)
for f,a,d,low in [(159,.045,.065,185),(198,.04,.055,177),(235,.045,.065,170),(402,.13,.24,88),(428,.06,.13,104),(475,.025,.12,150),(570,.055,.09,170),(700,.18,.23,70),(927,.04,.13,98),(972,.12,.23,62)]:
    hit(f/30,a,d,low)

# Gentle footsteps only during locomotion, not the stationary exertion clips.
for a,b in [(0,1.8),(2.7,7.1),(9.0,13.0),(14.8,18.0),(20.8,22.5),(23.6,28.2),(33.3,36.1)]:
    t=a
    while t<b:hit(t,.055,.065,88);t+=.275
# Stereo dual mono with peak headroom; fade exactly with picture.
peak=max(abs(v) for v in mix);gain=.88/max(.88,peak)
pcm=array('h')
for j,v in enumerate(mix):
    t=j/SR;env=min(1,t/.06)*min(1,(D-t)/.67)
    q=round(32767*gain*v*env);pcm.extend((q,q))
with wave.open(sys.argv[1],'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(pcm.tobytes())
