"""Only opening CCTV shot receives fictional OSD and tracked subtle red tint."""
import sys,json,datetime
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
src,dst,timing,tracking=map(Path,sys.argv[1:])
dst.mkdir(parents=True,exist_ok=True)
t=json.loads(timing.read_text());eye=json.loads(tracking.read_text());end=t['shots'][0]['frame_end']
clock=datetime.datetime(2024,11,17,2,13,0)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',17);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',14)
for p in sorted(src.glob('k_*.png')):
    f=int(p.stem.split('_')[-1]);im=Image.open(p).convert('RGB')
    if f<=end:
        a=np.asarray(im.convert('L'),dtype=np.float32);rng=np.random.default_rng(213000+f)
        a=np.clip(a*.94+5+rng.normal(0,1.8,a.shape),0,255);a[1::3,:]*=.965
        rgb=np.repeat(a[:,:,None],3,axis=2)
        # Restrained small red tint on projected eye centers; review actual alignment.
        row=eye.get(str(f),{});strength=min(1,max(0,(f-45)/18))*float(row.get('strength',0));h,w=a.shape
        yy,xx=np.ogrid[:h,:w]
        # V4 frame45 actual face zoom showed bone-head projections on cheeks.
        # Stable fully bent pose, fixed camera: calibrate visible eye centers against
        # that rendered frame. Use resolution-independent offsets and restrict to
        # fully settled pose. Must re-review after blink-shape change.
        offsets=[(-1.2/540,-7.4/960),(.5/540,-6.2/960)]
        for (x,y),(dx,dy) in zip(row.get('uv',[]),offsets):
            mask=np.exp(-((xx-(x+dx)*w)**2+(yy-(y+dy)*h)**2)/(2*.9**2))*strength
            rgb[:,:,0]+=37*mask;rgb[:,:,1]-=9*mask;rgb[:,:,2]-=9*mask
        im=Image.fromarray(np.clip(rgb,0,255).astype(np.uint8));d=ImageDraw.Draw(im)
        stamp=clock+datetime.timedelta(seconds=(f-1)//30)
        d.text((18,26),stamp.strftime('%Y-%m-%d %H:%M:%S'),font=font,fill='white',stroke_width=1,stroke_fill='#151515')
        d.text((18,54),'CAM 01 / KITCHEN',font=small,fill='white',stroke_width=1,stroke_fill='#151515')
        d.text((im.width-60,54),'REC',font=small,fill='white')
    im.save(dst/p.name)
print('CCTV ends at frame',end,'; subsequent frames cinematic only')
