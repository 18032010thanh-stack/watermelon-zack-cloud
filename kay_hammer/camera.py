"""Camera framing and finished-lane grading of native Blender frames, no generated graphics."""
from PIL import Image,ImageEnhance
from pathlib import Path
import json, math
P=Path('output');r=json.loads((P/'receipt.json').read_text())
def cl(x):return max(0,min(1,x))
def curve(keys,t):
    if t<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:
            u=cl((t-a)/(b-a));return x+(y-x)*u*u*(3-2*u)
    return keys[-1][1]
ZOOM=[
[(0,1),(3,1),(4.1,1.09),(7.8,1.12),(9.6,1.13),(10.6,1.05),(16,1.05),(18.4,1.12),(21,1.06),(26.5,1.12),(28.7,1.14),(29.0,1.37),(30,1.28),(31.6,1),(41.8,1)],
[(0,1.04),(2.4,1.09),(4.8,1.1),(9.5,1.05),(14.7,1.08),(18.8,1.09),(19.55,1),(41.8,1)],
[(0,1),(6.0,1.06),(8.0,1.12),(11.5,1.07),(15.6,1),(41.8,1)],
[(0,1),(7.8,1.02),(9.4,1.16),(13.7,1.16),(16.8,1.04),(24,1.05),(25.6,1),(41.8,1)]]
FIN=[42,23.3,20.6,30.4];HS=[379,377,375,378]
for item in r['states']:
    n=item['frame'];t=n/60;path=P/f'{n:06d}.png'
    if not path.exists():continue
    im=Image.open(path).convert('RGB');top=205
    for i,h in enumerate(HS):
        box=(54,top+52,1026,top+h-5);room=im.crop(box);w,h0=room.size
        z=curve(ZOOM[i],t)
        if z>1.0001:
            cw=w/z;ch=h0/z
            # Follow the actual actor. Floor anchoring protects ground contact;
            # for ladder close-ups, keep the control and head within the crop.
            x=item['states'][i]['x']-54
            focus=.58*x+.42*w/2
            left=max(0,min(w-cw,focus-cw/2))
            high=(i==0 and 21<t<31.8)
            upper=0 if high else h0-ch
            room=room.transform((w,h0),Image.Transform.EXTENT,(left,upper,left+cw,upper+ch),resample=Image.Resampling.BICUBIC)
        if i and t>FIN[i]:
            f=1-.54*curve([(FIN[i],0),(FIN[i]+.55,1)],t)
            room=ImageEnhance.Brightness(room).enhance(f)
        im.paste(room,box[:2]);top+=h+2
    im.save(path,compress_level=2)
r['post_camera']={'method':'crop and grade actual Blender frames only','zoom_curves':ZOOM,'finished_lane_grade':.46}
(P/'receipt.json').write_text(json.dumps(r,indent=2))
