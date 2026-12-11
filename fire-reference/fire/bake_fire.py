"""Create deterministic numeric snapshots for shared clock/shard independence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from motion_fire import pose_at

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--end',type=int,default=2910)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    manifest={'schema':1,'fps':60,'start':a.start,'end_exclusive':a.end,'lanes':{},
              'commit':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID')}
    for lane in ('madness','obsession','discipline','motivation'):
        snapshots=[pose_at(lane,i/60) for i in range(a.start,a.end)]
        content=json.dumps(snapshots,separators=(',',':'),allow_nan=False).encode()
        dest=a.output/(lane+'.json');dest.write_bytes(content)
        manifest['lanes'][lane]={'file':dest.name,'sha256':hashlib.sha256(content).hexdigest(),'frames':len(snapshots)}
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))

if __name__=='__main__': main()
