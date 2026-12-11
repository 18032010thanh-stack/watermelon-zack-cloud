#!/usr/bin/env python3
"""Collect exact EP01 frames from explicitly listed, V10-verified artifacts.

This is a local media collector, not a downloader, renderer or approval gate.
The artifacts JSON is a list of extracted directory strings, or objects with
``directory`` and optional ``v10_receipt``, ``archive``, ``head_sha``, ``run_id``.
Relative paths are resolved against the artifacts JSON's directory. For the
standard artifact-frames/<artifact_id> layout, the existing V10 cache receipt is
found under this project's artifact-cache/<repository>/<run_id>/<artifact_id>.

Example (the files in these arguments must contain actual paths/frame numbers):
  python collect_verified_frames.py --artifacts selected_artifacts.json \
      --expected-frames selected_frames.json --output verified_preview \
      --mode beauty --width 540 --samples 16

All PNG inventory must be declared by the authenticated manifest. Legitimate
declared frames outside the explicit selection are not copied. Every selected
frame must occur exactly once. Outputs keep the absolute source frame numbers.

Cross-head reuse requires all ten render dependency hashes to equal the live
project and all actual visual profile fields to match. Whole-request/source
digests may differ because matrices, requests, receipts and QA files can differ.
``paired_no_fx`` does not change the first beauty render: render.main writes the
beauty PNG, then optionally renders a second no-FX PNG; BlenderCanvas.render
rebuilds scene geometry and resets seed to base_seed+absolute_frame every call.
The paired/standalone origin is retained for each frame, but is not itself a
visual profile field. no_fx=True and beauty output are never interchangeable.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import tempfile
import zipfile


PROJECT = Path(__file__).resolve().parent
REPOSITORY = "18032010thanh-stack/watermelon-zack-cloud"
DEPENDENCIES = {
    "canvas.py", "stage.py", "base_motion.py", "base_props.py", "renderer_base.py",
    "ep01_contract.py", "ep01_stage.py", "ep01_motion.py", "ep01_props.py", "render.py",
}
SHA256 = re.compile(r"[0-9a-f]{64}")
SHA1 = re.compile(r"[0-9a-f]{40}")


class CollectionError(ValueError):
    """A concrete provenance, coverage, profile or media check failed."""


def require(condition, message):
    if not condition:
        raise CollectionError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical_digest(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode("utf-8"))


def json_bytes(path):
    require(not path.is_symlink() and path.is_file(), f"Missing regular JSON file: {path}")
    raw = path.read_bytes()
    try:
        return raw, json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CollectionError(f"Invalid JSON {path}: {exc}") from exc


def sha(value, label, pattern=SHA256):
    require(isinstance(value, str) and pattern.fullmatch(value), f"Invalid {label}")
    return value


def positive_id(value, label):
    require(type(value) is int or isinstance(value, str) and value.isdecimal(), f"Invalid {label}")
    value = int(value)
    require(value > 0, f"Invalid {label}")
    return value


def resolve_input(value, base):
    require(isinstance(value, str) and value, "Artifact paths must be nonempty strings")
    path = Path(value)
    return (path if path.is_absolute() else base / path).resolve()


def frame_list(value, label, count):
    require(isinstance(value, list) and value, f"{label} must be a nonempty JSON array")
    require(all(type(f) is int and 0 <= f < count for f in value),
            f"{label} contains a noninteger or a frame outside [0,{count})")
    require(len(value) == len(set(value)), f"Duplicate frame in {label}")
    return sorted(value)


def source_identity():
    catalogue_path = PROJECT / "qa/G1_R04_LOCAL_SOURCE.json"
    _, catalogue = json_bytes(catalogue_path)
    require(isinstance(catalogue, dict) and isinstance(catalogue.get("source_files"), dict),
            "Missing reviewed render-dependency catalogue")
    require(set(catalogue["source_files"]) == DEPENDENCIES,
            "Render dependency catalogue must contain the ten reviewed Python dependencies")
    # The catalogue's values describe its historical review. Its names define
    # the scope; current file bytes, never historical hashes, define acceptance.
    hashes = {}
    for name in sorted(DEPENDENCIES):
        path = PROJECT / name
        require(path.is_file() and not path.is_symlink(), f"Missing render dependency: {name}")
        hashes[name] = file_digest(path)
    constants = {}
    tree = ast.parse((PROJECT / "ep01_contract.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {"TASK_ID", "FRAME_COUNT", "FPS", "SEED"}:
                constants[name] = ast.literal_eval(node.value)
    require(set(constants) == {"TASK_ID", "FRAME_COUNT", "FPS", "SEED"}, "Incomplete episode constants")
    require(constants["FRAME_COUNT"] == 1107 and constants["FPS"] == 30,
            "Unexpected episode length or frame rate")
    return hashes, constants


def verify_v10(directory, entry, receipt, receipt_raw, manifest_raw, input_base):
    run = positive_id(receipt.get("run_id"), "render run_id")
    head = sha(receipt.get("head_sha"), "render head_sha", SHA1)
    attempt = positive_id(receipt.get("run_attempt"), "render run_attempt")
    if "head_sha" in entry:
        require(entry["head_sha"] == head, f"Explicit head_sha differs for {directory}")
    if "run_id" in entry:
        require(positive_id(entry["run_id"], "explicit run_id") == run,
                f"Explicit run_id differs for {directory}")
    if "v10_receipt" in entry:
        vpath = resolve_input(entry["v10_receipt"], input_base)
    else:
        require(directory.name.isdecimal(),
                "Use an explicit v10_receipt for an extracted directory not named by its artifact ID")
        vpath = PROJECT / "artifact-cache" / REPOSITORY / str(run) / f"{directory.name}.json"
    vraw, verified = json_bytes(vpath)
    require(isinstance(verified, dict), f"Invalid V10 receipt: {vpath}")
    aid = positive_id(verified.get("artifact_id"), "V10 artifact_id")
    require(verified.get("repository") == REPOSITORY and verified.get("run_id") == run,
            f"V10 run/repository identity mismatch: {vpath}")
    require(verified.get("zip_crc") == "PASS" and verified.get("remote_digest_verified") is True,
            f"Artifact lacks successful V10 CRC/API-digest verification: {vpath}")
    expected_name = (f"ep01-{receipt.get('request_id')}-{head}-"
                     f"{receipt.get('shard_id')}-attempt{attempt}")
    require(verified.get("name") == expected_name,
            f"V10 artifact name does not match receipt head/request/shard/attempt: {vpath}")
    archive = (resolve_input(entry["archive"], input_base) if "archive" in entry
               else vpath.with_suffix(".zip"))
    require(archive.is_file() and not archive.is_symlink(), f"Verified archive is missing: {archive}")
    archive_sha = sha(verified.get("sha256"), "V10 archive SHA-256")
    require(type(verified.get("bytes")) is int and archive.stat().st_size == verified["bytes"],
            f"Verified archive size changed: {archive}")
    require(file_digest(archive) == archive_sha, f"Verified archive SHA-256 changed: {archive}")
    # Reuse V10's CRC result; matching archive bytes preserve that result.
    # Bind extracted metadata to the same immutable archive before trusting PNG hashes.
    with zipfile.ZipFile(archive) as zipped:
        names = zipped.namelist()
        require(len(names) == len(set(names)), f"Duplicate ZIP member in {archive}")
        require("receipt.json" in names and "render_manifest.json" in names,
                f"Verified ZIP lacks root render metadata: {archive}")
        require(zipped.read("receipt.json") == receipt_raw,
                f"Extracted receipt differs from the V10-verified archive: {directory}")
        require(zipped.read("render_manifest.json") == manifest_raw,
                f"Extracted render manifest differs from the V10-verified archive: {directory}")
    return {
        "repository": REPOSITORY, "artifact_id": aid, "run_id": run,
        "run_attempt": attempt, "head_sha": head,
        "archive": str(archive), "archive_sha256": archive_sha,
        "v10_receipt": str(vpath), "v10_receipt_sha256": digest(vraw),
        "v10_zip_crc": "PASS", "v10_remote_digest_verified": True,
    }


def expected_profile(args, constants):
    require(type(args.width) is int and 270 <= args.width <= 2160 and args.width % 2 == 0,
            "Width must be an even integer within the task's 270..2160 pixel limit")
    require(args.width * 16 % 9 == 0 and (args.width * 16 // 9) % 2 == 0,
            "Width must produce an exact even-sized 9:16 raster")
    require(type(args.samples) is int and args.samples > 0, "Samples must be positive")
    return {"width": args.width, "height": args.width * 16 // 9,
            "fps": constants["FPS"], "samples": args.samples, "seed": constants["SEED"],
            "blender_version": "5.0.1", "render_engine": "BLENDER_CYCLES_CPU",
            "reference_pixels_used": False, "source_frame_mapping": "blender=source+1",
            "no_fx": args.mode == "no_fx"}


def verify_artifact(directory, entry, input_base, expected, hashes, constants, mode):
    rraw, receipt = json_bytes(directory / "receipt.json")
    mraw, manifest = json_bytes(directory / "render_manifest.json")
    require(isinstance(receipt, dict) and isinstance(manifest, dict), "Invalid render metadata objects")
    require(receipt.get("status") == "TECHNICAL_PASS" and receipt.get("media_decode") == "PASS",
            f"Artifact has not passed render/decode checks: {directory}")
    require(receipt.get("render_returncode") == 0, f"Failed renderer exit status: {directory}")
    require(all(receipt.get(k) == [] for k in ("missing_frames", "invalid_frames", "unexpected_pngs")),
            f"Artifact receipt reports missing, invalid or unexpected PNGs: {directory}")
    require(receipt.get("task_id") == constants["TASK_ID"] == manifest.get("task_id"),
            f"Task identity mismatch: {directory}")
    head = sha(receipt.get("head_sha"), "receipt head_sha", SHA1)
    require(manifest.get("head_sha") == head, f"Manifest/receipt head mismatch: {directory}")
    require(manifest.get("status") == "rendered_not_visually_approved",
            f"Render manifest is not in a completed state: {directory}")
    for key, value in expected.items():
        if key == "no_fx":
            continue  # Effective output mode is checked per primary/paired path below.
        require(type(manifest.get(key)) is type(value) and manifest.get(key) == value,
                f"Visual profile mismatch in {directory}: {key}={manifest.get(key)!r}, expected {value!r}")
    for key in ("width", "height", "fps"):
        require(receipt.get(key) == expected[key], f"Receipt/manifest profile mismatch: {key}")
    require(type(manifest.get("no_fx")) is bool, f"Manifest omits explicit no_fx mode: {directory}")
    require(mode != "beauty" or manifest["no_fx"] is False,
            f"Cannot collect a standalone no-FX render as beauty: {directory}")
    source = receipt.get("source", {})
    files = source.get("files")
    require(isinstance(files, list), f"Missing receipt source inventory: {directory}")
    require(source.get("sha256") == canonical_digest(files), f"Receipt source inventory digest mismatch: {directory}")
    source_map = {}
    for item in files:
        require(isinstance(item, dict) and isinstance(item.get("path"), str), "Invalid source-file entry")
        path = item["path"]
        require(path not in source_map, f"Duplicate source dependency entry: {path}")
        source_map[path] = sha(item.get("sha256"), f"source-file SHA-256 for {path}")
    conflicts = [name for name, value in hashes.items() if source_map.get(name) != value]
    require(not conflicts, "Render dependency mismatch against current project: " + ", ".join(conflicts))

    provenance = verify_v10(directory, entry, receipt, rraw, mraw, input_base)
    requested = frame_list(receipt.get("requested_frames"), "receipt requested_frames", constants["FRAME_COUNT"])
    require(receipt.get("actual_count") == len(requested) == manifest.get("frame_count"),
            f"Count mismatch in {directory}")
    rows = manifest.get("frames")
    rrows = receipt.get("frames")
    require(isinstance(rows, list) and isinstance(rrows, list), f"Missing frame metadata: {directory}")
    require(len(rows) == len(requested) == len(rrows), f"Manifest/receipt frame count mismatch: {directory}")
    rmap = {}
    for row in rrows:
        require(isinstance(row, dict) and type(row.get("frame")) is int, "Invalid receipt frame entry")
        require(row["frame"] not in rmap, f"Duplicate receipt frame {row['frame']}")
        rmap[row["frame"]] = row
    result, allowed_pngs, seen = [], set(), set()
    for row in rows:
        require(isinstance(row, dict) and type(row.get("source_frame")) is int, "Invalid manifest frame entry")
        frame = row["source_frame"]
        require(frame not in seen, f"Duplicate manifest frame {frame}")
        seen.add(frame)
        require(frame in rmap, f"Manifest frame absent from receipt: {frame}")
        name = f"frame_{frame:06d}.png"
        require(row.get("file") == name == rmap[frame].get("file"), f"Noncanonical frame path for {frame}")
        for key in ("sha256", "bytes"):
            require(row.get(key) == rmap[frame].get(key), f"Receipt/manifest {key} mismatch for {name}")
        sha(row.get("sha256"), f"manifest PNG hash for {name}")
        require(type(row.get("bytes")) is int and row["bytes"] > 0, f"Invalid PNG byte count: {name}")
        allowed_pngs.add(name)
        paired = row.get("no_fx")
        if paired is not None:
            require(isinstance(paired, dict) and paired.get("file") == f"no_fx/{name}",
                    f"Invalid paired no-FX path for {name}")
            sha(paired.get("sha256"), f"paired no-FX PNG hash for {name}")
            require(type(paired.get("bytes")) is int and paired["bytes"] > 0,
                    f"Invalid paired no-FX PNG byte count for {name}")
            allowed_pngs.add(paired["file"])
        if mode == "beauty":
            chosen, origin = row, "primary_beauty"
        elif manifest["no_fx"]:
            chosen, origin = row, "primary_no_fx"
        else:
            require(paired is not None, f"Selected no-FX mode requires a paired output for {name}")
            chosen, origin = paired, "paired_no_fx"
        result.append({
            "frame": frame, "file": name, "source_file": str(directory / chosen["file"]),
            "source_relative_path": chosen["file"], "sha256": chosen["sha256"], "bytes": chosen["bytes"],
            "source_mode": origin, **provenance,
            "task_id": receipt["task_id"], "request_id": receipt.get("request_id"),
            "shard_id": receipt.get("shard_id"), "source_directory": str(directory),
            "receipt_sha256": digest(rraw), "render_manifest_sha256": digest(mraw),
            "original_source_inventory_sha256": source["sha256"],
            "original_render_settings_sha256": sha(receipt.get("render_settings_sha256"), "render settings digest"),
        })
    require(seen == set(requested) == set(rmap), f"Manifest/request frame coverage mismatch: {directory}")
    actual = set()
    for path in directory.rglob("*"):
        require(not path.is_symlink(), f"Symlink is not an extracted artifact file: {path}")
        if path.is_file() and path.suffix.lower() == ".png":
            actual.add(path.relative_to(directory).as_posix())
    require(actual == allowed_pngs,
            f"Artifact PNG inventory mismatch: unexpected={sorted(actual-allowed_pngs)}, missing={sorted(allowed_pngs-actual)}")
    return result, provenance


def png_verify(row, profile):
    from PIL import Image
    path = Path(row["source_file"])
    require(not path.is_symlink(), f"PNG symlink is not allowed: {path}")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode), f"Not a regular PNG: {path}")
        raw = stream.read()
        after = os.fstat(stream.fileno())
    fingerprint = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    require(fingerprint(before) == fingerprint(after), f"PNG changed while being read: {path}")
    require(len(raw) == row["bytes"], f"PNG size differs from manifest: {path}")
    require(digest(raw) == row["sha256"], f"PNG SHA-256 differs from manifest: {path}")
    try:
        with Image.open(io.BytesIO(raw)) as im:
            require(im.format == "PNG" and im.size == (profile["width"], profile["height"]),
                    f"Wrong PNG raster dimensions: {path}")
            require(im.mode == "RGB", f"Expected renderer RGB PNG, got {im.mode}: {path}")
            im.verify()
        with Image.open(io.BytesIO(raw)) as im:
            im.load()  # Full pixel decode, not merely the PNG header or CRC.
    except Exception as exc:
        raise CollectionError(f"Full PNG decode failed for {path}: {exc}") from exc
    return {**row, "decode": "PASS", "_fingerprint": fingerprint(after)}


def collect(args):
    hashes, constants = source_identity()
    profile = expected_profile(args, constants)
    araw, entries = json_bytes(args.artifacts.resolve())
    eraw, expected_raw = json_bytes(args.expected_frames.resolve())
    expected = frame_list(expected_raw, "expected_frames", constants["FRAME_COUNT"])
    require(isinstance(entries, list) and entries, "Artifacts input must be a nonempty JSON list")
    output = args.output.resolve()
    require(not output.exists(), f"Output already exists; refusing to mix or overwrite: {output}")
    base = args.artifacts.resolve().parent
    selected, artifacts, directories, identities = {}, [], set(), set()
    expected_set = set(expected)
    for entry in entries:
        entry = {"directory": entry} if isinstance(entry, str) else entry
        require(isinstance(entry, dict) and "directory" in entry, "Artifact entry needs directory")
        require(set(entry) <= {"directory", "v10_receipt", "archive", "head_sha", "run_id"},
                "Unknown artifact entry fields; refusing an ambiguous selection")
        directory = resolve_input(entry["directory"], base)
        require(directory.is_dir(), f"Extracted artifact directory not found: {directory}")
        require(not output.is_relative_to(directory),
                f"Output must not be inside a verified source artifact: {directory}")
        require(directory not in directories, f"Duplicate artifact directory: {directory}")
        directories.add(directory)
        rows, provenance = verify_artifact(directory, entry, base, profile, hashes, constants, args.mode)
        ident = (provenance["repository"], provenance["run_id"], provenance["artifact_id"])
        require(ident not in identities, f"Duplicate immutable artifact identity: {ident}")
        identities.add(ident)
        used = []
        for row in rows:
            f = row["frame"]
            if f not in expected_set:
                continue
            require(f not in selected, f"Duplicate selected frame {f} across artifacts; choose one explicit source")
            selected[f] = row
            used.append(f)
        require(used, f"Listed artifact supplies no selected frames: {directory}")
        artifacts.append({**provenance, "directory": str(directory), "selected_frames": used,
                          "unselected_declared_frames": sorted({r['frame'] for r in rows}-set(used))})
    require(set(selected) == expected_set,
            f"Exact selected coverage failed: missing={sorted(expected_set-set(selected))}, unexpected={sorted(set(selected)-expected_set)}")
    with ThreadPoolExecutor(max_workers=min(8, len(expected))) as executor:
        verified = list(executor.map(lambda row: png_verify(row, profile),
                                     [selected[f] for f in expected]))
    # Recheck the live dependency identity just before publishing immutable links.
    require(source_identity()[0] == hashes, "Project render dependencies changed during collection")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".collect-", dir=output.parent))
    try:
        for row in verified:
            src, dest = Path(row["source_file"]), staging / row["file"]
            s = src.stat()
            require((s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns) == row["_fingerprint"],
                    f"Source PNG changed before hardlink: {src}")
            try:
                os.link(src, dest, follow_symlinks=False)
            except OSError as exc:
                raise CollectionError(f"Cannot hardlink {src}; output must share its filesystem: {exc}") from exc
            d = dest.stat()
            require((d.st_dev, d.st_ino, d.st_size, d.st_mtime_ns) == row["_fingerprint"],
                    f"Hardlink does not preserve the validated source inode: {src}")
            require(file_digest(dest) == row["sha256"], f"Hardlinked PNG changed during collection: {dest}")
        require({p.name for p in staging.glob("*.png")} == {f"frame_{f:06d}.png" for f in expected},
                "Staged output coverage is not exact")
        heads = sorted({r["head_sha"] for r in verified})
        record = {
            "schema": "ep01.verified-frame-collection.v1", "status": "TECHNICAL_PASS",
            "quality_approval": "NOT_ASSERTED", "media_decode": "PASS", "decode_method": "Pillow PNG verify plus full pixel load",
            "task_id": constants["TASK_ID"], "mode": args.mode, "frame_count": len(expected),
            "expected_frames": expected, "missing_frames": [], "duplicate_frames": [], "unexpected_frames": [],
            "visual_profile": profile, "visual_profile_sha256": canonical_digest(profile),
            "render_dependencies": hashes, "render_dependencies_sha256": canonical_digest(hashes),
            "source_heads": heads, "cross_head_reuse": len(heads) > 1,
            "reuse_rule": "All ten current render dependency bytes and actual effective visual profiles match; paired_no_fx adds a second render and does not change beauty.",
            "dependency_catalogue": str(PROJECT / "qa/G1_R04_LOCAL_SOURCE.json"),
            "dependency_hash_basis": "Current project file bytes, not the catalogue's historical hash values",
            "artifacts_input_sha256": digest(araw), "expected_frames_input_sha256": digest(eraw),
            "collector_sha256": file_digest(Path(__file__).resolve()),
            "collected_at": dt.datetime.now(dt.timezone.utc).isoformat(), "output": str(output),
            "storage": "Hardlinks to verified source files; do not edit source or output PNGs in place.",
            "artifacts": artifacts,
            "frames": [{k: v for k, v in row.items() if not k.startswith("_")} for row in verified],
        }
        (staging / "merged_receipt.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        require(not output.exists(), f"Output appeared during collection; refusing overwrite: {output}")
        staging.rename(output)
        return record
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--expected-frames", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("beauty", "no_fx"), required=True)
    parser.add_argument("--width", type=int, default=540)
    parser.add_argument("--samples", type=int, default=16)
    args = parser.parse_args()
    try:
        result = collect(args)
    except (CollectionError, OSError, KeyError, TypeError, zipfile.BadZipFile, ImportError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps({"status": result["status"], "frame_count": result["frame_count"],
                      "mode": result["mode"], "source_heads": result["source_heads"],
                      "receipt": str(args.output.resolve() / "merged_receipt.json")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
