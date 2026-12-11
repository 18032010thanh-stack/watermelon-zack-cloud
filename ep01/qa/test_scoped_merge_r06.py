"""Only the new three-source merge guards; requires frozen r05 and current r06."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import merge_scoped_preview as M


def main():
    historical = ROOT.parent / 'ep01_frozen_r05'
    before, _ = M.package(historical, 'r05')
    current, _ = M.package(ROOT, 'r06')
    checks = []
    def reject(name, fn, expected):
        try:
            fn()
        except M.C.CollectionError as exc:
            assert expected in str(exc), (name, str(exc))
            checks.append({'test': name, 'status': 'PASS_EXPECTED_REJECTION', 'reason': str(exc)})
        else:
            raise AssertionError('Unexpected acceptance: ' + name)

    # Coverage fixtures only; these rows are never offered as authenticated media.
    old = {f: {'frame': f} for f in range(602)}
    middle = {f: {'frame': f} for f in range(602, 719)}
    new = {f: {'frame': f} for f in range(719, 1107)}
    options = {'intermediate_rows': middle, 'intermediate_expected': sorted(middle), 'current_revision': 'r06'}
    result = M.select_frames(old, [new], sorted(old), **options)
    assert len(result) == 1107 and {r['provenance_revision'] for r in result.values()} == {'r04', 'r05', 'r06'}
    checks.append({'test': 'three_source_disjoint_exact_coverage_only', 'status': 'PASS', 'media_approval': False})
    reject('old_intermediate_overlap', lambda: M.select_frames(old, [new], sorted(old),
           intermediate_rows={**middle, 0: old[0]}, intermediate_expected=[0, *sorted(middle)], current_revision='r06'),
           'overlapping historical')
    reject('current_overrides_intermediate', lambda: M.select_frames(old, [{**new, 602: middle[602]}], sorted(old), **options),
           'overlapping selected')
    reject('r06_missing_intermediate', lambda: M.select_frames(old, [{**middle, **new}], sorted(old), current_revision='r06'),
           'requires the intermediate')
    reject('frozen_r05_mislabeled_r06', lambda: M.package(historical, 'r06'), 'Unexpected episode contract')
    legacy = M.select_frames(old, [{**middle, **new}], sorted(old))
    assert len(legacy) == 1107 and legacy[602]['provenance_revision'] == 'r05'
    checks.append({'test': 'legacy_r05_two_source_coverage_signature', 'status': 'PASS', 'media_approval': False})
    M.scope_check(historical, ROOT, before, current, [782, 800])
    checks.append({'test': 'actual_unchanged_intermediate_scope', 'status': 'PASS', 'frames': [782, 800]})
    reject('actual_changed_intermediate_frame783', lambda: M.scope_check(historical, ROOT, before, current, [783]),
           'changed actual canvas inputs')
    assert M.package(historical, 'r05')[0] == before and M.package(ROOT, 'r06')[0] == current
    report = {'status': 'PASS_NEW_THREE_SOURCE_CHECKS', 'helper_sha256': M.C.file_digest(ROOT / 'merge_scoped_preview.py'),
              'frozen_r05_hashes': before, 'current_r06_hashes': current, 'checks': checks,
              'original_media_or_sources_modified': False, 'full_merge': 'NOT_RUN', 'quality_approval': 'NOT_ASSERTED'}
    (ROOT / 'qa/SCOPED_MERGE_R06_TESTS.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
