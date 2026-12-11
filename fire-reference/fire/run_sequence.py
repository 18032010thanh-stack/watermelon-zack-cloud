"""Render an exact contiguous source-frame interval and encode it independently."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image
from compose_fire import compose,LANES

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--start',type=int,required=True)
    p.add_argument('--end',type=int,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--stride',type=int,default=1)
    p.add_argument('--bake',type=Path)
    a=p.parse_args()
    assert 0<=a.start<a.end<=2910
    assert a.stride in (1,2,3,5,6)
    frames=list(range(a.start,a.end,a.stride))
    fps=60/a.stride
    assert fps.is_integer()
    fps=int(fps)
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    deliver=output/'deliver';deliver.mkdir(exist_ok=True)
    started=time.monotonic()
    frame_arg=','.join(map(str,frames))
    for lane in LANES:
        subprocess.run(['blender','-b','--factory-startup','-t','2','--python',str(ROOT/'fire/render_lane.py'),
          '--','--lane',lane,'--frames',frame_arg,'--output',str(output/'lanes'/lane),
          '--samples',str(a.samples)]+(['--bake',str(a.bake.resolve())] if a.bake else []),check=True)
    for n,frame in enumerate(frames):
        paths={lane:output/'lanes'/lane/f'frame_{frame:06d}.png' for lane in LANES}
        for lane,png in paths.items():
            r=json.loads(png.with_suffix('.json').read_text())
            assert r['lane']==lane and r['source_frame']==frame
            assert r['commit']==os.environ.get('GITHUB_SHA')
            assert str(r['run_id'])==str(os.environ.get('GITHUB_RUN_ID'))
            assert r['sha256']==hashlib.sha256(png.read_bytes()).hexdigest()
        compose(frame,paths,output/'assembled'/f'{n:06d}.png')
    movie=deliver/f'FIRE_{a.start:06d}_{a.end:06d}_{fps}fps.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(fps),
      '-start_number','0','-i',str(output/'assembled'/'%06d.png'),'-frames:v',str(len(frames)),
      '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
      '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-r',str(fps),
      '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
      '-movie_timescale','60000','-video_track_timescale','60000',
      '-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
    video=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert int(video['nb_read_frames'])==len(frames)
    assert (video['width'],video['height'])==(1080,1920)
    assert video['r_frame_rate']==str(fps)+'/1'
    assert video['avg_frame_rate']==str(fps)+'/1'
    subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
    # Actual exported proof images accompany every clip and are available for chat.
    for n in sorted(set([0,len(frames)//2,len(frames)-1])):
        with Image.open(output/'assembled'/f'{n:06d}.png') as im:
            im.save(deliver/f'FIRE_F{frames[n]:06d}.png')
    receipt={'task':'fire-reference-20261211','start_frame':a.start,'end_frame_exclusive':a.end,
       'source_frames':frames,'output_frame_count':len(frames),'fps':fps,
       'source_fps':60,'preview_stride':a.stride,'width':1080,'height':1920,
       'render_host':'GitHub Actions','commit':os.environ.get('GITHUB_SHA'),
       'run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),
       'elapsed_s':round(time.monotonic()-started,3),'video_sha256':hashlib.sha256(movie.read_bytes()).hexdigest(),
       'file':movie.name,'decode':'PASS','audio':'silent visual review','user_quality_approval':False}
    task=json.loads((ROOT/'reference_task.json').read_text())
    if task['mode']=='patch':
        patch_task=json.loads((ROOT/'patch_task.json').read_text())
        assert patch_task['patch_interval']==[a.start,a.end] and a.stride==1
        raw_dir=deliver/'raw_patch_frames';raw_dir.mkdir(exist_ok=True)
        entries=[]
        for n,frame in enumerate(frames):
            target=raw_dir/f'FIRE_F{frame:06d}.png'
            shutil.copyfile(output/'assembled'/f'{n:06d}.png',target)
            entries.append({'source_frame':frame,'file':target.name,
                'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'width':1080,'height':1920})
        raw_manifest={'task':receipt['task'],'commit':receipt['commit'],'run_id':receipt['run_id'],
            'run_attempt':receipt['run_attempt'],
            'start_frame':a.start,'end_frame_exclusive':a.end,'frames':entries}
        raw_path=raw_dir/'manifest.json'
        raw_path.write_text(json.dumps(raw_manifest,indent=2)+'\n')
        receipt['raw_patch_manifest']='raw_patch_frames/manifest.json'
        receipt['raw_patch_manifest_sha256']=hashlib.sha256(raw_path.read_bytes()).hexdigest()
        receipt['patch_task_sha256']=hashlib.sha256((ROOT/'patch_task.json').read_bytes()).hexdigest()
        shutil.copyfile(ROOT/'patch_task.json',deliver/'patch_task.json')
    (deliver/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (deliver/'ffprobe.json').write_text(json.dumps(probe,indent=2)+'\n')
    print('FIRE_SEQUENCE_COMPLETE '+json.dumps({k:v for k,v in receipt.items() if k!='source_frames'}),flush=True)

if __name__=='__main__':main()
