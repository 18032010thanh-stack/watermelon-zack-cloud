"""Read the current EP01 run scope; does not dispatch or enlarge it."""
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cfg = json.loads((root / 'production/run_config.json').read_text())
assert cfg['task_id'] == 'ep01_gravity_village_20261211'
assert cfg['phase'] in ('preview', 'production')
assert cfg['fps'] == 24
assert cfg['jobs'] and len(cfg['jobs']) <= 40
ids = [job['id'] for job in cfg['jobs']]
assert len(ids) == len(set(ids))
for job in cfg['jobs']:
    assert job['mode'] in ('full', 'interaction')
    frame_max = 2280 if job['mode'] == 'full' else 192
    chosen = job.get('frame_list') or list(range(job['start'], job['end'] + 1))
    assert chosen and min(chosen) >= 1 and max(chosen) <= frame_max
if cfg['phase'] == 'production':
    chosen = []
    for job in cfg['jobs']:
        assert job['mode'] == 'full' and not job.get('frame_list')
        chosen.extend(range(job['start'], job['end'] + 1))
    assert sorted(chosen) == list(range(1, 2281)), 'Production must cover exactly 2280 frames once.'
out = {'matrix': json.dumps({'include': cfg['jobs']}, separators=(',', ':')), 'phase': cfg['phase']}
with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
    for k, v in out.items():
        f.write(f'{k}={v}\n')
print(json.dumps({'task': cfg['task_id'], 'phase': cfg['phase'], 'jobs': ids, 'resolution': cfg['resolution']}))
