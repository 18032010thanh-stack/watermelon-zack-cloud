"""Validate returned still receipts and make a review inventory/contact sheets.

This is a contact-sheet layout operation, not image retouching. Original PNG
bytes are copied intact. It does not assign aesthetic approval or make video.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
SET_LABELS={'opening':'Mở đầu / tờ báo','baker':'Người bán bánh','climax':'Van đập / nước cứu thị trấn',
            'street':'Phố và khu dân cư','home_front':'Sân trước nhà','home_room':'Trong nhà',
            'grocery':'Cửa hàng tạp hóa','pool':'Bể gỗ trong sân vườn','classroom':'Lớp học',
            'corridor':'Hành lang trường','newsroom_exterior':'Trước tòa soạn','newsroom_interior':'Trong tòa soạn',
            'busroad':'Xe buýt và đường phố','townhall':'Tòa thị chính','festival_dam':'Lễ hội và đập nước',
            'baker_front':'Trước cửa tiệm bánh'}
FOCUS_LABELS=['Đọc báo giữa phố','Góc đọc báo bên đường','Mẹ đọc dự báo','Mưa và ô cầm tay',
              'Người bán bánh trên bậc thềm','Pha ngã và bánh văng','Bánh rơi lên đầu',
              'Bao cát trước hàng rào','Chủ cửa hàng từ chối','Trong lớp học','Cô giáo ở hành lang',
              'Bể gỗ và sân vườn','Ông tổng biên tập uống trà','Giấy ra khỏi máy in','Vé xe và xe buýt',
              'Van đập và hồ phía sau','Cửa xả mở','Nước tới khu lễ hội']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def sheet(items,path,cols=4,cellw=270):
    h=round(cellw*16/9);head=58;rows=(len(items)+cols-1)//cols
    im=Image.new('RGB',(cols*cellw,rows*(h+head)), '#172129');dr=ImageDraw.Draw(im)
    f=ImageFont.truetype(FONT,16);small=ImageFont.truetype(FONT,13)
    for i,(file,title,subtitle) in enumerate(items):
        x=(i%cols)*cellw;y=(i//cols)*(h+head)
        dr.text((x+8,y+5),title,font=f,fill='white')
        dr.text((x+8,y+30),subtitle[:40],font=small,fill='#c6d8df')
        with Image.open(file) as pic:im.paste(pic.convert('RGB').resize((cellw,h),Image.Resampling.LANCZOS),(x,y+head))
    im.save(path,quality=94,subsampling=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True,help='Directory of extracted returned artifact batches')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--head',required=True,help='Expected frozen commit')
    p.add_argument('--config',type=Path,default=ROOT/'production/preview_review_config.json')
    p.add_argument('--manifest',type=Path,default=ROOT/'production/preview_review_manifest.json')
    p.add_argument('--overrides',type=Path,help='Explicit per-job replacement commit and bake digest')
    p.add_argument('--visual-review',type=Path,help='Image-by-image visual review records, separate from receipt validation')
    p.add_argument('--partial',action='store_true')
    a=p.parse_args();cfg=json.loads(a.config.read_text());mf=json.loads(a.manifest.read_text())
    assert not cfg.get('assemble') and not cfg.get('final_video_authorized')
    jobs={j['id']:dict(j) for j in cfg['jobs']};receipts={};files={}
    revisions=json.loads(a.overrides.read_text()).get('jobs',{}) if a.overrides else {}
    assert not (set(revisions)-set(jobs)), 'Replacement contains an unknown job'
    heads={jid:a.head for jid in jobs}
    for jid,revision in revisions.items():
        assert len(revision['expected_commit'])==40 and len(revision['bake_sha256'])==64
        heads[jid]=revision['expected_commit']
        jobs[jid]['bake_sha256']=revision['bake_sha256']
    visual=json.loads(a.visual_review.read_text()).get('images',{}) if a.visual_review else {}
    for path in a.input.rglob('receipt.json'):
        r=json.loads(path.read_text());jid=r['job']['id']
        if jid not in jobs or r.get('repo_head')!=heads[jid]:continue
        expected=jobs[jid]
        assert r['job']['bake_sha256']==expected['bake_sha256'],jid
        assert r['frames']==expected['frame_list'],jid
        assert r['blender_version']=='5.0.1',jid
        assert not r.get('video'),jid
        assert r['resolution']==cfg['resolution'],jid
        for frame in expected['frame_list']:
            file=path.parent/'frames'/f'{frame:04d}.png'
            with Image.open(file) as im:
                assert im.size==tuple(map(int,cfg['resolution'].split('x')))
                im.verify()
            files[jid,frame]=file
        receipts[jid]=r
    missing=sorted(set(jobs)-set(receipts))
    if missing and not a.partial:raise RuntimeError('Missing jobs: '+','.join(missing))
    a.out.mkdir(parents=True,exist_ok=True)
    raw=a.out/'PNG_GOC';raw.mkdir(exist_ok=True)
    over=a.out/'TONG_QUAN';over.mkdir(exist_ok=True)
    rows=[];primary=[];focus=[]
    for row in mf['images']:
        k=(row['job'],row['local_png_frame'])
        if k not in files:continue
        name=f"{row['id']}_s{row['source_frame']:04d}.png"
        dest=raw/name;shutil.copy2(files[k],dest)
        check=visual.get(row['id'],{})
        image_sha=sha(dest)
        if check:
            assert check.get('render_sha256')==image_sha, 'Visual review refers to different image bytes: '+row['id']
        info=dict(row,file='PNG_GOC/'+name,sha256=image_sha,commit=heads[row['job']],
                  render_identity=receipts[row['job']]['render_identity'],
                  image_size=cfg['resolution'],quality_preset=cfg['quality'],samples=cfg['samples'],
                  visual_review_status=check.get('status','REQUIRES_IMAGE_REVIEW'),
                  visual_review_notes=check.get('notes',[]),
                  user_quality_approval=False)
        rows.append(info)
        label=FOCUS_LABELS[row['baseline_preview_number']-1] if row['baseline_preview_number'] else SET_LABELS.get(row['set'],row['set'])
        item=(dest,row['id']+f" | {row['source_time_s']:.2f}s",label)
        if row['kind']=='primary_edit_unit':primary.append(item)
        if row['baseline_preview_number'] is not None:focus.append((row['baseline_preview_number'],item))
    for i in range(0,len(primary),12):sheet(primary[i:i+12],over/f'R01_TONG_QUAN_{i//12+1:02d}.jpg')
    focus.sort()
    for i in range(0,len(focus),6):
        items=[(p,f'{n:02d} | '+title,sub) for n,(p,title,sub) in focus[i:i+6]]
        sheet(items,a.out/f'R01_PREVIEW_SUA_{i//6+1:02d}.jpg',cols=3,cellw=360)
    report={'config':cfg,'initial_commit':a.head,'expected_commits':sorted(set(heads.values())),
            'replacement_jobs':revisions,'received_jobs':len(receipts),'missing_jobs':missing,
            'received_images':len(rows),'final_video_authorized':False,
            'status':'TECHNICAL_RECEIPTS_VERIFIED; VISUAL_REVIEW_SEPARATE','images':rows}
    (a.out/'PREVIEW_MANIFEST.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    with (a.out/'DANH_MUC_ANH.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['id','source_frame','source_time_s','set','action','kind','baseline_preview_number','file','sha256','commit','image_size','visual_review_status'])
        w.writeheader();w.writerows({k:r[k] for k in w.fieldnames} for r in rows)
    print(json.dumps({k:report[k] for k in ['received_jobs','received_images','missing_jobs','final_video_authorized']}))


if __name__=='__main__':main()
