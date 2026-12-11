"""Split a still-only job into disjoint frame scopes without changing imagery."""
from pathlib import Path
import argparse
import copy
import json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--job', required=True)
    p.add_argument('--frames-per-job', type=int, default=3)
    a = p.parse_args()
    cfg = json.loads(a.config.read_text())
    manifest = json.loads(a.manifest.read_text())
    assert cfg['assemble'] is False and cfg['final_video_authorized'] is False
    assert a.frames_per_job > 0
    original = next(j for j in cfg['jobs'] if j['id'] == a.job)
    frames = original['frame_list']
    assert frames == sorted(set(frames)) and len(frames) > a.frames_per_job
    before_images = copy.deepcopy(manifest['images'])
    before_frames = sum(len(j['frame_list']) for j in cfg['jobs'])
    parts = []
    frame_to_job = {}
    for i in range(0, len(frames), a.frames_per_job):
        part = copy.deepcopy(original)
        part['id'] = f'{a.job}_part_{i // a.frames_per_job + 1:02d}'
        part['frame_list'] = frames[i:i + a.frames_per_job]
        part['proof_frames'] = [f for f in original.get('proof_frames', [])
                                if f in part['frame_list']]
        parts.append(part)
        frame_to_job.update({f: part['id'] for f in part['frame_list']})
    cfg['jobs'] = [j for old in cfg['jobs']
                   for j in (parts if old['id'] == a.job else [old])]
    assert len({j['id'] for j in cfg['jobs']}) == len(cfg['jobs'])
    assert sum(len(j['frame_list']) for j in cfg['jobs']) == before_frames
    for row in manifest['images']:
        if row['job'] == a.job:
            row['job'] = frame_to_job[row['local_png_frame']]
    for old, new in zip(before_images, manifest['images']):
        assert {k: v for k, v in old.items() if k != 'job'} == {
            k: v for k, v in new.items() if k != 'job'}
    split = [{'job': j['id'], 'frame_list': j['frame_list']} for j in parts]
    cfg.setdefault('still_job_splits', {})[a.job] = split
    manifest.setdefault('still_job_splits', {})[a.job] = split
    a.config.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n')
    a.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'jobs': len(cfg['jobs']), 'still_frames': before_frames,
                      'split': split, 'final_video_authorized': False}))


if __name__ == '__main__':
    main()
