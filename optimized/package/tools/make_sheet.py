import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
folder,plan,out=map(Path,sys.argv[1:])
ids=json.loads(plan.read_text())['still_frames']
w,h,label=180,320,24
im=Image.new('RGB',(w*4,(h+label)*((len(ids)+3)//4)),(24,24,24));d=ImageDraw.Draw(im)
for i,f in enumerate(ids):
    x,y=i%4*w,i//4*(h+label)
    with Image.open(folder/f'k_{f:04}.png') as p:
        p=p.convert('RGB');p.thumbnail((w,h));im.paste(p,(x,y))
    d.text((x+4,y+h+3),f'S{i+1:02} / frame {f}',fill='white')
im.save(out,quality=92)
