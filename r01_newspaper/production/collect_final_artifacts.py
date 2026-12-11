"""Ingest compact R01 artifacts and lock explicit per-job media selections.

No GitHub mutations or rendering. Signed download URLs are accepted only on
stdin and are never saved in provenance. Digest/CRC records and compact outputs
are retained. Verified temporary ZIPs are removed by default to save shared disk;
full-resolution PNG sequences are not extracted. Only declared proof PNGs are
retained after their native frame hashes, dimensions and source identity pass.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from common import AUTHOR_PIN, canonical_digest, digest, set_module_name
from build_final_config import BLENDER_VERSION, validate_snapshot, write_json


def require(condition, message):
    if not condition:
        raise ValueError(message)


def proof_spec(receipt, native, rows, expected_head, expected_run):
    """Bind proof copies to the same native frame/source receipts as the MP4."""
    require(receipt.get("repo_head") == expected_head, "Proof receipt head mismatch")
    require(str(receipt.get("run_id")) == str(expected_run), "Proof receipt run mismatch")
    identity = receipt["identity_inputs"]
    require(canonical_digest(identity) == receipt.get("render_identity"), "Proof source identity digest mismatch")
    require(identity.get("author_pin") == AUTHOR_PIN and native.get("source_pin") == AUTHOR_PIN,
            "Proof original author pin mismatch")
    require(native.get("source_files_unchanged") is True and native.get("blender_version") == BLENDER_VERSION,
            "Proof native runtime/source verification failed")
    require(native.get("source_lock_sha256") == identity.get("author_code_lock"), "Proof source lock mismatch")
    require(native.get("bake_sha256") == receipt.get("bake_sha256") == identity.get("bake_sha256"),
            "Proof bake identity mismatch")
    require(native.get("wrapper_sha256") == identity["render_inputs"].get("scene/render_r01.py"),
            "Proof renderer source mismatch")
    set_path = "scene/" + set_module_name(receipt["job"]["proof"]) + ".py"
    require(native.get("sets_sha256") == identity["render_inputs"].get(set_path), "Proof set source mismatch")
    require(receipt.get("resolution") == "1080x1920" and native.get("resolution") == [1080, 1920],
            "Proof must retain native 1080x1920 pixels")
    frames = receipt.get("frames", [])
    require(bool(frames) and native.get("frames_rendered") == frames,
            "Proof native frame coverage mismatch")
    require([row["frame"] for row in rows] == frames, "Proof frame hash coverage mismatch")
    hashes = {row["frame"]: row.get("png_sha256", "") for row in rows}
    require(len(hashes) == len(frames) and all(re.fullmatch(r"[0-9a-f]{64}", value) for value in hashes.values()),
            "Proof native PNG digest record missing")
    proofs = receipt.get("proof_frames", [])
    require(bool(proofs) and all(type(frame) is int for frame in proofs) and proofs == sorted(set(proofs)),
            "Invalid declared proof frame list")
    require(set(proofs).issubset(hashes) and {frames[0], frames[-1]}.issubset(proofs),
            "Proof frame list omits native boundaries or contains an unrendered frame")
    return {f"{frame:04d}.png": hashes[frame] for frame in proofs}


def verify_proof_png(data, expected_sha):
    require(hashlib.sha256(data).hexdigest() == expected_sha, "Proof PNG differs from native per-frame hash")
    from PIL import Image
    with Image.open(io.BytesIO(data)) as image:
        require(image.format == "PNG" and image.size == (1080, 1920), "Proof PNG dimensions/format mismatch")
        image.load()


def probe_video(path, count, resolution, fps=30, decode=False):
    result = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)]))
    videos = [stream for stream in result["streams"] if stream["codec_type"] == "video"]
    require(len(videos) == 1, "Expected one video stream")
    stream = videos[0]
    width, height = map(int, resolution.split("x"))
    require((stream["width"], stream["height"]) == (width, height), "Video dimensions mismatch")
    require(stream.get("r_frame_rate") == f"{fps}/1" and stream.get("avg_frame_rate") == f"{fps}/1", "Video FPS mismatch")
    require(int(stream.get("nb_read_frames", -1)) == count, "Decoded frame count mismatch")
    require(int(stream.get("nb_frames", count)) == count, "Container frame count mismatch")
    require(abs(float(stream["duration"]) - count / fps) <= 1 / fps + .001, "Video duration mismatch")
    require(stream.get("codec_name") == "h264" and stream.get("pix_fmt") == "yuv420p", "Unexpected native video codec/pixel format")
    if decode:
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], check=True)
    return result


def validate_receipt(config, job, path, expected_head, expected_run=None, replacement=None, decode=False):
    path = Path(path).resolve()
    receipt = json.loads(path.read_text())
    expected = replacement or {"repo_head": expected_head, "render_identity": job["expected_render_identity"]}
    require(receipt.get("repo_head") == expected["repo_head"], "Receipt head mismatch")
    expected_run = expected.get("run_id", expected_run)
    if expected_run is not None:
        require(str(receipt.get("run_id")) == str(expected_run), "Receipt run mismatch")
    if replacement:
        for field in ("repo_head", "run_id", "render_identity", "receipt_sha256", "video_sha256", "reason"):
            require(bool(replacement.get(field)), f"Replacement must explicitly lock {field}")
        require(digest(path) == replacement["receipt_sha256"], "Replacement receipt bytes differ")
    require(receipt.get("task_id") == config["task_id"], "Task identity mismatch")
    require(receipt.get("render_identity") == expected["render_identity"], "Render identity mismatch")
    identity = receipt["identity_inputs"]
    require(canonical_digest(identity) == receipt["render_identity"], "Render identity is not its declared input digest")
    require(identity.get("author_pin") == AUTHOR_PIN, "Wrong original author pin")
    require(identity.get("author_code_lock") == config["author_source"]["lock_sha256"], "Wrong original author lock")
    require(identity.get("task_id") == config["task_id"] and identity.get("fps") == 30, "Identity task/FPS mismatch")
    require(identity.get("proof") == job["proof"] and identity.get("bake_sha256") == job["bake_sha256"], "Identity bake/proof mismatch")
    for key in ("id", "proof", "bake", "bake_sha256", "start", "end"):
        require(receipt["job"].get(key) == job[key], f"Receipt job {key} mismatch")
    frames = list(range(job["start"], job["end"] + 1))
    require(receipt.get("frames") == frames and receipt.get("frame_count") == len(frames), "Receipt frame coverage mismatch")
    require(receipt.get("bake_sha256") == job["bake_sha256"], "Receipt bake mismatch")
    require(receipt.get("fps") == config["fps"] and receipt.get("resolution") == config["resolution"], "Receipt FPS/resolution mismatch")
    settings = {key: job.get(key, config[key]) for key in ("resolution", "samples", "quality", "dof", "blur")}
    settings["render_profile"] = job.get("render_profile", config.get("render_profile", "author_final"))
    require(identity["settings"] == settings, "Render settings mismatch")
    require(receipt.get("blender_version") == BLENDER_VERSION, "Receipt Blender version mismatch")
    native_path = path.parent / "r01_render_receipt.json"
    native = json.loads(native_path.read_text())
    require(native["blender_version"] == BLENDER_VERSION and native.get("source_files_unchanged") is True, "Native runtime/source receipt failed")
    require(native["frames_rendered"] == frames and native["bake_sha256"] == job["bake_sha256"], "Native frame/bake coverage mismatch")
    require(native["source_pin"] == AUTHOR_PIN, "Native source pin mismatch")
    require(native["source_lock_sha256"] == identity["author_code_lock"], "Native author source lock mismatch")
    require(native.get("render_engine") == "BLENDER_EEVEE", "Unexpected native render engine")
    require(native["fps"] == config["fps"] and native["resolution"] == list(map(int, config["resolution"].split("x"))), "Native dimensions/FPS mismatch")
    require(native["samples"] == settings["samples"] and native["quality"] == settings["quality"], "Native quality settings mismatch")
    require(native.get("render_profile", "author_final") == settings["render_profile"], "Native render profile mismatch")
    if settings["render_profile"] == "screen_trace_off":
        observed = native.get("render_profile_settings", {})
        require(observed.get("changed_properties") == ["use_raytracing"], "Candidate changed unexpected render settings")
        require(observed.get("effective", {}).get("use_raytracing") is False, "Candidate did not disable the requested raytracing module")
    elif settings["render_profile"] == "shadow_budget_1_6":
        observed = native.get("render_profile_settings", {})
        effective = observed.get("effective", {})
        require(observed.get("changed_properties") == ["shadow_ray_count", "shadow_step_count"],
                "Shadow candidate changed unexpected render settings")
        require(effective.get("shadow_ray_count") == 1 and effective.get("shadow_step_count") == 6,
                "Shadow candidate did not apply the requested sample budget")
        require(effective.get("use_raytracing") is True and effective.get("shadow_resolution_scale") == 1.0,
                "Shadow candidate changed raytracing or shadow resolution")
    require(native["wrapper_sha256"] == identity["render_inputs"]["scene/render_r01.py"], "Native wrapper hash mismatch")
    require(native["sets_sha256"] == identity["render_inputs"]["scene/" + set_module_name(job["proof"]) + ".py"], "Native sets hash mismatch")
    if job["proof"] == "story":
        require(receipt.get("shot_id") == job["shot_id"] and native.get("shot_id") == job["shot_id"], "Native shot mismatch")
        require(identity.get("shot_id") == job["shot_id"] and identity.get("set_variant") == job["set_variant"], "Identity story set mismatch")
    frame_path = path.parent / "frame_receipts.jsonl"
    rows = [json.loads(line) for line in frame_path.read_text().splitlines() if line.strip()]
    require([row["frame"] for row in rows] == frames, "Per-frame receipt coverage mismatch")
    require(all(re.fullmatch(r"[0-9a-f]{64}", row.get("png_sha256", "")) for row in rows), "Missing native PNG digest record")
    proofs = []
    if config.get("artifact_keep_proof_frames", False):
        expected_proofs = proof_spec(receipt, native, rows, receipt["repo_head"], receipt["run_id"])
        required_proofs = {frames[0], frames[len(frames) // 2], frames[-1]}
        required_proofs.update(int(value) for value in job.get("proof_frames", []) if int(value) in frames)
        require(required_proofs.issubset(receipt["proof_frames"]),
                "Required boundary/contact-risk proof frame omitted")
        for name, png_sha in expected_proofs.items():
            png = path.parent / "proof" / name
            require(png.is_file(), "Required native proof PNG is missing: " + name)
            verify_proof_png(png.read_bytes(), png_sha)
            proofs.append({"frame": int(png.stem), "path": str(png), "sha256": png_sha})
    video_name = receipt.get("video")
    require(isinstance(video_name, str) and Path(video_name).name == video_name and video_name.endswith(".mp4"), "Unsafe or missing video name")
    video = path.parent / video_name
    actual_sha = digest(video)
    require(actual_sha == receipt.get("video_sha256"), "Video digest mismatch")
    if replacement:
        require(actual_sha == replacement["video_sha256"], "Replacement video bytes differ")
    probe = probe_video(video, len(frames), config["resolution"], config["fps"], decode)
    require(not any(stream["codec_type"] == "audio" for stream in probe["streams"]), "Native shard unexpectedly contains audio")
    provenance = next((parent / "provenance.json" for parent in path.parents if (parent / "provenance.json").is_file()), None)
    record = {"job_id": job["id"], "repo_head": receipt["repo_head"], "run_id": str(receipt["run_id"]),
              "run_attempt": str(receipt["run_attempt"]), "receipt_path": str(path), "receipt_sha256": digest(path),
              "video_path": str(video), "video_sha256": actual_sha, "video_bytes": video.stat().st_size,
              "render_identity": receipt["render_identity"], "bake_sha256": job["bake_sha256"],
              "frames": frames, "source_in_frame": job["source_in_frame"],
              "source_out_frame_exclusive": job["source_out_frame_exclusive"],
              "fps": config["fps"], "resolution": config["resolution"], "blender_version": BLENDER_VERSION,
              "frame_receipts_sha256": digest(frame_path), "native_receipt_sha256": digest(native_path),
              "proof_pngs": proofs,
              "media_status": "DECODE_VERIFIED" if decode else "FRAME_COUNT_VERIFIED",
              "visual_status": "NOT_REVIEWED", "replacement_reason": replacement.get("reason") if replacement else None}
    if provenance:
        record.update(artifact_provenance_path=str(provenance), artifact_provenance_sha256=digest(provenance))
    return record


def select(args):
    config = validate_snapshot(json.loads(args.config.read_text()))
    jobs = {job["id"]: job for job in config["jobs"]}
    replacements = json.loads(args.replacement_map.read_text()).get("jobs", {}) if args.replacement_map else {}
    require(not (set(replacements) - set(jobs)), "Replacement map contains unknown jobs")
    candidates = {job_id: [] for job_id in jobs}
    rejected = []
    for base in args.inputs:
        for path in sorted(base.rglob("receipt.json")):
            try:
                receipt = json.loads(path.read_text())
                job_id = receipt["job"]["id"]
                if job_id not in jobs:
                    continue
                head = replacements.get(job_id, {}).get("repo_head", args.expected_head)
                if receipt.get("repo_head") != head:
                    continue
                record = validate_receipt(config, jobs[job_id], path, args.expected_head,
                                          args.expected_run, replacements.get(job_id), args.decode)
                candidates[job_id].append(record)
            except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
                rejected.append({"receipt": str(path.resolve()), "reason": str(error)})
    chosen = []
    for job_id, values in candidates.items():
        if not values:
            continue
        highest_attempt = max(int(value["run_attempt"]) for value in values)
        values = [value for value in values if int(value["run_attempt"]) == highest_attempt]
        require(len({(v["video_sha256"], v["run_id"]) for v in values}) == 1,
                f"Ambiguous successful media for {job_id}; provide an explicit run/hash replacement lock")
        chosen.append(sorted(values, key=lambda row: row["receipt_path"])[0])
    chosen.sort(key=lambda row: row["source_in_frame"])
    missing = sorted(set(jobs) - {row["job_id"] for row in chosen})
    result = {"schema": "r01-final-selection/v1", "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "config_path": str(args.config.resolve()), "config_sha256": digest(args.config),
              "task_id": config["task_id"], "phase": config["phase"], "expected_head": args.expected_head,
              "replacement_map_path": str(args.replacement_map.resolve()) if args.replacement_map else None,
              "replacement_map_sha256": digest(args.replacement_map) if args.replacement_map else None,
              "selected_jobs": chosen, "missing_jobs": missing, "rejected_candidates": rejected,
              "selected_frames": sum(len(row["frames"]) for row in chosen),
              "status": "PARTIAL" if missing else "COMPLETE_TECHNICAL_ONLY", "visual_status": "NOT_REVIEWED"}
    write_json(args.out, result)
    print(json.dumps({"selection": str(args.out.resolve()), "jobs": len(chosen), "frames": result["selected_frames"],
                      "missing": missing, "rejected_count": len(rejected), "status": result["status"]}))
    if missing and not args.partial:
        raise SystemExit(2)


def ingest(args):
    meta = json.loads(args.artifact_meta.read_text())
    artifact_id = int(meta["id"])
    workflow = meta.get("workflow_run") or {}
    require(str(workflow.get("id", meta.get("run_id"))) == str(args.expected_run), "Artifact belongs to a different run")
    require(workflow.get("head_sha", meta.get("head_sha")) == args.expected_head, "Artifact belongs to a different head")
    require(not meta.get("expired", False), "Remote artifact is expired")
    expected = str(meta.get("digest", "")).removeprefix("sha256:")
    require(bool(re.fullmatch(r"[0-9a-f]{64}", expected)), "GitHub artifact SHA-256 is required")
    folder = args.out / str(artifact_id)
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / "artifact.zip"
    provenance_path = folder / "provenance.json"
    cached = json.loads(provenance_path.read_text()) if provenance_path.exists() else None
    if not archive.exists() and cached and cached.get("schema") == "r01-artifact-ingest/v2":
        require(cached["artifact_digest"] == "sha256:" + expected and cached["size_in_bytes"] == int(meta["size_in_bytes"]), "Cached provenance differs from API artifact")
        require(cached["head_sha"] == args.expected_head and cached["run_id"] == str(args.expected_run) and cached["crc"] == "PASS", "Cached provenance belongs to different/unverified inputs")
        for file in cached["extracted_files"]:
            target = (folder / file["path"]).resolve()
            require(target.is_relative_to(folder.resolve()), "Unsafe cached path")
            require(target.stat().st_size == file["bytes"] and digest(target) == file["sha256"], "Cached compact bytes changed")
        print(json.dumps({"artifact_id": artifact_id, "folder": str(folder.resolve()), "reused_verified_compact_files": len(cached["extracted_files"])}))
        return
    if not archive.exists():
        temp = folder / "artifact.zip.part"
        if args.zip:
            shutil.copyfile(args.zip, temp)
        else:
            payload = json.load(sys.stdin)
            url = payload["download_url"]
            require(url.startswith("https://"), "Artifact download requires HTTPS")
            try:
                with urllib.request.urlopen(url, timeout=60) as response, temp.open("wb") as output:
                    shutil.copyfileobj(response, output, length=1024 * 1024)
            except Exception:
                temp.unlink(missing_ok=True)
                raise RuntimeError("Artifact transport failed; refresh the connector file reference") from None
        require(digest(temp) == expected, "Artifact ZIP digest mismatch")
        require(temp.stat().st_size == int(meta["size_in_bytes"]), "Artifact ZIP size mismatch")
        temp.replace(archive)
    require(digest(archive) == expected, "Cached artifact ZIP digest mismatch")
    require(archive.stat().st_size == int(meta["size_in_bytes"]), "Cached artifact ZIP size mismatch")
    files = []
    proof_cache = {}
    unverified_proof_paths = []
    skipped_bytes = 0
    with zipfile.ZipFile(archive) as zipped:
        seen = set()
        for item in zipped.infolist():
            name = PurePosixPath(item.filename)
            require(not name.is_absolute() and ".." not in name.parts and "\\" not in item.filename, "Unsafe ZIP path")
            require(item.filename not in seen, "Duplicate ZIP member")
            seen.add(item.filename)
            require(not stat.S_ISLNK(item.external_attr >> 16), "Symlink ZIP members are not permitted")
        require(zipped.testzip() is None, "Artifact ZIP CRC failed")
        require(sum(item.file_size for item in zipped.infolist()) < 4 * 1024 ** 3, "Unexpected artifact expansion size")
        for item in zipped.infolist():
            if item.is_dir():
                continue
            name = PurePosixPath(item.filename)
            proof_png = name.parent.name == "proof" and name.suffix == ".png"
            if proof_png:
                job_dir = name.parent.parent
                receipt_name = str(job_dir / "receipt.json")
                # A failed encode can leave proof copies without a completed
                # receipt. Keep its logs, but do not present unverified PNGs.
                if receipt_name not in seen:
                    unverified_proof_paths.append(item.filename)
                    skipped_bytes += item.file_size
                    continue
                if str(job_dir) not in proof_cache:
                    receipt = json.loads(zipped.read(receipt_name))
                    native = json.loads(zipped.read(str(job_dir / "r01_render_receipt.json")))
                    rows = [json.loads(line) for line in zipped.read(str(job_dir / "frame_receipts.jsonl")).splitlines() if line.strip()]
                    spec = proof_spec(receipt, native, rows, args.expected_head, args.expected_run)
                    require(all(str(job_dir / "proof" / value) in seen for value in spec),
                            "Declared proof PNG is missing from artifact")
                    proof_cache[str(job_dir)] = spec
                spec = proof_cache[str(job_dir)]
                require(name.name in spec, "Undeclared proof PNG in artifact")
                data = zipped.read(item)
                verify_proof_png(data, spec[name.name])
            elif name.suffix.lower() not in (".mp4", ".json", ".jsonl", ".log", ".txt"):
                skipped_bytes += item.file_size
                continue
            target = folder / "compact" / item.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            if proof_png:
                target.write_bytes(data)
            else:
                with zipped.open(item) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
            files.append({"path": str(target.relative_to(folder)), "bytes": target.stat().st_size, "sha256": digest(target)})
    provenance = {"schema": "r01-artifact-ingest/v2", "artifact_id": artifact_id,
                  "artifact_name": meta["name"], "artifact_digest": "sha256:" + expected,
                  "size_in_bytes": archive.stat().st_size, "run_id": str(args.expected_run),
                  "head_sha": args.expected_head, "archive_path": str(archive.resolve()),
                  "crc": "PASS", "downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                  "extracted_files": files, "unextracted_noncompact_bytes": skipped_bytes,
                  "verified_native_proof_pngs": sum(len(values) for values in proof_cache.values()),
                  "unverified_proof_paths_skipped": unverified_proof_paths,
                  "visual_status": "NOT_REVIEWED"}
    provenance["archive_retained"] = bool(args.keep_zip)
    write_json(provenance_path, provenance)
    zip_bytes = archive.stat().st_size
    if not args.keep_zip:
        archive.unlink()
    print(json.dumps({"artifact_id": artifact_id, "folder": str(folder.resolve()), "compact_files": len(files),
                      "compact_bytes": sum(file["bytes"] for file in files), "zip_bytes": zip_bytes,
                      "verified_temporary_zip_removed": not args.keep_zip,
                      "digest_verified": True, "crc": "PASS"}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    download = sub.add_parser("ingest")
    download.add_argument("--artifact-meta", type=Path, required=True)
    download.add_argument("--expected-head", required=True)
    download.add_argument("--expected-run", required=True)
    download.add_argument("--zip", type=Path)
    download.add_argument("--keep-zip", action="store_true", help="Retain the verified temporary archive only when explicitly needed")
    download.add_argument("--out", type=Path, required=True)
    download.set_defaults(func=ingest)
    collect = sub.add_parser("select")
    collect.add_argument("--config", type=Path, required=True)
    collect.add_argument("--inputs", type=Path, action="append", required=True)
    collect.add_argument("--expected-head", required=True)
    collect.add_argument("--expected-run")
    collect.add_argument("--replacement-map", type=Path)
    collect.add_argument("--out", type=Path, required=True)
    collect.add_argument("--partial", action="store_true")
    collect.add_argument("--decode", action="store_true")
    collect.set_defaults(func=select)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
