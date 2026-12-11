"""Batch still-only review jobs while retaining the existing V10 per-shot runner."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from common import ROOT, load_config


def batch_groups(config):
    if config.get('assemble') or config.get('final_video_authorized'):
        raise ValueError('This workflow is authorized for preview images only.')
    if any(j.get('frame_list') is None for j in config['jobs']):
        raise ValueError('Every preview job must use an explicit still frame_list.')
    size=int(config.get('shots_per_batch',8))
    if not 1<=size<=12:
        raise ValueError('shots_per_batch must be between1and12')
    jobs=config['jobs']
    return [{'id':f'preview_{i//size+1:02d}', 'jobs':[j['id'] for j in jobs[i:i+size]]}
            for i in range(0,len(jobs),size)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default=str(ROOT/'production/preview_review_config.json'))
    p.add_argument('--plan',action='store_true')
    p.add_argument('--batch')
    p.add_argument('--author-root',default='author')
    p.add_argument('--out',default='output')
    a=p.parse_args()
    config,_=load_config(a.config)
    batches=batch_groups(config)
    if a.plan:
        value=json.dumps({'include':[{'id':b['id']} for b in batches]},separators=(',',':'))
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:f.write('matrix='+value+'\n')
        print(json.dumps({'batches':batches,'still_frames':sum(len(j['frame_list']) for j in config['jobs']),
                          'final_video_authorized':False},indent=2))
        return
    batch=next(b for b in batches if b['id']==a.batch)
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    results=[]
    for job in batch['jobs']:
        code=subprocess.call([sys.executable,str(ROOT/'production/render_job.py'),
             '--config',str(Path(a.config).resolve()),'--job',job,'--author-root',a.author_root,
             '--out',str(out/job)])
        results.append({'job':job,'exit_code':code})
        (out/'batch_receipt.json').write_text(json.dumps({'batch':batch['id'],'results':results,
             'preview_only':True,'final_video_authorized':False},indent=2)+'\n')
    if any(r['exit_code'] for r in results):raise SystemExit(1)


if __name__=='__main__':main()
