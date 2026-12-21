"""GitHub only. Timeline in 30 fps, edit/mix in mono at 48000. Never distribute dry third-party library files."""
from plan import *
import numpy as np, soundfile as sf, subprocess as sp, wave, math
from sources import download
from piper import PiperVoice
from piper.config import SynthesisConfig
from scipy.signal import resample_poly
p=pathlib.Path('out');p.mkdir(exist_ok=True)
rate=48000;N=rate*480
def channel():return np.zeros(N,dtype=np.float32)
def read(file,speed=1.):
 x,s=sf.read(file,dtype='float32',always_2d=True);x=x.mean(axis=1)
 return resample_poly(x,480,round(s*speed/100))
def norm(x,db):
 return x*(10**(db/20)/max(.0001,np.mean(x*x)**.5))
def add(dst,t,x,fade=.012):
 i=round(t*rate);x=x[:N-i].copy();n=min(len(x)//2,int(rate*fade))
 if n:
    r=np.linspace(0,1,n);x[:n]*=r;x[-n:]*=r[::-1]
 dst[i:i+len(x)]+=x
def save(name,x):
 f=p/(name+'.flac');sf.write(f,x/max(1,np.abs(x).max()*1.05),rate);return sha(f)
v=PiperVoice.load('voice.onnx')
voices=channel();mouth={};stats=[]
for l in lines:
 who=l['id'];pitch=dict(old=.84,echo=.84,hero=1.01,kid=1.16,friend=1.095,teacher=.96,keeper=.902,next=1.06)[who]
 with wave.open('cue.wav','wb') as file:v.synthesize_wav(l['text'],file,syn_config=SynthesisConfig(length_scale=1.15,noise_scale=.5,noise_w_scale=.333))
 x=read('cue.wav',pitch)
 nz=np.where(abs(x)>.009)[0];assert len(nz)>500,l
 x=x[max(0,nz[0]-2000):nz[-1]+4200]
 allowed=(l['limit']-l['frame']-2)*1600
 speed=max(1,len(x)/allowed)
 if speed>1:
    buf=sp.check_output(['ffmpeg','-loglevel','error','-f','f32le','-ar','48000','-ac','1','-i','-','-af',f'atempo={speed*1.02}','-f','f32le','-'],input=x.astype('<f4').tobytes())
    x=np.frombuffer(buf,'<f4')[:allowed]
 x=np.tanh(norm(x,-17)*1.22)*.88
 t=l['frame']/30;add(voices,t,x)
 if who=='echo':add(voices,t+.23,x*.28)
 amp=[float(np.mean(a*a)**.5) for a in np.array_split(x,max(1,round(len(x)/1600)))]
 if who!='echo':
    for j,a in enumerate(amp):
       if a>.064:mouth[str(j+l['frame'])]=who
 stats.append(dict(**l,duration=round(len(x)/rate,3),tempo=round(speed,3)))
write(p/'mouth.json',mouth);write(p/'speech.json',stats)
files={'voices':save('voices',voices)}
sfx=channel();root=pathlib.Path('author/assets/sfx')
for l in fx:
 name=l['id'];x=read(root/(name+'.wav'))
 add(sfx,l['frame']/30,norm(x,-26 if name!='bus_pass' else -29))
for a,b,mat,interval in [(7,10,'concrete',.36),(17,20,'concrete',.29),(35,38,'concrete',.45),(176,177,'tile',.37),(181,183,'tile',.4),(272,277,'concrete',.28),(303,309,'concrete',.33),(315,324,'concrete',.29),(331,334,'concrete',.32),(346,353,'concrete',.29),(396,400,'concrete',.29),(445,449,'concrete',.54),(467,471,'concrete',.41)]:
 for i,t in enumerate(np.arange(a,b,interval)):add(sfx,t,norm(read(root/f'step_{mat}_{i%4}.wav'),-32))
for a,b,m in [(0,35,'street'),(35,80,'park'),(80,190,'school_hall'),(190,245,'house'),(245,420,'street'),(420,444,'school_hall'),(444,480,'night')]:
 x=norm(read(root/f'amb_{m}.wav'),-39);add(sfx,a,np.tile(x,math.ceil((b-a)*rate/len(x)))[:(b-a)*rate],.42)
sfx=np.tanh(sfx);files['foley']=save('foley',sfx)
music=channel();tracks={}
for a,b,title,offset in [(0,35,'The Descent',34),(35,135,'Investigations',0),(135,245,'Sneaky Snitch',0),(245,300,'Long Note One',12),(300,390,'The Descent',0),(390,444,'At Rest',0),(444,480,'Investigations',14)]:
 file=pathlib.Path(title+'.mp3')
 try:
    if not file.exists():download('https://incompetech.com/music/royalty-free/mp3-royaltyfree/'+title.replace(' ','%20')+'.mp3',file)
    x=read(file)[offset*rate:(offset+b-a)*rate];assert len(x)>(b-a-1)*rate
    tracks[title]=sha(file);add(music,a,norm(x,-26),1.3)
 except Exception as e:print('TRACK FAILED',title,e);tracks[title]=None
env=np.max(abs(voices.reshape(-1,1600)),axis=1)
duck=np.convolve(np.clip(env*4,0,1),np.ones(14)/14,mode='same')
music*=np.repeat(1-duck*.54,1600)
total=.94*np.tanh(voices+music+sfx)
files['score']=save('score',music);files['mix']=save('mix',total)
sp.run(['ffmpeg','-loglevel','error','-i','out/mix.flac','-b:a','160k','out/listen.m4a'],check=True)
write(p/'audio_receipt.json',dict(commit=__import__('os').getenv('GITHUB_SHA'),rate=rate,n=len(total),peak=float(abs(total).max()),tracks=tracks,files=files,voice_count=len(stats),mouth_frames=len(mouth),max_tempo=max(q['tempo'] for q in stats),model=sha(pathlib.Path('voice.onnx'))))
assert all(tracks.values())
