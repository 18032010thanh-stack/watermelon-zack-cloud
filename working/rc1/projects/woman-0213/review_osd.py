"""Deterministic fictional analog CCTV OSD and night treatment.
Keep original rendered frames for clean QA; output a separate sequence.
"""
import sys,json,datetime
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
src,dst,timing,plan=map(Path,sys.argv[1:]);dst.mkdir(parents=True,exist_ok=True)
t=json.loads(timing.read_text());p=json.loads(plan.read_text())
starts={s['id']:s['frame_start'] for s in t['shots']}
segments=[(starts[r['from']],datetime.datetime.fromisoformat(r['date']+'T'+r['clock']),r['mode']) for r in p['recordings']]
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
font=ImageFont.truetype(fontpath,17);small=ImageFont.truetype(fontpath,14)
frames=sorted(int(x.stem.split('_')[-1]) for x in src.glob('k_*.png'))
assert frames and all(1<=f<=600 for f in frames)
for f in frames:
    start,clock,mode=max((r for r in segments if r[0]<=f),key=lambda r:r[0])
    stamp=clock+datetime.timedelta(seconds=(f-start)//30)
    im=Image.open(src/f'k_{f:04d}.png').convert('L')
    a=np.asarray(im,dtype=np.float32);rng=np.random.default_rng(213000+f)
    # Modest low-light texture; never hide the subject with strong glitches.
    a=np.clip(a*.94+5+rng.normal(0,1.8,a.shape),0,255)
    a[1::3,:]*=.965
    if 315<=f<=326:
        y=(f*21)%a.shape[0];a[y:y+5]*=.90
    im=Image.fromarray(a.astype(np.uint8)).convert('RGB')
    d=ImageDraw.Draw(im)
    def label(x,y,text,ft=font):
        d.text((x,y),text,font=ft,fill=(236,236,236),stroke_width=1,stroke_fill=(15,15,15))
    label(18,26,stamp.strftime('%Y-%m-%d %H:%M:%S'))
    label(18,54,'CAM 01 / KITCHEN',small);label(im.width-60,54,'REC',small)
    # Keep counter clear of lower-third captions.
    label(18,77,f'{(f-start)//1800:02d}:{((f-start)//30)%60:02d}',small)
    im.save(dst/f'k_{f:04d}.png')
print('Processed sampled review frames; OSD clock anchored to full timeline')
