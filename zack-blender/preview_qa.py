"""Contact sheet and machine QA for rendered shot PNGs. Never grants visual approval."""
import argparse, hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat

def review(folder, count, out):
    folder,out=Path(folder),Path(out)
    out.mkdir(parents=True,exist_ok=True)
    expected=[f'S{i:02}.png' for i in range(1,count+1)]
    rows=[]; seen={}; cols=4; w,h=180,320; label=44
    canvas=Image.new('RGB',(cols*w,((count+cols-1)//cols)*(h+label)), '#151515'); draw=ImageDraw.Draw(canvas)
    for i,name in enumerate(expected):
        p=folder/name; x=(i%cols)*w;y=(i//cols)*(h+label); flags=[]
        try:
            with Image.open(p) as im:
                im.load(); rgb=im.convert('RGB'); size=rgb.size
                if size!=(360,640):flags.append('WRONG_SIZE')
                gray=rgb.convert('L'); stats=ImageStat.Stat(gray)
                if stats.stddev[0]<4:flags.append('LOW_CONTRAST')
                if stats.mean[0]<8:flags.append('VERY_DARK')
                digest=hashlib.sha256(rgb.tobytes()).hexdigest()
                if digest in seen:flags.append('DUPLICATE_'+seen[digest])
                seen[digest]=name
                rgb.thumbnail((w,h)); canvas.paste(rgb,(x+(w-rgb.width)//2,y+(h-rgb.height)//2))
        except (OSError,ValueError): flags.append('MISSING_OR_INVALID');size=None;digest=None
        draw.text((x+5,y+h+4),name,fill='white');draw.text((x+5,y+h+18),(','.join(flags) or 'UNREVIEWED')[:28],fill='#ffaaaa' if flags else '#dddddd')
        rows.append({'shot':name,'size':size,'pixel_sha256':digest,'flags':flags})
    preview=folder/'preview.json'
    pose_report=json.loads(preview.read_text()) if preview.is_file() else []
    result={'status':'MACHINE_CHECK_ONLY_VISUAL_REVIEW_REQUIRED','expected':count,'present':sum(r['size'] is not None for r in rows),'machine_flags':sum(bool(r['flags']) for r in rows),'images':rows,'pose_report':pose_report,'visual_approved':False}
    canvas.save(out/'contact-sheet.png');(out/'qa.json').write_text(json.dumps(result,indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('count',type=int,choices=[12,14]);p.add_argument('out');a=p.parse_args()
    r=review(a.folder,a.count,a.out); print(json.dumps({k:r[k] for k in ('status','expected','present','machine_flags')}));raise SystemExit(int(r['machine_flags']>0))
