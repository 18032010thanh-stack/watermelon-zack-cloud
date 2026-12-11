#!/usr/bin/env python3
"""Independent technical review of the two full r07 MP4s; never a playback approval.

Requires the supplied final repaired-merge receipt SHA and actual new MP4 paths.
Reads production inputs only. Writes one new report; refuses to overwrite a report.
No rendering, synthesis, original-archive retest, or perceptual review is performed.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time
import wave

import numpy as np
from PIL import Image
from scipy.signal import correlate

ROOT = Path(__file__).resolve().parents[1]
N, FPS, SR, SAMPLES = 1107, 30, 48000, 1771200
BASE_SHA = "359579463ee21b148b1d2fd2c2f8488fe22d1768e3db2388fd12b7a1ec385ddf"
FREEZE_SHA = "43f11de520a06ceabc70aef417414a99d617a7d18ffa1182f51d40a86da1b0b0"
PROOF_SHA = "795240dbd332cdef20ce747e0473eff31651f4f8a361115f1b8ee342cb86eb69"
PATCH_SHA = "d6a4bbad78574286bf3b8c484e61b46a478e377115968b71578fb2013e0cc8f7"
FONT_SHA = "57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e"
PATCH_HEAD, PATCH_RUN = "2a3314c4194764aa2a525f131732130ff22ae27e", 48838407278
PROFILE = {"width": 540, "height": 960, "fps": 30, "samples": 16, "seed": 411201,
           "blender_version": "5.0.1", "render_engine": "BLENDER_CYCLES_CPU",
           "reference_pixels_used": False, "source_frame_mapping": "blender=source+1", "no_fx": False}
WAVS = {
    "sfx": ("SFX_ONLY.wav", "54137b3050f11f1e292da98f5754eb98d4dbf5698b3505adf9eed5a441ce2810"),
    "private": ("PRIVATE_SOURCE_REFERENCE_PLUS_SFX.wav", "2dc45a737a798e0b6349ca1170bc3097b45de4f62592327fd49d7719816ff100"),
}


class ReviewError(Exception):
    pass


def require(value, message):
    if not value:
        raise ReviewError(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def load(path, tracked, expected=None):
    require(path.is_file() and not path.is_symlink(), "Missing regular input: " + str(path))
    value = sha(path)
    require(expected is None or value == expected, "Input SHA256 mismatch: " + str(path))
    tracked[path] = value
    return json.loads(path.read_text())


def run(command, log):
    start = time.monotonic()
    result = subprocess.run(command, capture_output=True, timeout=180)
    log.append({"argv": [str(x) for x in command], "exit_code": result.returncode,
                "elapsed_seconds": round(time.monotonic() - start, 4)})
    require(result.returncode == 0, "Command failed: " + result.stderr.decode(errors="replace")[-2500:])
    return result.stdout


def verify_sources(directory, expected_sha, tracked):
    require(re.fullmatch(r"[0-9a-f]{64}", expected_sha), "A real merged receipt SHA256 is required")
    freeze = load(ROOT / "qa/R07_SOURCE_FREEZE.json", tracked, FREEZE_SHA)
    proof = load(ROOT / "qa/R07_REPAIR_SCOPE.json", tracked, PROOF_SHA)
    patch = load(ROOT / "qa/R07_PATCH_FRAMES.json", tracked, PATCH_SHA)
    require(patch == list(range(64, 163)) + list(range(251, 360)), "Patch selection differs")
    deps = freeze["render_dependencies"]
    frozen = ROOT.parent / "ep01_frozen_r07"
    for name, value in deps.items():
        require(sha(frozen / name) == value, "Frozen r07 module differs: " + name)
        tracked[frozen / name] = value
    require(proof["new_source_hashes"] == deps and proof["profile"] == PROFILE and
            proof["font_sha256"] == FONT_SHA and proof["changed_union"] == patch,
            "Full scope proof is not the accepted frozen r07 proof")
    base = load(ROOT / "verified_g3_r06_full/merged_receipt.json", tracked, BASE_SHA)
    record = load(directory / "merged_receipt.json", tracked, expected_sha)
    require(record.get("schema") == "ep01.repaired-preview-merge.v1" and record.get("revision") == "r07" and
            record.get("task_id") == "stair-forward-ep01-20261211" and record.get("mode") == "beauty" and
            record.get("status") == "TECHNICAL_PASS" and record.get("media_decode") == "PASS",
            "Input is not a completed strict r07 beauty merge")
    require(record.get("visual_profile") == PROFILE and record.get("frame_count") == N and
            record.get("expected_frames") == list(range(N)) and record.get("missing_frames") == [] and
            record.get("duplicate_frames") == [] and record.get("replacement_frames") == patch and
            record.get("base_receipt_sha256") == BASE_SHA, "Merge profile, coverage or base pin differs")
    expected_deps = {**base["render_dependencies"], "r07": deps}
    require(record.get("render_dependencies") == expected_deps, "Merge source inventories differ")
    for key, name in [("script_sha256", "merge_repaired_preview.py"),
                      ("scope_helper_sha256", "merge_scoped_preview.py"),
                      ("strict_collector_sha256", "collect_verified_frames.py")]:
        require(sha(ROOT / name) == record.get(key), "Executed verification helper differs: " + name)
        tracked[ROOT / name] = record[key]
    reused = [f for f in range(N) if f not in set(patch)]
    require(record.get("reused_base_frames") == reused, "Merge reused selection differs")
    snapshots = []
    for label, revision in [("base_r06", "r06"), ("current_r07", "r07")]:
        scope = load(directory / ("scope_" + label + ".json"), tracked)
        require(digest(scope) == record["scope_snapshots"][label] and scope["source_hashes"] == expected_deps[revision] and
                scope["profile"] == PROFILE and scope["font_sha256"] == FONT_SHA and
                [row["frame"] for row in scope["frames"]] == reused, "Merge scope identity/coverage differs")
        snapshots.append(scope)
    require(snapshots[0]["frames"] == snapshots[1]["frames"], "Merge scope does not prove equality")
    batches = record.get("scope_batches", {})
    require(batches.get("maximum_frames_per_batch") == 111 and batches.get("maximum_concurrent_pairs") == 4 and
            batches.get("subprocess_timeout_seconds") == 180 and batches.get("frame_count") == 899,
            "Merge does not contain the expected bounded worker receipt")
    require([f for batch in batches["batches"] for f in batch["frames"]] == reused and
            all(0 < len(batch["frames"]) <= 111 for batch in batches["batches"]), "Scope batch coverage differs")
    for scope, key in zip(snapshots, ["base_snapshot_sha256", "current_snapshot_sha256"]):
        lookup = {row["frame"]: row for row in scope["frames"]}
        for batch in batches["batches"]:
            selected = {**scope, "frames": [lookup[f] for f in batch["frames"]]}
            require(digest(selected) == batch[key], "Scope batch digest differs")
    scope_rows = {row["frame"]: row for row in snapshots[0]["frames"]}
    base_rows = {row["frame"]: row for row in base["frames"]}
    rows = record.get("frames", [])
    require([row.get("frame") for row in rows] == list(range(N)), "Merge frame row order/coverage differs")
    counts, patch_artifacts = Counter(), set()
    for row in rows:
        f = row["frame"]
        require(row.get("file") == f"frame_{f:06d}.png" and row.get("source_mode") == "primary_beauty" and
                row.get("validated_against_revision") == "r07", "Invalid merged frame identity")
        expected_origin = "r07" if f in patch else base_rows[f]["provenance_revision"]
        require(row.get("provenance_revision") == expected_origin, "Per-frame original revision differs")
        counts[expected_origin] += 1
        if f in patch:
            require(row.get("head_sha") == PATCH_HEAD and row.get("run_id") == PATCH_RUN and
                    row.get("request_id") == "g3-r07-contact-repairs" and row.get("reuse") == "CURRENT_R07_PATCH" and
                    row.get("v10_remote_digest_verified") is True and row.get("v10_zip_crc") == "PASS",
                    "Current patch origin differs from the actual r07 dispatch")
            patch_artifacts.add(row["artifact_id"])
        else:
            require(all(row.get(k) == base_rows[f].get(k) for k in ["sha256", "bytes", "head_sha", "run_id", "artifact_id"]) and
                    row.get("recomputed_scope_r06_to_r07") == scope_rows[f] and
                    row.get("reuse") == "RECOMPUTED_R06_BASE_EQUALS_R07", "Reused row differs from accepted base/scope")
    require(dict(counts) == {"r04": 534, "r05": 102, "r06": 263, "r07": 208} and len(patch_artifacts) == 6,
            "Original render lineage counts differ")
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*.png")}
    require(actual == {row["file"] for row in rows}, "Merged PNG inventory differs")
    def check_png(row):
        path = directory / row["file"]
        require(not path.is_symlink() and path.stat().st_size == row["bytes"] and sha(path) == row["sha256"],
                "Actual merged PNG differs: " + row["file"])
        with Image.open(path) as im:
            require(im.format == "PNG" and im.size == (540, 960), "PNG format/dimensions differ")
            im.convert("RGB").load()
        return path, row["sha256"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        tracked.update(dict(pool.map(check_png, rows)))
    return {"merged_receipt_sha256": expected_sha, "base_receipt_sha256": BASE_SHA,
            "freeze_sha256": FREEZE_SHA, "full_scope_sha256": PROOF_SHA, "patch_selection_sha256": PATCH_SHA,
            "render_dependencies": expected_deps, "profile": PROFILE, "frame_count": N,
            "original_render_counts": dict(counts), "all_source_png_hashes_and_full_rgb_decode": "PASS",
            "original_archives_retested": False, "native_scope_reexecuted": False}


def review_variant(label, mp4, temporary, tracked, log):
    require(mp4.is_file() and not mp4.is_symlink(), "Missing actual new MP4: " + str(mp4))
    mp4_sha = sha(mp4)
    tracked[mp4] = mp4_sha
    wav_name, wav_sha = WAVS[label]
    wav_path = ROOT / "audio" / wav_name
    require(sha(wav_path) == wav_sha, "Current source WAV differs")
    tracked[wav_path] = wav_sha
    assembly = load(mp4.with_suffix(".verification.json"), tracked)
    require(assembly.get("status") == "TECHNICAL_PASS" and assembly.get("sha256") == mp4_sha and
            assembly.get("audio_source_sha256") == wav_sha and assembly.get("frame_range") == [0, N] and
            assembly.get("frame_count") == N, "Assembler receipt does not bind this full MP4 and WAV")
    run(["ffmpeg", "-v", "error", "-xerror", "-i", str(mp4), "-f", "null", "-"], log)
    probe = json.loads(run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(mp4)], log))
    require(len(probe["streams"]) == 2, "Unexpected MP4 streams")
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    audio = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    require(int(video["nb_read_frames"]) == N and (video["width"], video["height"]) == (540, 960) and
            video["r_frame_rate"] == video["avg_frame_rate"] == "30/1" and video["codec_name"] == "h264" and
            video["pix_fmt"] == "yuv420p" and video["sample_aspect_ratio"] == "1:1", "Video geometry/codec/rate differs")
    require(video["color_range"] == "tv" and all(video[k] == "bt709" for k in ["color_space", "color_transfer", "color_primaries"]),
            "Video colour metadata differs")
    require(Fraction(video["start_time"]) == 0 and Fraction(video["duration_ts"]) * Fraction(video["time_base"]) == Fraction(N, FPS),
            "Video start/duration differs")
    require(audio["codec_name"] == "aac" and int(audio["sample_rate"]) == SR and audio["channels"] == 2 and
            Fraction(audio["start_time"]) == 0 and abs(float(audio["duration"]) - N / FPS) <= 1 / SR and
            abs(float(probe["format"]["duration"]) - N / FPS) < .001, "Audio/format timing or channels differ")
    pts = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "frame=best_effort_timestamp,best_effort_timestamp_time", "-of", "json", str(mp4)], log))["frames"]
    require(len(pts) == N and all(Fraction(row["best_effort_timestamp"]) * Fraction(video["time_base"]) == Fraction(i, FPS)
                                 for i, row in enumerate(pts)), "Decoded presentation timestamps are not exact 0..1106/30")
    bitstream = run(["ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-c:v", "copy", "-bsf:v",
                     "h264_mp4toannexb", "-f", "h264", "-"], log)
    with wave.open(str(wav_path), "rb") as stream:
        require((stream.getnchannels(), stream.getsampwidth(), stream.getframerate(), stream.getnframes()) == (2, 2, SR, SAMPLES),
                "Source WAV properties differ")
        reference = np.frombuffer(stream.readframes(SAMPLES), dtype="<i2").reshape(-1, 2).astype(np.float64) / 32768.0
    raw = run(["ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:a:0", "-ac", "2", "-ar", str(SR),
               "-f", "f32le", "-"], log)
    require(len(raw) % 8 == 0, "Incomplete decoded stereo PCM sample")
    decoded = np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)
    decoded_count = len(decoded)
    require(SAMPLES <= decoded_count < SAMPLES + 1024 and np.isfinite(decoded).all(), "Decoded audio length/content differs")
    decoded = decoded[:SAMPLES]
    x, y = reference - reference.mean(axis=0), decoded - decoded.mean(axis=0)
    global_corr = float(np.sum(x * y) / np.sqrt(np.sum(x * x) * np.sum(y * y)))
    windows = []
    for start, end in [(90, 155), (263, 355), (600, 756), (930, 975), (1000, 1105)]:
        a, b, margin = start * 1600, end * 1600, 3200
        x = reference[a:b] - reference[a:b].mean(axis=0)
        y = decoded[a - margin:b + margin]
        count = len(x)
        require(float(np.sum(x * x)) > 1e-8, "Audio comparison window is silent")
        numerator = sum(correlate(y[:, c], x[:, c], mode="valid", method="fft") for c in range(2))
        sums = np.concatenate([np.zeros((1, 2)), np.cumsum(y, axis=0)])
        sums2 = np.concatenate([np.zeros((1, 2)), np.cumsum(y * y, axis=0)])
        energy = ((sums2[count:] - sums2[:-count]) - (sums[count:] - sums[:-count]) ** 2 / count).sum(axis=1)
        correlations = numerator / np.sqrt(np.maximum(energy, 1e-30) * np.sum(x * x))
        best = int(np.argmax(correlations))
        windows.append({"source_frames_end_exclusive": [start, end], "search_radius_samples": margin,
                        "decoded_lag_samples": best - margin, "normalized_correlation": float(correlations[best])})
    require(global_corr >= .98 and all(abs(w["decoded_lag_samples"]) <= 1 and w["normalized_correlation"] >= .95 for w in windows),
            "Numerical audio source/timing correspondence needs investigation: " +
            json.dumps({"global_correlation": global_corr, "windows": windows}))
    return {"file": str(mp4), "sha256": mp4_sha, "assembler_receipt_sha256": tracked[mp4.with_suffix('.verification.json')],
            "full_independent_decode": "PASS", "probe": probe,
            "presentation_timestamps": {"status": "PASS", "count": N, "exact_grid": "frame/30", "first": "0", "last": str(Fraction(N - 1, FPS))},
            "video_annexb_sha256": hashlib.sha256(bitstream).hexdigest(),
            "audio": {"source_file": str(wav_path), "source_sha256": wav_sha, "sample_frames": SAMPLES,
                      "full_decoded_sample_frames": decoded_count, "aac_tail_padding_samples": decoded_count - SAMPLES,
                      "comparison_region_samples": [0, SAMPLES], "global_normalized_correlation": global_corr,
                      "rms_difference_dbfs": float(20 * np.log10(max(np.sqrt(np.mean((reference - decoded) ** 2)), 1e-30))),
                      "window_alignment": windows, "positive_lag_meaning": "decoded audio later than source WAV",
                      "numeric_correspondence": "PASS", "listening_status": "NOT_TESTED"},
            "private_reference_only": label == "private"}


def picture_comparison(mp4, directory, temporary, label, log):
    stats = temporary / (label + "_ssim.txt")
    filters = ("[0:v:0]settb=1/30,setpts=N[actual];"
               "[1:v:0]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,settb=1/30,setpts=N[reference];"
               f"[actual][reference]ssim=stats_file={stats}:shortest=1:repeatlast=0:eof_action=endall")
    run(["ffmpeg", "-v", "error", "-filter_complex_threads", "1", "-i", str(mp4), "-framerate", "30", "-start_number", "0",
         "-i", str(directory / "frame_%06d.png"), "-filter_complex", filters, "-an", "-frames:v", str(N), "-f", "null", "-"], log)
    rows = []
    for line in stats.read_text().splitlines():
        values = dict(re.findall(r"(n|Y|U|V|All):([0-9.eE+-]+)", line))
        rows.append({"frame": int(values.pop("n")) - 1, **{k: float(v) for k, v in values.items()}})
    require([row["frame"] for row in rows] == list(range(N)) and all(set(row) == {"frame", "Y", "U", "V", "All"} for row in rows),
            "Picture correspondence comparison is not complete")
    suspicious = [row for row in rows if row["All"] < .98]
    require(not suspicious, "Encoded/source picture correspondence below screening threshold: " + json.dumps(suspicious[:10]))
    return {"status": "TECHNICAL_CORRESPONDENCE_SCREEN_PASS", "frame_count": N,
            "method": "Full sequential SSIM against hashed source PNGs after the exact assembler RGB-to-TV-BT709 conversion; presentation grid verified separately.",
            "all_min": min(row["All"] for row in rows), "all_mean": float(np.mean([row["All"] for row in rows])),
            "screening_threshold": .98, "pixel_equality_claimed": False, "visual_quality_approval": "NOT_ASSERTED", "per_frame": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--merged-receipt-sha256", required=True)
    parser.add_argument("--sfx-mp4", type=Path, required=True)
    parser.add_argument("--private-mp4", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), "Refusing to overwrite an existing technical report")
    tracked, log = {}, []
    record = {"schema": "ep01.independent-full-mp4-technical-review.v1", "revision": "r07", "status": "IN_PROGRESS",
              "review_script_sha256": sha(Path(__file__)), "commands": log,
              "quality_approval": "NOT_ASSERTED", "actual_listening": "NOT_TESTED",
              "continuous_full_1x_audiovisual_review": "NOT_TESTED", "continuous_motion_review": "NOT_TESTED",
              "clean_music_recording_offset_and_rights": "UNVERIFIED", "audio_release_gate": "AUDIO_RELEASE_BLOCKED",
              "final_delivery_approval": "NOT_ASSERTED"}
    try:
        require(args.sfx_mp4.resolve() != args.private_mp4.resolve(), "Two distinct variants are required")
        directory = args.frames.resolve()
        record["sources"] = verify_sources(directory, args.merged_receipt_sha256, tracked)
        record["ffmpeg_version"] = run(["ffmpeg", "-version"], log).decode().splitlines()[0]
        print("Source/provenance and1107 PNG checks complete; inspecting the two actual MP4s.", flush=True)
        with tempfile.TemporaryDirectory(prefix="ep01-r07-mp4-review-") as temp:
            temporary = Path(temp)
            variants = [("sfx", args.sfx_mp4.resolve()), ("private", args.private_mp4.resolve())]
            results = record["variants"] = {}
            for label, mp4 in variants:
                results[label] = review_variant(label, mp4, temporary, tracked, log)
                print(label + " full decode, timestamps and numeric audio checks complete.", flush=True)
            same_video = results["sfx"]["video_annexb_sha256"] == results["private"]["video_annexb_sha256"]
            record["identical_video_bitstreams_between_variants"] = same_video
            record["picture_correspondence"] = {"sfx": picture_comparison(args.sfx_mp4.resolve(), directory, temporary, "sfx", log)}
            if same_video:
                record["picture_correspondence"]["private"] = {"status": "SAME_ENCODED_VIDEO_AS_FULLY_COMPARED_SFX_VARIANT",
                                                                "video_annexb_sha256": results["private"]["video_annexb_sha256"]}
            else:
                record["picture_correspondence"]["private"] = picture_comparison(args.private_mp4.resolve(), directory, temporary, "private", log)
        with ThreadPoolExecutor(max_workers=8) as pool:
            checks = list(pool.map(lambda item: sha(item[0]) == item[1], tracked.items()))
        require(all(checks), "An input changed during independent review")
        record["input_stability"] = "PASS"
        record["status"] = "TECHNICAL_PASS_NONFINAL_PERCEPTUAL_REVIEW_NOT_TESTED"
    except (ReviewError, OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.SubprocessError) as exc:
        record["status"] = "REJECTED"
        record["reason"] = str(exc)
    record["completed_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    record["input_sha256"] = {str(path): value for path, value in tracked.items()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"status": record["status"], "report": str(args.output.resolve()),
                      "sha256": sha(args.output), "reason": record.get("reason")}, indent=2))
    return 2 if record["status"] == "REJECTED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
