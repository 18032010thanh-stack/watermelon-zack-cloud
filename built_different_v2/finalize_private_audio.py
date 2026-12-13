"""Private final audio mux for independent creator video.
Never uploads or republishes the original music file. Music is cut at 60 seconds,
not looped, pitch-shifted or remixed. Optional original low-level foley.
Requires local ffmpeg/ffprobe and numpy. Graphics are already rendered on GitHub.
"""
import argparse,hashlib,json,pathlib,subprocess,tempfile,wave,math
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("--silent",required=True)
p.add_argument("--music",required=True)
p.add_argument("--out",default="BUILT_DIFFERENT_V2_CANDIDATE.mp4")
p.add_argument("--foley",action="store_true")
a=p.parse_args()
music=pathlib.Path(a.music);silent=pathlib.Path(a.silent);out=pathlib.Path(a.out)
assert hashlib.sha256(music.read_bytes()).hexdigest()=="4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa","Unexpected source music bytes"
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",str(path)]))
v=next(x for x in probe(silent)["streams"] if x["codec_type"]=="video")
assert (v["width"],v["height"],v["r_frame_rate"],int(v["nb_read_frames"]))==(1440,2560,"30/1",1800)
assert abs(float(v["duration"])-60)<.04
sr=48000;duration=60;rng=np.random.default_rng(491353)
mix=np.zeros((sr*duration,2),np.float32)
def add(t,s,pan=0):
    i=round(t*sr);n=min(len(s),len(mix)-i)
    if n<=0:return
    s=s[:n];mix[i:i+n,0]+=s*math.sqrt((1-pan)*.5);mix[i:i+n,1]+=s*math.sqrt((1+pan)*.5)
def noise(t,d,amplitude,kind="impact",pan=0):
    n=max(1,round(d*sr));x=np.arange(n)/sr
    raw=rng.standard_normal(n)
    f=np.fft.rfftfreq(n,1/sr);X=np.fft.rfft(raw)
    if kind=="rocket":
        X*=np.exp(-(f/820)**1.5);env=np.minimum(x/.13,1)*np.minimum((d-x)/.28,1)
        sig=np.fft.irfft(X,n)+.25*np.sin(2*np.pi*(45*x+12*x*x))
    elif kind=="servo":
        X*=np.exp(-((f-1000)/700)**2);env=np.sin(np.pi*x/d)**2
        sig=np.fft.irfft(X,n)+.1*np.sin(2*np.pi*(220*x+160*x*x))
    elif kind=="click":
        X*=np.exp(-((f-1700)/1200)**2);env=np.exp(-x/.013)*np.minimum(x/.002,1);sig=np.fft.irfft(X,n)
    else:
        X*=np.exp(-(f/450)**1.4);env=np.exp(-x/(d*.27))*np.minimum(x/.006,1)
        sig=np.fft.irfft(X,n)+.25*np.sin(2*np.pi*57*x)
    s=(sig*env);s*=amplitude/max(.001,np.max(np.abs(s)));add(t,s,pan)
if a.foley:
    for t in np.arange(3.25,6.70,.13):
        noise(float(t),.055,.035,"click",float(rng.uniform(-.35,.35)))
    for t in [12.4,14.3,16.2,17.5,19.2,42.1,43.2,44.1,45.5,46.3,47.0,47.8,48.7,49.4,50.3,51.2,52.0]:
        noise(t,.26,.047,"servo",float(rng.uniform(-.45,.45)))
    for t in [21.1,23.1,25.1]:noise(t,1.2,.080,"rocket")
    for t in [22.35,24.35,26.35]:noise(t,.38,.085,"impact")
    noise(29.4,4.1,.125,"rocket")
    noise(36.8,.50,.07,"impact")
    noise(39.0,1.6,.10,"rocket")
    noise(41.5,.40,.085,"impact")
    noise(55.05,1.8,.105,"rocket")
with tempfile.TemporaryDirectory(prefix="built-audio-") as tmp:
    cmd=["ffmpeg","-v","error","-y","-i",str(silent),"-i",str(music)]
    if a.foley:
        sfx=pathlib.Path(tmp)/"original_foley.wav"
        with wave.open(str(sfx),"wb") as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(mix,-1,1)*32767).astype("<i2").tobytes())
        cmd+=["-i",str(sfx),"-filter_complex","[1:a]atrim=duration=60,asetpts=PTS-STARTPTS,volume=0.89[m];[2:a]atrim=duration=60[s];[m][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.891:level=false[a]","-map","0:v:0","-map","[a]"]
    else:cmd+=["-map","0:v:0","-map","1:a:0"]
    cmd+=["-c:v","copy","-c:a","aac","-b:a","320k","-ar","48000","-t","60.000","-movflags","+faststart",str(out)]
    subprocess.run(cmd,check=True)
res=probe(out)
vid=next(x for x in res["streams"] if x["codec_type"]=="video");aud=next(x for x in res["streams"] if x["codec_type"]=="audio")
assert int(vid["nb_read_frames"])==1800 and vid["width"]==1440 and vid["height"]==2560
assert abs(float(res["format"]["duration"])-60)<.045
subprocess.run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"],check=True)
report={"status":"TECHNICAL_MUX_PASS_REQUIRES_CONTINUOUS_VISUAL_AUDIO_REVIEW","width":1440,"height":2560,"fps":30,"frames":1800,"duration":float(res["format"]["duration"]),"audio_codec":aud["codec_name"],"music_excerpt_seconds":[0,60],"ignition_frame":882,"original_foley":a.foley,"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"credit":"Song: DR MØB & Chris Linton - Fearless Funk\nMusic provided by NoCopyrightSounds\nFree Download/Stream: https://ncs.io/fearlessfunk\n@nocopyrightsounds #ncs"}
out.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
