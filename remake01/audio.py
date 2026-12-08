"""Original temporary dialogue and Foley, independent of source audio."""
import math, random, subprocess, wave, array
from pathlib import Path
SR=48000;N=round(22.75*SR)
voice=[0.0]*N;fx=[0.0]*N
lines=[(1.65,.95,'en-us+m3',153,"I've come for you."),(2.9,.95,'en-us+m2',170,'Me?'),(4.2,.8,'en-us+m3',160,'Yes, you.'),(5.42,1.1,'en-us+m2',165,'What about her?'),(7.15,.65,'en-us+f3',175,'Hello!'),(8.72,.85,'en-us+m3',160,'Not her.'),(10.04,1.15,'en-us+m2',165,'Then what about him?'),(15.4,.95,'en-us+m3',170,'Oh, no!'),(19.1,.9,'en-us+m2',165,'Go on, then.')]
out=Path('audio');out.mkdir(exist_ok=True)
for i,(start,dur,who,speed,line) in enumerate(lines):
    wav=out/f'tmp{i}.wav';raw=out/f'tmp{i}.raw'
    subprocess.run(['espeak-ng','-v',who,'-s',str(speed),'-w',str(wav),line],check=True)
    with wave.open(str(wav),'rb') as w: length=w.getnframes()/w.getframerate()
    tempo=max(1,length/max(.2,dur-.04));filters=[]
    while tempo>2: filters.append('atempo=2');tempo/=2
    filters.append(f'atempo={tempo:.5f}')
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-af',','.join(filters),'-ar',str(SR),'-ac','1','-f','s16le',str(raw)],check=True)
    a=array.array('h');a.frombytes(raw.read_bytes());n=min(len(a),N-round(start*SR))
    for j in range(n): voice[round(start*SR)+j]+=a[j]/32768*.82*min(1,j/240,(n-j)/240)
    wav.unlink();raw.unlink()
rng=random.Random(1701)
def sound(t,d,amp,hz,noise):
    for j in range(round(d*SR)):
        k=round(t*SR)+j
        if k>=N:break
        u=j/SR;fx[k]+=amp*math.exp(-u/(d*.27))*(noise*rng.uniform(-1,1)+(1-noise)*math.sin(2*math.pi*hz*u))
# Use synthesized temporary growl/barks; no sampled source sounds.
for start in (11.9,12.35,15.84,16.18):
    d=.25
    for j in range(round(d*SR)):
        u=j/SR;k=round(start*SR)+j
        env=min(1,u/.018)*math.exp(-u/.11)
        f=115-38*u/d
        fx[k]+=.24*env*(.55*math.sin(2*math.pi*f*u)+.20*math.sin(4*math.pi*f*u)+.25*rng.uniform(-1,1))
for t in (16.66,17.1,17.4,17.7,18,18.3):sound(t,.11,.11,90,.68)
sound(20.0,.4,.36,70,.78);sound(21.24,.28,.27,90,.62)
def save(name,a):
    v=array.array('h',(int(max(-.98,min(.98,x))*32767) for x in a))
    with wave.open(str(out/name),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(v.tobytes())
save('REMAKE01_GRANDPA_VOICE.wav',voice);save('mix.wav',[a+b for a,b in zip(voice,fx)])
