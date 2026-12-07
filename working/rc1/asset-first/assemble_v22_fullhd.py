"""Assemble V2.2 from native postprocessed frames; fail closed on missing assets."""
import json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
p=Path('evidence');p.mkdir(exist_ok=True)
t=json.loads(Path('inputs/edit/timeline.json').read_text())
assert t['status']=='V22_EDITORIAL_CANDIDATE_NOT_APPROVED'
assert t['fps']==30 and t['frames']==1433
groups=[(732,776,1),(1,50,46),(85,161,96),(162,209,173),(210,240,221),(520,600,252),(601,645,1051),(646,731,1546),(777,839,1738)]
pools={k:{} for k in ['base','knife','tissue','eye','reaction','payoff']}
def insert(kind,n,f):
    assert n not in pools[kind],(kind,n,f)
    pools[kind][n]=f
for folder in Path('inputs/base').iterdir():
    for f in folder.rglob('k_*.png'):
        n=int(f.stem[2:])
        if folder.name.startswith(('fullhd-character-','fullhd-seam-')):
            n=next(start+n-a for a,b,start in groups if a<=n<=b)
        insert('base',n,f)
for folder in Path('inputs/delta').iterdir():
    kind=folder.name.removeprefix('v22-hd-').split('-')[0]
    assert kind in pools and kind!='base',folder
    if kind in ('knife','tissue','eye'):
        for f in folder.glob('post/motion_*.png'):insert(kind,int(f.stem.split('_')[-1])+1,f)
    else:
        for f in folder.glob('post/k_*.png'):insert(kind,int(f.stem[2:]),f)
mapping=[]
for shot in t['shots']:
    lo,hi,n=(shot[k] for k in ('source_first','source_last','output_frames'))
    kind=shot['source']
    assert shot['start_frame']==len(mapping)+1
    for i in range(n):
        src=round(lo+(hi-lo)*i/max(1,n-1))
        mapping.append((kind,src))
    assert shot['end_frame']==len(mapping)
assert len(mapping)==t['frames']
for kind,src in set(mapping):
    assert src in pools[kind],(kind,src,'missing native frame')
    with Image.open(pools[kind][src]) as im:
        assert im.size==(1080,1920),(kind,src,im.size)
        im.verify()
def sec(s):
    h,m,v=s.split(':');return int(h)*3600+int(m)*60+float(v.replace(',','.'))
subs=[]
for block in Path('inputs/edit/captions.srt').read_text().strip().split('\n\n'):
    lines=block.splitlines();a,b=lines[1].split(' --> ')
    subs.append((sec(a),sec(b),' '.join(lines[2:])))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',50)
label=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',32)
# Single encode; no resized input frames and no intermediate PNG duplication.
proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','pipe:0','-i','inputs/edit/narration.wav','-map','0:v:0','-map','1:a:0','-frames:v',str(len(mapping)),'-t',str(len(mapping)/30),'-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(p/'video_fullhd_v22.mp4')],stdin=subprocess.PIPE)
for i,(kind,src) in enumerate(mapping):
    im=Image.open(pools[kind][src]).convert('RGB');d=ImageDraw.Draw(im)
    if kind in ('eye','tissue') or (kind=='base' and (451<=src<=1050 or 1096<=src<=1545)):
        d.text((540,1848),'Illustration',anchor='mm',font=label,fill='white',stroke_width=4,stroke_fill='black')
    # Keep captions as sidecar for first review; avoid permanently hiding contact and anatomy.
    proc.stdin.write(im.tobytes())
    if (i+1)%300==0:print('ENCODED_FRAME',i+1,flush=True)
proc.stdin.close();assert proc.wait()==0
counts={k:sum(x[0]==k for x in mapping) for k in pools}
unique={k:len({n for a,n in mapping if a==k}) for k in pools}
(p/'manifest.json').write_text(json.dumps({'status':'NATIVE_FULLHD_CANDIDATE_NOT_APPROVED','resolution':[1080,1920],'fps':30,'frames':len(mapping),'duration_s':len(mapping)/30,'output_frames_by_source':counts,'unique_native_frames_by_source':unique,'repeated_output_frames':len(mapping)-len(set(mapping)),'scope':'Exact V2.2 mapping; all used source PNGs native; no resizing; captions sidecar; still requires visual and audio QA.'},indent=2))
