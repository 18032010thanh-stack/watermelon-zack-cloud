"""Arrange exact reference, prior preview and returned render images for review."""
from pathlib import Path
import argparse,json
from PIL import Image,ImageDraw,ImageFont

FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def paste(im,path,xy,size):
    with Image.open(path) as pic:
        im.paste(pic.convert('RGB').resize(size,Image.Resampling.LANCZOS),xy)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--delivery',type=Path,required=True)
    p.add_argument('--sources',type=Path,required=True)
    p.add_argument('--baseline',type=Path,required=True)
    a=p.parse_args();d=a.delivery
    m=json.loads((d/'PREVIEW_MANIFEST.json').read_text())
    rows=[r for r in m['images'] if r['kind']=='primary_edit_unit']
    comp=d/'DOI_CHIEU';comp.mkdir(exist_ok=True)
    font=ImageFont.truetype(FONT,19);small=ImageFont.truetype(FONT,15)
    singles=d/'DOI_CHIEU_TUNG_ANH';singles.mkdir(exist_ok=True)
    for r in m['images']:
        im=Image.new('RGB',(1080,1018),'#172129');dr=ImageDraw.Draw(im)
        dr.text((12,6),r['id']+f" | {r['source_time_s']:.2f}s",font=font,fill='white')
        dr.text((12,31),'ẢNH NGUỒN',font=small,fill='#f8d584')
        dr.text((552,31),'BẢN SỬA MỚI',font=small,fill='#8ae3cb')
        paste(im,a.sources/f"source_{r['source_frame']:04d}.jpg",(0,58),(540,960))
        paste(im,d/r['file'],(540,58),(540,960))
        im.save(singles/(r['id']+'.jpg'),quality=93,subsampling=0)
    # Twelve source/render pairs per sheet; original image files remain intact.
    for page,start in enumerate(range(0,len(rows),12),1):
        group=rows[start:start+12];cw=360;pw=180;ph=320;header=54
        im=Image.new('RGB',(4*cw,((len(group)+3)//4)*(ph+header)),'#172129');dr=ImageDraw.Draw(im)
        for i,r in enumerate(group):
            x=(i%4)*cw;y=(i//4)*(ph+header)
            dr.text((x+8,y+4),r['id']+f" | {r['source_time_s']:.2f}s",font=font,fill='white')
            dr.text((x+8,y+29),'NGUỒN',font=small,fill='#f8d584')
            dr.text((x+pw+8,y+29),'BẢN SỬA',font=small,fill='#8ae3cb')
            paste(im,a.sources/f"source_{r['source_frame']:04d}.jpg",(x,y+header),(pw,ph))
            paste(im,d/r['file'],(x+pw,y+header),(pw,ph))
        im.save(comp/f'R01_NGUON_VA_BAN_SUA_{page:02d}.jpg',quality=94,subsampling=0)
    # Larger before/source/after triples for each previously reported problem.
    for r in rows:
        n=r['baseline_preview_number']
        if n is None:continue
        w=360;h=640;header=68
        im=Image.new('RGB',(w*3,h+header),'#172129');dr=ImageDraw.Draw(im)
        files=[a.sources/f"source_{r['source_frame']:04d}.jpg",a.baseline/f'R01_PREVIEW_{n:02d}.png',d/r['file']]
        labels=['ẢNH NGUỒN','PREVIEW CŨ','BẢN SỬA MỚI']
        for col,(file,label) in enumerate(zip(files,labels)):
            dr.text((col*w+10,8),f'{n:02d} — '+label,font=font,fill=['#f8d584','#e7a8a8','#8ae3cb'][col])
            dr.text((col*w+10,37),r['id']+f" | {r['source_time_s']:.2f}s",font=small,fill='white')
            paste(im,file,(col*w,header),(w,h))
        im.save(comp/f'R01_SUA_{n:02d}_NGUON_CU_MOI.jpg',quality=95,subsampling=0)
    print(json.dumps({'source_render_sheets':(len(rows)+11)//12,'before_after_triples':sum(r['baseline_preview_number'] is not None for r in rows),'individual_comparisons':len(m['images'])}))


if __name__=='__main__':main()
