"""Assemble locked native R01 shards; optionally mux frozen local audio/ASS.

Rendering, silent aggregation and audio/captions remain separate. Technical
verification never marks visual/audio review or user approval as passed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

from common import digest
from build_final_config import validate_snapshot, write_json
from collect_final_artifacts import probe_video, require, validate_receipt


def command(values):
    subprocess.run([str(value) for value in values], check=True)


def silent(args):
    config = validate_snapshot(json.loads(args.config.read_text()))
    require(config["phase"] == "final", "Only the whole final timeline can be aggregated")
    selection = json.loads(args.selection.read_text())
    require(selection["config_sha256"] == digest(args.config), "Selection/config digest mismatch")
    require(selection["status"] == "COMPLETE_TECHNICAL_ONLY" and not selection["missing_jobs"], "Selection is incomplete")
    jobs = {job["id"]: job for job in config["jobs"]}
    rows = sorted(selection["selected_jobs"], key=lambda row: row["source_in_frame"])
    require(len(rows) == len(jobs) and {row["job_id"] for row in rows} == set(jobs), "Selection job coverage mismatch")
    replacement_map = {}
    if selection.get("replacement_map_path"):
        path = Path(selection["replacement_map_path"])
        require(digest(path) == selection["replacement_map_sha256"], "Replacement mapping changed after selection")
        replacement_map = json.loads(path.read_text())["jobs"]
    cursor = 0
    for row in rows:
        job = jobs[row["job_id"]]
        require(row["source_in_frame"] == cursor, "Timeline gap, overlap or ordering error")
        cursor = row["source_out_frame_exclusive"]
        require(digest(row["receipt_path"]) == row["receipt_sha256"], "Selected receipt changed")
        require(digest(row["video_path"]) == row["video_sha256"], "Selected video changed")
        checked = validate_receipt(config, job, row["receipt_path"], selection["expected_head"],
                                   row["run_id"], replacement_map.get(row["job_id"]), False)
        for key in ("video_sha256", "receipt_sha256", "render_identity", "frame_receipts_sha256", "native_receipt_sha256"):
            require(checked[key] == row[key], f"Selection {key} changed")
    require(cursor == config["expected_total_frames"], "Final source-frame coverage differs")
    args.out.mkdir(parents=True, exist_ok=True)
    needed = sum(row["video_bytes"] for row in rows)
    require(shutil.disk_usage(args.out).free > needed * 2 + 128 * 1024 ** 2, "Insufficient space for verified silent aggregation")
    concat = args.out / "native_concat.ffconcat"
    lines = ["ffconcat version 1.0"]
    for row in rows:
        value = str(Path(row["video_path"]).resolve())
        require("\n" not in value and "\r" not in value, "Invalid media path")
        lines.append("file '" + value.replace("'", "'\\''") + "'")
    concat.write_text("\n".join(lines) + "\n")
    video = args.out / "R01_native_silent_1080x1920_30fps.mp4"
    command(["ffmpeg", "-hide_banner", "-v", "error", "-xerror", "-y", "-f", "concat", "-safe", "0", "-i", concat,
             "-map", "0:v:0", "-an", "-c:v", "copy", "-movflags", "+faststart", video])
    probe = probe_video(video, cursor, config["resolution"], config["fps"], decode=True)
    require(not any(stream["codec_type"] == "audio" for stream in probe["streams"]), "Silent aggregation contains audio")
    write_json(args.out / "silent_ffprobe.json", probe)
    receipt = {"schema": "r01-final-silent/v1", "task_id": config["task_id"],
               "config_sha256": digest(args.config), "selection_sha256": digest(args.selection),
               "video": video.name, "video_sha256": digest(video), "video_bytes": video.stat().st_size,
               "fps": config["fps"], "resolution": config["resolution"], "frame_count": cursor,
               "duration_seconds": cursor / config["fps"], "decode": "PASS",
               "source_range": [0, cursor], "selected_jobs": rows,
               "execution_authorized": True, "visual_status": "NOT_REVIEWED", "user_approved": False,
               "review_passes": config["review_passes"], "audio_status": "PENDING_SEPARATE_LOCAL_MUX",
               "subtitles_status": "PENDING_FROZEN_CUE_REVIEW"}
    write_json(args.out / "silent_receipt.json", receipt)
    # Portable provenance can be reviewed after artifact download. Re-selection is
    # necessary if assembling again on a different machine with different paths.
    if args.selection.resolve() != (args.out / "selection.json").resolve():
        shutil.copyfile(args.selection, args.out / "selection.json")
    shutil.copyfile(args.config, args.out / "final_config_snapshot.json")
    print(json.dumps({"video": str(video.resolve()), "video_sha256": receipt["video_sha256"],
                      "frames": cursor, "decode": "PASS", "visual_status": "NOT_REVIEWED"}))


def locked_file(lock, key, required=True):
    if key not in lock:
        require(not required, f"Missing {key} in audio lock")
        return None
    entry = lock[key]
    path = Path(entry["path"]).resolve()
    require(digest(path) == entry["sha256"], f"Frozen {key} bytes changed")
    return path


def filter_path(path):
    value = str(Path(path).resolve())
    return value.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace(",", "\\,").replace("[", "\\[").replace("]", "\\]")


def verify_audio_video(path, config):
    probe = probe_video(path, config["expected_total_frames"], config["resolution"], config["fps"], decode=True)
    audio = [stream for stream in probe["streams"] if stream["codec_type"] == "audio"]
    require(len(audio) == 1, "Final mux needs exactly one audio stream")
    stream = audio[0]
    require(stream["codec_name"] == "aac" and stream["sample_rate"] == "48000" and stream["channels"] == 2, "Unexpected final audio format")
    require(abs(float(stream.get("start_time", 0))) <= 1 / 30, "Audio starts outside frame tolerance")
    require(abs(float(stream["duration"]) - config["expected_total_frames"] / 30) <= 1 / 30 + .001, "Audio duration differs from video")
    return probe


def mux(args):
    config = validate_snapshot(json.loads(args.config.read_text()))
    require(config["phase"] == "final" and config["resolution"] == "1080x1920", "Local final mux requires the full native timeline")
    silent_receipt = json.loads(args.silent_receipt.read_text())
    require(silent_receipt["config_sha256"] == digest(args.config), "Silent receipt/config digest mismatch")
    require(silent_receipt["video_sha256"] == digest(args.silent), "Silent input bytes changed")
    require(silent_receipt["frame_count"] == config["expected_total_frames"] and silent_receipt["decode"] == "PASS", "Silent input is not technically complete")
    lock = json.loads(args.audio_lock.read_text())
    audio = locked_file(lock, "audio")
    ass = locked_file(lock, "captions_ass", required=False)
    srt = locked_file(lock, "captions_srt", required=False)
    cue_proof = locked_file(lock, "cue_proof", required=bool(ass or srt))
    for evidence in lock.get("review_evidence", []):
        require(digest(evidence["path"]) == evidence["sha256"], "Audio review evidence changed")
    with wave.open(str(audio), "rb") as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (48000, 2, 2), "Expected 48kHz stereo PCM16 frozen mix")
        require(wav.getnframes() == config["expected_total_frames"] * 1600, "Frozen mix must have exactly 1600 audio samples per source frame")
    args.out.mkdir(parents=True, exist_ok=True)
    require(shutil.disk_usage(args.out).free > args.silent.stat().st_size * 3 + 128 * 1024 ** 2, "Insufficient local mux space")
    clean = args.out / "R01_final_clean_1080x1920_30fps.mp4"
    command(["ffmpeg", "-hide_banner", "-v", "error", "-xerror", "-y", "-i", args.silent, "-i", audio,
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-t", f"{config['expected_total_frames']/30:.9f}", "-movflags", "+faststart", clean])
    clean_probe = verify_audio_video(clean, config)
    outputs = [{"file": clean.name, "sha256": digest(clean), "bytes": clean.stat().st_size, "kind": "clean_with_audio"}]
    write_json(args.out / "clean_ffprobe.json", clean_probe)
    if ass:
        fonts = lock.get("fonts", [])
        require(bool(fonts), "ASS burn-in requires explicitly hashed font files")
        captioned = args.out / "R01_final_vi_1080x1920_30fps.mp4"
        with tempfile.TemporaryDirectory(prefix="r01_fonts_") as font_dir:
            for font in fonts:
                path = Path(font["path"])
                require(digest(path) == font["sha256"], "Frozen subtitle font changed")
                shutil.copyfile(path, Path(font_dir) / path.name)
            subtitle_filter = "ass=filename='" + filter_path(ass) + "':fontsdir='" + filter_path(font_dir) + "'"
            command(["ffmpeg", "-hide_banner", "-v", "error", "-xerror", "-y", "-i", clean,
                     "-vf", subtitle_filter, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264", "-preset", "medium",
                     "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", captioned])
        write_json(args.out / "captioned_ffprobe.json", verify_audio_video(captioned, config))
        outputs.append({"file": captioned.name, "sha256": digest(captioned), "bytes": captioned.stat().st_size, "kind": "vietnamese_captions_with_audio"})
        shutil.copyfile(ass, args.out / "R01_final_vi.ass")
    if srt:
        shutil.copyfile(srt, args.out / "R01_final_vi.srt")
    receipt = {"schema": "r01-final-mux/v1", "task_id": config["task_id"], "config_sha256": digest(args.config),
               "silent_input_sha256": digest(args.silent), "silent_receipt_sha256": digest(args.silent_receipt),
               "audio_lock_sha256": digest(args.audio_lock), "audio_sha256": digest(audio),
               "captions_ass_sha256": digest(ass) if ass else None, "captions_srt_sha256": digest(srt) if srt else None,
               "cue_proof_sha256": digest(cue_proof) if cue_proof else None, "fonts": lock.get("fonts", []),
               "frame_count": config["expected_total_frames"], "fps": 30, "resolution": "1080x1920",
               "outputs": outputs, "decode": "PASS", "audio_timeline_samples": config["expected_total_frames"] * 1600,
               "audio_review_evidence": lock.get("review_evidence", []),
               "visual_status": "NOT_REVIEWED", "audio_status": "MUXED_PENDING_WHOLE_CUT_AUDITION",
               "subtitles_status": "BURNED_PENDING_WHOLE_CUT_REVIEW" if ass else "NOT_BURNED",
               "execution_authorized": True, "user_approved": False, "review_passes": config["review_passes"]}
    write_json(args.out / "final_mux_receipt.json", receipt)
    print(json.dumps({"outputs": outputs, "decode": "PASS", "visual_status": "NOT_REVIEWED"}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    native = sub.add_parser("silent")
    native.add_argument("--config", type=Path, required=True)
    native.add_argument("--selection", type=Path, required=True)
    native.add_argument("--out", type=Path, required=True)
    native.set_defaults(func=silent)
    local = sub.add_parser("mux")
    local.add_argument("--config", type=Path, required=True)
    local.add_argument("--silent", type=Path, required=True)
    local.add_argument("--silent-receipt", type=Path, required=True)
    local.add_argument("--audio-lock", type=Path, required=True)
    local.add_argument("--out", type=Path, required=True)
    local.set_defaults(func=mux)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
