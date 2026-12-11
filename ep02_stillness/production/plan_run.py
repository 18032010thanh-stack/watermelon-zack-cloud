"""Read the explicit EP02 scope, without dispatching or enlarging it."""
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cfg = json.loads((root / 'production/run_config.json').read_text())
assert cfg['task_id'] == 'ep02_stillness_village_20261211'
assert cfg['phase'] in ('preview', 'production')
assert cfg['fps'] == 24 and cfg['frame_count'] == 2338
assert cfg['resolution'] == '1920x1080'
assert cfg['samples'] == 16 and cfg['quality'] == 'final' and cfg['engine'] == 'author'
assert cfg['jobs'] and len(cfg['jobs']) <= 40
ids = [job['id'] for job in cfg['jobs']]
assert len(ids) == len(set(ids))
for job in cfg['jobs']:
    assert job['mode'] == 'full'
    chosen = job.get('frame_list') or list(range(job['start'], job['end'] + 1))
    assert chosen and len(chosen) == len(set(chosen))
    assert min(chosen) >= 1 and max(chosen) <= cfg['frame_count']
if cfg['phase'] == 'production':
    coverage = []
    for job in cfg['jobs']:
        assert not job.get('frame_list')
        coverage.extend(range(job['start'], job['end'] + 1))
    assert sorted(coverage) == list(range(1, cfg['frame_count'] + 1)), 'EP02 coverage must be exact, once.'
    assert cfg.get('expected_bake_sha256'), 'Production requires the reviewed EP02 bake.'
    assert cfg.get('visual_review', {}).get('status') == 'PASS'
output = {'matrix': json.dumps({'include': cfg['jobs']}, separators=(',', ':')), 'phase': cfg['phase']}
with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
    for key, value in output.items():
        f.write(f'{key}={value}\n')
print(json.dumps({'task': cfg['task_id'], 'phase': cfg['phase'], 'frames': cfg['frame_count'],
                  'jobs': ids, 'resolution': cfg['resolution']}))
