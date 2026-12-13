"""Post-render evidence from the actual encoded candidate, not visual approval."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageStat
import subprocess,json,re,hashlib
p=Path('output');v=p/'KAY_HAMMER_CANDIDATE.mp4';q=p/'review';q.mkdir(exist_ok=True)
def run(a):
    return subprocess.run(a,check=True,capture_output=True,text=True)
# Exact half-second cadence at 60 fps, 84 samples across the full timeline.
run(['ffmpeg','-nostdin','-v','error','-i',str(v),'-vf',r'select=not(mod(n\,30)),scale=216:384:flags=lanczos','-fps_mode','vfr',str(q/'sample_%03d.png')])
samples=sorted(q.glob('sample_*.png'));assert len(samples)==84,len(samples)
for start in range(0,len(samples),12):
    board=Image.new('RGB',(6*220,2*407),'#111317');d=ImageDraw.Draw(board)
    for j,path in enumerate(samples[start:start+12]):
        x=(j%6)*220+2;y=(j//6)*407
        with Image.open(path) as im:board.paste(im.convert('RGB'),(x,y+18))
        d.text((x+2,y+3),f'{(start+j)*.5:05.1f}s',fill='#E6E8EE')
    board.save(q/f'board_{start//12+1:02d}.jpg',quality=93)
for x in samples:x.unlink()
log=run(['ffmpeg','-nostdin','-hide_banner','-i',str(v),'-vn','-af','loudnorm=I=-15:TP=-1.5:LRA=7:print_format=json','-f','null','-']).stderr
audio=json.loads(re.findall(r'\{\s*"input_i"[\s\S]*?\}',log)[-1])
assert -19<=float(audio['input_i'])<=-13,audio
assert float(audio['input_tp'])<=-.7,audio
report={'samples_reviewable':84,'audio_encoded':audio,'artistic_status':'NOT_AUTO_APPROVED','note':'Inspect all review boards and the complete video against Kay V5 and the supplied visual reference.'}
(q/'encoded_qa.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
