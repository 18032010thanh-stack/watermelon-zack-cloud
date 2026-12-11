"""Render only Red and reuse the other pixels from the verified R6 master.

Production execution is on GitHub. Raw new Red strips are retained for later
reuse. The full-canvas review is recompressed; it is not called byte-identical
to the base movie. All pixels outside the replaced strip must match the decoded
base image exactly before that review encode.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from fractions import Fraction
from pathlib import Path

from PIL import Image
from compose_fire import replace_lane


ROOT = Path(__file__).resolve().parents[1]
TASK = 'fire-reference-20261211'
BASE_COMMIT = 'cf1764453e5cb12c94ad446f119b2c1df5e4cc31'
BASE_RUN = '48749720515'
BASE_SHA = 'ae3f8d0c53308c578b9488037a59b3bd8106d6df12dcb8fdd10226f7a607d325'
LANE = 'obsession'
TOP, BOTTOM = 628, 1006
SIZE = (1080, 1920)
LANE_SIZE = (1080, 378)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def probe(path, count=False):
    command = ['ffprobe', '-v', 'error']
    if count:
        command += ['-count_frames']
    command += ['-show_streams', '-show_format', '-of', 'json', str(path)]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    require(not result.stderr.strip(), 'ffprobe reported errors')
    return json.loads(result.stdout)


def validate_video(stream, count):
    require((stream['width'], stream['height']) == SIZE, 'Wrong video dimensions')
    require(Fraction(stream['r_frame_rate']) == Fraction(stream['avg_frame_rate']) == 60,
            'Video must have exactly 60fps')
    require(int(stream['nb_frames']) == count, 'Wrong encoded frame count')
    require(Fraction(stream['time_base']) == Fraction(1, 60000), 'Wrong video time base')
    require(Fraction(stream['time_base']) * int(stream['duration_ts']) == Fraction(count, 60),
            'Wrong exact video duration')
    require(Fraction(stream.get('start_time', '0')) == 0, 'Video does not start at zero')
    require(stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p',
            'Unexpected video encoding')
    require(all(stream.get(k) == v for k, v in [('color_space', 'bt709'),
            ('color_transfer', 'bt709'), ('color_primaries', 'bt709'), ('color_range', 'tv')]),
            'Unexpected base/review color encoding')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--end', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base', type=Path, required=True,
                        help='Extracted fire-r6-visual-master-1 artifact directory')
    parser.add_argument('--bake', type=Path, required=True)
    parser.add_argument('--samples', type=int, default=16)
    args = parser.parse_args()
    require(0 <= args.start < args.end <= 2910, 'Invalid exact source-frame interval')
    require(args.samples == 16, 'Keep the validated 16-sample EEVEE setting')
    commit, run, attempt = (os.environ.get(key) for key in
                            ('GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT'))
    require(isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit), 'Missing current commit')
    require(isinstance(run, str) and run.isdigit(), 'Missing current run')
    require(isinstance(attempt, str) and attempt.isdigit() and int(attempt) >= 1,
            'Missing current run attempt')
    frames = list(range(args.start, args.end))
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    require(not any(output.iterdir()), 'Use an empty output directory to reject stale frames')
    deliver = output / 'deliver'
    deliver.mkdir()
    started = time.monotonic()

    base_receipt = read_json(args.base / 'FINAL_RENDER_RECEIPT.json')
    require(base_receipt['task'] == TASK and base_receipt['commit'] == BASE_COMMIT and
            str(base_receipt['run_id']) == BASE_RUN, 'Wrong R6 base provenance')
    require(base_receipt['sha256'] == BASE_SHA and base_receipt['decode'] == 'PASS' and
            base_receipt['presentation_timing']['status'] == 'PASS', 'Unverified R6 base')
    name = base_receipt['file']
    require(Path(name).name == name and Path(name).suffix == '.mp4', 'Unsafe base filename')
    base_movie = (args.base / name).resolve()
    require(sha(base_movie) == BASE_SHA, 'R6 base movie hash mismatch')
    base_probe = probe(base_movie)
    require(len(base_probe['streams']) == 1, 'Base must be the silent visual master')
    validate_video(base_probe['streams'][0], 2910)

    bake_path = args.bake.resolve()
    bake_manifest = read_json(bake_path / 'manifest.json')
    require(bake_manifest['fps'] == 60 and bake_manifest['start'] == 0 and
            bake_manifest['end_exclusive'] == 2910, 'Incomplete current bake')
    require(bake_manifest['commit'] == commit and str(bake_manifest['run_id']) == run,
            'Bake belongs to another commit/run')
    require(sha(bake_path / (LANE + '.json')) == bake_manifest['lanes'][LANE]['sha256'],
            'Red bake hash mismatch')

    lane_dir = output / 'lanes' / LANE
    subprocess.run(['blender', '-b', '--factory-startup', '-t', '2', '--python',
                    str(ROOT / 'fire' / 'render_lane.py'), '--', '--lane', LANE,
                    '--frames', ','.join(map(str, frames)), '--output', str(lane_dir),
                    '--samples', str(args.samples), '--bake', str(bake_path)], check=True)

    decoded = output / 'base_frames'
    decoded.mkdir()
    select = f'select=between(n\\,{args.start}\\,{args.end - 1})'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-xerror', '-y',
                    '-i', str(base_movie), '-map', '0:v:0', '-an', '-vsync', '0',
                    '-vf', select + ',scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24',
                    '-frames:v', str(len(frames)), '-pix_fmt', 'rgb24', '-start_number', '0',
                    str(decoded / '%06d.png')], check=True)
    require({p.name for p in decoded.glob('*.png')} ==
            {f'{i:06d}.png' for i in range(len(frames))}, 'Missing decoded base frame')

    assembled = output / 'assembled'
    assembled.mkdir()
    raw_dir = deliver / 'raw_red_frames'
    raw_dir.mkdir()
    raw_entries = []
    for index, frame in enumerate(frames):
        lane_png = lane_dir / f'frame_{frame:06d}.png'
        lane_receipt = read_json(lane_png.with_suffix('.json'))
        require(lane_receipt['lane'] == LANE and lane_receipt['source_frame'] == frame and
                lane_receipt['blender_frame'] == frame + 1, 'Wrong rendered lane/frame')
        require(lane_receipt['commit'] == commit and str(lane_receipt['run_id']) == run and
                str(lane_receipt['run_attempt']) == attempt, 'Wrong rendered frame provenance')
        require(lane_receipt['sha256'] == sha(lane_png) and
                lane_receipt['actual_samples'] == args.samples, 'Invalid rendered lane receipt')
        base_png = decoded / f'{index:06d}.png'
        combined = assembled / f'{index:06d}.png'
        replace_lane(frame, base_png, lane_png, combined)
        with Image.open(base_png) as base_image, Image.open(combined) as review_image:
            base_image.load(); review_image.load()
            require(base_image.size == review_image.size == SIZE and
                    base_image.mode == review_image.mode == 'RGB', 'Wrong composed RGB canvas')
            for bounds in ((0, 0, SIZE[0], TOP), (0, BOTTOM, *SIZE)):
                require(base_image.crop(bounds).tobytes() == review_image.crop(bounds).tobytes(),
                        f'Pixels outside Red changed before encode at source frame {frame}')
        raw_png = raw_dir / f'RED_F{frame:06d}.png'
        shutil.copyfile(lane_png, raw_png)
        with Image.open(raw_png) as im:
            im.load()
            require(im.size == LANE_SIZE and im.mode == 'RGB', 'Wrong raw Red strip')
        raw_entries.append({'source_frame': frame, 'file': raw_png.name, 'sha256': sha(raw_png),
                            'width': LANE_SIZE[0], 'height': LANE_SIZE[1], 'lane': LANE})

    movie = deliver / f'FIRE_{args.start:06d}_{args.end:06d}_60fps.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '60',
                    '-start_number', '0', '-i', str(assembled / '%06d.png'), '-frames:v', str(len(frames)),
                    '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', '60',
                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
                    '-movie_timescale', '60000', '-video_track_timescale', '60000',
                    '-movflags', '+faststart', str(movie)], check=True)
    review_probe = probe(movie, count=True)
    require(len(review_probe['streams']) == 1, 'Review must have only the picture stream')
    validate_video(review_probe['streams'][0], len(frames))
    require(int(review_probe['streams'][0]['nb_read_frames']) == len(frames), 'Wrong decoded review count')
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(movie), '-f', 'null', '-'], check=True)
    review_frames = next((list(candidate) for candidate in
                          ((524, 534, 542), (1758, 1778, 1786, 1878))
                          if all(args.start <= frame < args.end for frame in candidate)),
                         [frames[index] for index in sorted({0, len(frames) // 2, len(frames) - 1})])
    for frame in review_frames:
        index = frame - args.start
        shutil.copyfile(assembled / f'{index:06d}.png', deliver / f'FIRE_F{frame:06d}.png')

    base_info = {'commit': BASE_COMMIT, 'run_id': BASE_RUN, 'sha256': BASE_SHA,
                 'file': name, 'receipt_sha256': sha(args.base / 'FINAL_RENDER_RECEIPT.json')}
    manifest = {'task': TASK, 'commit': commit, 'run_id': run, 'run_attempt': attempt,
                'lane': LANE, 'start_frame': args.start, 'end_frame_exclusive': args.end,
                'fps': 60, 'width': LANE_SIZE[0], 'height': LANE_SIZE[1],
                'base_master': base_info, 'frames': raw_entries}
    manifest_path = raw_dir / 'manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    receipt = {'task': TASK, 'start_frame': args.start, 'end_frame_exclusive': args.end,
               'source_frames': frames, 'output_frame_count': len(frames), 'fps': 60,
               'source_fps': 60, 'preview_stride': 1, 'width': SIZE[0], 'height': SIZE[1],
               'render_host': 'GitHub Actions', 'commit': commit, 'run_id': run, 'run_attempt': attempt,
               'elapsed_s': round(time.monotonic() - started, 3), 'file': movie.name,
               'video_sha256': sha(movie), 'decode': 'PASS', 'audio': 'silent visual review',
               'rendered_lanes': [LANE], 'base_master': base_info,
               'review_png_source_frames': review_frames,
               'outside_red_pixels_before_encode': 'PASS; identical to decoded R6 base RGB',
               'encoding_note': 'Only Red is newly rendered. Full-canvas review is recompressed once.',
               'raw_red_manifest': 'raw_red_frames/manifest.json',
               'raw_red_manifest_sha256': sha(manifest_path), 'user_quality_approval': False}
    (deliver / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    (deliver / 'ffprobe.json').write_text(json.dumps(review_probe, indent=2) + '\n')
    print('FIRE_SEQUENCE_COMPLETE ' + json.dumps({k: v for k, v in receipt.items()
                                                 if k != 'source_frames'}), flush=True)


if __name__ == '__main__':
    main()
