"""Prepare the reviewed r07 still catalogue and its exact recovery request."""
import hashlib
import json
from pathlib import Path
import sys

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P))
from ci_contract import load_request
from PIL import Image

def read(name):
    return json.loads((P / name).read_text())

def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()

def write(name, value):
    (P / name).write_text(json.dumps(value, indent=2) + '\n')

patch = read('qa/R07_PATCH_FRAMES.json')
assert patch == list(range(64, 163)) + list(range(251, 360))
assert sha(P / 'qa/R07_REPAIR_SCOPE.json') == '795240dbd332cdef20ce747e0473eff31651f4f8a361115f1b8ee342cb86eb69'
freeze = read('qa/R07_SOURCE_FREEZE.json')
for name, digest in freeze['render_dependencies'].items():
    assert sha(P / name) == digest

images = []
for row in read('qa/G1_R06_INHERITED_STILLS.json')['images']:
    if row['frame'] not in patch:
        assert sha(P / row['file']) == row['sha256']
        images.append({**row, 'r07_scope': 'Inherited actual native image; full r06 to r07 input equality proof.'})
manifest = read('g1_local_r07/render_manifest.json')
assert (manifest['width'], manifest['height'], manifest['samples'], manifest['frame_count']) == (1080, 1920, 32, 7)
for row in manifest['frames']:
    for mode, name, digest in [('beauty', row['file'], row['sha256']),
                               ('no_fx', row['no_fx']['file'], row['no_fx']['sha256'])]:
        file = P / 'g1_local_r07' / name
        assert sha(file) == digest
        with Image.open(file) as im:
            im.load()
            assert im.size == (1080, 1920)
        images.append({'frame': row['source_frame'], 'mode': mode, 'file': str(file.relative_to(P)),
                       'sha256': digest, 'r07_scope': 'Actual local native r07 retake; launch source stable.'})
primary = [0, 110, 230, 307, 516, 660, 720, 805, 897, 946, 1013, 1080]
assert len([row for row in images if row['frame'] in primary]) == 24
reports = ['qa/G1_R07_TROPHY_NATIVE_RETEST.json', 'qa/G1_R07_PROJECTILE_NATIVE_RETEST.json']
write('qa/G1_R07_CURRENT_SELECTION.json', {
    'revision': 'r07', 'status': 'PASS_NATIVE_STILL_SCOPE_ONLY', 'primary_frames': primary,
    'primary_frame_pairs': 12, 'additional_repair_frame_pairs': len(images) // 2 - 12,
    'images': images, 'source_freeze_sha256': sha(P / 'qa/R07_SOURCE_FREEZE.json'),
    'source_reuse_proof': {'file': 'qa/R07_REPAIR_SCOPE.json', 'sha256': sha(P / 'qa/R07_REPAIR_SCOPE.json')},
    'inherited_evidence': {'file': 'qa/G1_R06_INHERITED_STILLS.json', 'sha256': sha(P / 'qa/G1_R06_INHERITED_STILLS.json')},
    'native_retest_reports': [{'file': name, 'sha256': sha(P / name)} for name in reports],
    'root_additional_direct_views': ['g1_local_r07/no_fx/frame_000127.png', 'g1_local_r07/no_fx/frame_000307.png'],
    'playback_1x': 'NOT_TESTED', 'listening': 'NOT_TESTED', 'final_approval': 'NOT_ASSERTED'})

qa = read('QA.json')
qa.update(revision='r07', reviewed_revision='r07', stage='G3_R07_SCOPED_MOTION_RETEST',
          motion_source_sha256=freeze['render_dependencies']['ep01_motion.py'])
qa['gates']['G1_stills'] = 'PASS'
for issue in qa['open_issues']:
    if issue['id'] in ['V08', 'V09']:
        issue['status'] = 'FIX_IMPLEMENTED_NATIVE_STILL_PASS_SEQUENCE_RETEST_PENDING'
        issue['retest_evidence'] = ['qa/G1_R07_CURRENT_SELECTION.json', 'qa/R07_REPAIR_SCOPE.json']
qa['next_action'] = 'Render208 exact changed frames with paired noFX, inspect contact/exit sequences, merge899 verified unchanged base frames, and encode full36.9s review video. Listening/continuous1x remain NOT_TESTED; native final guard closed.'
write('QA.json', qa)

old = (P / 'render_request.json').read_bytes()
cfg = json.loads(old)
assert cfg['request_id'] == 'g3-r06-review-completion', 'Do not overwrite an already prepared or newer request.'
(P / 'qa/G3_R06_RENDER_REQUEST.json').write_bytes(old)
cfg.update(episode_revision='r07', request_id='g3-r07-contact-repairs', stage='recovery', max_parallel=6,
           matrix=[{'id': f'g3r07-{i // 35:02d}', 'frames': patch[i:i + 35]} for i in range(0, len(patch), 35)])
cfg['ops'] = {
    'purpose': 'Retest exact changed trophy, projectile and label frames. G1 current native stills passed; motion and actual audiovisual/listening remain pending. No final approval.',
    'base_r06_head': 'ce0d53e6a46536237f26f1017cb5e97ced829650', 'base_r06_run': 48829764233,
    'base_full_receipt_sha256': '359579463ee21b148b1d2fd2c2f8488fe22d1768e3db2388fd12b7a1ec385ddf',
    'full_scope_proof_sha256': sha(P / 'qa/R07_REPAIR_SCOPE.json'),
    'patch_frames_sha256': sha(P / 'qa/R07_PATCH_FRAMES.json'), 'changed_frames': 208,
    'reused_frames_after_strict_merge': 899, 'final_gate_approval': False}
write('render_request.json', cfg)
assert load_request(P / 'render_request.json')['frames'] == patch
print(json.dumps({'G1': 'PASS_NATIVE_STILL_SCOPE_ONLY', 'primary_pairs': 12,
                  'all_actual_pairs': len(images) // 2, 'repair_frames': len(patch),
                  'shards': len(cfg['matrix']), 'request': cfg['request_id'], 'allow_full': cfg['allow_full']}))
