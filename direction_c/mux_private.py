"""Private audio-only postproduction. Never publish the supplied MP3 or mixed audio.
Use the exact original 0–60 second excerpt. No tempo or pitch changes.
Optional original deterministic noise-based SFX, not sampled copyrighted audio.
"""
import argparse,hashlib,json,pathlib,subprocess,tempfile,wave
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("--video",required=True);p.add_argument("--music",required=True);p.add_argument("--out",required=True)
p.add_argument("--music-only",action="store_true");p.add_argument("--preview",action="store_true");a=p.parse_args()
music=pathlib.Path(a.music);video=pathlib.Path(a.video);out=pathlib.Path(a.out)
assert hashlib.sha256(music.read_bytes()).hexdigest()=="4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa"
sr=48000;n=60*sr
pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(music),"-map","0:a:0","-t","60","-ac","2","-ar",str(sr),"-f","f32le","-"])
x=np.frombuffer(pcm,np.float32).reshape(-1,2)
assert len(x)>=n-2
if len(x)<n:x=np.pad(x,((0,n-len(x)),(0,0)))
# Measured source -5.46 LUFS and +2.70 dBTP over the selected 60s.
# Gain only preserves dynamics, pitch and beat phase.
y=x[:n].astype(np.float32,copy=True)*10**(-8.54/20)
def noise_event(frame,duration,amp,low,high,seed):
    count=int(duration*sr);t=np.arange(count)/sr
    rnd=np.random.default_rng(seed);z=rnd.normal(size=count)
    freq=np.fft.rfftfreq(count,1/sr);spec=np.fft.rfft(z)
    mask=(1-np.exp(-(freq/max(1,low))**4))*np.exp(-(freq/high)**4)
    z=np.fft.irfft(spec*mask,count);z=z/(np.max(np.abs(z))+.00001)
    env=np.minimum(1,t/.035)*np.exp(-t/(duration*.36))
    z=(z*env*amp).astype(np.float32);start=round(frame*sr/30);end=min(n,start+count)
    if end>start:y[start:end]+=z[:end-start,None]
if not a.music_only:
    for k,frame in enumerate((118,339,561)):
        noise_event(frame,.95,.045,28,210,100+k)
    # Brief, distinct editorial cues, not invented documentary sounds.
    noise_event(228,.32,.052,45,250,201)
    noise_event(450,.40,.035,70,360,202)
    noise_event(671,.24,.033,85,500,203)
    noise_event(882,1.7,.065,22,210,204)
    noise_event(1115,.18,.022,150,1000,205)
    noise_event(1336,.30,.020,240,1300,206)
# Short end fade after the measured bass release; retain the source downbeat.
fade=int(.18*sr);y[-fade:]*=np.linspace(1,0,fade,dtype=np.float32)[:,None]
peak=float(np.max(np.abs(y)))
if peak>.72:y*=.72/peak
with tempfile.TemporaryDirectory() as d:
    wav=pathlib.Path(d)/"mix.wav"
    with wave.open(str(wav),"wb") as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes(np.clip(y*32767,-32768,32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(video),"-i",str(wav),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","320k","-t","60","-movflags","+faststart",str(out)],check=True)
subprocess.run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"],check=True)
j=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",str(out)]))
v=next(x for x in j["streams"] if x["codec_type"]=="video");s=next(x for x in j["streams"] if x["codec_type"]=="audio")
assert (int(v["nb_read_frames"]),v["avg_frame_rate"])==((600,"10/1") if a.preview else (1800,"30/1"))
assert s["codec_name"]=="aac" and s["channels"]==2 and abs(float(j["format"]["duration"])-60)<.06
def stream_hash(path):
    return subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-map","0:v:0","-c","copy","-f","hash","-hash","sha256","-"],text=True).strip()
assert stream_hash(video)==stream_hash(out),"Video packets changed during private mux"
report={"status":"PRIVATE_MUX_TECHNICAL_PASS_PLAYBACK_REVIEW_PENDING","preview":a.preview,"music_sha256":hashlib.sha256(music.read_bytes()).hexdigest(),"music_excerpt":[0,60],"gain_db":-8.54,"sfx":not a.music_only,"video_stream_unchanged":True,"duration":float(j["format"]["duration"]),"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"credit":"Song: DR MØB & Chris Linton - Fearless Funk | Music provided by NoCopyrightSounds | https://ncs.io/FearlessFunk"}
out.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
