"""Recompute full r06/r07 native-input scope in isolated byte-frozen workers.

Run only after root freezes r07. This writes the exact changed-frame union for
the native patch request; it never renders, approves quality, or changes audio.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ep01_scope', ROOT / 'merge_scoped_preview.py')
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
C, require = M.C, M.require


def worker(root, dest, start=0, end=1107):
    sys.path.insert(0, str(root))
    import render
    import ep01_contract
    before, _ = M.package(root, ep01_contract.REVISION)
    rows = []
    require(0 <= start < end <= 1107, 'Invalid worker frame range')
    for frame in range(start, end):
        row = {'frame': frame, 'modes': {}}
        for mode in ('beauty', 'no_fx'):
            canvas, _ = render.assemble_canvas(frame, no_fx=(mode == 'no_fx'))
            require(hasattr(canvas, 'label_avoid_boxes'), 'Missing label-avoidance inputs')
            data = {'commands': canvas.commands, 'label_avoid_boxes': canvas.label_avoid_boxes,
                    'canvas_attributes': {k: v for k, v in vars(canvas).items()
                                          if k not in {'commands', 'label_avoid_boxes'}}}
            row['modes'][mode] = {'command_count': len(canvas.commands),
                                  **{k + '_sha256': M.digest(v) for k, v in data.items()},
                                  'native_input_sha256': M.digest(data)}
        rows.append(row)
    require(M.package(root, ep01_contract.REVISION)[0] == before, 'Worker source changed')
    result = {'revision': ep01_contract.REVISION, 'source_hashes': before,
              'profile': M.PROFILE, 'font_sha256': C.file_digest(M.FONT),
              'frame_range_end_exclusive': [start, end], 'frames': rows}
    dest.write_text(json.dumps(result, indent=2) + '\n')


def ranges(frames):
    result = []
    for frame in frames:
        if result and result[-1][1] == frame:
            result[-1][1] += 1
        else:
            result.append([frame, frame + 1])
    return result


def prove(args):
    old, new = args.old.resolve(), args.new.resolve()
    old_hashes, _ = M.package(old, 'r06')
    new_hashes, _ = M.package(new, 'r07')
    M.backend_check(old, new, old_hashes, new_hashes)
    raw, base = C.json_bytes(args.base_receipt.resolve())
    require(C.digest(raw) == C.sha(args.base_receipt_sha256, 'base receipt SHA256'), 'Pinned base receipt changed')
    require(base.get('revision') == 'r06' and base.get('render_dependencies', {}).get('r06') == old_hashes and
            base.get('frame_count') == 1107 and base.get('visual_profile') == M.PROFILE,
            'Base source/profile differs from frozen r06')
    with tempfile.TemporaryDirectory(prefix='ep01-r07-scope-') as temporary:
        temp = Path(temporary)
        jobs = []
        for label, root, hashes in [('r06', old, old_hashes), ('r07', new, new_hashes)]:
            copied = temp / label
            copied.mkdir()
            for name, expected in hashes.items():
                data = (root / name).read_bytes()
                require(C.digest(data) == expected, 'Source changed while freezing worker input')
                (copied / name).write_bytes(data)
            for start in range(0, 1107, 111):
                end = min(start + 111, 1107)
                jobs.append((label, copied, temp / f'{label}_{start:04d}_{end:04d}.json', start, end))
        def run(job):
            label, copied, dest, start, end = job
            process = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                                      '--worker', str(copied), str(dest),
                                      '--start-frame', str(start), '--end-frame', str(end)], cwd=copied,
                                     capture_output=True, text=True, timeout=240)
            require(process.returncode == 0, 'Scope worker failed: ' + process.stderr[-2000:])
            value = json.loads(dest.read_text())
            require(value['revision'] == label and value['frame_range_end_exclusive'] == [start, end] and
                    [r['frame'] for r in value['frames']] == list(range(start, end)), 'Worker batch coverage differs')
            print(json.dumps({'completed_revision': label, 'frame_range_end_exclusive': [start, end]}), flush=True)
            return value
        with ThreadPoolExecutor(max_workers=8) as pool:
            batches = list(pool.map(run, jobs))
        snapshots = {}
        for label, hashes in [('r06', old_hashes), ('r07', new_hashes)]:
            selected = [row for row in batches if row['revision'] == label]
            require(all(row['source_hashes'] == hashes and row['profile'] == M.PROFILE and
                        row['font_sha256'] == base['font_scope_sha256'] for row in selected), 'Worker batch identity differs')
            frames = sorted((frame for row in selected for frame in row['frames']), key=lambda row: row['frame'])
            require([row['frame'] for row in frames] == list(range(1107)), 'Batched worker coverage differs')
            snapshots[label] = {'revision': label, 'source_hashes': hashes, 'profile': M.PROFILE,
                                'font_sha256': base['font_scope_sha256'], 'frames': frames,
                                'worker_batch_ranges_end_exclusive': [row['frame_range_end_exclusive'] for row in selected]}
        a, b = snapshots['r06'], snapshots['r07']
    require(a['source_hashes'] == old_hashes and b['source_hashes'] == new_hashes, 'Worker source identity differs')
    require(a['profile'] == b['profile'] == M.PROFILE and
            a['font_sha256'] == b['font_sha256'] == base['font_scope_sha256'], 'Profile/font changed since accepted base')
    require([r['frame'] for r in a['frames']] == [r['frame'] for r in b['frames']] == list(range(1107)), 'Worker coverage differs')
    changed = {mode: [] for mode in ('beauty', 'no_fx')}
    comparisons = []
    for left, right in zip(a['frames'], b['frames']):
        frame = left['frame']
        equal = {}
        for mode in changed:
            equal[mode] = left['modes'][mode] == right['modes'][mode]
            if not equal[mode]:
                changed[mode].append(frame)
        comparisons.append({'frame': frame, 'equal_native_inputs': equal})
    union = sorted(set(changed['beauty']) | set(changed['no_fx']))
    require(union, 'No changed inputs found for the intended r07 repair')
    require(M.package(old, 'r06')[0] == old_hashes and M.package(new, 'r07')[0] == new_hashes and
            C.file_digest(args.base_receipt.resolve()) == args.base_receipt_sha256, 'Inputs changed during scope proof')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    snapshots = {}
    for label, value in [('R07_SCOPE_BASE_INPUTS', a), ('R07_SCOPE_CURRENT_INPUTS', b)]:
        path = args.output.parent / (label + '.json')
        path.write_text(json.dumps(value, indent=2) + '\n')
        snapshots[label] = {'file': str(path.resolve()), 'sha256': C.file_digest(path)}
    args.patch_frames.parent.mkdir(parents=True, exist_ok=True)
    args.patch_frames.write_text(json.dumps(union, indent=2) + '\n')
    result = {'schema': 'ep01.r07-full-native-input-scope.v1', 'status': 'SCOPE_COMPARISON_COMPLETE',
              'created_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'frame_count': 1107, 'mode_count': 2,
              'old_revision': 'r06', 'new_revision': 'r07', 'old_source_hashes': old_hashes, 'new_source_hashes': new_hashes,
              'base_receipt': str(args.base_receipt.resolve()), 'base_receipt_sha256': args.base_receipt_sha256,
              'profile': M.PROFILE, 'font_sha256': a['font_sha256'],
              'method': 'Fresh -I -B workers execute exact ten-module copies in disjoint 111-frame batches with full0..1106 coverage, beauty and no_fx. Canonical finite JSON hashes preserve command insertion order and cover label avoidance plus every other Canvas attribute. Native backend identical; only contract REVISION may differ.',
              'execution': {'workers': 8, 'maximum_frames_per_batch': 111,
                            'prior_unbatched_attempt': 'TIMEOUT_NO_RECEIPT_AFTER_240_SECONDS'},
              'changed_frames_by_mode': changed, 'changed_ranges_end_exclusive': {k: ranges(v) for k, v in changed.items()},
              'changed_union': union, 'changed_union_ranges_end_exclusive': ranges(union),
              'unchanged_in_both_modes': [f for f in range(1107) if f not in union],
              'patch_selection': {'file': str(args.patch_frames.resolve()), 'sha256': C.file_digest(args.patch_frames), 'count': len(union)},
              'worker_snapshots': snapshots, 'comparisons': comparisons,
              'script_sha256': C.file_digest(Path(__file__).resolve()), 'quality_approval': 'NOT_ASSERTED',
              'audio_listening': 'NOT_TESTED', 'pixel_equality_of_unrendered_r07': 'NOT_CLAIMED'}
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'report': str(args.output.resolve()), 'changed_count': len(union),
                      'changed_ranges': ranges(union), 'patch_selection': result['patch_selection'],
                      'new_source_hashes': new_hashes}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', type=Path, nargs=2)
    parser.add_argument('--start-frame', type=int, default=0)
    parser.add_argument('--end-frame', type=int, default=1107)
    for name in ('old', 'new', 'base-receipt', 'output', 'patch-frames'):
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--base-receipt-sha256')
    args = parser.parse_args()
    if args.worker:
        return worker(*args.worker, start=args.start_frame, end=args.end_frame)
    require(all(getattr(args, k) for k in ('old', 'new', 'base_receipt', 'base_receipt_sha256', 'output', 'patch_frames')), 'Missing proof inputs')
    prove(args)


if __name__ == '__main__':
    main()
