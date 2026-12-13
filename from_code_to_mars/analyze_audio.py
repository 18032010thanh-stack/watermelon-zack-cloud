"""Measure candidate beat grid and bass transitions from legally obtained source.
Does not upload or redistribute audio; only writes editing metadata. No AI training.
A human or listening-enabled review must confirm the drop.
"""
import argparse, array, json, math, subprocess, statistics, sys
p=argparse.ArgumentParser();p.add_argument("audio");p.add_argument("--out",default="beat_candidates.json")
a=p.parse_args()
def pcm(filters):
    cmd=["ffmpeg","-v","error","-i",a.audio,"-af",filters,"-ac","1","-ar","8000","-f","f32le","-"]
    result=subprocess.run(cmd,check=True,capture_output=True)
    data=array.array("f");data.frombytes(result.stdout)
    if sys.byteorder!="little":data.byteswap()
    return data
def rms(samples,hop=80):
    return [math.sqrt(sum(x*x for x in samples[i:i+hop])/max(1,len(samples[i:i+hop]))) for i in range(0,len(samples),hop)]
bass=rms(pcm("highpass=f=32,lowpass=f=180"))
wide=rms(pcm("highpass=f=180,lowpass=f=3500"))
N=min(len(bass),len(wide));period=60/130
duration=N*.01
assert duration>=65,"Source audio too short or invalid"
onset=[0]+[max(0,bass[i]-bass[i-1])*2+max(0,wide[i]-wide[i-1]) for i in range(1,N)]
phase=max((i*.001 for i in range(round(period*1000))),key=lambda q:sum(max(onset[max(0,round((q+k*period)*100)-2):min(N,round((q+k*period)*100)+3)] or [0]) for k in range(int((duration-q)/period))))
beats=[round(phase+k*period,4) for k in range(int((duration-phase)/period))]
def energy(t0,t1,env):
    seg=env[max(0,int(t0*100)):min(N,int(t1*100))]
    return statistics.mean(seg) if seg else 0
candidates=[]
for beat in beats:
    if beat<5 or beat>duration-8:continue
    before=energy(beat-2.0,beat-.10,bass)
    after=energy(beat+.05,beat+2.0,bass)
    score=(after-before)/(before+.025)
    # Align preferred video drop at 29.54s when a 60s continuous excerpt is possible.
    if beat>=29.54 and beat-29.54+60<=duration:
        candidates.append({"source_drop_candidate_s":beat,"excerpt_start_s":round(beat-29.54,4),"excerpt_end_s":round(beat-29.54+60,4),"energy_change":round(score,4)})
candidates.sort(key=lambda x:x["energy_change"],reverse=True)
out={"status":"ANALYSIS_CANDIDATES_NOT_LISTENING_VERIFIED","track":"Fearless Funk Original","duration_seconds":duration,"declared_bpm":130,"estimated_grid_phase_seconds":round(phase,4),"beat_times_source_seconds":beats,"candidate_60_second_cuts":candidates[:12],"notes":"Bass-energy transitions are hypotheses, not confirmed musical drops. Original track must not be redistributed; no time stretching."}
with open(a.out,"w") as f:json.dump(out,f,indent=2)
print(json.dumps({"status":out["status"],"duration":duration,"top3":candidates[:3]},indent=2))
