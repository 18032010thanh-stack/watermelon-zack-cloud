"""One GitHub proof frame: four Blender lane renders, then exact canvas assembly."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from compose_fire import compose,LANES

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frame',type=int,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--samples',type=int,default=16)
    a=p.parse_args()
    output=a.output.resolve(); output.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    for lane in LANES:
        subprocess.run(['blender','-b','--factory-startup','-t','2','--python',str(ROOT/'fire/render_lane.py'),
            '--','--lane',lane,'--frames',str(a.frame),'--output',str(output/'lanes'/lane),
            '--samples',str(a.samples)],check=True)
    result=compose(a.frame,{lane:output/'lanes'/lane/f'frame_{a.frame:06d}.png' for lane in LANES},
                   output/f'FIRE_F{a.frame:06d}.png')
    receipt={'task':'fire-reference-20261211','source_frame':a.frame,'time_s':a.frame/60,
      'width':1080,'height':1920,'render_host':'GitHub Actions','commit':os.environ.get('GITHUB_SHA'),
      'run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),
      'elapsed_s':round(time.monotonic()-started,3),'file':result.name,
      'sha256':hashlib.sha256(result.read_bytes()).hexdigest(),
      'font_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/usr/share/fonts/truetype/dejavu').glob('DejaVuSans*.ttf')},
      'audio':'not included in image proof','quality_status':'AWAITING_VISUAL_REVIEW'}
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
