"""Private, offline R08 audio mux. No render, network, or upload.
Production mode requires exact 1440x2560, 1800 frames at 30fps and a
verified silent-master receipt. Proof mode supports actual contiguous clips.
"""
import argparse, hashlib, json, pathlib, subprocess, tempfile, math, re
from fractions import Fraction
MUSIC_SHA='4f0d3a67682563bcb50661287a13e069b9393f531e062826f55918247ff5c8aa'

def check(ok,msg):
    if not ok: raise ValueError(msg)

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def probe(p, kind='v:0'):
    d=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams',kind,'-show_streams','-show_packets','-show_data_hash','sha256','-show_entries','stream=codec_name,width,height,avg_frame_rate,time_base,start_pts,duration_ts,sample_rate,channels,bit_rate,extradata_hash:packet=pts,dts,data_hash','-of','json',str(p)]))
    check(len(d.get('streams',[]))==1,'Missing selected stream')
    return d['streams'][0],d['packets']

def video(p):
    st,pk=probe(p);fps=Fraction(st['avg_frame_rate']);tb=Fraction(st['time_base']);n=len(pk)
    check(n>0 and all(int(k['pts'])*tb==Fraction(i,1)/fps and int(k['dts'])*tb==Fraction(i,1)/fps for i,k in enumerate(pk)),'Video PTS/DTS mismatch')
    check(st.get('extradata_hash'),'Missing video codec config hash')
    return st,pk,fps,n

def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['proof','preview','final'],required=True);p.add_argument('--video',type=pathlib.Path,required=True);p.add_argument('--receipt',type=pathlib.Path,required=True);p.add_argument('--music',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
    st,pk,fps,n=video(a.video);r=json.loads(a.receipt.read_text())
    start,end=r['start'],r['end'];source=r['source_revision']
    check(re.fullmatch('[0-9a-f]{40}',source) is not None,'Invalid source revision')
    check(digest(a.video)==r['sha256'],'Silent input SHA mismatch')
    check(digest(a.music)==MUSIC_SHA,'Wrong music bytes')
    check(0<=start<end<=1800 and Fraction(n,1)/fps==Fraction(end-start,30),'Timeline range mismatch')
    if a.mode=='final':
        check((start,end,n,fps,st['width'],st['height'])==(0,1800,1800,30,1440,2560),'Final contract')
    elif a.mode=='preview':
        check((start,end)==(0,1800) and fps in (10,15) and st['width'] in (540,720) and st['height']==st['width']*16//9,'Preview contract')
    else:check(fps==30 and st['width'] in (720,1440) and st['height']==st['width']*16//9,'Proof contract')
    # 48 kHz / 30 fps = exactly 1600 samples per timeline frame.
    sr=48000;total=60*sr;lo=start*1600;hi=end*1600
    chain=f'aresample={sr},atrim=end_sample={total},asetpts=PTS-STARTPTS,volume=-8.54dB,afade=t=in:ss=0:ns=8640,afade=t=out:ss={total-8640}:ns=8640,atrim=start_sample={lo}:end_sample={hi},asetpts=PTS-STARTPTS'
    dest=a.out.resolve();check(dest not in (a.video.resolve(),a.music.resolve()),'Refuse input overwrite');dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        temp=pathlib.Path(tmp)/'mux.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(a.video),'-i',str(a.music),'-map','0:v:0','-map','1:a:0','-c:v','copy','-af',chain,'-c:a','aac','-b:a','320k','-ar',str(sr),'-video_track_timescale','90000','-movflags','+faststart',str(temp)],check=True)
        st2,pk2,fps2,n2=video(temp)
        check((fps2,n2,st2['extradata_hash'])==(fps,n,st['extradata_hash']),'Video format changed')
        check([k['data_hash'] for k in pk2]==[k['data_hash'] for k in pk],'Video packet payload changed')
        au,_=probe(temp,'a:0');check(au['codec_name']=='aac' and int(au['sample_rate'])==sr,'Audio codec contract')
        check(int(au['start_pts'])==0,'Audio start is not zero')
        ad=Fraction(int(au['duration_ts']))*Fraction(au['time_base']);want=Fraction(hi-lo,sr)
        check(abs(ad-want)<=Fraction(1,1000),'Audio stream duration differs by more than 1ms')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(temp),'-f','null','-'],check=True)
        stats=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(temp),'-map','0:a:0','-af','astats=metadata=0:reset=0','-f','null','-'],capture_output=True,text=True,check=True).stderr
        peaks=[float(x) for x in re.findall(r'Peak level dB:\s*(-?[\d.]+)',stats)];check(peaks and max(peaks)<0,'Decoded audio clipped or peak check missing')
        temp.replace(dest)
    result={'status':'PRIVATE_MUX_TECHNICAL_PASS_NOT_ART_APPROVAL','mode':a.mode,'source_revision':source,'start':start,'end':end,'frames':n,'fps':str(fps),'duration_seconds':float(want),'sha256':digest(dest),'silent_sha256':r['sha256'],'music_sha256':MUSIC_SHA,'video_packet_hashes_preserved':True,'video_pts_dts_preserved':True,'audio_codec':'AAC','requested_bitrate_kbps':320,'measured_bitrate_bps':au.get('bit_rate'),'audio_sample_rate':sr,'audio_duration_seconds':float(ad),'gain_db':-8.54,'fade_seconds':.18,'decoded_peak_dbfs':max(peaks),'full_decode_pass':True,'hero_global_frame':882,'hero_global_seconds':29.4,'audio_qa_scope':'Technical only; no listening or visual approval.'}
    dest.with_suffix('.receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
