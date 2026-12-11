#!/usr/bin/env python3
"""Merge pinned historical selections with strictly verified current beauty frames.

Example:
  python merge_scoped_preview.py --old-source ../ep01_frozen_r04 \
    --old-collection verified_g2_r04_profile --old-expected qa/R05_REUSE_OLD_FRAMES.json \
    --current-source . --current-collection verified_r05 --output verified_g3_r05

For r06 also require --current-revision r06 --intermediate-source ../ep01_frozen_r05
--intermediate-collection verified_g2_r05 --intermediate-expected <r05-whitelist.json>.
The current collection option may be repeated for disjoint repair/G3 collections.
Its exact union must complement both historical whitelists in 0..1106. No overlap,
fallback, changed old frame, no-FX input, or perceptual approval is accepted.
Original artifacts/receipts are revalidated with the unchanged strict collector.
Scope is recomputed in isolated workers over byte-frozen source copies, never
read from a caller's assertion. No rendering, audio changes or network actions.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("strict_ep01_collector", HERE / "collect_verified_frames.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
require = C.require
DEPS = frozenset({"canvas.py", "stage.py", "base_motion.py", "base_props.py", "renderer_base.py",
                  "ep01_contract.py", "ep01_stage.py", "ep01_motion.py", "ep01_props.py", "render.py"})
PROFILE = {"width": 540, "height": 960, "fps": 30, "samples": 16, "seed": 411201,
           "blender_version": "5.0.1", "render_engine": "BLENDER_CYCLES_CPU",
           "reference_pixels_used": False, "source_frame_mapping": "blender=source+1", "no_fx": False}
OLD_HEAD = "51b6b75683fa1501f59279b54744524bbeb52a54"
OLD_RUN = 48823365040
HISTORICAL = {
    "r04": (OLD_HEAD, OLD_RUN, "g2-r04-motion-pairs"),
    "r05": ("6d41c2da624a76dee710dff9dd92cf18d8e6b01c", 48827700580, "g2-r05-repair-pairs"),
}
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def package(root, revision):
    require(C.DEPENDENCIES == DEPS, "Strict collector dependency scope changed")
    hashes = {}
    for name in sorted(DEPS):
        p = root / name
        require(p.is_file() and not p.is_symlink(), f"Missing regular source dependency: {p}")
        hashes[name] = C.file_digest(p)
    constants = {}
    for node in ast.parse((root / "ep01_contract.py").read_text()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {"TASK_ID", "FRAME_COUNT", "FPS", "SEED", "REVISION"}:
                constants[name] = ast.literal_eval(node.value)
    require(constants == {"TASK_ID": "stair-forward-ep01-20261211", "FRAME_COUNT": 1107,
                          "FPS": 30, "SEED": 411201, "REVISION": revision}, "Unexpected episode contract")
    return hashes, constants


def backend_check(old, current, old_hashes, current_hashes):
    for name in ("canvas.py", "renderer_base.py"):
        require(old_hashes[name] == current_hashes[name], f"Native backend changed: {name}")
    def signature(root, name):
        tree = ast.parse((root / name).read_text())
        if name == "render.py":
            excluded = {"assemble_canvas", "layout_labels", "_font_dimensions"}
            tree.body = [n for n in tree.body if not isinstance(n, ast.FunctionDef) or n.name not in excluded]
        else:
            tree.body = [n for n in tree.body if not (isinstance(n, ast.Assign) and
                         any(isinstance(t, ast.Name) and t.id == "REVISION" for t in n.targets))]
        return ast.dump(tree, include_attributes=False)
    require(signature(old, "render.py") == signature(current, "render.py"),
            "Native render adapter/runtime setup changed outside captured canvas assembly")
    require(signature(old, "ep01_contract.py") == signature(current, "ep01_contract.py"),
            "Episode contract changed beyond the revision label")


def snapshot_worker(root, frames_path, output):
    # -I -B plus a private ten-module copy prevents cross-package import/cache reuse.
    sys.path.insert(0, str(root))
    import render
    import ep01_contract
    before, _ = package(root, ep01_contract.REVISION)
    frames = C.frame_list(json.loads(frames_path.read_text()), "scope frames", 1107)
    require(FONT.is_file(), "Required local font for scope comparison is missing")
    rows = []
    for frame in frames:
        canvas, _ = render.assemble_canvas(frame, no_fx=False)
        attrs = {k: v for k, v in vars(canvas).items() if k not in {"commands", "label_avoid_boxes"}}
        require(hasattr(canvas, "label_avoid_boxes"), "Canvas lacks explicit native label avoidance")
        data = {"commands": canvas.commands, "label_avoid_boxes": canvas.label_avoid_boxes,
                "canvas_attributes": attrs}
        rows.append({"frame": frame, "command_count": len(canvas.commands),
                     **{key + "_sha256": digest(value) for key, value in data.items()},
                     "native_input_sha256": digest(data)})
    require(package(root, ep01_contract.REVISION)[0] == before, "Worker package changed during evaluation")
    record = {"source_hashes": before, "profile": PROFILE, "font_sha256": C.file_digest(FONT), "frames": rows}
    output.write_text(json.dumps(record, indent=2) + "\n")


def scope_check(old, current, old_hashes, current_hashes, frames):
    backend_check(old, current, old_hashes, current_hashes)
    with tempfile.TemporaryDirectory(prefix="ep01-scope-") as temporary:
        temp = Path(temporary)
        selection = temp / "frames.json"
        selection.write_text(json.dumps(frames))
        jobs = []
        for label, root, hashes in [("old", old, old_hashes), ("current", current, current_hashes)]:
            copy = temp / label
            copy.mkdir()
            for name, expected in hashes.items():
                raw = (root / name).read_bytes()
                require(C.digest(raw) == expected, f"Source changed before scope copy: {root / name}")
                (copy / name).write_bytes(raw)
            jobs.append((copy, temp / (label + ".json")))
        def run(job):
            copy, output = job
            result = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                     "--snapshot-worker", str(copy), str(selection), str(output)],
                                    cwd=copy, capture_output=True, text=True, timeout=180)
            require(result.returncode == 0, "Scope worker failed: " + result.stderr[-2000:])
            return json.loads(output.read_text())
        with ThreadPoolExecutor(max_workers=2) as executor:
            a, b = list(executor.map(run, jobs))
    require(a["source_hashes"] == old_hashes and b["source_hashes"] == current_hashes,
            "Scope worker source identities differ")
    require(a["profile"] == b["profile"] == PROFILE and a["font_sha256"] == b["font_sha256"],
            "Scope comparison runtime inputs differ")
    require([r["frame"] for r in a["frames"]] == [r["frame"] for r in b["frames"]] == frames,
            "Scope worker coverage differs")
    changed = [x["frame"] for x, y in zip(a["frames"], b["frames"]) if x != y]
    require(not changed, "Old-selected frames changed actual canvas inputs: " + str(changed))
    return a, b


def verify_collection(directory, hashes, constants, old=False, historical_revision=None):
    historical_revision = historical_revision or ("r04" if old else None)
    require(historical_revision is None or historical_revision in HISTORICAL, "Unsupported historical revision")
    if historical_revision:
        require(constants["REVISION"] == historical_revision, "Historical package revision mismatch")
    raw, record = C.json_bytes(directory / "merged_receipt.json")
    require(record.get("schema") == "ep01.verified-frame-collection.v1" and
            record.get("status") == "TECHNICAL_PASS" and record.get("mode") == "beauty",
            f"Not a strict verified beauty collection: {directory}")
    require(canonical(record.get("visual_profile")) == canonical(PROFILE) and
            record.get("visual_profile_sha256") == digest(PROFILE), "Collection visual profile mismatch")
    require(record.get("render_dependencies") == hashes and
            record.get("render_dependencies_sha256") == digest(hashes), "Collection source identity mismatch")
    require(record.get("task_id") == constants["TASK_ID"], "Collection task mismatch")
    expected = C.frame_list(record.get("expected_frames"), "collection frames", 1107)
    require(record.get("frame_count") == len(expected) and
            all(record.get(k) == [] for k in ("missing_frames", "duplicate_frames", "unexpected_frames")),
            "Collection coverage receipt is inconsistent")
    rows, claimed, seen_artifacts, tracked = {}, {}, set(), {directory / "merged_receipt.json": C.digest(raw)}
    for row in record.get("frames", []):
        require(type(row.get("frame")) is int and row["frame"] not in claimed, "Duplicate claimed frame")
        claimed[row["frame"]] = row
    require(set(claimed) == set(expected), "Collection claimed coverage differs")
    artifacts = record.get("artifacts")
    require(isinstance(artifacts, list) and artifacts, "Collection has no original artifacts")
    for item in artifacts:
        source = Path(item["directory"])
        entry = {k: item[k] for k in ("archive", "v10_receipt", "head_sha", "run_id")}
        authoritative, provenance = C.verify_artifact(source, entry, directory, PROFILE, hashes, constants, "beauty")
        identity = (provenance["run_id"], provenance["artifact_id"])
        require(identity not in seen_artifacts, "Duplicate original artifact identity")
        seen_artifacts.add(identity)
        require(all(item.get(k) == v for k, v in provenance.items()), "Collection artifact provenance differs")
        mraw, manifest = C.json_bytes(source / "render_manifest.json")
        require(C.digest(mraw) == authoritative[0]["render_manifest_sha256"] and
                manifest.get("episode_revision") == constants["REVISION"], "Original manifest revision differs")
        used = sorted(r["frame"] for r in authoritative if r["frame"] in claimed)
        require(used and item.get("selected_frames") == used and
                item.get("unselected_declared_frames") == sorted({r['frame'] for r in authoritative} - set(used)),
                "Collection artifact selection is inconsistent")
        for row in authoritative:
            frame = row["frame"]
            if frame not in claimed:
                continue
            require(frame not in rows, "Duplicate frame across original artifacts")
            require(claimed[frame] == dict(row, decode="PASS"), "Collected frame differs from authenticated original receipt")
            if historical_revision:
                head, run, request = HISTORICAL[historical_revision]
                require((row["head_sha"], row["run_id"], row["request_id"]) == (head, run, request),
                        f"Historical input is not the pinned {historical_revision} G2 run")
            rows[frame] = {**row, "original_source_file": row["source_file"],
                           "source_file": str(directory / row["file"]),
                           "collection_receipt_sha256": C.digest(raw), "collection_directory": str(directory)}
        tracked.update({source / "receipt.json": authoritative[0]["receipt_sha256"],
                        source / "render_manifest.json": authoritative[0]["render_manifest_sha256"],
                        Path(provenance["archive"]): provenance["archive_sha256"],
                        Path(provenance["v10_receipt"]): provenance["v10_receipt_sha256"]})
    require(set(rows) == set(expected), "Original artifact coverage is incomplete")
    pngs = set()
    for path in directory.rglob("*"):
        require(not path.is_symlink(), f"Symlink in input collection: {path}")
        if path.is_file() and path.suffix.lower() == ".png":
            pngs.add(path.relative_to(directory).as_posix())
    require(pngs == {f"frame_{f:06d}.png" for f in expected}, "Collection PNG inventory differs")
    with ThreadPoolExecutor(max_workers=8) as executor:
        verified = list(executor.map(lambda row: C.png_verify(row, PROFILE), [rows[f] for f in expected]))
    return {r["frame"]: r for r in verified}, tracked


def select_frames(old_rows, current_groups, old_expected, *, intermediate_rows=None,
                  intermediate_expected=None, current_revision="r05"):
    require(current_revision in {"r05", "r06"}, "Unsupported current revision")
    require((current_revision == "r06" and intermediate_rows is not None and intermediate_expected is not None) or
            (current_revision == "r05" and intermediate_rows is None and intermediate_expected is None),
            "r06 requires the intermediate source; r05 must remain a two-source merge")
    require(set(old_expected) <= set(old_rows), "Old expected frames absent from old collection")
    selected = {f: dict(old_rows[f], provenance_revision="r04", reuse="RECOMPUTED_IDENTICAL_CANVAS_INPUTS") for f in old_expected}
    if intermediate_rows is not None:
        require(set(intermediate_expected) <= set(intermediate_rows), "Intermediate expected frames absent from collection")
        for frame in intermediate_expected:
            require(frame not in selected, f"Duplicate/overlapping historical selected frame {frame}")
            selected[frame] = dict(intermediate_rows[frame], provenance_revision="r05", reuse="RECOMPUTED_IDENTICAL_CANVAS_INPUTS")
    for group in current_groups:
        for frame, row in group.items():
            require(frame not in selected, f"Duplicate/overlapping selected frame {frame}; old whitelist cannot be overridden")
            selected[frame] = dict(row, provenance_revision=current_revision, reuse="CURRENT_SOURCE")
    require(set(selected) == set(range(1107)), "Exact 0..1106 coverage failed; missing=" + str(sorted(set(range(1107)) - set(selected))))
    return selected


def merge(args):
    output = args.output.resolve()
    require(not output.exists(), f"Output already exists: {output}")
    revision = getattr(args, "current_revision", "r05")
    intermediate = [getattr(args, "intermediate_" + key, None) for key in ("source", "collection", "expected")]
    require(revision in {"r05", "r06"} and
            ((revision == "r06" and all(intermediate)) or (revision == "r05" and not any(intermediate))),
            "r06 requires all three intermediate inputs; r05 does not accept intermediate inputs")
    current = args.current_source.resolve()
    current_hashes, current_constants = package(current, revision)
    packages, tracked, historical = {revision: (current, current_hashes)}, {}, {}
    def history(label, source_path, collection_path, expected_path):
        source = source_path.resolve()
        hashes, constants = package(source, label)
        frozen_raw, frozen = C.json_bytes(source / "FROZEN_SOURCE.json")
        require(frozen.get("head_sha") == HISTORICAL[label][0] and frozen.get("render_dependencies") == hashes,
                f"Frozen {label} catalogue differs from actual ten module bytes")
        selection_raw, selection = C.json_bytes(expected_path.resolve())
        expected = C.frame_list(selection, label + " expected", 1107)
        rows, files = verify_collection(collection_path.resolve(), hashes, constants, historical_revision=label)
        require(set(expected) <= set(rows), f"Expected {label} frames absent from its verified collection")
        snapshots = scope_check(source, current, hashes, current_hashes, expected)
        packages[label] = (source, hashes)
        tracked.update(files)
        tracked.update({source / "FROZEN_SOURCE.json": C.digest(frozen_raw), expected_path.resolve(): C.digest(selection_raw)})
        return {"rows": rows, "expected": expected, "snapshots": snapshots}
    historical["r04"] = history("r04", args.old_source, args.old_collection, args.old_expected)
    if revision == "r06":
        historical["r05"] = history("r05", *intermediate)
    snapshots = historical["r04"]["snapshots"]
    require(all(h["snapshots"][0]["font_sha256"] == snapshots[0]["font_sha256"] for h in historical.values()),
            "Font changed between historical scope comparisons")
    groups = []
    for path in args.current_collection:
        rows, files = verify_collection(path.resolve(), current_hashes, current_constants)
        groups.append(rows)
        tracked.update(files)
    selected_old = historical["r04"]["expected"]
    inter = historical.get("r05", {})
    selected = select_frames(historical["r04"]["rows"], groups, selected_old,
                             intermediate_rows=inter.get("rows"), intermediate_expected=inter.get("expected"),
                             current_revision=revision)
    inputs = [args.old_collection, *args.current_collection] + ([intermediate[1]] if revision == "r06" else [])
    for p in inputs:
        require(not output.is_relative_to(p.resolve()), "Output must be outside input collections")
    stable = lambda: all(package(source, label)[0] == hashes for label, (source, hashes) in packages.items())
    require(stable(), "Source dependencies changed during merge")
    require(all(C.file_digest(p) == h for p, h in tracked.items()), "Input receipt/archive changed during merge")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".scope-merge-", dir=output.parent))
    try:
        for frame in range(1107):
            row = selected[frame]
            src, dst = Path(row["source_file"]), staging / row["file"]
            fingerprint = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
            require(not src.is_symlink() and fingerprint(src.stat()) == row["_fingerprint"], "Verified PNG changed before merge")
            os.link(src, dst, follow_symlinks=False)
            require(fingerprint(dst.stat()) == row["_fingerprint"] and C.file_digest(dst) == row["sha256"],
                    "Output hardlink does not preserve verified PNG")
        require(stable(), "Sources changed before publication of merge receipt")
        scope_rows = {r["frame"]: dict(r, historical_revision=label, compared_to_revision=revision)
                      for label, h in historical.items() for r in h["snapshots"][0]["frames"]}
        snapshot_files = {"scope_old": snapshots[0], "scope_current": snapshots[1]}
        if revision == "r06":
            snapshot_files.update(scope_intermediate=inter["snapshots"][0], scope_current_for_intermediate=inter["snapshots"][1])
        receipt = {"schema": "ep01.scoped-preview-merge.v1", "status": "TECHNICAL_PASS",
                   "quality_approval": "NOT_ASSERTED", "playback_status": "NOT_TESTED", "media_decode": "PASS",
                   "task_id": current_constants["TASK_ID"], "revision": revision, "mode": "beauty",
                   "visual_profile": PROFILE, "frame_count": 1107, "expected_frames": list(range(1107)),
                   "missing_frames": [], "duplicate_frames": [], "old_expected_frames": selected_old,
                   "intermediate_expected_frames": inter.get("expected", []),
                   "render_dependencies": {label: hashes for label, (_, hashes) in packages.items()},
                   "scope_method": "Recomputed fresh -I -B subprocesses over exact source-byte copies; canonical hashes of ordered commands, native label avoidance and every other Canvas instance attribute. Identical native backend and contract except revision label required.",
                   "scope_snapshots": {label.removeprefix("scope_"): digest(value) for label, value in snapshot_files.items()},
                   "font_scope_sha256": snapshots[0]["font_sha256"],
                   "script_sha256": C.file_digest(Path(__file__).resolve()),
                   "strict_collector_sha256": C.file_digest(HERE / "collect_verified_frames.py"),
                   "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                   "frames": [{**{k: v for k, v in selected[f].items() if not k.startswith("_")},
                               **({"recomputed_scope": scope_rows[f]} if f in scope_rows else {})} for f in range(1107)]}
        for label, value in list(snapshot_files.items()) + [("merged_receipt", receipt)]:
            (staging / (label + ".json")).write_text(json.dumps(value, indent=2) + "\n")
        require(not output.exists(), "Output appeared during merge")
        staging.rename(output)
        return receipt
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--snapshot-worker", nargs=3, type=Path, help=argparse.SUPPRESS)
    for name in ("old-source", "old-collection", "old-expected", "intermediate-source", "intermediate-collection", "intermediate-expected", "current-source", "output"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--current-revision", choices=("r05", "r06"), default="r05")
    parser.add_argument("--current-collection", type=Path, action="append")
    args = parser.parse_args()
    try:
        if args.snapshot_worker:
            snapshot_worker(*args.snapshot_worker)
            return 0
        require(all(getattr(args, k) for k in ("old_source", "old_collection", "old_expected", "current_source", "current_collection", "output")), "All merge inputs are required")
        result = merge(args)
    except (C.CollectionError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps({"status": result["status"], "frame_count": result["frame_count"],
                      "reused_r04_frames": len(result["old_expected_frames"]),
                      "reused_r05_frames": len(result["intermediate_expected_frames"]),
                      "receipt": str(args.output.resolve() / "merged_receipt.json")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
