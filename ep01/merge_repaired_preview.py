#!/usr/bin/env python3
"""Strictly replace an explicit r07 patch in an authenticated full r06 preview.

Required inputs: --base, --base-receipt-sha256, --base-source (frozen r06),
--patch-collection (strict collector output), --patch-expected (JSON frame list),
--current-source (r07) and --output. Existing outputs are never overwritten.

The supplied base receipt SHA is the trust anchor for the completed, previously
verified r06 merge. Its source/scope chain is checked, every base PNG is hashed
and fully decoded again, and all unreplaced canvas inputs are independently
recomputed against r07. This produces technical provenance, never quality gates.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ep01_scoped_merge", HERE / "merge_scoped_preview.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
C, require = M.C, M.require


def read_base(directory, expected_receipt_sha, frozen_source, hashes):
    C.sha(expected_receipt_sha, "required base receipt SHA256")
    raw, record = C.json_bytes(directory / "merged_receipt.json")
    require(C.digest(raw) == expected_receipt_sha, "Base receipt SHA256 differs from supplied trust anchor")
    require(record.get("schema") == "ep01.scoped-preview-merge.v1" and record.get("revision") == "r06" and
            record.get("mode") == "beauty" and record.get("status") == "TECHNICAL_PASS" and
            record.get("media_decode") == "PASS", "Base is not a completed technical r06 beauty merge")
    require(record.get("task_id") == "stair-forward-ep01-20261211" and record.get("frame_count") == 1107 and
            record.get("expected_frames") == list(range(1107)) and record.get("missing_frames") == [] and
            record.get("duplicate_frames") == [], "Base full-frame coverage is not exact")
    require(M.canonical(record.get("visual_profile")) == M.canonical(M.PROFILE), "Base visual profile differs")
    deps = record.get("render_dependencies")
    require(isinstance(deps, dict) and set(deps) == {"r04", "r05", "r06"} and deps["r06"] == hashes,
            "Base does not bind the exact frozen r06 ten-module source")
    for label, values in deps.items():
        require(isinstance(values, dict) and set(values) == M.DEPS, f"Invalid {label} dependency inventory")
        for name, value in values.items():
            C.sha(value, label + " " + name)
    frozen_raw, frozen = C.json_bytes(frozen_source / "FROZEN_SOURCE.json")
    declarations = [frozen[k] for k in ("source_files", "render_dependencies") if k in frozen]
    require(frozen.get("revision") == "r06" and declarations and all(value == hashes for value in declarations),
            "Frozen r06 catalogue does not match its actual source bytes")
    C.sha(frozen.get("head_sha"), "frozen r06 head", C.SHA1)
    C.positive_id(frozen.get("run_id"), "frozen r06 run")
    tracked = {directory / "merged_receipt.json": expected_receipt_sha,
               frozen_source / "FROZEN_SOURCE.json": C.digest(frozen_raw)}
    for key, filename in [("script_sha256", "merge_scoped_preview.py"),
                          ("strict_collector_sha256", "collect_verified_frames.py")]:
        path = frozen_source / filename
        require(C.file_digest(path) == record.get(key), "Base verification helper differs from frozen receipt: " + filename)
        tracked[path] = record[key]
    selections = {"r04": C.frame_list(record.get("old_expected_frames"), "base r04 selection", 1107),
                  "r05": C.frame_list(record.get("intermediate_expected_frames"), "base r05 selection", 1107)}
    require(not set(selections["r04"]) & set(selections["r05"]), "Historical base selections overlap")
    scope_keys = {"old", "current", "intermediate", "current_for_intermediate"}
    require(set(record.get("scope_snapshots", {})) == scope_keys, "Base historical scope receipts are incomplete")
    scopes = {}
    for key in sorted(scope_keys):
        path = directory / ("scope_" + key + ".json")
        scope_raw, scope = C.json_bytes(path)
        require(M.digest(scope) == record["scope_snapshots"][key], "Base scope snapshot digest mismatch: " + key)
        source_revision = {"old": "r04", "intermediate": "r05"}.get(key, "r06")
        require(scope.get("source_hashes") == deps[source_revision] and scope.get("profile") == M.PROFILE and
                scope.get("font_sha256") == record.get("font_scope_sha256"), "Base scope source/profile differs")
        scopes[key] = scope
        tracked[path] = C.digest(scope_raw)
    for label, a, b in [("r04", "old", "current"), ("r05", "intermediate", "current_for_intermediate")]:
        require(scopes[a].get("frames") == scopes[b].get("frames") and
                [r["frame"] for r in scopes[a]["frames"]] == selections[label], "Base historical equality/coverage proof differs")
    rows = {}
    for row in record.get("frames", []):
        frame = row.get("frame")
        require(type(frame) is int and 0 <= frame < 1107 and frame not in rows, "Duplicate or invalid base frame")
        require(row.get("file") == f"frame_{frame:06d}.png" and row.get("source_mode") == "primary_beauty" and
                type(row.get("bytes")) is int and row["bytes"] > 0, "Invalid base beauty PNG entry")
        label = "r04" if frame in selections["r04"] else "r05" if frame in selections["r05"] else "r06"
        require(row.get("provenance_revision") == label, "Base per-frame revision differs from historical selections")
        C.sha(row.get("head_sha"), "base original head", C.SHA1)
        C.positive_id(row.get("run_id"), "base original run")
        for key in ("sha256", "receipt_sha256", "render_manifest_sha256", "archive_sha256",
                    "original_source_inventory_sha256", "original_render_settings_sha256", "v10_receipt_sha256"):
            C.sha(row.get(key), "base frame " + key)
        if label in M.HISTORICAL:
            require((row["head_sha"], row["run_id"], row.get("request_id")) == M.HISTORICAL[label],
                    "Base historical run/head/request differs")
            scope = row.get("recomputed_scope", {})
            require(scope.get("frame") == frame and scope.get("historical_revision") == label and
                    scope.get("compared_to_revision") == "r06", "Base frame lacks its r06 historical scope binding")
            authoritative = scopes["old" if label == "r04" else "intermediate"]["frames"][selections[label].index(frame)]
            require(all(scope.get(k) == v for k, v in authoritative.items()), "Base per-frame scope differs from snapshot")
        rows[frame] = {**row, "prior_base_source_file": row["source_file"],
                       "source_file": str(directory / row["file"]), "base_receipt_sha256": expected_receipt_sha}
    require(set(rows) == set(range(1107)), "Base frame entries do not cover 0..1106")
    actual = set()
    for path in directory.rglob("*"):
        require(not path.is_symlink(), "Symlink in base collection: " + str(path))
        if path.is_file() and path.suffix.lower() == ".png":
            actual.add(path.relative_to(directory).as_posix())
    require(actual == {f"frame_{f:06d}.png" for f in range(1107)}, "Base PNG inventory differs")
    with ThreadPoolExecutor(max_workers=8) as executor:
        verified = list(executor.map(lambda row: C.png_verify(row, M.PROFILE), [rows[f] for f in range(1107)]))
    return {r["frame"]: r for r in verified}, record, tracked


def select_repaired(base_rows, patch_rows, expected_patch):
    require(set(base_rows) == set(range(1107)), "Base selection is not full 0..1106")
    frames = C.frame_list(expected_patch, "expected patch", 1107)
    require(set(patch_rows) == set(frames), "Patch collection must match the exact replacement selection")
    selected = {f: dict(patch_rows[f], provenance_revision="r07", reuse="CURRENT_R07_PATCH") if f in patch_rows else
                dict(base_rows[f], reuse="RECOMPUTED_R06_BASE_EQUALS_R07") for f in range(1107)}
    return selected, [f for f in range(1107) if f not in patch_rows]


def scope_check_batched(old, current, old_hashes, current_hashes, frames, *, batch_size=111):
    """Run the unchanged strict worker on bounded selections, then bind all batches."""
    frames = C.frame_list(frames, "reused scope frames", 1107)
    require(frames and type(batch_size) is int and 1 <= batch_size <= 111, "Invalid bounded scope batch")
    batches = [frames[start:start + batch_size] for start in range(0, len(frames), batch_size)]
    def run(selection):
        return M.scope_check(old, current, old_hashes, current_hashes, selection)
    with ThreadPoolExecutor(max_workers=4) as executor:
        pairs = list(executor.map(run, batches))
    combined = []
    for index, hashes in enumerate((old_hashes, current_hashes)):
        selected = [pair[index] for pair in pairs]
        require(all(row["source_hashes"] == hashes and row["profile"] == M.PROFILE and
                    row["font_sha256"] == pairs[0][0]["font_sha256"] for row in selected),
                "Scope source/profile/font differs between batches")
        require(all([row["frame"] for row in snapshot["frames"]] == batch
                    for snapshot, batch in zip(selected, batches)), "Scope batch selection differs")
        rows = [row for snapshot in selected for row in snapshot["frames"]]
        require([row["frame"] for row in rows] == frames, "Aggregate scope coverage differs")
        combined.append({"source_hashes": hashes, "profile": M.PROFILE,
                         "font_sha256": pairs[0][0]["font_sha256"], "frames": rows})
    require(combined[0]["frames"] == combined[1]["frames"], "Aggregate scope inputs differ")
    evidence = {"maximum_frames_per_batch": batch_size, "maximum_concurrent_pairs": 4,
                "subprocess_timeout_seconds": 180, "frame_count": len(frames),
                "batches": [{"frames": batch, "base_snapshot_sha256": M.digest(pair[0]),
                             "current_snapshot_sha256": M.digest(pair[1])}
                            for batch, pair in zip(batches, pairs)]}
    return tuple(combined), evidence


def merge(args):
    output, base, current = args.output.resolve(), args.base.resolve(), args.current_source.resolve()
    frozen, patch_collection = args.base_source.resolve(), args.patch_collection.resolve()
    require(not output.exists(), "Output already exists; refusing overwrite")
    require(not output.is_relative_to(base) and not output.is_relative_to(patch_collection), "Output is inside an input collection")
    old_hashes, _ = M.package(frozen, "r06")
    current_hashes, constants = M.package(current, "r07")
    base_rows, base_record, tracked = read_base(base, args.base_receipt_sha256, frozen, old_hashes)
    selection_raw, expected_patch = C.json_bytes(args.patch_expected.resolve())
    patch_rows, files = M.verify_collection(patch_collection, current_hashes, constants)
    tracked.update(files)
    tracked[args.patch_expected.resolve()] = C.digest(selection_raw)
    selected, reused = select_repaired(base_rows, patch_rows, expected_patch)
    require(reused, "This scoped-repair helper requires an unreplaced base region")
    snapshots, scope_batches = scope_check_batched(frozen, current, old_hashes, current_hashes, reused)
    require(snapshots[0]["font_sha256"] == base_record.get("font_scope_sha256"),
            "Scope font bytes changed since the accepted r06 base")
    stable = lambda: M.package(frozen, "r06")[0] == old_hashes and M.package(current, "r07")[0] == current_hashes
    require(stable(), "Sources changed during repaired merge")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".repaired-merge-", dir=output.parent))
    try:
        for frame, row in selected.items():
            src, dst = Path(row["source_file"]), staging / row["file"]
            fingerprint = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
            require(not src.is_symlink() and fingerprint(src.stat()) == row["_fingerprint"], "Verified source PNG changed before linking")
            os.link(src, dst, follow_symlinks=False)
            require(fingerprint(dst.stat()) == row["_fingerprint"] and C.file_digest(dst) == row["sha256"], "Merged PNG bytes differ")
        require(stable() and all(C.file_digest(p) == value for p, value in tracked.items()), "Source/receipt/archive changed before publication")
        scope = {r["frame"]: r for r in snapshots[0]["frames"]}
        frames = []
        for frame, row in selected.items():
            clean = {k: v for k, v in row.items() if not k.startswith("_")}
            clean["validated_against_revision"] = "r07"
            if frame in scope:
                clean["prior_r06_scope"] = clean.pop("recomputed_scope", None)
                clean["recomputed_scope_r06_to_r07"] = scope[frame]
            frames.append(clean)
        record = {"schema": "ep01.repaired-preview-merge.v1", "status": "TECHNICAL_PASS", "revision": "r07",
                  "task_id": constants["TASK_ID"], "mode": "beauty", "visual_profile": M.PROFILE,
                  "quality_approval": "NOT_ASSERTED", "playback_status": "NOT_TESTED", "media_decode": "PASS",
                  "frame_count": 1107, "expected_frames": list(range(1107)), "missing_frames": [], "duplicate_frames": [],
                  "replacement_frames": sorted(patch_rows), "reused_base_frames": reused,
                  "base_receipt": str(base / "merged_receipt.json"), "base_receipt_sha256": args.base_receipt_sha256,
                  "base_source": str(frozen), "render_dependencies": {**base_record["render_dependencies"], "r07": current_hashes},
                  "scope_snapshots": {"base_r06": M.digest(snapshots[0]), "current_r07": M.digest(snapshots[1])},
                  "scope_batches": scope_batches,
                  "scope_method": "Fresh isolated source copies recompute ordered commands, label avoidance and every other Canvas attribute for every unreplaced frame in disjoint bounded batches, with exact aggregate coverage and source/profile/font equality. Native backend unchanged; contract differs only in REVISION. Prior r06 provenance remains bound to the supplied base receipt SHA.",
                  "script_sha256": C.file_digest(Path(__file__).resolve()),
                  "scope_helper_sha256": C.file_digest(HERE / "merge_scoped_preview.py"),
                  "strict_collector_sha256": C.file_digest(HERE / "collect_verified_frames.py"),
                  "created_at": dt.datetime.now(dt.timezone.utc).isoformat(), "frames": frames}
        for label, value in [("scope_base_r06", snapshots[0]), ("scope_current_r07", snapshots[1]), ("merged_receipt", record)]:
            (staging / (label + ".json")).write_text(json.dumps(value, indent=2) + "\n")
        require(not output.exists(), "Output appeared during merge")
        staging.rename(output)
        return record
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for key in ("base", "base-source", "patch-collection", "patch-expected", "current-source", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--base-receipt-sha256", required=True)
    args = parser.parse_args()
    try:
        record = merge(args)
    except (C.CollectionError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps({"status": record["status"], "frame_count": 1107, "reused_frames": len(record["reused_base_frames"]),
                      "replacement_frames": len(record["replacement_frames"]), "receipt": str(args.output.resolve() / "merged_receipt.json")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
