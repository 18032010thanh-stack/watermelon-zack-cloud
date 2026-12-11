"""Create explicit still scopes for every edit unit, plus a few contact/state checks.

Run locally after the approved repair bakes have been written. No dispatch,
encoding or assembly is performed by this script.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PRODUCTION_ROOT=ROOT.parents[1]
BASELINE=[('opening',31),('opening',76),('F0219',14),('F0192',15),
          ('baker',43),('baker',72),('baker',102),('F1108',26),
          ('F1227',30),('F1546',37),('F1758',15),('F1855',16),
          ('F2125',12),('F2419',15),('F2739',20),('climax',31),
          ('climax',119),('climax',160)]
PROOF_FRAMES={'opening':[31,76,103,136,175],
              'baker':[15,43,72,102,143,182],
              'climax':[31,83,119,137,160,209,250]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,default=PRODUCTION_ROOT/'reference/FULL_SHOTS.json')
    p.add_argument('--out',type=Path,default=ROOT/'production/preview_review_config.json')
    p.add_argument('--only',default='',help='Comma-separated bake ids for a targeted revision; default all.')
    p.add_argument('--revision',default='v2')
    a=p.parse_args()
    manifest=json.loads(a.manifest.read_text())
    ids=set(a.only.split(',')) if a.only else None
    jobs=[];review=[]
    overrides={key:fr for key,fr in BASELINE if key.startswith('F')}
    all_units=manifest['render_units']
    for unit in all_units:
        proof=unit.get('proof','story')
        key=unit.get('proof') or unit['id']
        if ids is not None and key not in ids:continue
        bake_path=ROOT/unit['bake_path']
        bake=json.loads(bake_path.read_text())
        length=len(bake['frames'])
        subshots=[s for s in manifest['shots'] if s['render_unit']==unit['id']]
        if proof=='story':frames=[overrides.get(key,(length-1)//2+1)]
        else:frames=list(PROOF_FRAMES[proof])
        assert len(subshots)==len(frames),(key,len(subshots),len(frames))
        job_id='review_'+key
        for shot,frame in zip(subshots,frames):
            source=unit['source_in_frame']+frame-1
            assert shot['source_in_frame']<=source<shot['source_out_frame_exclusive'],(shot['id'],source)
            baseline=next((i+1 for i,(k,f) in enumerate(BASELINE) if k==key and f==frame),None)
            review.append({'id':shot['id'],'job':job_id,'bake_id':key,'local_png_frame':frame,
                           'source_frame':source,'source_time_s':source/30,
                           'baseline_preview_number':baseline,'set':unit.get('set_variant',proof),
                           'action':unit.get('action',shot.get('set_id',shot['id'])),
                           'kind':'primary_edit_unit'})
        # These supplementary stills resolve concrete support/transition risks.
        extra={'F1855':[1,length], 'F0831':[1,length], 'F2419':[1,length], 'F1521':[length],
               'baker':[55,67,79], 'climax':[106,124,150,192,225]}.get(key,[])
        for frame in extra:
            if frame not in frames:
                review.append({'id':key+f'_contact_{frame:04d}','job':job_id,'bake_id':key,
                               'local_png_frame':frame,'source_frame':unit['source_in_frame']+frame-1,
                               'source_time_s':(unit['source_in_frame']+frame-1)/30,
                               'baseline_preview_number':None,'set':unit.get('set_variant',proof),
                               'action':unit.get('action',proof),'kind':'contact_or_state_check'})
        frames=sorted(set(frames+extra))
        job={'id':job_id,'proof':proof,'bake':unit['bake_path'],
             'bake_sha256':hashlib.sha256(bake_path.read_bytes()).hexdigest(),
             'frame_list':frames,'proof_frames':frames}
        if proof=='story':job['shot_id']=key
        jobs.append(job)
    config={'task_id':'r01_repaired_preview_'+a.revision,'phase':'repaired_image_review',
            'fps':30,'resolution':'1080x1920','samples':24,'quality':'preview','dof':0,'blur':0,
            'assemble':False,'final_video_authorized':False,'keep_frames':True,'shots_per_batch':8,
            'batch_strategy':'balanced_stills','parallel_batches':12,
            'retry_completed_still_on_teardown_error':True,
            'scope_note':'User approved repairs through preview images. Final video requires a later explicit acceptance of these images.',
            'review_manifest':'production/preview_review_manifest.json','jobs':jobs}
    a.out.write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    (a.out.parent/'preview_review_manifest.json').write_text(json.dumps({
        'revision':a.revision,'final_video_authorized':False,
        'primary_edit_units':sum(r['kind']=='primary_edit_unit' for r in review),
        'total_still_frames':sum(len(j['frame_list']) for j in jobs),
        'frame_convention':'source is zero based CFR30; local_png_frame is one based',
        'visual_status':'PENDING_ACTUAL_IMAGE_REVIEW','images':review},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'jobs':len(jobs),'primary_edit_units':sum(r['kind']=='primary_edit_unit' for r in review),
                      'still_frames':sum(len(j['frame_list']) for j in jobs),'config':str(a.out)}))


if __name__=='__main__':main()
