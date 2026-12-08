"""Quantify existing benchmark differences; no Blender render here."""
import json,math,statistics,sys
from pathlib import Path
from PIL import Image,ImageChops
import numpy as np
import parallel as rc
import rc3

def main(root):
    files={}
    for f in Path(root).glob('*/benchmark.json'):
        m=rc.read_json(f)
        for frame in m['frames']:
            key=(m['episode'],m['variant'],frame)
            assert key not in files
            files[key]=f.parent/'post'/f'k_{frame:04d}.png'
            assert rc.sha(files[key])==m['hashes'][str(frame)]
    assert len(files)==288
    out=Path('report');out.mkdir(exist_ok=True);summary={}
    for ep in 'CD':
        frames=sorted(f for e,v,f in files if e==ep and v=='A');assert len(frames)==48
        scored=[]
        for v in 'BC':
            rows=[]
            for f in frames:
                a=np.asarray(Image.open(files[(ep,'A',f)]).convert('RGB'),dtype=np.float32)
                b=np.asarray(Image.open(files[(ep,v,f)]).convert('RGB'),dtype=np.float32)
                assert a.shape==b.shape==(640,360,3)
                d=np.abs(a-b);mse=float(np.mean(d*d))
                row=dict(frame=f,mae=float(d.mean()),rmse=math.sqrt(mse),psnr=None if mse==0 else 20*math.log10(255/math.sqrt(mse)),changed_pixel_pct=float(np.mean(np.any(d>0,axis=2))*100),over_8_pixel_pct=float(np.mean(np.any(d>8,axis=2))*100),over_32_pixel_pct=float(np.mean(np.any(d>32,axis=2))*100))
                rows.append(row);scored.append((row['rmse'],v,f))
            summary[ep+v]=dict(frames=len(rows),exact=sum(r['rmse']==0 for r in rows),median_mae=statistics.median(r['mae'] for r in rows),max_mae=max(r['mae'] for r in rows),min_psnr=min((r['psnr'] for r in rows if r['psnr'] is not None),default=None),max_over_8_pixel_pct=max(r['over_8_pixel_pct'] for r in rows),max_over_32_pixel_pct=max(r['over_32_pixel_pct'] for r in rows),rows=rows)
        # Worst differences from each candidate, actual pixels not generated imagery.
        canvas=Image.new('RGB',(360*3,640*4))
        for i,v in enumerate('BC'):
            picks=sorted((x for x in scored if x[1]==v),reverse=True)[:2]
            for j,(_,_,f) in enumerate(picks):
                a=Image.open(files[(ep,'A',f)]).convert('RGB');b=Image.open(files[(ep,v,f)]).convert('RGB')
                diff=ImageChops.difference(a,b).point(lambda x:min(255,x*4))
                for k,img in enumerate((a,b,diff)):canvas.paste(img,(k*360,(i*2+j)*640))
        canvas.save(out/f'{ep}-worst-A-candidate-difference.jpg',quality=92)
    rc3.atomic_json(out/'quality.json',summary)
    print(json.dumps({k:{kk:vv for kk,vv in v.items() if kk!='rows'} for k,v in summary.items()},indent=2))
    print('QUALITY_DIAGNOSTIC_ONLY: no visual pass, no threshold assumed')
if __name__=='__main__':main(sys.argv[1])
