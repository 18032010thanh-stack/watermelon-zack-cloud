"""Render an explicit EP02 scope using the approved author engine and shared imports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ap = argparse.ArgumentParser()
ap.add_argument('--job', required=True)
ap.add_argument('--author-root', required=True)
ap.add_argument('--shared-root', required=True)
ap.add_argument('--out', required=True)
args = ap.parse_args()
root = Path(__file__).resolve().parents[1]
author = Path(args.author_root).resolve()
shared = Path(args.shared_root).resolve()
out = Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((root / 'production/run_config.json').read_text())
job = next(x for x in cfg['jobs'] if x['id'] == args.job)
assert cfg['task_id'] == 'ep02_stillness_village_20261211' and job['mode'] == 'full'
settings = {key: job.get(key, cfg.get(key)) for key in ('resolution', 'samples', 'quality')}
engine = job.get('engine', cfg.get('engine', 'author'))
expected = job.get('frame_list') or list(range(job['start'], job['end'] + 1))
frames_dir = out / 'frames'; frames_dir.mkdir(exist_ok=True)
proof = out / 'proof'; proof.mkdir(exist_ok=True)
registry = shared / 'scene/scene_assets.json'
shots = root / 'audio/shot_ranges_audio_timed.json'
events = root / 'scene/audio_events.json'
source_pin = '709befbdfc002d8065014fffa1e86fe174f5b930'
actual_pin = subprocess.check_output(['git', '-C', str(author), 'rev-parse', 'HEAD'], text=True).strip()
assert actual_pin == source_pin, (actual_pin, source_pin)
acquisition = json.loads((shared / 'assets/acquisition_registry.json').read_text())

def sha256(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()

for asset in acquisition['assets'].values():
    file = shared / 'assets' / asset['file']
    assert sha256(file) == asset['sha256'], f'Asset mismatch: {file.name}'

def run(command):
    print('RUN', ' '.join(map(str, command)), flush=True)
    subprocess.run(list(map(str, command)), check=True, cwd=root)

bake = out / 'bake.json'
run(['python', root / 'scene/build_ep02.py', '--author-root', author, '--shared-root', shared,
     '--assets', registry, '--shots', shots, '--events', events, '--out', bake, '--mode', 'full'])
data = json.loads(bake.read_text())
assert len(data['frames']) == cfg['frame_count']
if cfg.get('expected_bake_sha256'):
    assert sha256(bake) == cfg['expected_bake_sha256'], 'EP02 bake differs from reviewed scene.'
command = ['xvfb-run', '-a', 'blender', '-b', '--python', shared / 'scene/render_ep01.py', '--',
           '--author-root', author, '--assets', registry, '--bake', bake,
           '--outdir', frames_dir, '--res', settings['resolution'], '--samples', settings['samples'],
           '--quality', settings['quality'], '--engine', engine]
if job.get('frame_list'):
    command += ['--frame-list', ','.join(map(str, expected))]
else:
    command += ['--frames', f"{job['start']}-{job['end']}"]
started = time.monotonic()
run(command)
render_wall = time.monotonic() - started
actual = sorted(int(f.stem) for f in frames_dir.glob('*.png') if f.stem.isdigit())
assert actual == sorted(expected), f'Frame coverage mismatch: expected {expected}, got {actual}'

image_checks = []
from PIL import Image
for frame in actual:
    file = frames_dir / f'{frame:04d}.png'
    with Image.open(file) as im:
        im.verify()
for frame in actual if job.get('frame_list') else sorted({actual[0], actual[len(actual)//2], actual[-1]}):
    file = frames_dir / f'{frame:04d}.png'
    shutil.copy2(file, proof / file.name)
    image_checks.append({'frame': frame, 'sha256': sha256(file)})

if not job.get('frame_list'):
    video = out / f"{job['id']}.mp4"
    run(['ffmpeg', '-hide_banner', '-loglevel', 'warning', '-y', '-framerate', cfg['fps'],
         '-start_number', actual[0], '-i', frames_dir / '%04d.png', '-frames:v', len(actual),
         '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p',
         '-movflags', '+faststart', video])
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', video, '-f', 'null', '-'])
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)]))
    stream = next(x for x in probe['streams'] if x['codec_type'] == 'video')
    assert int(stream['nb_frames']) == len(actual)
    (out / 'ffprobe.json').write_text(json.dumps(probe, indent=2))

identity_inputs = {
    'task_id': cfg['task_id'],
    'source_pin': source_pin,
    'scene_sha256': sha256(root / 'scene/build_ep02.py'),
    'shared_scene_helpers_sha256': sha256(shared / 'scene/build_ep01.py'),
    'renderer_sha256': sha256(shared / 'scene/render_ep01.py'),
    'registry_sha256': sha256(registry),
    'shots_sha256': sha256(shots),
    'events_sha256': sha256(events),
    'bake_sha256': sha256(bake),
    'acquired_assets': {key: value['sha256'] for key, value in acquisition['assets'].items()},
    'settings': dict(settings, engine=engine, fps=cfg['fps']),
}
render_identity = hashlib.sha256(json.dumps(identity_inputs, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
receipt = {'task_id': cfg['task_id'], 'phase': cfg['phase'], 'job': job, 'source_pin': source_pin,
           'repo_head': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
           'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'), 'resolution': settings['resolution'],
           'fps': cfg['fps'], 'samples': settings['samples'], 'engine_requested': engine, 'frame_count': len(actual),
           'render_wall_seconds': round(render_wall, 3), 'average_render_seconds_per_frame': round(render_wall/len(actual), 3),
           'visual_status': 'NOT_REVIEWED', 'proof_frames': image_checks,
           'bake_sha256': identity_inputs['bake_sha256'], 'render_identity': render_identity,
           'identity_inputs': identity_inputs,
           'shared_adapter_receipt': 'ep01_render_receipt.json (unchanged shared renderer schema)'}
(out / 'receipt.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt), flush=True)
adapter_receipt = frames_dir / 'ep01_render_receipt.json'
assert adapter_receipt.exists(), 'Shared renderer did not write its actual source-import receipt.'
shutil.copy2(adapter_receipt, out / adapter_receipt.name)
shutil.rmtree(frames_dir)
