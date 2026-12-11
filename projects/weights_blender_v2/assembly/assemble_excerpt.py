#!/usr/bin/env python3
"""Assemble one explicit continuous reviewed-source range, never a full-film claim."""
from __future__ import annotations
import argparse,json,os,subprocess,tempfile
from pathlib import Path
from assemble_verified import audit,sha,write,FPS

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--range',required=True,help='Source first:end, end excluded')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args();m=json.loads(a.manifest.read_text())
    report,frames=audit(m);first,end=map(int,a.range.split(':'))
    if not 0<=first<end<=26754:raise ValueError('Invalid source range')
    if report['technical_problems']:raise ValueError(report['technical_problems'])
    if sorted(frames)!=list(range(first,end)):
        raise ValueError('Excerpt requires exactly its continuous source range, with no gaps or extra frames')
    audio=Path(m['english_audio']['file']).resolve()
    if sha(audio)!=m['english_audio']['sha256']:raise ValueError('English audio master changed')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='excerpt-',dir=a.output.parent) as tmp:
        for f,path in frames.items():os.symlink(path,Path(tmp)/f'F{f:06d}.png')
        subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-start_number',str(first),
            '-i',str(Path(tmp)/'F%06d.png'),'-ss',f'{first/FPS:.9f}','-i',str(audio),
            '-map','0:v:0','-map','1:a:0','-frames:v',str(end-first),'-t',f'{(end-first)/FPS:.9f}',
            '-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-c:a','aac','-b:a','192k','-ar','44100','-movflags','+faststart',str(a.output)],check=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(a.output),'-f','null','-'],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(a.output)]))
    video=next(s for s in probe['streams'] if s['codec_type']=='video')
    sound=next(s for s in probe['streams'] if s['codec_type']=='audio')
    assert int(video['nb_read_frames'])==end-first and video['avg_frame_rate']=='30/1'
    assert [video['width'],video['height']]==m['resolution']
    assert abs(float(sound['duration'])-(end-first)/FPS)<1/FPS
    result={'source_range':[first,end],'frames':end-first,'fps':30,'resolution':m['resolution'],
        'duration_seconds':(end-first)/FPS,'audio_source_range_seconds':[first/FPS,end/FPS],
        'english_audio_master_sha256':m['english_audio']['sha256'],'audio_duration_seconds':float(sound['duration']),
        'output':str(a.output.resolve()),'sha256':sha(a.output),'bytes':a.output.stat().st_size,
        'full_decode':'PASS','tasks':report['tasks'],'visual_approved':False,'full_film_complete':False,
        'scope':'Short source-aligned production excerpt; image and motion comparison remains required.'}
    write(a.receipt,result);print(json.dumps(result,indent=2))

if __name__=='__main__':main()
