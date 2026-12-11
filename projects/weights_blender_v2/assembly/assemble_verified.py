#!/usr/bin/env python3
"""Audit explicit downloaded render tasks and assemble a complete source timeline.

Missing source frames are a hard error. This program never pads an incomplete
movie, reuses the reference picture, or labels structural coverage as art approval.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,subprocess,tempfile
from pathlib import Path

FRAME_COUNT=26754
FPS=30

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda:f.read(4*1024*1024),b''):h.update(part)
    return h.hexdigest()

def write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

def intervals(values):
    result=[]
    for value in values:
        if result and result[-1][1]==value:result[-1][1]=value+1
        else:result.append([value,value+1])
    return result

def audit(manifest):
    if manifest.get('source_frame_count')!=FRAME_COUNT or manifest.get('fps')!=FPS:
        raise ValueError('This project preserves exactly26754 source frames at30fps')
    resolution=manifest['resolution']
    if resolution not in ([1920,1080],[960,540]):raise ValueError('Unsupported project resolution')
    selected={};tasks=[];problems=[]
    for item in manifest['tasks']:
        directory=Path(item['directory']).resolve()
        receipt_path=directory/'task_receipt.json'
        receipt=json.loads(receipt_path.read_text())
        if sha(receipt_path)!=item['receipt_sha256']:raise ValueError('Receipt bytes changed: '+str(receipt_path))
        if receipt.get('technical_validation')!='PASS':problems.append('Task technical check not PASS: '+receipt['task_id'])
        if receipt['resolution']!=resolution or receipt['fps']!=FPS:
            raise ValueError('Do not mix resolution or FPS across source ranges')
        expected=receipt['source_frames'];seen=[]
        for record in receipt['frames']:
            if not re.fullmatch(r'F\d{6}\.png',record['file']):raise ValueError('Unsafe or unrecognized frame filename')
            frame=int(record['file'][1:7])
            if not 0<=frame<FRAME_COUNT:raise ValueError('Frame outside the reference movie')
            if frame in selected:raise ValueError('Two task revisions claim source frame '+str(frame))
            p=directory/'frames'/record['file']
            if not p.is_file() or p.stat().st_size!=record['bytes'] or sha(p)!=record['sha256']:
                raise ValueError('Frame bytes do not match their actual render receipt: '+str(p))
            selected[frame]=p;seen.append(frame)
        if seen!=expected:raise ValueError('Receipt frame order or coverage is inconsistent')
        tasks.append({'artifact_id':item['artifact_id'],'run_id':item['run_id'],
            'task_id':receipt['task_id'],'receipt_sha256':item['receipt_sha256'],
            'source_range':[min(expected),max(expected)+1],'rendered_count':len(expected),
            'visual_approved':receipt.get('visual_approved',False)})
    missing=[f for f in range(FRAME_COUNT) if f not in selected]
    report={'source_frame_count':FRAME_COUNT,'fps':FPS,'resolution':resolution,
        'verified_selected_frames':len(selected),'missing_frame_count':len(missing),
        'missing_ranges':intervals(missing),'technical_problems':problems,'tasks':tasks,
        'timeline_complete':not missing,'can_assemble_full_preview':not missing and not problems,
        'full_film_complete':False,'visual_approved':False,
        'note':'Coverage and byte integrity do not establish reference likeness. A final requires the full three-round image, motion and assembled-film review.'}
    return report,selected

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--audit-report',type=Path,required=True)
    p.add_argument('--render-preview',type=Path)
    a=p.parse_args();manifest=json.loads(a.manifest.read_text())
    report,selected=audit(manifest);write(a.audit_report,report)
    print(json.dumps({k:report[k] for k in ('verified_selected_frames','missing_frame_count','timeline_complete','can_assemble_full_preview','full_film_complete')}))
    if not a.render_preview:return
    if not report['can_assemble_full_preview']:
        raise RuntimeError('Full assembly refused: source timeline is incomplete or a task failed. See audit report.')
    audio=Path(manifest['english_audio']['file']).resolve()
    if sha(audio)!=manifest['english_audio']['sha256']:raise ValueError('English master audio bytes changed')
    a.render_preview.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='weights-assembly-',dir=a.render_preview.parent) as tmp:
        frame_dir=Path(tmp)
        for frame,path in selected.items():os.symlink(path,frame_dir/f'F{frame:06d}.png')
        subprocess.run(['ffmpeg','-hide_banner','-y','-framerate',str(FPS),'-start_number','0',
            '-i',str(frame_dir/'F%06d.png'),'-i',str(audio),'-map','0:v:0','-map','1:a:0',
            '-frames:v',str(FRAME_COUNT),'-t',str(FRAME_COUNT/FPS),'-c:v','libx264',
            '-preset','medium','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',
            '-ar','44100','-movflags','+faststart',str(a.render_preview)],check=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(a.render_preview),'-f','null','-'],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
        '-select_streams','v:0','-show_streams','-of','json',str(a.render_preview)]))['streams'][0]
    if int(probe['nb_read_frames'])!=FRAME_COUNT or probe['avg_frame_rate']!='30/1':
        raise RuntimeError('Assembled frame count or cadence changed')
    report['assembled_preview']={'path':str(a.render_preview.resolve()),'sha256':sha(a.render_preview),
        'bytes':a.render_preview.stat().st_size,'full_decode':'PASS','frames':FRAME_COUNT,
        'duration_seconds':FRAME_COUNT/FPS,'english_audio':True,'full_film_complete':False,
        'final_visual_review':'PENDING'}
    write(a.audit_report,report)

if __name__=='__main__':main()
