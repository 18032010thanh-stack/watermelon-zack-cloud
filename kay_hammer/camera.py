"""Lane-specific virtual camera on native Blender frames; preserves header and floor contact."""
from PIL import Image
from pathlib import Path
import json, math, ast
P=Path('output');r=json.loads((P/'receipt.json').read_text())
def cl(x):return max(0,min(1,x))
def curve(keys,t):
    if t<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:
            u=cl((t-a)/(b-a));return x+(y-x)*u*u*(3-2*u)
    return keys[-1][1]
ZOOM=[
[(0,1),(1,1),(3.2,1.08),(6.7,1.10),(8.5,1.18),(9.65,1.17),(10.6,1.05),(13.6,1.07),(14.45,1.08),(14.82,1.19),(16,1.05),(18.4,1.12),(21,1.03),(24.5,1.13),(28.7,1.14),(29.05,1.38),(30.4,1.26),(31.8,1),(35.9,1),(38.6,1.13),(41.8,1.13)],
[(0,1),(2.4,1.09),(4.8,1.17),(9.5,1.12),(14.7,1.10),(17.5,1.15),(19.55,1),(21.5,1),(23.3,1.15),(41.8,1.15)],
[(0,1),(5.5,1.09),(7.4,1.19),(9.1,1.10),(10.6,1.12),(13.9,1.10),(15.6,1),(18.9,1),(20.6,1.15),(41.8,1.15)],
[(0,1),(2,1.09),(4.4,1),(8.65,1.05),(9.35,1.20),(13.7,1.20),(16.8,1.08),(24,1.10),(25.6,1),(29,1),(30.4,1.15),(41.8,1.15)]]
FIN=[42,23.3,20.6,30.4];HS=[379,377,375,378]
tree=ast.parse(Path(__file__).with_name('render.py').read_text())
press=next(ast.literal_eval(v.value) for v in tree.body if isinstance(v,ast.Assign) and len(v.targets)==1 and isinstance(v.targets[0],ast.Name) and v.targets[0].id=='PRESS')
impacts=[[a for a,b in p if b==2] for p in press]
for item in r['states']:
    n=item['frame'];t=n/60;path=P/f'{n:06d}.png'
    if not path.exists():continue
    im=Image.open(path).convert('RGB');top=205
    for i,h in enumerate(HS):
        box=(54,top+52,1026,top+h-5);room=im.crop(box);w,h0=room.size
        z=curve(ZOOM[i],t)
        x=item['states'][i]['x']-54
        ages=[t-a for a in impacts[i] if 0<=t-a<=.20]
        shake=0
        if ages:
            age=min(ages);shake=2.3*math.sin(age*108)*math.exp(-age*22)
            z=max(z,1.015)
        if z>1.0001:
            cw=w/z;ch=h0/z
            # Actively frame the character and mechanical contact; after crossing,
            # ease to the actual open exit. Do not pan labels, header or other lanes.
            if i and t>=FIN[i]-.3:focus=.85*x+.15*896
            elif i==0 and 21<t<31.8:focus=.78*x+.22*480
            else:focus=.70*x+.30*w/2
            left=max(0,min(w-cw,focus-cw/2+shake))
            high=(i==0 and 21<t<31.8)
            upper=(0 if high else h0-ch)
            upper=max(0,min(h0-ch,upper+shake*.6))
            room=room.transform((w,h0),Image.Transform.EXTENT,(left,upper,left+cw,upper+ch),resample=Image.Resampling.BICUBIC)
        im.paste(room,box[:2]);top+=h+2
    im.save(path,compress_level=2)
r['post_camera']={'method':'crop actual Blender geometry only; impact-timed shake and character/exit framing','zoom_curves':ZOOM,'finished_lane_grade':1}
(P/'receipt.json').write_text(json.dumps(r,indent=2))
