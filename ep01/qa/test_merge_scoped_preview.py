"""Local acceptance/rejection checks; never alter authentic receipts or media."""
from pathlib import Path
import json
import os
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import merge_scoped_preview as M


def run():
    old = ROOT.parent / "ep01_frozen_r04"
    old_hashes, old_constants = M.package(old, "r04")
    current_hashes, _ = M.package(ROOT, "r05")
    collection = ROOT / "verified_g2_r04_profile"
    rows, _ = M.verify_collection(collection, old_hashes, old_constants, old=True)
    results = [{"test": "actual_649_png_16_archive_acceptance", "status": "PASS",
                "count": len(rows), "archive_count": len({r['archive'] for r in rows.values()})}]
    assert len(rows) == 649

    def rejects(name, fn, expected):
        try:
            fn()
        except M.C.CollectionError as exc:
            assert expected in str(exc), (name, str(exc))
            results.append({"test": name, "status": "PASS_EXPECTED_REJECTION", "reason": str(exc)})
        else:
            raise AssertionError("Unexpected acceptance: " + name)

    base = json.loads((collection / "merged_receipt.json").read_text())
    with tempfile.TemporaryDirectory(prefix="merge-tests-", dir=ROOT / "qa") as tmp:
        fixture = Path(tmp) / "collection"
        fixture.mkdir()
        for p in collection.glob("*.png"):
            os.link(p, fixture / p.name)
        receipt = fixture / "merged_receipt.json"
        def altered(change, expected_hashes=old_hashes):
            record = json.loads(json.dumps(base))
            change(record)
            receipt.write_text(json.dumps(record))
            return M.verify_collection(fixture, expected_hashes, old_constants, old=True)
        rejects("wrong_profile", lambda: altered(lambda r: r['visual_profile'].update(samples=32)), "profile mismatch")
        rejects("untrusted_top_level_source_claim",
                lambda: altered(lambda r: r.update(render_dependencies={**old_hashes, 'ep01_props.py': '0'*64},
                                                   render_dependencies_sha256=M.digest({**old_hashes, 'ep01_props.py': '0'*64})),
                                {**old_hashes, 'ep01_props.py': '0'*64}), "Render dependency mismatch")
        rejects("tampered_original_head_in_frame",
                lambda: altered(lambda r: r['frames'][0].update(head_sha='0'*40)), "authenticated original receipt")
        receipt.write_text(json.dumps(base))
        target = fixture / base['frames'][0]['file']
        original = target.read_bytes()
        target.unlink()  # Break the test hardlink before making an intentional corruption.
        target.write_bytes(original[:-4] + b'FAIL')
        rejects("altered_collection_png", lambda: M.verify_collection(fixture, old_hashes, old_constants, old=True), "PNG SHA-256 differs")
        # Exercise full PNG decoding independently of hash rejection.
        target.write_bytes(b'not a PNG')
        badrow = {**rows[base['frames'][0]['frame']], 'source_file': str(target),
                  'bytes': target.stat().st_size, 'sha256': M.C.file_digest(target)}
        rejects("matching_hash_invalid_png_decode", lambda: M.C.png_verify(badrow, M.PROFILE), "Full PNG decode failed")

    rejects("actual_nofx_collection", lambda: M.verify_collection(ROOT / 'verified_g2_r04_nofx', old_hashes, old_constants, old=True), "beauty collection")
    snapshots = M.scope_check(old, ROOT, old_hashes, current_hashes, [32, 128, 230, 516, 600, 720, 756, 878, 946])
    results.append({"test": "actual_unchanged_frame_scope_acceptance", "status": "PASS",
                    "frames": [r['frame'] for r in snapshots[0]['frames']]})
    rejects("actual_changed_shadow_frame", lambda: M.scope_check(old, ROOT, old_hashes, current_hashes, [850]), "changed actual canvas inputs")
    # Coverage-only checks use dummy row data. They do not claim artifact or full-merge approval.
    old_set = sorted(rows)
    complement = {f: {'frame': f} for f in range(1107) if f not in rows}
    selection = M.select_frames(rows, [complement], old_set)
    assert sorted(selection) == list(range(1107))
    results.append({"test": "coverage_partition_only", "status": "PASS", "artifact_approval": False})
    missing = dict(complement)
    missing.pop(next(iter(missing)))
    rejects("missing_current_frame", lambda: M.select_frames(rows, [missing], old_set), "coverage failed")
    rejects("current_overrides_old_whitelist", lambda: M.select_frames(rows, [complement, {old_set[0]: {'frame': old_set[0]}}], old_set), "overlapping selected frame")
    rejects("duplicate_current_frame", lambda: M.select_frames(rows, [complement, complement], old_set), "overlapping selected frame")
    assert M.package(old, 'r04')[0] == old_hashes and M.package(ROOT, 'r05')[0] == current_hashes
    result = {'status': 'PASS_BOUNDED_CHECKS', 'helper_sha256': M.C.file_digest(ROOT / 'merge_scoped_preview.py'),
              'old_source_hashes': old_hashes, 'current_source_hashes_at_test': current_hashes,
              'checks': results, 'full_current_r05_merge': 'NOT_TESTED_PENDING_CURRENT_NATIVE_FRAMES',
              'quality_or_playback_approval': 'NOT_ASSERTED', 'authentic_inputs_modified': False}
    (ROOT / 'qa/SCOPED_MERGE_HELPER_TESTS.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    run()
