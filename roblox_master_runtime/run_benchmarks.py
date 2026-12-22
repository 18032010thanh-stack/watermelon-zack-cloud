"""Render bounded module fixtures, verify bytes/matrices, and optionally assemble a real diagnostic motion clip."""
from __future__ import annotations
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
import core,quality,audio
from build_benchmarks import build

def run(a):
 root=Path(__file__).resolve().parent;out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);author=a.author.resolve();project=a.project.resolve()
 build(project,author,out/'bakes');bake=out/'bakes'/f'{a.shot}.json';d=json.loads(bake.read_text());n=len(d['frames'])
 frame_ids=list(range(1,n+1,2)) if a.motion else sorted({1,(n+1)//2,n}); folder=out/a.shot;folder.mkdir(exist_ok=False)
 files=[bake,*root.glob('*.py'),project/'scene'/'render_r01.py'];frozen={str(p):quality.sha(p) for p in files}
 env=dict(os.environ,MASTER_R01_ROOT=str(project));cmd=[a.blender,'-b','-t',str(a.threads),'--factory-startup','--python-exit-code','1','--python',str(root/'render_master.py'),'--','--author-root',str(author),'--proof','story','--bake',str(bake),'--outdir',str(folder),'--res',a.res,'--samples',str(a.samples),'--quality','preview','--frame-list',','.join(map(str,frame_ids))]
 with (out/'blender.log').open('w') as log:subprocess.run(cmd,check=True,env=env,stdout=log,stderr=subprocess.STDOUT)
 if any(quality.sha(p)!=h for p,h in frozen.items()):raise RuntimeError('Input changed during render')
 report=quality.verify(bake,folder,frame_ids,root/'master_adapter.py')
 if a.motion:
  seq=out/'sequence';seq.mkdir()
  for i,f in enumerate(frame_ids):shutil.copyfile(folder/f'{f:04}.png',seq/f'{i:04}.png')
  wav=out/'foley.wav';audio.mix(bake,author,wav);movie=out/'MASTER_MOTION_TEST_15FPS.mp4'
  subprocess.run(['ffmpeg','-v','error','-y','-framerate','15','-i',str(seq/'%04d.png'),'-i',str(wav),'-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(movie)],check=True)
  subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True);report['video']=str(movie.name);report['video_sha256']=quality.sha(movie);report['video_fps']=15;report['video_duration']=n/30
 (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--project',type=Path,required=True);p.add_argument('--author',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--shot',choices=['MOTION','ATTACH','RAIN','STEAM'],required=True);p.add_argument('--motion',action='store_true');p.add_argument('--blender',default='blender');p.add_argument('--res',default='360x640');p.add_argument('--samples',type=int,default=8);p.add_argument('--threads',type=int,default=4);run(p.parse_args())
