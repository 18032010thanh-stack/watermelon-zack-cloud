"""Replace a narrow raw-frame interval in one verified R5 shard on GitHub.

Fifteen base MP4 files are read byte-for-byte by the concat demuxer. Only the
affected base shard is decoded to RGB and encoded again. Provenance distinguishes
base renders, replacement renders, the mixed shard, and the final assembly.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image
from assemble_sequences import (TASK, FRAME_COUNT, FPS, SIZE, TIMESCALE,
                                require, probe_video, check_video)


ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = 'afe52e678fc54359781625cdc79fe58472f632ff'
BASE_RUN = '48744947388'
BASE_INTERVAL = (1274, 1456)
PATCH_INTERVAL = (1274, 1298)
BASE_SHARDS = 16


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def read_json(path):
    value = json.loads(Path(path).read_text(encoding='utf-8'))
    require(isinstance(value, dict), 'Expected JSON object: ' + str(path))
    return value


def valid_digest(value, description):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value),
            'Invalid SHA-256: ' + description)
    return value


def local_file(directory, name, basename=False):
    require(isinstance(name, str) and bool(name), 'Missing local filename')
    rel = Path(name)
    require(not rel.is_absolute() and '..' not in rel.parts and
            '\n' not in name and '\r' not in name and '\\' not in name,
            'Unsafe artifact path: ' + name)
    if basename:
        require(rel.name == name, 'Expected an artifact basename: ' + name)
    directory = directory.resolve()
    result = (directory / rel).resolve()
    require(result.is_relative_to(directory) and result.is_file(),
            'Missing or escaping artifact file: ' + name)
    return result


def interval_of(receipt):
    start, end = receipt.get('start_frame'), receipt.get('end_frame_exclusive')
    require(type(start) is int and type(end) is int and 0 <= start < end <= FRAME_COUNT,
            'Invalid source interval')
    return start, end


def validate_receipt(receipt, commit, run, interval=None):
    start, end = interval_of(receipt)
    require(interval is None or (start, end) == tuple(interval), 'Unexpected source interval')
    require(receipt.get('task') == TASK, 'Unexpected task')
    require(receipt.get('commit') == commit and str(receipt.get('run_id')) == run,
            'Receipt commit/run does not match its declared source')
    require(receipt.get('render_host') == 'GitHub Actions', 'Source is not a GitHub render')
    require(receipt.get('preview_stride') == 1 and receipt.get('fps') == FPS and
            receipt.get('source_fps') == FPS, 'Preview frames cannot enter the master')
    require((receipt.get('width'), receipt.get('height')) == SIZE, 'Wrong receipt dimensions')
    require(receipt.get('source_frames') == list(range(start, end)), 'Wrong source frame identities')
    require(receipt.get('output_frame_count') == end - start, 'Wrong receipt frame count')
    require(receipt.get('decode') == 'PASS', 'Source has no successful decode receipt')
    require(str(receipt.get('run_attempt', '')).isdigit() and int(receipt['run_attempt']) >= 1,
            'Invalid source run attempt')
    require(isinstance(receipt.get('file'), str) and Path(receipt['file']).suffix == '.mp4',
            'Source must name an MP4')
    valid_digest(receipt.get('video_sha256'), 'source video')
    return start, end


def validate_media(receipt, directory):
    movie = local_file(directory, receipt['file'], basename=True)
    require(digest(movie) == receipt['video_sha256'], 'Source video hash mismatch: ' + str(movie))
    _, video = probe_video(movie)
    settings = check_video(video, receipt['output_frame_count'])
    require(video.get('codec_name') == 'h264' and video.get('pix_fmt') == 'yuv420p',
            'Unexpected source codec/pixel format')
    require(all(video.get(key) == value for key, value in
                [('color_space', 'bt709'), ('color_transfer', 'bt709'),
                 ('color_primaries', 'bt709'), ('color_range', 'tv')]),
            'Unexpected source color encoding')
    return movie, settings


def load_base(directory):
    entries = []
    settings = None
    for path in sorted(directory.rglob('receipt.json')):
        receipt = read_json(path)
        if 'start_frame' not in receipt:
            continue
        validate_receipt(receipt, BASE_COMMIT, BASE_RUN)
        movie, current = validate_media(receipt, path.parent)
        require(settings is None or current == settings, 'Incompatible base stream settings')
        settings = current
        entries.append((receipt, movie))
    require(len(entries) == BASE_SHARDS, 'Expected exactly 16 verified R5 shard receipts')
    entries.sort(key=lambda pair: pair[0]['start_frame'])
    next_frame = 0
    for receipt, _ in entries:
        require(receipt['start_frame'] == next_frame, 'Gap, duplicate or overlapping base shard')
        next_frame = receipt['end_frame_exclusive']
    require(next_frame == FRAME_COUNT, 'Incomplete base frame coverage')
    affected = [entry for entry in entries if interval_of(entry[0]) == BASE_INTERVAL]
    require(len(affected) == 1, 'Expected exactly one affected base shard')
    return entries, affected[0], settings


def validate_optional_base_final(path, entries):
    if path is None:
        return {'provided': False, 'status': 'not required; verified 16 base shard receipts'}
    receipt = read_json(path)
    require(receipt.get('task') == TASK and receipt.get('commit') == BASE_COMMIT and
            str(receipt.get('run_id')) == BASE_RUN, 'Wrong optional base master provenance')
    require(receipt.get('frames') == FRAME_COUNT and receipt.get('fps') == FPS and
            (receipt.get('width'), receipt.get('height')) == SIZE and receipt.get('decode') == 'PASS',
            'Invalid optional base master receipt')
    require(receipt.get('presentation_timing', {}).get('status') == 'PASS',
            'Optional base master has no presentation timing pass')
    supplied = receipt.get('shards', [])
    require(isinstance(supplied, list) and len(supplied) == BASE_SHARDS,
            'Optional base master does not list 16 shards')
    supplied = sorted(supplied, key=lambda item: item['start_frame'])
    for previous, (base, _) in zip(supplied, entries):
        validate_receipt(previous, BASE_COMMIT, BASE_RUN, interval_of(base))
        require(previous['video_sha256'] == base['video_sha256'],
                'Optional base master lists a different shard hash')
    expected_hash = valid_digest(receipt.get('sha256'), 'optional base master')
    name = receipt.get('file')
    require(isinstance(name, str) and Path(name).name == name, 'Invalid optional master basename')
    result = {'provided': True, 'receipt_sha256': digest(path), 'declared_video_sha256': expected_hash,
              'status': 'receipt and shard provenance verified; base master media not supplied'}
    if (path.parent / name).is_file():
        movie = local_file(path.parent, name, basename=True)
        require(digest(movie) == expected_hash, 'Optional base master video hash mismatch')
        _, stream = probe_video(movie)
        check_video(stream, FRAME_COUNT)
        result['status'] = 'receipt, shard provenance and supplied base master hash/metadata verified'
    return result


def load_patch_candidate(receipt_path, task, commit, run, settings):
    receipt = read_json(receipt_path)
    validate_receipt(receipt, commit, run, PATCH_INTERVAL)
    artifact_task = local_file(receipt_path.parent, 'patch_task.json', basename=True)
    require(digest(artifact_task) == task['sha256'], 'Artifact patch task differs from authorized task')
    _, patch_settings = validate_media(receipt, receipt_path.parent)
    require(patch_settings == settings, 'Incompatible patch preview stream settings')
    name = receipt.get('raw_patch_manifest')
    require(name == 'raw_patch_frames/manifest.json', 'Missing canonical raw patch manifest')
    manifest_path = local_file(receipt_path.parent, name)
    manifest_hash = valid_digest(receipt.get('raw_patch_manifest_sha256'), 'raw frame manifest')
    require(digest(manifest_path) == manifest_hash, 'Raw patch manifest hash mismatch')
    manifest = read_json(manifest_path)
    require(manifest.get('task') == TASK and manifest.get('commit') == commit and
            str(manifest.get('run_id')) == run, 'Wrong raw-frame render provenance')
    require(interval_of(manifest) == PATCH_INTERVAL, 'Wrong raw patch frame interval')
    if 'run_attempt' in manifest:
        require(str(manifest['run_attempt']) == str(receipt['run_attempt']), 'Raw frame attempt mismatch')
    rows = manifest.get('frames')
    require(isinstance(rows, list) and len(rows) == PATCH_INTERVAL[1] - PATCH_INTERVAL[0],
            'Raw patch must contain exactly 24 frame records')
    frames = {}
    for row, expected in zip(rows, range(*PATCH_INTERVAL)):
        require(isinstance(row, dict) and type(row.get('source_frame')) is int and
                row['source_frame'] == expected, 'Raw frames must be ordered, complete and unique')
        require(row.get('file') == f'FIRE_F{expected:06d}.png', 'Wrong raw patch PNG basename')
        require((row.get('width'), row.get('height')) == SIZE, 'Wrong raw frame dimensions')
        png = local_file(manifest_path.parent, row['file'], basename=True)
        require(digest(png) == valid_digest(row.get('sha256'), 'raw PNG'), 'Raw patch PNG hash mismatch')
        with Image.open(png) as im:
            require(im.format == 'PNG' and im.size == SIZE and im.mode == 'RGB',
                    'Raw replacement must be an actual full-size RGB PNG')
            im.load()
        frames[expected] = png
    require({p.name for p in manifest_path.parent.glob('FIRE_F*.png')} ==
            {row['file'] for row in rows}, 'Unlisted or missing raw patch PNG')
    if 'patch_task_sha256' in receipt:
        require(receipt['patch_task_sha256'] == task['sha256'], 'Patch task receipt digest mismatch')
    return receipt, manifest, manifest_hash, frames


def load_patch(directory, task, commit, run, settings):
    attempts, rejected = {}, []
    for path in sorted(directory.rglob('receipt.json')):
        try:
            receipt = read_json(path)
            validate_receipt(receipt, commit, run, PATCH_INTERVAL)
            attempts.setdefault(int(receipt['run_attempt']), []).append(path)
        except (OSError, ValueError, KeyError) as exc:
            rejected.append({'file': str(path.relative_to(directory)), 'reason': str(exc)})
    require(attempts, 'No same-commit/run R6 patch sequence receipts')
    for attempt in sorted(attempts, reverse=True):
        valid = []
        for path in attempts[attempt]:
            try:
                candidate = load_patch_candidate(path, task, commit, run, settings)
                valid.append(candidate)
            except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
                rejected.append({'file': str(path.relative_to(directory)),
                                 'run_attempt': attempt, 'reason': str(exc)})
        if valid:
            require(len({(item[0]['video_sha256'], item[2]) for item in valid}) == 1,
                    f'Ambiguous valid patch outputs within run attempt {attempt}')
            return (*valid[0], rejected)
    raise ValueError('No valid R6 patch media/manifest in any same-commit/run attempt')


def encode_replacement(base_movie, frames, output, settings):
    start, end = BASE_INTERVAL
    replacement_dir = output / 'replacement'
    replacement_dir.mkdir()
    movie = replacement_dir / f'PATCHED_FIRE_{start:06d}_{end:06d}_{FPS}fps.mp4'
    with tempfile.TemporaryDirectory(prefix='.patch_rgb_', dir=output) as temporary:
        rgb = Path(temporary)
        # Decode this source MP4 only. Other base MP4 files never enter an encoder.
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-xerror', '-y',
                        '-i', str(base_movie), '-map', '0:v:0', '-an', '-vsync', '0',
                        '-vf', 'scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24',
                        '-pix_fmt', 'rgb24', '-start_number', '0', str(rgb / '%06d.png')], check=True)
        require({p.name for p in rgb.glob('*.png')} ==
                {f'{n:06d}.png' for n in range(end - start)},
                'Decoded affected shard does not contain exactly 182 RGB frames')
        for frame, png in frames.items():
            replacement = rgb / f'{frame - start:06d}.png'
            shutil.copyfile(png, replacement)
            require(digest(replacement) == digest(png), 'Raw PNG replacement copy changed bytes')
        # These are the same sequence encoding flags as run_sequence.py.
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
                        '-framerate', str(FPS), '-start_number', '0', '-i', str(rgb / '%06d.png'),
                        '-frames:v', str(end - start),
                        '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
                        '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-pix_fmt', 'yuv420p',
                        '-r', str(FPS), '-color_primaries', 'bt709', '-color_trc', 'bt709',
                        '-colorspace', 'bt709', '-color_range', 'tv',
                        '-movie_timescale', str(TIMESCALE), '-video_track_timescale', str(TIMESCALE),
                        '-movflags', '+faststart', str(movie)], check=True)
    _, stream = probe_video(movie)
    require(check_video(stream, end - start) == settings, 'Reencoded shard is incompatible')
    return movie


def validate_final(movie):
    probe, stream = probe_video(movie, decoded_frames=True)
    check_video(stream, FRAME_COUNT)
    require(int(stream['nb_read_frames']) == FRAME_COUNT, 'Wrong decoded final frame count')
    frames = probe.pop('frames')
    require(len(frames) == FRAME_COUNT, 'Missing final frame timestamps')
    time_base = Fraction(stream['time_base'])
    pts = []
    for index, frame in enumerate(frames):
        raw = frame.get('pts')
        require(raw is not None, f'Missing PTS at frame {index}')
        timestamp = int(raw)
        require('best_effort_timestamp' not in frame or
                int(frame['best_effort_timestamp']) == timestamp,
                f'Decoded best-effort timestamp differs from PTS at frame {index}')
        require(timestamp * time_base == Fraction(index, FPS),
                f'Presentation time gap or duplicate at frame {index}: {timestamp}')
        pts.append(timestamp)
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(movie), '-f', 'null', '-'], check=True)
    timing = {'status': 'PASS', 'decoded_frames': len(pts), 'time_base': stream['time_base'],
              'first_pts': pts[0], 'last_pts': pts[-1], 'step_ticks': TIMESCALE // FPS,
              'duration_s': float(Fraction(FRAME_COUNT, FPS))}
    return probe, stream, timing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--patch', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base-final-receipt', type=Path)
    args = parser.parse_args()
    commit, run = os.environ.get('GITHUB_SHA'), os.environ.get('GITHUB_RUN_ID')
    require(isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit) and
            isinstance(run, str) and run.isdigit(), 'Current GITHUB_SHA/GITHUB_RUN_ID required')
    require(str(os.environ.get('GITHUB_RUN_ATTEMPT', '')).isdigit() and
            int(os.environ['GITHUB_RUN_ATTEMPT']) >= 1, 'Current GITHUB_RUN_ATTEMPT required')
    require(commit != BASE_COMMIT and run != BASE_RUN, 'Patch must retain its distinct R6 provenance')
    task_path = args.patch / 'patch_task.json'
    if not task_path.is_file():
        task_path = ROOT / 'patch_task.json'
    task_value = read_json(task_path)
    require(task_value.get('base_commit') == BASE_COMMIT and
            str(task_value.get('base_run_id')) == BASE_RUN, 'Wrong pinned R5 base provenance')
    require(task_value.get('base_affected_interval') == list(BASE_INTERVAL) and
            task_value.get('patch_interval') == list(PATCH_INTERVAL), 'Unexpected authorized patch scope')
    require(task_value.get('affected_lane') == 'madness' and
            isinstance(task_value.get('reason'), str) and bool(task_value['reason'].strip()),
            'Patch must describe the authorized Madness correction')
    require(task_value.get('task_id') == TASK, 'Wrong patch task_id')
    task = {'file': task_path.name, 'sha256': digest(task_path), 'content': task_value}
    base = args.base.resolve()
    patch = args.patch.resolve()
    output = args.output.resolve()
    require(base.is_dir() and patch.is_dir(), 'Base/patch input directory missing')
    require(not output.is_relative_to(base) and not output.is_relative_to(patch) and
            not base.is_relative_to(output) and not patch.is_relative_to(output),
            'Output must be separate from the preserved input directories')
    output.mkdir(parents=True, exist_ok=True)
    require(not any(output.iterdir()), 'Use an empty output directory to prevent stale receipts')
    entries, affected, settings = load_base(base)
    optional = args.base_final_receipt
    if optional is None and (base / 'FINAL_RENDER_RECEIPT.json').is_file():
        optional = base / 'FINAL_RENDER_RECEIPT.json'
    optional_status = validate_optional_base_final(optional, entries)
    patch_receipt, manifest, manifest_hash, frames, rejected = load_patch(patch, task, commit, run, settings)
    changed_movie = encode_replacement(affected[1], frames, output, settings)
    changed_hash = digest(changed_movie)
    changed_receipt = {
        'task': TASK, 'commit': commit, 'run_id': run, 'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
        'render_host': 'GitHub Actions', 'origin': 'mixed-source RGB reencode; not a fresh 182-frame render',
        'start_frame': BASE_INTERVAL[0], 'end_frame_exclusive': BASE_INTERVAL[1],
        'source_frames': list(range(*BASE_INTERVAL)), 'output_frame_count': BASE_INTERVAL[1] - BASE_INTERVAL[0],
        'fps': FPS, 'source_fps': FPS, 'preview_stride': 1, 'width': SIZE[0], 'height': SIZE[1],
        'file': changed_movie.name, 'video_sha256': changed_hash,
        'base_render_receipt': affected[0], 'replacement_render_receipt': patch_receipt,
        'replacement_interval': list(PATCH_INTERVAL), 'raw_replacement_frames': len(frames),
        'decoded_base_frames_retained': BASE_INTERVAL[1] - BASE_INTERVAL[0] - len(frames),
        'decode': 'PASS; verified within the fully decoded final master', 'user_quality_approval': False}
    ordered = [(changed_receipt, changed_movie) if interval_of(r) == BASE_INTERVAL else (r, p)
               for r, p in entries]
    listing = output / 'concat.txt'
    for _, path in ordered:
        require('\n' not in str(path) and '\r' not in str(path), 'Unsafe concat filename')
    listing.write_text(''.join("file '" + str(path.resolve()).replace("'", "'\\''") + "'\n" +
                               f"duration {receipt['output_frame_count'] / FPS:.9f}\n"
                               for receipt, path in ordered), encoding='utf-8')
    movie = output / 'FIRE_REFERENCE_VISUAL_1080x1920_60fps.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0',
                    '-i', str(listing), '-map', '0:v:0', '-an', '-c:v', 'copy',
                    '-movie_timescale', str(TIMESCALE), '-video_track_timescale', str(TIMESCALE),
                    '-movflags', '+faststart', str(movie)], check=True)
    probe, video, timing = validate_final(movie)
    preserved = []
    for receipt, path in entries:
        require(digest(path) == receipt['video_sha256'], 'A preserved base input changed during assembly')
        if interval_of(receipt) != BASE_INTERVAL:
            preserved.append({'interval': list(interval_of(receipt)), 'file': receipt['file'],
                              'sha256': receipt['video_sha256'], 'byte_exact': True,
                              'commit': receipt['commit'], 'run_id': receipt['run_id']})
    require(len(preserved) == 15, 'Expected exactly 15 untouched MP4 shards')
    changed_receipt['decode'] = 'PASS'
    (changed_movie.parent / 'receipt.json').write_text(
        json.dumps(changed_receipt, indent=2) + '\n', encoding='utf-8')
    summary = {
        'task': TASK, 'commit': commit, 'run_id': run,
        'assembly_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'), 'assembly_kind': 'mixed R5/R6 frame patch',
        'commit_meaning': 'R6 assembler and replacement render; not the origin of all final frames',
        'frames': int(video['nb_read_frames']), 'fps': FPS, 'width': SIZE[0], 'height': SIZE[1],
        'duration_s': timing['duration_s'], 'decode': 'PASS', 'presentation_timing': timing,
        'file': movie.name, 'sha256': digest(movie), 'audio': 'not present; visual master',
        'user_quality_approval': False, 'shards': [r for r, _ in ordered], 'rejected_candidates': rejected,
        'provenance': {'base_commit': BASE_COMMIT, 'base_run_id': BASE_RUN,
                       'patch_commit': commit, 'patch_run_id': run, 'patch_task': task,
                       'base_affected_interval': list(BASE_INTERVAL), 'patch_interval': list(PATCH_INTERVAL),
                       'affected_lane': task_value['affected_lane'], 'reason': task_value['reason'],
                       'base_affected_video_sha256': affected[0]['video_sha256'],
                       'reencoded_affected_video_sha256': changed_hash,
                       'preserved_base_shards': preserved, 'base_final_receipt': optional_status,
                       'raw_patch_manifest_sha256': manifest_hash, 'raw_patch_manifest': manifest,
                       'encoding_note': '15 base MP4s copied by concat; the affected 182-frame shard is '
                                        'reencoded from 158 decoded base frames and 24 raw R6 RGB PNGs. '
                                        'The 158 retained frames undergo one additional lossy encode.'}}
    (output / 'FINAL_RENDER_RECEIPT.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    (output / 'ffprobe.json').write_text(json.dumps(probe, indent=2) + '\n', encoding='utf-8')
    print('FINAL_PATCH_COVERAGE_PASS 2910 frames at 60fps; 15 base MP4 hashes preserved; '
          '24 raw R6 frames; exact decoded presentation timing', flush=True)


if __name__ == '__main__':
    main()
