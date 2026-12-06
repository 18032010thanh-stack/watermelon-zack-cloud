"""Render-evidence assembly only: hold source key pose images until next key.
This is a blocking animatic, not continuous motion or final footage."""
import json,sys,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
out=Path(sys.argv[1]);ep=sys.argv[2];voice=Path(sys.argv[3])
f=json.loads((out/'blocking-frames.json').read_text())
assert f[0]==1 and f[-1]==600 and all(1<=n<=600 for n in f)
imgs=out/'processed';imgs.mkdir(exist_ok=True)
lst=[]
for i,n in enumerate(f):
    p=imgs/f'k_{n:04d}.png';assert p.is_file(),p
    lst.append(f"file '{p.resolve()}'")
    end=f[i+1] if i+1<len(f) else 601
    lst.append(f'duration {(end-n)/30:.9f}')
lst.append(f"file '{(imgs/f'k_{f[-1]:04d}.png').resolve()}'")
(out/'concat.txt').write_text('\n'.join(lst)+'\n')
subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-f','concat','-safe','0','-i',str(out/'concat.txt'),'-i',str(voice/'vo.wav'),'-t','20','-vf','fps=30,format=yuv420p','-c:v','libx264','-crf','20','-c:a','aac',str(out/'blocking-animatic.mp4')],check=True)
w,h=216,384;cols=6
sheet=Image.new('RGB',(cols*w,((len(f)+cols-1)//cols)*(h+24)),(20,20,20));d=ImageDraw.Draw(sheet)
for i,n in enumerate(f):
    x=i%cols*w;y=i//cols*(h+24)
    im=Image.open(imgs/f'k_{n:04d}.png').convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
    sheet.paste(im,(x,y));d.text((x+5,y+h+4),f'f{n:04d} | {(n-1)/30:.2f}s',fill='white')
sheet.save(out/'blocking-sheet.jpg',quality=94)
print(ep,len(f),'rendered key poses; 20s held-frame animatic; motion NOT approved')
