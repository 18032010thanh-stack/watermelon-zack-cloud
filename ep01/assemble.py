"""Encode verified absolute-frame EP01 image sequences with separate audio."""
import argparse, hashlib, json, subprocess
from pathlib import Path
from ep01_contract import FRAME_COUNT, FPS

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--frames',type=Path,required=True);ap.add_argument('--audio',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--start',type=int,default=0);ap.add_argument('--end-exclusive',type=int,default=FRAME_COUNT);ap.add_argument('--label',default='PREVIEW_NOT_APPROVED_FINAL');args=ap.parse_args()
    n=args.end_exclusive-args.start
    assert n>0 and 0<=args.start<args.end_exclusive<=FRAME_COUNT
    expected=[args.frames/f'frame_{i:06d}.png' for i in range(args.start,args.end_exclusive)]
    missing=[str(p) for p in expected if not p.is_file()]
    if missing:raise ValueError('Missing exact frames: '+','.join(missing[:10]))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    duration=n/FPS;offset=args.start/FPS
    cmd=['ffmpeg','-hide_banner','-loglevel','warning','-y','-framerate',str(FPS),'-start_number',str(args.start),'-i',str(args.frames/'frame_%06d.png'),'-ss',f'{offset:.9f}','-i',str(args.audio),'-map','0:v:0','-map','1:a:0','-frames:v',str(n),'-t',f'{duration:.9f}','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p','-c:v','libx264','-crf','16','-preset','slow','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-c:a','aac','-b:a','192k','-ac','2','-ar','48000','-af',f'atrim=duration={duration:.9f},asetpts=PTS-STARTPTS','-movflags','+faststart+write_colr','-metadata','title=EP01 — Discipline and Motivation','-metadata',f'comment={args.label}',str(args.output)]
    subprocess.run(cmd,check=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(args.output),'-f','null','-'],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(args.output)]))
    video=next(s for s in probe['streams'] if s['codec_type']=='video');audio=next(s for s in probe['streams'] if s['codec_type']=='audio')
    assert int(video['nb_read_frames'])==n
    assert video['r_frame_rate']=='30/1'
    assert video['codec_name']=='h264' and video['pix_fmt']=='yuv420p'
    assert all(video[k]=='bt709' for k in ['color_space','color_transfer','color_primaries'])
    assert video['color_range']=='tv' and video['sample_aspect_ratio']=='1:1'
    assert abs(float(video['duration'])-duration)<.001
    assert abs(float(audio.get('start_time',0)))<.05
    assert abs(float(audio['duration'])-duration)<.05
    result={'status':'TECHNICAL_PASS','quality_approval':'NOT_ASSERTED','label':args.label,'frame_range':[args.start,args.end_exclusive],'frame_count':n,'fps':FPS,'duration':duration,'sha256':hashlib.file_digest(args.output.open('rb'),'sha256').hexdigest(),'audio_source_sha256':hashlib.file_digest(args.audio.open('rb'),'sha256').hexdigest(),'full_decode':'PASS','probe':probe}
    args.output.with_suffix('.verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='probe'},indent=2))

if __name__=='__main__':main()
