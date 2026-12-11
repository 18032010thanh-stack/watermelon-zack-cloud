#!/usr/bin/env python3
"""Current-task orchestration. Production artifacts exclude source media.

python shredder/render/runner.py --request shredder/requests/render.json --plan
python shredder/render/runner.py --request ... --shard gate --output output/gate
python shredder/render/runner.py --request ... --probe-source --output output/source-probe

Manifest sources: parts (ordered path/sha256/bytes records), youtube (pinned
sha256 and exact dimensions/fps/frames), secure (transient runner private key),
or prebaked (cache_dir and optional
caches records with frame/path/sha256/bytes). All frames are ZERO BASED inclusive.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
FRAME_COUNT = 2508
WIDTH, HEIGHT, FPS = 1080, 1920, 60
GATE_FRAMES = [0, 240, 480, 720, 900, 1200, 1440, 1560, 1800, 2160, 2400, 2507]
QA_FRAMES = [0, 120, 240, 360, 480, 600, 720, 840, 900, 1020, 1140, 1200,
             1320, 1440, 1500, 1560, 1680, 1800, 1920, 2040, 2160, 2280, 2400, 2507]
FULL_RANGES = [(0, 627), (628, 1255), (1256, 1883), (1884, 2507)]


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def source_path(value):
    """Only checkout-relative source/manifest paths are accepted."""
    p = (ROOT / value).resolve()
    if not p.is_relative_to(ROOT):
        raise ValueError('Input path leaves checkout')
    return p


def read_json(path):
    return json.loads(Path(path).read_text())


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')


def run(argv, **kw):
    return subprocess.run([str(x) for x in argv], check=True, **kw)


def probe(path, count=True):
    args = ['ffprobe', '-v', 'error', '-select_streams', 'v:0']
    if count:
        args += ['-count_frames']
    args += ['-show_entries', 'stream=codec_name,width,height,avg_frame_rate,r_frame_rate,nb_frames,nb_read_frames,pix_fmt,duration:format=duration,size',
             '-of', 'json', path]
    d = json.loads(run(args, capture_output=True, text=True, timeout=90).stdout)
    if not d.get('streams'):
        raise ValueError('No decoded video stream')
    s = d['streams'][0]
    num, den = map(int, s['avg_frame_rate'].split('/'))
    return {'width': int(s['width']), 'height': int(s['height']),
            'fps': num / den, 'fps_rational': s['avg_frame_rate'],
            'frames': int(s.get('nb_read_frames', s.get('nb_frames', -1))),
            'codec': s['codec_name'], 'pixel_format': s.get('pix_fmt'),
            'duration': float(s.get('duration', d.get('format', {}).get('duration', 0))),
            'bytes': Path(path).stat().st_size, 'sha256': sha256(path)}


def validate_video(d, manifest, count=FRAME_COUNT, strict_hash=True):
    for k, v in [('width', WIDTH), ('height', HEIGHT), ('frames', count)]:
        if d[k] != int(manifest.get(k, v)) or d[k] != v:
            raise ValueError(f'Wrong source {k}: {d[k]}, expected {v}')
    if not math.isclose(d['fps'], FPS, abs_tol=1e-8):
        raise ValueError('Source fps is not exactly 60')
    if strict_hash:
        if not re.fullmatch(r'[0-9a-f]{64}', manifest.get('sha256', '')):
            raise ValueError('Source manifest must pin the complete source SHA-256')
        if d['sha256'] != manifest['sha256']:
            raise ValueError('Complete source SHA-256 mismatch')
        if 'bytes' in manifest and d['bytes'] != manifest['bytes']:
            raise ValueError('Complete source byte count mismatch')


def load_request(path):
    p = source_path(path)
    req = read_json(p)
    if req.get('mode') not in ('gate', 'full'):
        raise ValueError('mode must be gate or full')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', req.get('request_id', '')):
        raise ValueError('Invalid request_id')
    digest = sha256(p)
    if os.environ.get('EXPECTED_REQUEST_SHA256', digest) != digest:
        raise ValueError('Request hash changed after planning')
    tol = req.get('geometry_tolerance', 1)
    if isinstance(tol, bool) or not isinstance(tol, int) or not 0 <= tol <= 4:
        raise ValueError('Invalid geometry tolerance')
    return req, digest


def shards(req):
    if req['mode'] == 'gate':
        ids = req.get('frames', GATE_FRAMES)
        if not ids or any(type(x) is not int or x < 0 or x >= FRAME_COUNT for x in ids):
            raise ValueError('Invalid gate frame identities')
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate gate frame identities')
        return [{'id': 'gate', 'frames': sorted(ids)}]
    return [{'id': f'frames-{a:06d}-{b:06d}', 'start': a, 'end': b}
            for a, b in FULL_RANGES]


def do_plan(req, digest):
    items = shards(req)
    manifest_path = source_path(req.get('source_manifest', 'shredder/data/input_manifest.json'))
    manifest = read_json(manifest_path)
    if manifest.get('source_kind') not in ('parts', 'youtube', 'prebaked', 'secure'):
        raise ValueError('Unsupported source_kind')
    if req['mode'] == 'full' and manifest['source_kind'] == 'prebaked':
        raise ValueError('Full production requires verified video source')
    parallel = min(4, len(items), max(1, int(req.get('max_parallel', 4))))
    outputs = {'matrix': json.dumps({'include': items}, separators=(',', ':')),
               'parallel': str(parallel), 'request_id': req['request_id'],
               'request_sha256': digest,
               'probe_youtube': 'true' if req.get('probe_youtube') else 'false'}
    print(json.dumps(outputs, indent=2))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            for k, v in outputs.items():
                f.write(f'{k}={v}\n')


def verify_record(path, record):
    if 'bytes' in record and path.stat().st_size != int(record['bytes']):
        raise ValueError(f'Byte count mismatch: {path.name}')
    if 'sha256' in record and sha256(path) != record['sha256']:
        raise ValueError(f'SHA-256 mismatch: {path.name}')


def youtube_fetch(work, video_id='hFXSsazuXYw'):
    if video_id != 'hFXSsazuXYw':
        raise ValueError('Only the current explicitly supplied video is allowed')
    # Optional bounded availability probe. No browser cookies or account credentials.
    install = run([sys.executable, '-m', 'pip', 'install', '--quiet',
                   '--disable-pip-version-check', 'yt-dlp'], capture_output=True,
                  text=True, timeout=35)
    version = run([sys.executable, '-m', 'yt_dlp', '--version'], capture_output=True,
                  text=True, timeout=10).stdout.strip()
    cmd = [sys.executable, '-m', 'yt_dlp', '--no-playlist', '--no-progress',
           '--no-warnings', '--socket-timeout', '10', '--retries', '1',
           '--fragment-retries', '1', '--extractor-retries', '1',
           '--concurrent-fragments', '4', '--max-filesize', '150M',
           '-f', 'bestvideo[width=1080][height=1920][fps=60][ext=mp4]/bestvideo[width=1080][height=1920][fps=60]',
           '-o', str(work / 'source.%(ext)s'), f'https://www.youtube.com/watch?v={video_id}']
    run(cmd, capture_output=True, text=True, timeout=60)
    candidates = [p for p in work.glob('source.*') if p.suffix in ('.mp4', '.webm', '.mkv')]
    if len(candidates) != 1:
        raise ValueError('Expected exactly one video-only source download')
    return candidates[0], version


def acquire_source(manifest, work, req, shard_id):
    kind = manifest['source_kind']
    if kind == 'parts':
        parts = manifest.get('parts', [])
        if not parts:
            raise ValueError('Source part list is empty')
        dest = work / 'source.mp4'
        with dest.open('wb') as out:
            for part in parts:
                p = source_path(part['path'])
                if not part.get('sha256') or 'bytes' not in part:
                    raise ValueError('Each source part needs sha256 and bytes')
                verify_record(p, part)
                with p.open('rb') as src:
                    shutil.copyfileobj(src, out, 1024 * 1024)
        helper = None
    elif kind == 'youtube':
        dest, helper = youtube_fetch(work, manifest.get('youtube_id', 'hFXSsazuXYw'))
    elif kind == 'secure':
        dest = work / 'source.mp4'
        run([sys.executable, source_path('shredder/render/secure_transport.py'),
             'receive', '--manifestpath', manifest.get('secure_manifest', 'shredder/data/secure_payload.json'),
             '--request', req['request_id'], '--shard', shard_id, '--out', dest], timeout=780)
        helper = None
    else:
        raise ValueError('acquire_source is only valid for parts/youtube')
    info = probe(dest)
    validate_video(info, manifest)
    info['source_kind'] = kind
    if helper:
        info['yt_dlp_version'] = helper
    return dest, info


def source_probe(req, output):
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    record = {'source_kind': 'youtube', 'youtube_id': 'hFXSsazuXYw',
              'source_in_artifact': False, 'available': False}
    with tempfile.TemporaryDirectory(prefix='shredder-youtube-') as td:
        try:
            src, version = youtube_fetch(Path(td))
            info = probe(src)
            validate_video(info, {}, strict_hash=False)
            record.update(info)
            preserved = output / ('source_media' + src.suffix)
            shutil.copyfile(src, preserved)
            record.update(available=True, yt_dlp_version=version,
                          source_in_artifact=True, source_artifact_file=preserved.name,
                          source_artifact_retention_days=1)
        except Exception as exc:
            # Keep bounded diagnostic text. Successful source retention is explicit.
            record['error_type'] = type(exc).__name__
            record['error'] = str(exc)[:1500]
            if isinstance(exc, subprocess.CalledProcessError):
                record['stderr'] = (exc.stderr or '')[-2000:]
    record['wall_seconds'] = round(time.monotonic() - started, 3)
    save_json(output / 'source_probe.json', record)
    print(json.dumps(record, indent=2))


def bake_range(src, binary, cache, first, count, tolerance, logs):
    # Seek to an integer second, then select exact remaining frame indices. This
    # avoids fractional timestamp rounding at 60 fps and retains source ordering.
    seek_second, offset = divmod(first, FPS)
    decoder = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(seek_second), '-i', src,
               '-map', '0:v:0', '-an', '-vf', f'select=between(n\\,{offset}\\,{offset + count - 1})',
               '-frames:v', str(count), '-fps_mode', 'passthrough',
               '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    with (logs / f'bake-{first:06d}.log').open('w') as log:
        ff = subprocess.Popen([str(x) for x in decoder], stdout=subprocess.PIPE, stderr=log)
        baker = subprocess.Popen([str(binary), str(WIDTH), str(HEIGHT), str(tolerance),
                                  str(cache), str(first), str(count)], stdin=ff.stdout,
                                 stdout=log, stderr=log)
        ff.stdout.close()
        try:
            brc = baker.wait(timeout=600)
            frc = ff.wait(timeout=30)
        except BaseException:
            baker.kill(); ff.kill(); baker.wait(); ff.wait()
            raise
    if brc or frc:
        raise RuntimeError(f'Geometry bake failed: decoder={frc}, baker={brc}; see log')
    for frame in range(first, first + count):
        if not (cache / f'frame_{frame:06d}.qmsz').is_file():
            raise RuntimeError(f'Missing baked frame {frame}')


def cache_records(manifest):
    records = {}
    for r in manifest.get('caches', manifest.get('cache_files', [])):
        frame = r.get('frame')
        if frame is None:
            match = re.search(r'frame_(\d+)\.qmsz$', r['path'])
            if not match:
                raise ValueError('Cannot infer cache frame identity')
            frame = int(match.group(1))
        records[int(frame)] = r
    return records


def verify_cache(cache, ids, manifest):
    records = cache_records(manifest)
    totals = {'frames': len(ids), 'bytes': 0, 'quads_min': None, 'quads_max': 0,
              'sha256': {}, 'max_tolerance': 0}
    for frame in ids:
        p = cache / f'frame_{frame:06d}.qmsz'
        if frame in records:
            verify_record(p, records[frame])
        raw = zlib.decompress(p.read_bytes())
        magic, w, h, n, tol = struct.unpack_from('<4sHHII', raw)
        if magic != b'QMS2' or (w, h) != (WIDTH, HEIGHT) or len(raw) != 16 + n * 11:
            raise ValueError(f'Invalid QMS2 cache at frame {frame}')
        totals['bytes'] += p.stat().st_size
        totals['sha256'][str(frame)] = sha256(p)
        totals['quads_min'] = n if totals['quads_min'] is None else min(n, totals['quads_min'])
        totals['quads_max'] = max(n, totals['quads_max'])
        totals['max_tolerance'] = max(tol, totals['max_tolerance'])
    return totals


def quality_metrics(src, rendered, ids, work):
    if src is None:
        return {'comparison': 'not_run_no_source_in_prebaked_gate', 'frames': []}
    records = []
    for frame in ids:
        reference = work / 'qa_reference.png'
        second, offset = divmod(frame, FPS)
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', str(second), '-i', src,
             '-vf', f'select=eq(n\\,{offset})', '-frames:v', '1', reference],
            capture_output=True, timeout=30)
        stats = work / 'psnr.txt'
        process = run(['ffmpeg', '-nostdin', '-v', 'info', '-i', reference,
                       '-i', rendered / f'{frame:06d}.png', '-lavfi',
                       f'psnr=stats_file={stats}', '-frames:v', '1', '-f', 'null', '-'],
                      capture_output=True, text=True, timeout=30)
        records.append({'frame': frame, 'time_seconds': frame / FPS,
                        'psnr_stats': stats.read_text().strip(),
                        'psnr_summary': next((line.strip() for line in process.stderr.splitlines()
                                              if 'PSNR ' in line), '')})
    return {'comparison': 'decoded_source_vs_blender_png_ffmpeg_psnr', 'frames': records}


def do_render(req, digest, shard_id, output):
    started = time.monotonic()
    selected = next((x for x in shards(req) if x['id'] == shard_id), None)
    if selected is None:
        raise ValueError('Unknown shard identity')
    ids = selected.get('frames') or list(range(selected['start'], selected['end'] + 1))
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output directory is not empty; refusing mixed attempts')
    output.mkdir(parents=True, exist_ok=True)
    logs = output / 'logs'; logs.mkdir()
    manifest_path = source_path(req.get('source_manifest', 'shredder/data/input_manifest.json'))
    manifest = read_json(manifest_path)
    identity = {'request_id': req['request_id'], 'request_sha256': digest,
                'source_manifest_sha256': sha256(manifest_path), 'shard': shard_id,
                'mode': req['mode'], 'frame_ids': ids, 'frame_count': len(ids),
                'frame_index_origin': 0, 'fps': FPS, 'width': WIDTH, 'height': HEIGHT,
                'head_sha': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
                'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
                'job_key': os.environ.get('GITHUB_JOB'),
                'renderer_sha256': sha256(source_path('shredder/render/render_mesh.py')),
                'baker_sha256': sha256(source_path('shredder/tools/region_bake.cpp')),
                'runner_sha256': sha256(Path(__file__)),
                'geometry_tolerance': req.get('geometry_tolerance', 1),
                'runtime_archive_sha256': '8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09',
                'source_media_in_artifact': False, 'audio_in_artifact': False}
    save_json(output / 'request_receipt.json', identity)
    with tempfile.TemporaryDirectory(prefix='shredder-render-') as td:
        work = Path(td)
        cache = work / 'cache'; cache.mkdir()
        pngs = work / 'frames'; pngs.mkdir()
        src = None
        if manifest['source_kind'] == 'prebaked':
            if req['mode'] != 'gate':
                raise ValueError('Prebaked mode is only an initial visual gate')
            records = cache_records(manifest)
            for frame in ids:
                record = records.get(frame, {})
                p = source_path(record.get('path', f"{manifest.get('cache_dir', 'shredder/data/gate_cache')}/frame_{frame:06d}.qmsz"))
                verify_record(p, record)
                shutil.copyfile(p, cache / f'frame_{frame:06d}.qmsz')
            identity['source'] = {'source_kind': 'prebaked', 'source_video_available': False}
        else:
            src, identity['source'] = acquire_source(manifest, work, req, shard_id)
            binary = work / 'region_bake'
            compile_log = logs / 'compile.log'
            with compile_log.open('w') as log:
                run(['g++', '-O3', '-std=c++17', source_path('shredder/tools/region_bake.cpp'),
                     '-lz', '-o', binary], stdout=log, stderr=log, timeout=120)
            if req['mode'] == 'full':
                bake_range(src, binary, cache, ids[0], len(ids), req.get('geometry_tolerance', 1), logs)
            else:
                for frame in ids:
                    bake_range(src, binary, cache, frame, 1, req.get('geometry_tolerance', 1), logs)
        identity['cache'] = verify_cache(cache, ids, manifest)
        if identity['cache']['max_tolerance'] > req.get('geometry_tolerance', 1):
            raise ValueError('Cached approximation exceeds requested quality')
        blend = output / 'SHREDDER_GATE.blend'
        command = ['blender', '-b', '--threads', str(req.get('blender_threads', 4)),
                   '--python', source_path('shredder/render/render_mesh.py'), '--',
                   '--cache', cache, '--out', pngs]
        if req['mode'] == 'gate':
            command += ['--frames', ','.join(map(str, ids)), '--save-blend', blend]
        else:
            command += ['--start', str(ids[0]), '--end', str(ids[-1])]
        # Workbench offscreen on a GitHub CPU runner requires a virtual display.
        if shutil.which('xvfb-run'):
            command = ['xvfb-run', '-a', '-s', '-screen 0 1280x1920x24'] + command
        env = dict(os.environ, LIBGL_ALWAYS_SOFTWARE='1', MESA_GL_VERSION_OVERRIDE='4.5')
        with (logs / 'blender.log').open('w') as log:
            run(command, stdout=log, stderr=subprocess.STDOUT, env=env, timeout=4500)
        renderer = read_json(pngs / 'render_receipt.json')
        rendered_ids = [r['frame'] for r in renderer['frames']]
        if rendered_ids != ids or not renderer.get('no_image_textures'):
            raise ValueError('Renderer identity or texture policy mismatch')
        if not renderer.get('blender', '').startswith('5.0.1'):
            raise ValueError('Expected pinned Blender 5.0.1')
        for record in renderer['frames']:
            p = pngs / f"{record['frame']:06d}.png"
            if not p.is_file() or sha256(p) != record['sha256']:
                raise ValueError('Rendered frame integrity mismatch')
        shutil.copyfile(pngs / 'render_receipt.json', output / 'render_receipt.json')
        keep = ids if req['mode'] == 'gate' else [x for x in QA_FRAMES if x in ids]
        quality = quality_metrics(src, pngs, keep, work)
        save_json(output / 'quality_metrics.json', quality)
        qa = output / 'qa'; qa.mkdir()
        for frame in keep:
            shutil.copyfile(pngs / f'{frame:06d}.png', qa / f'{frame:06d}.png')
        if req['mode'] == 'full':
            movie = output / f'shard_{ids[0]:06d}_{ids[-1]:06d}_RGB_LOSSLESS.mp4'
            with (logs / 'encode.log').open('w') as log:
                run(['ffmpeg', '-nostdin', '-v', 'warning', '-y', '-framerate', str(FPS),
                     '-start_number', str(ids[0]), '-i', pngs / '%06d.png',
                     '-frames:v', str(len(ids)), '-an', '-c:v', 'libx264rgb', '-crf', '0',
                     '-preset', 'medium', '-pix_fmt', 'rgb24', '-r', str(FPS),
                     '-video_track_timescale', '15360', '-movflags', '+faststart', movie],
                    stdout=log, stderr=log, timeout=600)
            media = probe(movie)
            if (media['width'], media['height'], media['frames'], media['fps']) != (WIDTH, HEIGHT, len(ids), FPS):
                raise ValueError('Encoded output coverage mismatch')
            run(['ffmpeg', '-nostdin', '-v', 'error', '-i', movie, '-f', 'null', '-'],
                capture_output=True, timeout=120)
            media.update(file=movie.name, decode_verified=True, audio=False,
                         encoding='libx264rgb CRF 0, lossless RGB')
            identity['media'] = media
        # A contact sheet is a convenience only; full size PNGs remain the visual gate.
        listing = work / 'qa_concat.txt'
        listing.write_text(''.join(f"file '{(qa / f'{f:06d}.png').as_posix()}'\n" for f in keep))
        columns = min(4, len(keep)); rows = math.ceil(len(keep) / columns)
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', listing,
             '-vf', f'scale=270:480,tile={columns}x{rows}:padding=4:margin=4:color=white',
             '-frames:v', '1', output / 'contact_sheet.jpg'], capture_output=True, timeout=60)
    # TemporaryDirectory removes source video, decoded frames and geometry caches.
    identity.update(wall_seconds=round(time.monotonic() - started, 3),
                    preserved_qa_frames=keep, renderer_version=renderer['blender'],
                    technical_validation='PASS', visual_approval='pending_direct_review')
    save_json(output / 'request_receipt.json', identity)
    print(json.dumps({k: identity[k] for k in ('request_id', 'shard', 'frame_count', 'wall_seconds', 'technical_validation', 'visual_approval')}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--request', required=True)
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('--probe-source', action='store_true')
    parser.add_argument('--shard')
    parser.add_argument('--output')
    args = parser.parse_args()
    req, digest = load_request(args.request)
    if args.plan:
        do_plan(req, digest)
    elif args.probe_source:
        source_probe(req, Path(args.output).resolve())
    else:
        if not args.shard or not args.output:
            parser.error('--shard and --output are required for rendering')
        do_render(req, digest, args.shard, Path(args.output).resolve())


if __name__ == '__main__':
    main()
