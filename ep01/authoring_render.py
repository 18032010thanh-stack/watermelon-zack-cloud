"""Non-production full-story animatic; never substitutes for Blender/G3 evidence."""
import hashlib,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from render import assemble_canvas
from canvas import raster_debug
from ep01_contract import FRAME_COUNT,REVISION
DEST=Path('authoring_animatic_r04')
def one(f):
    p=DEST/f'frame_{f:06d}.png'
    old=Path('authoring_animatic_r03')/p.name
    if old.is_file() and (f<=838 or f>=1030) and (f<=155 or f>=275):
        if not p.exists():p.hardlink_to(old)
        return {'source_frame':f,'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'reuse':'r03 debug raster; r04 change inactive outside(838,1030)'}
    c,s=assemble_canvas(f)
    raster_debug(c,p,width=540,supersample=1)
    return {'source_frame':f,'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
if __name__=='__main__':
    DEST.mkdir(exist_ok=True);start=time.monotonic();rows=[]
    meta={'revision':REVISION,'label':'AUTHORING_ANIMATIC_NOT_BLENDER_NOT_G3_NOT_FINAL','render_engine':'PIL_AUTHORING_PROOF','width':540,'height':960,'fps':30,'supersample':1,'frames':rows}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row in pool.map(one,range(FRAME_COUNT),chunksize=3):
            rows.append(row)
            if len(rows)%30==0:
                (DEST/'render_manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
                print(json.dumps({'frames':len(rows),'seconds':round(time.monotonic()-start,1)}),flush=True)
    meta['frame_count']=len(rows);meta['seconds']=time.monotonic()-start;meta['status']='AUTHORING_ONLY'
    (DEST/'render_manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('AUTHORING_COMPLETE',flush=True)
