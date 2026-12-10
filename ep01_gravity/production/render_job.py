"""Run one explicit EP01 scope using the unchanged author engine + scene adapter."""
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
ap.add_argument('--out', required=True)
args = ap.parse_args()
root = Path(__file__).resolve().parents[1]
author = Path(args.author_root).resolve()
out = Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((root / 'production/run_config.json').read_text())
job = next(x for x in cfg['jobs'] if x['id'] == args.job)
settings = {key: job.get(key, cfg.get(key)) for key in ('resolution', 'samples', 'quality')}
engine = job.get('engine', cfg.get('engine', 'author'))
expected = job.get('frame_list') or list(range(job['start'], job['end'] + 1))
frames_dir = out / 'frames'; frames_dir.mkdir(exist_ok=True)
proof = out / 'proof'; proof.mkdir(exist_ok=True)
registry = root / 'scene/scene_assets.json'
if not registry.exists():
    registry = root / 'assets/scene_assets.acquired.json'
source_pin = '709befbdfc002d8065014fffa1e86fe174f5b930'
actual_pin = subprocess.check_output(['git', '-C', str(author), 'rev-parse', 'HEAD'], text=True).strip()
assert actual_pin == source_pin, (actual_pin, source_pin)
acquisition = json.loads((root / 'assets/acquisition_registry.json').read_text())
for asset in acquisition['assets'].values():
    f = root / 'assets' / asset['file']
    assert hashlib.sha256(f.read_bytes()).hexdigest() == asset['sha256'], f'Asset mismatch: {f.name}'

def run(command):
    print('RUN', ' '.join(map(str, command)), flush=True)
    subprocess.run(list(map(str, command)), check=True, cwd=root)

bake = out / 'bake.json'
run(['python', root / 'scene/build_ep01.py', '--author-root', author,
     '--assets', registry, '--shots', root / 'audio/shot_ranges_audio_timed.json', '--out', bake, '--mode', job['mode']])
if cfg.get('expected_bake_sha256'):
    assert hashlib.sha256(bake.read_bytes()).hexdigest() == cfg['expected_bake_sha256'], 'Bake differs from the verified visual gate.'
command = ['xvfb-run', '-a', 'blender', '-b', '--python', root / 'scene/render_ep01.py', '--',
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
    image_checks.append({'frame': frame, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})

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
    'source_pin': source_pin,
    'scene_sha256': hashlib.sha256((root / 'scene/build_ep01.py').read_bytes()).hexdigest(),
    'renderer_sha256': hashlib.sha256((root / 'scene/render_ep01.py').read_bytes()).hexdigest(),
    'registry_sha256': hashlib.sha256(registry.read_bytes()).hexdigest(),
    'shots_sha256': hashlib.sha256((root / 'audio/shot_ranges_audio_timed.json').read_bytes()).hexdigest(),
    'bake_sha256': hashlib.sha256(bake.read_bytes()).hexdigest(),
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
           'identity_inputs': identity_inputs}
(out / 'receipt.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt), flush=True)
# Keep the scene adapter's actual source-import receipt alongside the media.
adapter_receipt = frames_dir / 'ep01_render_receipt.json'
if adapter_receipt.exists():
    shutil.copy2(adapter_receipt, out / adapter_receipt.name)
# Successful video/proof is the reusable output. Failed jobs retain frames for diagnosis.
shutil.rmtree(frames_dir)
